from flask.views import MethodView, request
from pydantic import ValidationError
from error_handling.logging.logging_config import setup_logger
from error_handling.logging.task_status import BrowserTaskStatus, TaskStatus
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError
from core.kameleo_core.script_task_manager import ScriptTaskManager
from schemas.script_input_schemas import VGGCheckoutBody
from schemas.mapping.browser_script_types import BrowserScriptTypes
from schemas.mapping.script_model_mapper import ScriptModelMapper
from error_handling.custom_errors.api_error_handling import handle_server_errors

log = setup_logger("api.vgg.checkout")

class VGGCheckoutPost(MethodView):
    @handle_server_errors
    def post(self):
        """
        Start a profile and trigger the VGG_CHECKOUT script.
        """
        data = request.json
        try:
            schema = VGGCheckoutBody.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of vgg checkout post schema failed - {e}")
            return {f"Validation of vgg checkout post schema failed - {e}"}, 404

        model_mapper = ScriptModelMapper(
            script_type=BrowserScriptTypes.VGG_CHECKOUT,
            model=schema
        )
        script_task_manager = ScriptTaskManager()
        script_status_response = script_task_manager.run_script_task(script_model_mapper=model_mapper)

        return {"status": script_status_response.to_json()}, 201
