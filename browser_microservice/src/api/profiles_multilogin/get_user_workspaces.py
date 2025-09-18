from flask.views import MethodView
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.multilogin_core.multilogin_profile_service import MultiloginProfileService
from src.config import LOG_LEVEL

log = setup_logger("api.profiles_multilogin.get_user_workspaces", LOG_LEVEL)

class MLXGetUserWorkspacesGet(MethodView):
    @handle_server_errors
    def get(self):
        """
        Return the authenticated user's MLX workspaces.
        Returns ClientStatusResponse.to_json() (workspaces in `extra`).
        """
        svc = MultiloginProfileService()
        resp = svc.get_user_workspaces()
        return resp.to_json(), 200
