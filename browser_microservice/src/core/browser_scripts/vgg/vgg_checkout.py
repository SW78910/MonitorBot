import re
import os
import time
import random
import urllib.parse
from playwright.sync_api import Page, TimeoutError
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.config import PRODUCTION, LOG_LEVEL

log = setup_logger("browser_scripts.vgg.checkout", LOG_LEVEL)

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
        headless_browser_type: str,
        script_uuid: str,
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
        self.headless_browser_type = headless_browser_type,
        self.context = page.context
        self.script_uuid = script_uuid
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
    # Helpers
    # ----------------------------
    def _dev_pause(self, ms: int = 3000) -> None:
        """Tiny pause so you can eyeball the final state in non-prod."""
        try:
            self.page.wait_for_timeout(ms)
        except Exception:
            pass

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
        pat = re.compile(name_regex, re.I)
        loc = self.page.get_by_role("button", name=pat)
        if loc.count() > 0:
            return loc.first
        # Reliable fallback: use locator(has_text=...) with a regex (NOT :has-text("..."))
        return self.page.locator("button", has_text=pat).first

    def _click_human(self, locator, *, timeout: int = 15000, after_pause=MICRO, name_for_error: str = "element"):
        """
        Fast but realistic click:
        - wait for visibility (locator auto-waits/actionability)
        - quick scroll into view (built-in), tiny settle
        - smooth mouse move, click, micro settle
        """
        try:
            locator.wait_for(state="visible", timeout=timeout)
            try:
                locator.scroll_into_view_if_needed(timeout=min(2000, timeout))
            except Exception:
                pass  # not fatal; proceed
            self._move_mouse_to(locator)
            locator.click(timeout=timeout)
            _sleep(after_pause)
        except Exception as e:
            # Single error bucket with helpful context
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for {name_for_error}: {e}")
            raise BrowserScriptError(f"Failed to click {name_for_error}: {e}")

    def _click_continue_generic(self):
        """Shared logic for both 'Continue' steps."""
        cont = self.page.get_by_role("button", name=re.compile(r"\bContinue\b", re.I)).first
        if cont.count() == 0:
            cont = self.page.locator("button:has-text('Continue'), a:has-text('Continue')").first
        self._click_human(cont, name_for_error="continue button")

    # ----------------------------
    # Core flow
    # ----------------------------
    def run(self) -> None:
        """
        Runs the full checkout sequence.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        try:
            log.debug("Starting viagogo checkout script", extra=extra)
            self.navigate_to_url()
            # self.accept_cookies()
            self.ensure_logged_in_or_bail()
            self.select_listing()
            self.click_select_in_popup()   
            self.switch_to_new_tab()        
            self.verify_checkout_url()
            self.click_start()
            self.click_first_continue()
            self.click_second_continue()
            self.select_saved_card()
            self.click_review_order()
            self.click_buy_now()
            if PRODUCTION == "TRUE":
                # Enter cvv and go through 3DS
                self.handle_cvv_or_redirect()
                self.wait_for_3ds_and_confirmation()

            self._dev_pause()
            log.debug("Completed viagogo checkout script", extra=extra)
            return "Success running script - completed checkout script"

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
            try:
                modal.wait_for(state="visible", timeout=800)
            except TimeoutError:
                return

            log.debug("Reminder popup detected, clicking continue", extra=extra)
            btn = modal.get_by_role("button", name=re.compile(r"Continue", re.I))
            if btn.count() == 0:
                btn = modal.locator('button:has-text("Continue")')
            self._move_mouse_to(btn)
            btn.click(timeout=3000)
            _sleep(SHORT)
        except Exception as e:
            log.exception(f"Error handling reminder popup: {e}", extra=extra)
            raise BrowserScriptError(f"Failed to handle reminder popup: {e}")

    def navigate_to_url(self) -> None:
        """
        Go to listing URL; wait for document load, then rely on locator waits.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Navigating to listing URL", extra=extra)
        try:
            self.page.goto(self.url, wait_until="domcontentloaded")
            self.page.wait_for_load_state("load", timeout=20000)
            _sleep(MICRO)  # micro settle on arrival
        except Exception as e:
            raise BrowserScriptError(f"Failed to navigate to URL: {e}")

    # def accept_cookies(self) -> None:
    #     """Click 'Allow All' if cookie banner is present."""
    #     try:
    #         btn = self.page.get_by_test_id("cookie-compliance-allow-all-button")
    #         self._move_mouse_to(btn) # adds delay
    #         btn.click(timeout=1000)
    #         _sleep(SHORT)
    #     except TimeoutError:
    #         pass

    def ensure_logged_in_or_bail(self) -> None:
        """
        Instant login check: zero waits, zero side effects. Prefer presence over visibility.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Ensuring logged-in state", extra=extra)
        try:
            # Stable signed-in markers anywhere in the DOM (absolute/relative variants)
            auth_links = self.page.locator(
                'a[href*="/loginregister/logout"], a[href*="/logout"], a[href*="/secure/myaccount"]'
            )
            if auth_links.count() > 0:
                log.debug("Logged-in state confirmed (auth link present)", extra=extra)
                return

            # Lightweight text hint to cover nested labels (e.g., "My Hub", "Sign out", "Profile")
            if self.page.get_by_text(re.compile(r"\b(My Hub|Sign out|Profile)\b", re.I)).count() > 0:
                log.debug("Logged-in state confirmed (text hint present)", extra=extra)
                return

            raise BrowserScriptError("Not logged in - aborting checkout early.")
        except Exception as e:
            raise BrowserScriptError(f"Login check failed: {e}")

    def select_listing(self) -> None:
        """
        Click the target listing by listing_id after verifying it's not sold and meets min_price.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Selecting listing", extra=extra)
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

            self._click_human(listing, timeout=12000, name_for_error="listing")
            log.debug("Listing selected", extra=extra)
        except Exception as e:
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for listing: {e}")
            raise BrowserScriptError(f"Failed to select listing: {e}")

    def click_select_in_popup(self) -> None:
        """
        Click 'Select' in the listing popup and capture the new tab immediately.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Clicking select in popup", extra=extra)
        try:
            self.check_for_reminder_popup()

            sel = self._btn(r"^Select$")
            sel.wait_for(state="visible", timeout=12000)
            self._move_mouse_to(sel)

            # Official pattern: capture the new page at moment of click
            with self.context.expect_page(timeout=30000) as new_page_info:
                sel.click()
            self._new_page = new_page_info.value
            _sleep(MICRO)
            log.debug("Select clicked; new tab captured", extra=extra)
        except Exception as e:
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for select button/new tab: {e}")
            raise BrowserScriptError(f"Failed to click select in popup: {e}")

    def switch_to_new_tab(self) -> None:
        """
        Adopt the captured new page as our working page and wait for it to stabilize.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Switching to new tab", extra=extra)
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
            _sleep(MICRO)
            log.debug("Switched to new tab", extra=extra)
        except Exception as e:
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for new tab to load: {e}")
            raise BrowserScriptError(f"Failed to switch to new tab: {e}")

    def verify_checkout_url(self) -> None:
        """Verify checkout URL contains our listing_id (supports ID=GUID|listingId|... or listingId=...)."""
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Verifying checkout URL", extra=extra)
        try:
            url = self.page.url
            parsed = urllib.parse.urlparse(url)
            params = urllib.parse.parse_qs(parsed.query)

            ok = False

            # Case A: ID=<GUID>|<listingId>|...
            id_val = params.get("ID", [None])[0]
            if id_val:
                parts = urllib.parse.unquote(id_val).split("|")
                if len(parts) >= 2 and parts[1] == self.listing_id:
                    ok = True

            # Case B: listingId=<listingId>
            if not ok and params.get("listingId", [""])[0] == self.listing_id:
                ok = True

            # Fallback: raw decoded query contains the listing id
            if not ok and self.listing_id in urllib.parse.unquote(parsed.query):
                ok = True

            if not ok:
                raise BrowserScriptError(f"Listing ID not found in URL params. url={url}")

            log.debug("Checkout URL verified (listing_id matched).", extra=extra)
        except Exception as e:
            raise BrowserScriptError(f"Failed to verify checkout URL: {e}")

    def click_start(self) -> None:
        """
        Click the initial 'Start' button on checkout.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Clicking start", extra=extra)
        try:
            self.check_for_reminder_popup()
            start = self._btn(r"^Start$")
            self._click_human(start, timeout=12000, name_for_error="start button")
            try:
                self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            except Exception:
                pass
            _sleep(MICRO)
            log.debug("Start clicked", extra=extra)
        except Exception as e:
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for start button: {e}")
            raise BrowserScriptError(f"Failed to click start: {e}")

    def click_first_continue(self) -> None:
        """Click 'Confirm Quantity' in the new flow."""
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Clicking confirm quantity", extra=extra)
        try:
            self.check_for_reminder_popup()

            # Set desired quantity if the select exists (no waits, no side effects if absent)
            qty = self.page.locator('select[aria-labelledby="number-tickets-label"]').first
            if qty.count() > 0:
                try:
                    qty.select_option(self._ticket_quantity_str)
                except Exception:
                    pass

            confirm = self._btn(r"^Confirm\s*Quantity$")
            self._click_human(confirm, name_for_error="confirm quantity")
            log.debug("Confirm quantity clicked", extra=extra)
        except Exception as e:
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for confirm quantity: {e}")
            raise BrowserScriptError(f"Failed to click confirm quantity: {e}")

    def click_second_continue(self) -> None:
        """Click the second 'Continue'."""
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Clicking second continue", extra=extra)
        try:
            self.check_for_reminder_popup()
            self._click_continue_generic()
            log.debug("Second continue clicked", extra=extra)
        except Exception as e:
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for second continue: {e}")
            raise BrowserScriptError(f"Failed to click second continue: {e}")

    def select_saved_card(self) -> None:
        """
        Choose the saved card radio by last four digits.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Selecting saved card", extra=extra)
        try:
            self.check_for_reminder_popup()

            label = self.page.locator("label").filter(
                has_text=re.compile(rf"\*{{4}}\s*{re.escape(self.last_four_digits)}")
            )
            label.wait_for(state="visible", timeout=15000)
            radio = label.locator('input[type="radio"], input[type="Radio"]')

            self._move_mouse_to(label)
            radio.check(timeout=6000)  # uses actionability checks; faster & reliable
            _sleep(MICRO)

            log.debug("Saved card selected", extra=extra)
        except Exception as e:
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for saved card: {e}")
            raise BrowserScriptError(f"Failed to select saved card: {e}")

    def click_review_order(self) -> None:
        """
        Click the 'Review Order' button (appears after picking payment option).
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Clicking review order", extra=extra)
        try:
            self.check_for_reminder_popup()
            review = self._btn(r"^Review Order$")
            self._click_human(review, timeout=15000, name_for_error="review order button")
            try:
                self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            except Exception:
                pass
            _sleep(MICRO)
            log.debug("Review order clicked", extra=extra)
        except Exception as e:
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for review order button: {e}")
            raise BrowserScriptError(f"Failed to click review order: {e}")

    def click_buy_now(self) -> None:
        """
        Click the final 'Buy Now' button. Keep it simple: rely on Playwright's
        actionability auto-waits and avoid brittle load-state waits.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Clicking buy now", extra=extra)
        try:
            self.check_for_reminder_popup()

            buy = self.page.get_by_role("button", name=re.compile(r"\bBuy\s*Now\b", re.I)).first
            self._click_human(buy, timeout=20000, name_for_error="buy now button")
            log.debug("Buy now clicked", extra=extra)
        except Exception as e:
            if isinstance(e, TimeoutError):
                raise BrowserScriptError(f"Timeout waiting for buy now button: {e}")
            raise BrowserScriptError(f"Failed to click buy now: {e}")

    def handle_cvv_or_redirect(self) -> None:
        """
        After 'Buy Now', one of two things happens:
        A) A dialog appears inside #modal-root asking for CVV.
        B) The page navigates directly to ProcessPurchase / PaymentVerification (3DS).
        We race these outcomes. We never wait on '#modal-root' itself.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Post 'Buy Now': waiting for CVV dialog or processing/3DS...", extra=extra)

        deadline = time.time() + 25  # time to inject & render the modal

        while time.time() < deadline:
            url_now = (self.page.url or "").lower()

            # Outcome B: immediate redirect to processing/3DS
            if "processpurchase" in url_now or "paymentverification" in url_now:
                log.debug("Navigated to processing/3DS; CVV dialog skipped.", extra=extra)
                return

            # Outcome A: dialog under #modal-root becomes visible
            dialog = self.page.locator("#modal-root [role='dialog'][aria-modal='true']").first
            if dialog.count() and dialog.is_visible():
                log.debug("CVV dialog detected; filling CVV.", extra=extra)

                cvv_input = dialog.locator("input[name='cvv'], input[placeholder='***']").first
                cvv_input.wait_for(state="visible", timeout=8000)
                self._move_mouse_to(cvv_input)
                cvv_input.click()
                _sleep(MICRO)
                cvv_input.fill(self.cvv)
                _sleep(MICRO)
                try:
                    cvv_input.press("Tab")
                except Exception:
                    pass

                enabled_btn = dialog.locator("button:has-text('Complete Purchase'):not([disabled])").first
                enabled_btn.wait_for(state="visible", timeout=10000)
                self._move_mouse_to(enabled_btn)
                enabled_btn.click(timeout=15000)

                log.debug("'Complete Purchase' clicked.", extra=extra)
                return

            _sleep((0.15, 0.30))

        # Last-chance global probe (covers rare cases where dialog isn't under #modal-root)
        field = self.page.locator("input[name='cvv'], [aria-modal='true'] input[placeholder='***']").first
        if field.count() and field.is_visible():
            field.click(); _sleep(MICRO); field.fill(self.cvv); _sleep(MICRO)
            try:
                field.press("Tab")
            except Exception:
                pass
            self.page.locator("button:has-text('Complete Purchase'):not([disabled])").first.click(timeout=12000)
            return

        raise BrowserScriptError("No CVV dialog appeared and page did not navigate to processing/3DS.")

    def _body_text_safe(self, timeout: int = 1500) -> str:
        """Best-effort lowercased body text without throwing."""
        try:
            return (self.page.inner_text("body", timeout=timeout) or "").lower()
        except Exception:
            try:
                return (self.page.content() or "").lower()
            except Exception:
                return ""

    def wait_for_3ds_and_confirmation(self) -> None:
        """
        Wait through:
        - ProcessPurchase "please wait" page,
        - PaymentVerification (3DS / Revolut / Adyen),
        - final confirmation.
        Uses URL + generic text heuristics to avoid brittle DOM coupling.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Waiting for 3DS/payment flow to finish", extra=extra)
        try:
            max_wait = int(os.getenv("VGG_3DS_WAIT", "300"))  # seconds; default 5 min
            deadline = time.time() + max_wait
            saw_verification = False
            last_heartbeat = 0.0

            success_url_re = re.compile(r"/secure/(?:buya|buy)/(?:confirmation|orderconfirmation|complete|receipt)", re.I)
            success_text_re = re.compile(r"(thank you|order (?:confirmed|number)|purchase (?:complete|confirmed)|you'?re all set|tickets? (?:purchased|confirmed))", re.I)
            fail_text_re    = re.compile(r"(payment (?:failed|declined|unsuccessful)|we couldn'?t process|try again|something went wrong)", re.I)

            while time.time() < deadline:
                url_now = (self.page.url or "")
                body    = self._body_text_safe()

                # Success (URL or generic copy)
                if success_url_re.search(url_now) or success_text_re.search(body):
                    log.debug("Detected purchase success state", extra=extra)
                    return

                # Failure (best-effort)
                if fail_text_re.search(body):
                    raise BrowserScriptError("Payment appears to have failed")

                # 3DS presence signals
                low_url = url_now.lower()
                if ("paymentverification" in low_url
                    or "authorise this payment" in body
                    or "verificationframe" in body
                    or ("revolut" in body and "check your" in body and "app" in body)):
                    if not saw_verification:
                        log.debug("On 3DS verification page; awaiting approval…", extra=extra)
                        saw_verification = True

                # While explicitly on verification page, idle & poll
                if saw_verification and "paymentverification" in low_url:
                    if last_heartbeat + 15 < time.time():
                        log.debug("Still waiting for 3DS approval…", extra=extra)
                        last_heartbeat = time.time()
                    _sleep((0.8, 1.4))
                    continue

                # Light settle before re-checking
                try:
                    self.page.wait_for_load_state("domcontentloaded", timeout=2000)
                except Exception:
                    pass
                _sleep((0.5, 1.1))

            raise BrowserScriptError("Timed out waiting for 3DS/confirmation")
        except Exception as e:
            log.exception(f"Error while waiting for 3DS/confirmation: {e}", extra=extra)
            raise
