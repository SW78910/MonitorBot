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
READ_TIMEOUT_S = float(os.getenv("TEST_READ_TIMEOUT_S", "600"))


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
        self.endpoint = self.urls.vgg + "/checkout/post"    
        self.create_endpoint = self.urls.profiles + "/batch/create/post"

        self.helper = KameleoUtils()

        # creds for flows that need them (kept consistent with login tests)
        self.test_email = os.getenv("VGG_TEST_EMAIL")
        self.test_password = os.getenv("VGG_TEST_PASSWORD")

        # optional env for the happy-path checkout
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

    def api_call(self, payload: Dict[str, Any]) -> requests.Response:
        """
        POST to /v1/vgg/checkout/post with:
        - JSON body
        - Connection: close (avoid reusing stale keep-alive)
        - Separate connect/read timeouts (long read to allow long work)
        """
        return requests.post(
            self.endpoint,
            json=payload,
            headers={"Connection": "close", "Content-Type": "application/json"},
            timeout=(CONNECT_TIMEOUT_S, READ_TIMEOUT_S),
        )

    def create_api_call(self, payload: Dict[str, Any]) -> requests.Response:
        """
        POST to /v1/profiles/batch/create/post with the same timeout model.
        """
        return requests.post(
            self.create_endpoint,
            json=payload,
            headers={"Connection": "close", "Content-Type": "application/json"},
            timeout=(CONNECT_TIMEOUT_S, READ_TIMEOUT_S),
        )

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
        """
        Build payload matching VGGCheckoutBody schema:
        - last_four_digits, cvv, listing_info{...}, plus common fields.
        """
        return {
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

    # def test_vgg_checkout_validation_failure(self):
    #     """Schema validation should fail with 404 when body is malformed."""
    #     # Missing required fields to trigger pydantic validation error
    #     payload = {"invalid_key": "value"}
    #     response = self.api_call(payload)
    #     self.assertEqual(response.status_code, 404)

    # def test_vgg_checkout_nonexistent_profile(self):
    #     """
    #     Using a fake profile UUID should return a client error (400),
    #     matching the login test behavior.
    #     """
    #     fake_uuid = str(uuid.uuid4())
    #     # Provide syntactically valid schema values to ensure the failure is due to profile
    #     payload = self.build_checkout_payload(
    #         profile_uuid=fake_uuid,
    #         profile_name="fake_profile",
    #         email="user@example.com",
    #         password="secret",
    #         last4="1234",
    #         cvv="123",
    #         listing_url="https://example.com",  # valid HttpUrl for schema purposes
    #         listing_id="123456",
    #         event_id="789012",
    #         min_price="660",
    #         ticket_quantity="1",
    #         retries=0,
    #     )
    #     response = self.api_call(payload)
    #     self.assertEqual(response.status_code, 400)

    # def test_vgg_checkout_invalid_schema_fields(self):
    #     """
    #     Bad field shapes (e.g., non-numeric ids, wrong CVV length) must 404 via schema errors.
    #     """
    #     fake_uuid = str(uuid.uuid4())
    #     payload = {
    #         # wrong shapes on purpose
    #         "profile_uuid": fake_uuid,
    #         "profile_name": "fake_profile",
    #         "email": "user@example.com",
    #         "password": "secret",
    #         "retries": 0,
    #         "last_four_digits": "12",                
    #         "cvv": "12",                             
    #         "listing_info": {
    #             "url": "https://example.com",
    #             "listing_id": "abc",                
    #             "event_id": "xyz",                  
    #             "min_price": "660",                   
    #             "ticket_quantity": "0",               
    #         },
    #     }
    #     response = self.api_call(payload)
    #     self.assertEqual(response.status_code, 404)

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
        Full flow with real listing info (skipped unless env is fully configured).

        Expect 201 with status_object.success and a script_success_message.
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

        # Build checkout payload from env
        payload = self.build_checkout_payload(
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

        # Call endpoint
        response = self.api_call(payload)
        self.assertEqual(response.status_code, 201)

        body = response.json()
        self.assertIn("status_object", body)
        self.assertIn("script_success_message", body)  

        status_obj = body["status_object"]
        self.assertEqual(status_obj["current_status"], "success")

        # Ensure the profile remains present
        profiles = self.poll_profiles(expected_count=1)
        self.assertEqual(len(profiles), 1)


if __name__ == "__main__":
    main()
