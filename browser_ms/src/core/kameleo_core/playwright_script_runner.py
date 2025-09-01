import json
import subprocess
import sys
from typing import Dict, Any, Literal
from urllib.parse import urlparse

from kameleo.local_api_client import KameleoLocalApiClient
from error_handling.custom_errors.browser_script_error import BrowserScriptError
from schemas.mapping.browser_script_types import BrowserScriptTypes
from config import KAMELEO_HTTP_ENDPOINT, KAMELEO_WS_ENDPOINT
from kameleo.local_api_client.models import BrowserSettings
from playwright.sync_api import sync_playwright


class PlaywrightScriptRunner:
    """
    Starts a Kameleo profile and runs a Python (Playwright) script against it.
    - Scripts are invoked via subprocess using the current interpreter.
    - Assumes scripts accept:
        --ws-endpoint <str>
        --input <JSON string>
    - On success, last stdout line must be JSON (parsed and returned).
    - Always tries to stop the profile in 'finally'.
    """

    def __init__(self, script_type: BrowserScriptTypes) -> None:
        self.client = KameleoLocalApiClient(endpoint=KAMELEO_HTTP_ENDPOINT)
        self.script_type = script_type
    
    def get_browser_type(self, profile_uuid: str) -> Literal["chrome" | "firefox"]:
        """
        Should naturally raise, which is fine as it'll be caught in the try/except block of `run_script()`. 
        """
        profile_dict = self.client.read_profile(profile_id=profile_uuid).to_dict()
        browser_type = profile_dict["fingerprint"]["browser"]
        if browser_type not in ["chrome", "firefox"]:
            raise BrowserScriptError("Error when running script - Browser type of profile unknown")

    def start_profile(headless: bool, profile_uuid: str) -> None:
        """
        Should naturally raise, which is fine as it'll be caught in the try/except block of `run_script()`. 
        """
        if headless:
            self.client.start_profile(
                profile_id=extra_preval_args["profile_uuid"],
                browser_settings=BrowserSettings(
                    arguments=["headless"],
                )
            )
        else:
            self.client.start_profile(profile_id=extra_preval_args["profile_uuid"])
    
    def call_correct_script(
            playwright_url: str,
            script_type: BrowserScriptTypes, 
            browser_type: Literal["chrome" | "firefox"]
        ):
        """
        This calls the correct module depending on the script type/browser type.
        This may raise, that's file, our `run_script` method will catch it.
        """
        with sync_playwright() as playwright:
            if browser_type is "chrome":
                browser = playwright.chromium.connect_over_cdp(endpoint_url=playwright_url)
                context = browser.contexts[0]
                page = context.new_page()

                # TO DO => Logic to call correct method

            else if browser_type is "firefox":
                # The Playwright framework is not designed to connect to already running
                # browsers. To overcome this limitation, a tool bundled with Kameleo, named
                # pw-bridge will bridge the communication gap between the running Firefox
                # instance and this playwright script.
                # The exact path to the bridge executable is subject to change
                pw_bridge_path = getenv('PW_BRIDGE_PATH')
                if pw_bridge_path == None and system() == 'Windows':
                    pw_bridge_path = path.expandvars(r'%LOCALAPPDATA%\Programs\Kameleo\pw-bridge.exe')
                elif pw_bridge_path == None and system() == 'Darwin':
                    pw_bridge_path = '/Applications/Kameleo.app/Contents/Resources/CLI/pw-bridge'
                browser = playwright.firefox.launch_persistent_context(
                    '',
                    executable_path=pw_bridge_path,
                    args=[f'-target {browser_ws_endpoint}'],
                    viewport=None)

                # Kameleo will open the a new page in the default browser context.
                # Note - DO NOT recommend using multiple browser contexts, as this might interfere
                # with Kameleo's browser fingerprint modification features.
                page = browser.new_page()

                # TO DO => Logic to call correct method

    def run_script(self, headless: bool, extra_preval_args: Dict[str, Any]) -> Dict[str, str]:
        """
        extra_preval_args contains the args for the playwright script and varies depending on script type.
        It's prevalidated because it comes from the logic in ScriptTaskManager.
        """
        try:
            # Get the browser type of the profile
            browser_type = self.get_browser_type(profile_uuid=extra_preval_args["profile_uuid"])
            # Start profile
            self.start_profile(headless=headless, profile_uuid=extra_preval_args["profile_uuid"])
            # Run script
            playwright_url = f"{KAMELEO_WS_ENDPOINT}/playwright/{extra_preval_args["profile_uuid"]}"
            self.call_correct_script(
                playwright_url=playwright_url,
                script_type=self.script_type,
                browser_type=browser_type
            )

            return {
                "success": True
            }
        
        except Exception as e:
            raise BrowserScriptError(f"Failed to run script - {e}")

        finally: 
            try: 
                self.client.stop_profile(profile_id=extra_preval_args["profile_uuid"])
            except Exception as e:
                raise BrowserScriptError(f"Failed to close profile - {e}")



