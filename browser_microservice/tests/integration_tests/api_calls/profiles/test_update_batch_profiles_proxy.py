import json
import shutil
import tempfile
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from unittest import TestCase, main
from uuid import uuid4

import requests

from tests.integration_tests.urls import URLs
from tests.integration_tests.kameleo_utils import KameleoUtils
from tests.integration_tests.proxy_loader import load_proxies
from src.schemas.pydantic.proxy_utils import parse_proxy_to_choice


class TestUpdateBatchProfilesProxyPost(TestCase):
    """
    Integration tests for POST /v1/profiles/batch/update/proxy/post
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.urls = URLs()
        cls.endpoint = cls.urls.profiles + "/batch/update/proxy/post"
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

    def build_create_payload(self, n: int, proxies: Optional[List[str]] = None) -> Dict[str, Any]:
        if proxies is None:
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

    def build_update_payload(self, uuids: List[str], new_proxies: List[str]) -> Dict[str, Any]:
        updates = [
            {
                "profile_uuid": uuids[i],
                "new_proxy": new_proxies[i],
            }
            for i in range(len(uuids))
        ]
        return {"updates": updates}

    def test_update_batch_success(self):
        all_proxies = load_proxies(limit=4)
        initial_proxies = all_proxies[:2]
        new_proxies = all_proxies[2:]

        create_payload = self.build_create_payload(n=2, proxies=initial_proxies)
        create_response = self.create_api_call(create_payload)
        self.assertEqual(create_response.status_code, 201)

        create_body = create_response.json()
        self.assertIn("created_profiles", create_body)
        self.assertEqual(len(create_body["created_profiles"]), 2)

        uuids = [entry["profile_uuid"] for entry in create_body["created_profiles"]]

        update_payload = self.build_update_payload(uuids, new_proxies)
        response = self.api_call(update_payload)
        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertIn("updated_profiles", body)
        self.assertEqual(len(body["updated_profiles"]), 2)

        for entry in body["updated_profiles"]:
            self.assertEqual(entry["current_status"], "success")
            self.assertEqual(entry["action"], "update_profile_proxy")
            self.assertIn("profile_uuid", entry)
            self.assertIn("profile_name", entry)

        profiles = self.poll_profiles(expected_count=2)
        self.assertEqual(len(profiles), 2)

        expected_new_proxies = [parse_proxy_to_choice(p) for p in new_proxies]
        for uuid, expected_proxy in zip(uuids, expected_new_proxies):
            profile = next(p for p in profiles if str(p.id) == uuid)
            self.assertEqual(profile.proxy.to_dict(), expected_proxy.to_dict())

    def test_update_larger_batch_success(self):
        all_proxies = load_proxies(limit=10)
        initial_proxies = all_proxies[:5]
        new_proxies = all_proxies[5:]

        create_payload = self.build_create_payload(n=5, proxies=initial_proxies)
        create_response = self.create_api_call(create_payload)
        self.assertEqual(create_response.status_code, 201)

        create_body = create_response.json()
        self.assertIn("created_profiles", create_body)
        self.assertEqual(len(create_body["created_profiles"]), 5)

        uuids = [entry["profile_uuid"] for entry in create_body["created_profiles"]]

        update_payload = self.build_update_payload(uuids, new_proxies)
        response = self.api_call(update_payload)
        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertIn("updated_profiles", body)
        self.assertEqual(len(body["updated_profiles"]), 5)

        for entry in body["updated_profiles"]:
            self.assertEqual(entry["current_status"], "success")
            self.assertEqual(entry["action"], "update_profile_proxy")

        profiles = self.poll_profiles(expected_count=5)
        self.assertEqual(len(profiles), 5)

        expected_new_proxies = [parse_proxy_to_choice(p) for p in new_proxies]
        for uuid, expected_proxy in zip(uuids, expected_new_proxies):
            profile = next(p for p in profiles if str(p.id) == uuid)
            self.assertEqual(profile.proxy.to_dict(), expected_proxy.to_dict())

    def test_update_nonexistent_profile(self):
        fake_uuid = str(uuid4())
        new_proxy = load_proxies(limit=1)[0]
        payload = {"updates": [{"profile_uuid": fake_uuid, "new_proxy": new_proxy}]}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Failed to update proxy", response.text)

    def test_validation_missing_key(self):
        payload = {"invalid_key": []}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming batch proxy updates failed", response.text)

    def test_validation_empty_list(self):
        payload = {"updates": []}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming batch proxy updates failed", response.text)

    def test_validation_invalid_type(self):
        payload = {"updates": "not-list"}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming batch proxy updates failed", response.text)

    def test_validation_invalid_uuid(self):
        payload = {"updates": [{"profile_uuid": "invalid-uuid", "new_proxy": "http://user:pass@host:port"}]}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming batch proxy updates failed", response.text)

    def test_validation_invalid_proxy(self):
        payload = {"updates": [{"profile_uuid": str(uuid4()), "new_proxy": "invalid-format"}]}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("Validation of incoming batch proxy updates failed", response.text)


if __name__ == "__main__":
    main()