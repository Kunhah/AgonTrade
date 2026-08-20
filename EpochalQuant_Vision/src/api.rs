//! The EpochalQuant API client, and the response shapes it decodes.
//!
//! The types here mirror `api::chart_reader` on the backend. They are
//! deliberately permissive — every field is `#[serde(default)]` — so a backend
//! that grows a field does not break an installed copy of the app, which cannot
//! be updated in lockstep with the server.
//!
//! # Error handling
//!
//! This API signals two different failures in two different ways, and both must
//! be handled or the app will silently show nonsense:
//!
//! * transport and handler failures arrive as a non-2xx status with a JSON
//!   `error` field;
//! * **rate-limit rejections arrive as HTTP 200** with an `error` field and no
//!   payload, because the server's limiter returns a JSON body rather than a
//!   429. So a 200 is not sufficient evidence of success — `error` is checked
//!   first on every response.

use serde::{Deserialize, Serialize};

/// Where the app talks to by default.
pub const DEFAULT_API_BASE: &str = "https://epochalquant.trading";

/// One request's outcome.
pub type ApiResult<T> = Result<T, String>;

// ---------------------------------------------------------------------------
// Chart reading
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct ExtractedBar {
    #[serde(default)]
    pub index: usize,
    #[serde(default)]
    pub open: f64,
    #[serde(default)]
    pub high: f64,
    #[serde(default)]
    pub low: f64,
    #[serde(default)]
    pub close: f64,
    #[serde(default)]
    pub volume: f64,
    #[serde(default)]
    pub direction_known: bool,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Calibration {
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub source: String,
    #[serde(default)]
    pub ticks_used: usize,
    #[serde(default)]
    pub ticks_rejected: usize,
    #[serde(default)]
    pub r_squared: f64,
    #[serde(default)]
    pub max_residual_pct: f64,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct ReadLabel {
    #[serde(default)]
    pub text: String,
    #[serde(default)]
    pub value: Option<f64>,
    #[serde(default)]
    pub confidence: f32,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct ChartReading {
    #[serde(default)]
    pub chart_type: String,
    #[serde(default)]
    pub chart_type_confidence: f32,
    #[serde(default)]
    pub bars: Vec<ExtractedBar>,
    /// `absolute` or `panel_relative`.
    #[serde(default)]
    pub price_basis: String,
    #[serde(default)]
    pub calibration: Option<Calibration>,
    #[serde(default)]
    pub axis_labels: Vec<ReadLabel>,
    #[serde(default)]
    pub quality: f32,
    #[serde(default)]
    pub warnings: Vec<String>,
    #[serde(default)]
    pub symbol: Option<String>,
    #[serde(default)]
    pub timeframe: Option<String>,
    #[serde(default)]
    pub has_volume: bool,
    #[serde(default)]
    pub bars_from_line: bool,
}

impl ChartReading {
    pub fn is_calibrated(&self) -> bool {
        self.price_basis == "absolute"
    }
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct MetricReading {
    #[serde(default)]
    pub key: String,
    #[serde(default)]
    pub value: Option<f64>,
    #[serde(default)]
    pub affine_invariant: bool,
    #[serde(default)]
    pub unavailable_reason: Option<String>,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct SetupDetection {
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub direction: String,
    #[serde(default)]
    pub score: f64,
    #[serde(default)]
    pub trigger_price: f64,
    #[serde(default)]
    pub invalidation_price: f64,
    #[serde(default)]
    pub explanation: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct ScannerReport {
    #[serde(default)]
    pub bars_used: usize,
    #[serde(default)]
    pub price_basis: String,
    #[serde(default)]
    pub metrics: Vec<MetricReading>,
    #[serde(default)]
    pub setups: Vec<SetupDetection>,
    #[serde(default)]
    pub setup_caveats: Vec<String>,
    #[serde(default)]
    pub note: Option<String>,
}


// ---------------------------------------------------------------------------
// Pattern layer
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Pivot {
    #[serde(default)]
    pub index: usize,
    #[serde(default)]
    pub price: f64,
    /// `high` or `low`.
    #[serde(default)]
    pub kind: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct PatternPoint {
    #[serde(default)]
    pub label: String,
    #[serde(default)]
    pub index: usize,
    #[serde(default)]
    pub price: f64,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Line {
    #[serde(default)]
    pub intercept: f64,
    #[serde(default)]
    pub slope: f64,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct VolumeBehaviour {
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub change_pct: Option<f64>,
    #[serde(default)]
    pub matches_textbook: bool,
    #[serde(default)]
    pub note: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct ChartPattern {
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub label: String,
    #[serde(default)]
    pub direction: String,
    /// `forming`, `confirmed` or `invalidated`.
    #[serde(default)]
    pub status: String,
    #[serde(default)]
    pub family: String,
    #[serde(default)]
    pub start_index: usize,
    #[serde(default)]
    pub end_index: usize,
    #[serde(default)]
    pub bars_span: usize,
    #[serde(default)]
    pub fit_error_pct: f64,
    #[serde(default)]
    pub symmetry_pct: f64,
    #[serde(default)]
    pub volume: Option<VolumeBehaviour>,
    #[serde(default)]
    pub points: Vec<PatternPoint>,
    #[serde(default)]
    pub boundary: Option<Line>,
    #[serde(default)]
    pub boundary_secondary: Option<Line>,
    #[serde(default)]
    pub entry_style: String,
    #[serde(default)]
    pub trigger_price: f64,
    #[serde(default)]
    pub invalidation_price: f64,
    #[serde(default)]
    pub measured_target: Option<f64>,
    #[serde(default)]
    pub target_reward_risk: Option<f64>,
    #[serde(default)]
    pub scale_invariant: bool,
    #[serde(default)]
    pub explanation: String,
    #[serde(default)]
    pub what_would_invalidate: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct CandlePattern {
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub label: String,
    #[serde(default)]
    pub direction: String,
    #[serde(default)]
    pub bars: usize,
    #[serde(default)]
    pub start_index: usize,
    #[serde(default)]
    pub end_index: usize,
    #[serde(default)]
    pub bars_ago: usize,
    #[serde(default)]
    pub context_confirms: bool,
    #[serde(default)]
    pub context_note: String,
    #[serde(default)]
    pub explanation: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Level {
    #[serde(default)]
    pub price: f64,
    /// `support`, `resistance` or `pivot`.
    #[serde(default)]
    pub role: String,
    #[serde(default)]
    pub touches: usize,
    #[serde(default)]
    pub half_width: f64,
    #[serde(default)]
    pub last_touch_index: usize,
    #[serde(default)]
    pub age_bars: usize,
    #[serde(default)]
    pub distance_range_pct: f64,
    #[serde(default)]
    pub strength: f64,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Trendline {
    #[serde(default)]
    pub role: String,
    #[serde(default)]
    pub line: Line,
    #[serde(default)]
    pub touches: usize,
    #[serde(default)]
    pub start_index: usize,
    #[serde(default)]
    pub end_index: usize,
    #[serde(default)]
    pub slope_range_pct: f64,
    #[serde(default)]
    pub fit_pct: f64,
    #[serde(default)]
    pub value_at_last_bar: f64,
    #[serde(default)]
    pub broken: bool,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct MarketStructure {
    #[serde(default)]
    pub trend: String,
    #[serde(default)]
    pub swing_sequence: String,
    #[serde(default)]
    pub higher_highs: usize,
    #[serde(default)]
    pub higher_lows: usize,
    #[serde(default)]
    pub lower_highs: usize,
    #[serde(default)]
    pub lower_lows: usize,
    #[serde(default)]
    pub range_position_pct: f64,
    #[serde(default)]
    pub time_above_midpoint_pct: f64,
    #[serde(default)]
    pub volatility_ratio: f64,
    #[serde(default)]
    pub volatility_percentile: f64,
    #[serde(default)]
    pub volume_ratio: Option<f64>,
    #[serde(default)]
    pub participation_pct: f64,
    #[serde(default)]
    pub balance_score: f64,
    #[serde(default)]
    pub summary: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct PatternReport {
    #[serde(default)]
    pub bars_used: usize,
    #[serde(default)]
    pub price_basis: String,
    #[serde(default)]
    pub pivot_strength: usize,
    #[serde(default)]
    pub pivots: Vec<Pivot>,
    #[serde(default)]
    pub chart_patterns: Vec<ChartPattern>,
    #[serde(default)]
    pub candlesticks: Vec<CandlePattern>,
    #[serde(default)]
    pub levels: Vec<Level>,
    #[serde(default)]
    pub trendlines: Vec<Trendline>,
    #[serde(default)]
    pub structure: MarketStructure,
    #[serde(default)]
    pub caveats: Vec<String>,
}

// ---------------------------------------------------------------------------
// Trade plan
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Observation {
    #[serde(default)]
    pub source: String,
    #[serde(default)]
    pub detail: String,
    #[serde(default)]
    pub direction: String,
    #[serde(default)]
    pub weight: f64,
    #[serde(default)]
    pub note: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct EntryPlan {
    #[serde(default)]
    pub style: String,
    #[serde(default)]
    pub trigger_price: f64,
    #[serde(default)]
    pub reference_price: f64,
    #[serde(default)]
    pub tolerance: f64,
    #[serde(default)]
    pub note: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct StopPlan {
    #[serde(default)]
    pub price: f64,
    #[serde(default)]
    pub basis: String,
    #[serde(default)]
    pub noise_multiple: f64,
    #[serde(default)]
    pub note: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct PlanTarget {
    #[serde(default)]
    pub price: f64,
    #[serde(default)]
    pub basis: String,
    #[serde(default)]
    pub reward_risk: Option<f64>,
    #[serde(default)]
    pub note: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct SizingGuide {
    #[serde(default)]
    pub risk_per_unit: f64,
    #[serde(default)]
    pub risk_per_unit_is_currency: bool,
    #[serde(default)]
    pub formula: String,
    #[serde(default)]
    pub example: Option<String>,
    #[serde(default)]
    pub note: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct PlanCheck {
    #[serde(default)]
    pub key: String,
    #[serde(default)]
    pub passed: bool,
    #[serde(default)]
    pub detail: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct TradePlan {
    /// `long`, `short` or `stand_aside`.
    #[serde(default)]
    pub bias: String,
    /// `thin`, `moderate` or `aligned`.
    #[serde(default)]
    pub conviction: String,
    #[serde(default)]
    pub score: f64,
    #[serde(default)]
    pub sources_agreeing: usize,
    #[serde(default)]
    pub sources_disagreeing: usize,
    #[serde(default)]
    pub observations: Vec<Observation>,
    #[serde(default)]
    pub entry: Option<EntryPlan>,
    #[serde(default)]
    pub stop: Option<StopPlan>,
    #[serde(default)]
    pub targets: Vec<PlanTarget>,
    #[serde(default)]
    pub reward_risk: Option<f64>,
    #[serde(default)]
    pub best_reward_risk: Option<f64>,
    #[serde(default)]
    pub sizing: Option<SizingGuide>,
    #[serde(default)]
    pub checks: Vec<PlanCheck>,
    #[serde(default)]
    pub reasoning: Vec<String>,
    #[serde(default)]
    pub against: Vec<String>,
    #[serde(default)]
    pub invalidation_summary: String,
    #[serde(default)]
    pub caveats: Vec<String>,
}

impl TradePlan {
    pub fn is_actionable(&self) -> bool {
        self.bias == "long" || self.bias == "short"
    }
}

/// One glossary entry, as `/api/chart-reader/education` returns it.
#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct GlossaryEntry {
    #[serde(default)]
    pub key: String,
    #[serde(default)]
    pub category: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub what_it_is: String,
    #[serde(default)]
    pub how_measured: String,
    #[serde(default)]
    pub what_it_is_not: String,
    #[serde(default)]
    pub failure_mode: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct GlossaryResponse {
    #[serde(default)]
    pub entries: Vec<GlossaryEntry>,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct AnalyzeResponse {
    #[serde(default)]
    pub reading: ChartReading,
    #[serde(default)]
    pub scanner: ScannerReport,
    #[serde(default)]
    pub patterns: PatternReport,
    #[serde(default)]
    pub plan: TradePlan,
    /// Glossary entries for the labels used in this response, so the education
    /// sheet opens without a network call.
    #[serde(default)]
    pub education: Vec<GlossaryEntry>,
    #[serde(default)]
    pub disclaimer: String,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct ScanResponse {
    #[serde(default)]
    pub scanner: ScannerReport,
    #[serde(default)]
    pub patterns: PatternReport,
    #[serde(default)]
    pub plan: TradePlan,
    #[serde(default)]
    pub education: Vec<GlossaryEntry>,
    #[serde(default)]
    pub rescaled: bool,
}

// ---------------------------------------------------------------------------
// Requests
// ---------------------------------------------------------------------------

/// What the user tells us that the picture does not carry reliably.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Hints {
    pub symbol: String,
    pub timeframe: String,
    pub price_high: String,
    pub price_low: String,
    pub logarithmic: bool,
}

impl Hints {
    /// Parsed price bounds, or `None` when either is blank.
    ///
    /// Returns an error string when one is filled and the other is not, or
    /// when a value will not parse — those are user mistakes worth naming,
    /// distinct from "the user chose not to calibrate".
    pub fn bounds(&self) -> Result<Option<(f64, f64)>, String> {
        let high = self.price_high.trim();
        let low = self.price_low.trim();
        match (high.is_empty(), low.is_empty()) {
            (true, true) => Ok(None),
            (false, false) => {
                let high: f64 = high
                    .replace(',', "")
                    .parse()
                    .map_err(|_| "The highest price is not a number.".to_string())?;
                let low: f64 = low
                    .replace(',', "")
                    .parse()
                    .map_err(|_| "The lowest price is not a number.".to_string())?;
                if !high.is_finite() || !low.is_finite() {
                    return Err("Prices must be ordinary numbers.".to_string());
                }
                if low <= 0.0 {
                    return Err("The lowest price must be greater than zero.".to_string());
                }
                if high <= low {
                    return Err("The highest price must be above the lowest price.".to_string());
                }
                Ok(Some((high, low)))
            }
            _ => Err("Enter both the highest and the lowest price, or leave both blank.".to_string()),
        }
    }

    /// Query string for `/api/chart-reader/analyze`.
    pub fn query(&self) -> Result<String, String> {
        let mut parts: Vec<String> = Vec::new();
        let symbol = self.symbol.trim();
        if !symbol.is_empty() {
            parts.push(format!("symbol={}", encode(symbol)));
        }
        let timeframe = self.timeframe.trim();
        if !timeframe.is_empty() {
            parts.push(format!("timeframe={}", encode(timeframe)));
        }
        if let Some((high, low)) = self.bounds()? {
            parts.push(format!("price_high={high}"));
            parts.push(format!("price_low={low}"));
        }
        if self.logarithmic {
            parts.push("logarithmic=true".to_string());
        }
        Ok(if parts.is_empty() { String::new() } else { format!("?{}", parts.join("&")) })
    }
}

/// Minimal percent-encoding for the few characters our query values can hold.
/// A ticker or timeframe is alphanumeric in practice; anything else is escaped
/// rather than trusted into the URL.
fn encode(value: &str) -> String {
    value
        .chars()
        .flat_map(|character| {
            if character.is_ascii_alphanumeric() || matches!(character, '-' | '_' | '.' | '~') {
                vec![character]
            } else {
                format!("%{:02X}", character as u32 as u8).chars().collect()
            }
        })
        .collect()
}

#[derive(Serialize)]
struct ScanRequest<'a> {
    bars: &'a [ExtractedBar],
    absolute_prices: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    price_high: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    price_low: Option<f64>,
}

#[derive(Serialize)]
struct RegisterRequest<'a> {
    email: &'a str,
    password: &'a str,
}

#[derive(Serialize)]
struct LoginRequest<'a> {
    username: &'a str,
    password: &'a str,
}

#[derive(Deserialize)]
struct TokenResponse {
    #[serde(default)]
    access_token: String,
    #[serde(default)]
    username: String,
    #[serde(default)]
    error: Option<String>,
    #[serde(default)]
    message: Option<String>,
}

/// A signed-in account.
#[derive(Clone, Debug, Default, Deserialize, Serialize, PartialEq)]
pub struct Session {
    pub token: String,
    pub username: String,
}

impl Session {
    pub fn is_signed_in(&self) -> bool {
        !self.token.trim().is_empty()
    }
}

// ---------------------------------------------------------------------------
// Calls
// ---------------------------------------------------------------------------

fn client() -> reqwest::Client {
    reqwest::Client::builder()
        // A chart reading is CPU work on the server; a phone on a slow
        // connection needs more than the default patience.
        .timeout(std::time::Duration::from_secs(60))
        .build()
        .unwrap_or_default()
}

fn base(api_base: &str) -> String {
    api_base.trim().trim_end_matches('/').to_string()
}

/// Decode a response body, treating an `error` field as a failure regardless of
/// the HTTP status. See the module docs for why the status alone is not enough.
async fn decode<T: serde::de::DeserializeOwned>(response: reqwest::Response) -> ApiResult<T> {
    let status = response.status();
    let body = response
        .text()
        .await
        .map_err(|error| format!("The server's reply could not be read: {error}"))?;
    let value: serde_json::Value = serde_json::from_str(&body)
        .map_err(|_| format!("The server returned an unexpected reply ({status})."))?;
    if let Some(message) = value
        .get("error")
        .and_then(|error| error.as_str())
        .filter(|message| !message.is_empty())
    {
        // The limiter's message is the useful one when both are present.
        let detail = value.get("message").and_then(|value| value.as_str()).unwrap_or("");
        return Err(if detail.is_empty() { message.to_string() } else { detail.to_string() });
    }
    if !status.is_success() {
        return Err(format!("The server rejected the request ({status})."));
    }
    serde_json::from_value(value)
        .map_err(|error| format!("The server's reply did not match what this app expects: {error}"))
}

/// Create a free account. Returns a session ready to use immediately.
pub async fn register(api_base: &str, email: &str, password: &str) -> ApiResult<Session> {
    let response = client()
        .post(format!("{}/api/auth/register", base(api_base)))
        .json(&RegisterRequest { email, password })
        .send()
        .await
        .map_err(network_error)?;
    let token: TokenResponse = decode(response).await?;
    session_from(token, email)
}

/// Sign in to an existing account.
pub async fn login(api_base: &str, username: &str, password: &str) -> ApiResult<Session> {
    let response = client()
        .post(format!("{}/api/auth/login", base(api_base)))
        .json(&LoginRequest { username, password })
        .send()
        .await
        .map_err(network_error)?;
    let token: TokenResponse = decode(response).await?;
    session_from(token, username)
}

fn session_from(token: TokenResponse, fallback_name: &str) -> ApiResult<Session> {
    if let Some(message) = token.error.or(token.message) {
        return Err(message);
    }
    if token.access_token.trim().is_empty() {
        return Err("The server did not return a sign-in token.".to_string());
    }
    Ok(Session {
        token: token.access_token,
        username: if token.username.is_empty() { fallback_name.to_string() } else { token.username },
    })
}

/// Upload one photo and get back the reading plus the scanner's verdict.
pub async fn analyze(
    api_base: &str,
    session: &Session,
    hints: &Hints,
    bytes: Vec<u8>,
    content_type: &'static str,
) -> ApiResult<AnalyzeResponse> {
    let query = hints.query()?;
    let response = client()
        .post(format!("{}/api/chart-reader/analyze{query}", base(api_base)))
        .bearer_auth(&session.token)
        .header("content-type", content_type)
        .body(bytes)
        .send()
        .await
        .map_err(network_error)?;
    decode(response).await
}

/// Re-run the indicators on bars the app already holds, optionally mapping them
/// onto a real price range.
///
/// This is what makes "I forgot to enter the prices" cheap: the photo stays on
/// the device, and only the numbers already returned are sent back.
pub async fn rescan(
    api_base: &str,
    session: &Session,
    bars: &[ExtractedBar],
    absolute_prices: bool,
    bounds: Option<(f64, f64)>,
) -> ApiResult<ScanResponse> {
    let response = client()
        .post(format!("{}/api/chart-reader/scan", base(api_base)))
        .bearer_auth(&session.token)
        .json(&ScanRequest {
            bars,
            absolute_prices,
            price_high: bounds.map(|(high, _)| high),
            price_low: bounds.map(|(_, low)| low),
        })
        .send()
        .await
        .map_err(network_error)?;
    decode(response).await
}

/// Model status and accuracy, for the About screen.
pub async fn capabilities(api_base: &str) -> ApiResult<serde_json::Value> {
    let response = client()
        .get(format!("{}/api/chart-reader/capabilities", base(api_base)))
        .send()
        .await
        .map_err(network_error)?;
    decode(response).await
}

fn network_error(error: reqwest::Error) -> String {
    if error.is_timeout() {
        "The server took too long to answer. Check your connection and try again.".to_string()
    } else if error.is_connect() {
        "Could not reach EpochalQuant. Check your connection.".to_string()
    } else {
        format!("Network error: {error}")
    }
}

/// Content type for an uploaded file, chosen from its name.
///
/// The backend accepts three formats and rejects anything else, so guessing
/// JPEG for an unknown extension would produce a confusing server-side error.
/// Returning `None` lets the caller say something useful instead.
pub fn content_type_for(name: &str) -> Option<&'static str> {
    let lower = name.to_ascii_lowercase();
    if lower.ends_with(".png") {
        Some("image/png")
    } else if lower.ends_with(".webp") {
        Some("image/webp")
    } else if lower.ends_with(".jpg") || lower.ends_with(".jpeg") {
        Some("image/jpeg")
    } else {
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn blank_bounds_mean_no_calibration() {
        assert_eq!(Hints::default().bounds(), Ok(None));
    }

    #[test]
    fn bounds_parse_with_thousands_separators() {
        let hints = Hints {
            price_high: " 70,500.25 ".into(),
            price_low: "61,000".into(),
            ..Hints::default()
        };
        assert_eq!(hints.bounds(), Ok(Some((70_500.25, 61_000.0))));
    }

    #[test]
    fn one_sided_bounds_are_named_as_a_mistake() {
        let hints = Hints { price_high: "100".into(), ..Hints::default() };
        assert!(hints.bounds().unwrap_err().contains("both"));
    }

    #[test]
    fn inverted_and_impossible_bounds_are_rejected() {
        let inverted = Hints { price_high: "10".into(), price_low: "20".into(), ..Hints::default() };
        assert!(inverted.bounds().is_err());
        let zero = Hints { price_high: "10".into(), price_low: "0".into(), ..Hints::default() };
        assert!(zero.bounds().is_err());
        let nonsense = Hints { price_high: "abc".into(), price_low: "1".into(), ..Hints::default() };
        assert!(nonsense.bounds().is_err());
    }

    #[test]
    fn query_omits_blank_hints() {
        assert_eq!(Hints::default().query(), Ok(String::new()));
    }

    #[test]
    fn query_encodes_every_supplied_hint() {
        let hints = Hints {
            symbol: "BTC/USDT".into(),
            timeframe: "4h".into(),
            price_high: "70000".into(),
            price_low: "60000".into(),
            logarithmic: true,
        };
        let query = hints.query().expect("query");
        assert!(query.starts_with('?'));
        assert!(query.contains("symbol=BTC%2FUSDT"), "{query}");
        assert!(query.contains("timeframe=4h"));
        assert!(query.contains("price_high=70000"));
        assert!(query.contains("price_low=60000"));
        assert!(query.contains("logarithmic=true"));
    }

    #[test]
    fn query_propagates_a_bad_bound_instead_of_uploading() {
        let hints = Hints { price_low: "5".into(), ..Hints::default() };
        assert!(hints.query().is_err());
    }

    #[test]
    fn content_type_covers_the_accepted_formats_only() {
        assert_eq!(content_type_for("chart.PNG"), Some("image/png"));
        assert_eq!(content_type_for("a.jpeg"), Some("image/jpeg"));
        assert_eq!(content_type_for("a.jpg"), Some("image/jpeg"));
        assert_eq!(content_type_for("a.webp"), Some("image/webp"));
        assert_eq!(content_type_for("screenshot.heic"), None);
        assert_eq!(content_type_for("noextension"), None);
    }

    #[test]
    fn a_session_needs_a_non_blank_token() {
        assert!(!Session::default().is_signed_in());
        assert!(!Session { token: "   ".into(), username: "a".into() }.is_signed_in());
        assert!(Session { token: "abc".into(), username: "a".into() }.is_signed_in());
    }

    #[test]
    fn session_from_rejects_an_error_payload() {
        let token = TokenResponse {
            access_token: String::new(),
            username: String::new(),
            error: Some("Rate limit exceeded".into()),
            message: None,
        };
        assert_eq!(session_from(token, "me"), Err("Rate limit exceeded".to_string()));
    }

    #[test]
    fn session_from_rejects_a_blank_token() {
        let token = TokenResponse {
            access_token: "  ".into(),
            username: "me".into(),
            error: None,
            message: None,
        };
        assert!(session_from(token, "me").is_err());
    }

    #[test]
    fn session_falls_back_to_the_supplied_name() {
        let token = TokenResponse {
            access_token: "t".into(),
            username: String::new(),
            error: None,
            message: None,
        };
        assert_eq!(session_from(token, "me@example.com").expect("session").username, "me@example.com");
    }

    #[test]
    fn base_url_normalisation_strips_trailing_slashes() {
        assert_eq!(base(" https://x.test/// "), "https://x.test");
        assert_eq!(base("https://x.test"), "https://x.test");
    }

    #[test]
    fn reading_reports_its_price_basis() {
        let mut reading = ChartReading { price_basis: "absolute".into(), ..ChartReading::default() };
        assert!(reading.is_calibrated());
        reading.price_basis = "panel_relative".into();
        assert!(!reading.is_calibrated());
    }

    #[test]
    fn responses_tolerate_unknown_and_missing_fields() {
        // An installed app must survive a backend that has grown fields.
        let json = r#"{"reading":{"chart_type":"candlestick","brand_new_field":1},
                       "scanner":{"bars_used":40},"disclaimer":"x","another_new_one":true}"#;
        let parsed: AnalyzeResponse = serde_json::from_str(json).expect("lenient decode");
        assert_eq!(parsed.reading.chart_type, "candlestick");
        assert_eq!(parsed.scanner.bars_used, 40);
        assert!(parsed.reading.warnings.is_empty());
    }
}
