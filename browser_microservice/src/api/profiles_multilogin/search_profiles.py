from flask.views import MethodView, request
from pydantic import ValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.multilogin_core.multilogin_profile_service import MultiloginProfileService
from src.schemas.pydantic.multilogin.profile_schemas import MLXProfileSearch
from src.config import LOG_LEVEL

log = setup_logger("api.profiles_multilogin.search_profiles", LOG_LEVEL)

class MLXSearchProfilesPost(MethodView):
    @handle_server_errors
    def post(self):
        """
        Search MLX profiles (server does a get-all sweep, optional filtering by folder/order/sort).
        Returns {"profiles": [...]}.
        """
        data = request.json or {}
        try:
            schema = MLXProfileSearch.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of MLX profile search schema failed - {e}")
            return {"Error": f"Validation of MLX profile search schema failed - {e}"}, 404

        svc = MultiloginProfileService()
        profiles = svc.search_profiles_get_all(
            include_removed=schema.is_removed,
            storage_type=schema.storage_type,
            order_by=schema.order_by,
            sort=schema.sort,
            folder_id=schema.folder_id,
        )
        return profiles.to_json(), 200
