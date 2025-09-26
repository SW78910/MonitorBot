import random
from typing import List, Optional, Dict, Any, Tuple
from kameleo.local_api_client import KameleoLocalApiClient
from kameleo.local_api_client.models import (
    CreateProfileRequest, UpdateProfileRequest,
    ProxyChoice, Server, FingerprintPreview, ProfileResponse,
    ExportProfileRequest, ImportProfileRequest
)
from src.config import KAMELEO_HTTP_ENDPOINT, KAMELEO_WS_ENDPOINT, FINGERPRINT_CONFIG, SPOOFING_DICT
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.error_handling.logging.response_types.client_status_response import ClientStatusResponse, ClientState
from src.schemas.pydantic.kameleo.profile_schemas import KameleoCreateProfileSchema
from src.schemas.pydantic.kameleo.kameleo_config_schemas import FingerprintConfig, SpoofingConfig


class KameleoProfileService:
    """
    Thin wrapper around KameleoLocalApiClient for profile lifecycle and starting/stopping.
    """

    def __init__(self):
        self.client = KameleoLocalApiClient(endpoint=KAMELEO_HTTP_ENDPOINT)
        self.client_status = ClientStatusResponse()

    # ---------- Fingerprint Helper ----------

    def search_fingerprints(self) -> List[FingerprintPreview]:
        """
        Return a list of fingerprint objects using SDK's `search_fingerprints`.
        This SDK generates a random list of 25 fingerprints based on the options you provide.
        We raise here because this is a helper method, so we want errors to bubble up.
        """
        try:
            config_dict = FingerprintConfig.model_validate(FINGERPRINT_CONFIG).model_dump()
            # for key, value in config_dict.items():
            #     if isinstance(value, list):
            #         config_dict[key] = ','.join(value)
            # fps = self.client.fingerprint.search_fingerprints(**config_dict)
            # return fps

            # Works when there's max 2 options - should be made simpler if we move to one browser type only
            config_dict_1 = {}
            config_dict_2 = {}

            for key, value in config_dict.items():
                if isinstance(value, list): 
                    if len(value) == 1:
                        config_dict_1[key] = value[0]
                        config_dict_2[key] = value[0]

                    elif len(value) == 2:
                        config_dict_1[key] = value[0]
                        config_dict_2[key] = value[1]
                    
                    else:
                        config_dict_1[key] = random.choice(value)
                        config_dict_2[key] = random.choice(value)

            fps_1 = self.client.fingerprint.search_fingerprints(**config_dict_1)
            fps_2 = self.client.fingerprint.search_fingerprints(**config_dict_2)

            joined = fps_1[:15] + fps_2[:15] # Newer browser options first so we don't take all 25
            random.shuffle(joined)
            return joined

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "searching fingerprints"
            self.client_status.log_exception(message=f"Failure searching fingerprints - {e}")
            self.client_status.wipe_self()
            raise BrowserClientError(f"Failure searching fingerprints - {e}")

    # ---------- Batch Profile Creation ----------

    def create_profile(self, body: KameleoCreateProfileSchema, fingerprint: FingerprintPreview) -> ClientStatusResponse:
        """
        Creates a browser profile. We raise here because this is a helper method, 
        so we want errors to bubble up.
        """
        try: 
            profile_name = f"{body.customer_name}_{body.profile_email}"
            validated_spoofing = SpoofingConfig.model_validate(SPOOFING_DICT)
            spoofing_dict = validated_spoofing.model_dump(mode='json')

            # Wrap choice fields with {'value': value}
            choice_keys = {
                'webgl_meta', 'timezone', 'geolocation', 'web_rtc', 'screen',
                'device_memory', 'hardware_concurrency'
            }
            for key in choice_keys:
                if key in spoofing_dict:
                    spoofing_dict[key] = {'value': spoofing_dict[key]}

            req = CreateProfileRequest(
                fingerprint_id=fingerprint.id,
                name=profile_name,
                proxy=body.proxy,
                **spoofing_dict,
            )
            profile: ProfileResponse = self.client.profile.create_profile(req)
            profile_dict = profile.to_dict()

            condensed_fingerprint = {
                "id": profile_dict.get("fingerprint").get("id"),
                "browser": profile_dict.get("fingerprint").get("browser"),
                "os": profile_dict.get("fingerprint").get("os"),
                "device": profile_dict.get("fingerprint").get("device"),
                "resolution": profile_dict.get("fingerprint").get("resolution"),
                "geoLocation": profile_dict.get("fingerprint").get("geoLocation"),
                "userAgent": profile_dict.get("fingerprint").get("userAgent"),
                "webglMeta": profile_dict.get("fingerprint").get("webglMeta"),
                "version": profile_dict.get("fingerprint").get("version"),
                "num_fonts": len(profile_dict.get("fingerprint").get("fonts", []))
            }
            profile_dict["fingerprint"] = condensed_fingerprint

            logging_extra_info = {
                "customer_name": body.customer_name,
                "profile_email": body.profile_email,
                "created_profile": profile_dict
            }
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "profile_creation"
            self.client_status.profile_uuid = profile.id
            self.client_status.profile_name = profile.name
            self.client_status.log_debug(
                message="Created profile success", 
                extra=logging_extra_info
            )

            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "profile_creation"
            self.client_status.log_exception(
                message=f"Failed to create profile - {e}",
                extra={
                    "customer_name": body.customer_name,
                    "profile_email": body.profile_email,
                    "proxy": body.proxy.to_dict(),
                    "fingerprint_info": {
                        "id": fingerprint.to_dict().get("id"),
                        "browser": fingerprint.to_dict().get("browser"),
                        "os": fingerprint.to_dict().get("os"),
                        "device": fingerprint.to_dict().get("device"),
                        "resolution": fingerprint.to_dict().get("resolution"),
                        "geoLocation": fingerprint.to_dict().get("geoLocation"),
                        "userAgent": fingerprint.to_dict().get("userAgent"),
                        "webglMeta": fingerprint.to_dict().get("webglMeta"),
                        "version": fingerprint.to_dict().get("version"),
                        "num_fonts": len(fingerprint.to_dict().get("fonts", []))
                    }
                }
            )
        raise BrowserClientError(f"Failed to create profile - {e}")

    def create_batch_profiles(self, profiles_to_create: List[KameleoCreateProfileSchema]) -> List[Dict[str, Any]]:
        """
        Create a batch of profiles using fingerprints fetched in batches, taking the first 10 newest from each search.
        """
        num_needed = len(profiles_to_create)
        fingerprints: List[FingerprintPreview] = []

        while len(fingerprints) < num_needed:
            new_fps = self.search_fingerprints()
            if not new_fps:
                break
            fingerprints.extend(new_fps)  

        if len(fingerprints) < num_needed:
            raise BrowserClientError(f"Could not fetch enough fingerprints. Got {len(fingerprints)}, needed {num_needed}")

        # Pair and create
        created_statuses: List[ClientStatusResponse] = []
        for fp, body in zip(fingerprints, profiles_to_create):
            status = self.create_profile(body=body, fingerprint=fp)
            created_statuses.append(status.to_json())
            self.client_status.wipe_self()

        return created_statuses

    # ---------- Profile Helpers ----------

    def update_profile_proxy(self, profile_uuid: str, new_proxy: ProxyChoice) -> ClientStatusResponse:
        """
        Overwrite an existing profile's proxy.
        Mirrors error-handling/logging style of the helpers above.
        """
        try:
            current = self.client.profile.read_profile(profile_uuid) 
            req = UpdateProfileRequest(id=profile_uuid, name=current.name, proxy=new_proxy)
            resp = self.client.profile.update_profile(profile_uuid, req)

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "update_profile_proxy"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.profile_name = current.name
            self.client_status.log_debug(
                message="Updated profile proxy success",
                extra={
                    "new_proxy": new_proxy.to_dict()
                }
            )

            return self.client_status
            
        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "update_profile_proxy"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_exception(f"Failed to update proxy - {e}")
            raise BrowserClientError(f"Failed to update proxy - {e}")


    def get_profile_status(self, profile_uuid: str) -> Dict[str, Any]:
        """
        Return the current status object for a profile with standardized logging.
        """
        try:
            status = self.client.profile.get_profile_status(profile_id=profile_uuid)
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "get_profile_status"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_debug(
                message="Fetched profile status",
                extra={
                    "profile_status": status.to_dict()
                }
            )
            # Wipe so we can redo client status on next fetch
            self.client_status.wipe_self()
            return status.to_dict()

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "get_profile_status"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_exception(f"Failed to get profile status - {e}")
            raise BrowserClientError(f"Failed to get profile status - {e}")

    def delete_profile(self, profile_uuid: str) -> ClientStatusResponse:
        """
        Delete a profile with standardized logging.
        """
        try:
            self.client.profile.delete_profile(profile_id=profile_uuid)
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "delete_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_debug("Deleted profile")
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "delete_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_exception(f"Failed to delete profile - {e}")
            raise BrowserClientError(f"Failed to delete profile - {e}")

    def clean_workspace(self) -> List[Dict[str, Any]]:
        """
        Clean the workspace by stopping (best-effort) and deleting all profiles.
        Returns a list of ClientStatusResponse JSONs for deleted profiles.
        """
        deleted_statuses: List[Dict[str, Any]] = []
        try:
            profiles = self.client.profile.list_profiles()

            for profile in profiles:
                # Best-effort stop; ignore if already stopped or not running
                try:
                    self.client.profile.stop_profile(profile_id=profile.id)
                except Exception:
                    pass

                status = self.delete_profile(profile_uuid=profile.id)
                deleted_statuses.append(status.to_json())
                self.client_status.wipe_self()

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "clean_workspace"
            self.client_status.log_debug(
                message="Cleaned workspace",
                extra={"num_deleted": len(deleted_statuses)},
            )
            return deleted_statuses

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "clean_workspace"
            self.client_status.log_exception(f"Failed to clean workspace - {e}")
            raise BrowserClientError(f"Failed to clean workspace - {e}")

    def get_all_profiles(self) -> List[Dict[str, Any]]:
        """
        Return all profiles currently in the workspace.
        Uses the SDK's list_profiles and logs via ClientStatusResponse.
        Returns a list of dicts with a condensed fingerprint payload.
        """
        try:
            profiles = self.client.profile.list_profiles()
            profiles_out: List[Dict[str, Any]] = []

            for p in profiles:
                profiles_out.append(p.to_dict())

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "list_profiles"
            self.client_status.log_debug(
                message="Fetched all profiles in workspace",
                extra={"num_profiles": len(profiles_out)},
            )
            self.client_status.wipe_self()
            return profiles_out

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "list_profiles"
            self.client_status.log_exception(f"Failed to list profiles - {e}")
            raise BrowserClientError(f"Failed to list profiles - {e}")

    def upgrade_profile(self, profile_uuid: str) -> ClientStatusResponse:
        """
        Upgrade an older profile to the current kernel/format with standardized logging.
        """
        try:
            resp = self.client.profile.upgrade_profile_kernel(profile_id=profile_uuid)
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "upgrade_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_debug("Upgraded profile")
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "upgrade_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_exception(f"Failed to upgrade profile - {e}")
            raise BrowserClientError(f"Failed to upgrade profile - {e}")

    def export_profile(self, profile_uuid: str, path: str) -> ClientStatusResponse:
        """
        Export a virtual browser profile to a .kameleo file at the given path.
        We raise here because this is a helper method, so we want errors to bubble up.
        """
        try:
            req = ExportProfileRequest(path=path)
            self.client.profile.export_profile(profile_uuid, req)
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "export_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_debug(
                message="Exported profile success",
                extra={
                    "export_path": path,
                }
            )
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "export_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_exception(
                message=f"Failed to export profile - {e}",
                extra={
                    "export_path": path,
                }
            )
            raise BrowserClientError(f"Failed to export profile - {e}")

    def import_profile(self, path: str) -> ClientStatusResponse:
        """
        Import a virtual browser profile from a .kameleo file at the given path.
        We raise here because this is a helper method, so we want errors to bubble up.
        """
        try:
            imported: ProfileResponse = self.client.profile.import_profile(ImportProfileRequest(path=path))

            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "import_profile"
            self.client_status.profile_uuid = getattr(imported, "id", None)
            self.client_status.profile_name = getattr(imported, "name", None)
            self.client_status.log_debug(
                message="Imported profile success",
                extra={
                    "original_import_path": path,
                    "imported_profile": imported.to_dict()
                }
            )
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.headless_browser_type = HeadlessBrowserType.KAMELEO
            self.client_status.action = "import_profile"
            self.client_status.log_exception(
                message=f"Failed to import profile - {e}",
                extra={"original_import_path": path}
            )
            raise BrowserClientError(f"Failed to import profile - {e}")