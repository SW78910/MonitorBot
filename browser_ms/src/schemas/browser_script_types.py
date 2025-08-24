from enum import Enum
from error_handling.custom_errors.schema_validation_error import SchemaValidationError


class BrowserScriptTypes(Enum):
    """
    Script types you plan to implement in Puppeteer (not implemented here).
    """
    PROFILE_LOGIN_SAVER = "profile_login_saver"   # logs a profile into a site to save cookies
    LOGIN_WITH_PROFILE = "login_with_profile"     # spins up an existing profile and logs in

    @classmethod
    def from_str(cls, value: str) -> "BrowserScriptTypes":
        if not isinstance(value, str):
            raise SchemaValidationError(f"expected string, got {type(value).__name__}")
        normalized = value.strip().lower()
        for m in cls:
            if m.value == normalized:
                return m
        raise SchemaValidationError(f"Unknown BrowserScriptTypes value - {value}")
