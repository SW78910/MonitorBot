# src/core/multilogin_core/mlx_client.py
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Sequence

import requests

from src.config import (
    MLX_API_BASE,
    MLX_LAUNCHER_BASE,
    MLX_REQUEST_TIMEOUT,
)
from src.error_handling.custom_errors.browser_client_error import BrowserClientError


class MultiloginClient:
    """
    Lightweight HTTP client for Multilogin X API.

    Handles:
    - Auth (signin / refresh)
    - Bearer header management
    - Typed request helpers against API base and Launcher base
    """

    def __init__(self, token: Optional[str] = None) -> None:
        self.session = requests.Session()
        self.token: Optional[str] = token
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

    def _api_post(
        self,
        url: str,
        *,
        json: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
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

    def sign_in(self, email: str, password: str, *, md5_if_needed: bool = True) -> str:
        """
        Sign in and persist bearer token.

        Python examples often MD5-hash the password; JS examples sometimes do not.
        If `md5_if_needed=True`, we hash unless the input already looks like a 32-char hex digest.
        Returns the token string on success.
        """
        pw = password
        if md5_if_needed:
            s = password.strip()
            looks_md5 = len(s) == 32 and all(c in "0123456789abcdef" for c in s.lower())
            if not looks_md5:
                pw = hashlib.md5(s.encode()).hexdigest()

        url = f"{MLX_API_BASE}/user/signin"
        try:
            r = self.session.post(
                url,
                json={"email": email, "password": pw},
                timeout=MLX_REQUEST_TIMEOUT,
            )
            r.raise_for_status()
            data = r.json().get("data", {}) or {}
            token = data.get("token")
            refresh_token = data.get("refresh_token")
            if not token:
                raise BrowserClientError("Signin response missing token")

            self.token = token
            self.refresh_token = refresh_token
            self.token_creation_time = datetime.now(tz=timezone.utc)
            return token
        except Exception as e:
            raise BrowserClientError(f"Multilogin signin failed - {e}")

    def refresh_user_token(self, refresh_token: str, email: str) -> str:
        """
        Exchanges a refresh token for a new token. Returns the new token string.
        """
        url = f"{MLX_API_BASE}/user/refresh_token"
        try:
            r = self.session.post(
                url,
                json={"email": email, "refresh_token": refresh_token},
                timeout=MLX_REQUEST_TIMEOUT,
            )
            r.raise_for_status()
            data = r.json().get("data", {}) or {}
            token = data.get("token")
            new_refresh = data.get("refresh_token")
            if not token:
                raise BrowserClientError("Refresh response missing token")

            self.token = token
            self.refresh_token = new_refresh
            self.token_creation_time = datetime.now(tz=timezone.utc)
            return token
        except Exception as e:
            raise BrowserClientError(f"Multilogin refresh-token failed - {e}")

    # ---------- launcher helpers ----------

    def start_profile_playwright(
        self,
        folder_id: str,
        profile_id: str,
        *,
        headless: bool = False,
    ) -> Dict[str, Any]:
        """
        Starts a profile for Playwright automation via the Launcher host.
        Returns the raw JSON (which includes the local 'port' to attach).
        """
        qs = f"automation_type=playwright&headless_mode={'true' if headless else 'false'}"
        url = f"{MLX_LAUNCHER_BASE}/v2/profile/f/{folder_id}/p/{profile_id}/start?{qs}"
        return self._launcher_get(url)

    def stop_profile(self, profile_id: str) -> Dict[str, Any]:
        """
        Stops a running profile (Launcher section).
        """
        url = f"{MLX_LAUNCHER_BASE}/v2/profile/p/{profile_id}/stop"
        return self._launcher_get(url)

    # ---------- profile helpers ----------

    def get_profile_status(self, profile_id: str) -> Dict[str, Any]:
        url = f"{MLX_API_BASE}/profile/{profile_id}/status"
        return self._api_get(url)

    def create_profile(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Creates a profile via API base (payload includes folder_id, browser/os/storage, proxy, etc.).
        """
        url = f"{MLX_API_BASE}/profile/create"
        return self._api_post(url, json=payload)

    def delete_profile(self, profile_id: str) -> Dict[str, Any]:
        url = f"{MLX_API_BASE}/profile/{profile_id}/delete"
        return self._api_post(url)

    def remove_profiles(self, ids: Sequence[str]) -> Dict[str, Any]:
        """
        Bulk remove profiles.
        """
        url = f"{MLX_API_BASE}/profile/remove"
        return self._api_post(url, json={"ids": list(ids)})

    def get_profile_metas(self, ids: Sequence[str]) -> Dict[str, Any]:
        """
        Fetch metadata for a set of profiles.
        """
        url = f"{MLX_API_BASE}/profile/metas"
        return self._api_post(url, json={"ids": list(ids)})

    # ---------- workspace / folders ----------

    def get_user_workspaces(self) -> Dict[str, Any]:
        url = f"{MLX_API_BASE}/user/workspaces"
        return self._api_get(url)

    def get_workspace_folders(self, workspace_id: str) -> Dict[str, Any]:
        # Some environments accept query param; path form is most common in docs.
        # If your deployment uses query param, swap to params={"workspace_id": workspace_id}.
        url = f"{MLX_API_BASE}/workspace/{workspace_id}/folders"
        return self._api_get(url)
