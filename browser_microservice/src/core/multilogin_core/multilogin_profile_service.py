from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Literal

from src.core.multilogin_core.multilogin_client import MultiloginClient
from src.config import (
    MLX_EMAIL,
    MLX_PASSWORD,
    MLX_CREATE_CONFIG_1,
    MLX_CREATE_CONFIG_2,
)
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.error_handling.logging.response_types.client_status_response import (
    ClientStatusResponse,
    ClientState,
)
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType

from src.schemas.pydantic.multilogin.profile_schemas import (
    MLXCreateProfileBody,
    MLXCreateProfileDynamicConfig,
    MLXCreateProfileHardConfig,
    MLXCreateBatchProfilesDynamicConfig,
    MLXIdsBody,
)


# Multilogin bearer token typically expires in ~30 minutes.
# We'll refresh proactively if it's older than 25 minutes.
_MLX_TOKEN_REFRESH_DELTA = timedelta(minutes=25)


class MultiloginProfileService:
    """
    Thin wrapper around MultiloginClient for profile lifecycle and supporting endpoints.
    Launcher methods are intentionally NOT wrapped here.

    We only wipe self on the create methods as that's realistically when we're gonna be reusing
    the client status object.
    """

    def __init__(self) -> None:
        self.client = MultiloginClient()
        self.client_status = ClientStatusResponse()

        # Validate and cache both hard-set create configs up front
        self._cfg_mimic = MLXCreateProfileHardConfig.model_validate(MLX_CREATE_CONFIG_1)
        self._cfg_stealthfox = MLXCreateProfileHardConfig.model_validate(MLX_CREATE_CONFIG_2)

    # ---------- internals: auth & helpers ----------

    def _ensure_signed_in(self) -> None:
        """
        Sign in (or refresh) before making API calls.
        Uses config-provided email/password. Silent no-op if token is fresh.
        """
        try:
            # First-time or missing token
            if not getattr(self.client, "user_token", None) or not getattr(self.client, "token_creation_time", None):
                self.client.sign_in(email=MLX_EMAIL, password=MLX_PASSWORD)
                return

            # Proactive refresh if token is getting old
            created: datetime = self.client.token_creation_time 
            if datetime.utcnow() - created >= _MLX_TOKEN_REFRESH_DELTA:
                # If we have a refresh token, prefer refresh; otherwise re-sign-in
                if getattr(self.client, "refresh_token", None):
                    self.client.refresh_user_token(refresh_token=self.client.refresh_token, email=MLX_EMAIL)  # type: ignore[arg-type]
                else:
                    self.client.sign_in(email=MLX_EMAIL, password=MLX_PASSWORD)

        except Exception as e:
            raise BrowserClientError(f"Multilogin auth failed - {e}")

    # ---------- Profile creation ----------

    def create_profile(
        self,
        dynamic: MLXCreateProfileDynamicConfig,
        *,
        use_stealthfox: bool = False,
    ) -> ClientStatusResponse:
        """
        Create a single Multilogin profile by combining a validated hard-set config
        (mimic or stealthfox) with the provided dynamic config.

        Auth: This method intentionally does NOT call `_ensure_signed_in()` to avoid redundant
        sign-ins when used inside batch flows. The batch wrapper performs a single sign-in
        up front. If you call this method directly, ensure the client is authenticated first.

        Logging/Errors: Logs only per-profile success/failure and raises `BrowserClientError`
        on any exception. Response parsing uses the `{"ids": [...]}` shape returned by the client.
        """
        try:
            hard = self._cfg_stealthfox if use_stealthfox else self._cfg_mimic
            body = MLXCreateProfileBody(**hard.model_dump(), **dynamic.model_dump())
            created: Dict[str, Any] = self.client.create_profile(body)

            return {
                "created_profile_id": created[0],
                "created_profile_name": dynamic.customer_name
            }

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "profile_creation"
            self.client_status.log_exception(
                message=f"Failed to create profile - {e}",
                extra={
                    "customer_name": dynamic.customer_name,
                    "folder_id": dynamic.folder_id,
                    "use_stealthfox": use_stealthfox,
                },
            )
            raise BrowserClientError(f"Failed to create profile - {e}")


    def create_batch_profiles(
        self,
        batch: MLXCreateBatchProfilesDynamicConfig,
    ) -> List[Dict[str, Any]]:
        """
        Create profiles in a batch. Performs a single `_ensure_signed_in()` BEFORE the loop
        to avoid repeated logins. Each profile is created via `create_profile`, which handles
        its own per-profile logging. This method only logs one batch-level success/failure.

        Logging/Errors: On success, logs a single batch debug entry; on failure, logs a single
        batch exception and raises `BrowserClientError`.
        """
        try:
            self._ensure_signed_in()

            created_profiles: List[Dict[str, Any]] = []
            for dynamic in batch.profiles_to_create:
                use_stealthfox_bool = random.choice([True, False])
                created_ids = self.create_profile(dynamic=dynamic, use_stealthfox=use_stealthfox_bool)
                statuses.append(created)
                self.client_status.wipe_self()

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "batch_profile_creation"
            self.client_status.log_debug(
                message="Batch profile creation success",
                extra={
                    "requested_len": len(batch.profiles_to_create),
                    "created_len": len(statuses),
                    "created_profiles": created_profiles
                },
            )
            self.client_status.wipe_self()
            return statuses

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "batch_profile_creation"
            self.client_status.log_exception(
                message=f"Failed batch profile creation - {e}",
                extra={"requested_len": len(batch.profiles_to_create)},
            )
            raise BrowserClientError(f"Failed batch profile creation - {e}")


    # ---------- Profile helpers ----------

    def remove_profiles(self, ids: MLXIdsBody) -> ClientStatusResponse:
        """
        Permanently remove a list of profiles.
        """
        try:
            self._ensure_signed_in()

            id_list = [str(u) for u in ids.profile_uuids]
            resp = self.client.remove_profiles(id_list)

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "remove_profiles"
            self.client_status.log_debug(
                message="Removed profiles success",
                extra={
                    "requested_ids": id_list,
                },
            )
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "remove_profiles"
            self.client_status.log_exception(
                message=f"Failed to remove profiles - {e}",
                extra={"requested_ids": [str(u) for u in ids.profile_uuids]},
            )
            raise BrowserClientError(f"Failed to remove profiles - {e}")

    def get_profile_metas(self, ids: MLXIdsBody) -> ClientStatusResponse:
        """
        Fetch profile metadata for a set of profile IDs.
        """
        try:
            self._ensure_signed_in()

            id_list = [str(u) for u in ids.profile_uuids]
            metas = self.client.get_profile_metas(id_list)

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "get_profile_metas"
            self.client_status.log_debug(
                message="Fetched profile metas",
                extra={
                    "count": len(metas) if isinstance(metas, list) else None,
                    "profile_metas": metas
                },
            )
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "get_profile_metas"
            self.client_status.log_exception(
                message=f"Failed to fetch profile metas - {e}",
                extra={"requested_ids": [str(u) for u in ids.profile_uuids]},
            )
            raise BrowserClientError(f"Failed to fetch profile metas - {e}")

    # ---------- Workspaces / folders ----------

    def get_user_workspaces(self) -> ClientStatusResponse:
        """
        Return available workspaces for the authenticated user.
        """
        try:
            self._ensure_signed_in()

            spaces = self.client.get_user_workspaces()

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "get_user_workspaces"
            self.client_status.log_debug(
                message="Fetched user workspaces",
                extra={"workspaces": spaces},
            )
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "get_user_workspaces"
            self.client_status.log_exception(f"Failed to fetch user workspaces - {e}")
            raise BrowserClientError(f"Failed to fetch user workspaces - {e}")

    def get_workspace_folders(self, workspace_uuid: str) -> ClientStatusResponse:
        """
        Return folders under a given workspace.
        """
        try:
            self._ensure_signed_in()

            folders = self.client.get_workspace_folders(workspace_uuid)

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "get_workspace_folders"
            self.client_status.log_debug(
                message="Fetched workspace folders",
                extra={
                    "workspace_uuid": workspace_uuid,
                    "folders": folders,
                },
            )
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "get_workspace_folders"
            self.client_status.log_exception(
                message=f"Failed to fetch workspace folders - {e}",
                extra={"workspace_uuid": workspace_uuid},
            )
            raise BrowserClientError(f"Failed to fetch workspace folders - {e}")

    def stop_all_profiles(self, stop_type: Literal["all", "regular", "quick"] = "all") -> ClientStatusResponse:
        """
        Stop all launched profiles (regular/quick/all) via Launcher.
        """
        try:
            self._ensure_signed_in()
            self.client.stop_all_profiles(stop_type=stop_type)

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "stop_all_profiles"
            self.client_status.log_debug(
                message="Stopped all running profiles",
                extra={"type": stop_type},
            )
            return self.client_status
        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "stop_all_profiles"
            self.client_status.log_exception(
                message=f"Failed to stop all profiles - {e}",
                extra={"type": stop_type},
            )
            raise BrowserClientError(f"Failed to stop all profiles - {e}")

    def search_profiles_get_all(
        self,
        *,
        include_removed: bool = False,
        storage_type: Literal["all", "cloud", "local"] = "all",
        order_by: Literal["name", "created_at", "updated_at", "started_at", "removed_at"] = "name",
        sort: Literal["asc", "desc"] = "asc",
        folder_id: Optional[str] = None,
    ) -> ClientStatusResponse:
        """
        Get ALL profiles by paging the Search Profiles endpoint.
        Returns the aggregated list of profile objects.
        """
        try:
            self._ensure_signed_in()
            profiles = self.client.search_profiles_all(
                include_removed=include_removed,
                storage_type=storage_type,
                order_by=order_by,
                sort=sort,
                folder_id=folder_id,
            )

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "search_profiles_get_all"
            self.client_status.log_debug(
                message="Fetched all profiles via search",
                extra={
                    "count": len(profiles), 
                    "fetched_profiles": profiles
                },
            )
            return profiles

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.MULTILOGIN
            self.client_status.action = "search_profiles_get_all"
            self.client_status.log_exception(
                message=f"Failed to search profiles - {e}",
            )
            raise BrowserClientError(f"Failed to search profiles - {e}")
