use std::sync::Once;
use tracing_subscriber::{fmt, EnvFilter};

static START: Once = Once::new();

/// This initialises logging for our app.
/// 
/// Usage - in main.rs -
/// ```
/// crate::logging::init_live_logging();
/// tracing::info!("app starting");
/// ```
pub fn init_live_logging() {
    START.call_once(|| {
        let filter = EnvFilter::try_from_default_env()
            .unwrap_or_else(|_| EnvFilter::new("info"));
        fmt().with_env_filter(filter).with_target(true).compact().init();
    });
}

#[cfg(test)]
/// This is used to initialise logging for tests.
/// 
/// Usage - at the top of a test do the below - 
/// ```
/// crate::logging::init_test_logging();   
/// tracing::info!("hello from test")
/// ```
/// 
/// On top of this you must then also run your tests with the below -
/// `RUST_LOG=my_crate=trace cargo test -- --nocapture`
pub fn init_test_logging() {
    START.call_once(|| {
        let filter = EnvFilter::try_from_default_env()
            .unwrap_or_else(|_| EnvFilter::new("trace"));
        fmt().with_env_filter(filter)
            .with_test_writer() // routes through the test harness
            .with_target(true)
            .compact()
            .init();
    });
}