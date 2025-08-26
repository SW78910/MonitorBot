from __future__ import annotations
from typing import Optional, Dict, Any
from error_handling.logging.logging_config import setup_logger
from error_handling.logging.task_status import TaskStatus, BrowserTaskStatus
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError
from schemas.browser_script_types import BrowserScriptTypes
from core.browser_manager import BrowserManager
from core.puppeteer_runner import PuppeteerRunner

log = setup_logger("kameleo.tasks")

class TaskManager:
    """
    Handles retry loop and standardized logging for scripts like VGG_LOGIN / VGG_CHECKOUT.
    """

    def __init__(self, browser_manager: Optional[BrowserManager] = None, puppeteer_runner: Optional[PuppeteerRunner] = None):
        self.browser = browser_manager or BrowserManager()
        self.runner = puppeteer_runner or PuppeteerRunner()

    def run_vgg_script(
        self,
        *,
        script_type: BrowserScriptTypes,
        profile_id: Optional[str],
        profile_tag: Optional[str],
        email: str,
        proxy: Optional[str],
        retries: int,
        script_env: Dict[str, str],
        extra_log: Optional[Dict[str, Any]] = None,
    ) -> BrowserTaskStatus:
        """
        Common wrapper for VGG_LOGIN and VGG_CHECKOUT.
        """
        task_status = BrowserTaskStatus(
            current_status=TaskStatus.PENDING,
            script_type=script_type,
            retry_number=0,
            task_number=1,
            profile_id=profile_id,
            profile_tag=profile_tag,
            proxy=proxy,
            email=email,
            extra=extra_log,
        )

        try:
            # Resolve profile
            pid = self.browser.get_profile_id_from_input(profile_id=profile_id, profile_tag=profile_tag)
            task_status.profile_id = pid

            for attempt in range(0, max(1, retries + 1)):
                task_status.retry_number = attempt
                log.info(f"Starting attempt {attempt}", extra=task_status.to_json())

                # Start + get WS for Puppeteer attach
                ws = self.browser.start_and_get_ws(pid, headless=False)

                # Pass env vars to the external script
                env = dict(script_env)
                env.update({"WS_ENDPOINT": ws, "PROFILE_ID": pid, "SCRIPT_TYPE": script_type.value})

                # This will be a no-op (commented spawn); returns 0
                rc = self.runner.run(script_type.value, env)
                log.info("Puppeteer run completed", extra={**task_status.to_json(), "return_code": rc})

                # Stop profile after script attempt
                self.browser.stop(pid)

                # Decide on success condition (placeholder: rc == 0)
                if rc == 0:
                    task_status.current_status = TaskStatus.SUCCESS
                    log.info("Task succeeded", extra=task_status.to_json())
                    return task_status

            task_status.current_status = TaskStatus.FAILURE
            log.error("Task failed after retries", extra=task_status.to_json())
            return task_status

        except Exception as e:
            task_status.current_status = TaskStatus.FAILURE
            log.exception(f"Task crashed: {e}", extra=task_status.to_json())
            return task_status
