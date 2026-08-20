//! The market-analytics surface: a catalogue of tools, and a viewer for them.
//!
//! The catalogue comes from the server (`/api/market/capabilities`), so the
//! menu on this screen is whatever the deployment actually serves. An installed
//! app cannot be updated in step with a backend, and hard-coding forty tool
//! names guarantees that half of them are wrong within a release or two.
//!
//! The viewer is generic for the same reason. `market::Rendered` turns any
//! tool's JSON into scalars, tables and notes, and three fields are always
//! lifted into fixed positions: **coverage**, **caveat** and **provenance**.
//! Those are the fields a reader most needs and least looks for, so they do not
//! compete with the numbers for attention — they sit above them.

use dioxus::prelude::*;

use crate::i18n::t;
use crate::market::{self, Rendered, Tool, ToolParams};
use crate::ui::{BackTo, Caveat, CoverageLine, Header, StatusBanner};
use crate::{Screen, Status, Store};

#[component]
pub fn MarketsScreen() -> Element {
    let mut store = use_context::<Store>();
    let language = store.language();
    let catalogue = store.catalogue.read().clone();
    let busy = store.status.read().is_busy();
    // Guards the effect below against re-firing after a failure.
    //
    // `use_effect` re-runs whenever a signal it read changes, and a failed
    // fetch changes `status` — so without this the error path would immediately
    // trigger another fetch, and the screen would hammer the server for as long
    // as it stayed open. The retry button clears it explicitly.
    let mut attempted = use_signal(|| false);

    // Fetched on first visit rather than at start-up: a user who only reads
    // chart photos should never spend a request on this.
    use_effect(move || {
        if *attempted.read() || store.catalogue.read().is_some() || store.status.read().is_busy() {
            return;
        }
        attempted.set(true);
        store.status.set(Status::Busy("Loading the tool catalogue…".to_string()));
        spawn(async move {
            let base = store.settings.read().api_base.clone();
            let session = store.session.read().clone();
            match market::catalogue(&base, &session).await {
                Ok(catalogue) => {
                    store.catalogue.set(Some(catalogue));
                    store.status.set(Status::Idle);
                }
                Err(message) => store.fail(message),
            }
        });
    });

    rsx! {
        Header {
            title: t(language, "markets").to_string(),
            subtitle: Some(
                "Live derivatives, order flow and on-chain reads. Every result says which venues \
                 answered and whether its numbers were observed, derived or modelled."
                    .to_string(),
            ),
        }
        StatusBanner {}
        ParamsBar {}

        match catalogue {
            Some(catalogue) => rsx! {
                p { class: "tiny",
                    "{catalogue.tool_count()} tools across {catalogue.groups.len()} groups, \
                     from this deployment's own catalogue."
                }
                for group in catalogue.groups.iter() {
                    div { class: "card",
                        h3 { "{group.label}" }
                        div { class: "tool-grid",
                            for tool in group.tools.iter() {
                                ToolButton { tool: tool.clone() }
                            }
                        }
                    }
                }
            },
            None if busy => rsx! { p { class: "muted", "{t(language, \"loading\")}" } },
            None => rsx! {
                div { class: "card",
                    p { class: "muted",
                        "The tool catalogue could not be loaded. It comes from the server, so the \
                         app shows what this deployment actually serves rather than a list baked \
                         into the build."
                    }
                    button {
                        class: "primary block",
                        onclick: move |_| {
                            store.status.set(Status::Idle);
                            store.catalogue.set(None);
                            attempted.set(false);
                        },
                        "{t(language, \"retry\")}"
                    }
                }
            },
        }
    }
}

