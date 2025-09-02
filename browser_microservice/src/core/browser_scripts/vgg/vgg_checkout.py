import re
from typing import Dict
from playwright.sync_api import Page, TimeoutError
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.config import PRODUCTION
import urllib.parse
import uuid

log = setup_logger("browser_scripts.vgg.checkout")

class VggCheckoutScript:
    """
    Executes the viagogo checkout process using Playwright.
    Assumes the profile is already logged in.
    """

    def __init__(self, 
        page: Page, 
        profile_uuid: str,
        email: str,
        password: str,
        last_four_digits: str,
        cvv: str,
        url: str,
        listing_id: str,
        event_id: str,
        category_id: str,
        min_price: int,
        ticket_quantity: int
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
        self.category_id = category_id
        self.min_price = min_price
        self.ticket_quantity = ticket_quantity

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
            self.click_select_in_popup()
            self.switch_to_new_tab()
            self.verify_checkout_url()
            self.log_page_text()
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

    def check_for_reminder_popup(self) -> None:
        """
        Checks for and handles the reminder popup if present.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        try:
            modal = self.page.locator("#modal-root")
            if modal.is_visible(timeout=1000):
                log.info("Reminder popup detected, clicking continue", extra=extra)
                self.page.locator('button:has-text("Continue")').first.click(timeout=5000)
        except TimeoutError:
            pass
        except Exception as e:
            log.exception(f"Error handling reminder popup: {e}", extra=extra)
            raise BrowserScriptError(f"Failed to handle reminder popup: {e}")

    def navigate_to_url(self) -> None:
        """
        Navigates to the provided URL.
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
        Selects the ticket quantity and clicks continue.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Selecting ticket quantity", extra=extra)
        try:
            self.check_for_reminder_popup()
            quantity_select = self.page.locator('select[aria-label="Number of tickets"]')
            quantity_select.wait_for(state="visible", timeout=10000)
            quantity_select.select_option(str(self.ticket_quantity))
            continue_button = self.page.locator('button:has-text("Continue")').first
            continue_button.wait_for(state="visible", timeout=5000)
            continue_button.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)
            log.info("Quantity selected and continued", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for quantity selector or continue button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to select quantity and continue: {e}")

    def select_listing(self) -> None:
        """
        Selects the specific listing after verifying price and availability.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Selecting listing", extra=extra)
        try:
            self.check_for_reminder_popup()
            listing_locator = self.page.locator(f'div[data-listing-id="{self.listing_id}"]')
            listing_locator.wait_for(state="visible", timeout=10000)
            if listing_locator.get_attribute("data-is-sold") != "0":
                raise BrowserScriptError("Listing is sold")
            data_price = listing_locator.get_attribute("data-price")
            if data_price:
                price_str = re.sub(r'[^\d]', '', data_price)  # Strip currency and non-digits
                price = int(price_str) if price_str else 0
                if price < self.min_price:
                    raise BrowserScriptError(f"Listing price {price} below min_price {self.min_price}")
            listing_locator.click()
            log.info("Listing selected", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for listing: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to select listing: {e}")

    def click_select_in_popup(self) -> None:
        """
        Clicks the select button in the listing popup.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking select in popup", extra=extra)
        try:
            self.check_for_reminder_popup()
            select_button = self.page.locator('button:has-text("Select")')
            select_button.wait_for(state="visible", timeout=10000)
            select_button.click()
            log.info("Select clicked in popup", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for select button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click select in popup: {e}")

    def switch_to_new_tab(self) -> None:
        """
        Switches to the new tab opened after selecting the listing.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Switching to new tab", extra=extra)
        try:
            with self.context.expect_page(timeout=30000) as new_page_info:
                pass  # Click already happened, but wait for event
            self.page = new_page_info.value
            self.page.wait_for_load_state("domcontentloaded", timeout=30000)
            log.info("Switched to new tab", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for new tab: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to switch to new tab: {e}")

    def verify_checkout_url(self) -> None:
        """
        Verifies the checkout URL matches expected parameters.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Verifying checkout URL", extra=extra)
        try:
            current_url = self.page.url
            parsed = urllib.parse.urlparse(current_url)
            params = urllib.parse.parse_qs(parsed.query)
            if (params.get("listingId", [""])[0] != self.listing_id or
                params.get("eventId", [""])[0] != self.event_id or
                params.get("categoryId", [""])[0] != self.category_id or
                params.get("quantity", [""])[0] != str(self.ticket_quantity)):
                raise BrowserScriptError("Checkout URL parameters do not match expected values")
            log.info("Checkout URL verified", extra=extra)
        except Exception as e:
            raise BrowserScriptError(f"Failed to verify checkout URL: {e}")

    def log_page_text(self) -> None:
        """
        Logs all rendered text on the current page.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Logging page text", extra=extra)
        try:
            page_text = self.page.text_content("body")
            log.info(f"Page text: {page_text}", extra=extra)
        except Exception as e:
            log.exception(f"Failed to log page text: {e}", extra=extra)
            # Not raising, as per user: if tricky, comment for another prompt. Treating as non-fatal.

    def click_start(self) -> None:
        """
        Clicks the start button.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking start", extra=extra)
        try:
            self.check_for_reminder_popup()
            start_button = self.page.locator('button:has-text("Start")')
            start_button.wait_for(state="visible", timeout=10000)
            start_button.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)
            log.info("Start clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for start button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click start: {e}")

    def click_first_continue(self) -> None:
        """
        Clicks the first continue button.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking first continue", extra=extra)
        try:
            self.check_for_reminder_popup()
            continue_button = self.page.locator('button:has-text("Continue")').first
            continue_button.wait_for(state="visible", timeout=10000)
            continue_button.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)
            log.info("First continue clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for first continue: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click first continue: {e}")

    def click_second_continue(self) -> None:
        """
        Clicks the second continue button.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking second continue", extra=extra)
        try:
            self.check_for_reminder_popup()
            continue_button = self.page.locator('button:has-text("Continue")').first
            continue_button.wait_for(state="visible", timeout=10000)
            continue_button.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)
            log.info("Second continue clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for second continue: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click second continue: {e}")

    def select_saved_card(self) -> None:
        """
        Selects the saved card using last four digits.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Selecting saved card", extra=extra)
        try:
            self.check_for_reminder_popup()
            card_label = self.page.locator(f'label:has-text("**** {self.last_four_digits}")')
            card_label.wait_for(state="visible", timeout=10000)
            card_input = card_label.locator('input[type="radio"]')
            card_input.check()
            log.info("Saved card selected", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for saved card: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to select saved card: {e}")

    def click_review_order(self) -> None:
        """
        Clicks the review order button.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking review order", extra=extra)
        try:
            self.check_for_reminder_popup()
            review_button = self.page.locator('button:has-text("Review Order")')
            review_button.wait_for(state="visible", timeout=10000)
            review_button.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)
            log.info("Review order clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for review order button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click review order: {e}")

    def click_buy_now(self) -> None:
        """
        Clicks the buy now button.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Clicking buy now", extra=extra)
        try:
            self.check_for_reminder_popup()
            buy_button = self.page.locator('button:has-text("Buy Now")')
            buy_button.wait_for(state="visible", timeout=10000)
            buy_button.click()
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)
            log.info("Buy now clicked", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for buy now button: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to click buy now: {e}")

    def enter_cvv(self) -> None:
        """
        Enters the CVV in the popup.
        """
        extra = {"script_uuid": self.script_uuid, "profile_uuid": self.profile_uuid}
        log.info("Entering CVV", extra=extra)
        try:
            self.check_for_reminder_popup()
            cvv_input = self.page.locator('input[name="cvv"]')
            cvv_input.wait_for(state="visible", timeout=10000)
            cvv_input.fill(self.cvv)
            log.info("CVV entered", extra=extra)
        except TimeoutError as e:
            raise BrowserScriptError(f"Timeout waiting for CVV input: {e}")
        except Exception as e:
            raise BrowserScriptError(f"Failed to enter CVV: {e}")