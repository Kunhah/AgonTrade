//! Screens and the shared pieces they are built from.

pub mod account;
pub mod capture;
pub mod history;
pub mod result;

use dioxus::prelude::*;

use crate::{Screen, Status, Store};

/// Bottom navigation. Hidden until the user has an account, because every
/// destination behind it needs one and offering a locked tab is a dead end.
#[component]
pub fn TabBar() -> Element {
    let store = use_context::<Store>();
    if !store.session.read().is_signed_in() {
        return rsx! {};
    }
    let current = *store.screen.read();
    let has_result = store.result.read().is_some();

    rsx! {
        nav { class: "tabs",
            TabButton { screen: Screen::Capture, glyph: "📷", label: "Read", current }
            if has_result {
                TabButton { screen: Screen::Result, glyph: "📊", label: "Result", current }
            }
            TabButton { screen: Screen::History, glyph: "🕘", label: "History", current }
            TabButton { screen: Screen::Account, glyph: "⚙", label: "Account", current }
        }
    }
}

#[component]
fn TabButton(screen: Screen, glyph: &'static str, label: &'static str, current: Screen) -> Element {
    let mut store = use_context::<Store>();
    let class = if screen == current { "active" } else { "" };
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
