use serde::{Deserialize, Serialize};


/// This represents a list of proxies for our monitors.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]

pub struct IspMonitorProxiesActive {
    proxies: Vec<String>
}

/// This represents a list of proxies for our browser profiles.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct IspBrowserProfileProxiesActive {
    proxies: Vec<String>
}