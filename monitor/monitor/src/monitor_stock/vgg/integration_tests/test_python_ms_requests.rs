#![cfg(all(test, feature = "integration-test"))]
use kernel::utils::config::{EnvConfig, GetConfigVariable};
use kernel::utils::errors::NanoServiceErrorStatus;
use kernel::endpoints::{VggCheckoutBody, ListingInfo};
use uuid::Uuid;

use crate::io_traits::trait_definitions::{IoDescriptor, SendVggCheckoutPost};
use crate::logging::init_test_logging;


// -------- helpers --------

fn env_required(name: &str) -> String {
    EnvConfig::get_config_variable(name.to_string())
        .unwrap_or_else(|_| panic!("missing env var {}", name))
}

/// Build a body that *fails* Python MS Pydantic validation:
/// - ListingInfo.min_price must be a numeric string per Python schema; we set it to "abc".
fn invalid_checkout_body_for_404() -> VggCheckoutBody {
    let listing_info = ListingInfo {
        url: "https://example.com/event".to_string(), // valid URL
        listing_id: "1".to_string(),                  // numeric (valid)
        event_id: "1".to_string(),                    // numeric (valid)
        min_price: "abc".to_string(),                 // <-- invalid (should be digits)
        ticket_quantity: "2".to_string(),             // numeric (valid)
    };

    VggCheckoutBody {
        script_uuid: Uuid::new_v4().to_string(),      // valid UUID string
        profile_uuid: Uuid::new_v4().to_string(),     // valid UUID string
        profile_name: "profile-name".to_string(),
        email: "test@example.com".to_string(),
        password: "password".to_string(),
        retries: 0,
        last_four_digits: "4242".to_string(),         // 4 chars (valid)
        cvv: "123".to_string(),                       // 3 digits (valid)
        listing_info,
    }
}

// -------- tests --------

/// Posts an *invalid* body so the Python MS returns 404 ("Validation ... failed").
/// Purpose: ensure the request *hits* the MS and we map non-2xx -> error(NotFound).
#[tokio::test]
async fn vgg_checkout_post_returns_404_for_invalid_schema() {
    init_test_logging();

    // e.g. "http://localhost:5004" (no trailing slash preferred)
    let base_url = env_required("INTEGRATION_TEST_PYTHON_MS_BASE_URL");

    let body = invalid_checkout_body_for_404();

    let err = IoDescriptor::send_vgg_checkout_post(&base_url, &body)
        .await
        .expect_err("Expected 404 due to invalid schema (min_price not numeric)");

    // The sender maps non-2xx to NanoServiceError with status via from_code(HTTP).
    assert_eq!(err.status, NanoServiceErrorStatus::NotFound);

    // Optional: sanity check the error message mentions status 404.
    let msg = err.message;
    assert!(
        msg.contains("status !2xx") && (msg.contains("404") || msg.contains("Not Found")),
        "unexpected error message: {msg}"
    );
}
