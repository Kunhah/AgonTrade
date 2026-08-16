//! Account, settings, and the privacy statement.
//!
//! Doubles as the first-run screen. A free account is required because the
//! reader is metered per user, so this is the first thing a new install shows —
//! with the reason stated rather than a bare login wall.

use dioxus::prelude::*;

use crate::api;
use crate::settings;
use crate::ui::{Header, StatusBanner};
use crate::{Status, Store};

#[component]
pub fn AccountScreen() -> Element {
    let store = use_context::<Store>();
    if store.session.read().is_signed_in() {
        rsx! { SignedIn {} }
    } else {
        rsx! { SignedOut {} }
    }
}

#[component]
fn SignedOut() -> Element {
    let mut store = use_context::<Store>();
    let mut creating = use_signal(|| true);
    let mut email = use_signal(String::new);
    let mut password = use_signal(String::new);
    let busy = store.status.read().is_busy();
    let is_creating = *creating.read();

    let submit = move |_| {
        let identifier = email.read().trim().to_string();
        let secret = password.read().clone();
        if identifier.is_empty() || secret.is_empty() {
            store.fail("Enter both fields to continue.");
            return;
        }
        if is_creating && secret.chars().count() < 8 {
            store.fail("Pick a password of at least 8 characters.");
            return;
        }
        store.status.set(Status::Busy(
            if is_creating { "Creating your account…" } else { "Signing in…" }.to_string(),
        ));
        spawn(async move {
            let base = store.settings.read().api_base.clone();
            let outcome = if is_creating {
                api::register(&base, &identifier, &secret).await
            } else {
                api::login(&base, &identifier, &secret).await
            };
            match outcome {
                Ok(session) => store.sign_in(session),
                Err(message) => store.fail(message),
            }
        });
    };

    rsx! {
        Header {
            title: "Read charts from photos, free".to_string(),
            subtitle: Some(
                "A free EpochalQuant account gets you 20 chart readings a day. No card, no trial timer."
                    .to_string(),
            ),
        }
        StatusBanner {}

        div { class: "card",
            div { class: "row wrap",
                button {
                    class: if is_creating { "primary" } else { "" },
                    onclick: move |_| creating.set(true),
                    "Create account"
                }
                button {
                    class: if is_creating { "" } else { "primary" },
                    onclick: move |_| creating.set(false),
                    "Sign in"
                }
            }

            div { class: "field", style: "margin-top:0.85rem;",
                label { if is_creating { "Email" } else { "Email or username" } }
                input {
                    r#type: "text",
                    value: "{email}",
                    autocomplete: "username",
                    oninput: move |event| email.set(event.value()),
                }
            }
            div { class: "field",
                label { "Password" }
                input {
                    r#type: "password",
                    value: "{password}",
                    autocomplete: if is_creating { "new-password" } else { "current-password" },
                    oninput: move |event| password.set(event.value()),
                }
            }
            button {
                class: "primary block",
                disabled: busy,
                onclick: submit,
                if is_creating { "Create free account" } else { "Sign in" }
            }
        }

        PrivacyCard {}
        EndpointCard {}
    }
}

#[component]
fn SignedIn() -> Element {
    let mut store = use_context::<Store>();
    let username = store.session.read().username.clone();
    let mut capabilities = use_signal(String::new);

    rsx! {
        Header { title: "Account".to_string(), subtitle: Some(format!("Signed in as {username}")) }
        StatusBanner {}

        div { class: "card",
            h3 { "Your plan" }
            p { class: "muted",
                "The free tier includes 20 chart readings a day. Paid plans raise that and unlock the \
                 live market scanner, backtesting and automation on the web platform."
            }
            a { class: "upsell", href: "https://epochalquant.trading/en-us/pricing", "See plans →" }
        }

        div { class: "card",
            h3 { "Model accuracy" }
            p { class: "tiny",
                "The reader's chart-type and axis-reading models are measured on data they were never \
                 trained on, and the server publishes those figures. Fetch them here."
            }
            button {
                onclick: move |_| {
                    spawn(async move {
                        let base = store.settings.read().api_base.clone();
                        match api::capabilities(&base).await {
                            Ok(value) => {
                                let model = &value["model"];
                                let text = if model.is_null() {
                                    "The server has no chart-reader model installed.".to_string()
                                } else {
                                    format!(
                                        "Chart type identified correctly {:.1}% of the time; axis digits read correctly {:.1}% of the time, both measured on held-out data.",
                                        model["chart_type_holdout_accuracy"].as_f64().unwrap_or(0.0) * 100.0,
                                        model["axis_ocr_holdout_accuracy"].as_f64().unwrap_or(0.0) * 100.0,
                                    )
                                };
                                capabilities.set(text);
                            }
                            Err(message) => capabilities.set(message),
                        }
                    });
                },
                "Check model accuracy"
            }
            if !capabilities.read().is_empty() {
                p { class: "tiny", style: "margin-top:0.6rem;", "{capabilities}" }
                p { class: "tiny",
                    "Measured on generated charts the training never saw. Real screenshots are a wider \
                     range than that, so treat these as an upper bound."
                }
            }
        }

        PrivacyCard {}
        EndpointCard {}

        button {
            class: "block",
            style: "margin-top:0.85rem;",
            onclick: move |_| store.sign_out(),
            "Sign out"
        }
    }
}

#[component]
fn PrivacyCard() -> Element {
    rsx! {
        div { class: "card",
            h3 { "What happens to your photo" }
            p { class: "muted",
                "It is uploaded once, measured in memory, and discarded when the request finishes. It is \
                 not written to a database or a disk, not logged, and not used to train anything — the \
                 models are fitted entirely on charts we generate."
            }
            p { class: "tiny",
                "Your results are kept on this phone only, and \"Delete all readings\" on the History \
                 screen removes them."
            }
        }
    }
}

/// Endpoint override, for self-hosted and staging deployments.
#[component]
fn EndpointCard() -> Element {
    let mut store = use_context::<Store>();
    let mut open = use_signal(|| false);
    let current = store.settings.read().api_base.clone();
    let expanded = *open.read();

    rsx! {
        div { class: "card",
            div { class: "between",
                div { class: "grow",
                    h3 { "Server" }
                    p { class: "tiny", "{current}" }
                }
                button {
                    onclick: move |_| { let next = !expanded; open.set(next); },
                    if expanded { "Hide" } else { "Change" }
                }
            }
            if expanded {
                div { class: "field", style: "margin-top:0.6rem;",
                    label { "API base URL" }
                    input {
                        r#type: "text",
                        value: "{current}",
                        oninput: move |event| store.settings.write().api_base = event.value(),
                    }
                }
                div { class: "row wrap",
                    button {
                        class: "primary",
                        onclick: move |_| {
                            let saved = store.settings.read().save();
                            store.status.set(if saved {
                                Status::Notice("Server saved.".to_string())
                            } else {
                                Status::Error("Could not save the server address on this device.".to_string())
                            });
                        },
                        "Save"
                    }
                    button {
                        onclick: move |_| {
                            let defaults = settings::Settings::default();
                            defaults.save();
                            store.settings.set(defaults);
                        },
                        "Reset"
                    }
                }
                p { class: "tiny",
                    "Only change this if you run your own EpochalQuant server. Pointing the app at an \
                     untrusted host would send your charts and your password there."
                }
            }
        }
    }
}
