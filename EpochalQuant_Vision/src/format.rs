//! Turning the API's raw keys and numbers into something a person reads.
//!
//! Two rules run through this file. Numbers are shown at a precision the
//! measurement actually supports — a pixel-derived price quoted to eight
//! decimals is a lie about accuracy. And metric keys get real names with real
//! units, because `bollinger_position_20 = 91.4` means nothing to the person
//! this app is for.

use crate::api::{
    CandlePattern, ChartPattern, ChartReading, Level, MarketStructure, MetricReading, TradePlan,
    Trendline,
};
use crate::i18n::{Language, name_of, t};

/// A metric's display name and what its number means, derived from the key the
/// backend sends (`rsi_14`, `bollinger_position_20`, …).
pub fn metric_label(key: &str) -> (String, &'static str) {
    let (name, period) = match key.rsplit_once('_') {
        Some((name, tail)) if tail.chars().all(|c| c.is_ascii_digit()) => (name, Some(tail)),
        _ => (key, None),
    };
    let (title, unit): (&str, &'static str) = match name {
        "rsi" => ("RSI", "0–100; below 30 is often called oversold, above 70 overbought"),
        "adx" => ("Trend strength (ADX)", "0–100; higher means a stronger trend, in either direction"),
        "bollinger_position" => ("Position in Bollinger band", "0 = lower band, 100 = upper band"),
        "range_position_pct" => ("Position in range", "0 = at the period low, 100 = at the high"),
        "volume_ratio" => ("Volume vs average", "1.0 = average; 2.0 = twice the average bar"),
        "price" => ("Last close", "price"),
        "change_pct" => ("Change over the period", "percent"),
        "atr_pct" => ("Volatility (ATR)", "percent of price"),
        "ema_distance_pct" => ("Distance from EMA", "percent above (+) or below (−)"),
        "sma_distance_pct" => ("Distance from SMA", "percent above (+) or below (−)"),
        "macd_histogram_pct" => ("MACD histogram", "percent of price"),
        other => return (prettify(other), "value"),
    };
    match period {
        Some(period) => (format!("{title} ({period})"), unit),
        None => (title.to_string(), unit),
    }
}

fn prettify(key: &str) -> String {
    let mut out = String::with_capacity(key.len());
    for (index, part) in key.split('_').enumerate() {
        if index > 0 {
            out.push(' ');
        }
        let mut chars = part.chars();
        if let Some(first) = chars.next() {
            out.extend(first.to_uppercase());
            out.push_str(chars.as_str());
        }
    }
    out
}

/// A metric value at a sensible precision.
pub fn metric_value(reading: &MetricReading) -> String {
    match reading.value {
        Some(value) if value.is_finite() => {
            if reading.key.starts_with("volume_ratio") {
                format!("{value:.2}x")
            } else if reading.key.starts_with("price") {
                price(value)
            } else if value.abs() >= 100.0 {
                format!("{value:.1}")
            } else {
                format!("{value:.2}")
            }
        }
        _ => "—".to_string(),
    }
}

/// A price at a precision that matches its magnitude, and never more than the
/// pixel measurement can justify.
pub fn price(value: f64) -> String {
    if !value.is_finite() {
        return "—".to_string();
    }
    let magnitude = value.abs();
    if magnitude >= 1_000.0 {
        format!("{value:.0}")
    } else if magnitude >= 10.0 {
        format!("{value:.2}")
    } else if magnitude >= 0.1 {
        format!("{value:.4}")
    } else {
        format!("{value:.6}")
    }
}

/// A 0–1 score as a percentage.
pub fn percent(value: f32) -> String {
    format!("{:.0}%", (value.clamp(0.0, 1.0) * 100.0))
}

/// Plain-language verdict on a reading's quality, so the number has a meaning
/// attached rather than sitting there uninterpreted.
pub fn quality_verdict(quality: f32) -> (&'static str, &'static str) {
    if quality >= 0.8 {
        ("Clear reading", "good")
    } else if quality >= 0.6 {
        ("Usable, with caveats", "fair")
    } else {
        ("Rough reading", "poor")
    }
}

/// Human name for a chart type.
pub fn chart_type_label(chart_type: &str) -> &str {
    match chart_type {
        "candlestick" => "Candlestick chart",
        "line" => "Line chart",
        "ohlc_bar" => "OHLC bar chart",
        _ => chart_type,
    }
}

