import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Sequence, List, Literal
import requests
import uuid

from src.config import (
    MLX_API_BASE,
    MLX_LAUNCHER_BASE,
)
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.schemas.pydantic.multilogin.profile_schemas import MLXCreateProfileBody


# Set timeout to 60 seconds as default
MLX_REQUEST_TIMEOUT = 60


class MultiloginClient:
    """
    Lightweight HTTP client for Multilogin X API.

    Handles:
    - Auth (signin / refresh)
    - Bearer header management
    - Typed request helpers against API base and Launcher base
    """

    def __init__(self) -> None:
        self.session = requests.Session()
        self.token: Optional[str] = None
        self.token_creation_time: Optional[datetime] = None
        self.refresh_token: Optional[str] = None

    # ---------- internals ----------

    def _headers(self) -> Dict[str, str]:
        if not self.token:
            raise BrowserClientError("Multilogin token not set")
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }

    def _api_get(self, url: str, *, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        try:
            r = self.session.get(url, headers=self._headers(), params=params, timeout=MLX_REQUEST_TIMEOUT)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            raise BrowserClientError(f"Multilogin API GET failed - {e}")

    def _api_post(self, url: str, *, json: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        try:
            r = self.session.post(url, headers=self._headers(), json=json, timeout=MLX_REQUEST_TIMEOUT)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            raise BrowserClientError(f"Multilogin API POST failed - {e}")

    def _launcher_get(self, url: str) -> Dict[str, Any]:
        try:
            r = self.session.get(url, headers=self._headers(), timeout=MLX_REQUEST_TIMEOUT)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            raise BrowserClientError(f"Multilogin Launcher GET failed - {e}")

    # ---------- auth ----------

    def sign_in(self, email: str, password: str, *, md5_if_needed: bool = True) -> Dict[str, Any]:
        """
        Sign in and persist bearer token. Multilogin examples accept MD5-hashed
        passwords in Python, while JS says MD5 isn't required. We hash when input
        does not look like a 32-hex digest. Returns token.
        """
        pw = password
        if md5_if_needed:
            is_32_hex = len(password) == 32 and all(c in "0123456789abcdef" for c in password.lower())
            if not is_32_hex:
                pw = hashlib.md5(password.encode()).hexdigest()

        url = f"{MLX_API_BASE}/user/signin"
        try:
            r = self.session.post(
                url,
                json={"email": email, "password": pw},
                timeout=MLX_REQUEST_TIMEOUT,
            )
            r.raise_for_status()
            response_json = r.json()

            self.token = response_json["data"]["token"]
            self.token_creation_time = datetime.utcnow()
            self.refresh_token = response_json["data"]["refresh_token"]

            return response_json["data"]

        except Exception as e:
            raise BrowserClientError(f"Multilogin signin failed - {e}")

    def refresh_token(self, refresh_token: str, email: str) -> Dict[str, Any]:
        """
        Exchanges a refresh token for a new token.
        """
        url = f"{MLX_API_BASE}/user/refresh_token"
        try:
            r = self.session.post(
                url,
                json={"email": email, "refresh_token": refresh_token},
                timeout=MLX_REQUEST_TIMEOUT,
            )
            r.raise_for_status()
            response_json = r.json()

            self.token = response_json["data"]["token"]
            self.token_creation_time = datetime.utcnow()
            self.refresh_token = response_json["data"]["refresh_token"]

            return response_json["data"]

        except Exception as e:
            raise BrowserClientError(f"Multilogin refresh-token failed - {e}")

    # ---------- launcher helpers ----------

    def start_profile_playwright(self, folder_id: str, profile_id: str, *, headless: bool = False) -> Dict[str, Any]:
        """
        Starts a profile for Playwright automation via the Launcher host.
        Returns the raw JSON (which includes the local 'port' to attach).
        """
        qs = f"automation_type=playwright&headless_mode={'true' if headless else 'false'}"
        url = f"{MLX_LAUNCHER_BASE}/api/v2/profile/f/{folder_id}/p/{profile_id}/start?{qs}"
        return self._launcher_get(url)["data"]

    def stop_profile(self, profile_id: str) -> Dict[str, Any]:
        """
        Stops a running profile (Launcher section).
        """
        url = f"{MLX_LAUNCHER_BASE}/api/v2/profile/p/{profile_id}/stop"
        return self._launcher_get(url)

    # ---------- profile helpers ----------

    def create_profile(self, body: MLXCreateProfileBody) -> Dict[str, Any]:
        """
        Creates a profile. Takes in 2 schemas -
        - MLXCreateProfileHardConfig - the preset hard coded config for creating a profile.
        """
        new_profile_name = f"{b.customer_name}_{uuid.uuid4()}"
        b = body.model_dump(mode="json")
        cfg = MLXCreateConfigSchema.model_validate(MLX_CREATE_CONFIG)
        

        root = {
            "name": new_profile_name,
            "browser_type": cfg.browser_type,
            "folder_id": b["folder_id"],
            "os_type": cfg.os_type,
            "parameters": {
                "storage": cfg.storage.model_dump(mode="json"),
                "proxy": body.proxy.model_dump(mode="json"),
            },
        }

        url = f"{MLX_API_BASE}/profile/create"
        return self._api_post(url, json=root)["data"]

    def remove_profiles(self, profile_uuids: List[str]) -> Dict[str, Any]:
        """
        Bulk remove profiles permanently.
        """
        url = f"{MLX_API_BASE}/profile/remove"
        return self._api_post(url, json={
            "ids": profile_uuids,
            "permanently": True
        })

    def get_profile_metas(self, profile_uuids: List[str]) -> Dict[str, Any]:
        """
        Fetch metadata for a set of profiles.
        """
        url = f"{MLX_API_BASE}/profile/metas"
        return self._api_post(url, json={"ids": profile_uuids})["data"]

    def stop_all_profiles(self, *, stop_type: Literal["all", "regular", "quick"] = "all") -> Dict[str, Any]:
        """
        Stops all launched profiles via Launcher.
        GET {LAUNCHER}/api/v1/profile/stop_all?type={all|regular|quick}
        """
        base = f"{MLX_LAUNCHER_BASE}/api/v1/profile/stop_all"
        url = f"{base}?type={stop_type}" if stop_type in ("all", "regular", "quick") else base
        return self._launcher_get(url)

    def search_profiles_all(
        self,
        *,
        include_removed: bool = False,
        page_size: int = 100,
        order_by: Literal["name", "created_at", "updated_at", "started_at", "removed_at"] = "name",
        sort: Literal["asc", "desc"] = "asc",
        storage_type: Literal["all", "cloud", "local"] = "all",
        folder_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Return ALL profiles by paging the 'Search Profiles' endpoint.

        Endpoint: POST {MLX_API_BASE}/pss/search
        Request is JSON body (not query params).
        We keep requesting pages (limit/offset) until a short page is returned.
        """
        all_profiles: List[Dict[str, Any]] = []
        # The API caps page size at 100; clamp just in case.
        page_size = 100 if page_size > 100 else max(1, page_size)
        offset = 0

        while True:
            body: Dict[str, Any] = {
                "search_text": "",
                "is_removed": bool(include_removed),
                "storage_type": storage_type,
                "limit": page_size,
                "offset": offset,
                "order_by": order_by,
                "sort": sort,
            }
            if folder_id:
                body["folder_id"] = folder_id

            url = f"{MLX_API_BASE}/pss/search"
            data = self._api_post(url, json=body)  # _api_post returns r.json()["data"]

            page = data.get("profiles", []) if isinstance(data, dict) else []
            all_profiles.extend(page)

            if len(page) < page_size:
                break
            offset += page_size

        return all_profiles

    # ---------- workspace / folders ----------

    def get_user_workspaces(self) -> Dict[str, Any]:
        url = f"{MLX_API_BASE}/user/workspaces"
        return self._api_get(url)["data"]

    def get_workspace_folders(self, workspace_uuid: str) -> Dict[str, Any]:
        url = f"{MLX_API_BASE}/workspace/{workspace_uuid}/folders"
        return self._api_get(url)["data"]

