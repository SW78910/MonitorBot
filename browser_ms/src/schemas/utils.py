import re
import datetime as dt
from urllib.parse import urlparse
from error_handling.custom_errors.schema_validation_error import SchemaValidationError


def luhn_ok(card_number: str) -> bool:
    s = "".join(ch for ch in card_number if ch.isdigit())
    if not (12 <= len(s) <= 19):
        return False
    rev = list(map(int, reversed(s)))
    total = 0
    for i, d in enumerate(rev):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def validate_exp_date(exp: str) -> None:
    exp = exp.strip()
    m = re.fullmatch(r"(0[1-9]|1[0-2])/(\d{2}|\d{4})", exp)
    if not m:
        raise SchemaValidationError("exp_date must match MM/YY or MM/YYYY")
    month = int(m.group(1))
    ys = m.group(2)
    year = int(ys) + 2000 if len(ys) == 2 else int(ys)
    now = dt.datetime.utcnow()
    if (year, month) < (now.year, now.month):
        raise SchemaValidationError("card is expired")


def validate_proxy_format(proxy: str) -> None:
    s = proxy.strip()
    host = None
    port = None

    if "://" in s:
        p = urlparse(s)
        host, port = p.hostname, p.port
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
        if "@" in s:
            _, hostport = s.rsplit("@", 1)
            if ":" not in hostport:
                raise SchemaValidationError("missing :port")
            host, port_s = hostport.rsplit(":", 1)
            port = int(port_s)
        else:
            parts = s.split(":")
            if len(parts) == 2:
                host, port_s = parts
                port = int(port_s)
            elif len(parts) >= 4:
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
