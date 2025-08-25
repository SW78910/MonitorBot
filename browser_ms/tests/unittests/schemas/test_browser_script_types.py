import unittest
from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from schemas.browser_script_types import BrowserScriptTypes


class TestBrowserScriptTypes(unittest.TestCase):
    def test_enum_member_value(self):
        self.assertEqual(BrowserScriptTypes.PROFILE_LOGIN_SAVER.value, "profile_login_saver")

    def test_from_str_valid_exact(self):
        member = BrowserScriptTypes.from_str("profile_login_saver")
        self.assertIs(member, BrowserScriptTypes.PROFILE_LOGIN_SAVER)

    def test_from_str_valid_case_insensitive(self):
        member = BrowserScriptTypes.from_str("PROFILE_LOGIN_SAVER")
        self.assertIs(member, BrowserScriptTypes.PROFILE_LOGIN_SAVER)

    def test_from_str_valid_with_whitespace(self):
        member = BrowserScriptTypes.from_str("  profile_login_saver  ")
        self.assertIs(member, BrowserScriptTypes.PROFILE_LOGIN_SAVER)

    def test_from_str_invalid_type_raises(self):
        with self.assertRaises(SchemaValidationError) as ctx:
            BrowserScriptTypes.from_str(123)  # type: ignore[arg-type]
        self.assertIn("expected string", str(ctx.exception).lower())

    def test_from_str_unknown_value_raises(self):
        with self.assertRaises(SchemaValidationError) as ctx:
            BrowserScriptTypes.from_str("does_not_exist")
        self.assertIn("unknown browserscripttypes value", str(ctx.exception).lower())

    def test_from_str_returns_enum_instance(self):
        member = BrowserScriptTypes.from_str("profile_login_saver")
        self.assertIsInstance(member, BrowserScriptTypes)

    def test_direct_enum_lookup_matches_from_str(self):
        # Ensure parity with native Enum value lookup
        native = BrowserScriptTypes("profile_login_saver")
        via_method = BrowserScriptTypes.from_str("profile_login_saver")
        self.assertIs(native, via_method)


if __name__ == "__main__":
    unittest.main()
