mod core;
mod llm;
mod security;

use std::{env, net::SocketAddr, sync::Arc};

use anyhow::{Context, Result};
use axum::{
    extract::State,
    http::StatusCode,
    response::IntoResponse,
    routing::{get, post},
    Json, Router,
};
use serde::{Deserialize, Serialize};
use tokio::io::{self, AsyncBufReadExt};
use tokio::sync::Mutex;
use tower_http::cors::{AllowOrigin, CorsLayer};

use crate::core::agent::ChatAgent;

#[tokio::main]
async fn main() -> Result<()> {
    dotenvy::dotenv().ok();

    if env::var("AGENT_MODE").as_deref() == Ok("cli") {
        return run_cli().await;
    }

    run_http().await
}

#[derive(Clone)]
struct AppState {
    agent: Arc<Mutex<Option<ChatAgent>>>,
    init_error: Option<String>,
}

#[derive(Debug, Deserialize)]
struct ChatRequest {
    message: String,
}

#[derive(Debug, Serialize)]
struct ChatResponse {
    reply: String,
}

#[derive(Debug, Serialize)]
struct ErrorResponse {
    error: String,
}

async fn run_http() -> Result<()> {
    let (agent, init_error) = match ChatAgent::from_env() {
        Ok(agent) => (Some(agent), None),
        Err(err) => {
            eprintln!("EpochalQuant agent started without LLM provider: {err}");
            (None, Some(err.to_string()))
        }
    };
    let state = AppState {
        agent: Arc::new(Mutex::new(agent)),
        init_error,
    };

    let app = Router::new()
        .route("/health", get(|| async { "ok" }))
        .route("/chat", post(chat_handler))
        .layer(build_cors_layer())
        .with_state(state);

    let port = env::var("PORT").unwrap_or_else(|_| "3000".to_string());
    let addr: SocketAddr = format!("0.0.0.0:{port}")
        .parse()
        .context("invalid PORT for agent")?;
    let listener = tokio::net::TcpListener::bind(addr)
        .await
        .context("failed to bind agent HTTP listener")?;

    println!("EpochalQuant agent listening on http://{addr}");
    axum::serve(listener, app)
        .await
        .context("agent HTTP server failed")
}

async fn chat_handler(
    State(state): State<AppState>,
    Json(payload): Json<ChatRequest>,
) -> impl IntoResponse {
    let message = payload.message.trim().to_string();
    if message.is_empty() {
        return (
            StatusCode::BAD_REQUEST,
            Json(ErrorResponse {
                error: "Message is required.".to_string(),
            }),
        )
            .into_response();
    }

    let mut agent = state.agent.lock().await;
    let Some(agent) = agent.as_mut() else {
        return (
            StatusCode::SERVICE_UNAVAILABLE,
            Json(ErrorResponse {
                error: state
                    .init_error
                    .clone()
                    .unwrap_or_else(|| "Agent LLM provider is not configured.".to_string()),
            }),
        )
            .into_response();
    };

    match agent.handle(message).await {
        Ok(reply) => (StatusCode::OK, Json(ChatResponse { reply })).into_response(),
        Err(err) => {
            eprintln!("Agent failed to answer: {err}");
            (
                StatusCode::BAD_GATEWAY,
                Json(ErrorResponse {
                    error: "Agent failed to answer.".to_string(),
                }),
            )
                .into_response()
        }
    }
}

/// Builds the CORS layer from the `AGENT_CORS_ALLOWED_ORIGINS` env var (comma-separated list of
/// exact origins). If the var is unset or empty the layer denies all cross-origin browser
/// requests, which is the safe default for a financial-support chatbot; backend/CLI callers are
/// unaffected because they don't send an `Origin` header.
fn build_cors_layer() -> CorsLayer {
    let allowed = env::var("AGENT_CORS_ALLOWED_ORIGINS").unwrap_or_default();
    let origins: Vec<_> = allowed
        .split(',')
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .filter_map(|s| match s.parse() {
            Ok(origin) => Some(origin),
            Err(e) => {
                eprintln!("Ignoring invalid AGENT_CORS_ALLOWED_ORIGINS entry {s:?}: {e}");
                None
            }
        })
        .collect();

    if origins.is_empty() {
        eprintln!(
            "AGENT_CORS_ALLOWED_ORIGINS is not set; CORS will reject all cross-origin browser requests. \
             Set it to a comma-separated origin list (e.g. https://app.example.com) to allow frontends."
        );
        CorsLayer::new()
    } else {
        CorsLayer::new().allow_origin(AllowOrigin::list(origins))
    }
}

async fn run_cli() -> Result<()> {
    let mut agent = ChatAgent::from_env().context("failed to initialize chat agent")?;

    let stdin = io::BufReader::new(io::stdin());
    let mut lines = stdin.lines();

    println!("Chat started. Type 'exit' to quit.");

    while let Some(line) = lines.next_line().await? {
        let input = line.trim().to_string();
        if input.eq_ignore_ascii_case("exit") {
            break;
        }
        if input.is_empty() {
            continue;
        }

        let provider = agent.router.route(&input);
        let reply = agent.handle(input).await?;
        println!("[{}] {}\n", provider.name(), reply);
    }

    Ok(())
}
