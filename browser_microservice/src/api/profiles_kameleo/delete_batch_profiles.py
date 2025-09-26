from flask.views import MethodView, request
from pydantic import ValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.schemas.pydantic.kameleo.profile_schemas import KameleoDeleteBatchProfilesSchema
from src.core.kameleo_core.kameleo_profile_service import KameleoProfileService
from src.config import LOG_LEVEL


log = setup_logger("api.profile_kameleo.delete_batch_profiles", LOG_LEVEL)

class DeleteBatchProfilesPost(MethodView):
    """
    Delete a batch of profiles.
    """
    @handle_server_errors
    def post(self):
        data = request.json
        try:
            schema = KameleoDeleteBatchProfilesSchema.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of incoming delete batch profiles failed - {e}")
            return {"Error": f"Validation of incoming delete batch profiles failed - {e}"}, 404

        kameleo_service = KameleoProfileService()
        deleted_profiles = []

        for profile_uuid in schema.profiles_to_delete:
            status = kameleo_service.delete_profile(profile_uuid=str(profile_uuid))
            deleted_profiles.append(status.to_json())
            kameleo_service.client_status.wipe_self()

        return {"deleted_profiles": deleted_profiles}, 200
