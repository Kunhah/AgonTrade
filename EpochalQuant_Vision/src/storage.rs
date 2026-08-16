//! Tiny JSON persistence inside the app sandbox.
//!
//! Everything this app keeps on disk — the session token, the API base URL, and
//! the reading history — goes through here, so there is exactly one place to
//! audit what the app stores. Notably absent: **photos**. An image is read into
//! memory, uploaded once, and dropped. It is never written here, and neither is
//! its filename or any of its metadata.

use serde::Serialize;
use serde::de::DeserializeOwned;
use std::path::PathBuf;

/// Directory the app owns. On Android and iOS this resolves inside the app
/// sandbox, so it is removed with the app and unreadable by other apps.
pub fn data_dir() -> Option<PathBuf> {
    let base = dirs::data_local_dir()?.join("EpochalQuantVision");
    std::fs::create_dir_all(&base).ok()?;
    Some(base)
}

fn path_for(name: &str) -> Option<PathBuf> {
    Some(data_dir()?.join(name))
}

/// Read a JSON file, returning `T::default()` when it is missing or unreadable.
///
/// A corrupt file is treated as an absent one rather than surfaced as an error:
/// there is nothing a user can do about a truncated settings file, and refusing
/// to start over it would be worse than beginning fresh.
pub fn load<T: DeserializeOwned + Default>(name: &str) -> T {
    path_for(name)
        .and_then(|path| std::fs::read(path).ok())
        .and_then(|raw| serde_json::from_slice(&raw).ok())
        .unwrap_or_default()
}

/// Write a JSON file. Returns false when the write failed, so a caller can tell
/// the user their settings will not survive a restart instead of pretending.
pub fn save<T: Serialize>(name: &str, value: &T) -> bool {
    let Some(path) = path_for(name) else {
        return false;
    };
    let Ok(encoded) = serde_json::to_vec(value) else {
        return false;
    };
    // Write to a temporary file and rename, so an interrupted write cannot
    // leave a half-written file that loses the previous contents too.
    let temporary = path.with_extension("tmp");
    if std::fs::write(&temporary, &encoded).is_err() {
        return false;
    }
    std::fs::rename(&temporary, &path).is_ok()
}

/// Delete a stored file. Used by "sign out" and "clear history".
pub fn remove(name: &str) -> bool {
    match path_for(name) {
        Some(path) => !path.exists() || std::fs::remove_file(path).is_ok(),
        None => false,
    }
}
