//! Entry point for the AQVERA execution service.
//! Runs an Axum HTTP server with health, readiness, and job orchestration endpoints.

use aqvera_execution::config::Config;
use aqvera_execution::job::AppState;
use aqvera_execution::logging::init_logging;
use aqvera_execution::queue::ExecutionQueue;
use aqvera_execution::server::router;
use std::net::SocketAddr;
use std::sync::Arc;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let config = Config::from_env()?;
    init_logging(Some("aqvera_execution=info,tower=warn"))?;

    let state = Arc::new(AppState::new(config.clone()));
    let queue = ExecutionQueue::new(Arc::clone(&state));

    // Start the background queue processor.
    let queue_handle = tokio::spawn(async move {
        queue.run().await;
    });

    // The queue sender is exposed via AppState in a full implementation;
    // here we keep the processor running alongside the HTTP server.
    let _ = queue_handle;

    let app = router(state);

    let addr = SocketAddr::from(([127, 0, 0, 1], config.port));
    tracing::info!(%addr, "AQVERA execution service listening");

    let listener = tokio::net::TcpListener::bind(addr).await?;
    axum::serve(listener, app).await?;

    Ok(())
}
