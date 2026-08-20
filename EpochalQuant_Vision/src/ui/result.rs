//! The result screen.
//!
//! Ordered by what a reader needs first: how much to trust this, then what the
//! indicators say, then the detections, then the raw bars. The uncertainty is
//! at the top rather than in fine print at the bottom, because a quality caveat
//! placed after the conclusion is a caveat nobody reads.

use dioxus::prelude::*;

use crate::api::{
    self, CandlePattern, ChartPattern, ChartReading, Level, MetricReading, PatternReport,
    ScannerReport, TradePlan, Trendline,
};
use crate::format;
use crate::i18n::t;
use crate::ui::{Caveat, Explain, Header, SectionCard, StatusBanner, Upsell};
use crate::{Screen, Status, Store};

#[component]
pub fn ResultScreen() -> Element {
    let store = use_context::<Store>();
    let Some(response) = store.result.read().clone() else {
        return rsx! {
            Header { title: "No reading yet".to_string(), subtitle: None }
            p { class: "muted", "Take a photo of a chart to get started." }
        };
    };
    let reading = response.reading;
    let scanner = response.scanner;
    let patterns = response.patterns;
    let plan = response.plan;

    rsx! {
        Header {
            title: title_for(&reading),
            subtitle: Some(format::calibration_summary(&reading)),
        }
        StatusBanner {}
        QualityCard { reading: reading.clone() }
        if !reading.is_calibrated() {
            CalibrationPrompt { reading: reading.clone() }
        }
        // Ordered by what a reader needs first: the verdict and where it would
        // be wrong, then the structure behind it, then the raw measurements.
        PlanCard { plan: plan.clone() }
        StructureCard { patterns: patterns.clone() }
        PatternsCard { patterns: patterns.clone() }
        CandlesCard { patterns: patterns.clone() }
        LevelsCard { patterns: patterns.clone() }
        MetricsCard { scanner: scanner.clone(), calibrated: reading.is_calibrated() }
        SetupsCard { scanner: scanner.clone() }
        BarsCard { reading: reading.clone() }
        for caveat in patterns.caveats.iter() {
            Caveat { text: caveat.clone() }
        }
        LiveDataBridge { symbol: reading.symbol.clone().unwrap_or_default() }
        Upsell {
            reason: "This reads one chart you photographed. The platform runs the same detectors \
                     across live markets, backtests what it finds, and tells you when it does not \
                     hold up."
                .to_string(),
        }
    }
}

// ---------------------------------------------------------------------------
// The plan
// ---------------------------------------------------------------------------

