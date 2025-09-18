from typing import Dict, Any, Optional

from src.core.multilogin_core.mlx_client import MultiloginClient
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.error_handling.logging.response_types.client_status_response import (
    ClientStatusResponse,
    ClientState,
)
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.schemas.pydantic.multilogin.profile_schemas import (
    MLXCreateProfileSchema,
    MLXDeleteProfileSchema,
    MLXStartProfileSchema,
    MLXStopProfileSchema,
)


class MultiloginProfileService:
    """
    Profile lifecycle + status for Multilogin X (requests-based).
    """

    def __init__(self, token: Optional[str] = None) -> None:
        self.client = MultiloginClient(token=token)
        self.client_status = ClientStatusResponse()

    # ---------- Auth ----------

    def sign_in(self, email: str, password: str) -> str:
        """
        Returns and persists a bearer token for downstream calls.
        """
        try:
            token = self.client.sign_in(email=email, password=password)
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "user_signin"
            self.client_status.log_debug("Multilogin signin success")
            return token
        except Exception as e:
            self._fail("user_signin", f"Signin failed - {e}")
            raise BrowserClientError(f"Signin failed - {e}")

    # ---------- Profile management ----------

    def create_profile(self, body: MLXCreateProfileSchema) -> ClientStatusResponse:
        try:
            resp = self.client.create_profile(payload=body.model_dump(mode="json"))
            prof = resp.get("data", {})
            self._ok(
                action="create_profile",
                extra={"request": body.model_dump(mode="json"), "response": prof},
                profile_uuid=str(prof.get("id") or prof.get("profile_id") or ""),
                profile_name=prof.get("name"),
            )
            return self.client_status
        except Exception as e:
            self._fail("create_profile", f"Failed to create profile - {e}")
            raise BrowserClientError(f"Failed to create profile - {e}")

    def delete_profile(self, body: MLXDeleteProfileSchema) -> ClientStatusResponse:
        try:
            self.client.delete_profile(profile_id=str(body.profile_id))
            self._ok(
                action="delete_profile",
                extra={"profile_id": str(body.profile_id)},
                profile_uuid=str(body.profile_id),
            )
            return self.client_status
        except Exception as e:
            self._fail("delete_profile", f"Failed to delete profile - {e}", profile_uuid=str(body.profile_id))
            raise BrowserClientError(f"Failed to delete profile - {e}")

    def get_profile_status(self, profile_id: str) -> ClientStatusResponse:
        try:
            resp = self.client.get_profile_status(profile_id=profile_id)
            self._ok(
                action="get_profile_status",
                extra={"profile_id": profile_id, "status": resp.get("data")},
                profile_uuid=profile_id,
            )
            return self.client_status
        except Exception as e:
            self._fail("get_profile_status", f"Failed to get profile status - {e}", profile_uuid=profile_id)
            raise BrowserClientError(f"Failed to get profile status - {e}")

    # ---------- Start/Stop ----------

    def start_profile(self, body: MLXStartProfileSchema) -> Dict[str, Any]:
        """
        Starts a profile for Playwright automation and returns attach info.
        """
        try:
            resp = self.client.start_profile_playwright(
                folder_id=str(body.folder_id),
                profile_id=str(body.profile_id),
                headless=body.headless,
            )
            data = resp.get("data", {})
            port = data.get("port")
            if not port:
                raise BrowserClientError("launcher did not return a port")
            self._ok(
                action="start_profile",
                profile_uuid=str(body.profile_id),
                extra={"folder_id": str(body.folder_id), "port": port, "headless": body.headless},
            )
            return {"success": True, "port": int(port)}
        except Exception as e:
            self._fail(
                "start_profile",
                f"Failed to start profile - {e}",
                profile_uuid=str(body.profile_id),
            )
            raise BrowserClientError(f"Failed to start profile - {e}")

    def stop_profile(self, body: MLXStopProfileSchema) -> ClientStatusResponse:
        try:
            self.client.stop_profile(profile_id=str(body.profile_id))
            self._ok(action="stop_profile", profile_uuid=str(body.profile_id))
            return self.client_status
        except Exception as e:
            self._fail("stop_profile", f"Failed to stop profile - {e}", profile_uuid=str(body.profile_id))
            raise BrowserClientError(f"Failed to stop profile - {e}")

    # ---------- internals ----------

    def _ok(self, action: str, *, profile_uuid: Optional[str] = None, profile_name: Optional[str] = None, extra: Optional[Dict[str, Any]] = None) -> None:
        self.client_status.current_status = ClientState.SUCCESS
        self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
        self.client_status.action = action
        self.client_status.profile_uuid = profile_uuid
        self.client_status.profile_name = profile_name
        self.client_status.log_debug("ok", extra=extra or {})

    def _fail(self, action: str, message: str, *, profile_uuid: Optional[str] = None) -> None:
        self.client_status.current_status = ClientState.FAILURE
        self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
        self.client_status.action = action
        self.client_status.profile_uuid = profile_uuid
        self.client_status.log_exception(message)
