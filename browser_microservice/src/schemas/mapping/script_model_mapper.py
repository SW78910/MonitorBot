from typing import Any, Dict
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.error_handling.logging.response_types.script_status_response import ScriptStatusResponse
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.schemas.pydantic.script_schemas import (
    KameleoVGGLoginBody,
    KameleoVGGCheckoutBody,
)
from src.schemas.pydantic.multilogin.script_schemas import (
    MLXVGGLoginBody,
    MLXVGGCheckoutBody,
)


class ScriptModelMapper:
    """
    Maps between script types and validated Pydantic inputs, and can produce:
      - a ScriptStatusResponse with common context
      - the argument dict needed by the Playwright runner

    For Multilogin VGG scripts, `folder_id` is required to launch profiles.
    """

    def __init__(
        self,
        script_type: BrowserScriptTypes,
        headless_browser_type: HeadlessBrowserType,
        model: KameleoVGGLoginBody | KameleoVGGCheckoutBody | MLXVGGLoginBody | MLXVGGCheckoutBody,
    ):
        self.script_type = script_type
        self.headless_browser_type = headless_browser_type
        self.model = model

    def create_status_response(self) -> ScriptStatusResponse:
        status = ScriptStatusResponse()
        try:
            m = self.model
            status.script_type = self.script_type.value
            status.headless_browser_type = self.headless_browser_type
            status.script_uuid = str(m.script_uuid)
            status.profile_uuid = str(m.profile_uuid)
            status.email = m.email

            if isinstance(m, (KameleoVGGCheckoutBody, MLXVGGCheckoutBody)):
                status.extra = {
                    "listing_info": {
                        "url": str(m.listing_info.url),
                        "listing_id": m.listing_info.listing_id,
                        "event_id": m.listing_info.event_id,
                        "min_price": m.listing_info.min_price,
                        "ticket_quantity": m.listing_info.ticket_quantity,
                    },
                    "last_four_digits": m.last_four_digits,
                }

        except Exception as e:
            raise SchemaValidationError(
                f"ScriptModelMapper error when parsing data into ScriptStatusResponse - {e}"
            )
        return status

    # def folder_id_required_for_mlx(self) -> str:
    #     """
    #     Returns folder_id for MLX scripts; raises otherwise.
    #     """
    #     if isinstance(self.model, (MLXVGGLoginBody, MLXVGGCheckoutBody)):
    #         return str(self.model.folder_id)
    #     raise SchemaValidationError("folder_id is only available on Multilogin script bodies")

    def return_script_args(self) -> Dict[str, Any]:
        """
        Return args for the concrete Playwright script.
        """
        m = self.model

        if self.script_type == BrowserScriptTypes.KAMELEO_VGG_CHECKOUT and isinstance(m, KameleoVGGCheckoutBody):
            return {
                "script_uuid": str(m.script_uuid),
                "headless_browser_type": self.headless_browser_type.value,
                "profile_uuid": str(m.profile_uuid),
                "last_four_digits": m.last_four_digits,
                "cvv": m.cvv,
                "email": m.email,
                "password": m.password.get_secret_value(),
                "url": str(m.listing_info.url),
                "listing_id": m.listing_info.listing_id,
                "event_id": m.listing_info.event_id,
                "min_price": m.listing_info.min_price,
                "ticket_quantity": m.listing_info.ticket_quantity,
            }

        if self.script_type == BrowserScriptTypes.KAMELEO_VGG_LOGIN and isinstance(m, KameleoVGGLoginBody):
            return {
                "script_uuid": str(m.script_uuid),
                "headless_browser_type": self.headless_browser_type.value,
                "profile_uuid": str(m.profile_uuid),
                "email": m.email,
                "password": m.password.get_secret_value(),
            }

        if self.script_type == BrowserScriptTypes.MULTILOGIN_VGG_CHECKOUT and isinstance(m, MLXVGGCheckoutBody):
            return {
                "script_uuid": str(m.script_uuid),
                "headless_browser_type": self.headless_browser_type.value,
                "profile_uuid": str(m.profile_uuid),
                "last_four_digits": m.last_four_digits,
                "cvv": m.cvv,
                "email": m.email,
                "password": m.password.get_secret_value(),
                "url": str(m.listing_info.url),
                "listing_id": m.listing_info.listing_id,
                "event_id": m.listing_info.event_id,
                "min_price": m.listing_info.min_price,
                "ticket_quantity": m.listing_info.ticket_quantity,
            }

        if self.script_type == BrowserScriptTypes.MULTILOGIN_VGG_LOGIN and isinstance(m, MLXVGGLoginBody):
            return {
                "script_uuid": str(m.script_uuid),
                "headless_browser_type": self.headless_browser_type.value,
                "profile_uuid": str(m.profile_uuid),
                "email": m.email,
                "password": m.password.get_secret_value(),
            }

        raise SchemaValidationError(
            f"Unknown script type/model combination - {self.script_type} - {type(self.model).__name__}"
        )
