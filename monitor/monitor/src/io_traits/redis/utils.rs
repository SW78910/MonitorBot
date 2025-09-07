use serde::{Deserialize, Serialize};


/// The kind of entity stored in Redis. Extend over time.
#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
pub enum RedisEntityType {
    VggAccount,
}

impl RedisEntityType {
    /// String tag for keys and envelopes.
    pub fn as_str(&self) -> &'static str {
        match self {
            RedisEntityType::VggAccount => "VGG_ACCOUNT",
        }
    }
}

/// Envelope to store type info alongside the value.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct RedisEnvelope<T> {
    pub entity_type: RedisEntityType,
    pub value: T,
}

/// Default TTL for all cached entries (20 minutes).
pub const TTL_SECS: usize = 20 * 60;

/// Build a namespaced key: "<TYPE>:<id>"
pub fn key_for(entity: RedisEntityType, id: &str) -> String {
    format!("{}:{}", entity.as_str(), id)
}
