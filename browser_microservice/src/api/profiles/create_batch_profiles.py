from flask.views import MethodView, request
from pydantic import ValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.schemas.pydantic.profile_schemas import CreateBatchProfilesSchema
from src.core.kameleo_core.kameleo_profile_service import KameleoProfileService


log = setup_logger("api.profiles.create_batch_profiles")

class CreateBatchProfilesPost(MethodView):

    @handle_server_errors
    def post(self):
        """
        Create a batch of profiles. We don't yet export profiles, this we can do in the future.
        """
        data = request.json
        try:
            schema = CreateBatchProfilesSchema.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of incoming create batch profiles failed - {e}")
            return {"Error": f"Validation of incoming create batch profiles failed - {e}"}, 404

        # Setup these vars
        kameleo_service = KameleoProfileService()
        num_fps_needed = len(schema.profiles_to_create)
        fingerprints = []

        # Create fingerprints
        while len(fingerprints) < num_fps_needed:
            new_fps = kameleo_service.search_fingerprints()
            if not new_fps:
                break
            fingerprints.extend(new_fps)

        # Create profiles
        paired = list(zip(fingerprints, schema.profiles_to_create))
        created_profiles = []
        for fingerprint, profile_to_create in paired:
            # Create profile
            new_profile = kameleo_service.create_profile(
                body=profile_to_create,
                fingerprint=fingerprint
            )
            created_profiles.append(new_profile.to_json())
            kameleo_service.client_status.wipe_self()
                
        return {"created_profiles": created_profiles}, 201
