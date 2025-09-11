use std::fs;
use std::path::PathBuf;
use chrono::{NaiveDate, NaiveDateTime};
use kernel::{define_static_config};
use kernel::events::VggEvent;
use kernel::utils::config::GetConfigVariable;
use crate::monitor_stock::vgg::core_logic::monitor_task_logic::{
    assert_monitor_res_validity, cache_logic, build_endpoint_body, calculate_commission,
};
use crate::cpu_traits::trait_definitions::ExtractMonitorInfoVgg;
use crate::io_traits::trait_definitions::{IoDescriptor, GetRedisConnection, CacheVggAccount, GetVggAccount, DeleteVggAccount};
use crate::io_traits::redis::utils::{RedisEntityType, key_for};
use dal::snapshot::{get_kameleo_profile, get_vgg_account};
use crate::cpu_traits::trait_definitions::CpuDescriptor;


// ----- helpers / config -----

fn crate_path() -> PathBuf { PathBuf::from(env!("CARGO_MANIFEST_DIR")) }
fn test_file(rel: &str) -> String { crate_path().join(rel).to_string_lossy().to_string() }

// snapshot
fn browser_profiles_path() -> String { test_file("../integration_test_files/test_browser_profiles.json") }
fn monitored_events_path()  -> String { test_file("../integration_test_files/test_monitored_vgg_events.json") }
fn vgg_accounts_path() -> String { test_file("../integration_test_files/test_vgg_accounts.json") }
fn vgg_accounts_index_path()-> String { test_file("../integration_test_files/test_vgg_accounts_index.json") }
fn isp_monitor_proxies_active_path() -> String { test_file("../integration_test_files/test_isp_monitor_proxies_active.json") }
fn monitor_proxies_index_path() -> String { test_file("../integration_test_files/test_isp_monitor_proxies_index.json") }

// Note: point these at your real HTML fixtures inside your integration_test_files/
fn fixture(rel: &str) -> String { fs::read_to_string(test_file(&format!("src/integration_tests/integration_test_files/{rel}"))).unwrap() }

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

// tiny helpers
fn dt(y: i32, m: u32, d: u32, h: u32, min: u32, s: u32) -> NaiveDateTime {
    NaiveDate::from_ymd_opt(y, m, d).unwrap().and_hms_opt(h, min, s).unwrap()
}

async fn flush_redis() {
    let url = ItCfg::get_config_variable("REDIS_URL".into()).unwrap();
    let mut c = IoDescriptor::get_redis_connection(&url).await.unwrap();
    let _: () = redis::cmd("FLUSHALL").query_async(&mut c).await.unwrap();
}

// Build an event that matches the first parsed listing so validity() is true.
fn event_from_first_listing(html: &str) -> VggEvent {
    let parsed = CpuDescriptor::extract_monitor_info_vgg(html).unwrap();
    let first = parsed.first().expect("fixture must have at least one listing");

    let qty: u32 = first.available_tickets.parse().unwrap_or(1);
    let price: u32 = first.price_per_ticket.parse().unwrap_or(1);

    VggEvent {
        url: "https://example.test/listing".into(),
        ticket_quantity: qty,
        hit_price_threshold: price, 
        sections_to_avoid: vec![],  
        per_ticket_tax_percentage: 5,
        per_ticket_fee_percentage: 5,
    }
}

// ----- tests -----

#[test]
fn html_parse_smoke() {
    let html = fixture("monitor_ok.html"); // put a valid page here
    let parsed = CpuDescriptor::extract_monitor_info_vgg(&html).unwrap();
    assert!(!parsed.is_empty());
    // sanity on fields
    let f = &parsed[0];
    assert!(!f.listing_id.is_empty());
    assert!(!f.event_id.is_empty());
}

#[test]
fn validity_true_for_matching_event() {
    let html = fixture("monitor_ok.html");
    let parsed = CpuDescriptor::extract_monitor_info_vgg(&html).unwrap();
    let ev = event_from_first_listing(&html);
    assert!(assert_monitor_res_validity(&ev, &parsed).unwrap());
}

#[test]
fn validity_false_if_section_avoided() {
    let html = fixture("monitor_ok.html");
    let parsed = CpuDescriptor::extract_monitor_info_vgg(&html).unwrap();
    let mut ev = event_from_first_listing(&html);
    let section = parsed[0].section.clone();
    ev.sections_to_avoid.push(section);
    assert!(!assert_monitor_res_validity(&ev, &parsed).unwrap());
}

