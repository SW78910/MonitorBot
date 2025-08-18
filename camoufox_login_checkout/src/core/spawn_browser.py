from camoufox.sync_api import Camoufox
from error_handling.logging.logging_config import setup_logger
from schemas.config_schema import Task, CamoufoxConfig
from schemas.browser_script_types import BrowserScriptTypes
from error_handling.logging.task_status import TaskStatus, BrowserTaskStatus
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError


log = setup_logger("camoufox.browser")

def run_browser_instance(
    camoufox_config: CamoufoxConfig,
    task_config: Task,
    retry_number: int,
    task_number: int,
    script_type: BrowserScriptTypes,
) -> BrowserTaskStatus:
    """
    Launch one Camoufox browser instance, run the appropriate script and log back.

    Args -
    camoufox_config: CamoufoxConfig - config for camoufox.
    task_config: Task - config for a task.
    retry_number: int - The retry number this browser spawn is (useful for logging).
    task_number: int - The task number.
    script_type: BrowserScriptTypes - The script type to run.
    """
    browser_task_status = BrowserTaskStatus(
        current_status=TaskStatus.from_str("pending"),
        camoufox_config=camoufox_config,
        task_config=task_config,
        retry_number=retry_number,
        task_number=task_number,
        script_type=script_type,
    )

    try:
        with Camoufox(
            geoip=True,  
            proxy=task_config.proxy,             
            headless=camoufox_config.headless,    
            humanize=camoufox_config.humanize,
            disable_coop=camoufox_config.disable_coop,
            block_images=camoufox_config.block_images,
        ) as browser:
            log.info(
                f"Task {task_number} - Retry {retry_number} - Launched browser",
                extra=browser_task_status.to_json(),
            )

            # Run script
            if script_type == BrowserScriptTypes.GUEST_CHECKOUT:
                # TODO: implement guest checkout script using `browser`
                pass
            else:
                raise BrowserInstanceError(
                    "Script type didn't match logic branches in spawn method."
                )

            # Success
            browser_task_status.current_status = TaskStatus.from_str("success")
            log.info(
                f"Task {task_number} - Retry {retry_number} - Browser instance succeeded",
                extra=browser_task_status.to_json(),
            )
            return browser_task_status

    except Exception as e:
        browser_task_status.current_status = TaskStatus.from_str("failure")
        log.exception(
            f"Task {task_number} - Retry {retry_number} - Camoufox browser instance failed - {e}",
            extra=browser_task_status.to_json(),
        )
        return browser_task_status
