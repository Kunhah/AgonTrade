use anyhow::{anyhow, Context, Result};
use async_trait::async_trait;
use reqwest::Client;
use serde::Deserialize;
use serde_json::json;

use crate::llm::base::{Llm, Message};

const DEFAULT_MODEL: &str = "openrouter/auto";
const CHAT_COMPLETIONS_URL: &str = "https://openrouter.ai/api/v1/chat/completions";

pub struct OpenRouterLlm {
    api_key: String,
    model: String,
    client: Client,
}

impl OpenRouterLlm {
    pub fn new(api_key: String, model: Option<String>) -> Self {
        Self {
            api_key,
            model: model.unwrap_or_else(|| DEFAULT_MODEL.to_string()),
            client: Client::new(),
        }
    }
}

#[derive(Debug, Deserialize)]
struct ChatCompletionResponse {
    choices: Vec<Choice>,
}

#[derive(Debug, Deserialize)]
struct Choice {
    message: AssistantMessage,
}

#[derive(Debug, Deserialize)]
struct AssistantMessage {
    content: String,
}

#[async_trait]
impl Llm for OpenRouterLlm {
    async fn chat(&self, messages: &[Message]) -> Result<String> {
        let response = self
            .client
            .post(CHAT_COMPLETIONS_URL)
            .bearer_auth(&self.api_key)
            .header("HTTP-Referer", "https://localhost")
            .header("X-Title", "smallbratt")
            .json(&json!({
                "model": self.model,
                "messages": messages,
                "temperature": 0.95
            }))
            .send()
            .await
            .context("failed to send request to OpenRouter")?;

        if !response.status().is_success() {
            let status = response.status();
            let body = response.text().await.unwrap_or_default();
            anyhow::bail!("OpenRouter returned {status}: {body}");
        }

        let body = response
            .json::<ChatCompletionResponse>()
            .await
            .context("failed to decode OpenRouter response")?;

        let content = body
            .choices
            .into_iter()
            .next()
            .map(|choice| choice.message.content)
            .ok_or_else(|| anyhow!("OpenRouter response did not contain a completion"))?;

        Ok(content)
    }

    fn name(&self) -> &str {
        "openrouter"
    }
}
