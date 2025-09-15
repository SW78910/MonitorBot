from enum import Enum
from typing import Dict, Any, Optional
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.config import LOG_LEVEL


log = setup_logger("browser.client_status_response", LOG_LEVEL)


class ClientState(Enum):
    """
    Possible states of ClientStatusResponse.
    """
    PENDING = "pending"
    FAILURE = "failure"
    SUCCESS = "success"


class ClientStatusResponse:
    """
    This is a helper for logging anything to do with browser clients outside of script
    running. It should be used in one of two ways - 

    1) As a helper to simplify logging - always true - all client based logs go through this.
    2) Used as a return response from a helper function to an endpoint or higher caller when needed.

    Example -
    ```
    status = ClientStatus()
    status.action = "create_profile"
    status.profile_uuid = pid
    status.profile_name = pname

    try:
        # ... do the thing ...
        status.current_status = ClientState.SUCCESS
        status.log_success("profile created", component="profiles")
    except Exception:
        status.current_status = ClientState.FAILURE
        status.log_exception("profile creation failed", extra="profiles")
    ```
    """

    def __init__(self) -> None:
        self.current_status: Optional[ClientState] = None
        self.headless_browser_type = Optional[HeadlessBrowserType] = None
        self.action: Optional[str] = None
        self.profile_uuid: Optional[str] = None
        self.profile_name: Optional[str] = None
        self.extra: Optional[Dict[str, Any]] = None

    # -------- core --------

    def wipe_self(self) -> None:
        """
        Wipes self.
        """
        self.current_status = None
        self.headless_browser_type = None
        self.action = None
        self.profile_uuid = None
        self.profile_name = None
        self.extra = None

        return

    def to_json(self) -> Dict[str, Any]:
        """
        Requires current_status, action to be set.
        We wipe before returning as this class is meant to be refreshed on a per 
        use basis.
        """
        if (
            self.current_status is None
            or self.headless_browser_type is None
            or self.action is None
        ):
            raise BrowserClientError(
                "ClientStatus.to_json requires current_status, action, profile_uuid, profile_name to be set"
            )

        payload: Dict[str, Any] = {
            "current_status": self.current_status.value,
            "headless_browser_type": self.headless_browser_type,
            "action": self.action,
            "profile_uuid": self.profile_uuid or None, 
            "profile_name": self.profile_name or None,
            "extra": self.extra or None,
        }

        return payload

    # -------- logging helpers --------

    def log_exception(self, message: str, **extra: Dict[str, Any]) -> None:
        """
        Emit an ERROR log with traceback (call inside except block).
        Equivalent to logger.error(..., exc_info=True). Your JsonFormatter
        will include exc_type, exc_message, and stack.  
        """
        log.exception(message, extra=self._create_response(extra))

    def log_failure(self, message: str, **extra: Dict[str, Any]) -> None:
        """
        Emit a structured ERROR log for non-exception failures (no traceback).
        If you want a stack, use log_exception() or pass exc_info=True yourself. 
        """
        log.error(message, extra=self._create_response(extra))

    def log_success(self, message: str, **extra: Dict[str, Any]) -> None:
        """
        Emit a structured INFO log for success.
        """
        log.info(message, extra=self._create_response(extra))
    
    def log_debug(self, message: str, **extra: Dict[str, Any]) -> None:
        """
        Emit a structured DEBUG log.
        """
        log.debug(message, extra=self._create_response(extra))


    def _create_response(self, extra: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Merge extra args into the final dict. We overwrite the current extra as this
        instance is to be refreshed on a per use basis.
        """
        if extra:
            # Filter past "extra" key due to kwargs
            self.extra = extra["extra"]
        ctx = self.to_json()
        return ctx
