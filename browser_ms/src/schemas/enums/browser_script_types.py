from enum import Enum
from typing import Any, Dict
from error_handling.logging.response_types.script_status import ScriptStatusResponse
from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from schemas.pydantic.script_schemas import VGGLoginBody, VGGCheckoutBody


class BrowserScriptTypes(Enum):
    """
    Script types you plan to implement in Puppeteer (not implemented here).
    """
    VGG_LOGIN = "VGG_LOGIN"  
    VGG_CHECKOUT = "VGG_CHECKOUT"   

    @classmethod
    def from_str(cls, value: str) -> "BrowserScriptTypes":
        if not isinstance(value, str):
            raise SchemaValidationError(f"expected string, got {type(value).__name__}")
        normalized = value.strip().lower()
        for m in cls:
            if m.value == normalized:
                return m
        raise SchemaValidationError(f"Unknown BrowserScriptTypes value - {value}")


class ScriptModelMapper:
    """
    Allows you to map between script types and input data.

    This class HOLDS:
      - `script_type`: a BrowserScriptTypes enum value
      - `data`: a DICT of fields that has ALREADY been validated against a Pydantic model elsewhere

    Simplicity rules:
      - Direct dict access (we assume prevalidation)
      - Minimal branching by script type
      - Shallow secret stripping for logs
    """

    def __init__(self, script_type: BrowserScriptTypes, data: Dict[str, Any]):
        self.script_type: BrowserScriptTypes = script_type
        self.data: Dict[str, Any] = data

    def str_script_type(self) -> str:
        """String form of the script type for logs/serialization."""
        return self.script_type.value

    def sanitized_input(self) -> Dict[str, Any]:
        """Shallow copy with obvious secrets removed (we assume prevalidated input)."""
        return {k: v for k, v in self.data.items() if k not in self.SENSITIVE_KEYS}

    def create_status_response(self) -> ScriptStatusResponse:
        """
        Build and return a fresh ScriptStatusResponse from held data.
        Assumes keys like 'profile_uuid', 'profile_name', 'email' exist due to prior validation.
        """
        status = ScriptStatusResponse()

        try: 
            status.script_type = self.to_str()
            status.profile_uuid = str(self.data["profile_uuid"])
            status.profile_name = self.data["profile_name"]
            status.email = self.data["email"]

            if self.script_type.value == "VGG_CHECKOUT":
                extra = {
                    "listing_info": self.data["listing_info"]
                    "last_four_digits": self.data["last_four_digits"]
                }
                status.extra = extra

        except Exception as e:
            raise SchemaValidationError(
                f"ScriptModelMapper error when parsing data into ScriptStatusResponse despite using prevalidated data - {e}"
            )

        return status
    
    def return_script_args(self) -> Dict[str, Any]:
        if self.script_type.value == "VGG_CHECKOUT":
            return {
                "profile_uuid": self.data["profile_uuid"],
                "listing_info": self.data["listing_info"],
                "last_four_digits": self.data["last_four_digits"],
                "email": self.data["email"],
                "password": self.data["password"]
            }
        else if self.script_type.value == "VGG_LOGIN":
            return {
                "profile_uuid": self.data["profile_uuid"],
                "email": self.data["email"],
                "password": self.data["password"]
            }

