import unittest
from pydantic import ValidationError
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
import uuid
from src.schemas.pydantic.multilogin.script_schemas import ListingInfo, ScriptCommon, MLXVGGLoginBody, MLXVGGCheckoutBody


class TestListingInfo(unittest.TestCase):
    def test_valid(self):
        schema = ListingInfo(
            url="https://example.com",
            listing_id="123",
            event_id="456",
            min_price="100",
            ticket_quantity="2"
        )
        self.assertEqual(str(schema.url), "https://example.com/")
        self.assertEqual(schema.listing_id, "123")
        self.assertEqual(schema.event_id, "456")
        self.assertEqual(schema.min_price, "100")
        self.assertEqual(schema.ticket_quantity, "2")

    def test_invalid_url(self):
        with self.assertRaises(ValidationError):
            ListingInfo(
                url="not-a-url",
                listing_id="123",
                event_id="456",
                min_price="100",
                ticket_quantity="2"
            )

    def test_invalid_listing_id_non_numeric(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(
                url="https://example.com",
                listing_id="abc",
                event_id="456",
                min_price="100",
                ticket_quantity="2"
            )

    def test_invalid_event_id_non_numeric(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(
                url="https://example.com",
                listing_id="123",
                event_id="def",
                min_price="100",
                ticket_quantity="2"
            )

    def test_invalid_min_price_non_numeric(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(
                url="https://example.com",
                listing_id="123",
                event_id="456",
                min_price="ghi",
                ticket_quantity="2"
            )

    def test_invalid_ticket_quantity_non_numeric(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(
                url="https://example.com",
                listing_id="123",
                event_id="456",
                min_price="100",
                ticket_quantity="jkl"
            )
    
        def test_min_price_with_commas_normalizes(self):
        li = ListingInfo(
            url="https://example.com",
            listing_id="123",
            event_id="456",
            min_price="1,090",
            ticket_quantity="1",
        )
        self.assertEqual(li.min_price, "1090")

    def test_min_price_with_commas_and_spaces_normalizes(self):
        li = ListingInfo(
            url="https://example.com",
            listing_id="123",
            event_id="456",
            min_price="1, 090",
            ticket_quantity="1",
        )
        self.assertEqual(li.min_price, "1090")

    def test_invalid_min_price_non_numeric_after_clean(self):
        with self.assertRaises(SchemaValidationError):
            ListingInfo(
                url="https://example.com",
                listing_id="123",
                event_id="456",
                min_price="1,09a0",  
                ticket_quantity="1",
            )

class TestScriptCommon(unittest.TestCase):
    def test_valid(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        schema = ScriptCommon(
            script_uuid=script_id,
            folder_uuid=folder_id,
            profile_uuid=profile_id,
            email="test@example.com",
            password="secretpass"
        )
        self.assertEqual(schema.script_uuid, script_id)
        self.assertEqual(schema.folder_uuid, folder_id)
        self.assertEqual(schema.profile_uuid, profile_id)
        self.assertEqual(schema.email, "test@example.com")
        self.assertEqual(schema.password.get_secret_value(), "secretpass")
        self.assertEqual(schema.retries, 0)

    def test_valid_with_retries(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        schema = ScriptCommon(
            script_uuid=script_id,
            folder_uuid=folder_id,
            profile_uuid=profile_id,
            email="test@example.com",
            password="secretpass",
            retries=5
        )
        self.assertEqual(schema.retries, 5)

    def test_invalid_script_uuid(self):
        with self.assertRaises(ValidationError):
            ScriptCommon(
                script_uuid="not-uuid",
                folder_uuid=uuid.uuid4(),
                profile_uuid=uuid.uuid4(),
                email="test@example.com",
                password="secretpass"
            )

    def test_invalid_folder_uuid(self):
        with self.assertRaises(ValidationError):
            ScriptCommon(
                script_uuid=uuid.uuid4(),
                folder_uuid="not-uuid",
                profile_uuid=uuid.uuid4(),
                email="test@example.com",
                password="secretpass"
            )

    def test_invalid_profile_uuid(self):
        with self.assertRaises(ValidationError):
            ScriptCommon(
                script_uuid=uuid.uuid4(),
                folder_uuid=uuid.uuid4(),
                profile_uuid="not-uuid",
                email="test@example.com",
                password="secretpass"
            )

    def test_invalid_email(self):
        with self.assertRaises(ValidationError):
            ScriptCommon(
                script_uuid=uuid.uuid4(),
                folder_uuid=uuid.uuid4(),
                profile_uuid=uuid.uuid4(),
                email="invalid",
                password="secretpass"
            )

    def test_invalid_retries_negative(self):
        with self.assertRaises(ValidationError):
            ScriptCommon(
                script_uuid=uuid.uuid4(),
                folder_uuid=uuid.uuid4(),
                profile_uuid=uuid.uuid4(),
                email="test@example.com",
                password="secretpass",
                retries=-1
            )


class TestMLXVGGLoginBody(unittest.TestCase):
    def test_valid(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        schema = MLXVGGLoginBody(
            script_uuid=script_id,
            folder_uuid=folder_id,
            profile_uuid=profile_id,
            email="test@example.com",
            password="secretpass"
        )
        self.assertEqual(schema.script_uuid, script_id)
        self.assertEqual(schema.folder_uuid, folder_id)
        self.assertEqual(schema.profile_uuid, profile_id)
        self.assertEqual(schema.email, "test@example.com")
        self.assertEqual(schema.password.get_secret_value(), "secretpass")
        self.assertEqual(schema.retries, 0)

    def test_invalid_missing_field(self):
        with self.assertRaises(ValidationError):
            MLXVGGLoginBody(
                script_uuid=uuid.uuid4(),
                folder_uuid=uuid.uuid4(),
                profile_uuid=uuid.uuid4(),
                email="test@example.com"
            )  # missing password

    # Additional invalid tests can mirror ScriptCommon if needed


class TestMLXVGGCheckoutBody(unittest.TestCase):
    def test_valid(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        listing = ListingInfo(
            url="https://example.com",
            listing_id="123",
            event_id="456",
            min_price="100",
            ticket_quantity="2"
        )
        schema = MLXVGGCheckoutBody(
            script_uuid=script_id,
            folder_uuid=folder_id,
            profile_uuid=profile_id,
            email="test@example.com",
            password="secretpass",
            profile_name="testprofile",
            last_four_digits="1234",
            cvv="123",
            listing_info=listing
        )
        self.assertEqual(schema.script_uuid, script_id)
        self.assertEqual(schema.folder_uuid, folder_id)
        self.assertEqual(schema.profile_uuid, profile_id)
        self.assertEqual(schema.email, "test@example.com")
        self.assertEqual(schema.password.get_secret_value(), "secretpass")
        self.assertEqual(schema.profile_name, "testprofile")
        self.assertEqual(schema.last_four_digits, "1234")
        self.assertEqual(schema.cvv, "123")
        self.assertEqual(schema.listing_info.listing_id, "123")

    def test_invalid_last_four_short(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        listing = ListingInfo(
            url="https://example.com",
            listing_id="123",
            event_id="456",
            min_price="100",
            ticket_quantity="2"
        )
        with self.assertRaises(ValidationError):
            MLXVGGCheckoutBody(
                script_uuid=script_id,
                folder_uuid=folder_id,
                profile_uuid=profile_id,
                email="test@example.com",
                password="secretpass",
                profile_name="testprofile",
                last_four_digits="123",
                cvv="123",
                listing_info=listing
            )

    def test_invalid_last_four_long(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        listing = ListingInfo(
            url="https://example.com",
            listing_id="123",
            event_id="456",
            min_price="100",
            ticket_quantity="2"
        )
        with self.assertRaises(ValidationError):
            MLXVGGCheckoutBody(
                script_uuid=script_id,
                folder_uuid=folder_id,
                profile_uuid=profile_id,
                email="test@example.com",
                password="secretpass",
                profile_name="testprofile",
                last_four_digits="12345",
                cvv="123",
                listing_info=listing
            )

    def test_invalid_cvv_short(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        listing = ListingInfo(
            url="https://example.com",
            listing_id="123",
            event_id="456",
            min_price="100",
            ticket_quantity="2"
        )
        with self.assertRaises(ValidationError):
            MLXVGGCheckoutBody(
                script_uuid=script_id,
                folder_uuid=folder_id,
                profile_uuid=profile_id,
                email="test@example.com",
                password="secretpass",
                profile_name="testprofile",
                last_four_digits="1234",
                cvv="12",
                listing_info=listing
            )

    def test_invalid_cvv_long(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        listing = ListingInfo(
            url="https://example.com",
            listing_id="123",
            event_id="456",
            min_price="100",
            ticket_quantity="2"
        )
        with self.assertRaises(ValidationError):
            MLXVGGCheckoutBody(
                script_uuid=script_id,
                folder_uuid=folder_id,
                profile_uuid=profile_id,
                email="test@example.com",
                password="secretpass",
                profile_name="testprofile",
                last_four_digits="1234",
                cvv="1234",
                listing_info=listing
            )

    def test_invalid_cvv_non_digits(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        listing = ListingInfo(
            url="https://example.com",
            listing_id="123",
            event_id="456",
            min_price="100",
            ticket_quantity="2"
        )
        with self.assertRaises(SchemaValidationError):
            MLXVGGCheckoutBody(
                script_uuid=script_id,
                folder_uuid=folder_id,
                profile_uuid=profile_id,
                email="test@example.com",
                password="secretpass",
                profile_name="testprofile",
                last_four_digits="1234",
                cvv="abc",
                listing_info=listing
            )

    def test_invalid_listing_info(self):
        script_id = uuid.uuid4()
        folder_id = uuid.uuid4()
        profile_id = uuid.uuid4()
        with self.assertRaises(ValidationError):
            MLXVGGCheckoutBody(
                script_uuid=script_id,
                folder_uuid=folder_id,
                profile_uuid=profile_id,
                email="test@example.com",
                password="secretpass",
                profile_name="testprofile",
                last_four_digits="1234",
                cvv="123",
                listing_info="not-listing"
            )


if __name__ == "__main__":
    unittest.main()