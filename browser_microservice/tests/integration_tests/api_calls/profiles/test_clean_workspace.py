import json
import shutil
import tempfile
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from unittest import TestCase, main

import requests

from tests.integration_tests.urls import URLs
from tests.integration_tests.kameleo_utils import KameleoUtils
from tests.integration_tests.proxy_loader import load_proxies


class TestCleanWorkspacePost(TestCase):
    """
    Integration tests for POST /v1/profiles/kameleo/clean/post
    """
    def setUp(self) -> None:
        self.urls = URLs()
        self.endpoint = self.urls.kameleo_profiles + "/clean/post"
        self.get_all_endpoint = self.urls.kameleo_profiles + "/all/get"
        self.create_endpoint = self.urls.kameleo_profiles + "/batch/create/post"
        self.helper = KameleoUtils()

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

    def post_api_call(self) -> requests.Response:
        return requests.post(
            self.endpoint,
            headers={"Content-Type": "application/json"},
            timeout=60,
        )

    def get_all_api_call(self) -> requests.Response:
        return requests.get(
            self.get_all_endpoint,
            headers={"Content-Type": "application/json"},
            timeout=60,
        )

    def create_api_call(self, payload: Dict[str, Any]) -> requests.Response:
        return requests.post(
            self.create_endpoint,
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload),
            timeout=90,
        )

    def poll_profiles(self, expected_count: int, timeout_s: float = 10.0) -> List[Any]:
        deadline = time.time() + timeout_s
        profiles: List[Any] = []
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

    def test_clean_workspace_deletes_all_profiles(self):
        # create 3 profiles
        create_payload = self.build_create_payload(n=3)
        create_resp = self.create_api_call(create_payload)
        self.assertEqual(create_resp.status_code, 201)
        self.poll_profiles(expected_count=3)

        # clean
        resp = self.post_api_call()
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIn("deleted_profiles", body)
        self.assertEqual(len(body["deleted_profiles"]), 3)
        for entry in body["deleted_profiles"]:
            self.assertEqual(entry["current_status"], "success")
            self.assertEqual(entry["action"], "delete_profile")
            self.assertIn("profile_uuid", entry)

        # verify empty
        get_all_resp = self.get_all_api_call()
        self.assertEqual(get_all_resp.status_code, 200)
        self.assertEqual(len(get_all_resp.json().get("profiles", [])), 0)

    def test_clean_workspace_on_empty_is_idempotent(self):
        # workspace is empty from setUp
        resp = self.post_api_call()
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIn("deleted_profiles", body)
        self.assertEqual(len(body["deleted_profiles"]), 0)


if __name__ == "__main__":
    main()
