"""
This file manages configuration throughout the application.

All environment variables are loaded once from a `.env` file or the system
environment. Use these constants directly anywhere in the app.

Typical usage:
    from config import KAMELEO_ENDPOINT, KAMELEO_PORT

    print(f"Connecting to Kameleo at {KAMELEO_ENDPOINT}:{KAMELEO_PORT}")

For required values:
    - If a variable is unset, ensure your `.env` or deployment environment
      provides it, or your app may raise errors downstream.
"""

from typing import Optional, Literal, List, Dict, Any
import os
from dotenv import load_dotenv
from schemas.profile_schemas import FingerprintSearch

# Load from `.env` file into environment, if present.
# Safe to call multiple times (idempotent).
load_dotenv()

# The port number that Kameleo listens on.
# Convert to int explicitly when used -  port = int(KAMELEO_PORT)
KAMELEO_PORT: str = os.getenv("KAMELEO_PORT", "5050")

# The IP for Kameleo
KAMELEO_IP: str = os.getenv("KAMELEO_IP", "localhost")

# The protocol for kameleo
KAMELEO_PROTOCOL: str = os.getenv("KAMELEO_PROTOCOL", "http")

# The http URL of the Kameleo Local API.
KAMELEO_HTTP_ENDPOINT: str = F"http://{KAMELEO_IP}:{KAMELEO_PORT}"

# The ws URL of the Kameleo Local API.
KAMELEO_WS_ENDPOINT: str = F"ws://{KAMELEO_IP}:{KAMELEO_PORT}"

# Prefix string to tag and identify application-created profiles.
APP_PROFILE_PREFIX: str = os.getenv("APP_PROFILE_PREFIX", "APP")

# Path to the Node.js binary for running Puppeteer scripts.
NODE_BIN: str = os.getenv("NODE_BIN", "node")

# Path to the directory where Puppeteer/JS scripts live.
SCRIPTS_DIR: str = os.getenv("SCRIPTS_DIR", "./browser_scripts")

# Fingerprint Config
FINGERPRINT_CONFIG: Dict[str, List[str]] = {
    "device_type": ["desktop"],
    "os_family": ["windows", "macos", "linux", "android", "ios"],
    "browser_product": ["chrome", "edge", "firefox", "safari"]
}

# Spoofing settings for a profile when creating a profile
SPOOFING_DICT: Dict[str, str] = {
    "canvas": "intelligent",
    "webgl": "noise",
    "webglMeta": "automatic", # May want to customise later on
    "geolocation": "automatic",
    "timezone": "automatic",
    "webRtc": "automatic",
    "screen": "automatic",
    "fonts": "automatic",
    "audio": "automatic",
    "storage": "local",
    "deviceMemory": "automatic",
    "hardwareConcurrency": "automatic"
}

