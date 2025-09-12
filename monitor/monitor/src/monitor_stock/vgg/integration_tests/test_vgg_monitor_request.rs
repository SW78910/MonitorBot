#![cfg(all(test, any(feature = "integration-test", feature = "integration-test-long-running")))]
use kernel::events::VggEvent;
use kernel::utils::config::{EnvConfig, GetConfigVariable};

use crate::cpu_traits::trait_definitions::{CpuDescriptor, ExtractMonitorInfoVgg};
use crate::io_traits::trait_definitions::{IoDescriptor, SendMonitorRequest};
use crate::monitor_stock::vgg::core_logic::monitor_task_logic::assert_monitor_res_validity;
use crate::monitor_stock::vgg::core_logic::utils::build_random_wreq_client;
use crate::logging::init_test_logging;


// -------- helpers --------

fn env(name: &str) -> String {
    EnvConfig::get_config_variable(name.to_string())
        .unwrap_or_else(|_| panic!("missing env var {}", name))
}

fn base_event() -> VggEvent {
    VggEvent {
        url: env("INTEGRATION_TEST_EVENT_URL"),
        ticket_quantity: 2,
        hit_price_threshold: 999_999,
        sections_to_avoid: vec![],
        per_ticket_tax_percentage: 0,
        per_ticket_fee_percentage: 0,
    }
}

// -------- tests --------

#[cfg(feature = "integration-test")] 
#[tokio::test]
async fn send_monitor_request_smoke_and_parse() {
    init_test_logging();

    let proxy = env("INTEGRATION_TEST_PROXY_URL");
    // let wreq = build_random_wreq_client(Some(&proxy)).expect("wreq client");
    let wreq = build_random_wreq_client(None).expect("wreq client");
    let ev = base_event();

    let html = IoDescriptor::send_monitor_request(&ev.url, wreq.client.clone(), wreq.profile.clone())
        .await
        .expect("monitor request ok");
    assert!(!html.is_empty(), "html should not be empty");
    // tracing::debug!(returned_html = %html, "returned html from monitor ping");

    let extracted = CpuDescriptor::extract_monitor_info_vgg(&html).expect("parse ok");
    assert!(!extracted.is_empty(), "expected at least one listing");
    tracing::debug!(listings = extracted.len(), first = ?extracted.get(0), "extracted listings (smoke)");

    let validity = assert_monitor_res_validity(&ev, &extracted).expect("validity fn should not error");
    assert!(validity, "{}", true);
    tracing::debug!(validty = ?validity, "Validity of extracted HTML")
}

#[cfg(feature = "integration-test-long-running")]
#[tokio::test]
async fn send_monitor_request_long_running() {
    use std::time::{Duration, Instant};
    use tokio::time::sleep;

    init_test_logging();

    let proxy = env("INTEGRATION_TEST_PROXY_URL");
    let poll_secs: u64 = env("INTEGRATION_TEST_POLL_INTERVAL_SECS").parse().expect("valid secs");
    let duration_mins: u64 = env("INTEGRATION_TEST_DURATION_MINS").parse().expect("valid mins");

    let wreq = build_random_wreq_client(Some(&proxy)).expect("wreq client");
    let ev = base_event();

    let end_at = Instant::now() + Duration::from_secs(duration_mins * 60);
    let mut attempts = 0u32;
    let mut successes = 0u32;
    let mut parses = 0u32;

    while Instant::now() < end_at {
        attempts += 1;
        tracing::debug!(attempt = attempts, "Running long integration test - sending monitor ping now");

        match IoDescriptor::send_monitor_request(&ev.url, wreq.client.clone(), wreq.profile.clone()).await {
            Ok(html) => {
                if html.is_empty() {
                    tracing::debug!("Error - Empty html body");
                } else {
                    successes += 1;
                    match CpuDescriptor::extract_monitor_info_vgg(&html) {
                        Ok(extracted) => {
                            parses += 1;
                            tracing::debug!(listings = extracted.len(), first_listing = ?extracted.get(0), "Parsed listings successfully");
                        }
                        Err(e) => tracing::debug!(error = %e, "Error - Parse error"),
                    }
                }
            }
            Err(e) => {
                tracing::debug!(error = %e, "Error - Monitor request failed");
            }
        }

        sleep(Duration::from_secs(poll_secs)).await;
    }

    tracing::debug!(attempts, successes, parses, "Long running integration test completed - Summary Logged Here");

    // Make the test meaningful but not flaky.
    assert!(successes > 0, "Expected at least one successful HTTP fetch");
    assert!(parses > 0, "Expected at least one successful parse");
}
