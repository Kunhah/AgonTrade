//! Client for the market-analytics surface (`/api/market/*`).
//!
//! # Why this is mostly generic
//!
//! The backend exposes around forty analytics tools and it publishes a
//! **catalogue** of them at `/api/market/capabilities`. This module fetches
//! that catalogue and drives the app's navigation from it, rather than
//! hard-coding a tool list.
//!
//! That is not laziness, it is the only arrangement that works: a phone app
//! cannot be updated in lockstep with a server, so a hard-coded list means a
//! tool added on Tuesday is invisible until the user installs a new APK, and a
//! tool removed on Tuesday is a dead menu entry that returns 404. With the
//! catalogue driving the menu, both cases are correct without a release.
//!
//! The consequence is that responses are rendered generically, by
//! [`Rendered::from_value`], which turns any tool's JSON into scalars, tables
//! and notes. Three things are always lifted out of that treatment and shown
//! in fixed positions — `coverage`, `caveat` and provenance — because they are
//! the fields a reader most needs and least looks for.

use serde::{Deserialize, Serialize};
use serde_json::Value;

use crate::api::{ApiResult, Session};

// ---------------------------------------------------------------------------
// Catalogue
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Tool {
    #[serde(default)]
    pub key: String,
    #[serde(default)]
    pub label: String,
    /// API path, used verbatim. The app never builds one itself.
    #[serde(default)]
    pub path: String,
    /// `observed`, `derived` or `modelled`.
    #[serde(default)]
    pub provenance: String,
}

impl Tool {
    /// True when this tool needs a single symbol rather than a list.
    ///
    /// Derived from the path rather than declared, because the alternative is
    /// another field for the server to keep in sync with reality.
    pub fn is_per_symbol(&self) -> bool {
        !matches!(
            self.key.as_str(),
            "rsi_heatmap"
                | "ema_heatmap"
                | "funding_heatmap"
                | "funding_zscore"
                | "long_short"
                | "correlation"
                | "altcoin_index"
                | "onchain"
                | "sentiment"
                | "listings"
                | "trending"
                | "daily"
                | "weekly"
                | "alerts"
                | "orderflow_screener"
                | "oi_momentum"
                // The recorded-liquidation endpoints aggregate across a list,
                // and the whole point of them is the watchlist view.
                | "observed"
                | "leaderboard"
        )
    }

