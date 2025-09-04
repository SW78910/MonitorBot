use serde::{Deserialize, Serialize};


/// This represents a proxy.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Proxy {
    proxy: String,
}