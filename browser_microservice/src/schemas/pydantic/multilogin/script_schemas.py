import uuid
from pydantic import BaseModel, Field, EmailStr, SecretStr
from src.schemas.pydantic.script_schemas import ListingInfo
from typing import Optional


class _Common(BaseModel):
    script_uuid: uuid.UUID
    folder_id: uuid.UUID
    profile_uuid: uuid.UUID
    email: EmailStr
    password: SecretStr
    retries: int = Field(default=0, ge=0)


class MLXVGGLoginBody(_Common):
    """Inputs for MULTILOGIN_VGG_LOGIN."""
    pass


class MLXVGGCheckoutBody(_Common):
    """Inputs for MULTILOGIN_VGG_CHECKOUT."""
    profile_name: Optional[str] = None
    last_four_digits: str = Field(min_length=4, max_length=4)
    cvv: str = Field(min_length=3, max_length=3)
    listing_info: ListingInfo
