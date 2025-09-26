from flask.views import MethodView, request
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.kameleo_core.kameleo_profile_service import KameleoProfileService
from src.config import LOG_LEVEL

log_get_all_profiles = setup_logger("api.profile_kameleo.get_all_profiles", LOG_LEVEL)


class GetAllProfilesGet(MethodView):
    """
    Get all profiles in the workspace.
    """
    @handle_server_errors
    def get(self):
        kameleo_service = KameleoProfileService()
        profiles = kameleo_service.get_all_profiles()
        return {"profiles": profiles}, 200
