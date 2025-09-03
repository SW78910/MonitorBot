# import json
# import os
# import shutil
# import tempfile
# import time
# from pathlib import Path
# from typing import Dict, Any, List
# from unittest import TestCase, main, skipIf
# import uuid

# import requests

# from tests.integration_tests.urls import URLs
# from tests.integration_tests.kameleo_utils import KameleoUtils
# from tests.integration_tests.proxy_loader import load_proxies
# from tests.integration_tests.test_server import ServerThread


# CONNECT_TIMEOUT_S = float(os.getenv("TEST_CONNECT_TIMEOUT_S", "5"))
# READ_TIMEOUT_S    = float(os.getenv("TEST_READ_TIMEOUT_S", "600"))

# class TestVGGLoginPost(TestCase):
#     """
#     Integration tests for POST /v1/vgg/login/post.

#     What these tests do (current approach):
#     - Assume a server is already running at http://127.0.0.1:5004.
#     - Use a shared HTTP client pattern: short connect timeout, LONG read timeout
#       (e.g., timeout=(5, 600)) so the request can remain open while the
#       browser automation runs.
#     - Send 'Connection: close' to avoid reusing stale keep-alive sockets.

#     Notes for production parity:
#     - In production, serve Flask with a real WSGI server (e.g., Gunicorn) and
#       raise the worker --timeout high enough for worst-case runs.
#     - If fronted by a proxy/load balancer, raise its upstream/idle read timeout
#       or stream periodic bytes (heartbeat) to keep the connection active.

#     Future option:
#     - We can switch tests to spin up a tiny in-process WSGI (Werkzeug
#       make_server) for even more deterministic behavior; the rest of the
#       client pattern (timeouts, Connection: close) stays the same.
#     """

#     def setUp(self) -> None:
#         self.urls = URLs()
#         self.endpoint = self.urls.vgg + "/login/post"  # Adjust if URL mapping differs
#         self.create_endpoint = self.urls.profiles + "/batch/create/post"
#         self.helper = KameleoUtils()
#         self.test_email = os.getenv("VGG_TEST_EMAIL")
#         self.test_password = os.getenv("VGG_TEST_PASSWORD")

#         try:
#             self.helper.clean_workspace()
#         except RuntimeError as e:
#             self.skipTest(f"Kameleo Local API not available: {e}")

#         self.temp_dir = tempfile.mkdtemp(prefix="kameleo_exports_")
#         self.export_dir = self.temp_dir

#     def tearDown(self) -> None:
#         try:
#             self.helper.clean_workspace()
#         except RuntimeError:
#             pass
#         shutil.rmtree(self.temp_dir, ignore_errors=True)

#     def api_call(self, payload: Dict[str, Any]) -> requests.Response:
#         """
#         POST to /v1/vgg/login/post with:
#         - JSON body
#         - Connection: close (avoid reusing stale keep-alive)
#         - Separate connect/read timeouts (long read to allow long work)
#         """
#         return requests.post(
#             self.endpoint,
#             json=payload,
#             headers={"Connection": "close", "Content-Type": "application/json"},
#             timeout=(CONNECT_TIMEOUT_S, READ_TIMEOUT_S),
#         )

#     def create_api_call(self, payload: Dict[str, Any]) -> requests.Response:
#         """
#         POST to /v1/profiles/batch/create/post with the same timeout model.
#         """
#         return requests.post(
#             self.create_endpoint,
#             json=payload,
#             headers={"Connection": "close", "Content-Type": "application/json"},
#             timeout=(CONNECT_TIMEOUT_S, READ_TIMEOUT_S),
#         )

#     def poll_profiles(self, expected_count: int, timeout_s: float = 10.0) -> List[Any]:
#         deadline = time.time() + timeout_s
#         while time.time() < deadline:
#             profiles = self.helper.get_all_profiles() or []
#             if len(profiles) >= expected_count:
#                 return profiles
#             time.sleep(0.5)
#         return profiles

#     def build_create_payload(self, n: int) -> Dict[str, Any]:
#         proxies = load_proxies(limit=n)
#         profiles_to_create = [
#             {
#                 "customer_name": f"test_customer_{i+1}",
#                 "profile_email": f"test_user{i+1}@example.com",
#                 "proxy": proxies[i],
#                 "export_path_dir": self.export_dir,
#             }
#             for i in range(n)
#         ]
#         return {"profiles_to_create": profiles_to_create}

#     def build_login_payload(self, profile_uuid: str, profile_name: str, retries: int = 2) -> Dict[str, Any]:
#         return {
#             "script_uuid": str(uuid.uuid4()),
#             "profile_uuid": profile_uuid,
#             "profile_name": profile_name,
#             "email": self.test_email,
#             "password": self.test_password,
#             "retries": retries,
#         }

