import unittest
import uuid
from pydantic import SecretStr
from src.error_handling.logging.response_types.script_status_response import ScriptStatusResponse
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.schemas.pydantic.script_schemas import VGGLoginBody, VGGCheckoutBody, ListingInfo
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.script_model_mapper import ScriptModelMapper  


class TestScriptModelMapper(unittest.TestCase):
    def setUp(self):
        self.script_uuid = uuid.uuid4()
        self.profile_uuid = uuid.uuid4()
        self.profile_name = "test_profile"
        self.email = "test@example.com"
        self.password = SecretStr("password123")
        self.last_four = "4242"
        self.cvv = "123"
        # min_price & ticket_quantity are strings per schema
        self.listing_info = ListingInfo(
            url="https://example.com/listing",
            listing_id="10025730781",
            event_id="155368481",
            category_id="11655",
            min_price="870",
            ticket_quantity="2",
        )
        self.login_model = VGGLoginBody(
            script_uuid=self.script_uuid,
            profile_uuid=self.profile_uuid,
            profile_name=self.profile_name,
            email=self.email,
            password=self.password,
        )
        self.checkout_model = VGGCheckoutBody(
            script_uuid=self.script_uuid,
            profile_uuid=self.profile_uuid,
            profile_name=self.profile_name,
            email=self.email,
            password=self.password,
            last_four_digits=self.last_four,
            cvv=self.cvv,
            listing_info=self.listing_info,
        )

    def test_init_login(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_LOGIN, self.login_model)
        self.assertEqual(mapper.script_type, BrowserScriptTypes.VGG_LOGIN)
        self.assertEqual(mapper.model, self.login_model)

    def test_init_checkout(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_CHECKOUT, self.checkout_model)
        self.assertEqual(mapper.script_type, BrowserScriptTypes.VGG_CHECKOUT)
        self.assertEqual(mapper.model, self.checkout_model)

    def test_str_script_type_login(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_LOGIN, self.login_model)
        self.assertEqual(mapper.str_script_type(), "VGG_LOGIN")

    def test_str_script_type_checkout(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_CHECKOUT, self.checkout_model)
        self.assertEqual(mapper.str_script_type(), "VGG_CHECKOUT")

    def test_create_status_response_login(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_LOGIN, self.login_model)
        status = mapper.create_status_response()
        self.assertEqual(status.script_type, "VGG_LOGIN")
        self.assertEqual(status.script_uuid, str(self.script_uuid))
        self.assertEqual(status.profile_uuid, str(self.profile_uuid))
        self.assertEqual(status.profile_name, self.profile_name)
        self.assertEqual(status.email, self.email)
        self.assertIsNone(status.extra)
        self.assertIsNone(status.current_status)
        self.assertIsNone(status.retry_number)

    def test_create_status_response_checkout(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_CHECKOUT, self.checkout_model)
        status = mapper.create_status_response()
        self.assertEqual(status.script_type, "VGG_CHECKOUT")
        self.assertEqual(status.script_uuid, str(self.script_uuid))
        self.assertEqual(status.profile_uuid, str(self.profile_uuid))
        self.assertEqual(status.profile_name, self.profile_name)
        self.assertEqual(status.email, self.email)
        self.assertIsNone(status.current_status)
        self.assertIsNone(status.retry_number)
        expected_extra = {
            "listing_info": {
                "url": str(self.listing_info.url),
                "listing_id": self.listing_info.listing_id,
                "event_id": self.listing_info.event_id,
                "min_price": self.listing_info.min_price,              # strings
                "ticket_quantity": self.listing_info.ticket_quantity,  # strings
            },
            "last_four_digits": self.last_four,
        }
        self.assertEqual(status.extra, expected_extra)

    def test_create_status_response_mismatch_no_error(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_CHECKOUT, self.login_model)
        status = mapper.create_status_response()
        self.assertEqual(status.script_type, "VGG_CHECKOUT")
        self.assertEqual(status.script_uuid, str(self.script_uuid))
        self.assertEqual(status.profile_uuid, str(self.profile_uuid))
        self.assertEqual(status.profile_name, self.profile_name)
        self.assertEqual(status.email, self.email)
        self.assertIsNone(status.extra)

    def test_return_script_args_login(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_LOGIN, self.login_model)
        args = mapper.return_script_args()
        self.assertEqual(args["script_uuid"], str(self.script_uuid))
        self.assertEqual(args["profile_uuid"], str(self.profile_uuid))
        self.assertEqual(args["email"], self.email)
        self.assertEqual(args["password"], self.password.get_secret_value())

    def test_return_script_args_checkout(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_CHECKOUT, self.checkout_model)
        args = mapper.return_script_args()
        self.assertEqual(args["script_uuid"], str(self.script_uuid))
        self.assertEqual(args["profile_uuid"], str(self.profile_uuid))
        self.assertEqual(args["last_four_digits"], self.last_four)
        self.assertEqual(args["cvv"], self.cvv)
        self.assertEqual(args["email"], self.email)
        self.assertEqual(args["password"], self.password.get_secret_value())
        self.assertEqual(args["url"], str(self.listing_info.url))
        self.assertEqual(args["listing_id"], self.listing_info.listing_id)
        self.assertEqual(args["event_id"], self.listing_info.event_id)
        self.assertEqual(args["min_price"], self.listing_info.min_price)              # strings
        self.assertEqual(args["ticket_quantity"], self.listing_info.ticket_quantity)  # strings

    def test_return_script_args_mismatch_raises(self):
        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_CHECKOUT, self.login_model)
        with self.assertRaises(SchemaValidationError):
            mapper.return_script_args()

        mapper = ScriptModelMapper(BrowserScriptTypes.VGG_LOGIN, self.checkout_model)
        with self.assertRaises(SchemaValidationError):
            mapper.return_script_args()


if __name__ == "__main__":
    unittest.main()
