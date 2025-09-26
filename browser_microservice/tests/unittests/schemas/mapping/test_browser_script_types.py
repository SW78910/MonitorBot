import unittest
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError


class TestBrowserScriptTypesEnum(unittest.TestCase):
    def test_from_str_accepts_casing_and_whitespace(self):
        cases = {
            "KAMELEO_VGG_LOGIN": BrowserScriptTypes.KAMELEO_VGG_LOGIN,
            " kameleo_vgg_login ": BrowserScriptTypes.KAMELEO_VGG_LOGIN,
            "Kameleo_VGG_Login": BrowserScriptTypes.KAMELEO_VGG_LOGIN,
            "KAMELEO_VGG_CHECKOUT": BrowserScriptTypes.KAMELEO_VGG_CHECKOUT,
            "multilogin_vgg_login": BrowserScriptTypes.MULTILOGIN_VGG_LOGIN,
            "  MULTILOGIN_VGG_CHECKOUT  ": BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT,
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(BrowserScriptTypes.from_str(raw), expected)

    def test_from_str_raises_on_non_string(self):
        with self.assertRaises(SchemaValidationError):
            BrowserScriptTypes.from_str(123)  # type: ignore[arg-type]

    def test_from_str_raises_on_unknown_value(self):
        with self.assertRaises(SchemaValidationError):
            BrowserScriptTypes.from_str("totally-unknown-value")
