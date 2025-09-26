import unittest
from pydantic import ValidationError

from src.schemas.pydantic.kameleo.kameleo_config_schemas import SpoofingConfig, FingerprintConfig  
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


class TestSpoofingConfig(unittest.TestCase):
    def test_defaults(self):
        cfg = SpoofingConfig()
        self.assertEqual(cfg.canvas, CanvasSpoofingType.INTELLIGENT)
        self.assertEqual(cfg.webgl, WebglSpoofingType.NOISE)
        self.assertEqual(cfg.webgl_meta, WebglMetaSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.geolocation, GeolocationSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.timezone, TimezoneSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.web_rtc, WebRtcSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.screen, ScreenSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.fonts, FontSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.audio, AudioSpoofingType.NOISE)
        self.assertEqual(cfg.storage, ProfileStorageLocation.LOCAL)
        self.assertEqual(cfg.device_memory, DeviceMemorySpoofingType.AUTOMATIC)
        self.assertEqual(cfg.hardware_concurrency, HardwareConcurrencySpoofingType.AUTOMATIC)

    def test_alias_inputs_are_parsed(self):
        data = {
            "canvas": "intelligent",
            "webgl": "noise",
            "webglMeta": "automatic",
            "geolocation": "automatic",
            "timezone": "automatic",
            "webRtc": "automatic",
            "screen": "automatic",
            "fonts": "automatic",
            "audio": "noise",
            "storage": "local",
            "deviceMemory": "automatic",
            "hardwareConcurrency": "automatic",
        }
        cfg = SpoofingConfig.model_validate(data)
        self.assertEqual(cfg.canvas, CanvasSpoofingType.INTELLIGENT)
        self.assertEqual(cfg.webgl, WebglSpoofingType.NOISE)
        self.assertEqual(cfg.webgl_meta, WebglMetaSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.geolocation, GeolocationSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.timezone, TimezoneSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.web_rtc, WebRtcSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.screen, ScreenSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.fonts, FontSpoofingType.AUTOMATIC)
        self.assertEqual(cfg.audio, AudioSpoofingType.NOISE)
        self.assertEqual(cfg.storage, ProfileStorageLocation.LOCAL)
        self.assertEqual(cfg.device_memory, DeviceMemorySpoofingType.AUTOMATIC)
        self.assertEqual(cfg.hardware_concurrency, HardwareConcurrencySpoofingType.AUTOMATIC)

    def test_extra_forbidden(self):
        with self.assertRaises(ValidationError):
            SpoofingConfig.model_validate({"unknownKey": "value"})


class TestFingerprintConfig(unittest.TestCase):
    def test_defaults(self):
        fp = FingerprintConfig()
        self.assertEqual(fp.device_type, [])
        self.assertEqual(fp.os_family, [])
        self.assertEqual(fp.browser_product, [])

    def test_accepts_valid_lists(self):
        fp = FingerprintConfig.model_validate({
            "device_type": ["desktop", "mobile"],
            "os_family": ["windows", "linux", "android"],
            "browser_product": ["chrome", "firefox"],
        })
        self.assertEqual(fp.device_type, ["desktop", "mobile"])
        self.assertEqual(fp.os_family, ["windows", "linux", "android"])
        self.assertEqual(fp.browser_product, ["chrome", "firefox"])

    def test_rejects_invalid_literal(self):
        with self.assertRaises(ValidationError):
            FingerprintConfig.model_validate({"browser_product": ["opera"]})

    def test_extra_forbidden(self):
        with self.assertRaises(ValidationError):
            FingerprintConfig.model_validate({"device_type": [], "extra": True})


if __name__ == "__main__":
    unittest.main()
