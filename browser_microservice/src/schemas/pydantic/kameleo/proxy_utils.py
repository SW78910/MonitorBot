from typing import Any, Mapping, Optional
from urllib.parse import urlparse
from kameleo.local_api_client.models import ProxyChoice, Server
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError


def _norm_proto(scheme: Optional[str]) -> str:
    """
    Normalize scheme to Kameleo's expected value.

    Accepted inputs -
      - "http"
      - "https"  (normalized to "http")

    Anything else raises SchemaValidationError.
    """
    s = (scheme or "http").lower()
    if s in ("http", "https"):
        return "http"
    raise SchemaValidationError("scheme must be one of {'http','https'}")

def _mk_choice(proto: str, host: str, port: int, user: str, pwd: str) -> ProxyChoice:
    """
    Build a ProxyChoice after validation. Expects 'port' already as int.
    """
    if not host or port is None:
        raise SchemaValidationError("missing host or port")
    if not user or not pwd:
        raise SchemaValidationError("username and password are required for residential/ISP proxies")
    if not (1 <= port <= 65535):
        raise SchemaValidationError("port out of range 1..65535")
    return ProxyChoice(value=_norm_proto(proto), extra=Server(host=host, port=port, id=user, secret=pwd))

def parse_proxy_to_choice(raw: Any) -> ProxyChoice:
    """
    Parse a proxy input into a Kameleo `ProxyChoice`.

    ACCEPTED INPUT TYPES
    1) str  — HTTP/HTTPS formats with credentials, or a general colon style
        A) Oxylabs ISP URL styles (credentials required)
            1. Schemeless URL (defaults to http)
            'user-<USERNAME>:<PASSWORD>@<HOST>:<PORT>'
            e.g. 'user-john:pass123@isp.oxylabs.io:60000'

            2. HTTP URL
            'http://user-<USERNAME>:<PASSWORD>@<HOST>:<PORT>'
            e.g. 'http://user-john:pass123@isp.oxylabs.io:60000'

            3. HTTPS URL  (normalized internally to value='http')
            'https://user-<USERNAME>:<PASSWORD>@<HOST>:<PORT>'
            e.g. 'https://user-john:pass123@isp.oxylabs.io:60000'

        B) General colon style (credentials required)
            4. '<HOST>:<PORT>:<USERNAME>:<PASSWORD>'
            e.g. 'isp.oxylabs.io:60000:user-john:pass123'
            Notes:
                - Password must NOT contain ':' in this form.
                - IPv6 literals are NOT supported in colon style. Use URL styles with brackets instead,
                e.g. 'http://user:pass@[2001:db8::1]:60000'.

    2) Mapping (dict-like) — SDK-native shape (useful when loading from JSON/YAML)
        {
        "value": "http" | "https",
        "extra": { "host": "<HOST>", "port": <PORT>, "id": "<USERNAME>", "secret": "<PASSWORD>" }
        }
        - 'https' is accepted but normalized to 'http' in the returned `ProxyChoice.value`.

    3) `ProxyChoice` — passthrough (returned unchanged)

    RETURN
    - Always returns a `ProxyChoice`.
    - Normalization: 'https' inputs (string or dict) are accepted, but `ProxyChoice.value` is set to 'http'.
    - Leading/trailing whitespace in string inputs is ignored.
    - The port is validated (1..65535) and converted to int.

    NOT SUPPORTED
    - socks/socks5/ssh or any non-HTTP schemes
    - Plain 'host:port' (no credentials)
    - Any other scheme or incomplete inputs (missing host/port/username/password)

    ERRORS
    - Raises `SchemaValidationError` with a clear message for all validation issues
        (e.g., missing creds, invalid scheme, invalid/missing host or port, port out of range).

    Tips
    - If your password contains '@' or ':', prefer URL forms and URL-encode the password.
    """
    # Already a ProxyChoice
    if isinstance(raw, ProxyChoice):
        return raw

    # Dict form (SDK-native)
    if isinstance(raw, Mapping):
        try:
            value_raw = str(raw.get("value") or "").lower()
            if value_raw and value_raw not in ("http", "https"):
                raise SchemaValidationError("proxy.value must be one of {'http','https'}")

            extra = raw.get("extra") or {}
            host = extra.get("host")
            port_val = extra.get("port")
            user = (extra.get("id") or "").strip()
            pwd = (extra.get("secret") or "").strip()

            if port_val is None:
                raise SchemaValidationError("missing port")
            port_int = int(port_val)

            proto = value_raw or "http"
            return _mk_choice(proto, host, port_int, user, pwd)
        except SchemaValidationError:
            raise
        except Exception as e:
            raise SchemaValidationError(f"Invalid proxy dict: {e}") from e

    # String forms only
    if not isinstance(raw, str):
        raise SchemaValidationError(f"proxy must be string or dict, got {type(raw).__name__}")

    s = raw.strip()

    # Colon style: host:port:username:password  (avoid IPv6 ambiguity and URL-like strings)
    if "://" not in s and "@" not in s and not s.startswith("["):
        parts = s.split(":", 3)  # up to 4 parts
        if len(parts) == 4 and parts[1].isdigit():
            host, port_s, user, pwd = parts
            return _mk_choice("http", host, int(port_s), user.strip(), pwd.strip())

    # URL-style with credentials (optionally schemeless -> prefix with '//')
    try:
        p = urlparse(s if "://" in s else f"//{s}", allow_fragments=False)
        host = p.hostname
        port = p.port  # may raise ValueError (non-digit or out-of-range)
    except ValueError as ve:
        msg = str(ve)
        if "Port out of range" in msg:
            raise SchemaValidationError("port out of range 1..65535") from ve
        raise SchemaValidationError(f"invalid proxy URL: {msg}") from ve

    user = (p.username or "").strip()
    pwd = (p.password or "").strip()
    scheme = (p.scheme or "http").lower()

    # Must include creds + host/port
    if not user or not pwd:
        raise SchemaValidationError("username:password required (residential/ISP proxies only)")
    if host is None or port is None:
        raise SchemaValidationError("missing host or port")

    # Only http/https allowed
    if p.scheme and scheme not in ("http", "https"):
        raise SchemaValidationError("scheme must be one of {'http','https'}")

    # Single conversion of port to int; _mk_choice won't reconvert
    port_int = int(port)
    return _mk_choice(scheme, host, port_int, user, pwd)
