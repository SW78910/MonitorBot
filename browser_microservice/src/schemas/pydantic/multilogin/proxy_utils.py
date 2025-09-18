from typing import Any, Mapping, Optional
from urllib.parse import urlparse

from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError

def _norm_type(scheme: Optional[str]) -> str:
    s = (scheme or "http").lower()
    if s in ("http", "https"):
        return "http"
    if s in ("socks", "socks5"):
        return "socks5"
    raise SchemaValidationError("proxy scheme must be one of: http, https, socks, socks5")

def parse_proxy_to_mlx(raw: Any, *, default_save_traffic: bool = False) -> dict:
    """
    Coerce a proxy string/dict into MLX proxy dict:
      {"host","type","port","username","password","save_traffic"}

    Accepted inputs:
      - "user:pass@host:port"
      - "scheme://user:pass@host:port"   (scheme in http/https/socks/socks5)
      - "host:port:user:pass"            (colon style)
      - dict with those fields (type can be http/https/socks5)

    Raises SchemaValidationError if invalid.
    """
    # Dict form
    if isinstance(raw, Mapping):
        try:
            t = _norm_type(str(raw.get("type") or "http"))
            host = str(raw.get("host") or "").strip()
            port = int(raw.get("port"))
            user = str(raw.get("username") or "").strip()
            pwd  = str(raw.get("password") or "").strip()
            save = bool(raw.get("save_traffic", default_save_traffic))
        except Exception as e:
            raise SchemaValidationError(f"Invalid proxy dict: {e}") from e

        if not host or not (1 <= port <= 65535) or not user or not pwd:
            raise SchemaValidationError("proxy requires host, port (1..65535), username and password")
        return {"host": host, "type": t, "port": port, "username": user, "password": pwd, "save_traffic": save}

    # String forms only beyond this point
    if not isinstance(raw, str):
        raise SchemaValidationError(f"proxy must be a string or dict, got {type(raw).__name__}")

    s = raw.strip()

    # Colon style: host:port:user:pass
    parts = s.split(":")
    if "://" not in s and "@" not in s and len(parts) >= 4 and parts[1].isdigit():
        host, port_s, user, pwd = parts[0], parts[1], parts[2], parts[3]
        port = int(port_s)
        if not host or not (1 <= port <= 65535) or not user or not pwd:
            raise SchemaValidationError("invalid host/port/credentials")
        return {"host": host, "type": "http", "port": port, "username": user.strip(), "password": pwd.strip(), "save_traffic": default_save_traffic}

    # URL style: [scheme://]user:pass@host:port
    p = urlparse(s if "://" in s else f"//{s}", allow_fragments=False)
    host, port = p.hostname, p.port
    user, pwd  = (p.username or "").strip(), (p.password or "").strip()
    if host is None or port is None:
        raise SchemaValidationError("missing host or port")
    if not user or not pwd:
        raise SchemaValidationError("username:password required")
    t = _norm_type(p.scheme or "http")
    if not (1 <= int(port) <= 65535):
        raise SchemaValidationError("port out of range 1..65535")

    return {"host": host, "type": t, "port": int(port), "username": user, "password": pwd, "save_traffic": default_save_traffic}
