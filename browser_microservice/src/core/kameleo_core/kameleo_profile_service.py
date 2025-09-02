import random
from typing import List, Optional, Dict, Any, Tuple
from kameleo.local_api_client import KameleoLocalApiClient
from kameleo.local_api_client.models import (
    CreateProfileRequest, UpdateProfileRequest,
    ProxyChoice, Server, FingerprintPreview, ProfileResponse,
    ExportProfileRequest, ImportProfileRequest
)
from src.config import KAMELEO_HTTP_ENDPOINT, KAMELEO_WS_ENDPOINT, FINGERPRINT_CONFIG, SPOOFING_DICT

from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.error_handling.logging.response_types.client_status_response import ClientStatusResponse, ClientState

from src.schemas.pydantic.profile_schemas import CreateProfileSchema
from src.schemas.pydantic.kameleo_config_schemas import FingerprintConfig, SpoofingConfig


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
            validated_fingerprint_config = FingerprintConfig.model_validate(FINGERPRINT_CONFIG).model_dump() # May remove this
            fps = self.client.fingerprint.search_fingerprints(fingerprint=validated_fingerprint_config)
            return fps

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.action = "searching fingerprints"
            self.client_status.log_exception(message=f"Failure searching fingerprints - {e}")
            self.client_status.wipe_self()
            raise BrowserClientError(f"Failure searching fingerprints - {e}")

    # ---------- Profile Helpers ----------

    def create_profile(self, body: CreateProfileSchema, fingerprint: FingerprintPreview) -> ClientStatusResponse:
        """
        Creates a browser profile. We raise here because this is a helper method, 
        so we want errors to bubble up.
        """
        try: 
            profile_name = f"{body.customer_name}_{body.profile_email}"
            validated_spoofing_dict = SpoofingConfig.model_validate(SPOOFING_DICT).model_dump() 
            req = CreateProfileRequest(
                fingerprint_id=fingerprint.id,
                name=profile_name,
                **validated_spoofing_dict,
            )
            profile: ProfileResponse = self.client.profile.create_profile(req)

            logging_extra_info = {
                "customer_name": body.customer_name,
                "profile_email": body.profile_email,
                "created_profile": profile.to_dict()
            }
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.action = "creating_profile"
            self.client_status.profile_uuid = profile.id
            self.client_status.profile_name = profile.name
            self.client_status.log_success(
                message="Created profile success", 
                extra=logging_extra_info
            )

            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.action = "creating_profile"
            self.client_status.log_exception(
                message=f"Failed to create profile - {e}",
                extra={
                    "customer_name": body.customer_name,
                    "profile_email": body.profile_email,
                    "proxy": body.proxy.to_dict(),
                    "fingerprint": fingerprint.to_dict()
                }
            )
            raise BrowserClientError(f"Failed to create profile - {e}")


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
            self.client_status.action = "update_profile_proxy"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.profile_name = current.name
            self.client_status.log_success(
                message="Updated profile proxy success",
                extra={
                    "new_proxy": new_proxy.to_dict()
                }
            )

            return self.client_status
            
        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.action = "update_profile_proxy"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_exception(f"Failed to update proxy - {e}")
            raise BrowserClientError(f"Failed to update proxy - {e}")


    def get_profile_status(self, profile_uuid: str) -> ClientStatusResponse:
        """
        Return the current status object for a profile with standardized logging.
        """
        try:
            status = self.client.profile.get_profile_status(profile_id=profile_uuid)
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.action = "get_profile_status"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_success(
                message="Fetched profile status",
                extra={
                    "profile_status": status.to_dict()
                }
            )
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.action = "get_profile_status"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_exception(f"Failed to get profile status - {e}")
            raise BrowserClientError(f"Failed to get profile status - {e}")


    def upgrade_profile(self, profile_uuid: str) -> ClientStatusResponse:
        """
        Upgrade an older profile to the current kernel/format with standardized logging.
        """
        try:
            resp = self.client.profile.upgrade_profile_kernel(profile_id=profile_uuid)
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.action = "upgrade_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_success("Upgraded profile")
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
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
            self.client_status.action = "export_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_success(
                message="Exported profile success",
                extra={
                    "export_path": path,
                }
            )
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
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
            self.client_status.action = "import_profile"
            self.client_status.profile_uuid = getattr(imported, "id", None)
            self.client_status.profile_name = getattr(imported, "name", None)
            self.client_status.log_success(
                message="Imported profile success",
                extra={
                    "original_import_path": path,
                    "imported_profile": imported.to_dict()
                }
            )
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.action = "import_profile"
            self.client_status.log_exception(
                message=f"Failed to import profile - {e}",
                extra={"original_import_path": path}
            )
            raise BrowserClientError(f"Failed to import profile - {e}")

    def delete_profile(self, profile_uuid: str) -> ClientStatusResponse:
        """
        Delete a profile with standardized logging.
        """
        try:
            self.client.profile.delete_profile(profile_id=profile_uuid)
            self.client_status.current_status = ClientState.SUCCESS
            self.client_status.action = "delete_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_success("Deleted profile")
            return self.client_status

        except Exception as e:
            self.client_status.current_status = ClientState.FAILURE
            self.client_status.action = "delete_profile"
            self.client_status.profile_uuid = profile_uuid
            self.client_status.log_exception(f"Failed to delete profile - {e}")
            raise BrowserClientError(f"Failed to delete profile - {e}")

        
