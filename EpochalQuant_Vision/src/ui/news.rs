//! Headlines for the watchlist, or for one asset, with a tone score.
//!
//! The competing readers put a green or red dot on every headline and say
//! nothing about how often it is wrong. This screen shows the same badge and
//! three things beside it:
//!
//! * **`unclear` is a badge too.** The classifier declines to call roughly two
//!   headlines in five on text it has not seen, and that shows on screen
//!   rather than being forced into a green or a red dot.
//! * **The terms that produced the score** are one tap away, so a reader can
//!   see that "crashes through resistance" scored bullish because the phrase
//!   matched, not because a model felt that way.
//! * **The measured accuracy** is on the screen, from a corpus written before
//!   the lexicon was tuned.

use dioxus::prelude::*;

use crate::i18n::t;
use crate::market;
use crate::ui::{Caveat, CoverageLine, Header, StatusBanner};
use crate::{Status, Store};

#[component]
pub fn NewsScreen() -> Element {
    let store = use_context::<Store>();
    let language = store.language();
    let mut filter = use_signal(String::new);
    let feed = use_signal(|| None::<serde_json::Value>);
    let busy = store.status.read().is_busy();

    // A free function rather than a closure: several controls need to trigger
    // the same fetch, and a closure that captures signals is `FnMut`, so it
    // cannot be called from more than one event handler.
    let load = load_headlines;

    // Load once on arrival, unfiltered.
    //
    // `attempted` is what stops a failed load from re-firing: the effect re-runs
    // whenever a signal it read changes, and failing changes `status`, so the
    // error path would otherwise loop. Every button below can still retry.
    let mut attempted = use_signal(|| false);
    use_effect(move || {
        if *attempted.read() || feed.read().is_some() || store.status.read().is_busy() {
            return;
        }
        attempted.set(true);
        load(store, feed, String::new());
    });

    let value = feed.read().clone();
    let watchlist = store.settings.read().watchlist.clone();

    rsx! {
        Header {
            title: t(language, "news").to_string(),
            subtitle: Some(
                "Public feeds, matched to an asset by the words in the headline, each scored for \
                 the tone of its wording."
                    .to_string(),
            ),
        }
        StatusBanner {}

        div { class: "card",
            div { class: "field",
                label { "{t(language, \"symbol\")}" }
                input {
                    r#type: "text",
                    value: "{filter}",
                    placeholder: "BTCUSDT",
                    oninput: move |event| filter.set(event.value()),
                }
            }
            div { class: "chips",
                button {
                    class: "chip",
                    onclick: move |_| { filter.set(String::new()); load(store, feed, String::new()); },
                    "All"
                }
                for symbol in watchlist.iter() {
                    button {
                        class: "chip",
                        onclick: {
                            let symbol = symbol.clone();
                            move |_| { filter.set(symbol.clone()); load(store, feed, symbol.clone()); }
                        },
                        "{symbol}"
                    }
                }
            }
            button {
                class: "primary block",
                disabled: busy,
                onclick: move |_| load(store, feed, filter.read().clone()),
                "{t(language, \"refresh\")}"
            }
        }

        match value {
            Some(value) => rsx! { Feed { value } },
            None if busy => rsx! { p { class: "muted", "{t(language, \"loading\")}" } },
            None => rsx! { p { class: "muted", "No headlines loaded." } },
        }
    }
}

/// Fetch the feed, optionally filtered to one symbol.
///
/// `Store` and `Signal` are both `Copy`, so this takes them by value and any
/// number of handlers can call it.
fn load_headlines(mut store: Store, mut feed: Signal<Option<serde_json::Value>>, symbol: String) {
    store.status.set(Status::Busy("Loading headlines…".to_string()));
    spawn(async move {
        let base = store.settings.read().api_base.clone();
        let session = store.session.read().clone();
        let query = if symbol.trim().is_empty() {
            String::new()
        } else {
            // Uppercased and trimmed here rather than trusted from the field:
            // it is interpolated into a query string.
            format!("?symbol={}", symbol.trim().to_uppercase())
        };
        match market::fetch(&base, &session, "/api/market/news", &query).await {
            Ok(value) => {
                feed.set(Some(value));
                store.status.set(Status::Idle);
            }
            Err(message) => store.fail(message),
        }
    });
}

