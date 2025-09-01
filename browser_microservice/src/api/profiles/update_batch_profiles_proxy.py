from flask.views import MethodView
from flask import request
from error_handling.logging.logging_config import setup_logger
from error_handling.custom_errors.api_error_handling import handle_server_errors
from schemas.profile_create_schema import UpdateBatchProxiesSchema
from kameleo_core.kameleo_service import KameleoProfileService


log = setup_logger("api.update_batch_proxies")

class UpdateBatchProfilesProxyPost(MethodView):
    """
    Update proxies on a batch of profiles.
    """
    @handle_server_errors
    def post(self):
        data = request.json
        try:
            schema = UpdateBatchProxiesSchema.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of incoming batch proxy updates failed - {e}")
            return {f"Validation of incoming batch proxy updates failed - {e}"}, 404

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
