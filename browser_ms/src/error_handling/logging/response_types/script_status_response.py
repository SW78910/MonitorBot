from enum import Enum
from typing import Dict, Any, Optional
from schemas.browser_script_types import BrowserScriptTypes


class TaskStatus(Enum):
    PENDING = "pending"
    FAILURE = "failure"
    SUCCESS = "success"

    @classmethod
    def from_str(cls, value: str) -> "TaskStatus":
        if not isinstance(value, str):
            raise ValueError(f"TaskStatus expects str, got {type(value).__name__}")
        normalized = value.strip().lower()
        for member in cls:
            if member.value == normalized:
                return member
        raise ValueError(f"Unknown TaskStatus value - {value}")


class BrowserTaskStatus:
    """
    Standardized, exhaustive log context for any browser/script task run.
    Use `.to_json()` to attach `extra=...` to every log line.
    """
    def __init__(
        self,
        current_status: TaskStatus,
        script_type: BrowserScriptTypes,
        retry_number: int,
        task_number: int,
        profile_id: Optional[str] = None,
        profile_tag: Optional[str] = None,
        proxy: Optional[str] = None,
        email: Optional[str] = None,
        url: Optional[str] = None,
        ticket_quantity: Optional[int] = None,
        last_four_digits: Optional[str] = None,
        listing_info: Optional[Dict[str, Any]] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.current_status = current_status
        self.script_type = script_type
        self.retry_number = retry_number
        self.task_number = task_number
        self.profile_id = profile_id
        self.profile_tag = profile_tag
        self.proxy = proxy
        self.email = email
        self.url = url
        self.ticket_quantity = ticket_quantity
        self.last_four_digits = last_four_digits
        self.listing_info = listing_info or {}
        self.extra = extra or {}

    def to_json(self) -> Dict[str, Any]:
        payload = {
            "status": self.current_status.value,
            "script_type": self.script_type.value,
            "retry_number": self.retry_number,
            "task_number": self.task_number,
            "profile_id": self.profile_id,
            "profile_tag": self.profile_tag,
            "proxy": self.proxy,
            "task_email": self.email,
            "url": self.url,
            "ticket_quantity": self.ticket_quantity,
            "last_four_digits": self.last_four_digits,
            "listing_info": self.listing_info or None,
        }
        payload.update({k: v for k, v in self.extra.items() if v is not None})
        return payload
