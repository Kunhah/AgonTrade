//! On-device history of past readings.
//!
//! Results only. The photo that produced a reading is never stored — not here,
//! not anywhere — so history is a list of numbers, and deleting the app deletes
//! all of it. Nothing in this file talks to the network.

use serde::{Deserialize, Serialize};

use crate::api::{AnalyzeResponse, ChartReading, PatternReport, ScannerReport, TradePlan};
use crate::storage;

const HISTORY_FILE: &str = "readings.json";

/// How many readings to keep. Enough to look back over a session's work,
/// bounded so the file stays small on a phone.
pub const HISTORY_LIMIT: usize = 50;

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Entry {
    /// Local time the reading was taken, already formatted — the app has no
    /// reason to keep a timestamp it would only ever render.
    #[serde(default)]
    pub taken_at: String,
    #[serde(default)]
    pub reading: ChartReading,
    #[serde(default)]
    pub scanner: ScannerReport,
    /// Defaulted rather than required, so a history file written by an older
    /// build still loads instead of the whole list disappearing.
    #[serde(default)]
    pub patterns: PatternReport,
    #[serde(default)]
    pub plan: TradePlan,
}

impl Entry {
    /// One-line label for the history list.
    pub fn label(&self) -> String {
        let symbol = self
            .reading
            .symbol
            .clone()
            .filter(|value| !value.is_empty())
            .unwrap_or_else(|| "Unlabelled chart".to_string());
        match &self.reading.timeframe {
            Some(timeframe) if !timeframe.is_empty() => format!("{symbol} · {timeframe}"),
            _ => symbol,
        }
    }
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct History {
    #[serde(default)]
    pub entries: Vec<Entry>,
}

impl History {
    pub fn load() -> History {
        let mut history: History = storage::load(HISTORY_FILE);
        // Defend against a file written by a future version with a larger cap.
        history.entries.truncate(HISTORY_LIMIT);
        history
    }

    /// Add a reading to the front, evicting the oldest past the cap.
    pub fn push(&mut self, response: &AnalyzeResponse, taken_at: String) {
        self.entries.insert(
            0,
            Entry {
                taken_at,
                reading: response.reading.clone(),
                scanner: response.scanner.clone(),
                patterns: response.patterns.clone(),
                plan: response.plan.clone(),
            },
        );
        self.entries.truncate(HISTORY_LIMIT);
        self.persist();
    }

    /// Replace the newest entry after a re-scan with prices.
    ///
    /// Takes all four pieces, not just the scanner report: calibration changes
    /// what every level in the pattern layer and the plan *means*, so leaving
    /// the old ones next to a rescaled indicator panel would show two price
    /// bases on one screen.
    pub fn update_latest(
        &mut self,
        reading: ChartReading,
        scanner: ScannerReport,
        patterns: PatternReport,
        plan: TradePlan,
    ) {
        if let Some(entry) = self.entries.first_mut() {
            entry.reading = reading;
            entry.scanner = scanner;
            entry.patterns = patterns;
            entry.plan = plan;
            self.persist();
        }
    }

    pub fn clear(&mut self) {
        self.entries.clear();
        storage::remove(HISTORY_FILE);
    }

    fn persist(&self) {
        storage::save(HISTORY_FILE, self);
    }
}

/// Current local time, formatted for display.
pub fn now_label() -> String {
    chrono::Local::now().format("%Y-%m-%d %H:%M").to_string()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::api::ExtractedBar;

    fn response(symbol: &str, bars: usize) -> AnalyzeResponse {
        AnalyzeResponse {
            reading: ChartReading {
                symbol: Some(symbol.to_string()),
                timeframe: Some("1h".to_string()),
                bars: (0..bars).map(|index| ExtractedBar { index, ..ExtractedBar::default() }).collect(),
                ..ChartReading::default()
            },
            scanner: ScannerReport { bars_used: bars, ..ScannerReport::default() },
            ..AnalyzeResponse::default()
        }
    }

    #[test]
    fn newest_reading_comes_first() {
        let mut history = History::default();
        history.entries.insert(0, Entry { taken_at: "old".into(), ..Entry::default() });
        history.push(&response("BTCUSDT", 40), "new".into());
        assert_eq!(history.entries[0].taken_at, "new");
        assert_eq!(history.entries[1].taken_at, "old");
    }

    #[test]
    fn history_is_capped() {
        let mut history = History::default();
        for index in 0..HISTORY_LIMIT + 20 {
            history.push(&response("BTCUSDT", 40), format!("t{index}"));
        }
        assert_eq!(history.entries.len(), HISTORY_LIMIT);
        // The cap must drop the oldest, not the newest.
        assert_eq!(history.entries[0].taken_at, format!("t{}", HISTORY_LIMIT + 19));
    }

    #[test]
    fn updating_the_latest_entry_replaces_only_it() {
        let mut history = History::default();
        history.push(&response("ETHUSDT", 30), "first".into());
        history.push(&response("BTCUSDT", 40), "second".into());
        let mut reading = history.entries[0].reading.clone();
        reading.price_basis = "absolute".into();
        history.update_latest(
            reading,
            ScannerReport { bars_used: 99, ..ScannerReport::default() },
            PatternReport::default(),
            TradePlan::default(),
        );
        assert_eq!(history.entries[0].scanner.bars_used, 99);
        assert_eq!(history.entries[1].scanner.bars_used, 30);
    }

    #[test]
    fn updating_an_empty_history_is_a_no_op() {
        let mut history = History::default();
        history.update_latest(
            ChartReading::default(),
            ScannerReport::default(),
            PatternReport::default(),
            TradePlan::default(),
        );
        assert!(history.entries.is_empty());
    }

    #[test]
    fn labels_degrade_gracefully_without_a_symbol() {
        let entry = Entry::default();
        assert_eq!(entry.label(), "Unlabelled chart");
        let labelled = Entry {
            reading: ChartReading {
                symbol: Some("BTCUSDT".into()),
                timeframe: Some("4h".into()),
                ..ChartReading::default()
            },
            ..Entry::default()
        };
        assert_eq!(labelled.label(), "BTCUSDT · 4h");
        let no_timeframe = Entry {
            reading: ChartReading { symbol: Some("SOLUSDT".into()), ..ChartReading::default() },
            ..Entry::default()
        };
        assert_eq!(no_timeframe.label(), "SOLUSDT");
    }

    #[test]
    fn clearing_empties_the_list() {
        let mut history = History::default();
        history.push(&response("BTCUSDT", 40), "t".into());
        history.clear();
        assert!(history.entries.is_empty());
    }
}
