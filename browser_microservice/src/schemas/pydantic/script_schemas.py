import re
from typing import Optional
import uuid
from pydantic import BaseModel, Field, EmailStr, HttpUrl, SecretStr, field_validator
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError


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
    profile_uuid: uuid.UUID
    profile_name: str
    email: EmailStr
    password: SecretStr
    retries: int = Field(default=0, ge=0)

class VGGLoginBody(ScriptCommon):
    """Inputs for VGG_LOGIN. Either profile_id or profile_tag is required (validated server-side)."""
    pass

class VGGCheckoutBody(ScriptCommon):
    """Inputs for VGG_CHECKOUT, including card last-4, cvv and listing info."""
    last_four_digits: str = Field(min_length=4, max_length=4)
    cvv: str = Field(min_length=3, max_length=3)
    listing_info: ListingInfo

    @field_validator("cvv")
    @classmethod
    def _validate_cvv(cls, v: str) -> str:
        if not re.fullmatch(r"\d{3}", v):
            raise SchemaValidationError("must be exactly 3 digits (0-9)")
        return v