from flask.views import MethodView, request
from pydantic import ValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.multilogin_core.multilogin_profile_service import MultiloginProfileService
from src.core.multilogin_core.multilogin_config_schemas import MLXCreateBatchProfilesDynamicConfig
from src.config import LOG_LEVEL

log = setup_logger("api.profiles_multilogin.create_batch_profiles", LOG_LEVEL)

class MLXCreateBatchProfilesPost(MethodView):
    @handle_server_errors
    def post(self):
        """
        Create a batch of Multilogin profiles.
        Returns a simple payload of created profiles (service does its own status logging).
        """
        data = request.json
        try:
            schema = MLXCreateBatchProfilesDynamicConfig.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of incoming MLX create batch profiles failed - {e}")
            return {"Error": f"Validation of incoming MLX create batch profiles failed - {e}"}, 404

        svc = MultiloginProfileService()
        created = svc.create_batch_profiles(schema)
        return {"created_profiles": created}, 201