/// The symbol/venue/interval selector, shared by every tool.
///
/// One control set rather than per-tool forms: the alternative is forty small
/// forms that disagree with each other about what a symbol looks like.
#[component]
fn ParamsBar() -> Element {
    let mut store = use_context::<Store>();
    let language = store.language();
    let params = store.tool_params.read().clone();
    let catalogue = store.catalogue.read().clone();
    let venues: Vec<String> = catalogue
        .as_ref()
        .map(|catalogue| catalogue.venues.iter().map(|venue| venue.key.clone()).collect())
        .unwrap_or_else(|| vec!["binance".into(), "bybit".into(), "okx".into()]);
    let intervals: Vec<String> = catalogue
        .as_ref()
        .filter(|catalogue| !catalogue.intervals.is_empty())
        .map(|catalogue| catalogue.intervals.clone())
        .unwrap_or_else(|| vec!["5m".into(), "15m".into(), "1h".into(), "4h".into(), "1d".into()]);

    rsx! {
        div { class: "card",
            div { class: "field",
                label { "{t(language, \"symbol\")}" }
                input {
                    r#type: "text",
                    value: "{params.symbols}",
                    placeholder: "BTCUSDT,ETHUSDT",
                    oninput: move |event| {
                        let mut next = store.tool_params.read().clone();
                        next.symbols = event.value();
                        store.tool_params.set(next);
                    },
                }
                p { class: "tiny",
                    "Board-wide tools use the whole list; per-symbol tools use the first entry."
                }
            }
            div { class: "row wrap",
                button {
                    class: "link",
                    onclick: move |_| {
                        let watchlist = store.settings.read().watchlist_csv();
                        let mut next = store.tool_params.read().clone();
                        next.symbols = watchlist;
                        store.tool_params.set(next);
                    },
                    "Use my {t(language, \"watchlist\").to_lowercase()}"
                }
            }
            div { class: "chips",
                for venue in venues.iter() {
                    Chip {
                        label: venue.clone(),
                        active: params.venue == *venue,
                        on_pick: {
                            let venue = venue.clone();
                            EventHandler::new(move |_| {
                                let mut next = store.tool_params.read().clone();
                                next.venue = venue.clone();
                                store.tool_params.set(next);
                            })
                        },
                    }
                }
            }
            div { class: "chips",
                for interval in intervals.iter() {
                    Chip {
                        label: interval.clone(),
                        active: params.interval == *interval,
                        on_pick: {
                            let interval = interval.clone();
                            EventHandler::new(move |_| {
                                let mut next = store.tool_params.read().clone();
                                next.interval = interval.clone();
                                store.tool_params.set(next);
                            })
                        },
                    }
                }
            }
        }
    }
}

#[component]
fn Chip(label: String, active: bool, on_pick: EventHandler<()>) -> Element {
    let class = if active { "chip active" } else { "chip" };
    rsx! {
        button { class: "{class}", onclick: move |_| on_pick.call(()), "{label}" }
    }
}

#[component]
fn ToolButton(tool: Tool) -> Element {
    let mut store = use_context::<Store>();
    let provenance = tool.provenance.clone();
    let tone = match provenance.as_str() {
        "observed" => "good",
        "modelled" => "fair",
        _ => "",
    };
    rsx! {
        button {
            class: "tool",
            onclick: move |_| {
                store.tool.set(Some(tool.clone()));
                store.tool_result.set(None);
                store.screen.set(Screen::Tool);
            },
            span { class: "tool-label", "{tool.label}" }
            span { class: "pill {tone}", "{provenance}" }
        }
    }
}

// ---------------------------------------------------------------------------
// The viewer
// ---------------------------------------------------------------------------

