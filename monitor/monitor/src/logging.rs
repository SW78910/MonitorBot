use std::{fs, sync::OnceLock};
use tracing_appender::rolling;
use tracing_subscriber::{fmt, layer::SubscriberExt, util::SubscriberInitExt, EnvFilter};
use kernel::utils::errors::{NanoServiceError, NanoServiceErrorStatus};
use kernel::utils::config::GetConfigVariable;


static INIT: OnceLock<()> = OnceLock::new();

/// This initialises logging for our app.
/// 
/// Usage - in main.rs -
/// ```
/// crate::logging::init_live_logging::<EnvConfig>();
/// tracing::info!("app starting");
/// ```
pub fn init_live_logging<C: GetConfigVariable>() -> Result<(), NanoServiceError> {
    if INIT.get().is_some() {
        return Ok(());
    }

    let filter = EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info"));
    let stdout_layer = fmt::layer().with_target(true).compact();

    let log_dir = C::get_config_variable("RUST_MONITOR_LOG_DIR".to_string())?;
    fs::create_dir_all(&log_dir).map_err(|e| {
        NanoServiceError::new(
            format!("failed to create RUST_MONITOR_LOG_DIR '{}': {e}", log_dir),
            NanoServiceErrorStatus::Unknown,
        )
    })?;

    let file_layer = fmt::layer()
        .with_target(true)
        .compact()
        .with_writer(rolling::daily(&log_dir, "rust_monitor.log"));

    tracing_subscriber::registry()
        .with(filter)
        .with(stdout_layer)
        .with(file_layer)
        .try_init()
        .map_err(|e| NanoServiceError::new(format!("tracing init failed: {e}"), NanoServiceErrorStatus::Unknown))?;

    INIT.set(()).ok();
    Ok(())
}


#[cfg(test)]
static TEST_INIT: OnceLock<()> = OnceLock::new();

#[cfg(test)]
/// This is used to initialise logging for tests.
/// 
/// Usage - at the top of a test do the below - 
/// ```a
/// crate::logging::init_test_logging();   
/// tracing::info!("hello from test")
/// ```
/// 
/// On top of this you must then also run your tests with the below -
/// `RUST_LOG=my_crate=trace cargo test -- --nocapture`
pub fn init_test_logging() {
    if TEST_INIT.get().is_some() {
        return;
    }

    let filter = EnvFilter::try_from_default_env()
        .unwrap_or_else(|_| EnvFilter::new("trace"));

    // Install a test-friendly subscriber (stdout captured by the harness)
    let _ = tracing_subscriber::registry()
        .with(filter)
        .with(fmt::layer().with_test_writer().with_target(true).compact())
        .try_init(); // ignore AlreadySet errors if something raced

    let _ = TEST_INIT.set(());
}