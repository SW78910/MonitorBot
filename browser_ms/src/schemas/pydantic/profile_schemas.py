from typing import Optional, Literal, List, Dict, Any
from pydantic import BaseModel, Field, field_validator, EmailStr, model_validate, uuid
from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from schemas.utils import validate_proxy_format
from pathlib import Path


class CreateProfileSchema(BaseModel):
    """
    Exhaustive profile-creation payload, mapped to Kameleo CreateProfileRequest.
    export_path_dir is the directory to export these profiles too.
    """
    customer_name: str = Field(min_length=1)
    profile_email: EmailStr 
    proxy: ProxyChoice 
    export_path_dir: Path 

    @field_validator("proxy", mode="before")
    @classmethod
    def validate_proxy(cls, v):
        return parse_proxy_to_choice(v)

class CreateBatchProfilesSchema(BaseModel):
    """
    The schema to create batch profiles.
    """
    profiles_to_create: List[CreateProfile] = Field(min_length=1)

class DeleteBatchProfilesSchema(BaseModel):
    """
    The schema to delete a batch of profiles.
    """
    profiles_to_delete: List[uuid.UUID] = Field(min_length=1)

class UpdateProfileProxySchema(BaseModel):
    """
    The schema to update the proxy on a profile.
    """
    profile_uuid: uuid.UUID
    new_proxy: ProxyChoice

    @field_validator("new_proxy", mode="before")
    @classmethod
    def validate_proxy(cls, v):
        return parse_proxy_to_choice(v)

class UpdateBatchProxiesSchema(BaseModel):
    """
    The schema to udpate many proxies at once.
    """
    updates: List[UpdateProfileProxySchema] = Field(min_length=1)
