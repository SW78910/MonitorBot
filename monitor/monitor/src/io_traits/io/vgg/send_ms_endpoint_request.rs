use std::time::Duration;
use kernel::utils::errors::{NanoServiceError, NanoServiceErrorStatus};
use reqwest::header;
use kernel::endpoints::{VggCheckoutBody};
use tokio::time::sleep;
use crate::io_traits::trait_definitions::{
    IoDescriptor,
    SendVggCheckoutPost
};
use io_tx::io_transaction;


/// Global request timing controls.
const REQUEST_TIMEOUT_SECS: u64 = 15; // whole-request timeout
const HOLD_OPEN_MILLIS: u64 = 0; // keep response "open" before reading

/// Public entry point - POST checkout body to /vgg/checkout/post.
#[io_transaction(IoDescriptor, SendVggCheckoutPost)]
async fn send_vgg_checkout_post(base_url: &str, body: &VggCheckoutBody) -> Result<String, NanoServiceError> {
    let url = format!("{base_url}/v1/vgg/checkout/post");
    let client = reqwest::Client::builder()
        .timeout(Duration::from_secs(REQUEST_TIMEOUT_SECS))
        .build()
        .map_err(|e| NanoServiceError::new(format!(
            "Building reqwest client failed when sending to vgg checkout post endpoint - {e}"
        ), NanoServiceErrorStatus::BadRequest))?;

    let resp = client
        .post(&url)
        .header(header::ACCEPT, "application/json")
        .json(body)
        .send()
        .await
        .map_err(|e| NanoServiceError::new(format!(
            "Request to vgg checkout post endpoint failed - {e}"
        ), NanoServiceErrorStatus::BadRequest))?;

    if HOLD_OPEN_MILLIS > 0 {
        sleep(Duration::from_millis(HOLD_OPEN_MILLIS)).await; // intentionally hold open
    }

    let status = resp.status();
    let body_text = resp.text().await
        .map_err(|e| NanoServiceError::new(format!(
            "Request to vgg checkout post succeeded but failed to parse body - {e}"
        ), NanoServiceErrorStatus::BadRequest))?;

    if !status.is_success() {
        return Err(NanoServiceError::new(
            format!("Request to vgg checkout post succeeded but status !2xx. Status - {}, Body - {}", status.as_u16(), body_text),
            NanoServiceErrorStatus::from_code(status.as_u16()),
        ));
    }
    Ok(body_text)
}
