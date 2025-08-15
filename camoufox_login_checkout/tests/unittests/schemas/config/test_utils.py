import unittest
import datetime as dt

from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from schemas.config.utils import (
    _luhn_ok,
    _validate_exp_date,
    _validate_proxy_format,
)


class TestLuhnOk(unittest.TestCase):
    def test_valid_cards_various_lengths(self):
        # Known-good test numbers (public test PANs)
        valid = [
            "4222222222222",         # Visa 13
            "30569309025904",        # Diners 14
            "378282246310005",       # Amex 15
            "4111111111111111",      # Visa 16
            "5555555555554444",      # MasterCard 16
            "6011111111111117",      # Discover 16
            "  4111 1111 1111 1111 ",# with spaces
        ]
        for pan in valid:
            with self.subTest(pan=pan):
                self.assertTrue(_luhn_ok(pan))

    def test_invalid_cards(self):
        invalid = [
            "4111111111111112",  # fails Luhn
            "12345678901",       # too short (<12)
            "9" * 25,            # too long (>19)
            "abcdefg",           # no digits
        ]
        for pan in invalid:
            with self.subTest(pan=pan):
                self.assertFalse(_luhn_ok(pan))


class TestValidateExpDate(unittest.TestCase):
    def test_valid_future_dates(self):
        # Far future with 2-digit and 4-digit years
        for exp in ["12/99", "11/2099"]:
            with self.subTest(exp=exp):
                _validate_exp_date(exp)  # should NOT raise

    def test_valid_current_month(self):
        now = dt.datetime.utcnow()
        exp = f"{now.month:02d}/{now.year}"
        _validate_exp_date(exp)  # should NOT raise for current month/year

    def test_invalid_formats(self):
        bad = [
            "13/26", "00/26", "1/26", "12-26", "1226", "12/2", "", "ab/cd", "  13/2020  ",
        ]
        for exp in bad:
            with self.subTest(exp=exp):
                with self.assertRaises(SchemaValidationError):
                    _validate_exp_date(exp)

    def test_expired_date(self):
        with self.assertRaises(SchemaValidationError):
            _validate_exp_date("01/2000")


class TestValidateProxyFormat(unittest.TestCase):
    def test_valid_minimal_and_common_forms(self):
        valids = [
            "example.com:80",
            "93.184.216.34:8080",
            "93.184.216.34:8080:user:pass",          # ISP colon-creds
            "user:pass@example.com:3128",            # user:pass@host:port (no scheme)
            "http://example.com:80",
            "http://user:pass@example.com:8080",
            "socks5://93.184.216.34:1080",
            "[2001:db8::1]:1080",                    # IPv6
            "  http://example.com:8080  ",           # with spaces
            "example.com:1",                          # lower bound
            "example.com:65535",                      # upper bound
        ]
        for px in valids:
            with self.subTest(proxy=px):
                _validate_proxy_format(px)  # should NOT raise

    def test_invalid_missing_or_bad_port(self):
        bad = [
            "hostonly",
            "example.com",               # no port
            "user:pass@example.com",     # missing :port
            "example.com:0",             # out of range
            "example.com:65536",         # out of range
            "[2001:db8::1]",             # IPv6 without port
            "http://:8080",              # missing host
            "   ",                        # empty after strip
        ]
        for px in bad:
            with self.subTest(proxy=px):
                with self.assertRaises(SchemaValidationError):
                    _validate_proxy_format(px)


if __name__ == "__main__":
    unittest.main()
