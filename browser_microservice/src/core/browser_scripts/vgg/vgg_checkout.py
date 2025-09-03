import re
import time
import random
import urllib.parse
import uuid
from typing import Optional
from playwright.sync_api import Page, TimeoutError
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.config import PRODUCTION


log = setup_logger("browser_scripts.vgg.checkout")

# ----------------------------
# Human-ish timing (fast variant)
# ----------------------------
MICRO   = (0.02, 0.05)   # tiny jitter
SHORT   = (0.06, 0.12)   # brief pause

def _sleep(a_b): time.sleep(random.uniform(*a_b))
def _maybe(p: float) -> bool: return random.random() < p

def _ease_in_out_cubic(t: float) -> float:
    return 4*t*t*t if t < 0.5 else 1 - pow(-2*t+2, 3)/2


class VggCheckoutScript:
    """
    Executes the viagogo checkout process using Playwright.
    Assumes the profile is already logged in.

    Humanization: very light cursor moves and micro-pauses only where it helps
    actionability (focus/hover), otherwise we favor speed.
    """

    def __init__(
        self,
        page: Page,
        profile_uuid: str,
        email: str,
        password: str,
        last_four_digits: str,
        cvv: str,
        url: str,
        listing_id: str,
        event_id: str,
        min_price: str,
        ticket_quantity: str
    ):
        self.page = page
        self.context = page.context
        self.script_uuid = str(uuid.uuid4())
        self.profile_uuid = profile_uuid
        self.email = email
        self.password = password
        self.last_four_digits = last_four_digits
        self.cvv = cvv
        self.url = url
        self.listing_id = listing_id
        self.event_id = event_id
        self.min_price = min_price
        self.ticket_quantity = ticket_quantity
        # normalized helpers (avoid re-casting everywhere)
        self._min_price_int = int(min_price)
        self._ticket_quantity_str = str(ticket_quantity)

        self._cursor = (random.uniform(60, 160), random.uniform(60, 160))
        self._new_page = None  # captured popup/new tab

    # ----------------------------
    # tiny human helpers (fast)
    # ----------------------------
    def _move_mouse_to_box_center(self, box, jitter_ratio=0.2) -> None:
        """Quick, smooth-ish move; sub ~0.4s."""
        if not box: return
        tx = box["x"] + box["width"]  * random.uniform(0.42, 0.58)
        ty = box["y"] + box["height"] * random.uniform(0.42, 0.58)
        sx, sy = self._cursor
        mx = (sx + tx) / 2 + random.uniform(-24, 24)
        my = (sy + ty) / 2 + random.uniform(-24, 24)

        steps_1 = random.randint(6, 9)
        steps_2 = random.randint(8, 11)
        for i in range(steps_1):
            t = _ease_in_out_cubic((i+1)/steps_1)
            self.page.mouse.move(sx + (mx - sx)*t, sy + (my - sy)*t)
            _sleep((0.005, 0.012))
        for i in range(steps_2):
            t = _ease_in_out_cubic((i+1)/steps_2)
            self.page.mouse.move(mx + (tx - mx)*t, my + (ty - my)*t)
            _sleep((0.005, 0.012))

        if _maybe(0.25):
            jx = tx + random.uniform(-box["width"]*jitter_ratio*0.02,  box["width"]*jitter_ratio*0.02)
            jy = ty + random.uniform(-box["height"]*jitter_ratio*0.02, box["height"]*jitter_ratio*0.02)
            self.page.mouse.move(jx, jy); _sleep(MICRO)

        self._cursor = (tx, ty)
        _sleep(MICRO)

    def _move_mouse_to(self, locator) -> None:
        try:
            box = locator.bounding_box(timeout=4000)
            if box:
                self._move_mouse_to_box_center(box)
        except TimeoutError:
            pass  # not critical; clicking will still auto-wait

    def _btn(self, name_regex: str):
        """
        Prefer role-based button locator, fallback to text filter.
        """
        # Role-based, resilient to CSS/class churn
        # (Playwright get_by_role is recommended.)  # noqa
        # https://playwright.dev/python/docs/locators
        loc = self.page.get_by_role("button", name=re.compile(name_regex, re.I))
        # Fallback if role mapping is odd:
        return loc if loc else self.page.locator(f'button:has-text("{name_regex}")')

    def _within_btn(self, container, name_regex: str):
        return container.get_by_role("button", name=re.compile(name_regex, re.I))

    # ----------------------------
    # Core flow
    # ----------------------------
    def run(self) -> None:
        """
        Runs the full checkout sequence.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        try:
            log.info("Starting viagogo checkout script", extra=extra)
            self.navigate_to_url()
            self.select_quantity_and_continue()
            self.select_listing()
            self.click_select_in_popup()     # captures new tab
            self.switch_to_new_tab()         # adopts captured page
            self.verify_checkout_url()
            self.log_page_text()             # optional, can be commented if noisy
            self.click_start()
            self.click_first_continue()
            self.click_second_continue()
            self.select_saved_card()
            self.click_review_order()
            self.click_buy_now()
            if PRODUCTION:
                self.enter_cvv()
            log.info("Completed viagogo checkout script", extra=extra)
        except Exception as e:
            log.exception(f"Error during checkout script execution: {e}", extra=extra)
            raise BrowserScriptError(f"Checkout script failed: {e}")

    # ----------------------------
    # Steps
    # ----------------------------
    def check_for_reminder_popup(self) -> None:
        """
        If reminder modal appears, click 'Continue' inside it quickly.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        try:
            modal = self.page.locator("#modal-root")
            if modal.is_visible(timeout=800):
                log.info("Reminder popup detected, clicking continue", extra=extra)
                btn = modal.get_by_role("button", name=re.compile(r"Continue", re.I))
                # fallback if role fails
                if not btn or btn.count() == 0:
                    btn = modal.locator('button:has-text("Continue")')
                self._move_mouse_to(btn)
                btn.click(timeout=3000)
                _sleep(SHORT)
        except TimeoutError:
            pass
        except Exception as e:
            log.exception(f"Error handling reminder popup: {e}", extra=extra)
            raise BrowserScriptError(f"Failed to handle reminder popup: {e}")

    def navigate_to_url(self) -> None:
        """
        Go to listing URL and wait for network to settle.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Navigating to listing URL", extra=extra)
        try:
            self.page.goto(self.url, wait_until="domcontentloaded")
            self.page.wait_for_load_state("networkidle", timeout=30000)
        except Exception as e:
            raise BrowserScriptError(f"Failed to navigate to URL: {e}")

    def select_quantity_and_continue(self) -> None:
        """
        Select desired ticket quantity and click Continue in the first popup.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Selecting ticket quantity", extra=extra)
        try:
            self.check_for_reminder_popup()

            # More resilient than classnames: ARIA label
            qty = self.page.locator('select[aria-label="Number of tickets"]')
            qty.wait_for(state="visible", timeout=10000)
            self._move_mouse_to(qty)
            qty.select_option(self._ticket_quantity_str)
            _sleep(MICRO)

            # Continue button (prefer role locator)
            cont = self._btn(r"^Continue$")
            cont.wait_for(state="visible", timeout=8000)
            self._move_mouse_to(cont)
            cont.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            log.info("Quantity selected and continued", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for quantity selector or continue button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to select quantity and continue: {e}")

    def select_listing(self) -> None:
        """
        Click the target listing by listing_id after verifying it's not sold and meets min_price.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Selecting listing", extra=extra)
        try:
            self.check_for_reminder_popup()

            listing = self.page.locator(f'div[data-listing-id="{self.listing_id}"]')
            listing.wait_for(state="visible", timeout=12000)

            if listing.get_attribute("data-is-sold") != "0":
                raise BrowserScriptError("Listing is sold")

            raw = listing.get_attribute("data-price") or ""
            price_num = int(re.sub(r"[^\d]", "", raw)) if re.search(r"\d", raw) else 0
            if price_num != self._min_price_int:
                raise BrowserScriptError(f"Listing price {price_num} doesn't equal formatted price - {self.min_price}")

            self._move_mouse_to(listing)
            listing.click()
            _sleep(SHORT)
            log.info("Listing selected", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for listing: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to select listing: {e}")

    def click_select_in_popup(self) -> None:
        """
        Click 'Select' in the listing popup and capture the new tab immediately.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking select in popup", extra=extra)
        try:
            self.check_for_reminder_popup()

            # Prefer role-based locator by name "Select"
            # The 'Select' is inside an <a ... target="_blank"><button>...</button></a>
            sel = self._btn(r"^Select$")
            sel.wait_for(state="visible", timeout=12000)
            self._move_mouse_to(sel)

            # Capture the new page at the moment of click (official pattern)
            # https://playwright.dev/python/docs/pages#handle-new-pages  # noqa
            with self.context.expect_page(timeout=30000) as new_page_info:
                sel.click()
            self._new_page = new_page_info.value
            log.info("Select clicked; new tab captured", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for select button/new tab: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click select in popup: {e}")

    def switch_to_new_tab(self) -> None:
        """
        Adopt the captured new page as our working page and wait for it to stabilize.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Switching to new tab", extra=extra)
        try:
            if self._new_page:
                self.page = self._new_page
            else:
                # Fallback: pick the newest page that looks like checkout
                pages = self.context.pages
                candidate = next((p for p in reversed(pages)
                                  if "/secure/buy" in (p.url or "")), None)
                if not candidate:
                    raise BrowserScriptError("No new checkout tab found")
                self.page = candidate

            self.page.wait_for_load_state("domcontentloaded", timeout=30000)
            log.info("Switched to new tab", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for new tab to load: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to switch to new tab: {e}")

    def verify_checkout_url(self) -> None:
        """
        Verify checkout URL contains expected params: listingId, eventId, categoryId, quantity.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Verifying checkout URL", extra=extra)
        try:
            parsed = urllib.parse.urlparse(self.page.url)
            params = urllib.parse.parse_qs(parsed.query)
            if (
                params.get("listingId", [""])[0] != self.listing_id or
                params.get("eventId", [""])[0] != self.event_id or
                params.get("quantity", [""])[0] != self._ticket_quantity_str
            ):
                raise BrowserScriptError(
                    "Checkout URL parameters do not match expected values"
                )
            log.info("Checkout URL verified", extra=extra)
        except Exception as e:
            raise BrowserScriptError(f"Failed to verify checkout URL: {e}")

    def log_page_text(self) -> None:
        """
        Non-selectively log all rendered text on the page (can be noisy).
        Comment out if too heavy; kept isolated for easy toggling.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Logging page text", extra=extra)
        try:
            # Using innerText grabs visible rendered text (often clearer than textContent)
            body_text = self.page.evaluate("() => document.body && document.body.innerText")
            log.info(f"Page text: {body_text}", extra=extra)
        except Exception as e:
            log.exception(f"Failed to log page text: {e}", extra=extra)
            # Non-fatal on purpose.

    def click_start(self) -> None:
        """
        Click the initial 'Start' button on checkout.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking start", extra=extra)
        try:
            self.check_for_reminder_popup()
            start = self._btn(r"^Start$")
            start.wait_for(state="visible", timeout=12000)
            self._move_mouse_to(start)
            start.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            log.info("Start clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for start button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click start: {e}")

    def click_first_continue(self) -> None:
        """
        Click the first 'Continue'.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking first continue", extra=extra)
        try:
            self.check_for_reminder_popup()
            cont = self._btn(r"^Continue$")
            cont.wait_for(state="visible", timeout=12000)
            self._move_mouse_to(cont)
            cont.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            log.info("First continue clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for first continue: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click first continue: {e}")

    def click_second_continue(self) -> None:
        """
        Click the second 'Continue'.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking second continue", extra=extra)
        try:
            self.check_for_reminder_popup()
            cont = self._btn(r"^Continue$")
            cont.wait_for(state="visible", timeout=12000)
            self._move_mouse_to(cont)
            cont.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            log.info("Second continue clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for second continue: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click second continue: {e}")

    def select_saved_card(self) -> None:
        """
        Choose the saved card radio by last four digits.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Selecting saved card", extra=extra)
        try:
            self.check_for_reminder_popup()

            # Look for label that contains **** {last_four}
            # Prefer a role/label-based query, fall back to text match within label
            # (Radio will be inside the label)
            label = self.page.locator("label").filter(has_text=re.compile(rf"\*{{4}}\s*{re.escape(self.last_four_digits)}"))
            label.wait_for(state="visible", timeout=15000)
            radio = label.locator('input[type="radio"], input[type="Radio"]')

            self._move_mouse_to(label)
            # Using check() ensures proper actionability checks.  # noqa
            radio.check(timeout=6000)
            _sleep(MICRO)

            log.info("Saved card selected", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for saved card: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to select saved card: {e}")

    def click_review_order(self) -> None:
        """
        Click the 'Review Order' button (appears after picking payment option).
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking review order", extra=extra)
        try:
            self.check_for_reminder_popup()
            review = self._btn(r"^Review Order$")
            review.wait_for(state="visible", timeout=15000)
            self._move_mouse_to(review)
            review.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            log.info("Review order clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for review order button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click review order: {e}")

    def click_buy_now(self) -> None:
        """
        Click the final 'Buy Now' button.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking buy now", extra=extra)
        try:
            self.check_for_reminder_popup()
            buy = self._btn(r"^Buy Now$")
            buy.wait_for(state="visible", timeout=15000)
            self._move_mouse_to(buy)
            buy.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            log.info("Buy now clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for buy now button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click buy now: {e}")

    def enter_cvv(self) -> None:
        """
        Enter CVV in the popup if PRODUCTION=True.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Entering CVV", extra=extra)
        try:
            self.check_for_reminder_popup()
            cvv = self.page.locator('input[name="cvv"]')
            cvv.wait_for(state="visible", timeout=15000)
            self._move_mouse_to(cvv)
            cvv.fill(self.cvv)
            _sleep(MICRO)
            log.info("CVV entered", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for CVV input: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to enter CVV: {e}")
