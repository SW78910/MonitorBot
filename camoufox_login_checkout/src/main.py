from pathlib import Path
import sys

from error_handling.logging.logging_config import setup_logger
from core.task_runner import orchestrate_tasks
from schemas.config.browser_script_types import BrowserScriptTypes  
from schemas.config_loader import load_config_from_yaml 


log = setup_logger("camoufox.main")

def main() -> None:
    config_path = Path(__file__).resolve().parent / "sample_config.yml"
    config = load_config_from_yaml(config_path)
    log.info(f"Loaded config from {config_path}")

    script_type: BrowserScriptTypes = config.core_config.script_type
    orchestrate_tasks(config, script_type)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log.exception(f"Fatal error in main - {e}")
        sys.exit(1)
