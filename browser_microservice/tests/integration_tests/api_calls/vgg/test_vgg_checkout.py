import json
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Dict, Any, List
from unittest import TestCase, main, skipIf
import uuid

import requests

from tests.integration_tests.urls import URLs
from tests.integration_tests.kameleo_utils import KameleoUtils
from tests.integration_tests.proxy_loader import load_proxies
from tests.integration_tests.test_server import ServerThread


CONNECT_TIMEOUT_S = float(os.getenv("TEST_CONNECT_TIMEOUT_S", "5"))
READ_TIMEOUT_S = float(os.getenv("TEST_READ_TIMEOUT_S", "300"))


class TestVGGCheckoutPost(TestCase):
    """
    Integration tests for POST /v1/vgg/checkout/post.

    Pattern is identical to the login tests:
    - Short connect timeout, LONG read timeout (timeout=(5, 600))
    - 'Connection: close' to avoid stale keep-alive sockets
    - Kameleo workspace cleaned up in setUp/tearDown
    """

    def setUp(self) -> None:
        
        self.urls = URLs()
        self.checkout_endpoint = self.urls.kameleo_vgg + "/checkout/post"
        self.login_endpoint = self.urls.kameleo_vgg + "/login/post"            
        self.create_endpoint = self.urls.kameleo_profiles + "/batch/create/post"

        self.helper = KameleoUtils()

        # creds (same as login tests)
        self.test_email = os.getenv("VGG_TEST_EMAIL")
        self.test_password = os.getenv("VGG_TEST_PASSWORD")

        # env for the happy-path checkout
        self.vgg_listing_url = os.getenv("VGG_TEST_LISTING_URL")
        self.vgg_listing_id = os.getenv("VGG_TEST_LISTING_ID")
        self.vgg_event_id = os.getenv("VGG_TEST_EVENT_ID")
        self.vgg_min_price = os.getenv("VGG_TEST_MIN_PRICE")
        self.vgg_ticket_qty = os.getenv("VGG_TEST_TICKET_QUANTITY")
        self.vgg_card_last4 = os.getenv("VGG_TEST_CARD_LAST4")
        self.vgg_cvv = os.getenv("VGG_TEST_CVV")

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

    # ---------- HTTP helpers ----------

    def checkout_api_call(self, payload: Dict[str, Any]) -> requests.Response:
        return requests.post(
            self.checkout_endpoint,
            json=payload,
            headers={"Connection": "close", "Content-Type": "application/json"},
            timeout=(CONNECT_TIMEOUT_S, READ_TIMEOUT_S),
        )

    def login_api_call(self, payload: Dict[str, Any]) -> requests.Response:
        return requests.post(
            self.login_endpoint,
            json=payload,
            headers={"Connection": "close", "Content-Type": "application/json"},
            timeout=(CONNECT_TIMEOUT_S, READ_TIMEOUT_S),
        )

    def create_api_call(self, payload: Dict[str, Any]) -> requests.Response:
        return requests.post(
            self.create_endpoint,
            json=payload,
            headers={"Connection": "close", "Content-Type": "application/json"},
            timeout=(CONNECT_TIMEOUT_S, READ_TIMEOUT_S),
        )

    # ---------- small utils ----------

    def poll_profiles(self, expected_count: int, timeout_s: float = 10.0) -> List[Any]:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            profiles = self.helper.get_all_profiles() or []
            if len(profiles) >= expected_count:
                return profiles
            time.sleep(0.5)
        return profiles

    def build_create_payload(self, n: int) -> Dict[str, Any]:
        proxies = load_proxies(limit=n)
        profiles_to_create = [
            {
                "customer_name": f"test_customer_{i+1}",
                "profile_email": f"test_user{i+1}@example.com",
                "proxy": proxies[i],
                "export_path_dir": self.export_dir,
            }
            for i in range(n)
        ]
        return {"profiles_to_create": profiles_to_create}

    def build_login_payload(self, profile_uuid: str, profile_name: str, retries: int = 2) -> Dict[str, Any]:
        return {
            "script_uuid": str(uuid.uuid4()),
            "profile_uuid": profile_uuid,
            "profile_name": profile_name,
            "email": self.test_email,
            "password": self.test_password,
            "retries": retries,
        }

    def build_checkout_payload(
        self,
        profile_uuid: str,
        profile_name: str,
        email: str,
        password: str,
        last4: str,
        cvv: str,
        listing_url: str,
        listing_id: str,
        event_id: str,
        min_price: str,
        ticket_quantity: str,
        retries: int = 0,
    ) -> Dict[str, Any]:
        return {
            "script_uuid": str(uuid.uuid4()),
            "profile_uuid": profile_uuid,
            "profile_name": profile_name,
            "email": email,
            "password": password,
            "retries": retries,
            "last_four_digits": last4,
            "cvv": cvv,
            "listing_info": {
                "url": listing_url,
                "listing_id": listing_id,
                "event_id": event_id,
                "min_price": min_price,
                "ticket_quantity": ticket_quantity,
            },
        }

    # ---------- happy path (pre-login on same profile) ----------

    @skipIf(
        not (
            os.getenv("VGG_TEST_EMAIL")
            and os.getenv("VGG_TEST_PASSWORD")
            and os.getenv("VGG_TEST_LISTING_URL")
            and os.getenv("VGG_TEST_LISTING_ID")
            and os.getenv("VGG_TEST_EVENT_ID")
            and os.getenv("VGG_TEST_MIN_PRICE")
            and os.getenv("VGG_TEST_TICKET_QUANTITY")
            and os.getenv("VGG_TEST_CARD_LAST4")
            and os.getenv("VGG_TEST_CVV")
        ),
        "VGG checkout env not fully set",
    )
    def test_vgg_checkout_happy_path(self):
        """
        Create profile -> LOGIN on that profile -> run CHECKOUT on the SAME profile.

        Expect 201 with status_object.success and script_success_message for both steps.
        """
        # Create a profile
        create_payload = self.build_create_payload(n=1)
        create_response = self.create_api_call(create_payload)
        self.assertEqual(create_response.status_code, 201)

        create_body = create_response.json()
        self.assertIn("created_profiles", create_body)
        self.assertEqual(len(create_body["created_profiles"]), 1)

        profile_entry = create_body["created_profiles"][0]
        profile_uuid = profile_entry["profile_uuid"]
        profile_name = profile_entry["profile_name"]

        # LOGIN first on this profile (persisted cookies/localStorage in the same profile)
        login_payload = self.build_login_payload(profile_uuid, profile_name, retries=2)
        login_resp = self.login_api_call(login_payload)
        self.assertEqual(login_resp.status_code, 201)

        login_body = login_resp.json()
        self.assertIn("status_object", login_body)
        self.assertIn("script_success_message", login_body)
        self.assertEqual(login_body["status_object"]["current_status"], "success")

        # Now run CHECKOUT on the same profile
        checkout_payload = self.build_checkout_payload(
            profile_uuid=profile_uuid,
            profile_name=profile_name,
            email=self.test_email,
            password=self.test_password,
            last4=self.vgg_card_last4,
            cvv=self.vgg_cvv,
            listing_url=self.vgg_listing_url,
            listing_id=self.vgg_listing_id,
            event_id=self.vgg_event_id,
            min_price=self.vgg_min_price,
            ticket_quantity=self.vgg_ticket_qty,
            retries=2,
        )
        checkout_resp = self.checkout_api_call(checkout_payload)
        self.assertEqual(checkout_resp.status_code, 201)

        body = checkout_resp.json()
        self.assertIn("status_object", body)
        self.assertIn("script_success_message", body)
        self.assertEqual(body["status_object"]["current_status"], "success")

        # Ensure the profile remains present
        profiles = self.poll_profiles(expected_count=1)
        self.assertEqual(len(profiles), 1)

    # ---------- negative tests (no pre-login) ----------

    # def test_vgg_checkout_validation_failure(self):
    #     """Schema validation should fail with 404 when body is malformed."""
    #     payload = {"invalid_key": "value"}
    #     response = self.checkout_api_call(payload)
    #     self.assertEqual(response.status_code, 404)

    # def test_vgg_checkout_nonexistent_profile(self):
    #     """Using a fake profile UUID should return a client error (400)."""
    #     fake_uuid = str(uuid.uuid4())
    #     payload = self.build_checkout_payload(
    #         profile_uuid=fake_uuid,
    #         profile_name="fake_profile",
    #         email="user@example.com",
    #         password="secret",
    #         last4="1234",
    #         cvv="123",
    #         listing_url="https://example.com",
    #         listing_id="123456",
    #         event_id="789012",
    #         min_price="660",
    #         ticket_quantity="1",
    #         retries=0,
    #     )
    #     response = self.checkout_api_call(payload)
    #     self.assertEqual(response.status_code, 400)

    # def test_vgg_checkout_invalid_schema_fields(self):
    #     """Bad field shapes must 404 via schema errors."""
    #     fake_uuid = str(uuid.uuid4())
    #     payload = {
    #         "script_uuid": str(uuid.uuid4()),
    #         "profile_uuid": fake_uuid,
    #         "profile_name": "fake_profile",
    #         "email": "user@example.com",
    #         "password": "secret",
    #         "retries": 0,
    #         "last_four_digits": "12",  # invalid
    #         "cvv": "12",               # invalid
    #         "listing_info": {
    #             "url": "https://example.com",
    #             "listing_id": "abc",       # invalid
    #             "event_id": "xyz",         # invalid
    #             "min_price": "660",
    #             "ticket_quantity": "0",    # invalid (schema expects >=1)
    #         },
    #     }
    #     response = self.checkout_api_call(payload)
    #     self.assertEqual(response.status_code, 404)

    #     @skipIf(
    #     not (
    #         os.getenv("VGG_TEST_EMAIL")
    #         and os.getenv("VGG_TEST_PASSWORD")
    #         and os.getenv("VGG_TEST_LISTING_URL")
    #         and os.getenv("VGG_TEST_LISTING_ID")
    #         and os.getenv("VGG_TEST_EVENT_ID")
    #         and os.getenv("VGG_TEST_MIN_PRICE")
    #         and os.getenv("VGG_TEST_TICKET_QUANTITY")
    #         and os.getenv("VGG_TEST_CARD_LAST4")
    #         and os.getenv("VGG_TEST_CVV")
    #     ),
    #     "VGG checkout env not fully set",
    # )

    # def test_vgg_checkout_bails_when_not_logged_in(self):
    #     """
    #     Create a profile but DO NOT log in on it, then attempt CHECKOUT.
    #     Expect the endpoint to bail fast with a client error and a 'not logged in' message.
    #     """
    #     # Create a profile (valid profile, but no login performed)
    #     create_payload = self.build_create_payload(n=1)
    #     create_response = self.create_api_call(create_payload)
    #     self.assertEqual(create_response.status_code, 201)

    #     create_body = create_response.json()
    #     self.assertIn("created_profiles", create_body)
    #     self.assertEqual(len(create_body["created_profiles"]), 1)

    #     profile_entry = create_body["created_profiles"][0]
    #     profile_uuid = profile_entry["profile_uuid"]
    #     profile_name = profile_entry["profile_name"]

    #     # Attempt CHECKOUT without logging in first
    #     checkout_payload = self.build_checkout_payload(
    #         profile_uuid=profile_uuid,
    #         profile_name=profile_name,
    #         email=self.test_email,
    #         password=self.test_password,
    #         last4=self.vgg_card_last4,
    #         cvv=self.vgg_cvv,
    #         listing_url=self.vgg_listing_url,
    #         listing_id=self.vgg_listing_id,
    #         event_id=self.vgg_event_id,
    #         min_price=self.vgg_min_price,
    #         ticket_quantity=self.vgg_ticket_qty,
    #         retries=0,  # no retries; should bail instantly
    #     )
    #     resp = self.checkout_api_call(checkout_payload)
    #     self.assertEqual(resp.status_code, 400)

    #     # Ensure error message communicates not-logged-in bail
    #     body = resp.json()
    #     msg = (
    #         body.get("script_error_message")
    #         or body.get("error")
    #         or body.get("message")
    #         or ""
    #     )
    #     self.assertIn("not logged in", str(msg).lower())

    #     # Profile should still exist
    #     profiles = self.poll_profiles(expected_count=1)
    #     self.assertEqual(len(profiles), 1)


if __name__ == "__main__":
    main()
