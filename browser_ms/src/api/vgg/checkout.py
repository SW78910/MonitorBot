from flask.views import MethodView, request
from pydantic import ValidationError
from error_handling.logging.logging_config import setup_logger
from error_handling.logging.task_status import BrowserTaskStatus, TaskStatus
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError
from core.task_manager import TaskManager
from schemas.script_input_schemas import VGGCheckoutBody
from schemas.browser_script_types import BrowserScriptTypes

log = setup_logger("api.vgg.checkout")

class VGGCheckoutPost(MethodView):
    def post(self):
        """
        Start a profile (by id or tag) and trigger the VGG_CHECKOUT script (commented out).
        """
        try:
            payload = request.get_json(force=True, silent=False)
            body = VGGCheckoutBody.model_validate(payload)
        except ValidationError as e:
            log.error("Validation failed", extra={"errors": e.errors()})
            return {"error": "Validation failed", "details": e.errors()}, 400

        if not body.profile_id and not body.profile_tag:
            return {"error": "Provide profile_id or profile_tag"}, 400

        tm = TaskManager()
        env = {
            "EMAIL": str(body.email),
            "PASSWORD": body.password.get_secret_value(),
            "LISTING_URL": str(body.listing_info.url),
            "LISTING_ID": body.listing_info.listing_id,
            "EVENT_ID": body.listing_info.event_id,
            "CATEGORY_ID": body.listing_info.category_id,
            "MIN_PRICE": str(body.listing_info.min_price),
            "TICKET_QUANTITY": str(body.listing_info.ticket_quantity),
            "CARD_LAST4": body.last_four_digits,
        }

        extra = {
            "url": str(body.listing_info.url),
            "ticket_quantity": body.listing_info.ticket_quantity,
            "last_four_digits": body.last_four_digits,
            "listing_info": body.listing_info.model_dump(),
        }

        status = tm.run_vgg_script(
            script_type=BrowserScriptTypes.VGG_CHECKOUT,
            profile_id=body.profile_id,
            profile_tag=body.profile_tag,
            email=str(body.email),
            proxy=body.proxy_override,
            retries=body.retries,
            script_env=env,
            extra_log=extra,
        )

        return {"status": status.current_status.value, "context": status.to_json()}, 200 if status.current_status == TaskStatus.SUCCESS else 500
