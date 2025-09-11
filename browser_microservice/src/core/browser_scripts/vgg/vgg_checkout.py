import re
import time
import random
import urllib.parse
import uuid
from typing import Optional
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
            log.debug("Starting viagogo checkout script", extra=extra)
            self.navigate_to_url()
            # self.accept_cookies()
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
                self.enter_cvv_and_complete_purchase()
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

        except TimeoutError:
            pass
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
            self.page.wait_for_load_state("load", timeout=20000)  # page ready (cheap & reliable)
        except Exception as e:
            raise BrowserScriptError(f"Failed to navigate to URL: {e}")

    # def accept_cookies(self) -> None:
    #     """Click 'Allow All' if cookie banner is present."""
    #     try:
    #         btn = self.page.get_by_test_id("cookie-compliance-allow-all-button")
    #         self._move_mouse_to(btn) # adds delay
    #         btn.click(timeout=1000)  # auto-waits briefly if present; quick if not
    #         _sleep(SHORT)
    #     except TimeoutError:
    #         pass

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

            self._move_mouse_to(listing)
            listing.click()
            _sleep(SHORT)
            log.debug("Listing selected", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for listing: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to select listing: {e}")

    def click_select_in_popup(self) -> None:
        """
        Click 'Select' in the listing popup and capture the new tab immediately.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Clicking select in popup", extra=extra)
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
            log.debug("Select clicked; new tab captured", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for select button/new tab: {e}")
        except Exception as e:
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
            log.debug("Switched to new tab", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for new tab to load: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to switch to new tab: {e}")

    def verify_checkout_url(self) -> None:
        """Verify checkout URL contains our listing_id (supports ID=GUID|listingId|... or listingId=...)."""
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Verifying checkout URL", extra=extra)
        try:
            url = self.page.url  # Playwright page URL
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
            start.wait_for(state="visible", timeout=12000)
            self._move_mouse_to(start)
            start.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            log.debug("Start clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for start button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click start: {e}")

    def click_first_continue(self) -> None:
        """Click the first 'Continue'."""
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Clicking first continue", extra=extra)
        try:
            self.check_for_reminder_popup()

            # Primary: robust ARIA role query
            cont = self.page.get_by_role("button", name=re.compile(r"\bContinue\b", re.I)).first
            try:
                cont.click(timeout=15000)  # click auto-waits for actionability
            except TimeoutError:
                # Fallback: text-based selector + ensure in viewport
                alt = self.page.locator("button:has-text('Continue'), a:has-text('Continue')").first
                alt.scroll_into_view_if_needed(timeout=3000)
                alt.click(timeout=12000)

            log.debug("First continue clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for first continue: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click first continue: {e}")

    def click_second_continue(self) -> None:
        """Click the second 'Continue'."""
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Clicking second continue", extra=extra)
        try:
            self.check_for_reminder_popup()

            cont = self.page.get_by_role("button", name=re.compile(r"\bContinue\b", re.I)).first
            try:
                cont.click(timeout=15000)
            except TimeoutError:
                alt = self.page.locator("button:has-text('Continue'), a:has-text('Continue')").first
                alt.scroll_into_view_if_needed(timeout=3000)
                alt.click(timeout=12000)

            log.debug("Second continue clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for second continue: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click second continue: {e}")

    def select_saved_card(self) -> None:
        """
        Choose the saved card radio by last four digits.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Selecting saved card", extra=extra)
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

            log.debug("Saved card selected", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for saved card: {e}")
        except Exception as e:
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
            review.wait_for(state="visible", timeout=15000)
            self._move_mouse_to(review)
            review.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            log.debug("Review order clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for review order button: {e}")
        except Exception as e:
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

            # Primary: ARIA role by accessible name (handles <button><span>Buy Now</span></button>).
            buy = self.page.get_by_role("button", name=re.compile(r"\bBuy\s*Now\b", re.I)).first

            # Ensure it's present/visible; click() will then auto-wait for actionability.
            buy.wait_for(state="visible", timeout=15000)
            try:
                buy.scroll_into_view_if_needed(timeout=2000)  # cheap nudge if it's off-screen
            except Exception:
                pass

            self._move_mouse_to(buy)
            buy.click(timeout=20000)

            # Do NOT wait for 'networkidle' here—let enter_cvv() wait for the next expected UI.
            log.debug("Buy now clicked", extra=extra)

        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for buy now button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click buy now: {e}")

    def enter_cvv_and_complete_purchase(self) -> None:
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Entering CVV in modal", extra=extra)
        try:
            modal = self.page.locator("#modal-root").first
            modal.wait_for(state="visible", timeout=15000)

            label = modal.locator("label", has_text=re.compile(r"\bCVV\b", re.I)).first
            cvv_input = label.locator("input").first
            cvv_input.wait_for(state="visible", timeout=8000)

            self._move_mouse_to(cvv_input); cvv_input.click(); _sleep(MICRO)
            cvv_input.fill(self.cvv); _sleep(MICRO)

            complete = self._within_btn(modal, r"^Complete Purchase$")
            if complete.count() == 0:
                complete = modal.locator("button:has-text('Complete Purchase')").first

            self.page.wait_for_function("b => !!b && !b.disabled", complete, timeout=6000)
            self._move_mouse_to(complete); complete.click(timeout=15000)

            log.debug("CVV submitted and 'Complete Purchase' clicked", extra=extra)
        except Exception as e:
            raise BrowserScriptError(f"Failed to enter CVV / submit: {e}")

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
        Wait for the automatic processing pages and the external 3DS (Adyen/Revolut)
        to complete, without depending on a specific final HTML shape.

        Heuristics:
        - Success: confirmation/receipt/complete URL paths OR generic success phrases.
        - 3DS: PaymentVerification URL or Revolut messaging; just wait until it navigates away.
        - Failure: obvious failure phrases.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Waiting for 3DS/payment flow to finish", extra=extra)
        try:
            max_wait = int(os.getenv("VGG_3DS_WAIT", "300"))  # default 5 minutes
            deadline = time.time() + max_wait
            saw_verification = False
            last_heartbeat = 0.0

            success_url_re = re.compile(r"/secure/(?:buya|buy)/(?:confirmation|orderconfirmation|complete|receipt)", re.I)
            success_text_re = re.compile(
                r"(thank you|order (?:confirmed|number)|purchase (?:complete|confirmed)|you'?re all set|tickets? (?:purchased|confirmed))",
                re.I,
            )
            fail_text_re = re.compile(
                r"(payment (?:failed|declined|unsuccessful)|we couldn'?t process|try again|something went wrong)",
                re.I,
            )

            while time.time() < deadline:
                url_now = self.page.url or ""
                text = self._body_text_safe()

                # --- Success checks ---
                if success_url_re.search(url_now) or success_text_re.search(text):
                    log.debug("Detected purchase success state", extra=extra)
                    return

                # --- Failure checks (best-effort) ---
                if fail_text_re.search(text):
                    raise BrowserScriptError("Payment appears to have failed")

                # --- 3DS presence (Adyen/Revolut) ---
                if ("paymentverification" in url_now.lower()
                    or "authorise this payment" in text
                    or "verificationframe" in text
                    or ("revolut" in text and "check your" in text and "app" in text)):
                    if not saw_verification:
                        log.debug("On 3DS verification page; awaiting approval…", extra=extra)
                        saw_verification = True

                # If we are on the verification page, just wait for navigation / content change
                if saw_verification and "paymentverification" in url_now.lower():
                    if last_heartbeat + 15 < time.time():
                        log.debug("Still waiting for 3DS approval…", extra=extra)
                        last_heartbeat = time.time()
                    _sleep((0.8, 1.4))
                    continue

                # Light settle then re-check
                try:
                    self.page.wait_for_load_state("domcontentloaded", timeout=2000)
                except Exception:
                    pass
                _sleep((0.5, 1.1))

            raise BrowserScriptError("Timed out waiting for 3DS/confirmation")

        except Exception as e:
            log.exception(f"Error while waiting for 3DS/confirmation: {e}", extra=extra)
            raise

    def enter_cvv_and_complete_purchase(self) -> None:
        """
        Fill the CVV inside the buy-now modal and click 'Complete Purchase'.
        The button becomes enabled only after simple validation.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Entering CVV in modal", extra=extra)
        try:
            modal = self.page.locator("#modal-root")
            modal.wait_for(state="visible", timeout=15000)

            # CVV input can be identified by name OR placeholder (defensive)
            cvv_input = modal.locator("input[name='cvv'], input[placeholder='***']").first
            cvv_input.wait_for(state="visible", timeout=8000)

            self._move_mouse_to(cvv_input)
            cvv_input.click()
            _sleep(MICRO)
            cvv_input.fill(self.cvv)
            _sleep(MICRO)

            # Button lives inside the same modal
            complete = self._within_btn(modal, r"^Complete Purchase$")
            if complete.count() == 0:
                complete = modal.locator("button:has-text('Complete Purchase')").first
            complete.wait_for(state="attached", timeout=8000)

            # Wait until it becomes enabled; some UIs enable on blur → Tab once if needed
            try:
                self.page.wait_for_function("b => !!b && !b.disabled", complete, timeout=5000)
            except Exception:
                try:
                    cvv_input.press("Tab")
                except Exception:
                    pass
                self.page.wait_for_function("b => !!b && !b.disabled", complete, timeout=4000)

            self._move_mouse_to(complete)
            complete.click(timeout=15000)
            log.debug("CVV submitted and 'Complete Purchase' clicked", extra=extra)

        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout entering CVV / clicking Complete Purchase: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to enter CVV / submit: {e}")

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
        Wait for the automatic processing pages and the external 3DS (Adyen/Revolut)
        to complete, without depending on a specific final HTML shape.

        Heuristics:
        - Success: confirmation/receipt/complete URL paths OR generic success phrases.
        - 3DS: PaymentVerification URL or Revolut messaging; just wait until it navigates away.
        - Failure: obvious failure phrases.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.debug("Waiting for 3DS/payment flow to finish", extra=extra)
        try:
            max_wait = int(os.getenv("VGG_3DS_WAIT", "300"))  # default 5 minutes
            deadline = time.time() + max_wait
            saw_verification = False
            last_heartbeat = 0.0

            success_url_re = re.compile(r"/secure/(?:buya|buy)/(?:confirmation|orderconfirmation|complete|receipt)", re.I)
            success_text_re = re.compile(
                r"(thank you|order (?:confirmed|number)|purchase (?:complete|confirmed)|you'?re all set|tickets? (?:purchased|confirmed))",
                re.I,
            )
            fail_text_re = re.compile(
                r"(payment (?:failed|declined|unsuccessful)|we couldn'?t process|try again|something went wrong)",
                re.I,
            )

            while time.time() < deadline:
                url_now = self.page.url or ""
                text = self._body_text_safe()

                # --- Success checks ---
                if success_url_re.search(url_now) or success_text_re.search(text):
                    log.debug("Detected purchase success state", extra=extra)
                    return

                # --- Failure checks (best-effort) ---
                if fail_text_re.search(text):
                    raise BrowserScriptError("Payment appears to have failed")

                # --- 3DS presence (Adyen/Revolut) ---
                if ("paymentverification" in url_now.lower()
                    or "authorise this payment" in text
                    or "verificationframe" in text
                    or ("revolut" in text and "check your" in text and "app" in text)):
                    if not saw_verification:
                        log.debug("On 3DS verification page; awaiting approval…", extra=extra)
                        saw_verification = True

                # If we are on the verification page, just wait for navigation / content change
                if saw_verification and "paymentverification" in url_now.lower():
                    if last_heartbeat + 15 < time.time():
                        log.debug("Still waiting for 3DS approval…", extra=extra)
                        last_heartbeat = time.time()
                    _sleep((0.8, 1.4))
                    continue

                # Light settle then re-check
                try:
                    self.page.wait_for_load_state("domcontentloaded", timeout=2000)
                except Exception:
                    pass
                _sleep((0.5, 1.1))

            raise BrowserScriptError("Timed out waiting for 3DS/confirmation")

        except Exception as e:
            log.exception(f"Error while waiting for 3DS/confirmation: {e}", extra=extra)
            raise
