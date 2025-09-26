from flask.views import MethodView
from flask import request
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.schemas.pydantic.kameleo.profile_schemas import KameleoUpdateBatchProxiesSchema
from src.core.kameleo_core.kameleo_profile_service import KameleoProfileService
from src.config import LOG_LEVEL


log = setup_logger("api.profile_kameleo.update_batch_proxies", LOG_LEVEL)

class UpdateBatchProfilesProxyPost(MethodView):
    """
    Update proxies on a batch of profiles.
    """
    @handle_server_errors
    def post(self):
        data = request.json
        try:
            schema = KameleoUpdateBatchProxiesSchema.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of incoming batch proxy updates failed - {e}")
            return {"Error": f"Validation of incoming batch proxy updates failed - {e}"}, 404

        kameleo_service = KameleoProfileService()
        updated_profiles = []

        for upd in schema.updates:
            status = kameleo_service.update_profile_proxy(
                profile_uuid=str(upd.profile_uuid),
                new_proxy=upd.new_proxy
            )
            updated_profiles.append(status.to_json())
            kameleo_service.client_status.wipe_self()

        return {"updated_profiles": updated_profiles}, 200