#     def test_vgg_login_invalid_credentials(self):
#         """Test with invalid credentials (expect failure)."""
#         # Create a single profile
#         create_payload = self.build_create_payload(n=1)
#         create_response = self.create_api_call(create_payload)
#         self.assertEqual(create_response.status_code, 201)

#         create_body = create_response.json()
#         profile_entry = create_body["created_profiles"][0]
#         profile_uuid = profile_entry["profile_uuid"]
#         profile_name = profile_entry["profile_name"]

#         # Use invalid creds
#         payload = {
#             "script_uuid": str(uuid.uuid4()),
#             "profile_uuid": profile_uuid,
#             "profile_name": profile_name,
#             "email": "invalid@example.com",
#             "password": "wrongpass",
#             "retries": 0,
#         }
#         response = self.api_call(payload)
#         self.assertEqual(response.status_code, 400)  

#     def test_vgg_login_validation_failure(self):
#         """Test schema validation error."""
#         payload = {"invalid_key": "value"}  
#         response = self.api_call(payload)
#         self.assertEqual(response.status_code, 404)

#     def test_vgg_login_nonexistent_profile(self):
#         """Test with fake profile UUID."""
#         fake_uuid = str(uuid.uuid4())
#         payload = {
#             "script_uuid": str(uuid.uuid4()),
#             "profile_uuid": fake_uuid,
#             "profile_name": "fake_name",
#             "email": "test@example.com",
#             "password": "testpass",
#             "retries": 0,
#         }
#         response = self.api_call(payload)
#         self.assertEqual(response.status_code, 400)

#     @skipIf(not os.getenv("VGG_TEST_EMAIL") or not os.getenv("VGG_TEST_PASSWORD"), "VGG test credentials not set in env")
#     def test_vgg_login_first_time(self):
#         """Test first login (not logged in). Observe headful browser."""
#         # Create a single profile
#         create_payload = self.build_create_payload(n=1)
#         create_response = self.create_api_call(create_payload)
#         self.assertEqual(create_response.status_code, 201)

#         create_body = create_response.json()
#         self.assertIn("created_profiles", create_body)
#         self.assertEqual(len(create_body["created_profiles"]), 1)

#         profile_entry = create_body["created_profiles"][0]
#         profile_uuid = profile_entry["profile_uuid"]
#         profile_name = profile_entry["profile_name"]

#         # Run login script (first time, should perform full login)
#         payload = self.build_login_payload(profile_uuid, profile_name)
#         response = self.api_call(payload)
#         self.assertEqual(response.status_code, 201)

#         body = response.json()
#         self.assertIn("script_success_message", body)  # Assuming fixed to return message
#         self.assertIn("status_object", body)
#         self.assertEqual(body["status_object"]["current_status"], "success")
#         self.assertEqual("Script success - logged in, navigated home", body["script_success_message"])

#         # Verify profile still exists (script should have stopped it cleanly)
#         profiles = self.poll_profiles(expected_count=1)
#         self.assertEqual(len(profiles), 1)

#     @skipIf(not os.getenv("VGG_TEST_EMAIL") or not os.getenv("VGG_TEST_PASSWORD"), "VGG test credentials not set in env")
#     def test_vgg_login_already_logged_in(self):
#         """Test second login on same profile (already logged in)"""
#         # Create a single profile
#         create_payload = self.build_create_payload(n=1)
#         create_response = self.create_api_call(create_payload)
#         self.assertEqual(create_response.status_code, 201)

#         create_body = create_response.json()
#         profile_entry = create_body["created_profiles"][0]
#         profile_uuid = profile_entry["profile_uuid"]
#         profile_name = profile_entry["profile_name"]

#         # First run: Perform login
#         payload = self.build_login_payload(profile_uuid, profile_name)
#         first_response = self.api_call(payload)
#         self.assertEqual(first_response.status_code, 201)
#         first_body = first_response.json()
#         self.assertEqual("Script success - logged in, navigated home", first_body["script_success_message"])

#         # Second run: Should detect already logged in
#         second_response = self.api_call(payload)
#         self.assertEqual(second_response.status_code, 201)

#         second_body = second_response.json()
#         self.assertIn("script_success_message", second_body)
#         self.assertIn("status_object", second_body)
#         self.assertEqual(second_body["status_object"]["current_status"], "success")
#         self.assertIn("Script success - already logged in, navigated home", second_body["script_success_message"])

#         # Verify profile still exists
#         profiles = self.poll_profiles(expected_count=1)
#         self.assertEqual(len(profiles), 1)


# if __name__ == "__main__":
#     main()