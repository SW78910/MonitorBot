use crate::monitor_stock::vgg::core_logic::{
    utils::build_random_wreq_client,
    monitor_task_logic::monitor_task_logic,
};
use crate::cpu_traits::trait_definitions::ExtractMonitorInfoVgg;
use crate::io_traits::trait_definitions::{
    CacheVggAccount, DeleteVggAccount, GetRedisConnection, 
    GetVggAccount, SendMonitorRequest, SendVggCheckoutPost
};
use crate::monitor_stock::vgg::core_logic::monitor_tracker_cache::{
    bump_proxy_tracker, get_current_proxy_number
};
use crate::monitor_stock::vgg::core_logic::utils::WreqClientProfile;

use kernel::events::VggEvent;
use kernel::{
    utils::errors::{
        NanoServiceError,
        NanoServiceErrorStatus,
    },
    utils::config::GetConfigVariable,
};
use dal::snapshot::get_monitor_proxy;
use tokio::time::{Duration, sleep};


/// Build a fresh wreq profile based on the proxy snapshot id.
/// This also increments the proxy tracker cache.
pub fn build_wreq_client_dynamically<X: GetConfigVariable>(
    proxy_id: &str
) -> Result<WreqClientProfile, NanoServiceError> {
    let initial_proxy = get_monitor_proxy::<X>(proxy_id)?;
    let wreq = build_random_wreq_client(Some(initial_proxy))?;
    
    Ok(wreq)
}


// This is a monitor task actor. It contains the actual polling logic for each event.
pub async fn vgg_monitor_task_actor<X, Y, Z>(
    initial_monitor_proxy_id: String,
    vgg_event: VggEvent,
) -> Result<(), NanoServiceError>
where
    X: SendMonitorRequest
       + GetRedisConnection
       + CacheVggAccount
       + GetVggAccount
       + DeleteVggAccount
       + SendVggCheckoutPost,
    Y: GetConfigVariable,
    Z: ExtractMonitorInfoVgg,
{
    // --- config -> intervals/thresholds ---
    let polling_interval_millis: u32 = Y::get_config_variable("VGG_POLLING_INTERVAL_MILLISECONDS".to_string())?
        .trim()
        .parse()
        .map_err(|e| NanoServiceError::new(
            format!("Failure parsing vgg polling interval to u32 - {}", e),
            NanoServiceErrorStatus::BadRequest,
        ))?;

    // "At most every 2 seconds" - enforce a minimum spacing of 2s between starts
    let every = Duration::from_millis(u64::from(polling_interval_millis)).max(Duration::from_millis(2000));

    let wreq_err_threshold: u32 = Y::get_config_variable("VGG_WREQ_ERROR_THRESHOLD".to_string())?
        .trim()
        .parse()
        .map_err(|e| NanoServiceError::new(
            format!("Failure parsing vgg wreq error threshold to u32 - {}", e),
            NanoServiceErrorStatus::BadRequest,
        ))?;

    // --- per-task mutable state ---
    let mut wreq_state = build_wreq_client_dynamically::<Y>(&initial_monitor_proxy_id)?;
    let mut wreq_error_count: u32 = 0;
    bump_proxy_tracker();

    // --- fixed-delay loop: run -> handle -> sleep(every) ---
    loop {
        let res = monitor_task_logic::<X, Y, Z>(&vgg_event, &mut wreq_state).await;

        match res {
            Ok(_) => {
                // success policy; optionally reset counters
                wreq_error_count = 0;
            }
            Err(e) => {
                e.log();

                if e.status == NanoServiceErrorStatus::WreqRequestError {
                    wreq_error_count = wreq_error_count.saturating_add(1);
                    if wreq_error_count >= wreq_err_threshold {
                        // rotate proxy/client
                        let current_proxy_usage = get_current_proxy_number();
                        let new_proxy_id = format!("monitor_proxy_{}", current_proxy_usage + 1);
                        let new_proxy = get_monitor_proxy::<Y>(&new_proxy_id)?;
                        bump_proxy_tracker();

                        tracing::error!(
                            error_wreq_state = ?wreq_state,
                            new_proxy_id = new_proxy_id,
                            new_proxy = new_proxy,
                            "Rotating proxy/client - wreq error limit exceeded"
                        );

                        wreq_state = build_wreq_client_dynamically::<Y>(&new_proxy)?;
                        wreq_error_count = 0;
                    }
                }
            }
        }

        // enforce "no more often than every 2s"
        sleep(every).await;
    }
}