    /// Tools that take a POST body rather than a query string are opened in
    /// their own screen rather than the generic viewer.
    pub fn is_interactive(&self) -> bool {
        self.key == "position_size"
    }
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct ToolGroup {
    #[serde(default)]
    pub key: String,
    #[serde(default)]
    pub label: String,
    #[serde(default)]
    pub tools: Vec<Tool>,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct VenueInfo {
    #[serde(default)]
    pub key: String,
    #[serde(default)]
    pub derivatives: bool,
    #[serde(default)]
    pub note: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Catalogue {
    #[serde(default)]
    pub venues: Vec<VenueInfo>,
    #[serde(default)]
    pub intervals: Vec<String>,
    #[serde(default)]
    pub groups: Vec<ToolGroup>,
}

impl Catalogue {
    pub fn find(&self, key: &str) -> Option<&Tool> {
        self.groups.iter().flat_map(|group| group.tools.iter()).find(|tool| tool.key == key)
    }

    pub fn tool_count(&self) -> usize {
        self.groups.iter().map(|group| group.tools.len()).sum()
    }
}

// ---------------------------------------------------------------------------
// Requests
// ---------------------------------------------------------------------------

/// What the user has selected on the markets screen.
#[derive(Clone, Debug, PartialEq)]
pub struct ToolParams {
    pub symbols: String,
    pub venue: String,
    pub interval: String,
    pub side: String,
}

impl Default for ToolParams {
    fn default() -> Self {
        ToolParams {
            symbols: "BTCUSDT".to_string(),
            venue: "binance".to_string(),
            interval: "1h".to_string(),
            side: "long".to_string(),
        }
    }
}

impl ToolParams {
    /// Query string for a tool. Only the parameters the tool can use are sent,
    /// so a heatmap request does not carry a `side` the endpoint would ignore.
    pub fn query_for(&self, tool: &Tool) -> String {
        let mut parts: Vec<String> = Vec::new();
        let symbols = self.symbols.trim();
        if !symbols.is_empty() {
            let key = if tool.is_per_symbol() { "symbol" } else { "symbols" };
            let value = if tool.is_per_symbol() {
                symbols.split(',').next().unwrap_or(symbols).trim()
            } else {
                symbols
            };
            parts.push(format!("{key}={}", encode(value)));
        }
        if !self.venue.trim().is_empty() {
            parts.push(format!("venue={}", encode(self.venue.trim())));
        }
        if !self.interval.trim().is_empty() {
            parts.push(format!("interval={}", encode(self.interval.trim())));
        }
        if matches!(tool.key.as_str(), "stop_target" | "cascade") {
            parts.push(format!("side={}", encode(self.side.trim())));
        }
        if parts.is_empty() { String::new() } else { format!("?{}", parts.join("&")) }
    }
}

fn encode(value: &str) -> String {
    value
        .chars()
        .flat_map(|character| {
            if character.is_ascii_alphanumeric() || matches!(character, '-' | '_' | '.' | '~' | ',') {
                vec![character]
            } else {
                format!("%{:02X}", character as u32 as u8).chars().collect()
            }
        })
        .collect()
}

// ---------------------------------------------------------------------------
// Generic rendering
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Table {
    pub name: String,
    pub columns: Vec<String>,
    pub rows: Vec<Vec<String>>,
    /// True when rows were dropped to bound what a phone has to draw.
    pub truncated: bool,
}

/// A tool response, arranged for display.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Rendered {
    /// Short key/value readings.
    pub scalars: Vec<(String, String)>,
    /// Arrays of objects, as tables.
    pub tables: Vec<Table>,
    /// Arrays of plain values.
    pub lists: Vec<(String, Vec<String>)>,
    /// Long prose fields, shown last.
    pub notes: Vec<(String, String)>,
    /// Always shown, in a fixed place.
    pub caveat: Option<String>,
    pub coverage: Option<String>,
    /// True when any part of the response was `modelled` rather than measured.
    pub has_modelled: bool,
}

/// Rows past this are not drawn. A footprint can return hundreds of buckets and
/// a phone renders none of them usefully; the table says it was truncated
/// rather than silently ending.
const MAX_ROWS: usize = 40;

/// A string longer than this is prose, not a value, and belongs in `notes`.
const PROSE_LENGTH: usize = 90;

impl Rendered {
    pub fn from_value(value: &Value) -> Rendered {
        let mut out = Rendered::default();
        let Some(object) = value.as_object() else {
            return out;
        };

        out.caveat = object.get("caveat").and_then(Value::as_str).map(str::to_string);
        out.coverage = object
            .get("coverage")
            .and_then(|coverage| coverage.get("statement"))
            .and_then(Value::as_str)
            .map(str::to_string);

        for (key, entry) in object {
            // These have fixed homes on the screen; rendering them again in the
            // generic body would show every caveat twice.
            if matches!(
                key.as_str(),
                "success" | "disclaimer" | "caveat" | "coverage" | "generated_at_ms"
            ) {
                continue;
            }
            match entry {
                Value::Null => {}
                Value::Bool(flag) => out.scalars.push((label(key), if *flag { "yes".into() } else { "no".into() })),
                Value::Number(_) => out.scalars.push((label(key), format_scalar(key, entry))),
                Value::String(text) => {
                    if text.trim().is_empty() {
                        continue;
                    }
                    if text.chars().count() > PROSE_LENGTH {
                        out.notes.push((label(key), text.clone()));
                    } else {
                        if text == "modelled" {
                            out.has_modelled = true;
                        }
                        out.scalars.push((label(key), text.clone()));
                    }
                }
                Value::Array(items) => push_array(&mut out, key, items),
                Value::Object(_) => {
                    // One level of flattening. Deeper nesting is rare here and
                    // a three-level generic renderer produces something nobody
                    // can read on a phone.
                    if let Some(nested) = entry.as_object() {
                        for (inner_key, inner) in nested {
                            match inner {
                                Value::Number(_) => out.scalars.push((
                                    format!("{} · {}", label(key), label(inner_key)),
                                    format_scalar(inner_key, inner),
                                )),
                                Value::String(text) if text.chars().count() <= PROSE_LENGTH => out
                                    .scalars
                                    .push((format!("{} · {}", label(key), label(inner_key)), text.clone())),
                                Value::String(text) => {
                                    out.notes.push((format!("{} · {}", label(key), label(inner_key)), text.clone()))
                                }
                                Value::Array(items) => push_array(&mut out, inner_key, items),
                                _ => {}
                            }
                        }
                    }
                }
            }
        }

        if object
            .values()
            .any(|entry| entry.as_str() == Some("modelled"))
        {
            out.has_modelled = true;
        }
        out.scalars.sort_by(|left, right| left.0.cmp(&right.0));
        out
    }

    pub fn is_empty(&self) -> bool {
        self.scalars.is_empty() && self.tables.is_empty() && self.lists.is_empty() && self.notes.is_empty()
    }
}

fn push_array(out: &mut Rendered, key: &str, items: &[Value]) {
    if items.is_empty() {
        return;
    }
    if items.iter().all(|item| item.is_object()) {
        // Union of keys across the first few rows, so a column present on only
        // some rows still appears rather than being dropped by whichever row
        // happened to be first.
        let mut columns: Vec<String> = Vec::new();
        for item in items.iter().take(MAX_ROWS) {
            if let Some(object) = item.as_object() {
                for column in object.keys() {
                    if !columns.contains(column) {
                        columns.push(column.clone());
                    }
                }
            }
        }
        // Drop columns that are prose: a table cell holding two sentences makes
        // the whole table unreadable, and those fields are in `notes` anyway.
        columns.retain(|column| {
            !items.iter().take(8).any(|item| {
                item.get(column)
                    .and_then(Value::as_str)
                    .is_some_and(|text| text.chars().count() > PROSE_LENGTH)
            })
        });
        if columns.is_empty() {
            return;
        }
        let rows: Vec<Vec<String>> = items
            .iter()
            .take(MAX_ROWS)
            .map(|item| {
                columns
                    .iter()
                    .map(|column| {
                        item.get(column).map(|value| format_scalar(column, value)).unwrap_or_default()
                    })
                    .collect()
            })
            .collect();
        out.tables.push(Table {
            name: label(key),
            columns: columns.iter().map(|column| label(column)).collect(),
            rows,
            truncated: items.len() > MAX_ROWS,
        });
    } else {
        let values: Vec<String> = items.iter().take(MAX_ROWS).map(cell).collect();
        out.lists.push((label(key), values));
    }
}

/// Format one value, using the key to decide how.
///
/// A field named `*_ms` is a millisecond timestamp, and rendering it as a
/// number gives "1.70B", which tells a reader nothing. Everything else falls
/// through to [`format_number`].
pub fn format_scalar(key: &str, value: &Value) -> String {
    if key.ends_with("_ms") || key == "timestamp" {
        if let Some(millis) = value.as_i64() {
            return format_timestamp(millis);
        }
    }
    cell(value)
}

/// A millisecond timestamp as local date and time.
///
/// Out-of-range values fall back to the raw number rather than to an epoch
/// date, because "1970-01-01" beside a live market reads as data rather than
/// as the failure it is.
pub fn format_timestamp(millis: i64) -> String {
    use chrono::{Local, TimeZone};
    match Local.timestamp_millis_opt(millis).single() {
        Some(moment) => moment.format("%Y-%m-%d %H:%M").to_string(),
        None => millis.to_string(),
    }
}

fn cell(value: &Value) -> String {
    match value {
        Value::Null => "—".to_string(),
        Value::Bool(flag) => if *flag { "yes" } else { "no" }.to_string(),
        Value::Number(_) => format_number(value),
        Value::String(text) => text.clone(),
        Value::Array(items) => items.iter().map(cell).collect::<Vec<_>>().join(", "),
        Value::Object(_) => "…".to_string(),
    }
}

/// Numbers at a precision a phone screen can hold, and never in exponent form.
pub fn format_number(value: &Value) -> String {
    let Some(number) = value.as_f64() else {
        return value.to_string();
    };
    if !number.is_finite() {
        return "—".to_string();
    }
    let magnitude = number.abs();
    // Timestamps and other large integers read better grouped than as
    // thousands of digits, so anything past a million is abbreviated.
    if magnitude >= 1_000_000_000.0 {
        format!("{:.2}B", number / 1_000_000_000.0)
    } else if magnitude >= 1_000_000.0 {
        format!("{:.2}M", number / 1_000_000.0)
    } else if magnitude >= 1_000.0 {
        format!("{:.0}", number)
    } else if magnitude >= 1.0 {
        format!("{:.2}", number)
    } else if magnitude >= 0.0001 {
        format!("{:.4}", number)
    } else if magnitude == 0.0 {
        "0".to_string()
    } else {
        format!("{:.8}", number)
    }
}

fn label(key: &str) -> String {
    let mut out = String::with_capacity(key.len());
    for (index, part) in key.split('_').enumerate() {
        if index > 0 {
            out.push(' ');
        }
        let mut characters = part.chars();
        if let Some(first) = characters.next() {
            if index == 0 {
                out.extend(first.to_uppercase());
            } else {
                out.push(first);
            }
            out.push_str(characters.as_str());
        }
    }
    out
}

// ---------------------------------------------------------------------------
// Calls
// ---------------------------------------------------------------------------

fn client() -> reqwest::Client {
    reqwest::Client::builder()
        // Several of these fan out to a dozen upstream venues, so the patience
        // here is deliberately more than a normal API call would need.
        .timeout(std::time::Duration::from_secs(45))
        .build()
        .unwrap_or_default()
}

fn base(api_base: &str) -> String {
    api_base.trim().trim_end_matches('/').to_string()
}

/// Decode a market response. Same rule as `api::decode`: a rate-limit refusal
/// arrives as HTTP 200 with an `error` field, so the status alone proves
/// nothing.
async fn decode(response: reqwest::Response) -> ApiResult<Value> {
    let status = response.status();
    let body = response
        .text()
        .await
        .map_err(|error| format!("The server's reply could not be read: {error}"))?;
    let value: Value = serde_json::from_str(&body)
        .map_err(|_| format!("The server returned an unexpected reply ({status})."))?;
    if let Some(message) = value.get("error").and_then(Value::as_str).filter(|text| !text.is_empty()) {
        let detail = value.get("message").and_then(Value::as_str).unwrap_or("");
        return Err(if detail.is_empty() { message.to_string() } else { detail.to_string() });
    }
    if !status.is_success() {
        return Err(format!("The server rejected the request ({status})."));
    }
    Ok(value)
}

/// Fetch the tool catalogue.
pub async fn catalogue(api_base: &str, session: &Session) -> ApiResult<Catalogue> {
    let value = fetch(api_base, session, "/api/market/capabilities", "").await?;
    serde_json::from_value(value)
        .map_err(|error| format!("The tool catalogue did not match what this app expects: {error}"))
}

/// Whether a catalogue-supplied path is one this app is willing to call.
///
/// The catalogue comes from the network. A path taken from it and followed
/// blindly would be a way to send the bearer token to an arbitrary host, so
/// the path must be relative, rooted at `/api/`, and free of traversal — the
/// same check whether the catalogue is genuine or not.
pub fn is_local_api_path(path: &str) -> bool {
    path.starts_with("/api/") && !path.contains("://") && !path.contains("..") && !path.starts_with("//")
}

/// Fetch one tool's result as raw JSON, for the generic viewer.
pub async fn fetch(api_base: &str, session: &Session, path: &str, query: &str) -> ApiResult<Value> {
    if !is_local_api_path(path) {
        return Err("That tool's address is not one this app will call.".to_string());
    }
    let response = client()
        .get(format!("{}{path}{query}", base(api_base)))
        .bearer_auth(&session.token)
        .send()
        .await
        .map_err(network_error)?;
    decode(response).await
}

/// Position sizing, which takes account numbers and therefore a POST body.
pub async fn position_size(
    api_base: &str,
    session: &Session,
    body: &serde_json::Value,
) -> ApiResult<Value> {
    let response = client()
        .post(format!("{}/api/market/tools/position-size", base(api_base)))
        .bearer_auth(&session.token)
        .json(body)
        .send()
        .await
        .map_err(network_error)?;
    decode(response).await
}

/// The glossary. Unauthenticated on the server, so this works before sign-in.
pub async fn glossary(api_base: &str) -> ApiResult<Vec<crate::api::GlossaryEntry>> {
    let response = client()
        .get(format!("{}/api/chart-reader/education", base(api_base)))
        .send()
        .await
        .map_err(network_error)?;
    let value = decode(response).await?;
    let parsed: crate::api::GlossaryResponse = serde_json::from_value(value)
        .map_err(|error| format!("The glossary did not match what this app expects: {error}"))?;
    Ok(parsed.entries)
}

fn network_error(error: reqwest::Error) -> String {
    if error.is_timeout() {
        "The server took too long. Several of these tools query a dozen exchanges; try again.".to_string()
    } else if error.is_connect() {
        "Could not reach EpochalQuant. Check your connection.".to_string()
    } else {
        format!("Network error: {error}")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn tool(key: &str) -> Tool {
        Tool { key: key.into(), label: key.into(), path: format!("/api/market/{key}"), provenance: "derived".into() }
    }

    #[test]
    fn per_symbol_tools_send_symbol_and_board_tools_send_symbols() {
        let params = ToolParams { symbols: "BTCUSDT,ETHUSDT".into(), ..ToolParams::default() };
        let single = params.query_for(&tool("cvd"));
        assert!(single.contains("symbol=BTCUSDT"), "{single}");
        assert!(!single.contains("ETHUSDT"), "a per-symbol tool was sent a list: {single}");

        let board = params.query_for(&tool("rsi_heatmap"));
        assert!(board.contains("symbols=BTCUSDT%2CETHUSDT") || board.contains("symbols=BTCUSDT,ETHUSDT"), "{board}");
    }

    /// Every tool key the server's catalogue publishes must be classified by
    /// `is_per_symbol`, or a board-wide tool silently receives one symbol.
    #[test]
    fn the_board_wide_tools_are_classified_as_such() {
        for key in [
            "rsi_heatmap", "ema_heatmap", "funding_heatmap", "funding_zscore", "long_short",
            "correlation", "altcoin_index", "onchain", "sentiment", "listings", "trending",
            "daily", "weekly", "alerts", "orderflow_screener", "oi_momentum", "observed",
            "leaderboard",
        ] {
            assert!(!tool(key).is_per_symbol(), "`{key}` should take a symbol list");
        }
        for key in [
            "cvd", "depth", "footprint", "volume_profile", "open_interest", "funding",
            "funding_prediction", "funding_venues", "taker_flow", "liquidation_levels", "cascade",
            "whale_radar", "whale_retail", "position_xray", "stop_target", "stop_hunt",
            "exchange_race", "lead_lag", "signals", "sessions", "distribution",
        ] {
            assert!(tool(key).is_per_symbol(), "`{key}` should take a single symbol");
        }
    }

    #[test]
    fn side_is_only_sent_to_tools_that_use_it() {
        let params = ToolParams::default();
        assert!(params.query_for(&tool("stop_target")).contains("side=long"));
        assert!(!params.query_for(&tool("cvd")).contains("side="));
    }

    /// The catalogue comes from the network. A path from the network that this
    /// app followed blindly would be a way to send the bearer token to an
    /// arbitrary host.
    #[test]
    fn a_tool_path_that_is_not_a_local_api_path_is_refused() {
        for path in [
            "https://evil.test/steal",
            "//evil.test/steal",
            "/../etc/passwd",
            "/api/../../x",
            "notapath",
            "",
        ] {
            assert!(!is_local_api_path(path), "`{path}` was not refused");
        }
        assert!(is_local_api_path("/api/market/cvd"));
        assert!(is_local_api_path("/api/chart-reader/education"));
    }

    #[test]
    fn scalars_tables_and_prose_are_separated() {
        let value = json!({
            "success": true,
            "disclaimer": "ignored",
            "symbol": "BTCUSDT",
            "spot": 64250.5,
            "caveat": "A long explanation that belongs in its own place on the screen.",
            "coverage": { "statement": "binance answered." },
            "clusters_below": [
                { "price": 60000.0, "notional": 1234567.0, "side": "long" },
                { "price": 58000.0, "notional": 987654.0, "side": "long" }
            ],
            "warnings": ["one", "two"],
            "method": "A sentence that is comfortably longer than ninety characters, so it should be filed as prose rather than crammed into a value column somewhere.",
        });
        let rendered = Rendered::from_value(&value);
        assert!(rendered.scalars.iter().any(|(key, _)| key == "Symbol"));
        assert!(rendered.scalars.iter().any(|(key, value)| key == "Spot" && value == "64250"));
        assert_eq!(rendered.tables.len(), 1);
        assert_eq!(rendered.tables[0].rows.len(), 2);
        assert_eq!(rendered.lists.len(), 1);
        assert!(rendered.notes.iter().any(|(key, _)| key == "Method"));
        assert_eq!(rendered.coverage.as_deref(), Some("binance answered."));
        assert!(rendered.caveat.is_some());
        // The envelope fields must not be duplicated into the body.
        assert!(!rendered.scalars.iter().any(|(key, _)| key == "Success" || key == "Disclaimer"));
    }

    #[test]
    fn tables_are_bounded_and_say_so() {
        let rows: Vec<Value> = (0..MAX_ROWS + 10)
            .map(|index| json!({ "index": index, "value": index as f64 }))
            .collect();
        let rendered = Rendered::from_value(&json!({ "bins": rows }));
        assert_eq!(rendered.tables.len(), 1);
        assert_eq!(rendered.tables[0].rows.len(), MAX_ROWS);
        assert!(rendered.tables[0].truncated);
    }

    /// A column present on only some rows must still appear — dropping it
    /// because the first row lacked it hides exactly the optional fields that
    /// carry the interesting information.
    #[test]
    fn table_columns_are_the_union_across_rows() {
        let rendered = Rendered::from_value(&json!({
            "rows": [
                { "venue": "binance", "funding_bps": 1.0 },
                { "venue": "kucoin" }
            ]
        }));
        let table = &rendered.tables[0];
        assert_eq!(table.columns.len(), 2, "{:?}", table.columns);
        // Column order follows serde_json's map ordering, so the assertion
        // looks the column up by name rather than assuming a position.
        let funding = table
            .columns
            .iter()
            .position(|column| column == "Funding bps")
            .expect("funding column");
        assert_eq!(table.rows[0][funding], "1.00");
        assert_eq!(table.rows[1][funding], "", "the missing cell should be blank, not shifted");
    }

    #[test]
    fn a_modelled_response_is_flagged() {
        let rendered = Rendered::from_value(&json!({ "provenance": "modelled", "x": 1 }));
        assert!(rendered.has_modelled);
        let plain = Rendered::from_value(&json!({ "provenance": "observed", "x": 1 }));
        assert!(!plain.has_modelled);
    }

    #[test]
    fn millisecond_timestamps_render_as_times_not_as_billions() {
        let rendered = Rendered::from_value(&json!({
            "next_settlement_ms": 1_700_000_000_000_i64,
            "spot": 64250.0,
        }));
        let (_, settlement) = rendered
            .scalars
            .iter()
            .find(|(key, _)| key.starts_with("Next settlement"))
            .expect("settlement");
        assert!(settlement.contains('-'), "rendered as `{settlement}`");
        assert!(!settlement.contains('B'), "rendered as `{settlement}`");
        // A plain number is untouched.
        assert!(rendered.scalars.iter().any(|(key, value)| key == "Spot" && value == "64250"));
    }

    #[test]
    fn a_timestamp_column_in_a_table_is_a_time() {
        let rendered = Rendered::from_value(&json!({
            "rows": [{ "time_ms": 1_700_000_000_000_i64, "notional": 1000.0 }]
        }));
        let table = &rendered.tables[0];
        let column = table.columns.iter().position(|name| name == "Time ms").expect("column");
        assert!(table.rows[0][column].contains('-'), "{:?}", table.rows[0]);
    }

    #[test]
    fn an_impossible_timestamp_falls_back_to_the_raw_number() {
        assert_eq!(format_timestamp(i64::MAX), i64::MAX.to_string());
    }

    #[test]
    fn numbers_never_render_in_exponent_form() {
        for value in [1e-9, 1e12, 0.0, -1234.5, 0.00012345] {
            let text = format_number(&json!(value));
            assert!(!text.contains('e') && !text.contains('E'), "`{text}` for {value}");
        }
        assert_eq!(format_number(&json!(2_500_000_000.0_f64)), "2.50B");
        assert_eq!(format_number(&json!(1_500_000.0_f64)), "1.50M");
        assert_eq!(format_number(&json!(0.0)), "0");
    }

    #[test]
    fn the_catalogue_can_be_searched_and_counted() {
        let catalogue = Catalogue {
            venues: Vec::new(),
            intervals: Vec::new(),
            groups: vec![ToolGroup {
                key: "g".into(),
                label: "G".into(),
                tools: vec![tool("cvd"), tool("depth")],
            }],
        };
        assert_eq!(catalogue.tool_count(), 2);
        assert_eq!(catalogue.find("depth").map(|tool| tool.key.clone()), Some("depth".to_string()));
        assert!(catalogue.find("missing").is_none());
    }

    #[test]
    fn an_empty_response_renders_as_empty_rather_than_panicking() {
        assert!(Rendered::from_value(&json!({})).is_empty());
        assert!(Rendered::from_value(&json!(null)).is_empty());
        assert!(Rendered::from_value(&json!([1, 2, 3])).is_empty());
    }
}
