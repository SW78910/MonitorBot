use std::future::Future;
use kernel::utils::errors::NanoServiceError;
use kernel::accounts::VggAccount;
use kernel::endpoints::{
    VggLoginBody,
    VggCheckoutBody
};
use redis::aio::ConnectionManager;
use crate::io_traits::redis::utils::RedisEntityType;
use wreq::Client;
use wreq_util::Emulation;


/// Descriptor for IO interactions.
pub struct IoDescriptor;

// ===== HTTP TRAIT DEFINITIONS =====

/// Defines the contract for sending a monitor ping.
pub trait SendMonitorRequest {
    fn send_monitor_request(
        url: &str,
        client: Client,
        profile: Emulation
    ) -> impl Future<Output = Result<String, NanoServiceError>> + Send;
}

/// POST /v1/vgg/login/post
pub trait SendVggLoginPost {
    fn send_vgg_login_post(
        base_url: &str,
        body: &VggLoginBody,
    ) -> impl Future<Output = Result<String, NanoServiceError>> + Send;
}

/// POST /v1/vgg/checkout/post
pub trait SendVggCheckoutPost {
    fn send_vgg_checkout_post(
        base_url: &str,
        body: &VggCheckoutBody,
    ) -> impl Future<Output = Result<String, NanoServiceError>> + Send;
}

// ===== REDIS TRAIT DEFINITIONS =====

/// Obtain an async Redis connection manager.
pub trait GetRedisConnection {
    fn get_redis_connection(redis_url: &str) -> impl Future<Output = Result<ConnectionManager, NanoServiceError>> + Send;
}

/// Cache a `VggAccount` under a namespaced key with a 20m TTL (takes a connection).
pub trait CacheVggAccount {
    fn cache_vgg_account(
        conn: &mut ConnectionManager,
        key: &str,
        ty: RedisEntityType,
        value: &VggAccount,
    ) -> impl Future<Output = Result<(), NanoServiceError>> + Send;
}

/// Get a `VggAccount` by namespaced key. `Ok(None)` if absent (takes a connection).
pub trait GetVggAccount {
    fn get_vgg_account(
        conn: &mut ConnectionManager,
        key: &str,
        ty: RedisEntityType,
    ) -> impl Future<Output = Result<Option<VggAccount>, NanoServiceError>> + Send;
}

/// Delete a `VggAccount` by namespaced key (takes a connection).
pub trait DeleteVggAccount {
    fn delete_vgg_account(
        conn: &mut ConnectionManager,
        key: &str,
        ty: RedisEntityType,
    ) -> impl Future<Output = Result<(), NanoServiceError>> + Send;
}
