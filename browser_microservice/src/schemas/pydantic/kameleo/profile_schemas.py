from typing import Optional, Literal, List, Dict, Any
import uuid
from pydantic import BaseModel, Field, field_validator, EmailStr, model_validator
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.schemas.pydantic.proxy_utils import parse_proxy_to_choice
from pathlib import Path
from kameleo.local_api_client.models import ProxyChoice


class KameleoKameleoCreateProfileSchema(BaseModel):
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

class KameleoCreateBatchProfilesSchema(BaseModel):
    """
    The schema to create batch profiles.
    """
    profiles_to_create: List[KameleoCreateProfileSchema] = Field(min_length=1)

class KameleoDeleteBatchProfilesSchema(BaseModel):
    """
    The schema to delete a batch of profiles.
    """
    profiles_to_delete: List[uuid.UUID] = Field(min_length=1)

class KameleoUpdateProfileProxySchema(BaseModel):
    """
    The schema to update the proxy on a profile.
    """
    profile_uuid: uuid.UUID
    new_proxy: ProxyChoice

    @field_validator("new_proxy", mode="before")
    @classmethod
    def validate_proxy(cls, v):
        return parse_proxy_to_choice(v)

class KameleoUpdateBatchProxiesSchema(BaseModel):
    """
    The schema to udpate many proxies at once.
    """
    updates: List[UpdateProfileProxySchema] = Field(min_length=1)


class MLXProfileSearch(BaseModel):
    """
    Typed params for the 'Search Profiles' endpoint.
    We hard-code these in the client for a 'get all' sweep, but this schema
    is handy for future filtering or validation.
    """
    is_removed: bool = False
    storage_type: Literal["all", "cloud", "local"] = "all"
    search_text: str = ""                
    limit: int = 100                        
    offset: int = 0                           
    order_by: Literal["name", "created_at", "updated_at", "started_at", "removed_at"] = "name"
    sort: Literal["asc", "desc"] = "asc"
    folder_id: Optional[str] = None
    tags: Optional[List[str]] = None

