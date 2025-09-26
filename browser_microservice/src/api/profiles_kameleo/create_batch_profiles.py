from flask.views import MethodView, request
from pydantic import ValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.schemas.pydantic.kameleo.profile_schemas import KameleoCreateBatchProfilesSchema
from src.core.kameleo_core.kameleo_profile_service import KameleoProfileService
from src.config import LOG_LEVEL


log = setup_logger("api.profile_kameleo.create_batch_profiles", LOG_LEVEL)

class CreateBatchProfilesPost(MethodView):

    @handle_server_errors
    def post(self):
        """
        Create a batch of profiles. We don't yet export profiles, this we can do in the future.
        """
        data = request.json
        try:
            schema = KameleoCreateBatchProfilesSchema.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of incoming create batch profiles failed - {e}")
            return {"Error": f"Validation of incoming create batch profiles failed - {e}"}, 404

        kameleo_service = KameleoProfileService()
        created_profiles = kameleo_service.create_batch_profiles(schema.profiles_to_create)
        return {"created_profiles": created_profiles}, 201