# schemas/proxy_utils.py
from __future__ import annotations
from typing import Any, Mapping, Optional
from urllib.parse import urlparse
from kameleo.local_api_client.models import ProxyChoice, Server
from error_handling.custom_errors.schema_validation_error import SchemaValidationError

# Only allow schemes commonly supported by providers/Kameleo
_ALLOWED = {"http", "https", "socks", "socks5", "ssh"}

def _norm_proto(scheme: Optional[str]) -> str:
    s = (scheme or "http").lower()
    if s in ("http", "https"):
        return "http"
    if s in ("socks", "socks5"):
        return "socks5"
    if s == "ssh":
        return "ssh"
    return "http"

def _mk_choice(proto: str, host: str, port: int, user: str, pwd: str) -> ProxyChoice:
    if not host or port is None:
        raise SchemaValidationError("missing host or port")
    if not user or not pwd:
        raise SchemaValidationError("username and password are required for residential/ISP proxies")
    if not (1 <= int(port) <= 65535):
        raise SchemaValidationError("port out of range 1..65535")
    return ProxyChoice(value=_norm_proto(proto), extra=Server(host=host, port=int(port), id=user, secret=pwd))

def parse_proxy_to_choice(raw: Any) -> ProxyChoice:
    """
    Accepts ONLY residential/ISP formats with credentials:
      - 'username:password@host:port'
      - 'scheme://username:password@host:port' (scheme in {http, https, socks, socks5, ssh})
      - 'host:port:username:password' (ISP colon-style)
      - dict: {"value": "<scheme>", "extra": {"host": "...", "port": 1080, "id": "user", "secret": "pass"}}

    Rejects: plain 'host:port' and any no-credential forms.
    """
    # Already a ProxyChoice
    if isinstance(raw, ProxyChoice):
        return raw

    # Dict form (SDK-native)
    if isinstance(raw, Mapping):
        try:
            value = str(raw.get("value") or "").lower()
            if value not in _ALLOWED:
                raise SchemaValidationError(f"proxy.value must be one of {sorted(_ALLOWED)}")
            extra = raw.get("extra") or {}
            host = extra.get("host")
            port = extra.get("port")
            user = (extra.get("id") or "").strip()
            pwd = (extra.get("secret") or "").strip()
            return _mk_choice(value, host, int(port), user, pwd)
        except Exception as e:
            raise SchemaValidationError(f"Invalid proxy dict: {e}") from e

    # String forms only
    if not isinstance(raw, str):
        raise SchemaValidationError(f"proxy must be string or dict, got {type(raw).__name__}")

    s = raw.strip()

    # ISP colon-style: host:port:user:pass
    parts = s.split(":")
    if "://" not in s and "@" not in s and not s.startswith("[") and len(parts) >= 4 and parts[1].isdigit():
        host, port_s, user, pwd = parts[0], parts[1], parts[2], parts[3]
        return _mk_choice("http", host, int(port_s), user.strip(), pwd.strip())

    # URL-style with credentials: (optionally schemeless)
    p = urlparse(s if "://" in s else f"//{s}", allow_fragments=False)
    host, port = p.hostname, p.port
    user = (p.username or "").strip()
    pwd = (p.password or "").strip()
    scheme = p.scheme or "http"

    # Must include creds
    if not user or not pwd:
        raise SchemaValidationError("username:password required (residential/ISP proxies only)")

    if host is None or port is None:
        raise SchemaValidationError("missing host or port")

    # Enforce allowed schemes (schemeless + creds defaults to http)
    if p.scheme and scheme.lower() not in _ALLOWED:
        raise SchemaValidationError(f"scheme must be one of {sorted(_ALLOWED)}")

    return _mk_choice(scheme, host, int(port), user, pwd)
