use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::Duration;
use wreq::{header, Client, Proxy};
use wreq_util::Emulation;
use kernel::utils::errors::{NanoServiceError, NanoServiceErrorStatus};
use crate::io_traits::trait_definitions::{IoDescriptor, SendMonitorRequest};
use io_tx::io_transaction;


/// Here we define static variables for different browser profiles.
static NEXT_IDX: AtomicUsize = AtomicUsize::new(0);
const PROFILES: &[Emulation] = &[
    Emulation::Chrome136,
    Emulation::Chrome135,
    Emulation::Firefox136,
    Emulation::Firefox135,
];

/// Here's the algorithm for choosing browser profiles randomnly.
pub fn pick_profile_round_robin() -> Emulation {
    let i = NEXT_IDX.fetch_add(1, Ordering::Relaxed) % PROFILES.len();
    PROFILES[i]
}

/// Minimal, consistent Client Hints for Chromium profiles.
/// Keep these aligned with the UA above; we avoid overfitting version-specific tokens.
fn client_hints_for_chromium(_profile: Emulation) -> (&'static str, &'static str, &'static str) {
    // Example CH that many sites accept alongside a current Chromium UA
    // Note - exact CH formats vary by browser version and OS; keep realistic but not hyper-specific.
    (
        r#""Chromium";v="136", "Not.A/Brand";v="99""#, 
        "Windows", 
        "?0",
    )
}


/// Map an emulation profile to a plausible User-Agent.
/// - Chrome/Edge/Chromium family → Windows 10 UA
/// - Firefox → Windows 10 UA
/// - Safari → macOS UA
fn user_agent_for(profile: Emulation) -> &'static str {
    match profile {
        // Chromium family (we only rotate Chrome here; extend as needed)
        Emulation::Chrome135 | Emulation::Chrome136 => {
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) \
             AppleWebKit/537.36 (KHTML, like Gecko) \
             Chrome/136.0.0.0 Safari/537.36"
        }
        // Firefox (Windows)
        Emulation::Firefox135 | Emulation::Firefox136 => {
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) \
             Gecko/20100101 Firefox/136.0"
        }
        // Safari (macOS)
        Emulation::Safari18 => {
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) \
             AppleWebKit/605.1.15 (KHTML, like Gecko) \
             Version/18.0 Safari/605.1.15"
        }
        // Fallbacks to something sane if you add more variants without updating this match.
        _ => {
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) \
             AppleWebKit/537.36 (KHTML, like Gecko) \
             Chrome/136.0.0.0 Safari/537.36"
        }
    }
}

/// Build a wreq Client preconfigured for a browser profile.
/// The profile sets TLS ClientHello + HTTP/2 behaviors (JA3/JA4 & H2 SETTINGS/pseudo-header order).
pub fn build_client(profile: Emulation, proxy_url: Option<&str>) -> Result<Client, NanoServiceError> {
    let mut builder = Client::builder()
        .emulation(profile)
        .connect_timeout(Duration::from_secs(10))
        .timeout(Duration::from_secs(30));

    if let Some(p) = proxy_url {
        // Accept HTTP/HTTPS/SOCKS proxies. Example: "http://user:pass@host:port" or "socks5h://host:port"
        builder = builder.proxy(Proxy::all(p)?);
    }

    let client = builder.build()?;
    Ok(client)
}

/// Public entry point - fetch HTML with a randomized browser fingerprint.
/// - `url` - target URL
/// - `proxy_url` - proxy like "http://user:pass@host:port" or "socks5h://host:port"
/// 
/// Usage -
/// 
/// ```
/// // Before calling this method one must do the below.
/// let profile = pick_profile_round_robin();
/// let client = build_client(profile, proxy_url)?;
/// ```
/// 
/// Note - We specifically don't log here. That would be too much info for the console.
/// Instead, we just bubble up any errors and allow errors to be logged. And log success in the caller.
#[io_transaction(IoDescriptor, SendMonitorRequest)]
async fn send_monitor_request(url: &str, client: Client, profile: Emulation) -> Result<String, NanoServiceError> {
    // Build a request with browser-typical headers (app-layer “behavior”).
    let mut req = client.get(url);

    // User-Agent must match the chosen profile + platform we pretend to be.
    let ua = user_agent_for(profile);
    req = req.header(header::USER_AGENT, ua);

    // Accept / language / encoding - typical of real browsers - order matters.
    req = req
        .header(
            header::ACCEPT,
            "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        )
        .header(header::ACCEPT_LANGUAGE, "en-GB,en;q=0.9")
        .header(header::ACCEPT_ENCODING, "gzip, deflate, br, zstd")
        // Navigation-like fetch metadata seen in browsers
        .header("Sec-Fetch-Dest", "document")
        .header("Sec-Fetch-Mode", "navigate")
        .header("Sec-Fetch-Site", "none")
        .header("Upgrade-Insecure-Requests", "1");

    // Chromium-only Client Hints (keep modest - versioned hints can be brittle).
    let is_chromium = matches!(profile, Emulation::Chrome135 | Emulation::Chrome136);
    if is_chromium {
        let (sec_ch_ua, sec_ch_platform, sec_ch_mobile) = client_hints_for_chromium(profile);
        req = req
            .header("sec-ch-ua", sec_ch_ua)
            .header("sec-ch-ua-platform", sec_ch_platform)
            .header("sec-ch-ua-mobile", sec_ch_mobile);
    }

    // Execute and return the HTML body.
    let resp = req.send().await?;
    let status = resp.status();
    let body = resp.text().await?;

    if !status.is_success() {
        // Non-2xx is *not* a wreq::Error here
        // We raise as wreq error so we can recycle proxies appropriately
        return Err(NanoServiceError::new(
            format!("Non 2xx response but no wreq::Error - Wreq Status -  {}, Error Message - {}", status.as_u16(), &body),
            NanoServiceErrorStatus::WreqRequestError),
        );
    }

    Ok(body)
}


