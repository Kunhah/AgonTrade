//! EpochalQuant Vision — read a price series out of a chart photo.
//!
//! The app is a thin, honest client. It takes a photo, sends it once, and shows
//! what came back: the bars the server measured, the indicators the platform's
//! own scanner computed on them, and — prominently — how much to trust any of
//! it.
//!
//! # What it deliberately does not do
//!
//! * It never stores a photo. An image is read into memory, uploaded, and
//!   dropped; `history` keeps results only.
//! * It never invents a price. When the server could not establish a price
//!   scale, the app says so and shows only the indicators that are valid
//!   without one, instead of printing panel units next to a currency symbol.
//! * It never reports a pattern without the numbers behind it. Every figure on
//!   the result screen came from the same scanner that runs against live market
//!   data, and the bars it was computed from can be exported.

mod ui;

// The non-UI logic lives in this crate's library target so it can be tested
// without linking the desktop webview stack. Re-exported here so the UI
// modules keep referring to it as `crate::api`, `crate::format`, and so on.
pub use epochalquant_vision::{api, format, history, settings, storage, theme};

use dioxus::prelude::*;

use api::{AnalyzeResponse, Hints, Session};
use history::History;
use settings::Settings;

fn main() {
    dioxus_desktop::launch::launch(App, Vec::new(), Vec::new());
}

/// Which screen is showing.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Screen {
    Capture,
    Result,
    History,
    Account,
}

/// What the app is doing right now. One enum rather than separate
/// `loading`/`error` flags, so "busy and also showing an old error" cannot
/// happen.
#[derive(Clone, Debug, PartialEq)]
pub enum Status {
    Idle,
    Busy(String),
    Error(String),
    Notice(String),
}

impl Status {
    pub fn is_busy(&self) -> bool {
        matches!(self, Status::Busy(_))
    }
}

/// Every piece of app state, as copyable signals.
///
/// Passed through context rather than threaded as props: the screens are small
/// and almost all of them touch several of these, so prop plumbing would be
/// pure noise.
#[derive(Clone, Copy)]
pub struct Store {
    pub screen: Signal<Screen>,
    pub session: Signal<Session>,
    pub settings: Signal<Settings>,
    pub hints: Signal<Hints>,
    pub result: Signal<Option<AnalyzeResponse>>,
    pub history: Signal<History>,
    pub status: Signal<Status>,
}

impl Store {
    /// Persist and apply a new session, then land the user somewhere useful.
    pub fn sign_in(&mut self, session: Session) {
        settings::save_session(&session);
        self.session.set(session);
        self.status.set(Status::Idle);
        self.screen.set(Screen::Capture);
    }

    pub fn sign_out(&mut self) {
        settings::clear_session();
        self.session.set(Session::default());
        self.result.set(None);
        self.status.set(Status::Idle);
        self.screen.set(Screen::Account);
    }

    pub fn fail(&mut self, message: impl Into<String>) {
        self.status.set(Status::Error(message.into()));
    }
}

#[component]
fn App() -> Element {
    let session = settings::load_session();
    let store = Store {
        // A first-run user has no account, so the account screen is the entry
        // point; a returning user goes straight to the camera.
        screen: use_signal(|| if session.is_signed_in() { Screen::Capture } else { Screen::Account }),
        session: use_signal(|| session),
        settings: use_signal(Settings::load),
        hints: use_signal(Hints::default),
        result: use_signal(|| None),
        history: use_signal(History::load),
        status: use_signal(|| Status::Idle),
    };
    use_context_provider(|| store);

    let screen = *store.screen.read();
    rsx! {
        style { {theme::CSS} }
        main { class: "app",
            match screen {
                Screen::Capture => rsx! { ui::capture::CaptureScreen {} },
                Screen::Result => rsx! { ui::result::ResultScreen {} },
                Screen::History => rsx! { ui::history::HistoryScreen {} },
                Screen::Account => rsx! { ui::account::AccountScreen {} },
            }
        }
        ui::TabBar {}
    }
}