/// One sentence on where the price scale came from, or that there isn't one.
pub fn calibration_summary(reading: &ChartReading) -> String {
    match &reading.calibration {
        Some(calibration) if calibration.source == "user_supplied" => {
            "Prices are real, from the high and low you entered.".to_string()
        }
        Some(calibration) => format!(
            "Prices are real, read from {} axis label{} on the chart (worst fit error {:.2}%).",
            calibration.ticks_used,
            if calibration.ticks_used == 1 { "" } else { "s" },
            calibration.max_residual_pct,
        ),
        None => "No price scale — the shape is real, but the levels are not prices.".to_string(),
    }
}

/// The extracted series as CSV, for sharing into a spreadsheet.
///
/// The header names the units explicitly. An uncalibrated export that looked
/// like prices would be the single most misleading thing this app could hand
/// someone, so the column names say what the numbers are.
pub fn bars_csv(reading: &ChartReading) -> String {
    let unit = if reading.is_calibrated() { "price" } else { "panel_units" };
    let mut out = format!("bar,open_{unit},high_{unit},low_{unit},close_{unit},volume_relative\n");
    for bar in &reading.bars {
        out.push_str(&format!(
            "{},{},{},{},{},{}\n",
            bar.index, bar.open, bar.high, bar.low, bar.close, bar.volume
        ));
    }
    out
}



// ---------------------------------------------------------------------------
// The pattern layer, in the reader's language
// ---------------------------------------------------------------------------
//
// The backend sends an English sentence for each detection *and* every number
// that sentence was built from. These functions rebuild the sentence from the
// numbers, in the selected language, so a Spanish reader gets Spanish rather
// than a machine translation of a statement about their money. Where a sentence
// cannot be rebuilt from typed fields, the English original is shown as-is
// rather than approximated.

/// Localised name for a pattern, falling back to a readable form of the key so
/// a shape added to a newer backend still renders.
pub fn pattern_name(language: Language, kind: &str) -> String {
    name_of(language, kind)
}

/// One line describing a detected chart pattern.
pub fn pattern_summary(language: Language, pattern: &ChartPattern) -> String {
    let status = t(language, &pattern.status);
    let direction = t(language, &pattern.direction);
    let bars = pattern.bars_span;
    let fit = pattern.fit_error_pct;
    match language {
        Language::En => format!("{status} · {direction} · {bars} bars · fit error {fit:.0}% of its own height"),
        Language::Es => format!("{status} · {direction} · {bars} velas · error de ajuste {fit:.0}% de su propia altura"),
        Language::Fr => format!("{status} · {direction} · {bars} bougies · écart de forme {fit:.0}% de sa propre hauteur"),
        Language::Pt => format!("{status} · {direction} · {bars} velas · erro de ajuste {fit:.0}% da sua própria altura"),
    }
}

/// The levels a pattern defines, as one line.
pub fn pattern_levels(language: Language, pattern: &ChartPattern) -> String {
    let trigger = price(pattern.trigger_price);
    let invalidation = price(pattern.invalidation_price);
    let target = pattern.measured_target.map(price);
    let entry = t(language, if pattern.entry_style == "pullback" { "pullback" } else { "breakout" });
    match (language, target) {
        (Language::En, Some(target)) => format!("{entry} at {trigger} · invalid at {invalidation} · target {target}"),
        (Language::En, None) => format!("{entry} at {trigger} · invalid at {invalidation}"),
        (Language::Es, Some(target)) => format!("{entry} en {trigger} · inválido en {invalidation} · objetivo {target}"),
        (Language::Es, None) => format!("{entry} en {trigger} · inválido en {invalidation}"),
        (Language::Fr, Some(target)) => format!("{entry} à {trigger} · invalidé à {invalidation} · objectif {target}"),
        (Language::Fr, None) => format!("{entry} à {trigger} · invalidé à {invalidation}"),
        (Language::Pt, Some(target)) => format!("{entry} em {trigger} · inválido em {invalidation} · alvo {target}"),
        (Language::Pt, None) => format!("{entry} em {trigger} · inválido em {invalidation}"),
    }
}

