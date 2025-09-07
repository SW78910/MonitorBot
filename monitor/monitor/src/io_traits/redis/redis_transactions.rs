use io_tx::io_transaction;
use kernel::utils::errors::{NanoServiceError, NanoServiceErrorStatus};
use kernel::utils::config::{EnvConfig, GetConfigVariable};
use redis::AsyncCommands;
use redis::aio::ConnectionManager;
use redis::Client;
use crate::io_traits::trait_definitions::{
    IoDescriptor,
    GetRedisConnection,
    CacheVggAccount,
    GetVggAccount,
    DeleteVggAccount
};
use kernel::accounts::VggAccount;
use crate::io_traits::redis::utils::{key_for, RedisEntityType, RedisEnvelope, TTL_SECS};


/// Public entry point: fetch a Redis connection manager.
#[io_transaction(IoDescriptor, GetRedisConnection)]
async fn get_redis_connection() -> Result<ConnectionManager, NanoServiceError> {
    let url = EnvConfig::get_config_variable("REDIS_URL".to_string())?; 

    let client = Client::open(url.as_str())
        .map_err(|e| NanoServiceError::new(format!("Redis client init failed - {}", e), NanoServiceErrorStatus::Unknown))?;

    client.get_connection_manager()
        .await
        .map_err(|e| NanoServiceError::new(format!("Redis connection failed - {}", e), NanoServiceErrorStatus::Unknown))
}


/// Cache a `VggAccount` as a binary blob with a type-tagged envelope.
#[io_transaction(IoDescriptor, CacheVggAccount)]
async fn cache_vgg_account(
    conn: &mut ConnectionManager,
    key: &str,
    ty: RedisEntityType,
    value: &VggAccount,
) -> Result<(), NanoServiceError> {
    let envelope = RedisEnvelope { entity_type: ty, value: value.clone() };
    let bytes = bincode::serialize(&envelope)
        .map_err(|e| NanoServiceError::new(format!("Serialize failed: {}", e), NanoServiceErrorStatus::Unknown))?;

    let namespaced = key_for(ty, key);

    // SET key <bytes> EX TTL_SECS
    redis::cmd("SET")
        .arg(&namespaced)
        .arg(bytes)
        .arg("EX")
        .arg(TTL_SECS)
        .query_async::<_, ()>(conn)
        .await
        .map_err(|e| NanoServiceError::new(format!("Redis SET failed: {}", e), NanoServiceErrorStatus::Unknown))
}

/// Fetch and decode a `VggAccount` if present. Returns `Ok(None)` if missing.
#[io_transaction(IoDescriptor, GetVggAccount)]
async fn get_vgg_account(
    conn: &mut ConnectionManager,
    key: &str,
    ty: RedisEntityType,
) -> Result<Option<VggAccount>, NanoServiceError> {
    let namespaced = key_for(ty, key);

    let raw: Option<Vec<u8>> = conn.get(&namespaced).await
        .map_err(|e| NanoServiceError::new(format!("Redis GET failed: {}", e), NanoServiceErrorStatus::Unknown))?;

    let Some(bytes) = raw else { return Ok(None); };

    let envelope: RedisEnvelope<VggAccount> = bincode::deserialize(&bytes)
        .map_err(|e| NanoServiceError::new(format!("Deserialize failed: {}", e), NanoServiceErrorStatus::Unknown))?;

    if envelope.entity_type != ty {
        return Err(NanoServiceError::new(
            format!("Type mismatch: wanted {}, stored {}", ty.as_str(), envelope.entity_type.as_str()),
            NanoServiceErrorStatus::Conflict,
        ));
    }

    Ok(Some(envelope.value))
}

/// Delete the key; succeeds even if it wasn't there.
#[io_transaction(IoDescriptor, DeleteVggAccount)]
async fn delete_vgg_account(
    conn: &mut ConnectionManager,
    key: &str,
    ty: RedisEntityType,
) -> Result<(), NanoServiceError> {
    let namespaced = key_for(ty, key);

    let _: () = conn.del(namespaced).await
        .map_err(|e| NanoServiceError::new(format!("Redis DEL failed: {}", e), NanoServiceErrorStatus::Unknown))?;

    Ok(())
}
