from playwright.sync_api import Page, TimeoutError
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.core_logging.logging_config import setup_logger
import uuid, random, time, math
from src.config import VGG_LOGIN_URL, LOG_LEVEL

log = setup_logger("browser_scripts.vgg.login", LOG_LEVEL)

# ----------------------------
# Human-ish timing parameters (all sub ~1.2s)
# ----------------------------
MICRO = (0.07, 0.13)
SHORT = (0.14, 0.30)
MEDIUM = (0.24, 0.58)
INITIAL_SETTLE = (0.10, 0.24)  # Slightly reduced randomized settle after initial page load
SCROLL_PAUSE = (0.11, 0.25)   # Slightly reduced pause for between-scroll waits

VGG_PROFILE_URL = VGG_LOGIN_URL.replace("www.", "my.") + "/profile"
VGG_HOME_URL = VGG_LOGIN_URL

def _sleep(a_b): time.sleep(random.uniform(*a_b))
def _maybe(p: float) -> bool: return random.random() < p
def _ease_in_out_cubic(t: float) -> float:
    return 4*t*t*t if t < 0.5 else 1 - pow(-2*t+2, 3)/2

class VggLoginScript:
    """
    Same flow/selectors. Humanized: slower, chunked typing; cookies before any scroll;
    smooth segmented scrolls (quick), gentle mouse movement. No long idle waits.
    """

    def __init__(self, page: Page, email: str, password: str, script_uuid: str, profile_uuid: str) -> None:
        self.page = page
        self.email = email
        self.password = password
        self.script_uuid = script_uuid
        self.profile_uuid = profile_uuid
        self._cursor = (random.uniform(20, 120), random.uniform(20, 120))

    # ------------- human helpers -------------

    def _type_natural(self, text: str, base_ms=(95, 165), chunk_pause=SHORT) -> None:
        """
        Slower, human-y typing:
        - per-key delay 95–165ms (password a bit slower),
        - small hesitations before '@' and '.',
        - brief chunk pauses every 3–6 chars,
        - micro jitter between some keys.
        """
        chunk_every = random.randint(3, 6)
        for i, ch in enumerate(text, 1):
            if ch in ("@", ".") and _maybe(0.55):
                _sleep(MEDIUM)  # short hesitation for special chars
            self.page.keyboard.type(ch, delay=random.randint(*base_ms))
            if _maybe(0.18):
                _sleep(MICRO)   # micro jitter between some keys
            if i % chunk_every == 0 and _maybe(0.7):
                _sleep(chunk_pause)
                chunk_every = random.randint(3, 6)  # re-randomize chunking

    def _move_mouse_to_box_center(self, box, jitter_ratio=0.25) -> None:
        """Curve-ish movement in small hops; total motion sub ~0.6s."""
        if not box: return
        tx = box["x"] + box["width"]  * random.uniform(0.38, 0.62)
        ty = box["y"] + box["height"] * random.uniform(0.38, 0.62)
        sx, sy = self._cursor
        mx = (sx + tx) / 2 + random.uniform(-36, 36)
        my = (sy + ty) / 2 + random.uniform(-36, 36)

        steps_1 = random.randint(10, 15)
        steps_2 = random.randint(12, 18)
        for i in range(steps_1):
            t = _ease_in_out_cubic((i+1)/steps_1)
            self.page.mouse.move(sx + (mx - sx)*t, sy + (my - sy)*t)
            _sleep((0.01, 0.02))
        for i in range(steps_2):
            t = _ease_in_out_cubic((i+1)/steps_2)
            self.page.mouse.move(mx + (tx - mx)*t, my + (ty - my)*t)
            _sleep((0.01, 0.02))

        if _maybe(0.35):  # tiny end jitter sometimes
            for _ in range(random.randint(2, 3)):
                jx = tx + random.uniform(-box["width"]*jitter_ratio*0.04,  box["width"]*jitter_ratio*0.04)
                jy = ty + random.uniform(-box["height"]*jitter_ratio*0.04, box["height"]*jitter_ratio*0.04)
                self.page.mouse.move(jx, jy); _sleep((0.01, 0.02))

        self._cursor = (tx, ty)
        _sleep(SHORT)

    def _move_mouse_to(self, locator) -> None:
        box = locator.bounding_box(timeout=5000)
        if box: self._move_mouse_to_box_center(box)

    def _smooth_wheel(self, total_delta: float) -> None:
        """Segmented smooth wheel with bell-shaped micro-pauses; quick overall."""
        steps = random.randint(14, 22)
        per = total_delta / steps
        for i in range(steps):
            self.page.mouse.wheel(0, per)
            phase = i / max(1, steps - 1)
            base = 0.012 + 0.022 * (1 - abs(phase - 0.5) * 2)  # slightly longer mid-scroll
            jitter = random.uniform(-0.006, 0.008)
            time.sleep(max(0.0, base + jitter))
        _sleep(SHORT)

    def _human_scroll_sequence(self) -> None:
        """
        Down in short segments with small pauses, maybe another down,
        tiny reverse nudge, then controlled return to top. Fast but human.
        """
        self._smooth_wheel(random.uniform(480, 840))
        if _maybe(0.55): self._smooth_wheel(random.uniform(280, 620))
        _sleep(SHORT)
        if _maybe(0.33): self._smooth_wheel(random.uniform(-110, -230))
        curr = self.page.evaluate("() => window.scrollY")
        if curr and curr > 0:
            remaining = -curr
            for _ in range(random.randint(2, 3)):
                part = remaining * random.uniform(0.4, 0.6)
                self._smooth_wheel(part); remaining -= part
            if abs(remaining) > 6: self._smooth_wheel(remaining)
        _sleep(SHORT)

    # ------------- flow -------------

    def navigate_to_site(self) -> None:
        log.debug("Navigating to viagogo.co.uk",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        # No scrolling here — we'll accept cookies first.
        self.page.goto(VGG_LOGIN_URL, wait_until="domcontentloaded")
        _sleep(SHORT)

    def accept_cookies(self) -> None:
        log.debug("Checking for cookie banner",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        try:
            cookie_selector = 'button[data-testid="cookie-compliance-allow-all-button"]'
            self.page.wait_for_selector(cookie_selector, timeout=12000)
            btn = self.page.locator(cookie_selector)
            self._move_mouse_to(btn)
            btn.click()
            log.debug("Cookies accepted",
                     extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            _sleep(SHORT)
        except TimeoutError:
            log.debug("No cookie banner found, proceeding",
                     extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})

    def simulate_human_mouse_to_element(self, locator) -> None:
        # keep public method for compatibility
        self._move_mouse_to(locator)

    def check_if_logged_in(self) -> bool:
        log.debug("Checking login status",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        try:
            self.page.wait_for_selector(f'a[href="{VGG_PROFILE_URL}"]', timeout=6000)
            log.debug("Already logged in",
                     extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            return True
        except TimeoutError:
            pass

        try:
            # Only now do a small “orient” look
            self._smooth_wheel(random.uniform(280, 560))
            self._smooth_wheel(random.uniform(-180, -360))

            sign_in_selector = 'a[href^="/secure/login"]'
            self.page.wait_for_selector(sign_in_selector, timeout=6000)
            sign_in = self.page.locator(sign_in_selector)
            self._move_mouse_to(sign_in)
            sign_in.click()
            log.debug("Clicked sign in",
                     extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            _sleep(MEDIUM)
            return False
        except TimeoutError as e:
            raise BrowserScriptError(f"Neither sign in nor profile button found - {e}")

    def detect_login_flow(self) -> bool:
        try:
            self.page.wait_for_selector('input[name="password"]', timeout=4000)
            return True
        except TimeoutError:
            return False

    def fill_email(self) -> None:
        log.debug("Filling email",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        sel = 'form:has(#sign-in-button) input[name="email"]'
        try:
            email = self.page.locator(sel)
            email.wait_for(timeout=12000)
            self._move_mouse_to(email)
            email.focus(); _sleep(SHORT)
            self._type_natural(self.email, base_ms=(105, 175), chunk_pause=SHORT)
            _sleep(MEDIUM)
        except TimeoutError as e:
            raise BrowserScriptError(f"Email input not found - {e}")

    def click_continue(self) -> None:
        log.debug("Clicking continue",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        sel = '#sign-in-button button[type="submit"]:has-text("Continue"):visible'
        try:
            btn = self.page.locator(sel)
            btn.wait_for(state="visible", timeout=12000)
            self._move_mouse_to(btn)
            btn.click()
            _sleep(MEDIUM)
        except TimeoutError as e:
            raise BrowserScriptError(f"Continue button not found or not visible - {e}")

    def click_use_password(self) -> None:
        log.debug("Clicking use password instead",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        sel = 'button:has-text("Use password instead")'
        try:
            btn = self.page.locator(sel)
            btn.wait_for(timeout=12000)
            self._move_mouse_to(btn)
            btn.click()
            _sleep(MEDIUM)
        except TimeoutError as e:
            raise BrowserScriptError(f"Use password button not found - {e}")

    def fill_password(self) -> None:
        log.debug("Filling password",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        sel = 'input[name="password"]'
        try:
            pwd = self.page.locator(sel)
            pwd.wait_for(timeout=12000)
            self._move_mouse_to(pwd)
            pwd.focus(); _sleep(SHORT)
            # Slightly slower than email
            self._type_natural(self.password, base_ms=(115, 190), chunk_pause=SHORT)
            _sleep(MEDIUM)
        except TimeoutError as e:
            raise BrowserScriptError(f"Password input not found - {e}")

    def click_sign_in(self) -> None:
        log.debug("Clicking sign in",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        sel = '#sign-in-button button[type="submit"]:has-text("Sign in"):visible'
        try:
            btn = self.page.locator(sel)
            btn.wait_for(timeout=12000)
            self._move_mouse_to(btn)
            btn.click()
            self.page.wait_for_selector(f'a[href="{VGG_PROFILE_URL}"]', timeout=12000)
            log.debug("Sign in successful",
                     extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        except TimeoutError as e:
            raise BrowserScriptError(f"Sign in failed or profile not loaded - {e}")

    def go_home(self) -> None:
        log.debug("Navigating to home page",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        sel = f'a[href="{VGG_HOME_URL}"]'
        try:
            link = self.page.locator(sel)
            link.wait_for(timeout=12000)
            self._move_mouse_to(link)
            link.click()
            _sleep(MEDIUM)
            # one quick “browse” glance, then done
            self._human_scroll_sequence()
            log.debug("Reached home page",
                     extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        except TimeoutError as e:
            raise BrowserScriptError(f"Home link not found - {e}")

    def run(self) -> str:
        try:
            self.navigate_to_site()
            self.accept_cookies()             # <- cookies before anything else
            # (optional) a tiny look around once un-greyed:
            self._human_scroll_sequence()

            if self.check_if_logged_in():
                self.go_home()
                return "Script success - already logged in, navigated home"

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
            return "Script success - logged in, navigated home"
        except Exception as e:
            log.exception(f"Error during viagogo login: {e}",
                          extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            raise BrowserScriptError(f"Viagogo login failed: {str(e)}")