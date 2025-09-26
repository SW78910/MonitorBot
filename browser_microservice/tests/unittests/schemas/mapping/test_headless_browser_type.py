import unittest
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError


class TestHeadlessBrowserTypeEnum(unittest.TestCase):
    def test_from_str_accepts_casing_and_whitespace(self):
        cases = {
            "KAMELEO": HeadlessBrowserType.KAMELEO,
            " kameleo ": HeadlessBrowserType.KAMELEO,
            "KaMeLeO": HeadlessBrowserType.KAMELEO,
            "MULTILOGIN": HeadlessBrowserType.MULTILOGIN,
            " multilogin ": HeadlessBrowserType.MULTILOGIN,
            "MuLtIlOgIn": HeadlessBrowserType.MULTILOGIN,
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(HeadlessBrowserType.from_str(raw), expected)

    def test_from_str_raises_on_non_string(self):
        with self.assertRaises(SchemaValidationError):
            HeadlessBrowserType.from_str(None)  # type: ignore[arg-type]

    def test_from_str_raises_on_unknown_value(self):
        with self.assertRaises(SchemaValidationError):
            HeadlessBrowserType.from_str("unknown-browser")
