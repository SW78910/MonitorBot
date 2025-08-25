import unittest
from pydantic import ValidationError
from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from schemas.profile_create_schema import (
    FingerprintSearch,
    WebRtcOptions,
    TimezoneOptions,
    GeolocationOptions,
    WebglMetaOptions,
    ScreenOptions,
    CreateProfileBody,
    CreateBatchBody,
)


class TestFingerprintSearch(unittest.TestCase):
    def test_defaults(self):
        fp = FingerprintSearch()
        self.assertEqual(fp.device_type, "desktop")
        self.assertIsNone(fp.os_family)
        self.assertEqual(fp.browser_product, "chrome")
        self.assertEqual(fp.browser_version, ">134")
        self.assertEqual(fp.language, "en-gb")

    def test_valid_overrides(self):
        fp = FingerprintSearch(
            device_type="mobile",
            os_family="macos",
            browser_product="firefox",
            browser_version="134",
            language="en-us",
        )
        self.assertEqual(fp.device_type, "mobile")
        self.assertEqual(fp.os_family, "macos")
        self.assertEqual(fp.browser_product, "firefox")
        self.assertEqual(fp.browser_version, "134")
        self.assertEqual(fp.language, "en-us")

    def test_invalid_device_type(self):
        with self.assertRaises(ValidationError):
            FingerprintSearch(device_type="tablet")  # not in Literal

    def test_invalid_browser_product(self):
        with self.assertRaises(ValidationError):
            FingerprintSearch(browser_product="opera")  # not in Literal

    def test_invalid_os_family(self):
        with self.assertRaises(ValidationError):
            FingerprintSearch(os_family="solaris")  # not in Literal


class TestSpoofingOptionModels(unittest.TestCase):
    def test_webrtc_defaults_and_manual(self):
        d = WebRtcOptions()
        self.assertEqual(d.mode, "automatic")
        self.assertIsNone(d.public_ip)

        m = WebRtcOptions(mode="manual", public_ip="1.2.3.4")
        self.assertEqual(m.mode, "manual")
        self.assertEqual(m.public_ip, "1.2.3.4")

        with self.assertRaises(ValidationError):
            WebRtcOptions(mode="invalid")

    def test_timezone_options(self):
        d = TimezoneOptions()
        self.assertEqual(d.mode, "automatic")
        self.assertIsNone(d.tz_iana)

        m = TimezoneOptions(mode="manual", tz_iana="Europe/London")
        self.assertEqual(m.mode, "manual")
        self.assertEqual(m.tz_iana, "Europe/London")

        with self.assertRaises(ValidationError):
            TimezoneOptions(mode="block")  # not allowed by Literal

    def test_geolocation_options(self):
        d = GeolocationOptions()
        self.assertEqual(d.mode, "automatic")
        self.assertIsNone(d.latitude)
        self.assertIsNone(d.longitude)

        m = GeolocationOptions(mode="manual", latitude=51.5074, longitude=-0.1278)
        self.assertEqual(m.mode, "manual")
        self.assertAlmostEqual(m.latitude, 51.5074)
        self.assertAlmostEqual(m.longitude, -0.1278)

        with self.assertRaises(ValidationError):
            GeolocationOptions(mode="weird")  # invalid literal

    def test_webgl_meta_options(self):
        d = WebglMetaOptions()
        self.assertEqual(d.mode, "automatic")
        self.assertIsNone(d.vendor)
        self.assertIsNone(d.renderer)

        m = WebglMetaOptions(mode="manual", vendor="NVIDIA", renderer="ANGLE")
        self.assertEqual(m.mode, "manual")
        self.assertEqual(m.vendor, "NVIDIA")
        self.assertEqual(m.renderer, "ANGLE")

        with self.assertRaises(ValidationError):
            WebglMetaOptions(mode="noise")  # invalid literal for this model

    def test_screen_options(self):
        d = ScreenOptions()
        self.assertEqual(d.mode, "automatic")
        self.assertIsNone(d.width)
        self.assertIsNone(d.height)

        m = ScreenOptions(mode="manual", width=1920, height=1080)
        self.assertEqual(m.mode, "manual")
        self.assertEqual(m.width, 1920)
        self.assertEqual(m.height, 1080)

        with self.assertRaises(ValidationError):
            ScreenOptions(mode="oversized")  # invalid literal


