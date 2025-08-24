from __future__ import annotations
from typing import Optional, Literal, List, Dict, Any
from pydantic import BaseModel, Field, field_validator
from error_handling.custom_errors.schema_validation_error import SchemaValidationError

# ---------- Fingerprint search filters ----------

class FingerprintSearch(BaseModel):
    """
    Filters passed to Kameleo fingerprint search.
    See: client.fingerprint.search_fingerprints(device_type, browser_product, browser_version?, language?)
    """
    device_type: Literal["desktop", "mobile"] = "desktop"
    os_family: Optional[Literal["windows", "macos", "linux", "android", "ios"]] = None
    browser_product: Literal["chrome", "edge", "firefox", "safari"] = "chrome"
    browser_version: Optional[str] = Field(
        default=">134",
        description="Version selector like '134', '>134' etc."
    )
    language: Optional[str] = Field(default="en-gb", description="IETF tag, e.g. 'en-gb'")

# ---------- Spoofing & browser options ----------

class WebRtcOptions(BaseModel):
    mode: Literal["automatic", "manual", "block", "off"] = "automatic"
    public_ip: Optional[str] = None

class TimezoneOptions(BaseModel):
    mode: Literal["automatic", "manual", "off"] = "automatic"
    tz_iana: Optional[str] = Field(default=None, description="e.g. Europe/London")

class GeolocationOptions(BaseModel):
    mode: Literal["automatic", "manual", "block", "off"] = "automatic"
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class WebglMetaOptions(BaseModel):
    mode: Literal["automatic", "manual", "off"] = "automatic"
    vendor: Optional[str] = None
    renderer: Optional[str] = None

class ScreenOptions(BaseModel):
    mode: Literal["automatic", "manual", "off"] = "automatic"
    width: Optional[int] = None
    height: Optional[int] = None

class CreateProfileBody(BaseModel):
    """
    Exhaustive profile-creation payload, mapped to Kameleo CreateProfileRequest.
    """
    tag: str = Field(..., min_length=1, description="Application tag used in the profile name.")
    name_hint: Optional[str] = Field(default=None, description="Optional readable name prefix.")
    start_page: Optional[str] = Field(default=None, description="e.g. https://example.com or about:blank")
    language: Optional[str] = "en-gb"
    extensions: Optional[List[str]] = Field(default=None, description="Paths to .crx/.xpi")
    fonts: Optional[Literal["enabled", "disabled"]] = "enabled"  # per API breaking change
    proxy: Optional[str] = Field(default=None, description="Any supported proxy string; validated.")
    fingerprint: FingerprintSearch = Field(default_factory=FingerprintSearch)

    # Spoofing switches (optional; good defaults if omitted)
    webrtc: Optional[WebRtcOptions] = Field(default_factory=WebRtcOptions)
    timezone: Optional[TimezoneOptions] = Field(default_factory=TimezoneOptions)
    geolocation: Optional[GeolocationOptions] = Field(default_factory=GeolocationOptions)
    webgl: Optional[Literal["noise", "block", "off"]] = "off"
    webgl_meta: Optional[WebglMetaOptions] = Field(default_factory=WebglMetaOptions)
    screen: Optional[ScreenOptions] = Field(default_factory=ScreenOptions)

    @field_validator("proxy")
    @classmethod
    def _validate_proxy(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        from schemas.utils import validate_proxy_format
        validate_proxy_format(v)
        return v

class CreateBatchBody(BaseModel):
    count: int = Field(..., ge=1, le=200)
    profile: CreateProfileBody
