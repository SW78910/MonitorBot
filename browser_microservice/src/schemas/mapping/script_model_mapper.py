from typing import Any, Dict
from src.error_handling.logging.response_types.script_status_response import ScriptStatusResponse
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.schemas.pydantic.script_schemas import KameleoKameleoVGGLoginBody, KameleoKameleoVGGCheckoutBody
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType


class ScriptModelMapper:
    """
    Allows you to map between script types and input data.

    This class HOLDS:
      - `script_type`: a BrowserScriptTypes enum value
      - `model`: a Pydantic instance (ALREADY validated elsewhere)
                 either KameleoVGGLoginBody or KameleoVGGCheckoutBody

    Simplicity rules:
      - Direct attribute access (we assume prevalidation)
      - Minimal branching by script type
      - Error handling mirrors the original pattern
    """

    def __init__(
        self, 
        script_type: BrowserScriptTypes, 
        headless_browser_type: HeadlessBrowserType, 
        model: KameleoVGGLoginBody | KameleoVGGCheckoutBody
    ):
        self.script_type: BrowserScriptTypes = script_type
        self.headless_browser_type: HeadlessBrowserType = headless_browser_type
        self.model: KameleoVGGLoginBody | KameleoVGGCheckoutBody = model

    def str_script_type(self) -> str:
        """String form of the script type for logs/serialization."""
        return self.script_type.value

    def create_status_response(self) -> ScriptStatusResponse:
        """
        Build and return a fresh ScriptStatusResponse from held data.
        Assumes keys like 'profile_uuid', 'profile_name', 'email' exist due to prior validation.
        """
        status = ScriptStatusResponse()

        try:
            m = self.model
            status.script_type = self.str_script_type()
            status.headless_browser_type = self.headless_browser_type
            status.script_uuid = str(m.script_uuid)
            status.profile_uuid = str(m.profile_uuid)
            status.email = m.email

            if self.script_type.value == "VGG_CHECKOUT" and isinstance(m, KameleoVGGCheckoutBody):
                # Omit cvv for safety reasons
                extra = {
                    "listing_info": {
                        "url": str(m.listing_info.url),
                        "listing_id": m.listing_info.listing_id,
                        "event_id": m.listing_info.event_id,
                        "min_price": m.listing_info.min_price,
                        "ticket_quantity": m.listing_info.ticket_quantity
                    },
                    "last_four_digits": m.last_four_digits,
                }
                status.extra = extra

        except Exception as e:
            raise SchemaValidationError(
                f"ScriptModelMapper error when parsing data into ScriptStatusResponse despite using prevalidated data - {e}"
            )

        return status

    def return_script_args(self) -> Dict[str, Any]:
        """
        This is how we return the script args from the input schemas. This is the only place we need to think about
        converting between the two.
        """
        if self.script_type.value == "KAMELEO_VGG_CHECKOUT" and self.headless_browser_type.value == "KAMELEO"
            m: KameleoVGGCheckoutBody = self.model  
            return {
                "script_uuid": str(m.script_uuid),
                "headless_browser_type": self.headless_browser_type.value
                "profile_uuid": str(m.profile_uuid),
                "last_four_digits": m.last_four_digits,
                "cvv": m.cvv,
                "email": m.email,
                "password": m.password.get_secret_value(),
                "url": str(m.listing_info.url),
                "listing_id": m.listing_info.listing_id,
                "event_id": m.listing_info.event_id,
                "min_price": m.listing_info.min_price,
                "ticket_quantity": m.listing_info.ticket_quantity
            }
        elif self.script_type.value == "KAMELEO_VGG_LOGIN" and self.headless_browser_type.value == "KAMELEO":
            m: KameleoVGGLoginBody = self.model  
            return {
                "script_uuid": str(m.script_uuid),
                "headless_browser_type": self.headless_browser_type.value,
                "profile_uuid": str(m.profile_uuid),
                "email": m.email,
                "password": m.password.get_secret_value(),
            }
        if self.script_type.value == "MULTILOGIN_VGG_CHECKOUT" and self.headless_browser_type.value == "MULTILOGIN"
            m: MultiloginVGGCheckoutBody = self.model  
            return {
                "script_uuid": str(m.script_uuid),
                "headless_browser_type": self.headless_browser_type.value
                "profile_uuid": str(m.profile_uuid),
                "last_four_digits": m.last_four_digits,
                "cvv": m.cvv,
                "email": m.email,
                "password": m.password.get_secret_value(),
                "url": str(m.listing_info.url),
                "listing_id": m.listing_info.listing_id,
                "event_id": m.listing_info.event_id,
                "min_price": m.listing_info.min_price,
                "ticket_quantity": m.listing_info.ticket_quantity
            }
        elif self.script_type.value == "MULTILOGIN_VGG_LOGIN" and self.headless_browser_type.value == "MULTILOGIN":
            m: MultiloginVGGLoginBody = self.model  
            return {
                "script_uuid": str(m.script_uuid),
                "headless_browser_type": self.headless_browser_type.value,
                "profile_uuid": str(m.profile_uuid),
                "email": m.email,
                "password": m.password.get_secret_value(),
            }
        else:
            raise SchemaValidationError(
                f"Unknown script type and headless browser type for return_script_args - {self.script_type} - {self.headless_browser_type}"
            )

