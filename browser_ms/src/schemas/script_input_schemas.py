from __future__ import annotations
import re
from typing import Optional
from pydantic import BaseModel, Field, EmailStr, HttpUrl, SecretStr, field_validator
from schemas.utils import validate_proxy_format
from error_handling.custom_errors.schema_validation_error import SchemaValidationError

class ListingInfo(BaseModel):
    url: HttpUrl
    listing_id: str
    event_id: str
    category_id: str
    min_price: int = Field(ge=0)
    ticket_quantity: int = Field(ge=1)

    @field_validator("listing_id", "event_id", "category_id")
    @classmethod
    def _numeric(cls, v: str) -> str:
        if not re.fullmatch(r"\d+", v):
            raise SchemaValidationError("must be numeric string")
        return v

class ScriptCommon(BaseModel):
    profile_id: Optional[str] = None
    profile_tag: Optional[str] = None
    email: EmailStr
    password: SecretStr
    proxy_override: Optional[str] = Field(default=None, description="Optional proxy override for run")
    retries: int = Field(default=0, ge=0)

    @field_validator("proxy_override")
    @classmethod
    def _validate_proxy(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        validate_proxy_format(v)
        return v

class VGGLoginBody(ScriptCommon):
    """Inputs for VGG_LOGIN. Either profile_id or profile_tag is required (validated server-side)."""
    pass

class VGGCheckoutBody(ScriptCommon):
    """Inputs for VGG_CHECKOUT, including card last-4 and listing info."""
    last_four_digits: str = Field(min_length=4, max_length=4)
    listing_info: ListingInfo
