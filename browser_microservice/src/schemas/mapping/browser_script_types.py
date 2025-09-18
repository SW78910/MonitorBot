from enum import Enum
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError


class BrowserScriptTypes(Enum):
    """
    Script types supported by headless providers.
    """
    KAMELEO_VGG_LOGIN = "KAMELEO_VGG_LOGIN"
    KAMELEO_VGG_CHECKOUT = "KAMELEO_VGG_CHECKOUT"
    MULTILOGIN_VGG_LOGIN = "MULTILOGIN_VGG_LOGIN"
    MULTILOGIN_VGG_CHECKOUT = "MULTILOGIN_VGG_CHECKOUT"

    @classmethod
    def from_str(cls, value: str) -> "BrowserScriptTypes":
        if not isinstance(value, str):
            raise SchemaValidationError(f"expected string, got {type(value).__name__}")
        normalized = value.strip().upper()
        for m in cls:
            if m.value == normalized:
                return m
        raise SchemaValidationError(f"Unknown BrowserScriptTypes value - {value}")
