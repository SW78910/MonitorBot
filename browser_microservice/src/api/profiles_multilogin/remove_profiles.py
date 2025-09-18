from flask.views import MethodView, request
from pydantic import ValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.multilogin_core.multilogin_profile_service import MultiloginProfileService
from src.core.multilogin_core.multilogin_config_schemas import MLXIdsBody
from src.config import LOG_LEVEL

log = setup_logger("api.profiles_multilogin.remove_profiles", LOG_LEVEL)

class MLXRemoveProfilesPost(MethodView):
    @handle_server_errors
    def post(self):
        """
        Permanently remove MLX profiles by UUID.
        Returns ClientStatusResponse.to_json().
        """
        data = request.json
        try:
            schema = MLXIdsBody.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of MLX remove profiles schema failed - {e}")
            return {"Error": f"Validation of MLX remove profiles schema failed - {e}"}, 404

        svc = MultiloginProfileService()
        resp = svc.remove_profiles(schema)
        return resp.to_json(), 200
