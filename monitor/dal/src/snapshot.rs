use std::sync::LazyLock;
use std::{collections::HashMap, fs};
use kernel::utils::errors::NanoServiceError;
use serde::{Deserialize, Serialize};
use kernel::{
    accounts::VggAccount,
    browser_profiles::TrimmedKameleoBrowserProfile,
    events::VggEvent,
    proxies::{
        IspMonitorProxiesActive,
        IspBrowserProfileProxiesActive
    },
    utils::config::{GetConfigVariable, EnvConfig}
};
use crate::file_helpers::{
    load_json
};


#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
struct Snapshot { 
	vgg_accounts: HashMap<String, VggAccount>, 
	browser_profiles: HashMap<String, TrimmedKameleoBrowserProfile>,
    monitored_events: HashMap<String, VggEvent>,
    monitor_proxies: HashMap<String, IspMonitorProxiesActive>,
    browser_profile_proxies: HashMap<String, IspBrowserProfileProxiesActive>
}

impl Snapshot {
    fn load_snapshot<X: GetConfigVariable>() -> Result<Self, NanoServiceError> {
        let browser_profiles_path = <X>::get_config_variable("BROWSER_PROFILES_PATH".to_string())?;
        let monitored_vgg_events_path = <X>::get_config_variable("MONITORED_VGG_EVENTS_PATH".to_string())?;
        let vgg_accounts_path = <X>::get_config_variable("VGG_ACCOUNTS_PATH".to_string())?;
        let isp_monitor_proxies_active_path = <X>::get_config_variable("ISP_MONITOR_PROXIES_ACTIVE".to_string())?;
        let isp_profile_proxies_active_path = <X>::get_config_variable("ISP_PROFILE_PROXIES_ACTIVE".to_string())?;

        let browser_profiles = load_json(browser_profiles_path)?;
        let vgg_accounts = load_json(vgg_accounts_path)?;
        let monitored_events = load_json(monitored_vgg_events_path)?;
        let monitor_proxies = load_json(isp_monitor_proxies_active_path)?;
        let browser_profile_proxies = load_json(isp_profile_proxies_active_path)?;

        return Ok(Self {
            vgg_accounts,
            browser_profiles,
            monitored_events,
            monitor_proxies,
            browser_profile_proxies
        })
    }
}

/// This is the global snapshot of all relevant files
static SNAPSHOT: LazyLock<Snapshot> = LazyLock::new(|| {
    Snapshot::load_snapshot::<EnvConfig>().expect("Snapshot load failed")
});

