//! Screens and the shared pieces they are built from.

pub mod account;
pub mod capture;
pub mod history;
pub mod learn;
pub mod markets;
pub mod news;
pub mod result;

use dioxus::prelude::*;

use crate::i18n::t;
use crate::{Screen, Status, Store};

/// Bottom navigation. Hidden until the user has an account, because every
/// destination behind it needs one and offering a locked tab is a dead end.
///
/// Five tabs is the practical maximum on a phone. The analytics surface has
/// around forty tools, so it lives behind one tab and its own catalogue rather
/// than fighting for space here.
#[component]
pub fn TabBar() -> Element {
    let store = use_context::<Store>();
    if !store.session.read().is_signed_in() {
        return rsx! {};
    }
    let current = *store.screen.read();
    let language = store.language();

    rsx! {
        nav { class: "tabs",
            TabButton { screen: Screen::Capture, glyph: "📷", label: t(language, "read"), current }
            TabButton { screen: Screen::Markets, glyph: "📈", label: t(language, "markets"), current }
            TabButton { screen: Screen::News, glyph: "📰", label: t(language, "news"), current }
            TabButton { screen: Screen::Learn, glyph: "📖", label: t(language, "education"), current }
            TabButton { screen: Screen::Account, glyph: "⚙", label: t(language, "account"), current }
        }
    }
}

/// Which tab owns which screen, so a sub-screen keeps its parent highlighted
/// rather than leaving the bar with nothing selected.
fn tab_of(screen: Screen) -> Screen {
    match screen {
        Screen::Result | Screen::History => Screen::Capture,
        Screen::Tool => Screen::Markets,
        other => other,
    }
}

#[component]
fn TabButton(screen: Screen, glyph: &'static str, label: &'static str, current: Screen) -> Element {
    let mut store = use_context::<Store>();
    let class = if screen == tab_of(current) { "active" } else { "" };
    rsx! {
        button {
            class: "{class}",
            onclick: move |_| store.screen.set(screen),
            span { class: "glyph", "{glyph}" }
            "{label}"
        }
    }
}

/// The one place status is rendered, so a busy spinner and a stale error can
/// never appear together.
#[component]
pub fn StatusBanner() -> Element {
    let store = use_context::<Store>();
    let status = store.status.read().clone();
    match status {
        Status::Idle => rsx! {},
        Status::Busy(message) => rsx! {
            div { class: "notice info row",
                span { class: "spinner" }
                span { "{message}" }
            }
        },
        Status::Error(message) => rsx! { div { class: "notice bad", "{message}" } },
        Status::Notice(message) => rsx! { div { class: "notice info", "{message}" } },
    }
}

/// Page heading with the product wordmark.
#[component]
pub fn Header(title: String, subtitle: Option<String>) -> Element {
    rsx! {
        p { class: "brand", "EPOCHALQUANT VISION" }
        h1 { "{title}" }
        if let Some(subtitle) = subtitle {
            p { class: "muted", "{subtitle}" }
        }
    }
}

/// The upgrade prompt. Shown only where it is actually relevant — after a
/// reading, offering the thing the reading cannot do — rather than on every
/// screen.
#[component]
pub fn Upsell(reason: String) -> Element {
    rsx! {
        p { class: "tiny", "{reason}" }
        a {
            class: "upsell",
            href: "https://epochalquant.trading/en-us/pricing",
            "Screen the live market instead →"
        }
    }
}

/// A tappable term that opens its glossary entry.
///
/// Every label the app prints for a detection is one of these. That is the
/// whole "educational mode": rather than a separate lesson screen nobody
/// visits, the explanation is one tap from the number it explains.
#[component]
pub fn Explain(term: String, label: String) -> Element {
    let mut store = use_context::<Store>();
    rsx! {
        button {
            class: "explain",
            onclick: move |_| store.explaining.set(Some(term.clone())),
            "{label}"
            span { class: "explain-mark", "?" }
        }
    }
}

/// The sheet that `Explain` opens.
///
/// Renders from the glossary already attached to the current reading, falling
/// back to the cached full glossary. Both are on the device, so this opens
/// with no network call — which is the point, because the moment someone wants
/// to know what a shape is, is the moment they are looking at one.
#[component]
pub fn ExplainSheet() -> Element {
    let mut store = use_context::<Store>();
    let Some(key) = store.explaining.read().clone() else {
        return rsx! {};
    };

    let from_reading = store
        .result
        .read()
        .as_ref()
        .and_then(|response| response.education.iter().find(|entry| entry.key == key).cloned());
    let entry = from_reading.or_else(|| {
        store
            .glossary
            .read()
            .iter()
            .find(|entry| entry.key == key || key.starts_with(&entry.key))
            .cloned()
    });

    rsx! {
        div { class: "sheet-backdrop", onclick: move |_| store.explaining.set(None) }
        div { class: "sheet",
            match entry {
                Some(entry) => rsx! {
                    div { class: "between",
                        h2 { style: "margin-top:0;", "{entry.title}" }
                        button { class: "link", onclick: move |_| store.explaining.set(None), "✕" }
                    }
                    p { "{entry.what_it_is}" }
                    h3 { "How this app measures it" }
                    p { class: "muted", "{entry.how_measured}" }
                    h3 { "What it is not" }
                    p { class: "muted", "{entry.what_it_is_not}" }
                    h3 { "How it usually fails" }
                    p { class: "muted", "{entry.failure_mode}" }
                },
                None => rsx! {
                    div { class: "between",
                        h2 { style: "margin-top:0;", "{key}" }
                        button { class: "link", onclick: move |_| store.explaining.set(None), "✕" }
                    }
                    p { class: "muted",
                        "No explanation is cached for this term yet. Open the Learn tab once while \
                         online and every term in the glossary becomes available offline."
                    }
                },
            }
        }
    }
}

/// A caveat block, in the fixed position every screen uses for one.
///
/// A component rather than a `div` at each call site so that a screen cannot
/// quietly omit it: the caveat is part of the reading, not decoration.
#[component]
pub fn Caveat(text: String) -> Element {
    if text.trim().is_empty() {
        return rsx! {};
    }
    rsx! { div { class: "notice", "{text}" } }
}

/// Coverage line — which venues answered and which did not.
#[component]
pub fn CoverageLine(statement: Option<String>) -> Element {
    let store = use_context::<Store>();
    let language = store.language();
    match statement.filter(|value| !value.trim().is_empty()) {
        Some(statement) => rsx! {
            p { class: "tiny", strong { "{t(language, \"coverage\")}: " } "{statement}" }
        },
        None => rsx! {},
    }
}

/// A back link to wherever the user came from.
#[component]
pub fn BackTo(screen: Screen, label: String) -> Element {
    let mut store = use_context::<Store>();
    rsx! {
        button { class: "link", onclick: move |_| store.screen.set(screen), "← {label}" }
    }
}

/// A card with a heading and an optional count badge, used by every list on
/// the result screen so they all look and behave the same way.
#[component]
pub fn SectionCard(title: String, count: Option<usize>, children: Element) -> Element {
    rsx! {
        div { class: "card",
            div { class: "between",
                h3 { "{title}" }
                if let Some(count) = count {
                    span { class: "pill", "{count}" }
                }
            }
            {children}
        }
    }
}
