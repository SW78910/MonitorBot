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

    Matches schema:
      CreateBatchProfilesSchema(
        profiles_to_create: List[CreateProfileSchema(min_length=1)]
      )

      CreateProfileSchema fields:
        - customer_name: str
        - profile_email: EmailStr
        - proxy: ProxyChoice (we pass a string; your validator parses it)
        - export_path_dir: Path (we pass a string path)
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.urls = URLs()
        cls.endpoint = cls.urls.profiles + "/batch/create/post"
        cls.helper = KameleoUtils()

    def setUp(self) -> None:
        # Ensure Kameleo Local API is available and start clean
        try:
            self.helper.clean_workspace()
        except RuntimeError as e:
            print(f"Kameleo Local API not available: {e}")
            self.skipTest(f"Kameleo Local API not available: {e}")

        # Temp export dir for this test run
        self._tmp_dir = tempfile.mkdtemp(prefix="kameleo_exports")
        self.export_dir = self._tmp_dir  # pass as string; Pydantic will coerce to Path

    def tearDown(self) -> None:
        # Always wipe Kameleo workspace and remove temp export dir
        try:
            self.helper.clean_workspace()
        except RuntimeError:
            pass
        try:
            shutil.rmtree(self._tmp_dir, ignore_errors=True)
        except Exception:
            pass

    # ---------- Helpers ----------

    @staticmethod
    def _headers() -> Dict[str, str]:
        return {"Content-Type": "application/json"}

    def api_call(self, payload: Dict[str, Any]) -> requests.Response:
        return requests.post(
            url=self.endpoint,
            headers=self._headers(),
            data=json.dumps(payload, indent=2),
            timeout=60,
        )

    def _poll_profiles(
        self,
        expected_count: int,
        timeout_s: float = 6.0,
        interval_s: float = 0.3,
    ) -> List[Any]:
        """
        Poll Kameleo Local API until the expected number of profiles appear
        (or timeout). Avoids flakiness if creation is slightly delayed.
        """
        deadline = time.time() + timeout_s
        last_profiles: List[Any] = []
        while time.time() < deadline:
            try:
                last_profiles = self.helper.get_all_profiles() or []
            except RuntimeError:
                break
            if len(last_profiles) >= expected_count:
                return last_profiles
            time.sleep(interval_s)
        return last_profiles

    def _build_payload(self, n: int) -> Dict[str, Any]:
        """
        Build a valid payload with n profiles using the first n proxies
        from tests/integration_tests/test_isps.txt.
        """
        proxies = load_proxies(limit=n)  # raises if file missing or too few entries
        profiles_to_create: List[Dict[str, Any]] = []
        for i in range(n):
            profiles_to_create.append(
                {
                    "customer_name": f"customer_{i}",
                    "profile_email": f"user{i}@example.com",
                    # We pass raw string; your Pydantic validator converts to ProxyChoice
                    "proxy": proxies[i],
                    # Path (string OK; Pydantic parses to Path)
                    "export_path_dir": self.export_dir,
                }
            )
        return {"profiles_to_create": profiles_to_create}

    # ---------- Tests ----------

    def test_create_batch_success_2(self):
        """
        Happy path: create 2 profiles with proxies loaded from test_isps.txt.
        Expect 201, response contains two entries, and Kameleo shows 2 profiles.
        """
        payload = self._build_payload(n=2)

        response = self.api_call(payload)
        self.assertEqual(
            response.status_code, 201,
            f"Expected 201 Created, got {response.status_code}: {response.text}"
        )

        body = response.json()
        self.assertIsInstance(body, dict)
        self.assertIn("created_profiles", body)
        self.assertIsInstance(body["created_profiles"], list)
        self.assertEqual(len(body["created_profiles"]), 2)

        # Optional deeper checks if your endpoint returns ClientStatusResponse JSON:
        for entry in body["created_profiles"]:
            self.assertIn("current_status", entry)
            self.assertIn(entry["current_status"], ("success", "pending", "failure"))
            self.assertIn("action", entry)

        # Confirm with Kameleo workspace
        profiles = self._poll_profiles(expected_count=2)
        self.assertEqual(len(profiles), 2, f"Kameleo workspace should contain 2 profiles, found {len(profiles)}")

    def test_validation_error_when_missing_field(self):
        """
        Missing 'profiles_to_create' -> 404 (schema validation failure).
        """
        bad_payload = {"not_the_right_key": []}
        response = self.api_call(bad_payload)
        self.assertEqual(response.status_code, 404, f"Expected 404 on validation error, got {response.status_code}")
        self.assertIn(
            "Validation of incoming create batch profiles failed",
            response.text,
            f"Expected validation error message in response: {response.text}"
        )

    def test_validation_error_when_empty_list(self):
        """
        Empty list is invalid because profiles_to_create has min_length=1.
        Expect 404.
        """
        payload = {"profiles_to_create": []}
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 404, f"Expected 404 for empty list, got {response.status_code}")
        self.assertIn(
            "Validation of incoming create batch profiles failed",
            response.text,
            f"Expected validation error message in response: {response.text}"
        )

    def test_validation_error_when_not_a_list(self):
        """
        Wrong type for 'profiles_to_create' -> 404.
        """
        bad_payload = {"profiles_to_create": "not-a-list"}
        response = self.api_call(bad_payload)
        self.assertEqual(response.status_code, 404, f"Expected 404 on validation error, got {response.status_code}")
        self.assertIn(
            "Validation of incoming create batch profiles failed",
            response.text,
            f"Expected validation error message in response: {response.text}"
        )


if __name__ == "__main__":
    main()
