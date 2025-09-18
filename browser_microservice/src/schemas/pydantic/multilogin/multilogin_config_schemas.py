from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


BrowserType = Literal["mimic", "stealthfox"]
OSType = Literal["linux", "macos", "windows", "android"]
ProxyType = Literal["http", "socks5", "url"]


# -------- Helper Models --------
class BaseHelperModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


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

class MLXCreateProfileDynamicConfig(BaseHelperModel):
    """
    The multilogin create profile config which comes dyamically per endpoint
    """
    name: str = Field(min_length=1)
    folder_id: str
    proxy: MLXProxy 


# -------- Generic IDs Body --------

class MLXIdsBody(BaseHelperModel):
    """
    Generic POST body used by endpoints that accept a list of profile IDs.
    This is used on the POST /profile/remove and  POST /profile/metas endpoints.
    """
    ids: List[UUID] = Field(min_length=1)


