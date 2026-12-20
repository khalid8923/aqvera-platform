//! Structured logging configuration using tracing.

use tracing_subscriber::{fmt, EnvFilter};
use tracing::subscriber::set_global_default;

pub fn init_logging(env_filter: Option<&str>) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let filter = EnvFilter::try_from_env("AQVERA_EXECUTION_LOG")
        .unwrap_or_else(|_| EnvFilter::new(env_filter.unwrap_or("info")));

    fmt()
        .with_env_filter(filter)
        .with_target(true)
        .with_thread_ids(true)
        .json()
        .init();

    Ok(())
}
