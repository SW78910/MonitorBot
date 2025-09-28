from playwright.sync_api import Page, TimeoutError
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.core_logging.logging_config import setup_logger
import uuid, random, time, math, re
from src.config import VGG_LOGIN_URL, LOG_LEVEL

log = setup_logger("browser_scripts.vgg.login", LOG_LEVEL)

# ----------------------------
# Human-ish timing parameters (centralised "knobs")
# ----------------------------
TINY    = (0.05, 0.09)
MICRO   = (0.06, 0.12)
SHORT   = (0.12, 0.25)
MEDIUM  = (0.20, 0.50)
LONG    = (1.3, 2.1)       # use only at major transitions

# Scroll behaviour "knobs"
SCROLL_BURSTS          = (2, 4)            # number of scroll bursts in a sequence
SCROLL_DELTA_RANGE     = (260, 980)        # px per burst (abs). Sign chosen per-burst.
SCROLL_BACKTRACK_PROB  = 0.45
SCROLL_BACKTRACK_RANGE = (120, 420)        # px magnitude for backtrack
SCROLL_TICK_STEPS      = (9, 24)           # ticks per burst
SCROLL_TICK_PAUSE      = (0.006, 0.015)    # inter-tick pause
SCROLL_TICK_JITTER     = (-0.004, 0.004)

VGG_PROFILE_URL = VGG_LOGIN_URL.replace("www.", "my.") + "/profile"
VGG_HOME_URL = VGG_LOGIN_URL

# Matching Constants
PROFILE_TEXT_RE  = re.compile(r"\b(Profile|My Hub|Sign out)\b", re.I)
PROFILE_LINK_CSS = 'a[href*="/profile"], a[href*="/myaccount"], a[href*="/secure/myaccount"]'

def _sleep(a_b): time.sleep(random.uniform(*a_b))
def _maybe(p: float) -> bool: return random.random() < p
def _ease_in_out_cubic(t: float) -> float:
    return 4*t*t*t if t < 0.5 else 1 - pow(-2*t+2, 3)/2

