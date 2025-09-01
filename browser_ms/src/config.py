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
PRODUCTION: bool = os.getenv("PRODUCTION", False)

# -------------------- Kameleo --------------------
KAMELEO_PORT: str = os.getenv("KAMELEO_PORT", "5050")
KAMELEO_IP: str = os.getenv("KAMELEO_IP", "localhost")
KAMELEO_PROTOCOL: str = os.getenv("KAMELEO_PROTOCOL", "http")

KAMELEO_HTTP_ENDPOINT: str = f"http://{KAMELEO_IP}:{KAMELEO_PORT}"
KAMELEO_WS_ENDPOINT: str = f"ws://{KAMELEO_IP}:{KAMELEO_PORT}"

# Prefix string to tag and identify application-created profiles.
APP_PROFILE_PREFIX: str = os.getenv("APP_PROFILE_PREFIX", "APP")

# The pw bridge path when running a firefox client
PW_BRIDGE_PATH: Optional[str] = os.getenv("PW_BRIDGE_PATH", None)

# -------------------- Scripts --------------------
# Base directory for your browser automation scripts.
SCRIPTS_DIR: str = os.getenv("SCRIPTS_DIR", "./core/browser_scripts")

# Explicit script paths (env-overridable)
VGG_LOGIN_SCRIPT_PATH: str = os.getenv(
    "VGG_LOGIN_SCRIPT_PATH", os.path.join(SCRIPTS_DIR, "vgg_login.py")
)
VGG_CHECKOUT_SCRIPT_PATH: str = os.getenv(
    "VGG_CHECKOUT_SCRIPT_PATH", os.path.join(SCRIPTS_DIR, "vgg_checkout.py")
)

# -------------------- Fingerprint / Spoofing (unchanged) --------------------
FINGERPRINT_CONFIG: Dict[str, List[str]] = {
    "device_type": ["desktop"],
    "os_family": ["windows", "macos", "linux", "android", "ios"],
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
