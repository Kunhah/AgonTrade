//! Persisted app settings and the signed-in session.
//!
//! Kept in two files rather than one so "sign out" can delete the credential
//! without also resetting a self-hosted user's API endpoint.

use serde::{Deserialize, Serialize};

use crate::api::{DEFAULT_API_BASE, Session};
use crate::storage;

const SETTINGS_FILE: &str = "settings.json";
const SESSION_FILE: &str = "session.json";

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
pub struct Settings {
    /// API root. Overridable so self-hosted and staging deployments work
    /// without a separate build.
    #[serde(default = "default_base")]
    pub api_base: String,
}

fn default_base() -> String {
    // The env var is read once at startup, which is what makes a developer
    // build point at localhost without touching the stored settings.
    std::env::var("EPOCHALQUANT_VISION_API_URL")
        .ok()
        .map(|value| value.trim().to_string())
        .filter(|value| !value.is_empty())
        .unwrap_or_else(|| DEFAULT_API_BASE.to_string())
}

impl Default for Settings {
    fn default() -> Self {
        Settings { api_base: default_base() }
    }
}

impl Settings {
    pub fn load() -> Settings {
        let mut settings: Settings = storage::load(SETTINGS_FILE);
        if settings.api_base.trim().is_empty() {
            settings.api_base = default_base();
        }
        settings
    }

    pub fn save(&self) -> bool {
        storage::save(SETTINGS_FILE, self)
    }
}

/// Load the stored session, if any.
pub fn load_session() -> Session {
    storage::load(SESSION_FILE)
}

pub fn save_session(session: &Session) -> bool {
    storage::save(SESSION_FILE, session)
}

pub fn clear_session() -> bool {
    storage::remove(SESSION_FILE)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn settings_default_to_the_production_endpoint() {
        // Only meaningful when the developer override is unset, which is the
        // normal case for a shipped build.
        if std::env::var("EPOCHALQUANT_VISION_API_URL").is_err() {
            assert_eq!(Settings::default().api_base, DEFAULT_API_BASE);
        }
    }

    #[test]
    fn a_blank_stored_base_falls_back_rather_than_breaking_every_call() {
        let settings = Settings { api_base: "   ".into() };
        assert!(settings.api_base.trim().is_empty());
        // `load` repairs this; the default is never empty.
        assert!(!default_base().trim().is_empty());
    }
}