/// One line for a candlestick formation, including whether its context holds.
pub fn candle_summary(language: Language, candle: &CandlePattern) -> String {
    let direction = t(language, &candle.direction);
    let ago = candle.bars_ago;
    let context = if candle.context_confirms {
        match language {
            Language::En => "in the context it is named for",
            Language::Es => "en el contexto que le da nombre",
            Language::Fr => "dans le contexte qui lui donne son nom",
            Language::Pt => "no contexto que lhe dá o nome",
        }
    } else {
        match language {
            Language::En => "without the preceding swing it needs",
            Language::Es => "sin el movimiento previo que necesita",
            Language::Fr => "sans le mouvement préalable nécessaire",
            Language::Pt => "sem o movimento anterior de que precisa",
        }
    };
    match language {
        Language::En if ago == 0 => format!("{direction} · on the last bar · {context}"),
        Language::En => format!("{direction} · {ago} bars ago · {context}"),
        Language::Es if ago == 0 => format!("{direction} · en la última vela · {context}"),
        Language::Es => format!("{direction} · hace {ago} velas · {context}"),
        Language::Fr if ago == 0 => format!("{direction} · sur la dernière bougie · {context}"),
        Language::Fr => format!("{direction} · il y a {ago} bougies · {context}"),
        Language::Pt if ago == 0 => format!("{direction} · na última vela · {context}"),
        Language::Pt => format!("{direction} · há {ago} velas · {context}"),
    }
}

/// One line for a support/resistance zone.
pub fn level_summary(language: Language, level: &Level) -> String {
    let role = t(language, &level.role);
    let touches = level.touches;
    let distance = level.distance_range_pct;
    match language {
        Language::En => format!("{role} · {touches} touches · {distance:+.0}% of the window's range away"),
        Language::Es => format!("{role} · {touches} toques · a {distance:+.0}% del rango de la ventana"),
        Language::Fr => format!("{role} · {touches} touches · à {distance:+.0}% de l'amplitude de la fenêtre"),
        Language::Pt => format!("{role} · {touches} toques · a {distance:+.0}% da amplitude da janela"),
    }
}

/// One line for a fitted trendline.
pub fn trendline_summary(language: Language, line: &Trendline) -> String {
    let role = t(language, &line.role);
    let touches = line.touches;
    let value = price(line.value_at_last_bar);
    let state = if line.broken {
        match language {
            Language::En => "broken",
            Language::Es => "rota",
            Language::Fr => "cassée",
            Language::Pt => "rompida",
        }
    } else {
        match language {
            Language::En => "intact",
            Language::Es => "intacta",
            Language::Fr => "intacte",
            Language::Pt => "intacta",
        }
    };
    match language {
        Language::En => format!("{role} · {touches} touches · at {value} · {state}"),
        Language::Es => format!("{role} · {touches} toques · en {value} · {state}"),
        Language::Fr => format!("{role} · {touches} touches · à {value} · {state}"),
        Language::Pt => format!("{role} · {touches} toques · em {value} · {state}"),
    }
}

/// A localised reading of the swing structure, rebuilt from the counts rather
/// than translated from the server's sentence.
pub fn structure_summary(language: Language, structure: &MarketStructure) -> String {
    let trend = t(language, &structure.trend);
    let position = structure.range_position_pct;
    let volatility = structure.volatility_ratio;
    match language {
        Language::En => format!("{trend} · price {position:.0}% up the window · last bar {volatility:.1}x the median"),
        Language::Es => format!("{trend} · precio al {position:.0}% del rango · última vela {volatility:.1}x la mediana"),
        Language::Fr => format!("{trend} · prix à {position:.0}% de l'amplitude · dernière bougie {volatility:.1}x la médiane"),
        Language::Pt => format!("{trend} · preço a {position:.0}% da amplitude · última vela {volatility:.1}x a mediana"),
    }
}

/// The plan's verdict, as a headline.
///
/// `stand_aside` is rendered as a real answer rather than as an absence: the
/// whole point of publishing it is that a reader treats it as the output.
pub fn plan_headline(language: Language, plan: &TradePlan) -> String {
    let bias = t(language, &plan.bias);
    let conviction = t(language, &plan.conviction);
    if !plan.is_actionable() {
        return match language {
            Language::En => format!("{bias} — the observations do not agree enough to define a level worth risking money at"),
            Language::Es => format!("{bias} — las observaciones no coinciden lo suficiente para definir un nivel donde valga la pena arriesgar dinero"),
            Language::Fr => format!("{bias} — les observations ne concordent pas assez pour définir un niveau qui justifie un risque"),
            Language::Pt => format!("{bias} — as observações não concordam o suficiente para definir um nível que justifique arriscar dinheiro"),
        };
    }
    format!("{bias} · {conviction}")
}

