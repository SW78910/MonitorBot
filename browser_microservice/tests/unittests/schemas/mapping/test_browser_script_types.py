import unittest
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.schemas.mapping.browser_script_types import BrowserScriptTypes


class TestBrowserScriptTypes(unittest.TestCase):
    def test_from_str_valid_values(self):
        self.assertEqual(BrowserScriptTypes.from_str("VGG_LOGIN"), BrowserScriptTypes.VGG_LOGIN)
        self.assertEqual(BrowserScriptTypes.from_str("vgg_login"), BrowserScriptTypes.VGG_LOGIN)
        self.assertEqual(BrowserScriptTypes.from_str("  VGG_LOGIN  "), BrowserScriptTypes.VGG_LOGIN)

        self.assertEqual(BrowserScriptTypes.from_str("VGG_CHECKOUT"), BrowserScriptTypes.VGG_CHECKOUT)
        self.assertEqual(BrowserScriptTypes.from_str("vgg_checkout"), BrowserScriptTypes.VGG_CHECKOUT)
        self.assertEqual(BrowserScriptTypes.from_str("\tVGG_CHECKOUT\n"), BrowserScriptTypes.VGG_CHECKOUT)

    def test_from_str_non_string_raises(self):
        with self.assertRaises(SchemaValidationError) as cm:
            BrowserScriptTypes.from_str(123)  # type: ignore[arg-type]
        self.assertIn("expected string, got int", str(cm.exception))

    def test_from_str_unknown_value_raises(self):
        with self.assertRaises(SchemaValidationError) as cm:
            BrowserScriptTypes.from_str("totally-unknown")
        self.assertIn("Unknown BrowserScriptTypes value", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
