from __future__ import annotations
from typing import Optional, Dict, Any, List
from error_handling.logging.logging_config import setup_logger
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError
from core.kameleo_service import KameleoService

log = setup_logger("kameleo.browser")

class BrowserManager:
    """
    Orchestrates Kameleo profile lookup/start/stop and returns a CDP WS endpoint for Puppeteer.
    """

    def __init__(self, service: Optional[KameleoService] = None):
        self.service = service or KameleoService()

    def get_profile_id_from_input(self, *, profile_id: Optional[str], profile_tag: Optional[str]) -> str:
        if profile_id:
            return profile_id
        if not profile_tag:
            raise BrowserInstanceError("Must supply either profile_id or profile_tag")
        matches = self.service.find_profiles_by_tag(profile_tag)
        if not matches:
            raise BrowserInstanceError(f"No profiles found with tag '{profile_tag}'")
        # choose first terminated/created (not running), else first
        chosen = None
        for p in matches:
            st = getattr(p, "status", None)
            state = getattr(st, "lifetime_state", None) if st else None
            if state in ("terminated", "created", None):
                chosen = p
                break
        chosen = chosen or matches[0]
        return chosen.id

    def start_and_get_ws(self, profile_id: str, *, headless: bool = False, preferences: Optional[Dict[str, Any]] = None, args: Optional[List[str]] = None) -> str:
        ws = self.service.start_profile(profile_id, headless=headless, preferences=preferences, args=args)
        log.info("Started profile", extra={"profile_id": profile_id, "ws": ws})
        return ws

    def stop(self, profile_id: str) -> None:
        self.service.stop_profile(profile_id)
        log.info("Stopped profile", extra={"profile_id": profile_id})
