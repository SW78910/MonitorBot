from __future__ import annotations
import random
from typing import List, Optional, Dict, Any, Tuple
from kameleo.local_api_client import KameleoLocalApiClient
from kameleo.local_api_client.models import (
    CreateProfileRequest, UpdateProfileRequest,
    ProxyChoice, Server,
    WebglSpoofingType, WebglMetaSpoofingType, WebglMetaSpoofingOptions,
    WebRtcSpoofingType, WebRtcSpoofingOptions,
    GeolocationSpoofingType, GeolocationSpoofingOptions,
    TimezoneSpoofingType, TimezoneSpoofingOptions,
    ScreenSpoofingType, ScreenSpoofingOptions,
    StartProfileOptions,
)
from error_handling.logging.logging_config import setup_logger
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError
from core.env import get_kameleo_endpoint, get_kameleo_port, get_profile_prefix
from schemas.profile_create_schema import CreateProfileBody, CreateBatchBody, FingerprintSearch

log = setup_logger("kameleo.service")

class KameleoService:
    """
    Thin wrapper around KameleoLocalApiClient for profile lifecycle and starting/stopping.
    """

    def __init__(self, endpoint: Optional[str] = None):
        self.endpoint = endpoint or get_kameleo_endpoint()
        self.port = get_kameleo_port()
        self.client = KameleoLocalApiClient(endpoint=self.endpoint)

    # ---------- Fingerprints ----------

    def search_fingerprints(self, fp: FingerprintSearch) -> List[Any]:
        """
        Return a list of fingerprint objects using SDK's `search_fingerprints`.
        """
        args = {
            "device_type": fp.device_type,
            "browser_product": fp.browser_product,
        }
        if fp.browser_version:
            args["browser_version"] = fp.browser_version
        if fp.language:
            args["language"] = fp.language
        # Some SDKs include OS filters; if not present, fingerprint will imply OS family.
        if getattr(fp, "os_family", None):
            args["os_family"] = fp.os_family  # tolerant; ignored if unsupported
        fingerprints = self.client.fingerprint.search_fingerprints(**args)
        return fingerprints

    # ---------- Helpers ----------

    @staticmethod
    def _proxy_choice_from_string(proxy: Optional[str]) -> Optional[ProxyChoice]:
        if not proxy:
            return None
        # Best-effort parse; Kameleo wants type + host/port/id/secret
        # Accept schemes: http(s) / socks5 / ssh; default to http if none detected
        scheme = "http"
        host = None
        port = None
        user = ""
        pwd = ""

        s = proxy.strip()
        if "://" in s:
            from urllib.parse import urlparse
            p = urlparse(s)
            scheme = p.scheme or "http"
            host = p.hostname
            port = p.port
            if p.username:
                user = p.username
            if p.password:
                pwd = p.password
        else:
            # colon or user:pass@host:port formats
            if "@" in s:
                creds, hostport = s.rsplit("@", 1)
                if ":" in creds:
                    user, pwd = creds.split(":", 1)
                host, port_s = hostport.rsplit(":", 1)
                port = int(port_s)
                scheme = "http"
            else:
                parts = s.split(":")
                if len(parts) >= 2 and parts[1].isdigit():
                    host, port_s = parts[0], parts[1]
                    port = int(port_s)
        if not host or not port:
            raise BrowserInstanceError(f"Failed to parse proxy: {proxy!r}")

        # Map
        proto = scheme.lower()
        if proto in ("http", "https"):
            proto = "http"
        elif proto in ("socks", "socks5"):
            proto = "socks5"
        elif proto == "ssh":
            proto = "ssh"
        else:
            proto = "http"

        server = Server(host=host, port=port, id=user or "", secret=pwd or "")
        return ProxyChoice(value=proto, extra=server)

    @staticmethod
    def _profile_name(tag: str, name_hint: Optional[str]) -> str:
        prefix = get_profile_prefix()
        rnd = str(random.randint(1000, 9999))
        parts = [prefix, tag]
        if name_hint:
            parts.append(name_hint)
        parts.append(rnd)
        return " | ".join(parts)

    def _map_spoofing(self, body: CreateProfileBody) -> Dict[str, Any]:
        """Map our Pydantic body to CreateProfileRequest kwargs for spoofing."""
        kwargs: Dict[str, Any] = {}

        # WebRTC
        if body.webrtc:
            mode = body.webrtc.mode
            if mode == "automatic":
                kwargs["web_rtc"] = WebRtcSpoofingOptions(value=WebRtcSpoofingType.AUTOMATIC)
            elif mode == "manual":
                kwargs["web_rtc"] = WebRtcSpoofingOptions(
                    value=WebRtcSpoofingType.MANUAL,
                    extra={"publicIp": body.webrtc.public_ip} if body.webrtc.public_ip else None
                )
            elif mode == "block":
                kwargs["web_rtc"] = WebRtcSpoofingOptions(value=WebRtcSpoofingType.BLOCK)
            else:
                kwargs["web_rtc"] = WebRtcSpoofingOptions(value=WebRtcSpoofingType.OFF)

        # Timezone
        if body.timezone:
            mode = body.timezone.mode
            if mode == "automatic":
                kwargs["timezone"] = TimezoneSpoofingOptions(value=TimezoneSpoofingType.AUTOMATIC)
            elif mode == "manual":
                kwargs["timezone"] = TimezoneSpoofingOptions(
                    value=TimezoneSpoofingType.MANUAL,
                    extra={"timezone": body.timezone.tz_iana} if body.timezone.tz_iana else None
                )
            else:
                kwargs["timezone"] = TimezoneSpoofingOptions(value=TimezoneSpoofingType.OFF)

        # Geolocation
        if body.geolocation:
            mode = body.geolocation.mode
            if mode == "automatic":
                kwargs["geolocation"] = GeolocationSpoofingOptions(value=GeolocationSpoofingType.AUTOMATIC)
            elif mode == "manual":
                kwargs["geolocation"] = GeolocationSpoofingOptions(
                    value=GeolocationSpoofingType.MANUAL,
                    extra={
                        "latitude": body.geolocation.latitude,
                        "longitude": body.geolocation.longitude
                    }
                )
            elif mode == "block":
                kwargs["geolocation"] = GeolocationSpoofingOptions(value=GeolocationSpoofingType.BLOCK)
            else:
                kwargs["geolocation"] = GeolocationSpoofingOptions(value=GeolocationSpoofingType.OFF)

        # WebGL (hash spoof)
        if body.webgl:
            w = body.webgl.lower()
            if w == "noise":
                kwargs["webgl"] = WebglSpoofingType.NOISE
            elif w == "block":
                kwargs["webgl"] = WebglSpoofingType.BLOCK
            else:
                kwargs["webgl"] = WebglSpoofingType.OFF

        # WebGL Meta
        if body.webgl_meta:
            mode = body.webgl_meta.mode
            if mode == "automatic":
                kwargs["webgl_meta"] = WebglMetaSpoofingOptions(value=WebglMetaSpoofingType.AUTOMATIC)
            elif mode == "manual":
                kwargs["webgl_meta"] = WebglMetaSpoofingOptions(
                    value=WebglMetaSpoofingType.MANUAL,
                    extra={"unmaskedVendor": body.webgl_meta.vendor, "unmaskedRenderer": body.webgl_meta.renderer}
                )
            else:
                kwargs["webgl_meta"] = WebglMetaSpoofingOptions(value=WebglMetaSpoofingType.OFF)

        # Screen
        if body.screen:
            mode = body.screen.mode
            if mode == "automatic":
                kwargs["screen"] = ScreenSpoofingOptions(value=ScreenSpoofingType.AUTOMATIC)
            elif mode == "manual":
                kwargs["screen"] = ScreenSpoofingOptions(
                    value=ScreenSpoofingType.MANUAL,
                    extra={"width": body.screen.width, "height": body.screen.height}
                )
            else:
                kwargs["screen"] = ScreenSpoofingOptions(value=ScreenSpoofingType.OFF)

        return kwargs

    # ---------- Profiles ----------

    def create_profile(self, body: CreateProfileBody) -> Dict[str, Any]:
        fps = self.search_fingerprints(body.fingerprint)
        if not fps:
            raise BrowserInstanceError("No fingerprints matched the provided filters")

        fp = random.choice(fps)
        name = self._profile_name(tag=body.tag, name_hint=body.name_hint)
        proxy_choice = self._proxy_choice_from_string(body.proxy) if body.proxy else None
        spoof_kwargs = self._map_spoofing(body)

        req = CreateProfileRequest(
            fingerprint_id=fp.id,
            name=name,
            language=body.language,
            start_page=body.start_page,
            extensions=body.extensions,
            proxy=proxy_choice,
            fonts=body.fonts,
            **spoof_kwargs,
        )
        profile = self.client.profile.create_profile(req)
        return {"profile": profile, "fingerprint": fp}

    def list_profiles(self) -> List[Any]:
        return self.client.profile.list_profiles()

    def delete_profile(self, profile_id: str) -> None:
        self.client.profile.delete_profile(profile_id)

    def find_profiles_by_tag(self, tag: str) -> List[Any]:
        tag_marker = f"| {tag} |"
        results = []
        for p in self.list_profiles():
            # we crafted names like 'PREFIX | TAG | name_hint | rnd', so check for ' | tag | '
            if f"| {tag} " in f" {p.name} ":
                results.append(p)
        return results

    # ---------- Start/Stop & Puppeteer WS ----------

    def start_profile(self, profile_id: str, *, headless: bool = False, preferences: Optional[Dict[str, Any]] = None, args: Optional[List[str]] = None) -> str:
        """
        Start profile, optionally with headless + preferences & args.
        Returns the Puppeteer WS endpoint for CDP attach.
        """
        start_opts = None
        if headless or preferences or args:
            start_opts = StartProfileOptions(
                # The SDK supports passing preferences/additionalOptions/args
                # Headless is handled internally by Kameleo with options here:
                preferences=preferences or {},
                arguments=args or (["--headless=new"] if headless else None),
            )
            self.client.profile.start_profile_with_options(profile_id, start_opts)
        else:
            self.client.profile.start_profile(profile_id)

        ws = f"ws://localhost:{self.port}/puppeteer/{profile_id}"
        return ws

    def stop_profile(self, profile_id: str) -> None:
        self.client.profile.stop_profile(profile_id)
