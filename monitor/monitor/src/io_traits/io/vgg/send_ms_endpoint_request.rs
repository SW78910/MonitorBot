use std::time::Duration;
use kernel::utils::errors::{NanoServiceError, NanoServiceErrorStatus};
use reqwest::header;
use kernel::endpoints::{VggCheckoutBody};
use tokio::time::sleep;
use crate::io_traits::trait_definitions::{
    IoDescriptor,
    SendPythonMsRequest
};
use io_tx::io_transaction;
use url::Url;


/// Global request timing controls.
const REQUEST_TIMEOUT_SECS: u64 = 15; // whole-request timeout
const HOLD_OPEN_MILLIS: u64 = 0; // keep response "open" before reading

/// Public entry point - POST checkout body to /vgg/checkout/post.
/// Incoming endpoint_url should emit a leading slash e.g. v1/vgg/checkout/post
#[io_transaction(IoDescriptor, SendPythonMsRequest)]
async fn send_python_ms_request(base_url: &str, endpoint_url: Option<&str>, body: Option<&VggCheckoutBody>) -> Result<String, NanoServiceError> {
    let url = {
        let base = Url::parse(base_url).map_err(|e| {
            NanoServiceError::new(
                format!("Invalid base URL '{base_url}' - {e}"),
                NanoServiceErrorStatus::BadRequest,
            )
        })?;

        match endpoint_url {
            Some(ep) if !ep.is_empty() => base.join(ep).map_err(|e| {
                NanoServiceError::new(
                    format!("Invalid endpoint '{ep}' - {e}"),
                    NanoServiceErrorStatus::BadRequest,
                )
            })?,
            _ => base,
        }
    };
    
    let client = reqwest::Client::builder()
        .timeout(Duration::from_secs(REQUEST_TIMEOUT_SECS))
        .build()
        .map_err(|e| NanoServiceError::new(format!(
            "Building reqwest client failed when sending to vgg checkout post endpoint - {e}"
        ), NanoServiceErrorStatus::BadRequest))?;

    let resp = client
        .post(url)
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