#[component]
pub fn ToolScreen() -> Element {
    let mut store = use_context::<Store>();
    let language = store.language();
    let Some(tool) = store.tool.read().clone() else {
        return rsx! {
            Header { title: t(language, "markets").to_string(), subtitle: None }
            BackTo { screen: Screen::Markets, label: t(language, "markets").to_string() }
        };
    };

    let params = store.tool_params.read().clone();
    let result = store.tool_result.read().clone();
    let busy = store.status.read().is_busy();

    // Fetch on arrival, and again whenever the parameters change.
    let fetch_key = format!("{}|{}", tool.key, params.query_for(&tool));
    use_effect(use_reactive(&fetch_key, move |_| {
        let Some(tool) = store.tool.read().clone() else { return };
        if tool.is_interactive() {
            return;
        }
        let query = store.tool_params.read().query_for(&tool);
        store.tool_result.set(None);
        store.status.set(Status::Busy(format!("Loading {}…", tool.label)));
        spawn(async move {
            let base = store.settings.read().api_base.clone();
            let session = store.session.read().clone();
            match market::fetch(&base, &session, &tool.path, &query).await {
                Ok(value) => {
                    store.tool_result.set(Some(value));
                    store.status.set(Status::Idle);
                }
                Err(message) => store.fail(message),
            }
        });
    }));

    rsx! {
        BackTo { screen: Screen::Markets, label: t(language, "markets").to_string() }
        Header {
            title: tool.label.clone(),
            subtitle: Some(format!("{} · {} · {}", params.symbols, params.venue, params.interval)),
        }
        StatusBanner {}

        if tool.is_interactive() {
            SizingTool {}
        } else {
            match result {
                Some(value) => rsx! { ToolResult { tool: tool.clone(), value } },
                None if busy => rsx! { p { class: "muted", "{t(language, \"loading\")}" } },
                None => rsx! {
                    button {
                        class: "primary block",
                        onclick: move |_| store.tool_result.set(None),
                        "{t(language, \"retry\")}"
                    }
                },
            }
        }
    }
}

