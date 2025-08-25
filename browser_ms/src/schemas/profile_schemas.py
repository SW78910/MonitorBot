from __future__ import annotations
from typing import Optional, Literal, List, Dict, Any
from pydantic import BaseModel, Field, field_validator, EmailStr, model_validate
from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from schemas.utils import validate_proxy_format


class CreateProfileBody(BaseModel):
    """
    Exhaustive profile-creation payload, mapped to Kameleo CreateProfileRequest.
    """
    customer_name: str = Field(min_length=1)
    profile_email: EmailStr
    proxy: ProxyChoice = Field(description="Proxy as connection string or {value, extra} dictionary.")
    fingerprint: Optional[FingerprintSearch] = Field(default=None)

    @field_validator("proxy", mode="before")
    @classmethod
    def validate_proxy(cls, v):
        return parse_proxy_to_choice(v)

class CreateBatchBody(BaseModel):
    profiles: List[CreateProfileBody] = Field()

