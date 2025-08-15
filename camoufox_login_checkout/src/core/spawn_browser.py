import time
from typing import Dict, Any
from camoufox.sync_api import Camoufox
from playwright.sync_api import Page
from logging_config import get_logger
from schemas.config.config_schema import TaskConfig, CamoufoxConfig
from schemas.config.browser_script_types import BrowserScriptTypes


# Note - We haven't unittested this file because the logic is simple and we'll just trust the API.
# In future we may add unittests here which would be more robust, but because bots are brittle we aren't doing this yet.

log = get_logger("camoufox.browser")


def spawn_browser_instance(
    camoufox_config: CamoufoxConfig,
    task_config: TaskConfig,
    retry_number: int,
    script_type: BrowserScriptTypes
) -> dict:
    """
    Launch one Camoufox browser instance, run the appropriate script and log back.

    Args -
    camoufox_config: CamoufoxConfig - config for camoufox.
    task_config: TaskConfig - config for a task.
    retry_number: int - The retry number this browser spawn is (useful for logging).
    script_type: BrowserScriptType - The script type to run.
    
    """
    try:
        # Camoufox sync usage mirrors Playwright sync—just change the init call. :contentReference[oaicite:1]{index=1}
        with Camoufox(
            geoip=True, # pairs well with proxies
            proxy=camoufox_config.proxy,   
            headless=camoufox_config.eadless,
            humanize=camoufox_config.humanize,
            disable_coop=camoufox_config.disable_coop,
            block_images=camoufox_config.block_images,
        ) as browser:

            log.info(f"Retry {retry_number} - Launched browser",
            extra={
                "task_email": task_config.email, 
                "task_name": f"{task_config.first_name} {task_config.last_name}", 
                "proxy": task_config.proxy,
                "url": task_config.url,
                "ticket_quantity": task_config.ticket_quantity,
                "retry_number": retry_number,
                "camoufox_config": str(camoufox_config),
                "script_type": script_type
            }

            if script_type == BrowserScriptType.GUEST_CHECKOUT:
                # To do - Run guest checkout script
                return

    except Exception as e:
        log.exception(
            f"Camoufox browser instance failed - {e}",
            extra={
                "task_email": task_config.email, 
                "task_name": f"{task_config.first_name} {task_config.last_name}", 
                "proxy": task_config.proxy,
                "url": task_config.url,
                "ticket_quantity": task_config.ticket_quantity,
                "retry_number": retry_number,
                "camoufox_config": str(camoufox_config),
                "script_type": script_type
            }
        )