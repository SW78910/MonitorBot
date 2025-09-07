use io_tx::io_transaction;
use kernel::utils::config::{EnvConfig, GetConfigVariable};
use kernel::utils::errors::{NanoServiceError, NanoServiceErrorStatus};
use redis::aio::ConnectionManager;
use redis::Client;
use crate::io_traits::trait_definitions::{
    IoDescriptor,
    GetRedisConnection,
};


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
