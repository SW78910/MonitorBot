import time
from typing import List, Dict, Any, Tuple
from error_handling.logging.logging_config import setup_logger
from schemas.browser_script_types import BrowserScriptTypes
from schemas.config_schema import ConfigSchema
from core.spawn_browser import run_browser_instance
from error_handling.logging.task_status import TaskStatus, BrowserTaskStatus


log = setup_logger("camoufox.runner")

def orchestrate_tasks(
    config: ConfigSchema,
    script_type: BrowserScriptTypes
) -> None:
    """
    Orchestrates running tasks and managing retries across browser instances.
    """
    try:
        # Log to start
        log.info(f"Starting orchestrator with script type - {script_type}")

        # First iteration
        for index, task in enumerate(config.task_config.tasks):
            # Second iteration
            for retry in range(1, config.core_config.retries_per_task):
                browser_instance_result = run_browser_instance(
                    camoufox_config=config.camoufox_config,
                    task_config=task,
                    retry_number=retry,
                    task_number=index+1,
                    script_type=script_type,
                )

                if browser_instance_result.current_status == TaskStatus.SUCCESS:
                    log.info(f"Camoufox runner complete on - retry number {retry} - task number {index}")
                    return
        
        log.info(f"Camoufox runner never completed - tried {len(config.task_config.tasks)} tasks")
    
    except Exception as e:
        log.exception(f"Failure during camoufox runner - Unknown browser instance error when spawning browser - {e}")

            