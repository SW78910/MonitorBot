from flask.views import MethodView, request
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.kameleo_core.kameleo_profile_service import KameleoProfileService
from src.config import LOG_LEVEL

log_clean_workspace = setup_logger("api.profile_kameleo.clean_workspace", LOG_LEVEL)


class CleanWorkspacePost(MethodView):
    """
    Clean the workspace by stopping and deleting all profiles.
    """
    @handle_server_errors
    def post(self):
        kameleo_service = KameleoProfileService()
        deleted_profiles = kameleo_service.clean_workspace()
        kameleo_service.client_status.wipe_self()
        return {"deleted_profiles": deleted_profiles}, 200