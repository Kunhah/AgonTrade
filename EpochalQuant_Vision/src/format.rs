//! Turning the API's raw keys and numbers into something a person reads.
//!
//! Two rules run through this file. Numbers are shown at a precision the
//! measurement actually supports — a pixel-derived price quoted to eight
//! decimals is a lie about accuracy. And metric keys get real names with real
//! units, because `bollinger_position_20 = 91.4` means nothing to the person
//! this app is for.

use crate::api::{ChartReading, MetricReading};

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

#[cfg(test)]
mod tests {
    use super::*;
    use crate::api::Calibration;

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
}