/// The trade plan, with its counter-case on the same card.
///
/// The competing readers put a generated paragraph here. This shows the same
/// artefact — direction, entry, stop, targets, reward-to-risk — plus two things
/// a paragraph cannot have: the checks the plan passed or failed, and the
/// evidence that pointed the other way. Both are on this card rather than
/// behind a tap, because the disconfirming case is exactly what gets skipped.
#[component]
fn PlanCard(plan: TradePlan) -> Element {
    let store = use_context::<Store>();
    let language = store.language();
    let tone = format::direction_tone(&plan.bias);
    let mut showing_evidence = use_signal(|| false);

    rsx! {
        div { class: "card",
            div { class: "between",
                div { class: "grow",
                    h3 { "{t(language, \"plan\")}" }
                    p { class: "tiny", "{format::plan_headline(language, &plan)}" }
                }
                span { class: "pill {tone}",
                    Explain { term: "stand_aside".to_string(), label: t(language, &plan.bias).to_string() }
                }
            }

            if plan.is_actionable() {
                if let Some(entry) = plan.entry.as_ref() {
                    div { class: "metric",
                        div { class: "grow",
                            div { "{t(language, \"entry\")}" }
                            div { class: "tiny", "{t(language, &entry.style)}" }
                        }
                        div { class: "value", "{format::price(entry.reference_price)}" }
                    }
                }
                if let Some(stop) = plan.stop.as_ref() {
                    div { class: "metric",
                        div { class: "grow",
                            div { "{t(language, \"stop\")}" }
                            div { class: "tiny", "{stop.basis.replace('_', \" \")} · {stop.noise_multiple:.1}x median bar" }
                        }
                        div { class: "value", "{format::price(stop.price)}" }
                    }
                }
                for target in plan.targets.iter() {
                    div { class: "metric",
                        div { class: "grow",
                            div { "{t(language, \"target\")}" }
                            div { class: "tiny",
                                Explain {
                                    term: target.basis.clone(),
                                    label: target.basis.replace('_', " "),
                                }
                            }
                        }
                        div { class: "value", "{format::price(target.price)}" }
                    }
                }
                div { class: "metric",
                    div { class: "grow",
                        Explain { term: "reward_risk".to_string(), label: "Reward to risk".to_string() }
                        div { class: "tiny",
                            "nearest {format::reward_risk(plan.reward_risk)} · best {format::reward_risk(plan.best_reward_risk)}"
                        }
                    }
                    div { class: "value", "{format::reward_risk(plan.best_reward_risk)}" }
                }
                if let Some(sizing) = plan.sizing.as_ref() {
                    p { class: "tiny", "{sizing.note}" }
                    if let Some(example) = sizing.example.as_ref() {
                        p { class: "tiny", "{example}" }
                    }
                }
                p { class: "tiny", "{plan.invalidation_summary}" }
            }

            // The checks, always. A plan that was downgraded says which gate it
            // failed rather than just showing a quieter verdict.
            for check in plan.checks.iter() {
                div { class: "check",
                    span { class: if check.passed { "pill good" } else { "pill poor" },
                        if check.passed { "pass" } else { "fail" }
                    }
                    span { class: "tiny grow", "{check.detail}" }
                }
            }

            button {
                class: "link",
                onclick: move |_| { let next = !*showing_evidence.read(); showing_evidence.set(next); },
                if *showing_evidence.read() {
                    "{t(language, \"hide\")}"
                } else {
                    "Show all {plan.observations.len()} observations"
                }
            }

            if *showing_evidence.read() {
                h3 { style: "margin-top:0.75rem;", "{t(language, \"evidence_for\")}" }
                for line in plan.reasoning.iter() {
                    p { class: "tiny", "• {line}" }
                }
                h3 { style: "margin-top:0.75rem;", "{t(language, \"evidence_against\")}" }
                for line in plan.against.iter() {
                    p { class: "tiny", "• {line}" }
                }
                h3 { style: "margin-top:0.75rem;", "Every observation, with its weight" }
                div { class: "scroll-x",
                    table {
                        thead {
                            tr {
                                th { "Source" }
                                th { "Detail" }
                                th { "Weight" }
                            }
                        }
                        tbody {
                            for observation in plan.observations.iter() {
                                tr {
                                    td { "{observation.source.replace('_', \" \")}" }
                                    td { "{observation.detail}" }
                                    td { "{observation.weight:+.2}" }
                                }
                            }
                        }
                    }
                }
            }

            for caveat in plan.caveats.iter() {
                p { class: "tiny", "{caveat}" }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// The pattern layer
// ---------------------------------------------------------------------------

#[component]
fn StructureCard(patterns: PatternReport) -> Element {
    let store = use_context::<Store>();
    let language = store.language();
    let structure = patterns.structure;
    if structure.trend.is_empty() {
        return rsx! {};
    }
    rsx! {
        div { class: "card",
            div { class: "between",
                h3 { "{t(language, \"structure\")}" }
                span { class: "pill", "{t(language, &structure.trend)}" }
            }
            p { class: "tiny", "{format::structure_summary(language, &structure)}" }
            if !structure.swing_sequence.is_empty() {
                p { class: "tiny", "Swings: {structure.swing_sequence}" }
            }
            div { class: "metric",
                div { class: "grow", "Higher highs / higher lows" }
                div { class: "value", "{structure.higher_highs} / {structure.higher_lows}" }
            }
            div { class: "metric",
                div { class: "grow", "Lower highs / lower lows" }
                div { class: "value", "{structure.lower_highs} / {structure.lower_lows}" }
            }
            div { class: "metric",
                div { class: "grow",
                    div { "Recent bars closing up" }
                    div { class: "tiny", "last 20 bars" }
                }
                div { class: "value", "{structure.participation_pct:.0}%" }
            }
        }
    }
}

#[component]
fn PatternsCard(patterns: PatternReport) -> Element {
    let store = use_context::<Store>();
    let language = store.language();
    let list = patterns.chart_patterns;

    rsx! {
        SectionCard { title: t(language, "chart_patterns").to_string(), count: Some(list.len()),
            if list.is_empty() {
                p { class: "muted",
                    "None. The detectors look for twenty-odd classical shapes, all with stated \
                     tolerances — finding nothing is a real answer, not a failure."
                }
            }
            for pattern in list.iter() {
                PatternRow { pattern: pattern.clone() }
            }
            if !list.is_empty() {
                p { class: "tiny",
                    "Every shape here was detected from proportions rather than prices, so the \
                     same shapes are found with or without a price scale."
                }
            }
        }
    }
}

#[component]
fn PatternRow(pattern: ChartPattern) -> Element {
    let store = use_context::<Store>();
    let language = store.language();
    let tone = format::status_tone(&pattern.status);
    rsx! {
        div { class: "setup",
            div { class: "between",
                span { class: "name",
                    Explain {
                        term: pattern.kind.clone(),
                        label: format::pattern_name(language, &pattern.kind),
                    }
                }
                span { class: "pill {tone}", "{t(language, &pattern.status)}" }
            }
            p { class: "tiny", "{format::pattern_summary(language, &pattern)}" }
            p { class: "tiny", "{format::pattern_levels(language, &pattern)}" }
            if let Some(volume) = pattern.volume.as_ref() {
                p { class: "tiny",
                    span { class: if volume.matches_textbook { "pill good" } else { "pill fair" },
                        if volume.matches_textbook { "volume agrees" } else { "volume differs" }
                    }
                    " {volume.note}"
                }
            }
            p { class: "tiny", "{pattern.what_would_invalidate}" }
        }
    }
}

#[component]
fn CandlesCard(patterns: PatternReport) -> Element {
    let store = use_context::<Store>();
    let language = store.language();
    let list: Vec<CandlePattern> =
        patterns.candlesticks.iter().filter(|candle| candle.bars_ago <= 4).cloned().collect();

    rsx! {
        SectionCard { title: t(language, "candlesticks").to_string(), count: Some(list.len()),
            if list.is_empty() {
                p { class: "muted", "{t(language, \"none_found\")}" }
            }
            for candle in list.iter() {
                div { class: "setup",
                    div { class: "between",
                        span { class: "name",
                            Explain {
                                term: candle.kind.clone(),
                                label: format::pattern_name(language, &candle.kind),
                            }
                        }
                        span { class: if candle.context_confirms { "pill good" } else { "pill fair" },
                            "{t(language, &candle.direction)}"
                        }
                    }
                    p { class: "tiny", "{format::candle_summary(language, candle)}" }
                }
            }
            if !list.is_empty() {
                p { class: "tiny",
                    "A formation without the swing it is named for is the same three numbers and a \
                     different meaning, so each one says which it is."
                }
            }
        }
    }
}

#[component]
fn LevelsCard(patterns: PatternReport) -> Element {
    let store = use_context::<Store>();
    let language = store.language();
    let levels: Vec<Level> = patterns.levels;
    let lines: Vec<Trendline> = patterns.trendlines;

    rsx! {
        SectionCard { title: t(language, "levels").to_string(), count: Some(levels.len()),
            if levels.is_empty() {
                p { class: "muted",
                    "No price was touched often enough to count as a level in this window."
                }
            }
            for level in levels.iter() {
                div { class: "metric",
                    div { class: "grow",
                        Explain { term: level.role.clone(), label: t(language, &level.role).to_string() }
                        div { class: "tiny", "{format::level_summary(language, level)}" }
                    }
                    div { class: "value", "{format::price(level.price)}" }
                }
            }

            if !lines.is_empty() {
                h3 { style: "margin-top:1rem;", "{t(language, \"trendlines\")}" }
                for line in lines.iter() {
                    div { class: "metric",
                        div { class: "grow",
                            Explain { term: "trendline".to_string(), label: t(language, &line.role).to_string() }
                            div { class: "tiny", "{format::trendline_summary(language, line)}" }
                        }
                        div { class: "value", "{format::price(line.value_at_last_bar)}" }
                    }
                }
            }
        }
    }
}

/// The step from "I photographed a chart" to "what is this instrument actually
/// doing" — funding, open interest, order flow on the live market, without
/// retyping the ticker.
///
/// Only offered when the reading carries a symbol, because without one there
/// is nothing to look up and a button that opens an empty screen is worse than
/// no button.
#[component]
fn LiveDataBridge(symbol: String) -> Element {
    let store = use_context::<Store>();
    if symbol.trim().is_empty() {
        return rsx! {
            p { class: "tiny",
                "This reading has no ticker attached, so it cannot be matched to a live market. \
                 Type the symbol on the capture screen and the live tools open with one tap."
            }
        };
    }
    let label = symbol.trim().to_uppercase();
    rsx! {
        button {
            class: "primary block",
            style: "margin-top:0.5rem;",
            onclick: {
                let label = label.clone();
                move |_| crate::ui::markets::open_markets_for(store, &label)
            },
            "See {label} on live market data →"
        }
        p { class: "tiny",
            "The photo told you what the chart shows. The live tools tell you what the book, the \
             funding and the open interest are doing right now — measurements the picture cannot \
             contain."
        }
    }
}

fn title_for(reading: &ChartReading) -> String {
    match reading.symbol.as_deref().filter(|value| !value.is_empty()) {
        Some(symbol) => match reading.timeframe.as_deref().filter(|value| !value.is_empty()) {
            Some(timeframe) => format!("{symbol} · {timeframe}"),
            None => symbol.to_string(),
        },
        None => format::chart_type_label(&reading.chart_type).to_string(),
    }
}

#[component]
fn QualityCard(reading: ChartReading) -> Element {
    let (verdict, tone) = format::quality_verdict(reading.quality);
    rsx! {
        div { class: "card",
            div { class: "between",
                div { class: "grow",
                    h3 { "{verdict}" }
                    p { class: "tiny",
                        "{format::chart_type_label(&reading.chart_type)} · "
                        "{reading.bars.len()} bars read · "
                        "identified with {format::percent(reading.chart_type_confidence)} confidence"
                    }
                }
                span { class: "pill {tone}", "{format::percent(reading.quality)}" }
            }
            if reading.bars_from_line {
                div { class: "notice",
                    "Bars were reconstructed from a price line, so the highs and lows are the line's \
                     extremes within each bar — not true bar extremes."
                }
            }
            for warning in reading.warnings.iter() {
                div { class: "notice", "{warning}" }
            }
        }
    }
}

/// Offer to calibrate after the fact.
///
/// This exists because the most common way to get a half-useful reading is to
/// skip the price boxes on the capture screen, and the fix should not cost the
/// user another photo or another daily reading. The bars are already on the
/// device; only they are sent.
#[component]
fn CalibrationPrompt(reading: ChartReading) -> Element {
    let mut store = use_context::<Store>();
    let mut high = use_signal(String::new);
    let mut low = use_signal(String::new);
    let busy = store.status.read().is_busy();

    let apply = move |_| {
        let hints = crate::api::Hints {
            price_high: high.read().clone(),
            price_low: low.read().clone(),
            ..crate::api::Hints::default()
        };
        let bounds = match hints.bounds() {
            Ok(Some(bounds)) => bounds,
            Ok(None) => {
                store.fail("Enter both the highest and the lowest price shown on the chart.");
                return;
            }
            Err(problem) => {
                store.fail(problem);
                return;
            }
        };
        store.status.set(Status::Busy("Applying the price scale…".to_string()));
        spawn(async move {
            let base = store.settings.read().api_base.clone();
            let session = store.session.read().clone();
            let bars = store
                .result
                .read()
                .as_ref()
                .map(|response| response.reading.bars.clone())
                .unwrap_or_default();
            if bars.is_empty() {
                store.fail("This reading has no bars to rescale. Take the photo again.");
                return;
            }
            match api::rescan(&base, &session, &bars, true, Some(bounds)).await {
                Ok(scan) => {
                    apply_rescale(&mut store, scan, bounds);
                    store.status.set(Status::Notice(
                        "Price scale applied. Every indicator is now available.".to_string(),
                    ));
                }
                Err(message) => store.fail(message),
            }
        });
    };

    let _ = reading;
    rsx! {
        div { class: "card",
            h3 { "Add the price scale" }
            p { class: "tiny",
                "We could not read the price axis, so the shape below is real but the levels are not \
                 prices. Type the highest and lowest price your chart shows and the rest of the \
                 indicators unlock — your photo is not uploaded again."
            }
            div { class: "fields-2",
                div { class: "field",
                    label { "Highest price" }
                    input {
                        r#type: "text",
                        value: "{high}",
                        placeholder: "70500",
                        oninput: move |event| high.set(event.value()),
                    }
                }
                div { class: "field",
                    label { "Lowest price" }
                    input {
                        r#type: "text",
                        value: "{low}",
                        placeholder: "61000",
                        oninput: move |event| low.set(event.value()),
                    }
                }
            }
            button { class: "primary block", disabled: busy, onclick: apply, "Apply price scale" }
        }
    }
}

/// Map the stored reading onto the supplied price range and swap in the new
/// scanner report, keeping the app's copy consistent with what the server just
/// computed.
fn apply_rescale(store: &mut Store, scan: api::ScanResponse, bounds: (f64, f64)) {
    let Some(mut response) = store.result.read().clone() else {
        return;
    };
    let (high, low) = bounds;
    let observed_high = response.reading.bars.iter().map(|bar| bar.high).fold(f64::NEG_INFINITY, f64::max);
    let observed_low = response.reading.bars.iter().map(|bar| bar.low).fold(f64::INFINITY, f64::min);
    let span = observed_high - observed_low;
    if span.is_finite() && span > 0.0 {
        // The same affine map the server applied, so the bars the user can
        // export match the metrics they are being shown.
        let scale = (high - low) / span;
        for bar in &mut response.reading.bars {
            bar.open = low + (bar.open - observed_low) * scale;
            bar.high = low + (bar.high - observed_low) * scale;
            bar.low = low + (bar.low - observed_low) * scale;
            bar.close = low + (bar.close - observed_low) * scale;
        }
    }
    response.reading.price_basis = "absolute".to_string();
    response.reading.calibration = Some(crate::api::Calibration {
        kind: "linear".to_string(),
        source: "user_supplied".to_string(),
        ticks_used: 2,
        ..crate::api::Calibration::default()
    });
    // All four layers, not just the indicator panel: calibration changes what
    // every level in the pattern report and the plan *means*, so showing the
    // old ones beside rescaled indicators would put two price bases on one
    // screen.
    response.scanner = scan.scanner;
    response.patterns = scan.patterns;
    response.plan = scan.plan;
    if !scan.education.is_empty() {
        response.education = scan.education;
    }
    store.history.write().update_latest(
        response.reading.clone(),
        response.scanner.clone(),
        response.patterns.clone(),
        response.plan.clone(),
    );
    store.result.set(Some(response));
}

#[component]
fn MetricsCard(scanner: ScannerReport, calibrated: bool) -> Element {
    if scanner.metrics.is_empty() {
        return rsx! {
            div { class: "card",
                h3 { "Indicators" }
                p { class: "muted",
                    {scanner.note.unwrap_or_else(|| "No indicators could be computed for this chart.".to_string())}
                }
            }
        };
    }
    let available: Vec<MetricReading> =
        scanner.metrics.iter().filter(|m| m.value.is_some()).cloned().collect();
    let withheld: Vec<MetricReading> =
        scanner.metrics.iter().filter(|m| m.value.is_none()).cloned().collect();

    rsx! {
        div { class: "card",
            div { class: "between",
                h3 { "Indicators" }
                span { class: "tiny", "{scanner.bars_used} bars" }
            }
            if let Some(note) = scanner.note.clone() {
                div { class: "notice", "{note}" }
            }
            for metric in available.iter() {
                MetricRow { metric: metric.clone() }
            }

            if !withheld.is_empty() {
                h3 { style: "margin-top:1rem;", "Not available" }
                p { class: "tiny",
                    if calibrated {
                        "These need more bars than this chart showed."
                    } else {
                        "These depend on the price scale. They are withheld rather than shown wrong — \
                         add the highest and lowest price above to compute them."
                    }
                }
                for metric in withheld.iter() {
                    MetricRow { metric: metric.clone() }
                }
            }
        }
    }
}

#[component]
fn MetricRow(metric: MetricReading) -> Element {
    let (title, unit) = format::metric_label(&metric.key);
    let class = if metric.value.is_some() { "metric" } else { "metric unavailable" };
    rsx! {
        div { class: "{class}",
            div { class: "grow",
                div { "{title}" }
                div { class: "tiny",
                    {metric.unavailable_reason.clone().unwrap_or_else(|| unit.to_string())}
                }
            }
            div { class: "value", "{format::metric_value(&metric)}" }
        }
    }
}

#[component]
fn SetupsCard(scanner: ScannerReport) -> Element {
    rsx! {
        div { class: "card",
            h3 { "Setups detected" }
            if scanner.setups.is_empty() {
                p { class: "muted",
                    "None. The detectors look for a completed range-compression breakout or a \
                     double top/bottom whose neckline has broken — finding nothing is a real answer, \
                     not a failure."
                }
            } else {
                for caveat in scanner.setup_caveats.iter() {
                    div { class: "notice", "{caveat}" }
                }
                for setup in scanner.setups.iter() {
                    div { class: "setup",
                        div { class: "between",
                            span { class: "name", "{prettify_setup(&setup.kind)}" }
                            span { class: "pill", "{setup.direction}" }
                        }
                        p { class: "tiny", "{setup.explanation}" }
                        p { class: "tiny",
                            "Trigger {format::price(setup.trigger_price)} · "
                            "invalidation {format::price(setup.invalidation_price)} · "
                            "rank score {setup.score:.0}/100"
                        }
                    }
                }
                p { class: "tiny",
                    "The score ranks simultaneous detections. It is not a probability of profit."
                }
            }
        }
    }
}

fn prettify_setup(kind: &str) -> String {
    match kind {
        "range_compression_breakout" => "Range compression breakout".to_string(),
        "double_top_breakdown" => "Double top breakdown".to_string(),
        "double_bottom_breakout" => "Double bottom breakout".to_string(),
        other => other.replace('_', " "),
    }
}

#[component]
fn BarsCard(reading: ChartReading) -> Element {
    let mut open = use_signal(|| false);
    let mut copied = use_signal(|| false);
    let expanded = *open.read();
    let unit = if reading.is_calibrated() { "price" } else { "panel units" };
    let bars = reading.bars.clone();

    rsx! {
        div { class: "card",
            div { class: "between",
                div { class: "grow",
                    h3 { "The measured bars" }
                    p { class: "tiny", "{bars.len()} bars, in {unit}. This is the data every number above came from." }
                }
                button {
                    onclick: move |_| { let next = !expanded; open.set(next); },
                    if expanded { "Hide" } else { "Show" }
                }
            }

            if expanded {
                div { class: "scroll-x scroll-y",
                    table {
                        thead {
                            tr {
                                th { "#" }
                                th { "Open" }
                                th { "High" }
                                th { "Low" }
                                th { "Close" }
                                th { "Vol" }
                            }
                        }
                        tbody {
                            for bar in bars.iter() {
                                tr {
                                    td { "{bar.index}" }
                                    td { "{format::price(bar.open)}" }
                                    td { "{format::price(bar.high)}" }
                                    td { "{format::price(bar.low)}" }
                                    td { "{format::price(bar.close)}" }
                                    td { "{bar.volume:.0}" }
                                }
                            }
                        }
                    }
                }
                button {
                    class: "link",
                    onclick: move |_| {
                        // Written to the app's own directory rather than the
                        // clipboard: a several-thousand-character CSV in a
                        // phone clipboard is unusable, and a file can be shared.
                        let csv = format::bars_csv(&reading);
                        let saved = crate::storage::data_dir()
                            .map(|dir| dir.join("last_reading.csv"))
                            .is_some_and(|path| std::fs::write(path, csv).is_ok());
                        copied.set(saved);
                    },
                    if *copied.read() { "Saved last_reading.csv to app storage" } else { "Export as CSV" }
                }
            }
        }
    }
}

/// Re-exported so the history screen can show a stored reading with the same
/// components rather than a second, drifting implementation.
#[component]
pub fn StoredReading(
    reading: ChartReading,
    scanner: ScannerReport,
    patterns: PatternReport,
    plan: TradePlan,
) -> Element {
    let calibrated = reading.is_calibrated();
    rsx! {
        QualityCard { reading: reading.clone() }
        PlanCard { plan }
        StructureCard { patterns: patterns.clone() }
        PatternsCard { patterns: patterns.clone() }
        CandlesCard { patterns: patterns.clone() }
        LevelsCard { patterns }
        MetricsCard { scanner: scanner.clone(), calibrated }
        SetupsCard { scanner }
        BarsCard { reading }
    }
}

/// Navigate back to the live result.
#[component]
pub fn BackToResult() -> Element {
    let mut store = use_context::<Store>();
    rsx! {
        button { class: "link", onclick: move |_| store.screen.set(Screen::Result), "← Back to the latest reading" }
    }
}