#[component]
fn Feed(value: serde_json::Value) -> Element {
    let items = value.get("items").and_then(|items| items.as_array()).cloned().unwrap_or_default();
    let coverage = value
        .get("coverage")
        .and_then(|coverage| coverage.get("statement"))
        .and_then(|statement| statement.as_str())
        .map(str::to_string);
    let caveat = value.get("caveat").and_then(|caveat| caveat.as_str()).unwrap_or_default().to_string();

    let tone = value.get("tone").cloned().unwrap_or_default();
    let accuracy = value.get("tone_accuracy").cloned().unwrap_or_default();

    rsx! {
        CoverageLine { statement: coverage }
        FeedTone { tone, accuracy }

        if items.is_empty() {
            div { class: "card",
                p { class: "muted",
                    "Nothing in the feeds mentioned that asset. Matching is whole-word against the \
                     ticker and the asset's common name, so a thinly-covered token often has no \
                     headlines at all rather than irrelevant ones."
                }
            }
        }

        for item in items.iter() {
            div { class: "card",
                div { class: "between",
                    h3 { style: "margin:0;", "{item.get(\"title\").and_then(|value| value.as_str()).unwrap_or_default()}" }
                    ToneBadge { sentiment: item.get("sentiment").cloned().unwrap_or_default() }
                }
                ToneTerms { sentiment: item.get("sentiment").cloned().unwrap_or_default() }
                p { class: "tiny",
                    "{item.get(\"source\").and_then(|value| value.as_str()).unwrap_or_default()}"
                    if let Some(matched) = item.get("matched_terms").and_then(|value| value.as_array()) {
                        if !matched.is_empty() {
                            " · matched: "
                            {matched.iter().filter_map(|value| value.as_str()).collect::<Vec<_>>().join(", ")}
                        }
                    }
                }
                if let Some(summary) = item.get("summary").and_then(|value| value.as_str()) {
                    p { class: "muted", "{summary}" }
                }
                if let Some(link) = item.get("link").and_then(|value| value.as_str()) {
                    if link.starts_with("https://") {
                        a { class: "link", href: "{link}", "Open the article →" }
                    }
                }
            }
        }

        Caveat { text: caveat }
    }
}

/// The tone across the returned headlines, and how often the classifier is
/// right when it commits.
#[component]
fn FeedTone(tone: serde_json::Value, accuracy: serde_json::Value) -> Element {
    let label = tone.get("tone").and_then(|value| value.as_str()).unwrap_or("unclear");
    let reading = tone.get("reading").and_then(|value| value.as_str()).unwrap_or_default();
    if reading.is_empty() {
        return rsx! {};
    }
    let precision = accuracy
        .get("precision_when_confident")
        .and_then(|value| value.as_f64())
        .unwrap_or(0.0)
        * 100.0;
    let coverage = accuracy.get("coverage").and_then(|value| value.as_f64()).unwrap_or(0.0) * 100.0;
    let sign_errors = accuracy.get("sign_errors").and_then(|value| value.as_u64()).unwrap_or(0);
    let headlines = accuracy.get("headlines").and_then(|value| value.as_u64()).unwrap_or(0);

    rsx! {
        div { class: "card",
            div { class: "between",
                h3 { style: "margin:0;", "Tone across these headlines" }
                span { class: "pill {tone_class(label)}", "{label}" }
            }
            p { class: "tiny", "{reading}" }
            div { class: "metric",
                div { class: "grow",
                    div { "Right when it commits" }
                    div { class: "tiny", "on {headlines} headlines it had never seen" }
                }
                div { class: "value", "{precision:.0}%" }
            }
            div { class: "metric",
                div { class: "grow",
                    div { "Headlines it will call at all" }
                    div { class: "tiny", "the rest come back as unclear, which is a real answer" }
                }
                div { class: "value", "{coverage:.0}%" }
            }
            p { class: "tiny",
                "{sign_errors} of those confident calls pointed the wrong way. This reads the \
                 wording of a headline — it does not know whether the market had already priced \
                 the news in, and it is not a forecast."
            }
        }
    }
}

/// The tone badge on one headline.
#[component]
fn ToneBadge(sentiment: serde_json::Value) -> Element {
    let tone = sentiment.get("tone").and_then(|value| value.as_str()).unwrap_or("unclear");
    let hedged = sentiment.get("hedged").and_then(|value| value.as_bool()).unwrap_or(false);
    rsx! {
        span { class: "pill {tone_class(tone)}", style: "flex:0 0 auto;",
            "{tone}"
            if hedged { " ·  hedged" }
        }
    }
}

/// The terms behind a score, so the badge can be taken apart.
///
/// Shown inline rather than behind a tap: a reader who cannot see why a
/// headline was called bullish has been given a verdict, not a measurement.
#[component]
fn ToneTerms(sentiment: serde_json::Value) -> Element {
    if let Some(reason) = sentiment.get("abstained_because").and_then(|value| value.as_str()) {
        return rsx! { p { class: "tiny", "{reason}" } };
    }
    let matches = sentiment.get("matches").and_then(|value| value.as_array()).cloned().unwrap_or_default();
    if matches.is_empty() {
        return rsx! {};
    }
    rsx! {
        div { class: "chips", style: "margin-top:0.35rem;",
            for entry in matches.iter() {
                span {
                    class: "chip",
                    style: "cursor:default;",
                    "{entry.get(\"term\").and_then(|value| value.as_str()).unwrap_or_default()} "
                    "{entry.get(\"weight\").and_then(|value| value.as_f64()).unwrap_or(0.0):+.1}"
                    if let Some(modifiers) = entry.get("modifiers").and_then(|value| value.as_array()) {
                        if !modifiers.is_empty() {
                            " · "
                            {modifiers.iter().filter_map(|value| value.as_str()).collect::<Vec<_>>().join(", ")}
                        }
                    }
                }
            }
        }
    }
}

/// The pill class for a tone. `unclear` is deliberately neutral rather than
/// grey-and-forgettable: it is an answer, not a missing one.
fn tone_class(tone: &str) -> &'static str {
    match tone {
        "positive" => "good",
        "negative" => "poor",
        _ => "fair",
    }
}
