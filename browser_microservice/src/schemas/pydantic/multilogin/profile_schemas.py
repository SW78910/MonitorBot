import uuid
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator


class MLXCreateProfileSchema(BaseModel):
    """
    Minimal, scalable profile creation schema. Keeps core fields strict and
    allows pass-through `parameters` for future expansion.
    """
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    folder_id: uuid.UUID
    browser_type: str = Field(pattern="^(mimic|stealthfox)$")
    os_type: str = Field(pattern="^(windows|macos|linux)$")
    core_version: Optional[int] = Field(default=None, ge=1)
    parameters: Dict[str, Any] = Field(default_factory=dict)


class MLXDeleteProfileSchema(BaseModel):
    profile_id: uuid.UUID


class MLXStartProfileSchema(BaseModel):
    folder_id: uuid.UUID
    profile_id: uuid.UUID
    headless: bool = False


class MLXStopProfileSchema(BaseModel):
    profile_id: uuid.UUID
