use crate::cpu_traits::trait_definitions::ExtractMonitorInfoVgg;
use crate::io_traits::trait_definitions::{
    CacheVggAccount, DeleteVggAccount, GetRedisConnection, 
    GetVggAccount, SendMonitorRequest, SendVggCheckoutPost
};
use kernel::events::VggEvent;
use kernel::{
    utils::errors::{
        NanoServiceError,
        NanoServiceErrorStatus,
    },
    utils::config::GetConfigVariable,
};
use dal::snapshot::{
    get_vgg_events,
    get_monitor_proxy,
    get_monitor_proxies_index
};
use tokio::{
    task::JoinHandle,
    time::{self, Duration, sleep},
};


/// This sets up all our tokio monitor tasks for polling.
pub async fn setup_monitor_tasks<X, Y, Z>() -> Result<(), NanoServiceError> 
where 
    X: SendMonitorRequest + GetRedisConnection + CacheVggAccount + GetVggAccount + DeleteVggAccount + SendVggCheckoutPost,
    Y: GetConfigVariable,
    Z: ExtractMonitorInfoVgg,
{
    // Create a zipped iterator of references to event and proxy index.
    let events_to_monitor = get_vgg_events::<Y>()?;
    let proxies_index = get_monitor_proxies_index::<Y>()?;

    if proxies_index.len() < events_to_monitor.len() {
        return Err(NanoServiceError::new(
            format!("Error spawning monitor tasks - not enough proxies to match events"),
            NanoServiceErrorStatus::BadRequest,
        ));
    }

    for (event, proxy) in events_to_monitor.iter().zip(proxies_index.iter()) {
        // let handle= tokio::spawn(monitor_task_actor::<X, Y, Z>(proxy, event));
    };

    Ok(())
}

