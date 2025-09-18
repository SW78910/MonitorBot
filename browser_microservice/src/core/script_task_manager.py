from typing import Dict, Any

from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.response_types.script_status_response import ScriptStatusResponse, ScriptStatus
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.script_model_mapper import ScriptModelMapper
from src.core.kameleo_core.playwright_script_runner import KameleoPlaywrightScriptRunner
from src.core.multilogin_core.playwright_script_runner import MLXPlaywrightScriptRunner


class ScriptTaskManager:
    """
    Orchestrates execution + retries and returns a ScriptStatusResponse.
    - No schema validation here (inputs are pre-validated).
    - No status stored on self (status is built from the mapper).
    """

    def __init__(self):
        pass

    def run_script_task(
        self,
        script_model_mapper: ScriptModelMapper
    ) -> Dict[str, Any]:
        """
        Loops through retries, calls playwright runner, runs the script appropriately.
        """
        # Build an instance of the playwright script runner
        playwright_script_runner: KameleoPlaywrightScriptRunner | MLXPlaywrightScriptRunner
        if script_model_mapper.script_type == BrowserScriptTypes.KAMELEO_VGG_LOGIN or script_model_mapper.script_type == BrowserScriptTypes.KAMELEO_VGG_CHECKOUT:
            playwright_script_runner = KameleoPlaywrightScriptRunner(script_type=script_model_mapper.script_type)
        else if script_model_mapper.script_type == BrowserScriptTypes.MULTILOGIN_VGG_LOGIN or script_model_mapper.script_type == BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT:
            playwright_script_runner = MLXPlaywrightScriptRunner(script_type=script_model_mapper.script_type)
        else:
            raise BrowserScriptError(f"Unknown script type - {script_model_mapper.script_type}")

        # Build status from the mapper (prevalidated model)
        status = script_model_mapper.create_status_response()
        # Retries come from the validated model (default 0 if absent)
        retries = getattr(script_model_mapper.model, "retries", 2)

        try:
            for attempt in range(1, retries + 1):
                status.retry_number = attempt
                status.current_status = ScriptStatus.PENDING
                status.log_debug(f"Starting script execution - Attempt {attempt} of {retries} retries")

                try:
                    # Headless mode not maintained as well as headful so it's set to False
                    result = playwright_script_runner.run_script(
                        script_type=script_model_mapper.script_type,
                        headless=False, 
                        extra_preval_args=script_model_mapper.return_script_args()
                    )
                        
                    if result["success"] != True or not result["success_message"]:
                        raise BrowserScriptError("Script runner run_script fn didn't throw but didn't return correct success dict")

                    status.current_status = ScriptStatus.SUCCESS
                    status.log_success(
                        f"Script executed successfully - Attempt {attempt} of {retries} retries",
                    )
                    return_dict = {
                        "script_success_message": result["success_message"],
                        "status_object": status.to_json()
                    }
                    status.wipe_self()
                    return return_dict

                except Exception as e:
                    status.current_status = ScriptStatus.FAILURE
                    status.log_exception(f"Script execution failed - Attempt {attempt} of {retries} retries - {e}")
                    if attempt == retries:
                        raise BrowserScriptError(f"Retry loop exhausted and no task succeeded - {e}")

            raise BrowserScriptError("Unknown Error - Retry loop exhausted with throwing or passing")

        except Exception as e:
            status.current_status = ScriptStatus.FAILURE
            status.log_exception(f"Unexpected error in task orchestration - {e}")
            raise BrowserScriptError(f"Unexpected error in script task manager - {e}")
