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
	kameleo_browser_profiles: HashMap<String, TrimmedKameleoBrowserProfile>,
    monitored_vgg_events: HashMap<String, Vec<VggEvent>>,
    monitor_proxies: HashMap<String, Vec<IspMonitorProxiesActive>>,
    browser_profile_proxies: HashMap<String, Vec<IspBrowserProfileProxiesActive>>
}

impl Snapshot {
    fn load_snapshot<X: GetConfigVariable>() -> Result<Self, NanoServiceError> {
        // This file has k: kameleo profile uuid, v: trimmed kameleo profile
        let browser_profiles_path = <X>::get_config_variable("BROWSER_PROFILES_PATH".to_string())?;
        // This file has k: "events", v: [monitored events] vec
        let monitored_vgg_events_path = <X>::get_config_variable("MONITORED_VGG_EVENTS_PATH".to_string())?;
        // This file has k: kameleo profile uuid, v: [vgg account] vec
        let vgg_accounts_path = <X>::get_config_variable("VGG_ACCOUNTS_PATH".to_string())?;
        // This file has k: "isp_monitor_proxies_active", v: [string] vec
        let isp_monitor_proxies_active_path = <X>::get_config_variable("ISP_MONITOR_PROXIES_ACTIVE".to_string())?;
        // This file has k: "isp_profile_proxies_active", v: [string] vec
        let isp_profile_proxies_active_path = <X>::get_config_variable("ISP_PROFILE_PROXIES_ACTIVE".to_string())?;

        let kameleo_browser_profiles = load_json(browser_profiles_path)?;
        let vgg_accounts = load_json(vgg_accounts_path)?;
        let monitored_vgg_events = load_json(monitored_vgg_events_path)?;
        let monitor_proxies = load_json(isp_monitor_proxies_active_path)?;
        let browser_profile_proxies = load_json(isp_profile_proxies_active_path)?;

        return Ok(Self {
            vgg_accounts,
            kameleo_browser_profiles,
            monitored_vgg_events,
            monitor_proxies,
            browser_profile_proxies
        })
    }
}

/// This is the global snapshot of all relevant files
static SNAPSHOT: LazyLock<Snapshot> = LazyLock::new(|| {
    Snapshot::load_snapshot::<EnvConfig>().expect("Snapshot load failed")
});

