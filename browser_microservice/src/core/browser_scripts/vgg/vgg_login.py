from playwright.sync_api import Page, TimeoutError
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.core_logging.logging_config import setup_logger
import uuid
import random
import time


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
        time.sleep(random.uniform(1, 2))  # Human-like pause after loading
        self.random_scroll()

    def random_scroll(self) -> None:
        """Perform a random scroll to mimic human behavior."""
        scroll_amount = random.uniform(50, 300)
        self.page.evaluate(f"window.scrollBy(0, {scroll_amount});")
        time.sleep(random.uniform(0.5, 1.5))

    def accept_cookies(self) -> None:
        """Accept cookies if the banner is present."""
        log.info("Checking for cookie banner", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        cookie_selector = 'button[data-testid="cookie-compliance-allow-all-button"]'
        try:
            self.page.wait_for_selector(cookie_selector, timeout=10000)
            cookie_locator = self.page.locator(cookie_selector)
            self.simulate_mouse_move(cookie_locator)
            cookie_locator.click()
            log.info("Cookies accepted", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        except TimeoutError:
            log.info("No cookie banner found, proceeding", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})

    def simulate_mouse_move(self, locator) -> None:
        """Simulate human-like mouse movement to the element."""
        try:
            box = locator.bounding_box(timeout=5000)
            if box:
                x = box['x'] + random.uniform(0, box['width'] / 2)
                y = box['y'] + random.uniform(0, box['height'] / 2)
                self.page.mouse.move(x, y, steps=random.randint(10, 30))
                time.sleep(random.uniform(0.2, 0.5))
        except Exception as e:
            log.warning(f"Failed to simulate mouse move: {e}", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})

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
            sign_in_locator = self.page.locator(sign_in_selector)
            self.simulate_mouse_move(sign_in_locator)
            sign_in_locator.click()
            log.info("Clicked sign in", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            time.sleep(random.uniform(1, 2))
            return False
        except TimeoutError as e:
            raise BrowserScriptError(f"Neither sign in nor profile button found - {e}")

    def detect_login_flow(self) -> bool:
        """Detect if it's flow 2 (password field visible immediately). Returns True for flow 2."""
        pwd_selector = 'input[name="password"]'
        try:
            self.page.wait_for_selector(pwd_selector, timeout=3000)
            return True
        except TimeoutError:
            return False

    def fill_email(self) -> None:
        """Fill email in the sign-in form."""
        log.info("Filling email", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        email_selector = 'form:has(#sign-in-button) input[name="email"]'
        try:
            email_locator = self.page.locator(email_selector)
            email_locator.wait_for(timeout=10000)
            self.simulate_mouse_move(email_locator)
            email_locator.focus()
            for char in self.email:
                self.page.keyboard.press(char)
                time.sleep(random.uniform(0.05, 0.15))
            time.sleep(random.uniform(0.5, 1))  # Pause after typing
        except TimeoutError as e:
            raise BrowserScriptError(f"Email input not found - {e}")

    def click_continue(self) -> None:
        """Click continue after filling email."""
        log.info("Clicking continue", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        continue_selector = '#sign-in-button button[type="submit"]:has-text("Continue"):visible'
        try:
            continue_locator = self.page.locator(continue_selector)
            continue_locator.wait_for(state="visible", timeout=10000)
            self.simulate_mouse_move(continue_locator)
            continue_locator.click()
            time.sleep(random.uniform(1, 2))
        except TimeoutError as e:
            raise BrowserScriptError(f"Continue button not found or not visible - {e}")

    def click_use_password(self) -> None:
        """Click 'Use password instead' in the popup."""
        log.info("Clicking use password instead", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        pwd_selector = 'button:has-text("Use password instead")'
        try:
            pwd_locator = self.page.locator(pwd_selector)
            pwd_locator.wait_for(timeout=10000)
            self.simulate_mouse_move(pwd_locator)
            pwd_locator.click()
            time.sleep(random.uniform(1, 2))
        except TimeoutError as e:
            raise BrowserScriptError(f"Use password button not found - {e}")

    def fill_password(self) -> None:
        """Fill password in the form."""
        log.info("Filling password", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        pwd_selector = 'input[name="password"]'
        try:
            pwd_locator = self.page.locator(pwd_selector)
            pwd_locator.wait_for(timeout=10000)
            self.simulate_mouse_move(pwd_locator)
            pwd_locator.focus()
            for char in self.password:
                self.page.keyboard.press(char)
                time.sleep(random.uniform(0.05, 0.15))
            time.sleep(random.uniform(0.5, 1))  # Pause after typing
        except TimeoutError as e:
            raise BrowserScriptError(f"Password input not found - {e}")

    def click_sign_in(self) -> None:
        """Click sign in and wait for confirmation."""
        log.info("Clicking sign in", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        sign_in_selector = '#sign-in-button button[type="submit"]:has-text("Sign in"):visible'
        try:
            sign_in_locator = self.page.locator(sign_in_selector)
            sign_in_locator.wait_for(timeout=10000)
            self.simulate_mouse_move(sign_in_locator)
            sign_in_locator.click()
            # Wait for profile button to confirm login success
            self.page.wait_for_selector('a[href="https://my.viagogo.co.uk/profile"]', timeout=30000)
            log.info("Sign in successful", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        except TimeoutError as e:
            raise BrowserScriptError(f"Sign in failed or profile not loaded - {e}")

    def go_home(self) -> None:
        """Navigate to the home page after login."""
        log.info("Navigating to home page", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        home_selector = 'a[href="https://www.viagogo.co.uk"]'
        try:
            home_locator = self.page.locator(home_selector)
            home_locator.wait_for(timeout=10000)
            self.simulate_mouse_move(home_locator)
            home_locator.click()
            time.sleep(random.uniform(1, 2))
            self.random_scroll()
            log.info("Reached home page", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        except TimeoutError as e:
            raise BrowserScriptError(f"Home link not found - {e}")

    def run(self) -> str:
        """Run the full login sequence. Returns status message."""
        try:
            self.navigate_to_site()
            self.accept_cookies()
            if self.check_if_logged_in():
                self.go_home()
                return "Script success - browser already logged in, navigated to home"
            is_flow2 = self.detect_login_flow()
            self.fill_email()
            if is_flow2:
                self.fill_password()
                self.click_sign_in()
            else:
                self.click_continue()
                self.click_use_password()
                self.fill_password()
                self.click_sign_in()
            self.go_home()
            return "Script success - logged browser in, navigated to home"
        except Exception as e:
            log.exception(f"Error during viagogo login: {e}", extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            raise BrowserScriptError(f"Viagogo login failed: {str(e)}")