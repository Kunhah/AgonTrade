const REDACTION: &str = "[REDACTED]";

#[derive(Debug, Clone)]
pub struct SensitiveScan {
    pub found: bool,
    pub secrets: Vec<String>,
}

impl SensitiveScan {
    pub fn empty() -> Self {
        Self {
            found: false,
            secrets: Vec::new(),
        }
    }
}

pub fn scan_for_sensitive_data(input: &str) -> SensitiveScan {
    let mut scan = SensitiveScan::empty();

    for secret in extract_assignment_secrets(input) {
        push_secret(&mut scan, secret);
    }

    for secret in extract_bearer_tokens(input) {
        push_secret(&mut scan, secret);
    }

    if contains_pem_block(input) {
        push_secret(&mut scan, "PEM_BLOCK".to_string());
    }

    if contains_seed_phrase_marker(input) || contains_private_key_marker(input) {
        scan.found = true;
    }

    scan
}

pub fn sanitize_model_reply(reply: &str, scan: &SensitiveScan) -> String {
    let mut sanitized = reply.to_string();

    for secret in &scan.secrets {
        if secret == "PEM_BLOCK" {
            sanitized = redact_pem_blocks(&sanitized);
        } else if !secret.is_empty() {
            sanitized = sanitized.replace(secret, REDACTION);
        }
    }

    redact_assignment_values(&sanitized)
}

pub fn sensitive_input_warning() -> String {
    "I can’t process secrets in chat. Remove any API keys, tokens, passwords, private keys, seed phrases, or webhook secrets and resend only the non-sensitive details.".to_string()
}

fn push_secret(scan: &mut SensitiveScan, secret: String) {
    if secret.is_empty() || scan.secrets.iter().any(|seen| seen == &secret) {
        return;
    }

    scan.found = true;
    scan.secrets.push(secret);
}

fn extract_assignment_secrets(input: &str) -> Vec<String> {
    let mut secrets = Vec::new();
    for raw_line in input.lines() {
        let line = raw_line.trim();
        if line.is_empty() {
            continue;
        }

        let lower = line.to_ascii_lowercase();
        if !looks_like_secret_label(&lower) {
            continue;
        }

        if let Some(value) = split_assignment_value(line) {
            if looks_like_secret_value(&value) {
                secrets.push(value);
            }
        }
    }

    secrets
}

fn extract_bearer_tokens(input: &str) -> Vec<String> {
    let mut secrets = Vec::new();
    for token in input.split_whitespace().collect::<Vec<_>>().windows(2) {
        if token[0].eq_ignore_ascii_case("bearer") {
            let value = trim_secret_token(token[1]);
            if looks_like_secret_value(&value) {
                secrets.push(value);
            }
        }
    }
    secrets
}

fn looks_like_secret_label(lower: &str) -> bool {
    [
        "api_key",
        "apikey",
        "secret_key",
        "secret",
        "token",
        "password",
        "passphrase",
        "private_key",
        "private key",
        "seed phrase",
        "mnemonic",
        "webhook_secret",
        "jwt",
        "env",
    ]
    .iter()
    .any(|marker| lower.contains(marker))
}

fn split_assignment_value(line: &str) -> Option<String> {
    for separator in [':', '='] {
        if let Some((_, value)) = line.split_once(separator) {
            let value = trim_secret_token(value);
            if !value.is_empty() {
                return Some(value);
            }
        }
    }

    None
}

fn trim_secret_token(value: &str) -> String {
    value
        .trim()
        .trim_matches(|ch: char| matches!(ch, '"' | '\'' | '`' | ',' | ';'))
        .to_string()
}

fn looks_like_secret_value(value: &str) -> bool {
    if value.len() < 8 || value.contains(' ') {
        return false;
    }

    let compact = value.strip_prefix("0x").unwrap_or(value);
    if compact.len() >= 32 && compact.chars().all(|ch| ch.is_ascii_hexdigit()) {
        return true;
    }

    let plausible_charset = value
        .chars()
        .all(|ch| ch.is_ascii_alphanumeric() || matches!(ch, '_' | '-' | '.' | '/' | '+' | '='));

    plausible_charset && value.len() >= 16
}

fn contains_pem_block(input: &str) -> bool {
    input.contains("-----BEGIN") && input.contains("-----END")
}

fn contains_seed_phrase_marker(input: &str) -> bool {
    let lower = input.to_ascii_lowercase();
    lower.contains("seed phrase") || lower.contains("recovery phrase") || lower.contains("mnemonic")
}

fn contains_private_key_marker(input: &str) -> bool {
    let lower = input.to_ascii_lowercase();
    lower.contains("private key")
}

fn redact_pem_blocks(input: &str) -> String {
    let mut result = String::new();
    let mut remaining = input;

    while let Some(begin) = remaining.find("-----BEGIN") {
        result.push_str(&remaining[..begin]);
        if let Some(end_rel) = remaining[begin..].find("-----END") {
            let end_start = begin + end_rel;
            if let Some(line_end_rel) = remaining[end_start..].find('\n') {
                let end = end_start + line_end_rel;
                result.push_str(REDACTION);
                remaining = &remaining[end..];
                continue;
            }

            result.push_str(REDACTION);
            return result;
        }

        result.push_str(&remaining[begin..]);
        return result;
    }

    result.push_str(remaining);
    result
}

fn redact_assignment_values(input: &str) -> String {
    input
        .lines()
        .map(redact_assignment_line)
        .collect::<Vec<_>>()
        .join("\n")
}

fn redact_assignment_line(line: &str) -> String {
    let lower = line.to_ascii_lowercase();
    if !looks_like_secret_label(&lower) {
        return line.to_string();
    }

    for separator in [':', '='] {
        if let Some((left, right)) = line.split_once(separator) {
            let value = trim_secret_token(right);
            if looks_like_secret_value(&value) {
                return format!("{}{} {}", left.trim_end(), separator, REDACTION);
            }
        }
    }

    line.to_string()
}

#[cfg(test)]
mod tests {
    use super::{sanitize_model_reply, scan_for_sensitive_data, REDACTION};

    #[test]
    fn detects_assignment_secret() {
        let scan = scan_for_sensitive_data("api_key=sk_test_1234567890abcdef");
        assert!(scan.found);
        assert_eq!(scan.secrets, vec!["sk_test_1234567890abcdef"]);
    }

    #[test]
    fn detects_bearer_secret() {
        let scan = scan_for_sensitive_data("Authorization: Bearer supersecrettoken123456");
        assert!(scan.found);
        assert!(scan
            .secrets
            .contains(&"supersecrettoken123456".to_string()));
    }

    #[test]
    fn redacts_reflected_secret() {
        let scan = scan_for_sensitive_data("secret_key=mysecretvalue123456");
        let reply = sanitize_model_reply("You sent mysecretvalue123456", &scan);
        assert_eq!(reply, format!("You sent {REDACTION}"));
    }

    #[test]
    fn redacts_assignment_style_output() {
        let scan = scan_for_sensitive_data("hello");
        let reply = sanitize_model_reply("token: abcdefghijklmnop", &scan);
        assert_eq!(reply, format!("token: {REDACTION}"));
    }
}
