"""
This file manages configuration throughout the application.

All environment variables are loaded once from a `.env` file or the system
environment. Use these constants directly anywhere in the app.
"""

import os
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Idempotent load of environment variables from `.env` (if present)
load_dotenv()

# -------------------- App --------------------
PRODUCTION: bool = os.getenv("PRODUCTION", "FALSE")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()

# -------------------- Kameleo --------------------
KAMELEO_PORT: str = os.getenv("KAMELEO_PORT", "5050")
KAMELEO_IP: str = os.getenv("KAMELEO_IP", "localhost")
KAMELEO_PROTOCOL: str = os.getenv("KAMELEO_PROTOCOL", "http")

KAMELEO_HTTP_ENDPOINT: str = f"http://{KAMELEO_IP}:{KAMELEO_PORT}"
KAMELEO_WS_ENDPOINT: str = f"ws://{KAMELEO_IP}:{KAMELEO_PORT}"

# The pw bridge path when running a firefox client
PW_BRIDGE_PATH: Optional[str] = os.getenv("PW_BRIDGE_PATH", None)

# -------------------- Fingerprint / Spoofing (unchanged) --------------------
FINGERPRINT_CONFIG: Dict[str, List[str]] = {
    "device_type": ["desktop"],
    "os_family": ["macos"], # Best to match os of browser to actual os
    "browser_product": ["chrome", "firefox"],
}

SPOOFING_DICT: Dict[str, str] = {
    "canvas": "intelligent",
    "webgl": "noise",
    "webglMeta": "automatic",
    "geolocation": "automatic",
    "timezone": "automatic",
    "webRtc": "automatic",
    "screen": "automatic",
    "fonts": "automatic",
    "audio": "noise",
    "storage": "local",
    "deviceMemory": "automatic",
    "hardwareConcurrency": "automatic",
}

# -------------------- Script Config --------------------
VGG_LOGIN_URL: str = os.getenv("VGG_LOGIN_URL", "https://www.viagogo.com")