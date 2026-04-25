use std::sync::Arc;

use crate::llm::base::Llm;

pub struct LlmRouter {
    default: Arc<dyn Llm>,
    uncensored: Arc<dyn Llm>,
    llama: Option<Arc<dyn Llm>>,
}

impl LlmRouter {
    pub fn new(
        default: Arc<dyn Llm>,
        uncensored: Arc<dyn Llm>,
        llama: Option<Arc<dyn Llm>>,
    ) -> Self {
        Self {
            default,
            uncensored,
            llama,
        }
    }

    pub fn route(&self, input: &str) -> Arc<dyn Llm> {
        let lower = input.to_ascii_lowercase();
        if lower.contains("local") || lower.contains("llama") {
            if let Some(llama) = &self.llama {
                return Arc::clone(llama);
            }
        }
        if lower.contains("uncensored") || lower.contains("openrouter") {
            return Arc::clone(&self.uncensored);
        }
        Arc::clone(&self.default)
    }

    pub fn candidates(&self, input: &str) -> Vec<Arc<dyn Llm>> {
        let preferred = self.route(input);
        let mut providers = vec![
            preferred,
            Arc::clone(&self.default),
            Arc::clone(&self.uncensored),
        ];
        if let Some(llama) = &self.llama {
            providers.push(Arc::clone(llama));
        }

        let mut names = Vec::new();
        providers.retain(|provider| {
            let name = provider.name().to_string();
            if names.iter().any(|seen| seen == &name) {
                false
            } else {
                names.push(name);
                true
            }
        });

        providers
    }
}
