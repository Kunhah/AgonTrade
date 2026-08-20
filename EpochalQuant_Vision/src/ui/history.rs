//! Past readings, stored on the device.

use dioxus::prelude::*;

use crate::history::HISTORY_LIMIT;
use crate::ui::{Header, StatusBanner, result::StoredReading};
use crate::{Screen, Store};

#[component]
pub fn HistoryScreen() -> Element {
    let mut store = use_context::<Store>();
    let mut opened = use_signal(|| None::<usize>);
    let entries = store.history.read().entries.clone();

    // Read the signal into a local before branching: holding the read guard
    // across the `opened.set(None)` below would be a borrow conflict.
    let open_index = *opened.read();
    if let Some(index) = open_index {
        if let Some(entry) = entries.get(index) {
            return rsx! {
                Header { title: entry.label(), subtitle: Some(entry.taken_at.clone()) }
                button { class: "link", onclick: move |_| opened.set(None), "← All readings" }
                StoredReading {
                    reading: entry.reading.clone(),
                    scanner: entry.scanner.clone(),
                    patterns: entry.patterns.clone(),
                    plan: entry.plan.clone(),
                }
            };
        }
        // The entry disappeared (history cleared while it was open). Fall
        // through to the list rather than rendering a blank screen.
        opened.set(None);
    }

    rsx! {
        Header {
            title: "Your readings".to_string(),
            subtitle: Some(format!(
                "The last {HISTORY_LIMIT} results, kept only on this phone. The photos were never stored."
            )),
        }
        StatusBanner {}

        if entries.is_empty() {
            div { class: "card",
                p { class: "muted", "Nothing here yet. Read a chart and it will show up." }
                button {
                    class: "primary",
                    onclick: move |_| store.screen.set(Screen::Capture),
                    "Read a chart"
                }
            }
        } else {
            for (index, entry) in entries.iter().enumerate() {
                div { class: "card",
                    div { class: "between",
                        div { class: "grow",
                            h3 { "{entry.label()}" }
                            p { class: "tiny",
                                "{entry.taken_at} · {entry.scanner.bars_used} bars · "
                                if entry.reading.is_calibrated() { "real prices" } else { "shape only" }
                            }
                        }
                        span { class: "pill {crate::format::quality_verdict(entry.reading.quality).1}",
                            "{crate::format::percent(entry.reading.quality)}"
                        }
                    }
                    button { class: "link", onclick: move |_| opened.set(Some(index)), "Open" }
                }
            }
            button {
                class: "block",
                onclick: move |_| {
                    store.history.write().clear();
                    opened.set(None);
                },
                "Delete all readings from this phone"
            }
        }
    }
}
