from error_handling.custom_errors.schema_validation_error import SchemaValidationError
import re
import datetime as dt
from urllib.parse import urlparse


def _luhn_ok(card_number: str) -> bool:
    """
    Return True if the number passes a Luhn check.
    Accepts 12..19 digits (typical PAN range).
    """
    s = "".join(ch for ch in card_number if ch.isdigit())
    if not (12 <= len(s) <= 19):
        return False
    rev = list(map(int, reversed(s)))
    total = 0
    for i, d in enumerate(rev):
        if i % 2 == 1:  # double every 2nd from the right
            d = d * 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _validate_exp_date(exp: str) -> None:
    """
    Validate MM/YY or MM/YYYY and ensure not in the past.
    Compares (year, month) only (no last-day calc).
    """
    exp = exp.strip()
    m = re.fullmatch(r"(0[1-9]|1[0-2])/(\d{2}|\d{4})", exp)
    if not m:
        raise SchemaValidationError("must match MM/YY or MM/YYYY")

    month = int(m.group(1))
    ys = m.group(2)
    year = int(ys) + 2000 if len(ys) == 2 else int(ys)

    now = dt.datetime.utcnow()
    if (year, month) < (now.year, now.month):
        raise SchemaValidationError("card is expired")


def _validate_proxy_format(proxy: str) -> None:
    """
    Accept common ISP proxy formats; ensure host and a valid port exist.
    Supported examples:
      - host:port
      - host:port:username:password         (ISP-style colon creds)
      - username:password@host:port
      - http://host:port
      - http://username:password@host:port
      - socks5://host:port
      - [2001:db8::1]:1080                  (IPv6)
    Only validates presence & range of port and a non-empty host.
    """
    s = proxy.strip()
    host = None
    port = None

    # 1) URL-like formats with scheme (http/socks5/etc.)
    if "://" in s:
        p = urlparse(s)
        host, port = p.hostname, p.port

    # 2) Bracketed IPv6 + optional creds after port (rare, but simple)
    elif s.startswith("["):
        end = s.find("]")
        if end == -1:
            raise SchemaValidationError("invalid IPv6 proxy")
        host = s[1:end]
        rest = s[end + 1 :].lstrip(":")
        parts = rest.split(":")
        if not parts or not parts[0].isdigit():
            raise SchemaValidationError("missing port for IPv6 proxy")
        port = int(parts[0])

    else:
        # 3) user:pass@host:port
        if "@" in s:
            _, hostport = s.rsplit("@", 1)
            if ":" not in hostport:
                raise SchemaValidationError("missing :port")
            host, port_s = hostport.rsplit(":", 1)
            port = int(port_s)
        else:
            parts = s.split(":")
            if len(parts) == 2:
                # host:port
                host, port_s = parts
                port = int(port_s)
            elif len(parts) >= 4:
                # host:port:user:pass  (allow extras after 2nd colon)
                host, port_s = parts[0], parts[1]
                port = int(port_s)
            else:
                raise SchemaValidationError(
                    "expected host:port, host:port:user:pass, or user:pass@host:port"
                )

    if not host or port is None:
        raise SchemaValidationError("missing host or port")
    if not (1 <= int(port) <= 65535):
        raise SchemaValidationError("port out of range 1..65535")
