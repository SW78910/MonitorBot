from flask.views import MethodView, request
from pydantic import BaseModel
from typing import Literal
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.multilogin_core.multilogin_profile_service import MultiloginProfileService
from src.config import LOG_LEVEL

log = setup_logger("api.profiles_multilogin.stop_all_profiles", LOG_LEVEL)


class MLXStopAllProfilesPost(MethodView):
    @handle_server_errors
    def post(self):
        """
        Stop all running MLX profiles (Launcher): all/regular/quick.
        Returns ClientStatusResponse.to_json().
        """
        svc = MultiloginProfileService()
        resp = svc.stop_all_profiles()
        return resp.to_json(), 200
