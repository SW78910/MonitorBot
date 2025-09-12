#![cfg(all(test, feature = "integration-test"))]
use chrono::{NaiveDate, NaiveDateTime};
use redis::aio::ConnectionManager;
use kernel::accounts::VggAccount;
use crate::io_traits::trait_definitions::{
    IoDescriptor, GetRedisConnection, CacheVggAccount, GetVggAccount, DeleteVggAccount
};
use crate::io_traits::redis::utils::{RedisEntityType, key_for};


// --- HELPERS ---

const REDIS_BASE: &str = "redis://127.0.0.1:6379";
const DB_ROUNDTRIP: u8 = 1;
const DB_MISSING: u8 = 2;
const DB_TTL: u8 = 3;
const DB_REFRESH_TTL: u8 = 4;

fn dt(y: i32, m: u32, d: u32, h: u32, min: u32, s: u32) -> NaiveDateTime {
    NaiveDate::from_ymd_opt(y, m, d).unwrap().and_hms_opt(h, min, s).unwrap()
}

fn sample_account(uuid: &str, prof: &str) -> VggAccount {
    VggAccount {
        vgg_account_uuid: uuid.into(),
        kameleo_profile_uuid: prof.into(),
        last_logged_in_vgg: dt(2025, 1, 1, 0, 0, 0),
        email: "acc@example.com".into(),
        password: "secret".into(),
        last_four_digits_cc: 4242,
        cvv: 123,
    }
}

async fn conn_db(db: u8) -> ConnectionManager {
    let url = format!("{REDIS_BASE}/{db}");
    IoDescriptor::get_redis_connection(&url).await.unwrap()
}

async fn flushdb(c: &mut ConnectionManager) {
    // Clear only the current DB (not all DBs).
    let _: () = redis::cmd("FLUSHDB").query_async(c).await.unwrap();
}

// --- TESTS ---

#[tokio::test]
async fn cache_get_delete_roundtrip() {
    let mut c = conn_db(DB_ROUNDTRIP).await;
    flushdb(&mut c).await;

    let acc = sample_account("acc-1", "prof-1");

    IoDescriptor::cache_vgg_account(&mut c, "acc-1", RedisEntityType::VggAccount, &acc).await.unwrap();
    assert!(IoDescriptor::get_vgg_account(&mut c, "acc-1", RedisEntityType::VggAccount).await.unwrap().is_some());

    IoDescriptor::delete_vgg_account(&mut c, "acc-1", RedisEntityType::VggAccount).await.unwrap();
    assert!(IoDescriptor::get_vgg_account(&mut c, "acc-1", RedisEntityType::VggAccount).await.unwrap().is_none());

    flushdb(&mut c).await;
}

#[tokio::test]
async fn missing_key_returns_none() {
    let mut c = conn_db(DB_MISSING).await;
    flushdb(&mut c).await;

    assert!(
        IoDescriptor::get_vgg_account(&mut c, "does-not-exist", RedisEntityType::VggAccount)
            .await
            .unwrap()
            .is_none()
    );

    flushdb(&mut c).await;
}

#[tokio::test]
async fn key_has_ttl_after_cache() {
    // Prove the key has an expiry (PTTL > 0). No need to compare to a constant.
    let mut c = conn_db(DB_TTL).await;
    flushdb(&mut c).await;

    let acc = sample_account("acc-ttl", "prof-ttl");
    IoDescriptor::cache_vgg_account(&mut c, "acc-ttl", RedisEntityType::VggAccount, &acc)
        .await
        .unwrap();

    let key = key_for(RedisEntityType::VggAccount, "acc-ttl");
    let pttl: i64 = redis::cmd("PTTL").arg(&key).query_async(&mut c).await.unwrap();

    // PTTL > 0 means the key exists AND has an expiry (-1: no expire, -2: missing)
    assert!(pttl > 0, "expected positive PTTL, got {pttl}");

    flushdb(&mut c).await;
}

#[tokio::test]
async fn overwriting_refreshes_ttl() {
    use tokio::time::{sleep, Duration};

    let mut c = conn_db(DB_REFRESH_TTL).await;
    flushdb(&mut c).await;

    let key_id = "acc-refresh";
    let ns_key = key_for(RedisEntityType::VggAccount, key_id);

    IoDescriptor::cache_vgg_account(&mut c, key_id, RedisEntityType::VggAccount, &sample_account(key_id, "p1"))
        .await
        .unwrap();
    let pttl1: i64 = redis::cmd("PTTL").arg(&ns_key).query_async(&mut c).await.unwrap();
    assert!(pttl1 > 0, "expected positive PTTL after first set, got {pttl1}");

    // Let some time elapse so we can see a bump after overwrite
    let sleep_ms = 50;
    sleep(Duration::from_millis(sleep_ms)).await;

    IoDescriptor::cache_vgg_account(&mut c, key_id, RedisEntityType::VggAccount, &sample_account(key_id, "p2"))
        .await
        .unwrap();
    let pttl2: i64 = redis::cmd("PTTL").arg(&ns_key).query_async(&mut c).await.unwrap();

    // After re-SET with EX, TTL should be “fresh” again (greater than it was just before)
    assert!(
        pttl2 > pttl1.saturating_sub(sleep_ms as i64),
        "expected refreshed PTTL; before={pttl1} after={pttl2}"
    );

    flushdb(&mut c).await;
}
