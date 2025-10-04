mod logging;
mod io_traits;
mod monitor_stock;
mod html_parser;
mod cpu_traits;

use monitor_stock::vgg::actor_system::spawn_monitor_tasks::spawn_and_detach;
use kernel::utils::config::EnvConfig;
use io_traits::trait_definitions::IoDescriptor;
use cpu_traits::trait_definitions::CpuDescriptor;


#[tokio::main(worker_threads = 64)]
async fn main() {
    // Initialize logging using EnvConfig (implements GetConfigVariable).
    // If this fails, we have no subscriber yet, so print to stderr and exit.
    if let Err(e) = logging::init_live_logging::<EnvConfig>() {
        eprintln!("failed to init logging: {}", e);
        std::process::exit(1);
    }
    
    if let Err(e) = spawn_and_detach::<IoDescriptor, EnvConfig, CpuDescriptor>().await {
        e.log();                  
        std::process::exit(1);      
    };

    tracing::info!("Monitor actors spawned (detached). Press Ctrl-C to exit.");

    // Keep runtime alive, tasks run in the background
    if let Err(sig_err) = tokio::signal::ctrl_c().await {
        tracing::error!("failed to listen for shutdown signal: {sig_err}");
    }

    tracing::info!("shutdown signal received; exiting (detached tasks will be dropped).");    
}
