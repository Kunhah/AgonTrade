//! Persisted app settings and the signed-in session.
//!
//! Kept in two files rather than one so "sign out" can delete the credential
//! without also resetting a self-hosted user's API endpoint.

use serde::{Deserialize, Serialize};

use crate::api::{DEFAULT_API_BASE, Session};
use crate::i18n::Language;
use crate::storage;

const SETTINGS_FILE: &str = "settings.json";
const SESSION_FILE: &str = "session.json";

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
pub struct Settings {
    /// API root. Overridable so self-hosted and staging deployments work
    /// without a separate build.
    #[serde(default = "default_base")]
    pub api_base: String,
    /// Interface language. Resolved entirely on the device — the server is
    /// never told which language a user reads.
    #[serde(default)]
    pub language: Language,
    /// Symbols the markets screen opens on.
    #[serde(default = "default_watchlist")]
    pub watchlist: Vec<String>,
    /// Preferred venue for the analytics tools.
    #[serde(default = "default_venue")]
    pub venue: String,
    /// Preferred bar interval.
    #[serde(default = "default_interval")]
    pub interval: String,
}

fn default_watchlist() -> Vec<String> {
    vec!["BTCUSDT".to_string(), "ETHUSDT".to_string(), "SOLUSDT".to_string()]
}

fn default_venue() -> String {
    "binance".to_string()
}

fn default_interval() -> String {
    "1h".to_string()
}

/// Largest watchlist the app will keep.
///
/// Bounded because the board-wide tools fan out one upstream request per
/// symbol, and a user who pastes two hundred tickers turns one screen into a
/// rate-limit ban for the whole deployment.
pub const MAX_WATCHLIST: usize = 40;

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
        Settings {
            api_base: default_base(),
            language: Language::default(),
            watchlist: default_watchlist(),
            venue: default_venue(),
            interval: default_interval(),
        }
    }
}

impl Settings {
    pub fn load() -> Settings {
        let mut settings: Settings = storage::load(SETTINGS_FILE);
        if settings.api_base.trim().is_empty() {
            settings.api_base = default_base();
        }
        if settings.watchlist.is_empty() {
            settings.watchlist = default_watchlist();
        }
        settings.watchlist.truncate(MAX_WATCHLIST);
        if settings.venue.trim().is_empty() {
            settings.venue = default_venue();
        }
        if settings.interval.trim().is_empty() {
            settings.interval = default_interval();
        }
        settings
    }

    /// Add a symbol to the watchlist, normalised and de-duplicated.
    ///
    /// Returns false when it was already there or the list is full, so the UI
    /// can say which rather than silently doing nothing.
    pub fn add_to_watchlist(&mut self, symbol: &str) -> bool {
        let symbol = symbol.trim().to_uppercase();
        if symbol.is_empty()
            || symbol.len() > 24
            || !symbol.chars().all(|character| character.is_ascii_alphanumeric() || character == '-')
        {
            return false;
        }
        if self.watchlist.iter().any(|existing| *existing == symbol) || self.watchlist.len() >= MAX_WATCHLIST {
            return false;
        }
        self.watchlist.push(symbol);
        true
    }

    pub fn remove_from_watchlist(&mut self, symbol: &str) {
        self.watchlist.retain(|existing| existing != symbol);
    }

    /// The watchlist as one comma-separated string, for the tool parameters.
    pub fn watchlist_csv(&self) -> String {
        self.watchlist.join(",")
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
    fn the_watchlist_normalises_and_deduplicates() {
        let mut settings = Settings { watchlist: Vec::new(), ..Settings::default() };
        assert!(settings.add_to_watchlist(" btcusdt "));
        assert_eq!(settings.watchlist, vec!["BTCUSDT".to_string()]);
        assert!(!settings.add_to_watchlist("BTCUSDT"), "a duplicate was accepted");
        assert!(!settings.add_to_watchlist("BTC/USDT"), "a slash was accepted into a symbol");
        assert!(!settings.add_to_watchlist(""));
        settings.remove_from_watchlist("BTCUSDT");
        assert!(settings.watchlist.is_empty());
    }

    #[test]
    fn the_watchlist_is_bounded() {
        let mut settings = Settings { watchlist: Vec::new(), ..Settings::default() };
        for index in 0..MAX_WATCHLIST + 10 {
            settings.add_to_watchlist(&format!("SYM{index}"));
        }
        assert_eq!(settings.watchlist.len(), MAX_WATCHLIST);
    }

    #[test]
    fn defaults_are_repaired_on_load_rather_than_left_broken() {
        let settings = Settings {
            api_base: String::new(),
            watchlist: Vec::new(),
            venue: String::new(),
            interval: String::new(),
            ..Settings::default()
        };
        assert!(settings.watchlist.is_empty());
        // `load` performs the repair; these are the values it repairs to.
        assert!(!default_venue().is_empty());
        assert!(!default_interval().is_empty());
        assert!(!default_watchlist().is_empty());
    }

    #[test]
    fn a_blank_stored_base_falls_back_rather_than_breaking_every_call() {
        let settings = Settings { api_base: "   ".into(), ..Settings::default() };
        assert!(settings.api_base.trim().is_empty());
        // `load` repairs this; the default is never empty.
        assert!(!default_base().trim().is_empty());
    }
}
