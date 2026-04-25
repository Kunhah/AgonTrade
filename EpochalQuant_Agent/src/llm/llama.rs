// src/llm/llama_server.rs

use crate::llm::base::{Llm, Message};
use async_trait::async_trait;
use reqwest::Client;
use serde_json::json;

pub struct LlamaServerLLM {
    client: Client,
    pub endpoint: String,
}

impl LlamaServerLLM {
    pub fn new(endpoint: Option<String>) -> Self {
        Self {
            client: Client::new(),
            endpoint: endpoint.unwrap_or_else(|| "http://127.0.0.1:8080".to_string()),
        }
    }

    fn build_prompt(&self, messages: &[Message]) -> String {
        let mut prompt = String::from("<s>");
        prompt.push_str(
            &messages
                .iter()
                .map(|m| match m.role.as_str() {
                    "system" => format!(" <|system|>\n{}\n", m.content),
                    "user" => format!(" <|user|>\n{}\n", m.content),
                    "assistant" => format!(" <|assistant|>\n{}\n", m.content),
                    _ => format!(" {}\n", m.content),
                })
                .collect::<Vec<_>>()
                .join("\n"),
        );
        prompt
    }
}

#[async_trait]
impl Llm for LlamaServerLLM {
    async fn chat(&self, messages: &[Message]) -> anyhow::Result<String> {
        // Changed from Vec<Message> to &[Message]
        let prompt = self.build_prompt(messages); // Now passing slice directly

        let res = self
            .client
            .post(format!("{}/completion", self.endpoint))
            .json(&json!({
                "prompt": prompt,
                "n_predict": 512,
                "temperature": 0.9,
                "top_p": 0.95,
                "stop": ["<|user|>", "<|assistant|>"]
            }))
            .send()
            .await?
            .json::<serde_json::Value>()
            .await?;

        let content = res["content"].as_str().unwrap_or("").trim().to_string();

        Ok(content)
    }

    fn name(&self) -> &str {
        "llama-server"
    }
}
