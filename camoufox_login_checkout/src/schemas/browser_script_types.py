from enum import Enum
from error_handling.custom_errors.schema_validation_error import SchemaValidationError


class BrowserScriptTypes(Enum):
    """
    These are the different script types the Camoufox browser can run.
    """
    GUEST_CHECKOUT = "guest_checkout"

    @classmethod
    def from_str(cls, value: str) -> "BrowserScriptTypes":
        """
        Convert a string to a BrowserScriptTypes enum member.
        """
        if not isinstance(value, str):
            raise SchemaValidationError(f"When creating BrowserScriptTypes enum expected string, got {type(value).__name__}")

        normalized = value.strip().lower()
        for member in cls:
            if member.value == normalized:
                return member

        raise SchemaValidationError(f"Unknown BrowserScriptTypes value - {value}")
