from enum import Enum
from typing import Dict, Any, Optional
from uuid import UUID

from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.config import LOG_LEVEL

log = setup_logger("browser.script_status_response", LOG_LEVEL)


class ScriptStatus(Enum):
    """
    Possible states of ScriptStatusResponse.
    """
    PENDING = "pending"
    FAILURE = "failure"
    SUCCESS = "success"

    @classmethod
    def from_str(cls, value: str) -> "ScriptStatus":
        if not isinstance(value, str):
            raise ValueError(f"ScriptStatus expects str, got {type(value).__name__}")
        normalized = value.strip().lower()
        for member in cls:
            if member.value == normalized:
                return member
        raise ValueError(f"Unknown ScriptStatus value - {value}")


class ScriptStatusResponse:
    """
    Standardized, exhaustive log context for any browser/script task run.
    Use in two ways:

    1) As a helper to simplify logging — all script-run logs go through this.
    2) As a return value to callers (endpoints, workers) when you want a structured status.

    Extra will contain both info about the script - such as listing info. Or it will
    contain fingerprint/proxy info.
    """

    def __init__(self) -> None:
        self.current_status: Optional[ScriptStatus] = None
        self.script_type: Optional[HeadlessBrowserType] = None
        self.headless_browser_type: Optional[str] = None
        self.script_uuid: Optional[str] = None
        self.retry_number: Optional[int] = None
        self.profile_uuid: Optional[str] = None
        self.profile_name: Optional[str] = None
        self.email: Optional[str] = None
        self.extra: Optional[Dict[str, Any]] = None

    # -------- core --------

    def wipe_self(self) -> None:
        """
        Wipes self. Intended to be reused per operation.
        """
        self.current_status = None
        self.script_type = None
        self.headless_browser_type = None
        self.script_uuid = None
        self.retry_number = None
        self.profile_uuid = None
        self.profile_name = None
        self.email = None
        self.extra = None

    def to_json(self) -> Dict[str, Any]:
        """
        Requires main fields to be set.
        """
        if (
            self.current_status is None
            or self.script_type is None
            or self.headless_browser_type is None
            or self.script_uuid is None
            # or self.retry_number is None
            or self.profile_uuid is None
            or self.email is None
        ):
            raise BrowserScriptError(
                "ScriptStatusResponse.to_json requires required fields to be set"
            )

        payload: Dict[str, Any] = {
            "current_status": self.current_status.value,
            "script_type": self.script_type,
            "headless_browser_type": self.headless_browser_type.value,
            "script_uuid": self.script_uuid,
            "retry_number": self.retry_number,
            "profile_uuid": self.profile_uuid,
            "email": self.email,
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

    # -------- internals --------

    def _create_response(self, extra: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Merge extra args into the final dict. We overwrite the current extra as this
        instance is to be refreshed on a per use basis.
        """
        if extra:
            self.extra = extra
        ctx = self.to_json()
        return ctx
