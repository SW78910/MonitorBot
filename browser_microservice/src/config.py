"""
This file manages configuration throughout the application.

All environment variables are loaded once from a `.env` file or the system
environment. Use these constants directly anywhere in the app.
"""

import os
from pathlib import Path
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Idempotent load of environment variables from `.env` (if present)
load_dotenv()

# -------------------- App --------------------
PRODUCTION: bool = os.getenv("PRODUCTION", "FALSE")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BROWSER_MICROSERVICE_LOG_DIR: str = os.getenv("BROWSER_MICROSERVICE_LOG_DIR") or str(
    (_REPO_ROOT / "logs" / "browser_microservice_logs").resolve()
)

# -------------------- Script Config --------------------
VGG_LOGIN_URL: str = os.getenv("VGG_LOGIN_URL", "https://www.viagogo.com")

# -------------------- Kameleo Auth --------------------
KAMELEO_PORT: str = os.getenv("KAMELEO_PORT", "5050")
KAMELEO_IP: str = os.getenv("KAMELEO_IP", "localhost")
KAMELEO_PROTOCOL: str = os.getenv("KAMELEO_PROTOCOL", "http")

KAMELEO_HTTP_ENDPOINT: str = f"http://{KAMELEO_IP}:{KAMELEO_PORT}"
KAMELEO_WS_ENDPOINT: str = f"ws://{KAMELEO_IP}:{KAMELEO_PORT}"

# The pw bridge path when running a firefox client
PW_BRIDGE_PATH: Optional[str] = os.getenv("PW_BRIDGE_PATH", None)

# -------------------- Kameleo Fingerprint / Spoofing --------------------
FINGERPRINT_CONFIG: Dict[str, List[str]] = {
    "device_type": ["desktop"],
    "os_family": ["macos"], # Match the os of the computer you're on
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

# -------------------- Multilogin Auth --------------------
MLX_API_BASE = os.getenv("MLX_API_BASE", "https://api.multilogin.com")
MLX_LAUNCHER_BASE = os.getenv("MLX_LAUNCHER_BASE", "http://127.0.0.1:35000")

MLX_EMAIL = os.getenv("MLX_EMAIL", "test_email") # Required
MLX_PASSWORD = os.getenv("MLX_PASSWORD", "test_password") # Required

# --------------------  Multilogin Fingerprint / Spoofing --------------------
MLX_CREATE_CONFIG_1: dict = {
    "browser_type": "mimic", # enum: "mimic" | "stealthfox"
    "os_type": "macos", # enum: "linux" | "macos" | "windows" | "android" - should match actual os
    "storage": {
        "is_local": True,
        "save_service_worker": True,
    },
}

MLX_CREATE_CONFIG_2: dict = {
    "browser_type": "stealthfox", # enum: "mimic" | "stealthfox"
    "os_type": "macos", # enum: "linux" | "macos" | "windows" | "android" - should match actual os
    "storage": {
        "is_local": True,
        "save_service_worker": True,
    },
}
