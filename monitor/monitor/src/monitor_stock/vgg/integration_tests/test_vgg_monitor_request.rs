#![cfg(all(test, any(feature = "integration-test", feature = "integration-test-long-running")))]
use kernel::events::VggEvent;
use kernel::utils::config::{EnvConfig, GetConfigVariable};
use kernel::utils::errors::NanoServiceError;
use kernel::extracted_info::ExtractedMonitorInfo;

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
    let wreq = build_random_wreq_client(Some(&proxy)).expect("wreq client");
    // let wreq = build_random_wreq_client(None).expect("wreq client");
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
async fn send_monitor_request_long_running_two_targets() {
    use std::time::{Duration, Instant};
    use tokio::time::sleep;

    init_test_logging();

    let poll_secs: u64 = env("INTEGRATION_TEST_POLL_INTERVAL_SECS").parse().expect("valid secs");
    let duration_mins: u64 = env("INTEGRATION_TEST_DURATION_MINS").parse().expect("valid mins");

    // Primary target + proxy
    let proxy1 = env("INTEGRATION_TEST_PROXY_URL");
    let wreq1 = build_random_wreq_client(Some(&proxy1)).expect("wreq1 client");
    let url1 = base_event().url;

    // Optional second target + proxy (falls back to proxy1)
    let url2 = std::env::var("INTEGRATION_TEST_EVENT_URL_2").ok();
    let wreq2 = url2.as_ref().map(|_| {
        let proxy2 = std::env::var("INTEGRATION_TEST_PROXY_URL_2").unwrap_or_else(|_| proxy1.clone());
        build_random_wreq_client(Some(&proxy2)).expect("wreq2 client")
    });

    let end_at = Instant::now() + Duration::from_secs(duration_mins * 60);

    // Counters
    let (mut attempts1, mut successes1, mut parses1) = (0u32, 0u32, 0u32);
    let (mut attempts2, mut successes2, mut parses2) = (0u32, 0u32, 0u32);

    while Instant::now() < end_at {
        attempts1 += 1;
        if url2.is_some() { attempts2 += 1; }

        tracing::debug!("Running long integration test - sending monitor pings now");

        // Result handler (updates counters)
        let mut handle = |name: &str, res: Result<String, NanoServiceError>, successes: &mut u32, parses: &mut u32| {
            match res {
                Ok(html) => {
                    if html.is_empty() {
                        tracing::debug!(target = name, "Error - Empty html body");
                    } else {
                        *successes += 1;
                        match CpuDescriptor::extract_monitor_info_vgg(&html) {
                            Ok(extracted) => {
                                *parses += 1;
                                tracing::debug!(
                                    target = name,
                                    listings = extracted.len(),
                                    first_listing = ?extracted.get(0),
                                    "Parsed listings successfully"
                                );
                            }
                            Err(e) => tracing::debug!(target = name, error = %e, "Error - Parse error"),
                        }
                    }
                }
                Err(e) => tracing::debug!(target = name, error = %e, "Error - Monitor request failed"),
            }
        };

        if let (Some(u2), Some(w2)) = (url2.as_ref(), wreq2.as_ref()) {
            let (r1, r2) = tokio::join!(
                IoDescriptor::send_monitor_request(&url1, wreq1.client.clone(), wreq1.profile.clone()),
                IoDescriptor::send_monitor_request(u2, w2.client.clone(), w2.profile.clone())
            );
            handle("primary",   r1, &mut successes1, &mut parses1);
            handle("secondary", r2, &mut successes2, &mut parses2);
        } else {
            let r1 = IoDescriptor::send_monitor_request(&url1, wreq1.client.clone(), wreq1.profile.clone()).await;
            handle("primary", r1, &mut successes1, &mut parses1);
        }

        sleep(Duration::from_secs(poll_secs)).await;
    }

    tracing::debug!(target = "primary",   attempts = attempts1, successes = successes1, parses = parses1, "Summary");
    assert!(successes1 > 0, "Expected at least one successful HTTP fetch for primary");
    assert!(parses1 > 0, "Expected at least one successful parse for primary");

    if url2.is_some() {
        tracing::debug!(target = "secondary", attempts = attempts2, successes = successes2, parses = parses2, "Summary");
        assert!(successes2 > 0, "Expected at least one successful HTTP fetch for secondary");
        assert!(parses2 > 0, "Expected at least one successful parse for secondary");
    }
}
