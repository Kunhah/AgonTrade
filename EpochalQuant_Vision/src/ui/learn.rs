//! The glossary, browsable and searchable.
//!
//! Every entry says four things, and the last three are the ones a label on
//! its own leaves out: what the thing is, **how this platform measures it**,
//! **what it is not**, and **how it usually fails**. A chart reader that names
//! a pattern without saying what would falsify it has taught nothing.
//!
//! Cached on the device after one fetch, so it works on a plane.

use dioxus::prelude::*;

use crate::i18n::t;
use crate::market;
use crate::ui::{Header, StatusBanner};
use crate::{Status, Store};

#[component]
pub fn LearnScreen() -> Element {
    let mut store = use_context::<Store>();
    let language = store.language();
    let mut search = use_signal(String::new);
    let mut category = use_signal(|| "all".to_string());
    let busy = store.status.read().is_busy();

    // See the note in `markets.rs`: without this flag a failed fetch changes
    // `status`, the effect re-runs, and the screen loops on the error.
    let mut attempted = use_signal(|| false);
    use_effect(move || {
        if *attempted.read() || !store.glossary.read().is_empty() || store.status.read().is_busy() {
            return;
        }
        attempted.set(true);
        store.status.set(Status::Busy("Loading the glossary…".to_string()));
        spawn(async move {
            let base = store.settings.read().api_base.clone();
            match market::glossary(&base).await {
                Ok(entries) => {
                    store.glossary.set(entries);
                    store.status.set(Status::Idle);
                }
                Err(message) => store.fail(message),
            }
        });
    });

    let entries = store.glossary.read().clone();
    let needle = search.read().to_lowercase();
    let chosen = category.read().clone();
    let filtered: Vec<crate::api::GlossaryEntry> = entries
        .iter()
        .filter(|entry| chosen == "all" || entry.category == chosen)
        .filter(|entry| {
            needle.is_empty()
                || entry.title.to_lowercase().contains(&needle)
                || entry.key.contains(&needle)
                || crate::format::pattern_name(language, &entry.key).to_lowercase().contains(&needle)
        })
        .cloned()
        .collect();

    const CATEGORIES: [(&str, &str); 6] = [
        ("all", "All"),
        ("chart_pattern", "Chart patterns"),
        ("candlestick", "Candlesticks"),
        ("metric", "Indicators"),
        ("level", "Levels"),
        ("plan", "Planning"),
    ];

    rsx! {
        Header {
            title: t(language, "education").to_string(),
            subtitle: Some(
                "Every term the app can print, with how it is measured here, what it is not, and \
                 how it usually fails."
                    .to_string(),
            ),
        }
        StatusBanner {}

        div { class: "card",
            div { class: "field",
                input {
                    r#type: "text",
                    value: "{search}",
                    placeholder: "Search…",
                    oninput: move |event| search.set(event.value()),
                }
            }
            div { class: "chips",
                for (key, label) in CATEGORIES.iter() {
                    button {
                        class: if chosen == *key { "chip active" } else { "chip" },
                        onclick: {
                            let key = key.to_string();
                            move |_| category.set(key.clone())
                        },
                        "{label}"
                    }
                }
            }
        }

        if entries.is_empty() && busy {
            p { class: "muted", "{t(language, \"loading\")}" }
        }
        if entries.is_empty() && !busy {
            div { class: "card",
                p { class: "muted",
                    "The glossary could not be loaded. It needs one connection; after that it is \
                     cached on the device."
                }
                button {
                    class: "primary block",
                    onclick: move |_| { attempted.set(false); store.status.set(Status::Idle); },
                    "{t(language, \"retry\")}"
                }
            }
        }

        p { class: "tiny", "{filtered.len()} of {entries.len()} entries" }

        for entry in filtered.iter() {
            div { class: "card",
                div { class: "between",
                    h3 { "{crate::format::pattern_name(language, &entry.key)}" }
                    span { class: "pill", "{entry.category.replace('_', \" \")}" }
                }
                if crate::format::pattern_name(language, &entry.key) != entry.title {
                    p { class: "tiny", "{entry.title}" }
                }
                p { "{entry.what_it_is}" }
                h3 { style: "margin-top:0.75rem;", "How this app measures it" }
                p { class: "muted", "{entry.how_measured}" }
                h3 { style: "margin-top:0.75rem;", "What it is not" }
                p { class: "muted", "{entry.what_it_is_not}" }
                h3 { style: "margin-top:0.75rem;", "How it usually fails" }
                p { class: "muted", "{entry.failure_mode}" }
            }
        }
    }
}
