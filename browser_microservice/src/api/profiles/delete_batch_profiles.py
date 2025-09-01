from flask.views import MethodView, request
from pydantic import ValidationError
from error_handling.logging.logging_config import setup_logger
from error_handling.custom_errors.api_error_handling import handle_server_errors
from schemas.profile_create_schema import DeleteBatchProfilesSchema
from kameleo_core.kameleo_service import KameleoProfileService


log = setup_logger("api.delete_batch_profiles")

class ProfilesDeleteBatchPost(MethodView):
    """
    Delete a batch of profiles.
    """
    @handle_server_errors
    def post(self):
        data = request.json
        try:
            schema = DeleteBatchProfilesSchema.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of incoming delete batch profiles failed - {e}")
            return {f"Validation of incoming delete batch profiles failed - {e}"}, 404

        kameleo_service = KameleoProfileService()
        deleted_profiles = []

        for profile_uuid in schema.profiles_to_delete:
            status = kameleo_service.delete_profile(profile_uuid=str(profile_uuid))
            deleted_profiles.append(status.to_json())
            kameleo_service.client_status.wipe_self()

        return {"deleted_profiles": deleted_profiles}, 200
