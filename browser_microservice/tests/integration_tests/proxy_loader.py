from pathlib import Path
from typing import List, Optional, Union


def _default_proxy_file() -> Path:
    # test_isps.txt at the root of your integration testing folder
    # e.g. tests/integration_tests/test_isps.txt
    return Path(__file__).resolve().parent / "test_isps.txt"


def load_proxies(limit: Optional[int] = None, file_path: Optional[Union[str, Path]] = None) -> List[str]:
    """
    Load ISP proxy strings from a plaintext file.
    - Ignores blank lines and lines starting with '#'
    - Returns the first `limit` proxies if provided
    - Returns raw strings as parse_proxy_to_choice() in your Pydantic validator will handle conversion.

    Expected per-line format should match what `parse_proxy_to_choice()` accepts
    """
    path = Path(file_path) if file_path else _default_proxy_file()
    if not path.exists():
        raise FileNotFoundError(f"Proxy file not found at: {path}")

    proxies: List[str] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            proxies.append(s)
            if limit is not None and len(proxies) >= limit:
                break

    if limit is not None and len(proxies) < limit:
        raise ValueError(f"Requested {limit} proxies, but only found {len(proxies)} in {path}")

    return proxies
