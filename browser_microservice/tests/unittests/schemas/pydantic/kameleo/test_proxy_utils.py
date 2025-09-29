import unittest
from src.schemas.pydantic.kameleo.proxy_utils import parse_proxy_to_choice
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from kameleo.local_api_client.models import ProxyChoice, Server


class TestParseProxyToChoice(unittest.TestCase):
    def test_string_with_credentials_http(self):
        pc = parse_proxy_to_choice("http://user:pass@127.0.0.1:8080")
        self.assertEqual(pc.value, "http")
        self.assertEqual(pc.extra.host, "127.0.0.1")
        self.assertEqual(pc.extra.port, 8080)
        self.assertEqual(pc.extra.id, "user")
        self.assertEqual(pc.extra.secret, "pass")

    def test_string_without_scheme(self):
        pc = parse_proxy_to_choice("user:pass@127.0.0.1:8080")
        self.assertEqual(pc.value, "http")
        self.assertEqual(pc.extra.host, "127.0.0.1")
        self.assertEqual(pc.extra.port, 8080)
        self.assertEqual(pc.extra.id, "user")
        self.assertEqual(pc.extra.secret, "pass")

    def test_colon_style(self):
        pc = parse_proxy_to_choice("127.0.0.1:8080:user:pass")
        self.assertEqual(pc.value, "http")
        self.assertEqual(pc.extra.host, "127.0.0.1")
        self.assertEqual(pc.extra.port, 8080)
        self.assertEqual(pc.extra.id, "user")
        self.assertEqual(pc.extra.secret, "pass")

    def test_dict_form(self):
        d = {
            "value": "http",
            "extra": {
                "host": "proxy.example.com",
                "port": 1080,
                "id": "user",
                "secret": "pass"
            }
        }
        pc = parse_proxy_to_choice(d)
        self.assertEqual(pc.value, "http")
        self.assertEqual(pc.extra.host, "proxy.example.com")
        self.assertEqual(pc.extra.port, 1080)
        self.assertEqual(pc.extra.id, "user")
        self.assertEqual(pc.extra.secret, "pass")

    def test_https_norm_to_http(self):
        pc = parse_proxy_to_choice("https://user:pass@127.0.0.1:8080")
        self.assertEqual(pc.value, "http")

    # --- Unsupported schemes must raise ---
    def test_invalid_socks_scheme_url(self):
        with self.assertRaises(SchemaValidationError) as cm:
            parse_proxy_to_choice("socks5://user:pass@127.0.0.1:1080")
        self.assertIn("scheme must be one of", str(cm.exception))

    def test_invalid_socks_scheme_alias(self):
        with self.assertRaises(SchemaValidationError) as cm:
            parse_proxy_to_choice("socks://user:pass@127.0.0.1:1080")
        self.assertIn("scheme must be one of", str(cm.exception))

    def test_invalid_ssh_scheme_url(self):
        with self.assertRaises(SchemaValidationError) as cm:
            parse_proxy_to_choice("ssh://user:pass@127.0.0.1:22")
        self.assertIn("scheme must be one of", str(cm.exception))

    # --- Invalids ---
    def test_invalid_no_creds(self):
        with self.assertRaises(SchemaValidationError) as cm:
            parse_proxy_to_choice("http://127.0.0.1:8080")
        self.assertIn("username:password required", str(cm.exception))

    def test_invalid_no_user(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_choice("http://:pass@127.0.0.1:8080")

    def test_invalid_no_pass(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_choice("http://user:@127.0.0.1:8080")

    def test_invalid_type(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_choice(123)

    def test_invalid_scheme(self):
        with self.assertRaises(SchemaValidationError) as cm:
            parse_proxy_to_choice("ftp://user:pass@127.0.0.1:21")
        self.assertIn("scheme must be one of", str(cm.exception))

    def test_invalid_port_range_low(self):
        with self.assertRaises(SchemaValidationError) as cm:
            parse_proxy_to_choice("http://user:pass@127.0.0.1:0")
        self.assertIn("port out of range", str(cm.exception))

    def test_invalid_port_range_high(self):
        with self.assertRaises(SchemaValidationError) as cm:
            parse_proxy_to_choice("http://user:pass@127.0.0.1:65536")
        self.assertIn("port out of range", str(cm.exception))

    def test_invalid_missing_host(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_choice("http://user:pass@:8080")

    def test_invalid_missing_port(self):
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_choice("http://user:pass@127.0.0.1")

    def test_invalid_dict_missing_fields(self):
        d = {"value": "http", "extra": {"host": "127.0.0.1"}}
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_choice(d)

    def test_invalid_dict_invalid_scheme(self):
        d = {
            "value": "ftp",
            "extra": {
                "host": "127.0.0.1",
                "port": 21,
                "id": "user",
                "secret": "pass"
            }
        }
        with self.assertRaises(SchemaValidationError) as cm:
            parse_proxy_to_choice(d)
        self.assertIn("proxy.value must be one of", str(cm.exception))

    def test_invalid_colon_style_too_few_parts(self):
        # 3-part colon style should NOT be accepted, and should raise our validation error
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_choice("127.0.0.1:8080:user")

    def test_already_proxy_choice(self):
        server = Server(host="127.0.0.1", port=8080, id="user", secret="pass")
        pc_in = ProxyChoice(value="http", extra=server)
        pc_out = parse_proxy_to_choice(pc_in)
        self.assertEqual(pc_out.value, pc_in.value)
        self.assertEqual(pc_out.extra.host, pc_in.extra.host)
        self.assertEqual(pc_out.extra.port, pc_in.extra.port)
        self.assertEqual(pc_out.extra.id, pc_in.extra.id)
        self.assertEqual(pc_out.extra.secret, pc_in.extra.secret)

    def test_whitespace_handling(self):
        pc = parse_proxy_to_choice(" http://user:pass@127.0.0.1:8080 ")
        self.assertEqual(pc.value, "http")

    def test_invalid_non_digit_port_colon_style(self):
        # Non-digit port in colon style should raise SchemaValidationError via URL path fallback
        with self.assertRaises(SchemaValidationError):
            parse_proxy_to_choice("127.0.0.1:abc:user:pass")


if __name__ == "__main__":
    unittest.main()
