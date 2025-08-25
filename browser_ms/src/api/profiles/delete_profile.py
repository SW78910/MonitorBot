from flask.views import MethodView, request
from pydantic import BaseModel, Field, ValidationError
from typing import Optional
from error_handling.logging.logging_config import setup_logger
from core.kameleo_service import KameleoService

log = setup_logger("api.profiles.delete")

class DeleteBody(BaseModel):
    profile_id: Optional[str] = None
    tag: Optional[str] = None

class ProfilesDeletePost(MethodView):
    def post(self):
        """
        Delete a single profile by id or all profiles matching a tag.
        """
        try:
            payload = request.get_json(force=True, silent=False)
            body = DeleteBody.model_validate(payload)
        except ValidationError as e:
            log.error("Validation failed", extra={"errors": e.errors()})
            return {"error": "Validation failed", "details": e.errors()}, 400

        svc = KameleoService()
        if body.profile_id:
            svc.delete_profile(body.profile_id)
            log.info("Deleted profile", extra={"profile_id": body.profile_id})
            return {"deleted": [body.profile_id]}, 200

        if body.tag:
            targets = [p.id for p in svc.find_profiles_by_tag(body.tag)]
            for pid in targets:
                svc.delete_profile(pid)
            log.info("Deleted profiles by tag", extra={"tag": body.tag, "count": len(targets)})
            return {"deleted": targets, "tag": body.tag, "count": len(targets)}, 200

        return {"error": "Provide profile_id or tag"}, 400
