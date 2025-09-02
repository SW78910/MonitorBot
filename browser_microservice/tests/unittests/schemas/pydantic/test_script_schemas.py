import unittest
from pydantic import ValidationError, SecretStr, HttpUrl
import uuid
import re
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.schemas.pydantic.script_schemas import ListingInfo, ScriptCommon, VGGLoginBody, VGGCheckoutBody


class TestListingInfo(unittest.TestCase):
    def test_valid(self):
        li = ListingInfo(
            url=HttpUrl("https://example.com/listing/10025730781"),
            listing_id="10025730781",
            event_id="155368481",
            category_id="11655",
            min_price=870,
            ticket_quantity=2
        )
        self.assertEqual(str(li.url), "https://example.com/listing/10025730781")
        self.assertEqual(li.listing_id, "10025730781")
        self.assertEqual(li.event_id, "155368481")
        self.assertEqual(li.category_id, "11655")
        self.assertEqual(li.min_price, 870)
        self.assertEqual(li.ticket_quantity, 2)

    def test_min_price_zero(self):
        li = ListingInfo(
            url=HttpUrl("https://example.com"),
            listing_id="123",
            event_id="456",
            category_id="789",
            min_price=0,
            ticket_quantity=1
        )
        self.assertEqual(li.min_price, 0)

    def test_ticket_quantity_one(self):
        li = ListingInfo(
            url=HttpUrl("https://example.com"),
            listing_id="123",
            event_id="456",
            category_id="789",
            min_price=100,
            ticket_quantity=1
        )
        self.assertEqual(li.ticket_quantity, 1)

    def test_invalid_min_price_negative(self):
        with self.assertRaises(ValidationError):
            ListingInfo(
                url=HttpUrl("https://example.com"),
                listing_id="123",
                event_id="456",
                category_id="789",
                min_price=-1,
                ticket_quantity=1
            )

    def test_invalid_ticket_quantity_zero(self):
        with self.assertRaises(ValidationError):
            ListingInfo(
                url=HttpUrl("https://example.com"),
                listing_id="123",
                event_id="456",
                category_id="789",
                min_price=0,
                ticket_quantity=0
            )

    def test_invalid_non_numeric_listing_id(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(
                url=HttpUrl("https://example.com"),
                listing_id="abc",
                event_id="456",
                category_id="789",
                min_price=0,
                ticket_quantity=1
            )

    def test_invalid_non_numeric_event_id(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(
                url=HttpUrl("https://example.com"),
                listing_id="123",
                event_id="def",
                category_id="789",
                min_price=0,
                ticket_quantity=1
            )

    def test_invalid_non_numeric_category_id(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(
                url=HttpUrl("https://example.com"),
                listing_id="123",
                event_id="456",
                category_id="ghi",
                min_price=0,
                ticket_quantity=1
            )


class TestScriptCommon(unittest.TestCase):
    def test_minimal_valid(self):
        sc = ScriptCommon(
            profile_uuid=uuid.uuid4(),
            profile_name="test_profile",
            email="test@example.com",
            password=SecretStr("password123")
        )
        self.assertEqual(sc.retries, 0)

    def test_with_retries(self):
        sc = ScriptCommon(
            profile_uuid=uuid.uuid4(),
            profile_name="test_profile",
            email="test@example.com",
            password=SecretStr("password123"),
            retries=3
        )
        self.assertEqual(sc.retries, 3)

    def test_invalid_retries_negative(self):
        with self.assertRaises(ValidationError):
            ScriptCommon(
                profile_uuid=uuid.uuid4(),
                profile_name="test_profile",
                email="test@example.com",
                password=SecretStr("password123"),
                retries=-1
            )

    def test_invalid_email(self):
        with self.assertRaises(ValidationError):
            ScriptCommon(
                profile_uuid=uuid.uuid4(),
                profile_name="test_profile",
                email="invalid",
                password=SecretStr("password123")
            )

    def test_empty_profile_name(self):
        sc = ScriptCommon(
            profile_uuid=uuid.uuid4(),
            profile_name="",
            email="test@example.com",
            password=SecretStr("password123")
        )
        self.assertEqual(sc.profile_name, "")


class TestVGGLoginBody(unittest.TestCase):
    def test_valid(self):
        lb = VGGLoginBody(
            profile_uuid=uuid.uuid4(),
            profile_name="test_profile",
            email="test@example.com",
            password=SecretStr("password123")
        )
        self.assertEqual(lb.retries, 0)

    def test_valid_with_retries(self):
        lb = VGGLoginBody(
            profile_uuid=uuid.uuid4(),
            profile_name="test_profile",
            email="test@example.com",
            password=SecretStr("password123"),
            retries=2
        )
        self.assertEqual(lb.retries, 2)


class TestVGGCheckoutBody(unittest.TestCase):
    def setUp(self):
        self.listing_info = ListingInfo(
            url=HttpUrl("https://example.com/listing/10025730781"),
            listing_id="10025730781",
            event_id="155368481",
            category_id="11655",
            min_price=870,
            ticket_quantity=2
        )

    def test_valid(self):
        cb = VGGCheckoutBody(
            profile_uuid=uuid.uuid4(),
            profile_name="test_profile",
            email="test@example.com",
            password=SecretStr("password123"),
            last_four_digits="4242",
            cvv="123",
            listing_info=self.listing_info
        )
        self.assertEqual(cb.last_four_digits, "4242")
        self.assertEqual(cb.cvv, "123")
        self.assertEqual(cb.listing_info, self.listing_info)
        self.assertEqual(cb.retries, 0)

    def test_valid_with_retries(self):
        cb = VGGCheckoutBody(
            profile_uuid=uuid.uuid4(),
            profile_name="test_profile",
            email="test@example.com",
            password=SecretStr("password123"),
            last_four_digits="4242",
            cvv="123",
            listing_info=self.listing_info,
            retries=1
        )
        self.assertEqual(cb.retries, 1)

    def test_invalid_last_four_short(self):
        with self.assertRaises(ValidationError):
            VGGCheckoutBody(
                profile_uuid=uuid.uuid4(),
                profile_name="test_profile",
                email="test@example.com",
                password=SecretStr("password123"),
                last_four_digits="123",
                cvv="123",
                listing_info=self.listing_info
            )

    def test_invalid_last_four_long(self):
        with self.assertRaises(ValidationError):
            VGGCheckoutBody(
                profile_uuid=uuid.uuid4(),
                profile_name="test_profile",
                email="test@example.com",
                password=SecretStr("password123"),
                last_four_digits="12345",
                cvv="123",
                listing_info=self.listing_info
            )

    def test_invalid_cvv_short(self):
        with self.assertRaises(ValidationError):
            VGGCheckoutBody(
                profile_uuid=uuid.uuid4(),
                profile_name="test_profile",
                email="test@example.com",
                password=SecretStr("password123"),
                last_four_digits="4242",
                cvv="12",
                listing_info=self.listing_info
            )

    def test_invalid_cvv_long(self):
        with self.assertRaises(ValidationError):
            VGGCheckoutBody(
                profile_uuid=uuid.uuid4(),
                profile_name="test_profile",
                email="test@example.com",
                password=SecretStr("password123"),
                last_four_digits="4242",
                cvv="1234",
                listing_info=self.listing_info
            )

    def test_invalid_cvv_non_digit(self):
        with self.assertRaises(SchemaValidationError):
            VGGCheckoutBody(
                profile_uuid=uuid.uuid4(),
                profile_name="test_profile",
                email="test@example.com",
                password=SecretStr("password123"),
                last_four_digits="4242",
                cvv="abc",
                listing_info=self.listing_info
            )


if __name__ == "__main__":
    unittest.main()