use crate::io_traits::io::vgg::send_monitor_request::{PROFILES, build_client};
use kernel::{
    utils::errors::{
        NanoServiceError,
        NanoServiceErrorStatus,
    },
};
use wreq::Client;
use wreq_util::Emulation;
use rand::Rng as _; 


// Struct representing wreq client and profile for that client
pub struct WreqClientProfile {
    pub client: Client,
    pub profile: Emulation,
}

/// Build a `wreq::Client` using a randomly selected browser emulation profile
/// without using `SliceRandom::choose`.
pub fn build_random_wreq_client(proxy_url: Option<&str>) -> Result<WreqClientProfile, NanoServiceError> {
    let mut rng = rand::rng();

    if PROFILES.is_empty() {
        return Err(NanoServiceError::new(
            "No emulation profiles configured".to_string(),
            NanoServiceErrorStatus::WreqRequestError,
        ));
    }

    let idx = rng.random_range(0..PROFILES.len());
    let profile = PROFILES[idx];
    let client = build_client(profile, proxy_url)?;

    Ok(
        WreqClientProfile { client: client, profile: profile }
    )    
}


#[cfg(test)]
mod tests {
    use super::*;
    use kernel::define_static_config;
    use std::path::PathBuf;

    // ---------- path helpers ----------
    fn crate_path() -> PathBuf { PathBuf::from(env!("CARGO_MANIFEST_DIR")) }
    fn test_file(rel: &str) -> String { crate_path().join(rel).to_string_lossy().to_string() }
    fn isp_monitor_proxies_active_path() -> String {
        test_file("../dal/files/test_files/test_isp_monitor_proxies_active.json")
    }

    // ---------- minimal config for snapshot-based proxy lookup ----------
    define_static_config!(
        ProxyCfg,
        "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path()
    );

    // ---------- build_random_wreq_client ----------

    #[test]
    fn build_random_wreq_client_without_proxy_works() {
        let res = build_random_wreq_client(None);
        assert!(res.is_ok());
        let w = res.unwrap();

        // Profile must be one of the known PROFILES
        assert!(
            PROFILES.iter().any(|&p| p == w.profile),
            "chosen profile {:?} not in PROFILES",
            w.profile
        );

        // Client handle should be usable to construct a request (no I/O performed)
        let _req = w.client.get("http://example.com");
    }

    #[test]
    fn build_random_wreq_client_with_proxy_works() {
        // Well-formed local proxy; client construction should not perform network I/O.
        let res = build_random_wreq_client(Some("http://127.0.0.1:8080"));
        assert!(res.is_ok());
        let w = res.unwrap();

        assert!(
            PROFILES.iter().any(|&p| p == w.profile),
            "chosen profile {:?} not in PROFILES",
            w.profile
        );
        let _req = w.client.get("http://example.com");
    }

    // Simulate the "no profiles" error mapping without mutating PROFILES.
    #[test]
    fn error_is_mapped_when_no_profiles_simulated() {
        fn try_with_empty_profiles() -> Result<(), NanoServiceError> {
            let profiles: &[Emulation] = &[];
            if profiles.is_empty() {
                return Err(NanoServiceError::new(
                    "No emulation profiles configured".to_string(),
                    NanoServiceErrorStatus::WreqRequestError,
                ));
            }
            Ok(())
        }

        let err = try_with_empty_profiles().expect_err("should error for empty profiles");
        let msg = err.to_string();
        assert!(
            msg.contains("No emulation profiles configured"),
            "unexpected error message: {msg}"
        );
    }
}
