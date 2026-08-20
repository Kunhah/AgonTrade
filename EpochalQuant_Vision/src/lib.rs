//! The parts of EpochalQuant Vision that are not the user interface.
//!
//! Split out as a library target on purpose. Everything here — the API client,
//! the formatting rules, the on-device history — is ordinary logic with real
//! edge cases (a one-sided price bound, a rate-limit reply that arrives as an
//! HTTP 200, a history file written by a newer version), and it is the part
//! most worth testing.
//!
//! Keeping it out of the binary means `cargo test` links none of the desktop
//! webview stack, so the tests run anywhere — including CI images without GTK,
//! WebKit or xdo installed, which is where the binary target cannot even link.
//! The UI in `src/ui/` sits on top of this and holds no logic of its own.

pub mod api;
pub mod format;
pub mod i18n;
pub mod market;
pub mod history;
pub mod settings;
pub mod storage;
pub mod theme;
