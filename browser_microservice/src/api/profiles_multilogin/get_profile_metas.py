from flask.views import MethodView, request
from pydantic import ValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.multilogin_core.multilogin_profile_service import MultiloginProfileService
from src.core.multilogin_core.multilogin_config_schemas import MLXIdsBody
from src.config import LOG_LEVEL

log = setup_logger("api.profiles_multilogin.get_profile_metas", LOG_LEVEL)

class MLXGetProfileMetasPost(MethodView):
    @handle_server_errors
    def post(self):
        """
        Fetch metadata for a set of MLX profile UUIDs.
        Returns ClientStatusResponse.to_json() (metas are in `extra`).
        """
        data = request.json
        try:
            schema = MLXIdsBody.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of MLX get_profile_metas schema failed - {e}")
            return {"Error": f"Validation of MLX get_profile_metas schema failed - {e}"}, 404

        svc = MultiloginProfileService()
        resp = svc.get_profile_metas(schema)
        return resp.to_json(), 200