class VggLoginScript:
    """
    Same flow/selectors. Humanized: brisker landing, varied scroll bursts,
    chunked typing, gentle mouse movement. No gratuitous long idle waits.
    """

    def __init__(self, page: Page, headless_browser_type: str, email: str, password: str, script_uuid: str, profile_uuid: str) -> None:
        self.page = page
        self.headless_browser_type = headless_browser_type
        self.email = email
        self.password = password
        self.script_uuid = script_uuid
        self.profile_uuid = profile_uuid
        self._cursor = (random.uniform(20, 120), random.uniform(20, 120))

    # ------------- helpers -------------

    def _type_natural(self, text: str, base_ms=(95, 165), chunk_pause=SHORT) -> None:
        chunk_every = random.randint(3, 6)
        for i, ch in enumerate(text, 1):
            if ch in ("@", ".") and _maybe(0.55):
                _sleep(MEDIUM)  # short hesitation
            self.page.keyboard.type(ch, delay=random.randint(*base_ms))
            if _maybe(0.18):
                _sleep(MICRO)   # micro jitter
            if i % chunk_every == 0 and _maybe(0.7):
                _sleep(chunk_pause)
                chunk_every = random.randint(3, 6)

    def _move_mouse_to_box_center(self, box, jitter_ratio=0.25) -> None:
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

        if _maybe(0.35):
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
        steps = random.randint(*SCROLL_TICK_STEPS)
        remaining = total_delta
        for i in range(steps):
            phase = i / max(1, steps - 1)
            ease = _ease_in_out_cubic(phase)
            tick = (total_delta / steps) * (0.65 + 0.7 * ease)
            tick = math.copysign(abs(tick), total_delta)
            if abs(remaining) < abs(tick): tick = remaining
            self.page.mouse.wheel(0, tick)
            remaining -= tick
            time.sleep(max(0.0, random.uniform(*SCROLL_TICK_PAUSE) + random.uniform(*SCROLL_TICK_JITTER)))
        _sleep(MICRO)

    def _human_scroll_sequence(self) -> None:
        bursts = random.randint(*SCROLL_BURSTS)
        primary_dir = 1 if _maybe(0.8) else -1
        for b in range(bursts):
            center = (SCROLL_DELTA_RANGE[0] + SCROLL_DELTA_RANGE[1]) / 2
            sigma  = (SCROLL_DELTA_RANGE[1] - SCROLL_DELTA_RANGE[0]) / 6
            distance = abs(random.gauss(center, sigma))
            distance = max(SCROLL_DELTA_RANGE[0], min(SCROLL_DELTA_RANGE[1], distance))
            signed = distance * (primary_dir if b == 0 or _maybe(0.7) else -primary_dir)
            self._smooth_wheel(signed)
            _sleep(MICRO)
        if _maybe(SCROLL_BACKTRACK_PROB):
            self._smooth_wheel(-primary_dir * random.uniform(*SCROLL_BACKTRACK_RANGE))
            _sleep(MICRO)
        if _maybe(0.5):
            curr = self.page.evaluate("() => window.scrollY")
            if curr and curr > 30:
                remaining = -curr
                for i in range(random.randint(2, 3)):
                    part = remaining * (0.5 if i < 1 else 1.0)
                    self._smooth_wheel(part); remaining -= part
                _sleep(SHORT)

    def _wait_and_click(self, selector: str, visible: bool = True, after_pause=SHORT) -> None:
        btn = self.page.locator(selector)
        btn.wait_for(state="visible" if visible else "attached", timeout=12000)
        self._move_mouse_to(btn)
        btn.click()
        _sleep(after_pause)

    # ------------- flow -------------

    def navigate_to_site(self) -> None:
        log.debug("Navigating to viagogo.co.uk",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        self.page.goto(VGG_LOGIN_URL, wait_until="domcontentloaded")
        _sleep(TINY)

    def accept_cookies(self) -> None:
        log.debug("Checking for cookie banner",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        cookie_selector = 'button[data-testid="cookie-compliance-allow-all-button"]'
        btn = self.page.locator(cookie_selector)
        try:
            btn.wait_for(state="visible", timeout=3000)
            self._move_mouse_to(btn)
            btn.click()
            log.debug("Cookies accepted",
                     extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
            _sleep(SHORT)
        except TimeoutError:
            log.debug("No cookie banner found, proceeding",
                     extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})

    def simulate_human_mouse_to_element(self, locator) -> None:
        self._move_mouse_to(locator)

    def check_if_logged_in(self) -> bool:
        log.debug("Checking login status",
                  extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        try:
            # Auth hints (quick, non-brittle; no scrolling)
            auth_hint = self.page.locator(
                'a[href*="/logout"], a:has-text("Sign out"), a[href*="/profile"]'
            ).first
            if auth_hint.is_visible() or self.page.get_by_text(re.compile(r"\bMy Hub\b", re.I)).first.is_visible():
                log.debug("Already logged in (auth hint visible)",
                          extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
                return True

            # Otherwise, lightly trigger sign-in if present
            sign_in = self.page.get_by_role("link", name=re.compile(r"\b(Sign in|Log in)\b", re.I)).first
            if not sign_in.is_visible():
                sign_in = self.page.locator('a[href*="/secure/login"], a[href*="/signin"], a[href*="/login"]').first

            if sign_in.is_visible():
                self._move_mouse_to(sign_in)
                sign_in.click()
                _sleep(SHORT)
                log.debug("Clicked sign in",
                          extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
                return False

            raise BrowserScriptError("Could not determine login state or find a sign-in link")
        except Exception as e:
            raise BrowserScriptError(f"Login detection failed: {e}")

    def detect_login_flow(self) -> bool:
        try:
            self.page.wait_for_selector('input[name="password"]', timeout=2000)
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
            self._type_natural(self.email, base_ms=(105, 170), chunk_pause=MICRO)
            _sleep(SHORT)
        except TimeoutError as e:
            raise BrowserScriptError(f"Email input not found - {e}")

    def click_continue(self) -> None:
        log.debug("Clicking continue",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        self._wait_and_click('#sign-in-button button[type="submit"]:has-text("Continue"):visible')

    def click_use_password(self) -> None:
        log.debug("Clicking use password instead",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        self._wait_and_click('button:has-text("Use password instead")')

    def fill_password(self) -> None:
        log.debug("Filling password",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        sel = 'input[name="password"]'
        try:
            pwd = self.page.locator(sel)
            pwd.wait_for(timeout=12000)
            self._move_mouse_to(pwd)
            pwd.focus(); _sleep(SHORT)
            self._type_natural(self.password, base_ms=(115, 185), chunk_pause=MICRO)
            _sleep(SHORT)
        except TimeoutError as e:
            raise BrowserScriptError(f"Password input not found - {e}")

    def click_sign_in(self) -> None:
        log.debug("Clicking sign in",
                 extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        try:
            self._wait_and_click('#sign-in-button button[type="submit"]:has-text("Sign in"):visible',
                                 after_pause=LONG)  # one natural long wait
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
            self._human_scroll_sequence()  # quick “browse” glance
            log.debug("Reached home page",
                     extra={"profile_uuid": self.profile_uuid, "script_uuid": self.script_uuid})
        except TimeoutError as e:
            raise BrowserScriptError(f"Home link not found - {e}")

    def run(self) -> str:
        try:
            self.navigate_to_site()
            self.accept_cookies()
            # Optional quick orient glance:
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
