from typing import Any, Mapping, Optional
from urllib.parse import urlparse

from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError


def _norm_type(scheme: Optional[str]) -> str:
    """
    Normalize a scheme/proxy type to MLX-accepted values.
    - http, https -> http
    - socks, socks5 -> socks5
    """
    s = (scheme or "http").strip().lower()
    if s in ("http", "https", "url"):  # some docs show "url"; treat like http
        return "http"
    if s in ("socks", "socks5"):
        return "socks5"
    raise SchemaValidationError("proxy scheme must be one of: http, https, socks, socks5")


def _port_ok(port: int) -> bool:
    return 1 <= port <= 65535


def parse_proxy_to_mlx(raw: Any, *, default_save_traffic: bool = False) -> dict:
    """
    Coerce a proxy string/dict into MLX proxy dict:
      {"host","type","port","username","password","save_traffic"}

    Accepted inputs:
      - "user:pass@host:port"
      - "scheme://user:pass@host:port"  (scheme in http/https/socks/socks5)
      - "host:port:user:pass"           (colon style; extra parts ignored)
      - dict with those fields (type can be http/https/socks/socks5[/url])

    Raises SchemaValidationError if invalid.
    """

    # Dict form
    if isinstance(raw, Mapping):
        try:
            t = _norm_type(str(raw.get("type") or "http"))
            host = str(raw.get("host") or "").strip()
            user = str(raw.get("username") or "").strip()
            pwd = str(raw.get("password") or "").strip()
            # Make port robust to being passed as str
            port_raw = raw.get("port")
            port = int(port_raw)  # may raise TypeError/ValueError
            save = bool(raw.get("save_traffic", default_save_traffic))
        except Exception as e:
            raise SchemaValidationError(f"Invalid proxy dict: {e}") from e

        if not host or not user or not pwd or not _port_ok(port):
            raise SchemaValidationError("proxy requires host, port (1..65535), username and password")
        return {
            "host": host,
            "type": t,
            "port": port,
            "username": user,
            "password": pwd,
            "save_traffic": save,
        }

    # String forms only beyond this point
    if not isinstance(raw, str):
        raise SchemaValidationError(f"proxy must be a string or dict, got {type(raw).__name__}")

    s = raw.strip()
    if not s:
        raise SchemaValidationError("proxy cannot be empty")

    # Robust colon-style: host:port:user:pass (ignore trailing extra sections)
    if "://" not in s and "@" not in s and s.count(":") >= 3:
        # split into 4 parts max, ignore any remainder beyond password
        a, b, c, d = s.split(":", 3)
        host = a.strip()
        port_s = b.strip()
        user = c.strip()
        # Password is first segment of remainder (to ignore :extra)
        pwd = d.split(":", 1)[0].strip()

        if not host:
            raise SchemaValidationError("invalid host")
        if not port_s.isdigit():
            raise SchemaValidationError("invalid port")
        port = int(port_s)
        if not _port_ok(port):
            raise SchemaValidationError("port out of range 1..65535")
        if not user or not pwd:
            raise SchemaValidationError("username:password required")

        return {
            "host": host,
            "type": "http",
            "port": port,
            "username": user,
            "password": pwd,
            "save_traffic": default_save_traffic,
        }

    # URL style: [scheme://]user:pass@host:port
    try:
        p = urlparse(s if "://" in s else f"//{s}", allow_fragments=False)
        host = p.hostname
        try:
            port = p.port  # can raise ValueError on malformed netloc (e.g., ":8080:user")
        except ValueError:
            raise SchemaValidationError("invalid port")
        user = (p.username or "").strip()
        pwd = (p.password or "").strip()
    except Exception as e:
        raise SchemaValidationError(f"invalid proxy string: {e}") from e

    if host is None or port is None:
        raise SchemaValidationError("missing host or port")
    if not user or not pwd:
        raise SchemaValidationError("username:password required")

    t = _norm_type(p.scheme or "http")
    if not _port_ok(int(port)):
        raise SchemaValidationError("port out of range 1..65535")

    return {
        "host": host,
        "type": t,
        "port": int(port),
        "username": user,
        "password": pwd,
        "save_traffic": default_save_traffic,
    }
