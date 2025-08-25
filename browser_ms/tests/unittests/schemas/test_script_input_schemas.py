import unittest
from pydantic import ValidationError, SecretStr
from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from schemas.script_input_schemas import (
    ListingInfo,
    VGGLoginBody,
    VGGCheckoutBody,
)

class TestListingInfo(unittest.TestCase):
    def setUp(self):
        self.valid_listing = dict(
            url="https://example.com",
            listing_id="10025730781",
            event_id="155368481",
            category_id="11655",
            min_price=870,
            ticket_quantity=2,
        )

    def test_valid_listing_info(self):
        li = ListingInfo(**self.valid_listing)
        self.assertEqual(str(li.url), "https://example.com")
        self.assertEqual(li.ticket_quantity, 2)

    def test_invalid_url(self):
        with self.assertRaises(ValidationError):
            ListingInfo(**{**self.valid_listing, "url": "not-a-url"})

    def test_non_numeric_listing_id(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(**{**self.valid_listing, "listing_id": "ABC123"})

    def test_non_numeric_event_id(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(**{**self.valid_listing, "event_id": "1553-68481"})

    def test_non_numeric_category_id(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(**{**self.valid_listing, "category_id": "cat-11655"})

    def test_min_price_ge_zero(self):
        with self.assertRaises(ValidationError):
            ListingInfo(**{**self.valid_listing, "min_price": -1})

    def test_ticket_quantity_ge_one(self):
        with self.assertRaises(ValidationError):
            ListingInfo(**{**self.valid_listing, "ticket_quantity": 0})


class TestVGGLoginBody(unittest.TestCase):
    def setUp(self):
        self.common = dict(
            email="user@example.com",
            password=SecretStr("s3cret!"),
            retries=1,
        )

    def test_valid_with_profile_id(self):
        body = VGGLoginBody(profile_id="prof-123", **self.common)
        self.assertEqual(body.profile_id, "prof-123")
        self.assertIsNone(body.profile_tag)
        self.assertEqual(body.retries, 1)
        self.assertIsInstance(body.password, SecretStr)

    def test_valid_with_profile_tag(self):
        body = VGGLoginBody(profile_tag="MYTAG", **self.common)
        self.assertEqual(body.profile_tag, "MYTAG")
        self.assertIsNone(body.profile_id)

    def test_both_profile_id_and_tag_is_allowed(self):
        body = VGGLoginBody(profile_id="prof-123", profile_tag="MYTAG", **self.common)
        self.assertEqual(body.profile_id, "prof-123")
        self.assertEqual(body.profile_tag, "MYTAG")

    def test_missing_email_fails(self):
        with self.assertRaises(ValidationError):
            VGGLoginBody(profile_id="p1", password=SecretStr("x"))  # type: ignore[arg-type]

    def test_invalid_email_fails(self):
        with self.assertRaises(ValidationError):
            VGGLoginBody(profile_id="p1", email="not-an-email", password=SecretStr("x"))  # type: ignore[arg-type]

    def test_missing_password_fails(self):
        with self.assertRaises(ValidationError):
            VGGLoginBody(profile_id="p1", email="user@example.com")  # type: ignore[arg-type]

    def test_retries_negative_fails(self):
        with self.assertRaises(ValidationError):
            VGGLoginBody(profile_id="p1", email="user@example.com", password=SecretStr("x"), retries=-1)

    def test_proxy_override_valid(self):
        b = VGGLoginBody(
            profile_id="p1",
            email="user@example.com",
            password=SecretStr("x"),
            proxy_override="http://user:pass@127.0.0.1:8080",
        )
        self.assertEqual(b.proxy_override, "http://user:pass@127.0.0.1:8080")

    def test_proxy_override_invalid(self):
        with self.assertRaises(SchemaValidationError):
            VGGLoginBody(
                profile_id="p1",
                email="user@example.com",
                password=SecretStr("x"),
                proxy_override="bad-proxy",
            )


class TestVGGCheckoutBody(unittest.TestCase):
    def setUp(self):
        self.listing = ListingInfo(
            url="https://example.com",
            listing_id="10025730781",
            event_id="155368481",
            category_id="11655",
            min_price=870,
            ticket_quantity=2,
        )
        self.common = dict(
            email="buyer@example.com",
            password=SecretStr("p@ssw0rd"),
            profile_tag="CHECKOUT_TAG",
            retries=0,
        )

    def test_valid_checkout_body(self):
        body = VGGCheckoutBody(
            last_four_digits="4242",
            listing_info=self.listing,
            **self.common,
        )
        self.assertEqual(body.last_four_digits, "4242")
        self.assertEqual(body.listing_info.ticket_quantity, 2)
        self.assertIsNone(body.profile_id)
        self.assertEqual(body.profile_tag, "CHECKOUT_TAG")

    def test_last_four_digits_wrong_length_fails(self):
        with self.assertRaises(ValidationError):
            VGGCheckoutBody(last_four_digits="123", listing_info=self.listing, **self.common)
        with self.assertRaises(ValidationError):
            VGGCheckoutBody(last_four_digits="12345", listing_info=self.listing, **self.common)

    def test_last_four_digits_any_4_chars_allowed(self):
        # Schema allows any 4 chars; digits-only not enforced here
        body = VGGCheckoutBody(last_four_digits="ABCD", listing_info=self.listing, **self.common)
        self.assertEqual(body.last_four_digits, "ABCD")

    def test_listing_info_required(self):
        with self.assertRaises(ValidationError):
            VGGCheckoutBody(last_four_digits="4242", **self.common)  # type: ignore[arg-type]

    def test_proxy_override_validation(self):
        ok = VGGCheckoutBody(
            last_four_digits="4242",
            listing_info=self.listing,
            proxy_override="127.0.0.1:8080",
            **self.common,
        )
        self.assertEqual(ok.proxy_override, "127.0.0.1:8080")

        with self.assertRaises(SchemaValidationError):
            VGGCheckoutBody(
                last_four_digits="4242",
                listing_info=self.listing,
                proxy_override="::invalid::",
                **self.common,
            )


if __name__ == "__main__":
    unittest.main()
