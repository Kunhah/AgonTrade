//! The capture screen: pick a photo, optionally tell us what we cannot see,
//! upload once.

use dioxus::prelude::*;

use crate::api;
use crate::history::now_label;
use crate::ui::{Header, StatusBanner};
use crate::{Screen, Status, Store};

#[component]
pub fn CaptureScreen() -> Element {
    let mut store = use_context::<Store>();
    let busy = store.status.read().is_busy();

    let upload = move |event: Event<FormData>| {
        let Some(file) = event.files().into_iter().next() else {
            return;
        };
        let name = file.name();
        let Some(content_type) = api::content_type_for(&name) else {
            store.fail("That file is not a JPEG, PNG, or WebP image. A screenshot works best.");
            return;
        };
        // Validate the typed hints *before* uploading: a malformed price bound
        // would otherwise cost the user a round trip and one of their daily
        // readings to learn about.
        let hints = store.hints.read().clone();
        if let Err(problem) = hints.bounds() {
            store.fail(problem);
            return;
        }

        store.status.set(Status::Busy("Reading the chart…".to_string()));
        spawn(async move {
            let bytes = match file.read_bytes().await {
                Ok(bytes) => bytes,
                Err(_) => {
                    store.fail("That photo could not be opened. Try picking it again.");
                    return;
                }
            };
            let base = store.settings.read().api_base.clone();
            let session = store.session.read().clone();
            match api::analyze(&base, &session, &hints, bytes.to_vec(), content_type).await {
                Ok(response) => {
                    store.history.write().push(&response, now_label());
                    store.result.set(Some(response));
                    store.status.set(Status::Idle);
                    store.screen.set(Screen::Result);
                }
                Err(message) => store.fail(message),
            }
        });
    };

    rsx! {
        Header {
            title: "Read a chart from a photo".to_string(),
            subtitle: Some(
                "Point your camera at a chart, or pick a screenshot. It is measured once and never stored."
                    .to_string(),
            ),
        }

        StatusBanner {}

        label { class: "file-drop",
            span { class: "icon", "📷" }
            strong { if busy { "Working…" } else { "Take a photo or choose a screenshot" } }
            p { class: "tiny", "JPEG, PNG or WebP. Fill the frame with the chart." }
            // `accept` must be exactly "image/*" for the camera to open on
            // Android. wry's file-chooser bridge only treats the request as a
            // capture when the accept list literally contains "image/*"; the
            // narrower "image/jpeg,image/png,image/webp" silently falls through
            // to the gallery picker and `capture` is ignored. The upload
            // handler still rejects anything that is not JPEG/PNG/WebP, so the
            // wider hint costs nothing.
            input {
                r#type: "file",
                accept: "image/*",
                capture: "environment",
                disabled: busy,
                onchange: upload,
            }
        }

        HintsForm {}

        div { class: "card",
            h3 { "What you get back" }
            p { class: "muted",
                "The bars we measure are run through the same market scanner EpochalQuant uses on live \
                 exchange data — RSI, trend strength, Bollinger and range position, volume ratio, and \
                 breakout/reversal detection. Every number comes with what it was computed from."
            }
            p { class: "tiny",
                "This is a measurement of your picture, not a signal, a forecast, or trading advice."
            }
        }
    }
}

/// The optional inputs. Collapsed by default: the reader works without any of
/// them, and a form of empty boxes in front of a camera button is a good way to
/// make a free tool feel like paperwork.
#[component]
fn HintsForm() -> Element {
    let mut store = use_context::<Store>();
    let mut open = use_signal(|| false);
    let hints = store.hints.read().clone();
    let expanded = *open.read();

    rsx! {
        div { class: "card",
            div { class: "between",
                div { class: "grow",
                    h3 { "Add detail (optional)" }
                    p { class: "tiny", "Entering the chart's highest and lowest price unlocks price-based indicators." }
                }
                button {
                    onclick: move |_| { let next = !expanded; open.set(next); },
                    if expanded { "Hide" } else { "Show" }
                }
            }

            if expanded {
                div { class: "fields-2",
                    div { class: "field",
                        label { "Symbol" }
                        input {
                            r#type: "text",
                            value: "{hints.symbol}",
                            placeholder: "BTCUSDT",
                            oninput: move |event| store.hints.write().symbol = event.value(),
                        }
                    }
                    div { class: "field",
                        label { "Timeframe" }
                        input {
                            r#type: "text",
                            value: "{hints.timeframe}",
                            placeholder: "4h",
                            oninput: move |event| store.hints.write().timeframe = event.value(),
                        }
                    }
                }
                div { class: "fields-2",
                    div { class: "field",
                        label { "Highest price shown" }
                        input {
                            r#type: "text",
                            value: "{hints.price_high}",
                            placeholder: "70500",
                            oninput: move |event| store.hints.write().price_high = event.value(),
                        }
                    }
                    div { class: "field",
                        label { "Lowest price shown" }
                        input {
                            r#type: "text",
                            value: "{hints.price_low}",
                            placeholder: "61000",
                            oninput: move |event| store.hints.write().price_low = event.value(),
                        }
                    }
                }
                p { class: "tiny",
                    "Read the top of the tallest wick and the bottom of the lowest one off your chart's \
                     price axis. Leave both blank and we will try to read the axis ourselves — you can \
                     also add them after seeing the result, without re-uploading."
                }
                div { class: "row",
                    input {
                        r#type: "checkbox",
                        checked: hints.logarithmic,
                        oninput: move |event| {
                            let checked = event.value() == "true";
                            store.hints.write().logarithmic = checked;
                        },
                    }
                    span { class: "tiny", "The price axis is logarithmic" }
                }
            }
        }
    }
}