class TestCreateProfileBody(unittest.TestCase):
    def test_minimal_valid(self):
        body = CreateProfileBody(tag="MYTAG")
        self.assertEqual(body.tag, "MYTAG")
        self.assertEqual(body.language, "en-gb")
        self.assertEqual(body.fonts, "enabled")
        self.assertEqual(body.webgl, "off")
        # nested defaults exist
        self.assertEqual(body.fingerprint.device_type, "desktop")
        self.assertEqual(body.webrtc.mode, "automatic")
        self.assertEqual(body.timezone.mode, "automatic")
        self.assertEqual(body.geolocation.mode, "automatic")
        self.assertEqual(body.webgl_meta.mode, "automatic")
        self.assertEqual(body.screen.mode, "automatic")

    def test_full_valid(self):
        body = CreateProfileBody(
            tag="MYTAG",
            name_hint="Checkout",
            start_page="about:blank",
            language="en-us",
            extensions=["/path/a.crx", "/path/b.xpi"],
            fonts="disabled",
            proxy="http://user:pass@127.0.0.1:8080",
            fingerprint=FingerprintSearch(
                device_type="desktop",
                os_family="windows",
                browser_product="edge",
                browser_version=">=130",
                language="en-us",
            ),
            webrtc=WebRtcOptions(mode="manual", public_ip="8.8.8.8"),
            timezone=TimezoneOptions(mode="manual", tz_iana="Europe/London"),
            geolocation=GeolocationOptions(mode="manual", latitude=51.5, longitude=-0.12),
            webgl="noise",
            webgl_meta=WebglMetaOptions(mode="manual", vendor="Intel", renderer="UHD"),
            screen=ScreenOptions(mode="manual", width=1366, height=768),
        )
        self.assertEqual(body.fonts, "disabled")
        self.assertEqual(body.webgl, "noise")
        self.assertEqual(body.fingerprint.browser_product, "edge")
        self.assertEqual(body.timezone.tz_iana, "Europe/London")

    def test_tag_required_and_non_empty(self):
        with self.assertRaises(ValidationError):
            CreateProfileBody(tag="")  # min_length=1

    def test_invalid_fonts_literal(self):
        with self.assertRaises(ValidationError):
            CreateProfileBody(tag="T", fonts="auto")  # not in Literal

    def test_invalid_webgl_literal(self):
        with self.assertRaises(ValidationError):
            CreateProfileBody(tag="T", webgl="automatic")  # not in Literal

    def test_proxy_validation_good(self):
        body = CreateProfileBody(tag="T", proxy="127.0.0.1:8080")
        self.assertEqual(body.proxy, "127.0.0.1:8080")

    def test_proxy_validation_bad(self):
        with self.assertRaises(SchemaValidationError):
            CreateProfileBody(tag="T", proxy="not-a-proxy")

    def test_extensions_optional(self):
        body = CreateProfileBody(tag="T", extensions=None)
        self.assertIsNone(body.extensions)

    def test_start_page_accepts_string(self):
        body = CreateProfileBody(tag="T", start_page="https://example.com")
        self.assertEqual(body.start_page, "https://example.com")


class TestCreateBatchBody(unittest.TestCase):
    def test_valid_batch(self):
        profile = CreateProfileBody(tag="BATCH-TAG")
        batch = CreateBatchBody(count=3, profile=profile)
        self.assertEqual(batch.count, 3)
        self.assertEqual(batch.profile.tag, "BATCH-TAG")

    def test_count_lower_bound(self):
        profile = CreateProfileBody(tag="X")
        with self.assertRaises(ValidationError):
            CreateBatchBody(count=0, profile=profile)

    def test_count_upper_bound(self):
        profile = CreateProfileBody(tag="X")
        with self.assertRaises(ValidationError):
            CreateBatchBody(count=201, profile=profile)

    def test_profile_required(self):
        with self.assertRaises(ValidationError):
            CreateBatchBody(count=1, profile=None)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
