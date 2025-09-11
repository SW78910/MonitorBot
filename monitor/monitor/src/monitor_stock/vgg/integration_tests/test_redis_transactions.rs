use std::path::PathBuf;
use chrono::{NaiveDate, NaiveDateTime};
use redis::aio::ConnectionManager;
use kernel::{define_static_config, accounts::VggAccount};
use crate::io_traits::trait_definitions::{
    IoDescriptor, GetRedisConnection, CacheVggAccount, GetVggAccount, DeleteVggAccount
};
use crate::io_traits::redis::utils::{RedisEntityType, RedisEnvelope, key_for, TTL_SECS};
use kernel::utils::config::GetConfigVariable;

fn crate_path() -> PathBuf { PathBuf::from(env!("CARGO_MANIFEST_DIR")) }
fn test_file(rel: &str) -> String { crate_path().join(rel).to_string_lossy().to_string() }

fn browser_profiles_path() -> String { test_file("../integration_test_files/test_browser_profiles.json") }
fn monitored_events_path() -> String { test_file("../integration_test_files/test_monitored_vgg_events.json") }
fn vgg_accounts_path() -> String { test_file("../integration_test_files/test_vgg_accounts.json") }
fn vgg_accounts_index_path()-> String { test_file("../integration_test_files/test_vgg_accounts_index.json") }
fn isp_monitor_proxies_active_path() -> String { test_file("../integration_test_files/test_isp_monitor_proxies_active.json") }
fn monitor_proxies_index_path() -> String { test_file("../integration_test_files/test_isp_monitor_proxies_index.json") }

define_static_config!(
    ItCfg,
    "BROWSER_PROFILES_PATH" => browser_profiles_path(),
    "MONITORED_VGG_EVENTS_PATH" => monitored_events_path(),
    "VGG_ACCOUNTS_PATH" => vgg_accounts_path(),
    "VGG_ACCOUNTS_INDEX_PATH" => vgg_accounts_index_path(),
    "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path(),
    "ISP_MONITOR_PROXIES_INDEX" => monitor_proxies_index_path(),
    "REDIS_URL" => "redis://127.0.0.1:6379",
    "PYTHON_MS_BASE_URL" => "http://localhost:9999",
    "VGG_CHECKOUT_RETRIES" => "3",
    "VGG_LAST_LOGGED_IN_PERIOD_CUTOFF_MINUTES" => "100000000"
);

fn dt(y: i32, m: u32, d: u32, h: u32, min: u32, s: u32) -> NaiveDateTime {
    NaiveDate::from_ymd_opt(y, m, d).unwrap().and_hms_opt(h, min, s).unwrap()
}

fn sample_account(uuid: &str, prof: &str) -> VggAccount {
    VggAccount {
        vgg_account_uuid: uuid.into(),
        kameleo_profile_uuid: prof.into(),
        last_logged_in_vgg: dt(2025,1,1,0,0,0),
        email: "acc@example.com".into(),
        password: "secret".into(),
        last_four_digits_cc: 4242,
        cvv: 123,
    }
}

async fn conn() -> ConnectionManager {
    let url = ItCfg::get_config_variable("REDIS_URL".into()).unwrap();
    IoDescriptor::get_redis_connection(&url).await.unwrap()
}

#[tokio::test]
async fn cache_get_delete_roundtrip() {
    let mut c = conn().await;
    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();

    let acc = sample_account("acc-1", "prof-1");

    IoDescriptor::cache_vgg_account(&mut c, "acc-1", RedisEntityType::VggAccount, &acc)
        .await.unwrap();

    let got = IoDescriptor::get_vgg_account(&mut c, "acc-1", RedisEntityType::VggAccount)
        .await.unwrap();
    assert!(got.is_some());

    IoDescriptor::delete_vgg_account(&mut c, "acc-1", RedisEntityType::VggAccount)
        .await.unwrap();

    let missing = IoDescriptor::get_vgg_account(&mut c, "acc-1", RedisEntityType::VggAccount)
        .await.unwrap();
    assert!(missing.is_none());

    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();
}

#[tokio::test]
async fn missing_key_returns_none() {
    let mut c = conn().await;
    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();

    let got = IoDescriptor::get_vgg_account(&mut c, "does-not-exist", RedisEntityType::VggAccount)
        .await.unwrap();
    assert!(got.is_none());

    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();
}

#[tokio::test]
async fn ttl_is_set_and_positive() {
    let mut c = conn().await;
    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();

    let acc = sample_account("acc-ttl", "prof-ttl");
    IoDescriptor::cache_vgg_account(&mut c, "acc-ttl", RedisEntityType::VggAccount, &acc)
        .await.unwrap();

    let key = key_for(RedisEntityType::VggAccount, "acc-ttl");
    let ttl: i64 = redis::cmd("TTL").arg(&key).query_async(&mut c).await.unwrap();
    let ttl_u = u64::try_from(ttl).unwrap_or(0); 
    assert!(ttl_u > 0 && ttl_u <= TTL_SECS as u64, "ttl={ttl} TTL_SECS={}", TTL_SECS);

    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();
}

#[tokio::test]
async fn overwriting_resets_ttl() {
    use tokio::time::{sleep, Duration};

    let mut c = conn().await;
    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();

    let key = "acc-reset-ttl";
    let acc1 = sample_account(key, "p1");
    IoDescriptor::cache_vgg_account(&mut c, key, RedisEntityType::VggAccount, &acc1)
        .await.unwrap();
    let namespaced = key_for(RedisEntityType::VggAccount, key);
    let ttl1: i64 = redis::cmd("TTL").arg(&namespaced).query_async(&mut c).await.unwrap();

    sleep(Duration::from_secs(1)).await;

    let acc2 = sample_account(key, "p2");
    IoDescriptor::cache_vgg_account(&mut c, key, RedisEntityType::VggAccount, &acc2)
        .await.unwrap();
    let ttl2: i64 = redis::cmd("TTL").arg(&namespaced).query_async(&mut c).await.unwrap();

    assert!(ttl2 > ttl1 - 1, "ttl2 should be reset/increased (ttl1={ttl1}, ttl2={ttl2})");

    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();
}

#[tokio::test]
async fn corrupt_bytes_deserialize_error() {
    let mut c = conn().await;
    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();

    let key = key_for(RedisEntityType::VggAccount, "acc-bad");
    let _: () = redis::cmd("SET").arg(&key).arg(b"not bincode").query_async(&mut c).await.unwrap();

    let err = IoDescriptor::get_vgg_account(&mut c, "acc-bad", RedisEntityType::VggAccount)
        .await.unwrap_err();
    assert!(format!("{err}").contains("Deserialize failed"));

    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();
}


