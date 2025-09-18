import json
import subprocess
import sys

from typing import Dict, Any, Literal
from urllib.parse import urlparse
from os import getenv, path
from platform import system

from kameleo.local_api_client import KameleoLocalApiClient
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.config import KAMELEO_HTTP_ENDPOINT, KAMELEO_WS_ENDPOINT, PW_BRIDGE_PATH
from kameleo.local_api_client.models import BrowserSettings
from playwright.sync_api import sync_playwright, Page

from src.core.browser_scripts.vgg.vgg_login import VggLoginScript
from src.core.browser_scripts.vgg.vgg_checkout import VggCheckoutScript


class KameleoPlaywrightScriptRunner:
    """
    Starts a Kameleo profile and runs a Playwright script in-process.

    - For Chromium, connects to the Kameleo-started browser via CDP using the
    provided WebSocket endpoint; for Firefox, uses Kameleo’s pw-bridge to
    launch a persistent context and connect.
    - Creates a Page and delegates to the external script function/class for
    the configured `script_type`, passing the Page. Any exception raised by
    that function is allowed to bubble up; `run_script()` wraps it in
    `BrowserScriptError`.
    - Always attempts to stop the Kameleo profile in `finally`.
    - Returns `{"success": True}` on successful completion.
    """

    def __init__(self, script_type: BrowserScriptTypes) -> None:
        self.client = KameleoLocalApiClient(endpoint=KAMELEO_HTTP_ENDPOINT)
        self.script_type = script_type
    
    def get_browser_type(self, profile_uuid: str) -> Literal["chrome", "firefox"]:
        """
        Should naturally raise, which is fine as it'll be caught in the try/except block of `run_script()`. 
        """
        profile_dict = self.client.profile.read_profile(profile_id=profile_uuid).to_dict()
        browser_type = profile_dict["fingerprint"]["browser"]["product"]
        if browser_type not in ["chrome", "firefox"]:
            raise BrowserScriptError("Error when running script - Browser type of profile unknown")
        
        return browser_type

    def start_profile(self, headless: bool, profile_uuid: str) -> None:
        """
        Should naturally raise, which is fine as it'll be caught in the try/except block of `run_script()`. 
        """
        if headless:
            self.client.profile.start_profile(
                profile_id=profile_uuid,
                browser_settings=BrowserSettings(
                    arguments=["headless"],
                )
            )
        else:
            self.client.profile.start_profile(profile_id=profile_uuid)

    def call_correct_script(
        self, 
        page: Page, 
        script_type: BrowserScriptTypes, 
        script_args: Dict[str, Any]
    ) -> str:
        """
        Runs the correct script with the correct args. 
        Raising an error is fine because it will be handled by the parent.
        Returns the finished message of the playwright script.
        """ 
        if script_type == BrowserScriptTypes.KAMELEO_VGG_LOGIN:
            script_class = VggLoginScript(
                page=page,
                headless_browser_type=script_args["headless_browser_type"],
                email=script_args["email"],
                password=script_args["password"],
                script_uuid=script_args["script_uuid"],
                profile_uuid=script_args["profile_uuid"]
            )
            result = script_class.run()
            return result

        elif script_type == BrowserScriptTypes.KAMELEO_VGG_CHECKOUT:
            script_class = VggCheckoutScript(
                page=page,
                headless_browser_type=script_args["headless_browser_type"],
                script_uuid=script_args["script_uuid"],
                profile_uuid=script_args["profile_uuid"],
                email=script_args["email"],
                password=script_args["password"],
                last_four_digits=script_args["last_four_digits"],
                cvv=script_args["cvv"],
                url=script_args["url"],
                listing_id=script_args["listing_id"],
                event_id=script_args["event_id"],
                min_price=script_args["min_price"],
                ticket_quantity=script_args["ticket_quantity"]
            )
            result = script_class.run()
            return result
        
        return

    def spawn_browser(
            self,
            playwright, # Playwright instance
            playwright_url: str,
            browser_type: Literal["chrome", "firefox"],
        ) -> Page:
        """
        Spawns the browser and returns the page object for later use. 
        Raising is fine - the parent handles it.
        """
        if browser_type == "chrome":
            browser = playwright.chromium.connect_over_cdp(endpoint_url=playwright_url)
            # Wait for the default context (per Kameleo docs you should use the default one)
            for _ in range(20):
                if browser.contexts:
                    break
                time.sleep(0.25)
            if not browser.contexts:
                raise BrowserScriptError("No default context found after connecting via CDP")
            context = browser.contexts[0]
            return context.new_page()

        elif browser_type == "firefox":
            # The Playwright framework is not designed to connect to already running
            # browsers. To overcome this limitation, a tool bundled with Kameleo, named
            # pw-bridge will bridge the communication gap between the running Firefox
            # instance and this playwright script.
            # The exact path to the bridge executable is subject to change
            if PW_BRIDGE_PATH == None and system() == 'Windows':
                pw_bridge_path = path.expandvars(r'%LOCALAPPDATA%\Programs\Kameleo\pw-bridge.exe')
            elif PW_BRIDGE_PATH == None and system() == 'Darwin':
                pw_bridge_path = '/Applications/Kameleo.app/Contents/Resources/CLI/pw-bridge'
            browser = playwright.firefox.launch_persistent_context(
                '',
                executable_path=pw_bridge_path,
                args=[f'-target {playwright_url}'],
                viewport=None)

            # Kameleo will open the a new page in the default browser context.
            # Note - DO NOT recommend using multiple browser contexts, as this might interfere
            # with Kameleo's browser fingerprint modification features.
            page = browser.new_page()
            return page
            
        else:
            raise BrowserScriptError(f"Unsupported browser_type: {browser_type}")

    def run_script(self, script_type: BrowserScriptTypes, headless: bool, extra_preval_args: Dict[str, Any]) -> Dict[str, bool]:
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
            playwright_url = f"{KAMELEO_WS_ENDPOINT}/playwright/{extra_preval_args['profile_uuid']}"
            with sync_playwright() as playwright:
                page = self.spawn_browser(
                    playwright=playwright,
                    playwright_url=playwright_url,
                    browser_type=browser_type
                )
                success_message = self.call_correct_script(
                    page=page,
                    script_type=script_type,
                    script_args=extra_preval_args
                )

            return {
                "success": True,
                "success_message": success_message
            }
        
        except Exception as e:
            raise BrowserScriptError(f"Failed to run script - {e}")

        finally: 
            try: 
                self.client.profile.stop_profile(profile_id=extra_preval_args["profile_uuid"])
            except Exception as e:
                # Need to figure this out - could log it
                # If we raise it'll mask the original error
                # raise BrowserScriptError(f"Failed to close profile - {e}")
                print(f"Failed to close profile - {e}", file=sys.stderr)



