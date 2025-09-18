from typing import Dict, Any

from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.response_types.script_status_response import ScriptStatusResponse, ScriptStatus
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.script_model_mapper import ScriptModelMapper
from src.core.multilogin_core.playwright_script_runner import MLXPlaywrightScriptRunner


class MLXScriptTaskManager:
    """
    Orchestrates Multilogin execution + retries and returns a ScriptStatusResponse.
    Mirrors your Kameleo manager patterns.
    """

    def __init__(self, token: str):
        self.token = token

    def run_script_task(self, mapper: ScriptModelMapper) -> Dict[str, Any]:
        runner = MLXPlaywrightScriptRunner(token=self.token, script_type=mapper.script_type)
        status = mapper.create_status_response()
        retries = getattr(mapper.model, "retries", 2)

        try:
            for attempt in range(1, retries + 1):
                status.retry_number = attempt
                status.current_status = ScriptStatus.PENDING
                status.log_debug(f"Starting MLX script execution - Attempt {attempt} of {retries}")

                try:
                    result = runner.run_script(
                        folder_id=mapper.folder_id_required_for_mlx(),
                        profile_id=str(mapper.model.profile_uuid),
                        headless=False,
                        extra_preval_args=mapper.return_script_args(),
                    )
                    if result["success"] is not True or not result.get("success_message"):
                        raise BrowserScriptError("MLX run_script did not return a proper success payload")

                    status.current_status = ScriptStatus.SUCCESS
                    status.log_success(f"Script executed successfully - Attempt {attempt} of {retries}")
                    payload = {"script_success_message": result["success_message"], "status_object": status.to_json()}
                    status.wipe_self()
                    return payload

                except Exception as e:
                    status.current_status = ScriptStatus.FAILURE
                    status.log_exception(f"Script execution failed - Attempt {attempt} of {retries} - {e}")
                    if attempt == retries:
                        raise BrowserScriptError(f"Retry loop exhausted - {e}")

            raise BrowserScriptError("Unknown error - retry loop exhausted")

        except Exception as e:
            status.current_status = ScriptStatus.FAILURE
            status.log_exception(f"Unexpected error in MLX task orchestration - {e}")
            raise BrowserScriptError(f"Unexpected error in MLX script task manager - {e}")
