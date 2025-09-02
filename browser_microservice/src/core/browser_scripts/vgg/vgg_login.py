from playwright.sync_api import Page, TimeoutError
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.core_logging.logging_config import setup_logger
import uuid


log = setup_logger("browser_scripts.vgg.login")

class VggLoginScript:
    """
    Handles synchronous Playwright-based login to viagogo.co.uk.
    Navigates, accepts cookies, checks login status, and performs login if needed.
    Raises BrowserScriptError on failures.
    """

    def __init__(self, page: Page, email: str, password: str, profile_uuid: str) -> None:
        self.page = page
        self.email = email
        self.password = password
        self.profile_uuid = profile_uuid
        self.script_uuid = str(uuid.uuid4())

    def navigate_to_site(self) -> None:
        """Navigate to the viagogo homepage."""
        log.info("Navigating to viagogo.co.uk", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        self.page.goto("https://www.viagogo.co.uk/")

    def accept_cookies(self) -> None:
        """Accept cookies if the banner is present."""
        log.info("Checking for cookie banner", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        try:
            self.page.wait_for_selector('button[data-testid="cookie-compliance-allow-all-button"]', timeout=10000)
            self.page.click('button[data-testid="cookie-compliance-allow-all-button"]')
            log.info("Cookies accepted", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        except TimeoutError:
            log.info("No cookie banner found, proceeding", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})

    def check_if_logged_in(self) -> bool:
        """Check if already logged in; if not, click sign in. Returns True if logged in."""
        log.info("Checking login status", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        try:
            self.page.wait_for_selector('a[href="https://my.viagogo.co.uk/profile"]', timeout=5000)
            log.info("Already logged in", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            return True
        except TimeoutError:
            pass

        try:
            sign_in_selector = 'a[href^="/secure/login"]'
            self.page.wait_for_selector(sign_in_selector, timeout=5000)
            self.page.click(sign_in_selector)
            log.info("Clicked sign in", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            return False
        except TimeoutError as e:
            raise BrowserScriptError(f"Neither sign in nor profile button found - {e}")

    def fill_email(self) -> None:
        """Fill email in the sign-in form."""
        log.info("Filling email", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        email_selector = 'form:has(#sign-in-button) input[name="email"]'
        try:
            self.page.wait_for_selector(email_selector, timeout=10000)
            self.page.fill(email_selector, self.email)
        except TimeoutError as e:
            raise BrowserScriptError(f"Email input not found - {e}")

    def click_continue(self) -> None:
        """Click continue after filling email."""
        log.info("Clicking continue", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        continue_selector = '#sign-in-button button[type="submit"]'
        try:
            self.page.wait_for_selector(continue_selector, state="visible", timeout=10000)
            self.page.click(continue_selector)
        except TimeoutError as e:
            raise BrowserScriptError(f"Continue button not found or not visible - {e}")

    def click_use_password(self) -> None:
        """Click 'Use password instead' in the popup."""
        log.info("Clicking use password instead", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        pwd_selector = 'button:has-text("Use password instead")'
        try:
            self.page.wait_for_selector(pwd_selector, timeout=10000)
            self.page.click(pwd_selector)
        except TimeoutError as e:
            raise BrowserScriptError(f"Use password button not found - {e}")

    def fill_password(self) -> None:
        """Fill password in the form."""
        log.info("Filling password", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        pwd_selector = 'input[name="password"]'
        try:
            self.page.wait_for_selector(pwd_selector, timeout=10000)
            self.page.fill(pwd_selector, self.password)
        except TimeoutError as e:
            raise BrowserScriptError(f"Password input not found - {e}")

    def click_sign_in(self) -> None:
        """Click sign in and wait for confirmation."""
        log.info("Clicking sign in", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        sign_in_selector = '#sign-in-button button[type="submit"]'
        try:
            self.page.wait_for_selector(sign_in_selector, timeout=10000)
            self.page.click(sign_in_selector)
            # Wait for profile button to confirm login success
            self.page.wait_for_selector('a[href="https://my.viagogo.co.uk/profile"]', timeout=30000)
            log.info("Sign in successful", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        except TimeoutError as e:
            raise BrowserScriptError(f"Sign in failed or profile not loaded - {e}")

    def run(self) -> str:
        """Run the full login sequence. Returns status message."""
        try:
            self.navigate_to_site()
            self.accept_cookies()
            if self.check_if_logged_in():
                return
            self.fill_email()
            self.click_continue()
            self.click_use_password()
            self.fill_password()
            self.click_sign_in()
            return
        except Exception as e:
            log.exception(f"Error during viagogo login: {e}", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            raise BrowserScriptError(f"Viagogo login failed: {str(e)}")