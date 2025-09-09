use std::sync::OnceLock;
use std::{collections::HashMap};
use kernel::utils::errors::{
    NanoServiceError,
    NanoServiceErrorStatus,
};
use serde::{Deserialize, Serialize};
use kernel::{
    accounts::VggAccount,
    browser_profiles::TrimmedKameleoBrowserProfile,
    events::VggEvent,
    utils::config::GetConfigVariable,
};
use crate::file_helpers::load_json;


/// This holds a snapshot of the immutable file data.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
struct Snapshot { 
	vgg_accounts: HashMap<String, VggAccount>, 
    vgg_accounts_index: HashMap<String, Vec<String>>,
	kameleo_browser_profiles: HashMap<String, TrimmedKameleoBrowserProfile>,
    monitored_vgg_events: HashMap<String, Vec<VggEvent>>,
    monitor_proxies: HashMap<String, String>,
    browser_profile_proxies: HashMap<String, Vec<String>>,
    monitor_proxies_index: HashMap<String, Vec<String>>
}

impl Snapshot {
    /// This function loads the snapshot from filepaths specified by env variables.
    /// It takes in the `GetConfigVariable` trait dynamically for easy testing. 
    fn load_snapshot<X: GetConfigVariable>() -> Result<Self, NanoServiceError> {
        // This file has k: kameleo profile uuid, v: trimmed kameleo profile
        let browser_profiles_path = <X>::get_config_variable("BROWSER_PROFILES_PATH".to_string())?;
        // This file has k: "events", v: [monitored events] vec
        let monitored_vgg_events_path = <X>::get_config_variable("MONITORED_VGG_EVENTS_PATH".to_string())?;
        // This file has k: vgg account uuid, v: [vgg account] vec
        let vgg_accounts_path = <X>::get_config_variable("VGG_ACCOUNTS_PATH".to_string())?;
        // This file has k: "vgg_accounts_index", v: [vgg account uuids] vec
        let vgg_accounts_index_path = <X>::get_config_variable("VGG_ACCOUNTS_INDEX_PATH".to_string())?;
        // This file has k: monitor_proxy_<proxy id integer>, v: string
        let isp_monitor_proxies_active_path = <X>::get_config_variable("ISP_MONITOR_PROXIES_ACTIVE".to_string())?;
        // This file has k: "isp_profile_proxies_active", v: [string] vec
        // This is purely contextual at this stage as we realistically use this in scripts 
        let isp_profile_proxies_active_path = <X>::get_config_variable("ISP_PROFILE_PROXIES_ACTIVE".to_string())?;
        // This file has k: "monitor_proxies_index", v: [monitor proxy ids] vec
        let isp_monitor_proxies_index_path = <X>::get_config_variable("ISP_MONITOR_PROXIES_INDEX".to_string())?;

        let kameleo_browser_profiles = load_json(browser_profiles_path)?;
        let vgg_accounts_index = load_json(vgg_accounts_index_path)?;
        let vgg_accounts = load_json(vgg_accounts_path)?;
        let monitored_vgg_events = load_json(monitored_vgg_events_path)?;
        let monitor_proxies = load_json(isp_monitor_proxies_active_path)?;
        let browser_profile_proxies = load_json(isp_profile_proxies_active_path)?;
        let monitor_proxies_index = load_json(isp_monitor_proxies_index_path)?;

        return Ok(Self {
            vgg_accounts,
            vgg_accounts_index,
            kameleo_browser_profiles,
            monitored_vgg_events,
            monitor_proxies,
            browser_profile_proxies,
            monitor_proxies_index
        })
    }
}

/// This is the global snapshot of all relevant files.
static SNAPSHOT: OnceLock<Snapshot> = OnceLock::new();

fn snapshot<X: GetConfigVariable>() -> &'static Snapshot {
    SNAPSHOT.get_or_init(|| {
        Snapshot::load_snapshot::<X>().unwrap_or_else(|e| {
            panic!("Failed to get_or_init SNAPSHOT - {}", e)
        })
    })
}

/// Helper method. If getting the snapshot fails this will bubble up and break the thread. This is OK though.
pub fn get_vgg_account<X: GetConfigVariable>(vgg_account_uuid: &str) -> Result<&'static VggAccount, NanoServiceError> {
    let s = snapshot::<X>();
    s.vgg_accounts
        .get(vgg_account_uuid)
        .ok_or_else(|| NanoServiceError::new(
            format!("VGG account not found - {}", vgg_account_uuid),
            NanoServiceErrorStatus::NotFound,
        ))
}

