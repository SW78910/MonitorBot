import json
import shutil
import tempfile
import time
from pathlib import Path
from typing import Dict, Any, List
from unittest import TestCase, main
from uuid import uuid4

import requests

from tests.integration_tests.urls import URLs
from tests.integration_tests.kameleo_utils import KameleoUtils
from tests.integration_tests.proxy_loader import load_proxies


class TestDeleteBatchProfilesPost(TestCase):
    """
    Integration tests for POST /v1/profiles/batch/delete/post
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.urls = URLs()
        cls.endpoint = cls.urls.profiles + "/batch/delete/post"
        cls.create_endpoint = cls.urls.profiles + "/batch/create/post"
        cls.helper = KameleoUtils()

    def setUp(self) -> None:
        try:
            self.helper.clean_workspace()
        except RuntimeError as e:
            self.skipTest(f"Kameleo Local API not available: {e}")

        self.temp_dir = tempfile.mkdtemp(prefix="kameleo_exports_")
        self.export_dir = self.temp_dir

    def tearDown(self) -> None:
        try:
            self.helper.clean_workspace()
        except RuntimeError:
            pass
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def api_call(self, payload: Dict[str, Any]) -> requests.Response:
        return requests.post(
            self.endpoint,
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload),
            timeout=60,
        )

    def create_api_call(self, payload: Dict[str, Any]) -> requests.Response:
        return requests.post(
            self.create_endpoint,
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload),
            timeout=60,
        )

    def poll_profiles(self, expected_count: int, timeout_s: float = 10.0) -> List[Any]:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            profiles = self.helper.get_all_profiles() or []
            if len(profiles) >= expected_count:
                return profiles
            time.sleep(0.5)
        return profiles

    def poll_for_empty(self, timeout_s: float = 10.0) -> bool:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            profiles = self.helper.get_all_profiles() or []
            if len(profiles) == 0:
                return True
            time.sleep(0.5)
        return False

    def build_create_payload(self, n: int) -> Dict[str, Any]:
        proxies = load_proxies(limit=n)
        profiles_to_create = [
            {
                "customer_name": f"customer_{i+1}",
                "profile_email": f"user{i+1}@example.com",
                "proxy": proxies[i],
                "export_path_dir": self.export_dir,
            }
            for i in range(n)
        ]
        return {"profiles_to_create": profiles_to_create}

    def build_delete_payload(self, uuids: List[str]) -> Dict[str, Any]:
        return {"profiles_to_delete": uuids}

    def test_delete_batch_success(self):
        # Create profiles
        create_payload = self.build_create_payload(n=2)
        create_response = self.create_api_call(create_payload)
        self.assertEqual(create_response.status_code, 201)

        create_body = create_response.json()
        self.assertIn("created_profiles", create_body)
        self.assertEqual(len(create_body["created_profiles"]), 2)

        uuids = [entry["profile_uuid"] for entry in create_body["created_profiles"]]

        # Delete profiles
        delete_payload = self.build_delete_payload(uuids)
        response = self.api_call(delete_payload)
        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertIn("deleted_profiles", body)
        self.assertEqual(len(body["deleted_profiles"]), 2)

        for entry in body["deleted_profiles"]:
            self.assertEqual(entry["current_status"], "success")
            self.assertEqual(entry["action"], "delete_profile")
            self.assertIn("profile_uuid", entry)

        # Verify deletion in Kameleo workspace
        self.assertTrue(self.poll_for_empty(), "Workspace should be empty after deletion")

    def test_delete_larger_batch_success(self):
        # Create profiles
        create_payload = self.build_create_payload(n=5)
        create_response = self.create_api_call(create_payload)
        self.assertEqual(create_response.status_code, 201)

        create_body = create_response.json()
        self.assertIn("created_profiles", create_body)
        self.assertEqual(len(create_body["created_profiles"]), 5)

        uuids = [entry["profile_uuid"] for entry in create_body["created_profiles"]]

        # Delete profiles
        delete_payload = self.build_delete_payload(uuids)
        response = self.api_call(delete_payload)
        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertIn("deleted_profiles", body)
        self.assertEqual(len(body["deleted_profiles"]), 5)

        for entry in body["deleted_profiles"]:
            self.assertEqual(entry["current_status"], "success")
            self.assertEqual(entry["action"], "delete_profile")

        # Verify deletion in Kameleo workspace
        self.assertTrue(self.poll_for_empty(), "Workspace should be empty after deletion")

    def test_delete_nonexistent_profile(self):
        fake_uuid = str(uuid4())
        payload = {"profiles_to_delete": [fake_uuid]}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Failed to delete profile", response.text)

    def test_validation_missing_key(self):
        payload = {"invalid_key": []}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming delete batch profiles failed", response.text)

    def test_validation_empty_list(self):
        payload = {"profiles_to_delete": []}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming delete batch profiles failed", response.text)

    def test_validation_invalid_type(self):
        payload = {"profiles_to_delete": "not-list"}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming delete batch profiles failed", response.text)

    def test_validation_invalid_uuid(self):
        payload = {"profiles_to_delete": ["invalid-uuid"]}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming delete batch profiles failed", response.text)


if __name__ == "__main__":
    main()