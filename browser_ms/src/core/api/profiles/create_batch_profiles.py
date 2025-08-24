from flask.views import MethodView, request
from pydantic import ValidationError
from error_handling.logging.logging_config import setup_logger
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError
from schemas.profile_create_schema import CreateBatchBody
from core.kameleo_service import KameleoService

log = setup_logger("api.profiles.create_batch")

class ProfilesCreateBatchPost(MethodView):
    def post(self):
        """
        Create N profiles in one shot with the same tag & options.
        """
        try:
            payload = request.get_json(force=True, silent=False)
            body = CreateBatchBody.model_validate(payload)
        except ValidationError as e:
            log.error("Validation failed", extra={"errors": e.errors()})
            return {"error": "Validation failed", "details": e.errors()}, 400

        svc = KameleoService()
        created = []
        for i in range(body.count):
            result = svc.create_profile(body.profile)
            profile = result["profile"]
            created.append({"profile_id": profile.id, "name": profile.name})

        log.info("Batch created", extra={"count": body.count, "tag": body.profile.tag})
        return {"created": created, "count": len(created)}, 201