/// Helper method.
pub fn get_vgg_accounts_index<X: GetConfigVariable>() -> Result<&'static Vec<String>, NanoServiceError> {
    let s = snapshot::<X>();
    s.vgg_accounts_index
        .get("vgg_accounts_index")
        .ok_or_else(|| NanoServiceError::new(
            "'vgg_accounts_index' key missing".to_string(),
            NanoServiceErrorStatus::NotFound,
        ))
}

/// Helper method.
pub fn get_kameleo_profile<X: GetConfigVariable>(kameleo_profile_uuid: &str) -> Result<&'static TrimmedKameleoBrowserProfile, NanoServiceError> {
    let s = snapshot::<X>();
    s.kameleo_browser_profiles
        .get(kameleo_profile_uuid)
        .ok_or_else(|| NanoServiceError::new(
            format!("Kameleo profile not found - {}", kameleo_profile_uuid),
            NanoServiceErrorStatus::NotFound,
        ))
}

/// Helper method.
pub fn get_vgg_events<X: GetConfigVariable>() -> Result<&'static Vec<VggEvent>, NanoServiceError> {
    let s = snapshot::<X>();
    s.monitored_vgg_events
        .get("events")
        .ok_or_else(|| NanoServiceError::new(
            "monitored_vgg_events key 'events' missing".to_string(),
            NanoServiceErrorStatus::NotFound,
        ))
}

/// Helper method.
pub fn get_monitor_proxy<X: GetConfigVariable>(proxy_id: &str) -> Result<&'static String, NanoServiceError> {
    let s = snapshot::<X>();
    s.monitor_proxies
        .get(proxy_id)
        .ok_or_else(|| NanoServiceError::new(
            "Monitor proxies key 'isp_monitor_proxies_active' missing".to_string(),
            NanoServiceErrorStatus::NotFound,
        ))
}

/// Helper method.
pub fn get_monitor_proxies_index<X: GetConfigVariable>() -> Result<&'static Vec<String>, NanoServiceError> {
    let s = snapshot::<X>();
    s.monitor_proxies_index
        .get("monitor_proxies_index")
        .ok_or_else(|| NanoServiceError::new(
            "'monitor_proxies_index' key missing".to_string(),
            NanoServiceErrorStatus::NotFound,
        ))
}


#[cfg(test)]
mod tests {
    use super::*;
    use kernel::define_static_config;
    use std::{fs, path::PathBuf};

    // path helpers
    fn crate_path() -> PathBuf {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
    }
    fn test_file(rel: &str) -> String {
        crate_path().join(rel).to_string_lossy().to_string()
    }

