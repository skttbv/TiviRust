//! Normalisation of channel identity signals (`identity.version = 1`).
//!
//! See `docs/spikes/persistence.md` §4.1:
//! - `name_key` / `group_key`: NFKC → Unicode lowercase → collapse whitespace and
//!   control characters to one ASCII space → trim.
//! - `tvg_id`: exact trim; empty becomes `NULL`.
//! - `stream_key`: exact trim; empty becomes `NULL`.
//! - `name_group` alias value: `name_key || 0x1F || group_key` (unambiguous only
//!   because normalised keys never contain control characters such as `0x1F`).

use unicode_normalization::UnicodeNormalization;

/// Separator byte between `name_key` and `group_key` in `channel_aliases` values.
pub const NAME_GROUP_SEPARATOR: u8 = 0x1F;

/// Normalises a channel or group name into its identity key.
///
/// Applies Unicode NFKC, lowercasing, then collapses every run of Unicode
/// whitespace or control characters to a single ASCII space and trims the
/// result. Deterministic and idempotent.
pub fn normalize_key(input: &str) -> String {
    let compatibility: String = input.nfkc().collect();
    let lowered = compatibility.to_lowercase();
    let mut out = String::with_capacity(lowered.len());
    let mut pending_space = false;
    for ch in lowered.chars() {
        if ch.is_whitespace() || ch.is_control() {
            if !out.is_empty() {
                pending_space = true;
            }
        } else {
            if pending_space {
                out.push(' ');
                pending_space = false;
            }
            out.push(ch);
        }
    }
    out
}

/// Normalises an optional group display name. Empty or whitespace-only groups
/// become `None` (which maps to `group_key = ""` and `group_id = NULL`).
pub fn normalize_group(group: Option<&str>) -> Option<String> {
    let trimmed = group?.trim();
    if trimmed.is_empty() {
        None
    } else {
        Some(trimmed.to_string())
    }
}

/// Normalises an optional `tvg_id`: exact trim (no case folding in v1);
/// empty becomes `None`.
pub fn normalize_tvg_id(tvg_id: Option<&str>) -> Option<String> {
    let trimmed = tvg_id?.trim();
    if trimmed.is_empty() {
        None
    } else {
        Some(trimmed.to_string())
    }
}

/// Normalises an optional Xtream `stream_key`: exact trim; empty becomes `None`.
pub fn normalize_stream_key(stream_key: Option<&str>) -> Option<String> {
    let trimmed = stream_key?.trim();
    if trimmed.is_empty() {
        None
    } else {
        Some(trimmed.to_string())
    }
}

/// Encodes the `name_group` alias value: `name_key || 0x1F || group_key`.
pub fn name_group_value(name_key: &str, group_key: &str) -> Vec<u8> {
    let mut out = Vec::with_capacity(name_key.len() + 1 + group_key.len());
    out.extend_from_slice(name_key.as_bytes());
    out.push(NAME_GROUP_SEPARATOR);
    out.extend_from_slice(group_key.as_bytes());
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn key_is_trimmed_lowercased_and_collapsed() {
        assert_eq!(normalize_key("  Canal  DEMO\tHD  "), "canal demo hd");
        assert_eq!(normalize_key("MÚSICA\n  Clásica"), "música clásica");
        assert_eq!(normalize_key("   "), "");
        assert_eq!(normalize_key("a\u{0000}\u{001F}b"), "a b");
    }

    #[test]
    fn key_applies_nfkc_and_is_idempotent() {
        let fullwidth = "ＡＢＣ　ＨＤ";
        assert_eq!(normalize_key(fullwidth), "abc hd");
        let once = normalize_key("  Ñandú   ✨  HD ");
        assert_eq!(normalize_key(&once), once);
    }

    #[test]
    fn optional_signals_treat_empty_as_none() {
        assert_eq!(normalize_tvg_id(Some("  ")), None);
        // tvg_id is trimmed exactly (no case folding in identity v1).
        assert_eq!(
            normalize_tvg_id(Some(" News.One ")),
            Some("News.One".into())
        );
        assert_eq!(normalize_stream_key(Some("\t")), None);
        assert_eq!(normalize_stream_key(Some(" 42 ")), Some("42".into()));
        assert_eq!(normalize_group(Some("  ")), None);
        assert_eq!(normalize_group(None), None);
        assert_eq!(normalize_group(Some(" Noticias ")), Some("Noticias".into()));
    }

    #[test]
    fn name_group_value_is_unambiguous() {
        let a = name_group_value("a", "b");
        let b = name_group_value("a\x1fb", "");
        // `name_key` can never contain 0x1F after normalisation, so these differ.
        assert_ne!(a, b);
        assert_eq!(a, b"a\x1fb".to_vec());
        assert_eq!(name_group_value("solo", ""), b"solo\x1f".to_vec());
    }
}
