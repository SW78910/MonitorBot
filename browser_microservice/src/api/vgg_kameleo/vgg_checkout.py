from flask.views import MethodView, request
from pydantic import ValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.core.script_task_manager import ScriptTaskManager
from src.schemas.pydantic.kameleo.script_schemas import KameleoVGGCheckoutBody
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.script_model_mapper import ScriptModelMapper
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.config import LOG_LEVEL

log = setup_logger("api.vgg_kameleo.checkout", LOG_LEVEL)

class VGGCheckoutPost(MethodView):
    @handle_server_errors
    def post(self):
        """
        Start a profile and trigger the VGG_CHECKOUT script.
        """
        data = request.json
        try:
            schema = KameleoVGGCheckoutBody.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of vgg checkout post schema failed - {e}")
            return {"Error": f"Validation of vgg checkout post schema failed - {e}"}, 404

        model_mapper = ScriptModelMapper(
            script_type=BrowserScriptTypes.KAMELEO_VGG_CHECKOUT,
            headless_browser_type=HeadlessBrowserType.KAMELEO,
            model=schema
        )
        script_task_manager = ScriptTaskManager()
        script_response = script_task_manager.run_script_task(script_model_mapper=model_mapper)

        return script_response, 201
