use serde::{Deserialize, Serialize};
use chrono::NaiveDateTime;


/// Struct representating kameleo WebGL Metadata.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct KameleoWebGLMeta {
    renderer: String,
    vendor: String,
}

/// This represents a kameleo proxy.
/// This is in kameleo proxy format.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct KameleoProxy {
    host: String,
    id: String,
    port: String,
    secret: String,
    /// e.g. "http"
    web_protocol: String,
}

/// This represents all fingerprint information for a kameleo browser profile.
/// Note - because our pydantic python MS has such strict enum validation, we omit that here.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct KameleoFingerprint {
    /// Fingerprint specific
    fingerprint_id: String,
    /// General browser profile
    audio: String,
    /// General browser profile
    canvas: String,
    /// General browser profile
    created_at: NaiveDateTime,
    /// Can add full browser info into a Browser struct later - e.g. version
    browser: String,
    /// Fingerprint specific 
    device: String,
    /// Fingerprint specific 
    number_fonts: u16,
    /// Can add full os info into a Browser struct later - e.g. version
    operating_system: String,
    user_agent: String,
    /// Specifically the web gl meta of the fingerprint
    web_gl_meta_fingerprint: KameleoWebGLMeta,
    /// Specifically the web gl meta of the general browser profile
    web_gl_meta_browser: KameleoWebGLMeta,
    /// WebGl setting of general browser profile
    web_gl: String,
    /// WebRtc setting of general browser profile
    web_rtc: String,
    /// The proxy for this fingerprint
    proxy: KameleoProxy,
    /// This is a setting on the fingerprint
    geo_location_fingerprint: String,
    /// This is a setting on the general browser profile
    geo_location_browser: String,
    /// Setting on general browser profile
    timezone: String,
    /// Setting on general browser profile
    screen: String,
}

/// This represents a full kameleo browser profile.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct FullKameleoBrowserProfile {
    /// The uuid for the profile which Kameleo recognises.
    kameleo_profile_uuid: String,
    /// The profile name kameleo recognises
    kameleo_profile_name: String,
    /// The name of my real customer who owns this profile e.g. Aaran
    customer_name: String,
    /// The email for the profile - this isn't registered with kameleo
    /// This is the email of the account to use with this profile
    profile_email: String,
    /// Date this profile was last logged in on vgg
    last_logged_in_vgg: NaiveDateTime,
    /// The proxy for this profile as a single string to pass into requests
    proxy_str: String,
    /// Fingerprint for this profile
    fingerprint: KameleoFingerprint,
    /// Whether this profile is clipped or not
    clipped: bool,
}

/// This represents a shorthand representation of a kameleo browser profile.
/// This is what we'll use to run sripts.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct TrimmedKameleoBrowserProfile {
    /// The uuid for the profile which Kameleo recognises.
    kameleo_profile_uuid: String,
    /// The profile name kameleo recognises
    kameleo_profile_name: String,
    /// The name of my real customer who owns this profile e.g. Aaran
    customer_name: String,
    /// The email for the profile - this isn't registered with kameleo
    /// This is the email of the account to use with this profile
    profile_email: String,
    /// Date this profile was last logged in on vgg
    last_logged_in_vgg: NaiveDateTime,
    /// The proxy for this profile as a single string to pass into requests
    proxy_str: String,
    /// Whether this profile is clipped or not
    clipped: bool,
}