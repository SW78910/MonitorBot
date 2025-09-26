from flask.views import MethodView, request
from pydantic import ValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.script_task_manager import ScriptTaskManager
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.schemas.pydantic.multilogin.script_schemas import MLXVGGCheckoutBody
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.script_model_mapper import ScriptModelMapper
from src.config import LOG_LEVEL

log = setup_logger("api.vgg_multilogin.checkout", LOG_LEVEL)

class MLXVGGCheckoutPost(MethodView):
    @handle_server_errors
    def post(self):
        """
        Start a Multilogin profile and trigger the VGG_CHECKOUT script.
        Returns ScriptStatusResponse.to_json().
        """
        data = request.json
        try:
            schema = MLXVGGCheckoutBody.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of MLX VGG_CHECKOUT body failed - {e}")
            return {"Error": f"Validation of MLX VGG_CHECKOUT body failed - {e}"}, 404

        model_mapper = ScriptModelMapper(
            script_type=BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT,
            headless_browser_type=HeadlessBrowserType.MULTILOGIN,
            model=schema
        )
        task_mgr = ScriptTaskManager()
        script_status = task_mgr.run_script_task(script_model_mapper=model_mapper)
        return script_status.to_json(), 201
