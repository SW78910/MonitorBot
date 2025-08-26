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

    # def start_profile_return_ws(self, profile_id: str) -> str:
    # """
    # Start profile, optionally with headless + preferences & args.
    # Returns the Puppeteer WS endpoint for CDP attach.
    # """
    # # To do - start options
    # self.client.profile.start_profile(profile_id)

    # ws = f"{KAMELEO_WS_ENDPOINT}/puppeteer/{profile_id}"
    # return WS


    # def stop_profile(self, profile_id: str) -> None:
    #     self.client.profile.stop_profile(profile_id)

# class BrowserManager:
#     """
#     Orchestrates Kameleo profile lookup/start/stop and returns a CDP WS endpoint for Puppeteer.
#     """

#     def __init__(self, service: Optional[KameleoService] = None):
#         self.service = service or KameleoService()

#     def get_profile_id_from_input(self, *, profile_id: Optional[str], profile_tag: Optional[str]) -> str:
#         if profile_id:
#             return profile_id
#         if not profile_tag:
#             raise BrowserInstanceError("Must supply either profile_id or profile_tag")
#         matches = self.service.find_profiles_by_tag(profile_tag)
#         if not matches:
#             raise BrowserInstanceError(f"No profiles found with tag '{profile_tag}'")
#         # choose first terminated/created (not running), else first
#         chosen = None
#         for p in matches:
#             st = getattr(p, "status", None)
#             state = getattr(st, "lifetime_state", None) if st else None
#             if state in ("terminated", "created", None):
#                 chosen = p
#                 break
#         chosen = chosen or matches[0]
#         return chosen.id

#     def start_and_get_ws(self, profile_id: str, *, headless: bool = False, preferences: Optional[Dict[str, Any]] = None, args: Optional[List[str]] = None) -> str:
#         ws = self.service.start_profile(profile_id, headless=headless, preferences=preferences, args=args)
#         log.info("Started profile", extra={"profile_id": profile_id, "ws": ws})
#         return ws

#     def stop(self, profile_id: str) -> None:
#         self.service.stop_profile(profile_id)
#         log.info("Stopped profile", extra={"profile_id": profile_id})