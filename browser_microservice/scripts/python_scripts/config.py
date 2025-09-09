import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

# ---------- Paths ----------
SCRIPTS_DIR: Path = Path(__file__).resolve().parent
REPO_ROOT: Path = Path(__file__).resolve().parents[3]

# Input JSON with profiles to create (list of objects with customer_name, profile_email)
CREATE_PROFILES_JSON: Path = Path(os.getenv(
    "CREATE_PROFILES_JSON",
    str(SCRIPTS_DIR / "tmp_script_files" / "create_profiles.json"),
))

# Proxies source (one proxy per line) used for creating profiles
PROFILE_PROXIES_TXT: Path = Path(os.getenv(
    "PROFILE_PROXIES_TXT",
    str(SCRIPTS_DIR / "tmp_script_files" / "profile_proxies.txt"),
))

# Outputs in repo ./files/active
ACTIVE_DIR: Path = Path(os.getenv("ACTIVE_DIR", str(REPO_ROOT / "files" / "active")))
BROWSER_PROFILES_JSON: Path = Path(os.getenv(
    "BROWSER_PROFILES_JSON",
    str(ACTIVE_DIR / "browser_profiles.json"),
))
ISP_PROFILE_PROXIES_ACTIVE: Path = Path(os.getenv(
    "ISP_PROFILE_PROXIES_ACTIVE",
    str(ACTIVE_DIR / "isp_profile_proxies_active.txt"),
))

# VGG accounts map (read & update)
VGG_ACCOUNTS_JSON: Path = Path(os.getenv(
    "VGG_ACCOUNTS_JSON",
    str(ACTIVE_DIR / "vgg_accounts.json"),
))

# Default export dir used for CreateProfileSchema.export_path_dir
KAMELEO_EXPORT_DIR: Path = Path(os.getenv(
    "KAMELEO_EXPORT_DIR",
    str(SCRIPTS_DIR / "tmp" / "kameleo_exports"),
))

# ---------- Service URL / HTTP ----------
BROWSER_MS_BASE_URL: str = os.getenv("BROWSER_MS_BASE_URL", "http://localhost:5004")
CREATE_BATCH_PATH: str = os.getenv("CREATE_BATCH_PATH", "/v1/profiles/batch/create/post")
VGG_LOGIN_PATH: str = os.getenv("VGG_LOGIN_PATH", "/v1/vgg/login/post")

def _join_url(base: str, path: str) -> str:
    return base.rstrip("/") + "/" + path.lstrip("/")

BROWSER_MS_CREATE_URL: str = _join_url(BROWSER_MS_BASE_URL, CREATE_BATCH_PATH)
BROWSER_MS_VGG_LOGIN_URL: str = _join_url(BROWSER_MS_BASE_URL, VGG_LOGIN_PATH)

HTTP_TIMEOUT_SECONDS: int = int(os.getenv("HTTP_TIMEOUT_SECONDS", "60"))
CONNECT_TIMEOUT_SECONDS: float = float(os.getenv("CONNECT_TIMEOUT_SECONDS", "5"))
SCRIPT_TIMEOUT_SECONDS: float = float(os.getenv("SCRIPT_TIMEOUT_SECONDS", "600"))

# ---------- Kameleo Local API ----------
KAMELEO_PORT: str = os.getenv("KAMELEO_PORT", "5050")
KAMELEO_IP: str = os.getenv("KAMELEO_IP", "localhost")
KAMELEO_PROTOCOL: str = os.getenv("KAMELEO_PROTOCOL", "http")
KAMELEO_HTTP_ENDPOINT: str = f"{KAMELEO_PROTOCOL}://{KAMELEO_IP}:{KAMELEO_PORT}"
KAMELEO_WS_ENDPOINT: str = f"ws://{KAMELEO_IP}:{KAMELEO_PORT}"

# ---------- Logging ----------
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

# ---------- Script-specific defaults ----------
VGG_LOGIN_RETRIES: int = int(os.getenv("VGG_LOGIN_RETRIES", "2"))