    // fixture paths
    fn browser_profiles_path() -> String {
        test_file("files/test_files/test_browser_profiles.json")
    }
    fn monitored_events_path() -> String {
        test_file("files/test_files/test_monitored_vgg_events.json")
    }
    fn vgg_accounts_path() -> String {
        test_file("files/test_files/test_vgg_accounts.json")
    }
    fn vgg_accounts_index_path() -> String {
        test_file("files/test_files/test_vgg_accounts_index.json")
    }
    fn isp_monitor_proxies_active_path() -> String {
        test_file("files/test_files/test_isp_monitor_proxies_active.json")
    }
    fn isp_profile_proxies_active_path() -> String {
        test_file("files/test_files/test_isp_profile_proxies.json")
    }
    fn monitor_proxies_index_path() -> String {
        test_file("files/test_files/test_isp_monitor_proxies_index.json")
    }
    fn bad_json_tmp_path() -> String {
        let dir = crate_path().join("target");
        let _ = fs::create_dir_all(&dir);
        let p = dir.join("tmp_bad_json_snapshot_tests.json");
        // invalid json
        fs::write(&p, r#"{"not":"valid",,"json":]"#).expect("write bad json");
        p.to_string_lossy().to_string()
    }
    fn nonexistent_path() -> String {
        use std::time::{SystemTime, UNIX_EPOCH};
        let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        crate_path()
            .join(format!("target/nonexistent_{}.json", stamp))
            .to_string_lossy()
            .to_string()
    }

    // configs
    define_static_config!(
        GoodConfig,
        "BROWSER_PROFILES_PATH" => browser_profiles_path(),
        "MONITORED_VGG_EVENTS_PATH" => monitored_events_path(),
        "VGG_ACCOUNTS_PATH" => vgg_accounts_path(),
        "VGG_ACCOUNTS_INDEX_PATH" => vgg_accounts_index_path(),
        "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path(),
        "ISP_PROFILE_PROXIES_ACTIVE" => isp_profile_proxies_active_path(),
        "ISP_MONITOR_PROXIES_INDEX" => monitor_proxies_index_path()
    );

    define_static_config!(
        MissingVarConfig,
        "BROWSER_PROFILES_PATH" => browser_profiles_path(),
        // "MONITORED_VGG_EVENTS_PATH" omitted
        "VGG_ACCOUNTS_PATH" => vgg_accounts_path(),
        "VGG_ACCOUNTS_INDEX_PATH" => vgg_accounts_index_path(),
        "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path(),
        "ISP_PROFILE_PROXIES_ACTIVE" => isp_profile_proxies_active_path(),
        "ISP_MONITOR_PROXIES_INDEX" => monitor_proxies_index_path()
    );

    define_static_config!(
        BadJsonConfig,
        "BROWSER_PROFILES_PATH" => bad_json_tmp_path(),
        "MONITORED_VGG_EVENTS_PATH" => monitored_events_path(),
        "VGG_ACCOUNTS_PATH" => vgg_accounts_path(),
        "VGG_ACCOUNTS_INDEX_PATH" => vgg_accounts_index_path(),
        "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path(),
        "ISP_PROFILE_PROXIES_ACTIVE" => isp_profile_proxies_active_path(),
        "ISP_MONITOR_PROXIES_INDEX" => monitor_proxies_index_path()
    );

    define_static_config!(
        MissingFileConfig,
        "BROWSER_PROFILES_PATH" => nonexistent_path(),
        "MONITORED_VGG_EVENTS_PATH" => monitored_events_path(),
        "VGG_ACCOUNTS_PATH" => vgg_accounts_path(),
        "VGG_ACCOUNTS_INDEX_PATH" => vgg_accounts_index_path(),
        "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path(),
        "ISP_PROFILE_PROXIES_ACTIVE" => isp_profile_proxies_active_path(),
        "ISP_MONITOR_PROXIES_INDEX" => monitor_proxies_index_path()
    );

    // tests
    /// happy path - loads all fixtures and basic shape checks
    #[test]
    fn load_snapshot_ok() {
        let s = Snapshot::load_snapshot::<GoodConfig>().expect("snapshot loads");

        assert!(!s.kameleo_browser_profiles.is_empty());
        assert!(!s.vgg_accounts.is_empty());
        assert!(!s.monitor_proxies.is_empty());

        assert!(s.monitored_vgg_events.get("events").is_some());
        assert!(s.browser_profile_proxies.get("isp_profile_proxies_active").is_some());

        // index cross-check - at least one uuid in index exists in accounts
        let idx = s
            .vgg_accounts_index
            .get("vgg_accounts_index")
            .expect("index key present");
        assert!(!idx.is_empty(), "index should not be empty");
        assert!(
            s.vgg_accounts.contains_key(&idx[0]),
            "index uuid should exist in accounts"
        );

        // monitor_proxies_index cross-check - at least one id in index exists in monitor_proxies
        let pidx = s
            .monitor_proxies_index
            .get("monitor_proxies_index")
            .expect("monitor_proxies_index key present");
        assert!(!pidx.is_empty(), "monitor_proxies_index should not be empty");
        assert!(
            s.monitor_proxies.contains_key(&pidx[0]),
            "index id should exist in monitor_proxies"
        );
    }

    /// missing config var - returns error
    #[test]
    fn load_snapshot_errors_when_missing_config_var() {
        let result = Snapshot::load_snapshot::<MissingVarConfig>();
        assert!(result.is_err());
    }

    /// bad json in one file - returns error
    #[test]
    fn load_snapshot_errors_with_bad_json() {
        let result = Snapshot::load_snapshot::<BadJsonConfig>();
        assert!(result.is_err());
    }

    /// non-existent file - returns error
    #[test]
    fn load_snapshot_errors_with_missing_file() {
        let result = Snapshot::load_snapshot::<MissingFileConfig>();
        assert!(result.is_err());
    }
}
