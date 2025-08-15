from __future__ import annotations
import time
from typing import Dict, Any
from camoufox.sync_api import Camoufox
from playwright.sync_api import Page
from logging_config import get_logger
from camoufox_module.scripts.chaos_cards import submit_chaos_form

log = get_logger("camoform.browser")

def _new_page(browser: Camoufox, url: str, timeout_ms: int) -> Page:
    """Create a page and navigate to URL (sync)."""
    page = browser.new_page()
    page.set_default_navigation_timeout(timeout_ms)
    page.goto(url, timeout=timeout_ms)
    page.wait_for_load_state("domcontentloaded")
    return page

def run_one_job_sync(
    *,
    url: str,
    email_record: Dict[str, str],
    proxy: Dict[str, str],
    settings: Dict[str, Any],
) -> dict:
    """
    Launch one Camoufox instance with the given proxy, open the URL,
    run the site's form logic, and exit. Returns a small result dict.
    """
    # Pull launch/navigation options
    headless = settings["headless"]
    humanize = settings["humanize"]
    disable_coop = settings["disable_coop"]
    block_images = settings["block_images"]
    timeout_ms = settings["navigation_timeout_ms"]

    try:
        # Camoufox sync usage mirrors Playwright sync—just change the init call. :contentReference[oaicite:1]{index=1}
        with Camoufox(
            geoip=True,            # pairs well with proxies; optional. :contentReference[oaicite:2]{index=2}
            proxy=proxy,           # {"server","username","password"}
            headless=headless,
            humanize=humanize,
            disable_coop=disable_coop,
            block_images=block_images,
        ) as browser:
            # Keep worker logs minimal; parent aggregates results.
            log.info("Launched browser with proxy=%s", proxy.get("server"))
            page = _new_page(browser, url, timeout_ms)
            submit_chaos_form(page, email_record)
            time.sleep(0.3)  # small delay; can be removed
            return {
                "ok": True,
                "email": email_record.get("email", ""),
                "proxy": proxy.get("server", ""),
            }

    except Exception as e:
        # Return a compact error—parent process will log a single line summary.
        return {
            "ok": False,
            "email": email_record.get("email", ""),
            "proxy": proxy.get("server", ""),
            "error": str(e),
        }
