use crate::cpu_traits::trait_definitions::ExtractMonitorInfoVgg;
use crate::io_traits::trait_definitions::{
    CacheVggAccount, DeleteVggAccount, GetRedisConnection, 
    GetVggAccount, SendMonitorRequest, SendVggCheckoutPost
};
use crate::monitor_stock::vgg::actor_system::async_task_actor::vgg_monitor_task_actor;
use kernel::{
    utils::errors::{
        NanoServiceError,
        NanoServiceErrorStatus,
    },
    utils::config::GetConfigVariable,
};
use dal::snapshot::{
    get_vgg_events,
    get_monitor_proxies_index
};
use tokio::time::{sleep, Duration};
use rand::Rng as _;


/// This sets up all our tokio monitor tasks for polling.
pub async fn spawn_and_detach<X, Y, Z>() -> Result<(), NanoServiceError>
where
    X: SendMonitorRequest + GetRedisConnection + CacheVggAccount + GetVggAccount + DeleteVggAccount + SendVggCheckoutPost + 'static,
    Y: GetConfigVariable + 'static,
    Z: ExtractMonitorInfoVgg + 'static,
{
    let events = get_vgg_events::<Y>()?;
    let proxies = get_monitor_proxies_index::<Y>()?;

    // Old logic - 1:1 proxy for event
    // if proxies.len() < events.len() {
    //     return Err(NanoServiceError::new(
    //         "Error spawning monitor tasks - not enough proxies to match events".to_string(),
    //         NanoServiceErrorStatus::BadRequest,
    //     ));
    // }
    // for (event, proxy_id) in events.into_iter().zip(proxies.into_iter()) {

    // We do throw if proxies are empty however
    if proxies.len() < events.len() {
        return Err(NanoServiceError::new(
             "Error spawning monitor tasks - no proxies found".to_string(),
             NanoServiceErrorStatus::BadRequest,
        ));
    }
    tracing::warn!(
        event_count = %events.len(),
        "Preparing to monitor events"
    );

    // New logic is we allow (much) less proxies than events 
    // Use round robin to evenly distribute proxies to events
    for (event, proxy_id) in events.into_iter().zip(proxies.iter().cycle().clone()) {

        let proxy_id = proxy_id.to_string();
        let event = event.clone(); // requires VggEvent: Clone

        tokio::spawn(async move {
            // small optional jitter
            let jitter_ms = rand::rng().random_range(0..300);
            if jitter_ms > 0 { sleep(Duration::from_millis(jitter_ms)).await; }

            // capture once for structured logs (no borrowing across .await)
            let event_url = event.url.clone();

            for attempt in 1..=3 {
                match vgg_monitor_task_actor::<X, Y, Z>(proxy_id.clone(), event.clone()).await {
                    Ok(()) => {
                        tracing::warn!(%event_url, "monitor actor exited cleanly (unexpected)");
                        break;
                    }
                    Err(e) => {
                        e.log();
                        if attempt == 3 {
                            tracing::error!(%event_url, attempt, "monitor actor failed to start after 3 attempts; giving up");
                        } else {
                            tracing::warn!(%event_url, attempt, "monitor actor failed to start; retrying...");
                        }
                    }
                }
            }
        });
    }

    Ok(())
}


