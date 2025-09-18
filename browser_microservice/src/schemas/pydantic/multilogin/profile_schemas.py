from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from src.schemas.pydantic.proxy_utils import parse_proxy_to_mlx


BrowserType = Literal["mimic", "stealthfox"]
OSType = Literal["linux", "macos", "windows", "android"]
ProxyType = Literal["http", "socks5", "url"]


# -------- Helper Models --------
class BaseHelperModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

class MLXProxy(BaseHelperModel):
    """
    Proxy payload.
    """
    host: str
    type: ProxyType
    port: int = Field(ge=1, le=65535)
    username: str
    password: str
    save_traffic: bool

# -------- Create Profile --------

class MLXCreateProfileStorage(BaseHelperModel):
    """
    Storage block when creating a profile.
    """    
    is_local: bool = Field(default=True)
    save_service_worker: bool = Field(default=True)

class MLXCreateProfileHardConfig(BaseHelperModel):
    """
    The hardset multilogin config hardset in our config.py file.
    """
    browser_type: BrowserType
    os_type: OSType
    storage: MultiloginCreateProfileStorage

class MLXCreateProfileDynamicConfig(BaseHelperModel):
    """
    The multilogin create profile config which comes dyamically per endpoint
    """
    customer_name: str = Field(min_length=1)
    folder_id: str
    proxy: MLXProxy 

    @field_validator("proxy", mode="before")
    @classmethod
    def _coerce_proxy(cls, v):
        # Set default_save_traffic here if you want True by default
        return parse_proxy_to_mlx(v, default_save_traffic=False)

class MLXCreateBatchProfilesDynamicConfig(BaseHelperModel):
    """
    Batch creates profiles. For each profile to create we take in the dynamic config.
    """
    profiles_to_create: List[MLXCreateProfileDynamicConfig] = Field(min_length=1)

class MLXCreateProfileBody(MLXCreateProfileHardConfig, MLXCreateProfileDynamicConfig):
    """
    Combined configuration for creating a Multilogin profile.
    
    Extends hardcoded settings from MLXCreateProfileHardConfig and dynamic settings from MLXCreateProfileDynamicConfig.
    """
    pass


# -------- Generic IDs Body --------

class MLXIdsBody(BaseHelperModel):
    """
    Generic POST body used by endpoints that accept a list of profile IDs.
    This is used on the POST /profile/remove and  POST /profile/metas endpoints.
    """
    profile_uuids: List[UUID] = Field(min_length=1)


# -------- Generic IDs Body --------

class MLXGetFoldersInWorkspace(BaseModel):
    workspace_uuid: str = Field(min_length=1)
