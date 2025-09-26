import unittest
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.schemas.pydantic.multilogin.proxy_utils import parse_proxy_to_mlx


class TestParseProxyToMlx(unittest.TestCase):
    # ----- dict inputs -----

    def test_valid_dict_http(self):
        result = parse_proxy_to_mlx({
            "host": "127.0.0.1",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "type": "http"
        })
        self.assertEqual(result, {
            "host": "127.0.0.1",
            "type": "http",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "save_traffic": False
        })

    def test_valid_dict_socks5(self):
        result = parse_proxy_to_mlx({
            "host": "127.0.0.1",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "type": "socks5"
        })
        self.assertEqual(result, {
            "host": "127.0.0.1",
            "type": "socks5",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "save_traffic": False
        })

    def test_valid_dict_default_type(self):
        result = parse_proxy_to_mlx({
            "host": "127.0.0.1",
            "port": 8080,
            "username": "user",
            "password": "pass"
        })
        self.assertEqual(result["type"], "http")

    def test_valid_dict_type_https_normalized(self):
        result = parse_proxy_to_mlx({
            "host": "127.0.0.1",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "type": "https"
        })
        self.assertEqual(result["type"], "http")

    def test_valid_dict_with_save_traffic_true(self):
        result = parse_proxy_to_mlx({
            "host": "127.0.0.1",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "save_traffic": True
        })
        self.assertTrue(result["save_traffic"])

    def test_valid_dict_with_save_traffic_false(self):
        result = parse_proxy_to_mlx({
            "host": "127.0.0.1",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "save_traffic": False
        })
        self.assertFalse(result["save_traffic"])

    def test_valid_dict_with_extra_keys(self):
        result = parse_proxy_to_mlx({
            "host": "127.0.0.1",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "extra": "ignored"
        })
        self.assertEqual(result["host"], "127.0.0.1")

    def test_invalid_dict_missing_host(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "port": 8080,
                "username": "user",
                "password": "pass"
            })

    def test_invalid_dict_missing_port(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "127.0.0.1",
                "username": "user",
                "password": "pass"
            })

    def test_invalid_dict_missing_username(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "127.0.0.1",
                "port": 8080,
                "password": "pass"
            })

    def test_invalid_dict_missing_password(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "127.0.0.1",
                "port": 8080,
                "username": "user"
            })

    def test_invalid_dict_empty_host(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "",
                "port": 8080,
                "username": "user",
                "password": "pass"
            })

    def test_invalid_dict_empty_username(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "127.0.0.1",
                "port": 8080,
                "username": "",
                "password": "pass"
            })

    def test_invalid_dict_empty_password(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "127.0.0.1",
                "port": 8080,
                "username": "user",
                "password": ""
            })

    def test_invalid_dict_bad_port_type(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "127.0.0.1",
                "port": "abc",
                "username": "user",
                "password": "pass"
            })

    def test_invalid_dict_port_low(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "127.0.0.1",
                "port": 0,
                "username": "user",
                "password": "pass"
            })

    def test_invalid_dict_port_high(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "127.0.0.1",
                "port": 65536,
                "username": "user",
                "password": "pass"
            })

    def test_invalid_dict_bad_type(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx({
                "host": "127.0.0.1",
                "port": 8080,
                "username": "user",
                "password": "pass",
                "type": "ftp"
            })

    # ----- colon style strings -----

    def test_valid_string_colon(self):
        result = parse_proxy_to_mlx("127.0.0.1:8080:user:pass")
        self.assertEqual(result, {
            "host": "127.0.0.1",
            "type": "http",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "save_traffic": False
        })

    def test_valid_string_colon_with_spaces(self):
        result = parse_proxy_to_mlx(" 127.0.0.1 : 8080 : user : pass ")
        self.assertEqual(result["host"], "127.0.0.1")
        self.assertEqual(result["port"], 8080)
        self.assertEqual(result["username"], "user")
        self.assertEqual(result["password"], "pass")

    def test_valid_string_colon_with_extra_parts(self):
        result = parse_proxy_to_mlx("127.0.0.1:8080:user:pass:extra")
        self.assertEqual(result["password"], "pass")

    def test_invalid_string_colon_missing_parts(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("127.0.0.1:8080:user")

    def test_invalid_string_colon_non_digit_port(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("127.0.0.1:abc:user:pass")

    def test_invalid_string_colon_empty_host(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx(":8080:user:pass")

    def test_invalid_string_colon_empty_port(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("127.0.0.1::user:pass")

    def test_invalid_string_colon_empty_user(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("127.0.0.1:8080::pass")

    def test_invalid_string_colon_empty_password(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("127.0.0.1:8080:user:")

    def test_invalid_string_colon_port_low(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("127.0.0.1:0:user:pass")

    def test_invalid_string_colon_port_high(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("127.0.0.1:65536:user:pass")

    # ----- URL style strings -----

    def test_valid_string_url_no_scheme(self):
        result = parse_proxy_to_mlx("user:pass@127.0.0.1:8080")
        self.assertEqual(result, {
            "host": "127.0.0.1",
            "type": "http",
            "port": 8080,
            "username": "user",
            "password": "pass",
            "save_traffic": False
        })

    def test_valid_string_url_http(self):
        result = parse_proxy_to_mlx("http://user:pass@127.0.0.1:8080")
        self.assertEqual(result["type"], "http")

    def test_valid_string_url_https(self):
        result = parse_proxy_to_mlx("https://user:pass@127.0.0.1:8080")
        self.assertEqual(result["type"], "http")

    def test_valid_string_url_socks(self):
        result = parse_proxy_to_mlx("socks://user:pass@127.0.0.1:8080")
        self.assertEqual(result["type"], "socks5")

    def test_valid_string_url_socks5(self):
        result = parse_proxy_to_mlx("socks5://user:pass@127.0.0.1:8080")
        self.assertEqual(result["type"], "socks5")

    def test_valid_string_url_with_spaces(self):
        result = parse_proxy_to_mlx(" http://user:pass@127.0.0.1:8080 ")
        self.assertEqual(result["host"], "127.0.0.1")

    def test_valid_string_url_with_default_save_traffic_true(self):
        result = parse_proxy_to_mlx("http://user:pass@127.0.0.1:8080", default_save_traffic=True)
        self.assertTrue(result["save_traffic"])

    def test_invalid_string_url_missing_host(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("http://user:pass@:8080")

    def test_invalid_string_url_missing_port(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("http://user:pass@127.0.0.1")

    def test_invalid_string_url_missing_username(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("http://:pass@127.0.0.1:8080")

    def test_invalid_string_url_missing_password(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("http://user:@127.0.0.1:8080")

    def test_invalid_string_url_bad_scheme(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("ftp://user:pass@127.0.0.1:8080")

    def test_invalid_string_url_port_low(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("http://user:pass@127.0.0.1:0")

    def test_invalid_string_url_port_high(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("http://user:pass@127.0.0.1:65536")

    def test_invalid_string_url_invalid_format(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("not-a-proxy")

    def test_invalid_non_string_non_dict(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx(123)

    def test_invalid_empty_string(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_mlx("")


if __name__ == "__main__":
    unittest.main()
