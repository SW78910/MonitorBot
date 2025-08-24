import os
import subprocess
from typing import Dict, Optional
from error_handling.logging.logging_config import setup_logger
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError
from core.env import get_node_bin, get_scripts_dir

log = setup_logger("kameleo.puppeteer")

class PuppeteerRunner:
    """
    Spawns a NodeJS Puppeteer script and connects via CDP using the provided WS endpoint.
    NOTE: As requested, actual spawning is commented out.
    """

    def __init__(self, node_bin: Optional[str] = None, scripts_dir: Optional[str] = None):
        self.node_bin = node_bin or get_node_bin()
        self.scripts_dir = scripts_dir or get_scripts_dir()

    def run(self, script_name: str, env: Dict[str, str]) -> int:
        """
        Prepare a `node` call in scripts/{script_name}/index.js with the provided environment.
        Returns a fake return code (0), since the spawn is commented out for now.
        """
        script_path = os.path.join(self.scripts_dir, script_name, "index.js")
        cmd = [self.node_bin, script_path]

        pretty = {"cmd": " ".join(cmd), "env_keys": sorted(list(env.keys()))}
        log.info("Prepared Puppeteer run", extra=pretty)

        # -- Actual spawn intentionally disabled --
        # try:
        #     proc = subprocess.run(cmd, env={**os.environ, **env}, check=True)
        #     return proc.returncode
        # except subprocess.CalledProcessError as e:
        #     raise BrowserInstanceError(f"Puppeteer script failed: {e}") from e

        return 0
