from __future__ import annotations
from pydantic import BaseModel, Field, ConfigDict, field_validator
from kameleo.local_api_client.models import (
    CanvasSpoofingType,
    WebglSpoofingType,
    WebglMetaSpoofingType,
    GeolocationSpoofingType,
    TimezoneSpoofingType,
    WebRtcSpoofingType,
    ScreenSpoofingType,
    FontSpoofingType,
    AudioSpoofingType,
    DeviceMemorySpoofingType,
    HardwareConcurrencySpoofingType,
    ProfileStorageLocation,
)
from typing import Optional, Type, Any, Dict, List, Literal
from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from kameleo.local_api_client.models.fingerprint import DeviceType, BrowserProduct 
from kameleo.local_api_client.models.os import OsFamily 


# -------- Spoofing Config -------- 

class SpoofingConfig(BaseModel):
    """
    Pydantic façade around Kameleo's spoofing enums.

    Accepts your camelCase dict (e.g., webglMeta, webRtc, deviceMemory, hardwareConcurrency)
    and validates/coerces to the official Kameleo enum types. Use `model_validate(...)`
    with a dict shaped like your original SPOOFING_DICT.

    Example:
        cfg = SpoofingConfig.model_validate({
            "canvas": "intelligent",
            "webgl": "noise",
            "webglMeta": "automatic",
            "geolocation": "automatic",
            "timezone": "automatic",
            "webRtc": "automatic",
            "screen": "automatic",
            "fonts": "automatic",
            "audio": "automatic",
            "storage": "local",
            "deviceMemory": "automatic",
            "hardwareConcurrency": "automatic",
        })
    """
    model_config = ConfigDict(populate_by_name=True, extra="forbid")
    canvas: CanvasSpoofingType = Field(default=CanvasSpoofingType.INTELLIGENT)
    webgl: WebglSpoofingType = Field(default=WebglSpoofingType.NOISE)
    webgl_meta: WebglMetaSpoofingType = Field(default=WebglMetaSpoofingType.AUTOMATIC, alias="webglMeta")
    geolocation: GeolocationSpoofingType = Field(default=GeolocationSpoofingType.AUTOMATIC)
    timezone: TimezoneSpoofingType = Field(default=TimezoneSpoofingType.AUTOMATIC)
    web_rtc: WebRtcSpoofingType = Field(default=WebRtcSpoofingType.AUTOMATIC, alias="webRtc")
    screen: ScreenSpoofingType = Field(default=ScreenSpoofingType.AUTOMATIC)
    fonts: FontSpoofingType = Field(default=FontSpoofingType.AUTOMATIC)
    audio: AudioSpoofingType = Field(default=AudioSpoofingType.AUTOMATIC)

    # Profile storage location (local/cloud)
    storage: ProfileStorageLocation = Field(default=ProfileStorageLocation.LOCAL)

    # Hardware-related
    device_memory: DeviceMemorySpoofingType = Field(default=DeviceMemorySpoofingType.AUTOMATIC, alias="deviceMemory")
    hardware_concurrency: HardwareConcurrencySpoofingType = Field(
        default=HardwareConcurrencySpoofingType.AUTOMATIC, alias="hardwareConcurrency"
    )

# -------- Fingerprint Config --------

Device = Literal["desktop", "mobile"]
OS = Literal["windows", "macos", "linux", "android", "ios"]
Browser = Literal["chrome", "edge", "firefox", "safari"]

class FingerprintConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")  # optional, to block unknown keys
    device_type: List[Device] = Field(default_factory=list)
    os_family: List[OS] = Field(default_factory=list)
    browser_product: List[Browser] = Field(default_factory=list)