/// Reward-to-risk, or a dash. Never rendered as `0` when it is unknown.
pub fn reward_risk(value: Option<f64>) -> String {
    match value {
        Some(value) if value.is_finite() => format!("{value:.2}:1"),
        _ => "—".to_string(),
    }
}

/// A signed percentage with its sign always shown, so a fall never reads as a
/// rise because the minus was clipped.
pub fn signed_pct(value: f64) -> String {
    if !value.is_finite() {
        return "—".to_string();
    }
    format!("{value:+.2}%")
}

/// Colour class for a direction, shared by every list that shows one.
pub fn direction_tone(direction: &str) -> &'static str {
    match direction {
        "bullish" | "long" => "good",
        "bearish" | "short" => "poor",
        _ => "fair",
    }
}

/// Colour class for a pattern status.
pub fn status_tone(status: &str) -> &'static str {
    match status {
        "confirmed" => "good",
        "invalidated" => "poor",
        _ => "fair",
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::api::Calibration;
    use crate::i18n::Language;

    #[test]
    fn known_metrics_get_names_and_periods() {
        let (title, unit) = metric_label("rsi_14");
        assert_eq!(title, "RSI (14)");
        assert!(unit.contains("oversold"));
        assert_eq!(metric_label("price").0, "Last close");
        assert_eq!(metric_label("bollinger_position_20").0, "Position in Bollinger band (20)");
    }

    #[test]
    fn unknown_metrics_degrade_to_a_readable_name() {
        assert_eq!(metric_label("some_new_metric_9").0, "Some New Metric");
        assert_eq!(metric_label("weird").0, "Weird");
    }

    #[test]
    fn missing_values_render_as_a_dash_not_a_zero() {
        let reading = MetricReading { key: "rsi_14".into(), value: None, ..MetricReading::default() };
        assert_eq!(metric_value(&reading), "—");
        let nan = MetricReading { key: "rsi_14".into(), value: Some(f64::NAN), ..MetricReading::default() };
        assert_eq!(metric_value(&nan), "—");
    }

    #[test]
    fn volume_ratio_reads_as_a_multiple() {
        let reading = MetricReading {
            key: "volume_ratio_20".into(),
            value: Some(2.345),
            ..MetricReading::default()
        };
        assert_eq!(metric_value(&reading), "2.35x");
    }

    #[test]
    fn price_precision_follows_magnitude() {
        assert_eq!(price(64_250.4), "64250");
        assert_eq!(price(64.253), "64.25");
        assert_eq!(price(0.5432198), "0.5432");
        assert_eq!(price(0.00012345), "0.000123");
        assert_eq!(price(f64::NAN), "—");
    }

    #[test]
    fn quality_verdicts_span_the_range() {
        assert_eq!(quality_verdict(0.95).1, "good");
        assert_eq!(quality_verdict(0.65).1, "fair");
        assert_eq!(quality_verdict(0.2).1, "poor");
    }

    #[test]
    fn percent_clamps_out_of_range_scores() {
        assert_eq!(percent(0.5), "50%");
        assert_eq!(percent(1.7), "100%");
        assert_eq!(percent(-0.2), "0%");
    }

    #[test]
    fn calibration_summary_distinguishes_its_three_states() {
        let mut reading = ChartReading::default();
        assert!(calibration_summary(&reading).contains("not prices"));

        reading.calibration = Some(Calibration {
            source: "user_supplied".into(),
            ..Calibration::default()
        });
        assert!(calibration_summary(&reading).contains("you entered"));

        reading.calibration = Some(Calibration {
            source: "axis_ocr".into(),
            ticks_used: 4,
            max_residual_pct: 0.12,
            ..Calibration::default()
        });
        let summary = calibration_summary(&reading);
        assert!(summary.contains("4 axis labels"), "{summary}");
        assert!(summary.contains("0.12%"), "{summary}");
    }

    #[test]
    fn csv_header_names_the_units_it_is_actually_in() {
        let uncalibrated = ChartReading::default();
        assert!(bars_csv(&uncalibrated).starts_with("bar,open_panel_units,"));

        let calibrated = ChartReading { price_basis: "absolute".into(), ..ChartReading::default() };
        assert!(bars_csv(&calibrated).starts_with("bar,open_price,"));
    }

    #[test]
    fn csv_emits_one_row_per_bar() {
        let reading = ChartReading {
            price_basis: "absolute".into(),
            bars: (0..3)
                .map(|index| crate::api::ExtractedBar {
                    index,
                    open: 1.0,
                    high: 2.0,
                    low: 0.5,
                    close: 1.5,
                    volume: 10.0,
                    direction_known: true,
                })
                .collect(),
            ..ChartReading::default()
        };
        assert_eq!(bars_csv(&reading).lines().count(), 4, "header plus three bars");
    }

    #[test]
    fn pattern_names_localise_and_fall_back() {
        assert_eq!(pattern_name(Language::Es, "double_top"), "Doble techo");
        assert_eq!(pattern_name(Language::En, "double_top"), "Double Top");
        assert_eq!(pattern_name(Language::Fr, "diamond_bottom"), "Diamond Bottom");
    }

    #[test]
    fn every_pattern_summary_renders_in_every_language() {
        let pattern = ChartPattern {
            kind: "double_top".into(),
            status: "confirmed".into(),
            direction: "bearish".into(),
            bars_span: 24,
            fit_error_pct: 12.0,
            trigger_price: 100.0,
            invalidation_price: 110.0,
            measured_target: Some(90.0),
            entry_style: "breakout".into(),
            ..ChartPattern::default()
        };
        for language in Language::ALL {
            let summary = pattern_summary(language, &pattern);
            assert!(summary.contains("24"), "{summary}");
            assert!(!summary.contains('…'), "untranslated key in {summary}");
            let levels = pattern_levels(language, &pattern);
            assert!(levels.contains("100"), "{levels}");
            assert!(levels.contains("90"), "{levels}");
        }
    }

    #[test]
    fn a_pattern_with_no_target_omits_it_rather_than_printing_a_dash() {
        let pattern = ChartPattern {
            kind: "broadening_formation".into(),
            trigger_price: 100.0,
            invalidation_price: 95.0,
            measured_target: None,
            ..ChartPattern::default()
        };
        let line = pattern_levels(Language::En, &pattern);
        assert!(!line.contains("target"), "{line}");
    }

    #[test]
    fn candle_context_is_stated_either_way() {
        let mut candle = CandlePattern {
            kind: "hammer".into(),
            direction: "bullish".into(),
            bars_ago: 0,
            context_confirms: true,
            ..CandlePattern::default()
        };
        assert!(candle_summary(Language::En, &candle).contains("named for"));
        candle.context_confirms = false;
        assert!(candle_summary(Language::En, &candle).contains("without"));
        for language in Language::ALL {
            assert!(!candle_summary(language, &candle).is_empty());
        }
    }

    /// Standing aside is the plan's answer, not a missing one, so it must
    /// render as a sentence rather than as an empty headline.
    #[test]
    fn stand_aside_reads_as_a_verdict() {
        let plan = TradePlan { bias: "stand_aside".into(), conviction: "thin".into(), ..TradePlan::default() };
        for language in Language::ALL {
            let headline = plan_headline(language, &plan);
            assert!(headline.len() > 20, "{headline}");
            assert!(!headline.contains('…'), "{headline}");
        }
        let long = TradePlan { bias: "long".into(), conviction: "aligned".into(), ..TradePlan::default() };
        assert_eq!(plan_headline(Language::En, &long), "Long · Observations aligned");
    }

    #[test]
    fn reward_risk_shows_a_dash_rather_than_zero_when_unknown() {
        assert_eq!(reward_risk(None), "—");
        assert_eq!(reward_risk(Some(f64::NAN)), "—");
        assert_eq!(reward_risk(Some(2.5)), "2.50:1");
    }

    #[test]
    fn signed_percentages_keep_their_sign() {
        assert_eq!(signed_pct(1.5), "+1.50%");
        assert_eq!(signed_pct(-1.5), "-1.50%");
        assert_eq!(signed_pct(f64::INFINITY), "—");
    }

    #[test]
    fn tones_map_direction_and_status() {
        assert_eq!(direction_tone("bullish"), "good");
        assert_eq!(direction_tone("bearish"), "poor");
        assert_eq!(direction_tone("neutral"), "fair");
        assert_eq!(status_tone("confirmed"), "good");
        assert_eq!(status_tone("invalidated"), "poor");
        assert_eq!(status_tone("forming"), "fair");
    }
}