#[component]
fn ToolResult(tool: Tool, value: serde_json::Value) -> Element {
    let rendered = Rendered::from_value(&value);
    let modelled = tool.provenance == "modelled" || rendered.has_modelled;

    rsx! {
        // Provenance first. A modelled number rendered like a measured one is
        // the single failure this whole surface is arranged to prevent.
        if modelled {
            div { class: "notice",
                strong { "Modelled, not measured. " }
                "No venue publishes this. The assumptions behind it are in the notes below, and \
                 every one of them is wrong in some detail."
            }
        }
        CoverageLine { statement: rendered.coverage.clone() }
        if let Some(caveat) = rendered.caveat.clone() {
            Caveat { text: caveat }
        }

        if rendered.is_empty() {
            div { class: "card",
                p { class: "muted",
                    "This tool returned nothing for the current selection. That is usually a real \
                     answer — no qualifying events in the window — rather than a failure."
                }
            }
        }

        if !rendered.scalars.is_empty() {
            div { class: "card",
                for (name, value) in rendered.scalars.iter() {
                    div { class: "metric",
                        div { class: "grow", "{name}" }
                        div { class: "value", "{value}" }
                    }
                }
            }
        }

        for (name, values) in rendered.lists.iter() {
            div { class: "card",
                h3 { "{name}" }
                for entry in values.iter() {
                    p { class: "tiny", "• {entry}" }
                }
            }
        }

        for table in rendered.tables.iter() {
            div { class: "card",
                div { class: "between",
                    h3 { "{table.name}" }
                    span { class: "tiny", "{table.rows.len()} rows" }
                }
                div { class: "scroll-x scroll-y",
                    table {
                        thead {
                            tr {
                                for column in table.columns.iter() {
                                    th { "{column}" }
                                }
                            }
                        }
                        tbody {
                            for row in table.rows.iter() {
                                tr {
                                    for cell in row.iter() {
                                        td { "{cell}" }
                                    }
                                }
                            }
                        }
                    }
                }
                if table.truncated {
                    p { class: "tiny",
                        "Showing the first rows only. The rest were dropped for the phone, not by \
                         the server."
                    }
                }
            }
        }

        for (name, text) in rendered.notes.iter() {
            div { class: "card",
                h3 { "{name}" }
                p { class: "muted", "{text}" }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Position sizing
// ---------------------------------------------------------------------------

/// The one tool with its own form, because it takes account numbers and
/// therefore a POST body rather than a query string.
#[component]
fn SizingTool() -> Element {
    let mut store = use_context::<Store>();
    let mut entry = use_signal(String::new);
    let mut stop = use_signal(String::new);
    let mut equity = use_signal(String::new);
    let mut risk = use_signal(|| "1".to_string());
    let mut leverage = use_signal(String::new);
    let mut long = use_signal(|| true);
    let result = store.tool_result.read().clone();
    let busy = store.status.read().is_busy();

    let submit = move |_| {
        let parse = |value: String| value.trim().replace(',', "").parse::<f64>().ok();
        let (Some(entry_price), Some(stop_price), Some(account)) =
            (parse(entry.read().clone()), parse(stop.read().clone()), parse(equity.read().clone()))
        else {
            store.fail("Enter the entry, the stop and your account size as numbers.");
            return;
        };
        let risk_fraction = parse(risk.read().clone()).unwrap_or(1.0) / 100.0;
        let body = serde_json::json!({
            "entry": entry_price,
            "stop": stop_price,
            "side": if *long.read() { "long" } else { "short" },
            "account_equity": account,
            "risk_fraction": risk_fraction,
            "leverage": parse(leverage.read().clone()),
        });
        store.status.set(Status::Busy("Sizing…".to_string()));
        spawn(async move {
            let base = store.settings.read().api_base.clone();
            let session = store.session.read().clone();
            match market::position_size(&base, &session, &body).await {
                Ok(value) => {
                    store.tool_result.set(Some(value));
                    store.status.set(Status::Idle);
                }
                Err(message) => store.fail(message),
            }
        });
    };

    rsx! {
        div { class: "card",
            p { class: "tiny",
                "Your account size is sent to compute one number and is not stored. It goes in the \
                 request body rather than the URL, so it never reaches a proxy log or a browser \
                 history."
            }
            div { class: "chips",
                Chip {
                    label: "Long".to_string(),
                    active: *long.read(),
                    on_pick: EventHandler::new(move |_| long.set(true)),
                }
                Chip {
                    label: "Short".to_string(),
                    active: !*long.read(),
                    on_pick: EventHandler::new(move |_| long.set(false)),
                }
            }
            div { class: "fields-2",
                div { class: "field",
                    label { "Entry" }
                    input { r#type: "text", value: "{entry}", placeholder: "64250", oninput: move |event| entry.set(event.value()) }
                }
                div { class: "field",
                    label { "Stop" }
                    input { r#type: "text", value: "{stop}", placeholder: "62800", oninput: move |event| stop.set(event.value()) }
                }
            }
            div { class: "fields-2",
                div { class: "field",
                    label { "Account size" }
                    input { r#type: "text", value: "{equity}", placeholder: "10000", oninput: move |event| equity.set(event.value()) }
                }
                div { class: "field",
                    label { "Risk per trade (%)" }
                    input { r#type: "text", value: "{risk}", placeholder: "1", oninput: move |event| risk.set(event.value()) }
                }
            }
            div { class: "field",
                label { "Leverage (optional)" }
                input { r#type: "text", value: "{leverage}", placeholder: "10", oninput: move |event| leverage.set(event.value()) }
                p { class: "tiny",
                    "Supplying it checks whether your stop sits beyond the liquidation price — a \
                     stop that can never fill is the failure this screen exists to catch."
                }
            }
            button { class: "primary block", disabled: busy, onclick: submit, "Size the position" }
        }

        if let Some(value) = result {
            ToolResult {
                tool: Tool {
                    key: "position_size".into(),
                    label: "Position sizing".into(),
                    path: "/api/market/tools/position-size".into(),
                    provenance: "derived".into(),
                },
                value,
            }
        }
    }
}

/// Open the analytics surface pre-filled with a symbol.
///
/// This is the bridge from a photo to live data: a user who has just read a
/// chart of BTCUSDT should be one tap from the same instrument's funding, open
/// interest and order flow, without retyping the ticker. If the catalogue has
/// not been fetched yet the markets screen fetches it on arrival, so this works
/// as the first thing a user does.
pub fn open_markets_for(mut store: Store, symbol: &str) {
    let symbol = symbol.trim().to_uppercase();
    if !symbol.is_empty() {
        let mut params: ToolParams = store.tool_params.read().clone();
        params.symbols = symbol;
        store.tool_params.set(params);
    }
    store.tool.set(None);
    store.tool_result.set(None);
    store.screen.set(Screen::Markets);
}
