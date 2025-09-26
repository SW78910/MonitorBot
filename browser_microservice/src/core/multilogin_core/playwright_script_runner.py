import time
from typing import Dict, Any, Literal

from playwright.sync_api import sync_playwright, Page
from src.config import MLX_EMAIL, MLX_PASSWORD

from src.core.multilogin_core.multilogin_client import MultiloginClient
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.schemas.mapping.browser_script_types import BrowserScriptTypes

from src.core.browser_scripts.vgg.vgg_login import VggLoginScript
from src.core.browser_scripts.vgg.vgg_checkout import VggCheckoutScript


class MLXPlaywrightScriptRunner:
    """
    Starts a Multilogin profile via Launcher and runs a Playwright script in-process.
    """

    def __init__(self, script_type: BrowserScriptTypes) -> None:
        self.client = MultiloginClient()
        self.script_type = script_type

    def _spawn_page(self, playwright, cdp_http_url: str) -> Page:
        """
        Connect to the browser with CDP and return a new page.
        """
        browser = playwright.chromium.connect_over_cdp(endpoint_url=cdp_http_url)
        for _ in range(20):
            if browser.contexts:
                break
            time.sleep(0.25)
        if not browser.contexts:
            raise BrowserScriptError("No default context found after connecting via CDP")
        context = browser.contexts[0]
        return context.new_page()

    def _call_script(self, page: Page, args: Dict[str, Any]) -> str:
        """
        Run the correct script and return its success message.
        """
        if self.script_type == BrowserScriptTypes.MULTILOGIN_VGG_LOGIN:
            success_message = VggLoginScript(
                page=page,
                headless_browser_type=args["headless_browser_type"],
                email=args["email"],
                password=args["password"],
                script_uuid=args["script_uuid"],
                profile_uuid=args["profile_uuid"],
            ).run()

        elif self.script_type == BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT:
            success_message = VggCheckoutScript(
                page=page,
                headless_browser_type=args["headless_browser_type"],
                script_uuid=args["script_uuid"],
                profile_uuid=args["profile_uuid"],
                email=args["email"],
                password=args["password"],
                last_four_digits=args["last_four_digits"],
                cvv=args["cvv"],
                url=args["url"],
                listing_id=args["listing_id"],
                event_id=args["event_id"],
                min_price=args["min_price"],
                ticket_quantity=args["ticket_quantity"],
            ).run()

        return success_message

    def run_script(self, *, headless: bool, extra_preval_args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Starts MLX profile, connects over CDP, runs the selected script, stops profile.
        """
        try:
            self.client.sign_in(email=MLX_EMAIL, password=MLX_PASSWORD)
            launcher = self.client.start_profile_playwright(folder_id=extra_preval_args["folder_uuid"], profile_id=extra_preval_args["profile_uuid"], headless=headless)
            port = launcher["port"]
            cdp_url = f"http://127.0.0.1:{port}"
            with sync_playwright() as pw:
                page = self._spawn_page(playwright=pw, cdp_http_url=cdp_url)
                success_message = self._call_script(page=page, args=extra_preval_args)

            return {"success": True, "success_message": success_message}

        except Exception as e:
            raise BrowserScriptError(f"Failed to run MLX script - {e}")

        finally:
            try:
                self.client.stop_profile(profile_id=extra_preval_args["profile_uuid"])
            except Exception as e:
                # Need to figure this out - could log it
                # If we raise it'll mask the original error
                # raise BrowserScriptError(f"Failed to close profile - {e}")
                print(f"Failed to close profile - {e}", file=sys.stderr)
