import json
from typing import Any, Dict, Iterable, List, Optional
import requests
from scripts.python_scripts.kameleo.config import LOG_LEVEL, BROWSER_MS_BASE_URL, HTTP_TIMEOUT_SECONDS
from scripts.python_scripts.kameleo.logging_config import setup_logger
from scripts.python_scripts.kameleo.kameleo_setup_script_error import KameleoSetupScriptError

log = setup_logger("setup_scripts.ms_client", LOG_LEVEL)


# --- Endpoint paths ---
PROFILES_CREATE_PATH   = "/v1/profiles/kameleo/batch/create/post"
PROFILES_GET_ALL_PATH  = "/v1/profiles/kameleo/all/get"
PROFILES_CLEAN_PATH    = "/v1/profiles/kameleo/clean/post"
PROFILES_STATUSES_PATH = "/v1/profiles/kameleo/statuses/get"
VGG_LOGIN_PATH         = "/v1/vgg/kameleo/login/post" 


def _pretty(x: Any) -> str:
    try:
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"), default=str)
    except Exception:
        return str(x)


class PythonMSClient:
    def __init__(self, base_url: Optional[str] = None, timeout_s: Optional[int] = None) -> None:
        self.base_url = (base_url or BROWSER_MS_BASE_URL).rstrip("/")
        self.timeout_s = int(timeout_s or HTTP_TIMEOUT_SECONDS)

    # --- generic ---
    def get(self, path: str, *, params: Optional[Dict[str, Any]] = None, json_body: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}{path}"
        log.info(f"GET {url} params={_pretty(params or {})} json={_pretty(json_body or {})}")
        try:
            r = requests.get(url, params=params, json=json_body, timeout=self.timeout_s)
            try:
                body = r.json()
            except Exception:
                body = {"_raw_text": r.text}
            if r.status_code >= 400:
                raise KameleoSetupScriptError(f"HTTP {r.status_code}: {body}")
            return body
        except Exception as e:
            raise KameleoSetupScriptError(f"GET {url} failed: {e}")

    def post(self, path: str, *, json_body: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}{path}"
        log.info(f"POST {url} json={_pretty(json_body or {})}")
        try:
            r = requests.post(url, json=json_body, timeout=self.timeout_s)
            try:
                body = r.json()
            except Exception:
                body = {"_raw_text": r.text}
            if r.status_code >= 400:
                raise KameleoSetupScriptError(f"HTTP {r.status_code}: {body}")
            return body
        except Exception as e:
            raise KameleoSetupScriptError(f"POST {url} failed: {e}")

    # --- specific helpers (typed to your server responses) ---

    # POST /v1/profiles/kameleo/batch/create/post -> {"created_profiles": [...]}
    def profiles_create_batch(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = self.post(PROFILES_CREATE_PATH, json_body=payload)
        if "created_profiles" not in body or not isinstance(body["created_profiles"], list):
            raise KameleoSetupScriptError("Invalid response: missing 'created_profiles'")
        return body

    # GET /v1/profiles/kameleo/all/get -> {"profiles": [...]}
    def profiles_get_all(self) -> List[Dict[str, Any]]:
        body = self.get(PROFILES_GET_ALL_PATH)
        if "profiles" not in body or not isinstance(body["profiles"], list):
            raise KameleoSetupScriptError("Invalid response: missing 'profiles'")
        return body["profiles"]

    # POST /v1/profiles/kameleo/clean/post -> {"deleted_profiles": [...]}
    def profiles_clean_workspace(self) -> Dict[str, Any]:
        body = self.post(PROFILES_CLEAN_PATH, json_body={})
        if "deleted_profiles" not in body or not isinstance(body["deleted_profiles"], list):
            raise KameleoSetupScriptError("Invalid response: missing 'deleted_profiles'")
        return body

    # GET /v1/profiles/kameleo/statuses/get (expects JSON body) -> {"profile_statuses": [...]}
    def profiles_get_statuses(self, profile_ids: Iterable[str]) -> List[Dict[str, Any]]:
        ids = [str(x).strip() for x in profile_ids if str(x).strip()]
        body = self.get(PROFILES_STATUSES_PATH, json_body={"profile_uuids": ids})
        if "profile_statuses" not in body or not isinstance(body["profile_statuses"], list):
            raise KameleoSetupScriptError("Invalid response: missing 'profile_statuses'")
        return body["profile_statuses"]

    # POST /v1/vgg/kameleo/login/post -> body with "status_object" (server-defined)
    def vgg_login(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = self.post(VGG_LOGIN_PATH, json_body=payload)
        if not isinstance(body, dict):
            raise KameleoSetupScriptError("Invalid login response (expected object).")
        return body
