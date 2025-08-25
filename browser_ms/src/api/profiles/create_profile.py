from flask.views import MethodView, request
from pydantic import ValidationError
from error_handling.logging.logging_config import setup_logger
from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError
from core.kameleo_service import KameleoService
from schemas.profile_create_schema import CreateProfileBody

log = setup_logger("api.profiles.create")

class ProfilesCreatePost(MethodView):
    def post(self):
        """
        Create a single Kameleo profile with exhaustive spoofing options.
        Name is constructed to embed your tag for easy filtering later.
        """
        try:
            payload = request.get_json(force=True, silent=False)
            body = CreateProfileBody.model_validate(payload)
        except ValidationError as e:
            log.error("Validation failed", extra={"errors": e.errors()})
            return {"error": "Validation failed", "details": e.errors()}, 400

        try:
            svc = KameleoService()
            result = svc.create_profile(body)
            profile = result["profile"]
            fp = result["fingerprint"]

            resp = {
                "profile_id": profile.id,
                "name": profile.name,
                "status": getattr(getattr(profile, "status", None), "lifetime_state", None),
                "fingerprint": {
                    "id": fp.id,
                    "browser_product": getattr(fp, "browser_product", None),
                    "browser_version": getattr(fp, "browser_version", None),
                    "device_type": getattr(fp, "device_type", None),
                    "language": getattr(fp, "language", None),
                },
            }
            log.info("Profile created", extra=resp)
            return resp, 201

        except (SchemaValidationError, BrowserInstanceError) as e:
            log.error("Profile creation error", extra={"error": str(e)})
            return {"error": str(e)}, 400
        except Exception as e:
            log.exception("Unexpected error during profile creation", extra={"error": str(e)})
            return {"error": "Internal server error"}, 500