#[test]
fn validity_false_if_threshold_too_low() {
    let html = fixture("monitor_ok.html");
    let parsed = CpuDescriptor::extract_monitor_info_vgg(&html).unwrap();
    let mut ev = event_from_first_listing(&html);
    ev.hit_price_threshold = 0; // guarantee below price
    assert!(!assert_monitor_res_validity(&ev, &parsed).unwrap());
}

#[tokio::test]
async fn cache_logic_selects_and_caches_account() {
    flush_redis().await;

    let acc = cache_logic::<IoDescriptor, ItCfg>().await.unwrap();
    // verify it was cached
    let url = ItCfg::get_config_variable("REDIS_URL".into()).unwrap();
    let mut c = IoDescriptor::get_redis_connection(&url).await.unwrap();
    let namespaced = key_for(RedisEntityType::VggAccount, &acc.vgg_account_uuid);
    let exists: i64 = redis::cmd("EXISTS").arg(&namespaced).query_async(&mut c).await.unwrap();
    assert_eq!(exists, 1);
}

#[test]
fn build_endpoint_body_works() {
    // build from snapshot items
    // pick an account from snapshot index
    let html = fixture("monitor_ok.html");
    let parsed = CpuDescriptor::extract_monitor_info_vgg(&html).unwrap();
    let ev = event_from_first_listing(&html);

    // use any account from snapshot (the function under test cares about fields, not which acc)
    let acc_uuid = dal::snapshot::get_vgg_accounts_index::<ItCfg>().unwrap()[0].clone();
    let acc = get_vgg_account::<ItCfg>(&acc_uuid).unwrap();
    let prof = get_kameleo_profile::<ItCfg>(&acc.kameleo_profile_uuid).unwrap();

    let body = build_endpoint_body::<ItCfg>(&ev, &parsed, &acc, &prof).unwrap();
    assert_eq!(body.profile_uuid, prof.kameleo_profile_uuid);
    assert_eq!(body.email, acc.email);
    assert_eq!(body.listing_info.ticket_quantity, ev.ticket_quantity.to_string());
    assert!(body.retries > 0);
}

#[test]
fn calculate_commission_sanity() {
    let html = fixture("monitor_ok.html");
    let parsed = CpuDescriptor::extract_monitor_info_vgg(&html).unwrap();
    let ev = event_from_first_listing(&html);

    let c = calculate_commission(
        &ev,
        &parsed,
        "script-xyz",
        "acc-uuid",
        "prof-uuid",
        "Alice",
        "alice@example.com",
    ).unwrap();

    assert_eq!(c.script_uuid, "script-xyz");
    assert_eq!(c.customer_name, "Alice");
    assert_eq!(c.profile_email, "alice@example.com");
    assert!(!c.event_id.is_empty());
    assert!(!c.listing_id.is_empty());
}

#[tokio::test]
async fn stitched_path_minus_checkout() {
    // This mirrors monitor_task_logic(), but *stops before* calling the Python MS.
    flush_redis().await;

    // parse html (no network)
    let html = fixture("monitor_ok.html");
    let parsed = CpuDescriptor::extract_monitor_info_vgg(&html).unwrap();

    // early validity check
    let ev = event_from_first_listing(&html);
    assert!(assert_monitor_res_validity(&ev, &parsed).unwrap());

    // choose & cache account (snapshot + redis)
    let acc = cache_logic::<IoDescriptor, ItCfg>().await.unwrap();

    // get profile from snapshot
    let prof = get_kameleo_profile::<ItCfg>(&acc.kameleo_profile_uuid).unwrap();

    // build endpoint body
    let body = build_endpoint_body::<ItCfg>(&ev, &parsed, &acc, &prof).unwrap();
    assert_eq!(body.profile_uuid, prof.kameleo_profile_uuid);

    // calculate commission (struct result)
    let _commission = calculate_commission(
        &ev, &parsed,
        &body.script_uuid, &acc.vgg_account_uuid,
        &prof.kameleo_profile_uuid, &prof.customer_name, &prof.profile_email
    ).unwrap();

    // If we got here, the stitched flow behaves, without hitting SendVggCheckoutPost.
}
