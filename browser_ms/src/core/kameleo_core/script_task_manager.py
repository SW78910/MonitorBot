from typing import Dict, Any
from pydantic import BaseModel

from error_handling.custom_errors.browser_script_error import BrowserScriptError
from error_handling.logging.response_types.script_status import ScriptStatusResponse, ScriptStatus
from schemas.browser_script_types import BrowserScriptTypes, ScriptModelMapper
from playwright_script_runner import PlaywrightScriptRunner


class ScriptTaskManager:
    """
    Orchestrates execution + retries and returns a ScriptStatusResponse.
    - No schema validation here (inputs are pre-validated).
    - No status stored on self (built via enum instance method).
    """

    def __init__(self):
        self.runner = PlaywrightScriptRunner()

    def run_script_task(self, script_type: BrowserScriptTypes, script_model_mapper: ScriptModelMapper) -> ScriptStatusResponse:
        # Build status once (so logs accumulate)
        status = script_type.create_status_response(input_model)

        # Prepare runner arguments 
        args: Dict[str, Any] = script_model_mapper.return_script_args()

        # Core details
        profile_uuid = str(getattr(input_model, "profile_uuid"))
        script_path = script_type.script_path
        retries = getattr(input_model, "retries", 0)

        try:
            for attempt in range(retries + 1):
                status.retry_number = attempt
                status.current_status = ScriptStatus.PENDING
                status.log_success(f"Starting script execution attempt {attempt + 1}/{retries + 1}")

                try:
                    result = self.runner.run_script(
                        profile_uuid=profile_uuid,
                        script_path=script_path,
                        args=args,
                    )
                    status.current_status = ScriptStatus.SUCCESS
                    status.extra = status.extra or {}
                    status.extra["result"] = result
                    status.log_success("Script executed successfully")
                    return status

                except BrowserScriptError as e:
                    status.current_status = ScriptStatus.FAILURE
                    status.log_failure(f"Attempt {attempt + 1} failed: {e}")
                    if attempt == retries:
                        # Return the failure status after max retries
                        return status

            # Defensive: loop should have returned
            raise BrowserScriptError("Retry loop exhausted unexpectedly")

        except Exception as e:
            status.current_status = ScriptStatus.FAILURE
            status.log_exception(f"Unexpected error in task orchestration: {e}")
            # Raise for upstream handling, but status carries the logs
            raise BrowserScriptError(f"Unexpected error in script task manager: {e}")
