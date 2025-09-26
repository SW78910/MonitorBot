from flask.views import MethodView, request
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.kameleo_core.kameleo_profile_service import KameleoProfileService
from src.schemas.pydantic.kameleo.profile_schemas import KameleoGetProfilesStatusSchema
from src.config import LOG_LEVEL

log_get_profiles_status = setup_logger("api.profile_kameleo.get_profiles_status", LOG_LEVEL)


class GetProfileStatusesGet(MethodView):
    """
    Get status for a list of profiles.
    """
    @handle_server_errors
    def get(self):
        data = request.json
        try:
            schema = KameleoGetProfilesStatusSchema.model_validate(data)
        except Exception as e:
            log_get_profiles_status.exception(
                f"Validation of incoming get profiles status failed - {e}"
            )
            return {"Error": f"Validation of incoming get profiles status failed - {e}"}, 404

        kameleo_service = KameleoProfileService()
        statuses = []

        for profile_uuid in schema.profile_uuids:
            status = kameleo_service.get_profile_status(profile_uuid=str(profile_uuid))
            statuses.append(status)

        return {"profile_statuses": statuses}, 200




