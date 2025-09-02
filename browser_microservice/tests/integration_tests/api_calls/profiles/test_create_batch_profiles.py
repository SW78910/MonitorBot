import json
import shutil
import tempfile
import time
from pathlib import Path
from typing import Dict, Any, List
from unittest import TestCase, main

import requests

from tests.integration_tests.urls import URLs
from tests.integration_tests.kameleo_utils import KameleoUtils
from tests.integration_tests.proxy_loader import load_proxies


class TestProfilesCreateBatchPost(TestCase):
    """
    Integration tests for POST /v1/profiles/batch/create/post
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.urls = URLs()
        cls.endpoint = cls.urls.profiles + "/batch/create/post"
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

    def poll_profiles(self, expected_count: int, timeout_s: float = 10.0) -> List[Any]:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            profiles = self.helper.get_all_profiles() or []
            if len(profiles) >= expected_count:
                return profiles
            time.sleep(0.5)
        return profiles

    def build_payload(self, n: int) -> Dict[str, Any]:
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

    def test_create_batch_success(self):
        payload = self.build_payload(n=2)
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 201)

        body = response.json()
        self.assertIn("created_profiles", body)
        self.assertEqual(len(body["created_profiles"]), 2)

        for entry in body["created_profiles"]:
            self.assertEqual(entry["current_status"], "success")
            self.assertEqual(entry["action"], "profile_creation")
            self.assertIn("profile_uuid", entry)
            self.assertIn("profile_name", entry)

        profiles = self.poll_profiles(expected_count=2)
        self.assertEqual(len(profiles), 2)

    def test_create_larger_batch_success(self):
        payload = self.build_payload(n=5)
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 201)

        body = response.json()
        self.assertIn("created_profiles", body)
        self.assertEqual(len(body["created_profiles"]), 5)

        for entry in body["created_profiles"]:
            self.assertEqual(entry["current_status"], "success")
            self.assertEqual(entry["action"], "profile_creation")

        profiles = self.poll_profiles(expected_count=5)
        self.assertEqual(len(profiles), 5)

    def test_validation_missing_key(self):
        payload = {"invalid_key": []}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming create batch profiles failed", response.text)

    def test_validation_empty_list(self):
        payload = {"profiles_to_create": []}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming create batch profiles failed", response.text)

    def test_validation_invalid_type(self):
        payload = {"profiles_to_create": "not-list"}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming create batch profiles failed", response.text)

    def test_validation_invalid_email(self):
        payload = self.build_payload(n=1)
        payload["profiles_to_create"][0]["profile_email"] = "invalid"
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming create batch profiles failed", response.text)

    def test_validation_invalid_proxy(self):
        payload = self.build_payload(n=1)
        payload["profiles_to_create"][0]["proxy"] = "invalid-format"
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming create batch profiles failed", response.text)


if __name__ == "__main__":
    main()