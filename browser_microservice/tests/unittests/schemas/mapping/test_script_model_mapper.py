import unittest
import uuid
from pydantic import SecretStr
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.error_handling.logging.response_types.script_status_response import ScriptStatusResponse
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.schemas.pydantic.kameleo.script_schemas import (
    KameleoVGGLoginBody,
    KameleoVGGCheckoutBody,
    ListingInfo as KameleoListingInfo,
)
from src.schemas.pydantic.multilogin.script_schemas import (
    MLXVGGLoginBody,
    MLXVGGCheckoutBody,
    ListingInfo as MLXListingInfo,
)
from src.schemas.mapping.script_model_mapper import ScriptModelMapper


class TestScriptModelMapperNew(unittest.TestCase):
    def setUp(self):
        # Common primitives
        self.script_uuid = uuid.uuid4()
        self.profile_uuid = uuid.uuid4()
        self.folder_uuid = uuid.uuid4()
        self.email = "test@example.com"
        self.password = SecretStr("password123")
        self.profile_name = "test_profile"
        self.last_four = "4242"
        self.cvv = "123"

        # We'll avoid assuming the enum member name and just take the first available.
        # Tests only rely on consistent usage of the chosen member.
        self.headless = list(HeadlessBrowserType)[0]

        # Listing info (numeric strings per schema)
        self.k_listing = KameleoListingInfo(
            url="https://example.com/listing",
            listing_id="10025730781",
            event_id="155368481",
            min_price="870",
            ticket_quantity="2",
        )
        self.m_listing = MLXListingInfo(
            url="https://example.com/listing",
            listing_id="10025730781",
            event_id="155368481",
            min_price="870",
            ticket_quantity="2",
        )

        # Valid models
        self.k_login = KameleoVGGLoginBody(
            script_uuid=self.script_uuid,
            profile_uuid=self.profile_uuid,
            email=self.email,
            password=self.password,
        )
        self.k_checkout = KameleoVGGCheckoutBody(
            script_uuid=self.script_uuid,
            profile_uuid=self.profile_uuid,
            email=self.email,
            password=self.password,
            profile_name=self.profile_name,
            last_four_digits=self.last_four,
            cvv=self.cvv,
            listing_info=self.k_listing,
        )
        self.m_login = MLXVGGLoginBody(
            script_uuid=self.script_uuid,
            folder_uuid=self.folder_uuid,
            profile_uuid=self.profile_uuid,
            email=self.email,
            password=self.password,
        )
        self.m_checkout = MLXVGGCheckoutBody(
            script_uuid=self.script_uuid,
            folder_uuid=self.folder_uuid,
            profile_uuid=self.profile_uuid,
            email=self.email,
            password=self.password,
            profile_name=self.profile_name,
            last_four_digits=self.last_four,
            cvv=self.cvv,
            listing_info=self.m_listing,
        )

    # ---------- create_status_response tests ----------

    def test_status_response_kameleo_login_has_no_extra(self):
        mapper = ScriptModelMapper(
            BrowserScriptTypes.KAMELEO_VGG_LOGIN, self.headless, self.k_login
        )
        status = mapper.create_status_response()
        self.assertIsInstance(status, ScriptStatusResponse)
        self.assertEqual(status.script_type, BrowserScriptTypes.KAMELEO_VGG_LOGIN.value)
        self.assertEqual(status.headless_browser_type, self.headless)
        self.assertEqual(status.script_uuid, str(self.script_uuid))
        self.assertEqual(status.profile_uuid, str(self.profile_uuid))
        self.assertEqual(status.email, self.email)
        self.assertIsNone(status.extra)

    def test_status_response_kameleo_checkout_has_expected_extra(self):
        mapper = ScriptModelMapper(
            BrowserScriptTypes.KAMELEO_VGG_CHECKOUT, self.headless, self.k_checkout
        )
        status = mapper.create_status_response()
        self.assertEqual(status.script_type, BrowserScriptTypes.KAMELEO_VGG_CHECKOUT.value)
        self.assertEqual(status.headless_browser_type, self.headless)
        expected_extra = {
            "listing_info": {
                "url": str(self.k_listing.url),
                "listing_id": self.k_listing.listing_id,
                "event_id": self.k_listing.event_id,
                "min_price": self.k_listing.min_price,
                "ticket_quantity": self.k_listing.ticket_quantity,
            },
            "last_four_digits": self.last_four,
        }
        self.assertEqual(status.extra, expected_extra)

    def test_status_response_multilogin_login_has_no_extra(self):
        mapper = ScriptModelMapper(
            BrowserScriptTypes.MULTILOGIN_VGG_LOGIN, self.headless, self.m_login
        )
        status = mapper.create_status_response()
        self.assertEqual(status.script_type, BrowserScriptTypes.MULTILOGIN_VGG_LOGIN.value)
        self.assertEqual(status.headless_browser_type, self.headless)
        self.assertEqual(status.script_uuid, str(self.script_uuid))
        self.assertEqual(status.profile_uuid, str(self.profile_uuid))
        self.assertEqual(status.email, self.email)
        self.assertIsNone(status.extra)

    def test_status_response_multilogin_checkout_has_expected_extra(self):
        mapper = ScriptModelMapper(
            BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT, self.headless, self.m_checkout
        )
        status = mapper.create_status_response()
        self.assertEqual(status.script_type, BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT.value)
        self.assertEqual(status.headless_browser_type, self.headless)
        expected_extra = {
            "listing_info": {
                "url": str(self.m_listing.url),
                "listing_id": self.m_listing.listing_id,
                "event_id": self.m_listing.event_id,
                "min_price": self.m_listing.min_price,
                "ticket_quantity": self.m_listing.ticket_quantity,
            },
            "last_four_digits": self.last_four,
        }
        self.assertEqual(status.extra, expected_extra)

    def test_status_response_script_type_model_mismatch_does_not_crash(self):
        """
        create_status_response() determines 'extra' based on the model class,
        not the script type. It should still succeed, and 'extra' should only
        appear for checkout models.
        """
        # Script type says CHECKOUT, but model is LOGIN -> no extra
        mapper = ScriptModelMapper(
            BrowserScriptTypes.KAMELEO_VGG_CHECKOUT, self.headless, self.k_login
        )
        status = mapper.create_status_response()
        self.assertEqual(status.script_type, BrowserScriptTypes.KAMELEO_VGG_CHECKOUT.value)
        self.assertIsNone(status.extra)

        # Script type says LOGIN, but model is CHECKOUT -> has extra
        mapper2 = ScriptModelMapper(
            BrowserScriptTypes.MULTILOGIN_VGG_LOGIN, self.headless, self.m_checkout
        )
        status2 = mapper2.create_status_response()
        self.assertEqual(status2.script_type, BrowserScriptTypes.MULTILOGIN_VGG_LOGIN.value)
        self.assertIsNotNone(status2.extra)
        self.assertIn("listing_info", status2.extra)

    # ---------- return_script_args tests ----------

    def test_return_args_kameleo_login(self):
        mapper = ScriptModelMapper(
            BrowserScriptTypes.KAMELEO_VGG_LOGIN, self.headless, self.k_login
        )
        args = mapper.return_script_args()
        self.assertEqual(args["script_uuid"], str(self.script_uuid))
        self.assertEqual(args["headless_browser_type"], self.headless.value)
        self.assertEqual(args["profile_uuid"], str(self.profile_uuid))
        self.assertEqual(args["email"], self.email)
        self.assertEqual(args["password"], self.password.get_secret_value())
        self.assertNotIn("folder_uuid", args)

    def test_return_args_kameleo_checkout(self):
        mapper = ScriptModelMapper(
            BrowserScriptTypes.KAMELEO_VGG_CHECKOUT, self.headless, self.k_checkout
        )
        args = mapper.return_script_args()
        self.assertEqual(args["script_uuid"], str(self.script_uuid))
        self.assertEqual(args["headless_browser_type"], self.headless.value)
        self.assertEqual(args["profile_uuid"], str(self.profile_uuid))
        self.assertEqual(args["last_four_digits"], self.last_four)
        self.assertEqual(args["cvv"], self.cvv)
        self.assertEqual(args["email"], self.email)
        self.assertEqual(args["password"], self.password.get_secret_value())
        self.assertEqual(args["url"], str(self.k_listing.url))
        self.assertEqual(args["listing_id"], self.k_listing.listing_id)
        self.assertEqual(args["event_id"], self.k_listing.event_id)
        self.assertEqual(args["min_price"], self.k_listing.min_price)
        self.assertEqual(args["ticket_quantity"], self.k_listing.ticket_quantity)
        self.assertNotIn("folder_uuid", args)

    def test_return_args_multilogin_login(self):
        mapper = ScriptModelMapper(
            BrowserScriptTypes.MULTILOGIN_VGG_LOGIN, self.headless, self.m_login
        )
        args = mapper.return_script_args()
        self.assertEqual(args["script_uuid"], str(self.script_uuid))
        self.assertEqual(args["headless_browser_type"], self.headless.value)
        self.assertEqual(args["folder_uuid"], str(self.folder_uuid))
        self.assertEqual(args["profile_uuid"], str(self.profile_uuid))
        self.assertEqual(args["email"], self.email)
        self.assertEqual(args["password"], self.password.get_secret_value())

    def test_return_args_multilogin_checkout(self):
        mapper = ScriptModelMapper(
            BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT, self.headless, self.m_checkout
        )
        args = mapper.return_script_args()
        self.assertEqual(args["script_uuid"], str(self.script_uuid))
        self.assertEqual(args["headless_browser_type"], self.headless.value)
        self.assertEqual(args["folder_uuid"], str(self.folder_uuid))
        self.assertEqual(args["profile_uuid"], str(self.profile_uuid))
        self.assertEqual(args["last_four_digits"], self.last_four)
        self.assertEqual(args["cvv"], self.cvv)
        self.assertEqual(args["email"], self.email)
        self.assertEqual(args["password"], self.password.get_secret_value())
        self.assertEqual(args["url"], str(self.m_listing.url))
        self.assertEqual(args["listing_id"], self.m_listing.listing_id)
        self.assertEqual(args["event_id"], self.m_listing.event_id)
        self.assertEqual(args["min_price"], self.m_listing.min_price)
        self.assertEqual(args["ticket_quantity"], self.m_listing.ticket_quantity)

    def test_return_args_mismatch_raises_schema_validation_error(self):
        # Same-family mismatches
        with self.assertRaises(SchemaValidationError):
            ScriptModelMapper(
                BrowserScriptTypes.KAMELEO_VGG_CHECKOUT, self.headless, self.k_login
            ).return_script_args()

        with self.assertRaises(SchemaValidationError):
            ScriptModelMapper(
                BrowserScriptTypes.KAMELEO_VGG_LOGIN, self.headless, self.k_checkout
            ).return_script_args()

        with self.assertRaises(SchemaValidationError):
            ScriptModelMapper(
                BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT, self.headless, self.m_login
            ).return_script_args()

        with self.assertRaises(SchemaValidationError):
            ScriptModelMapper(
                BrowserScriptTypes.MULTILOGIN_VGG_LOGIN, self.headless, self.m_checkout
            ).return_script_args()

        # Cross-family mismatches (Kameleo model with Multilogin script type, and vice versa)
        with self.assertRaises(SchemaValidationError):
            ScriptModelMapper(
                BrowserScriptTypes.MULTILOGIN_VGG_LOGIN, self.headless, self.k_login
            ).return_script_args()

        with self.assertRaises(SchemaValidationError):
            ScriptModelMapper(
                BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT, self.headless, self.k_checkout
            ).return_script_args()

        with self.assertRaises(SchemaValidationError):
            ScriptModelMapper(
                BrowserScriptTypes.KAMELEO_VGG_LOGIN, self.headless, self.m_login
            ).return_script_args()

        with self.assertRaises(SchemaValidationError):
            ScriptModelMapper(
                BrowserScriptTypes.KAMELEO_VGG_CHECKOUT, self.headless, self.m_checkout
            ).return_script_args()


if __name__ == "__main__":
    unittest.main()
