from enum import Enum
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError


class HeadlessBrowserType(Enum):
    """
    Possible states of ScriptStatusResponse.
    """
    KAMELEO = "KAMELEO"
    MULTILOGIN = "MULTILOGIN"

    @classmethod
    def from_str(cls, value: str) -> "HeadlessBrowserType":
        if not isinstance(value, str):
            raise SchemaValidationError(f"HeadlessBrowserType expects str, got {type(value).__name__}")
        normalized = value.strip().upper()
        for member in cls:
            if member.value == normalized:
                return member
        raise SchemaValidationError(f"Unknown HeadlessBrowserType value - {value}")
