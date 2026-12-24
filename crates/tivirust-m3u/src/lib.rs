//! Parser for extended M3U/M3U8 IPTV playlists.
//!
//! This crate turns untrusted M3U text into a validated
//! [`tivirust_core::Playlist`]. It is intentionally small and has no
//! dependencies beyond the workspace core crate. It never performs I/O: pass
//! it the text of a playlist and it returns owned domain values or an
//! [`M3uError`] describing the first problem found.
//!
//! The [`tivirust_core`] types used by [`parse`] are re-exported for
//! convenience.
//!
//! # Supported syntax
//!
//! * An optional UTF-8 byte-order mark at the start of the input is ignored, as
//!   are blank lines anywhere. Both LF and CRLF line endings are accepted.
//! * The first non-blank line must be an `#EXTM3U` header. It may be followed
//!   by whitespace and header attributes, which are ignored.
//! * Each channel entry is an `#EXTINF` directive followed, possibly after
//!   ignored directive lines, by a stream URL on its own line. The stream URL
//!   line is stored trimmed and otherwise verbatim.
//! * An `#EXTINF` line has the form
//!   `#EXTINF:<duration> [key="value" ...],<title>`.
//!   * `<duration>` is required and must be a finite number (`-1`, `0`, `12.5`,
//!     ...). It is validated and discarded.
//!   * Attributes are whitespace-separated `key="value"` pairs. Values must be
//!     double-quoted; they may contain spaces, commas and `=` signs. No escape
//!     sequences are recognised. Values are trimmed and empty values count as
//!     absent. If a key is repeated, the last occurrence wins.
//!   * The known attributes are `tvg-id` (stored as `Channel::epg_id`),
//!     `tvg-name` (fallback display name), `tvg-logo` (stored as
//!     `Channel::logo_url`) and `group-title` (stored as `Channel::group`).
//!     Unknown attributes are ignored.
//!   * `<title>` is everything after the first comma that is not inside a
//!     quoted attribute value, trimmed. It may contain commas. If it is empty,
//!     `tvg-name` is used instead; if that is empty too, parsing fails with
//!     [`M3uErrorKind::EmptyName`].
//! * `#EXTGRP:<group>` supplies the group of the next channel entry when that
//!   entry has no non-empty `group-title`. It may appear before or after the
//!   entry's `#EXTINF`, and applies only to that one entry.
//! * Any other directive line starting with `#` (for example `#EXTVLCOPT` or
//!   `#KODIPROP`) is ignored. In particular, unknown attributes and directives
//!   never fail the parse.
//! * An `#EXTINF` that does not follow this grammar is a
//!   [`M3uErrorKind::MalformedExtInf`] error. A line that spells `#EXTINF`
//!   without the trailing colon is malformed too.
//! * A URL line without a pending `#EXTINF` is a
//!   [`M3uErrorKind::UrlWithoutExtInf`] error. An `#EXTINF` that is not
//!   followed by a URL (because another `#EXTINF` starts or the input ends) is
//!   a [`M3uErrorKind::ExtInfWithoutUrl`] error reported at the `#EXTINF` line.
//! * A playlist whose header is not followed by any channel is a
//!   [`M3uErrorKind::EmptyPlaylist`] error.
//!
//! Parsing is fail-fast: the first problem stops the parse and is reported
//! with its 1-based line number. Empty or blank-only input is reported as a
//! missing header at line 1.
//!
//! # Example
//!
//! ```
//! use tivirust_m3u::{M3uErrorKind, parse};
//!
//! let playlist = parse(
//!     r#"#EXTM3U
//! #EXTINF:-1 tvg-id="news.one" group-title="News",News One
//! https://stream.invalid/news-one.m3u8
//! "#,
//! )?;
//!
//! assert_eq!(playlist.len(), 1);
//! assert_eq!(playlist.channels()[0].name(), "News One");
//! assert_eq!(playlist.channels()[0].epg_id(), Some("news.one"));
//!
//! let error = parse("#EXTM3U\n#EXTINF:-1,News One").unwrap_err();
//! assert_eq!(error.line(), 2);
//! assert_eq!(error.kind(), M3uErrorKind::ExtInfWithoutUrl);
//! # Ok::<(), tivirust_m3u::M3uError>(())
//! ```

#![forbid(unsafe_code)]

mod error;
mod extinf;

pub use error::{M3uError, M3uErrorKind};
use extinf::{ExtInf, parse_extinf};
pub use tivirust_core::{Channel, Playlist, ValidationError};

/// Parses an extended M3U/M3U8 playlist.
///
/// The returned [`Playlist`] preserves channel order and contains only
/// validated [`Channel`]s. Parsing stops at the first problem and returns an
/// [`M3uError`] carrying a 1-based line number.
///
/// See the [crate-level documentation](crate) for the supported syntax and
/// normalization rules.
///
/// # Errors
///
/// Returns an [`M3uError`] when the input does not belong to the supported
/// grammar, for example when the `#EXTM3U` header is missing
/// ([`M3uErrorKind::MissingHeader`]), when an `#EXTINF` directive is malformed
/// ([`M3uErrorKind::MalformedExtInf`]) or when an entry has no stream URL
/// ([`M3uErrorKind::ExtInfWithoutUrl`]).
///
/// # Example
///
/// ```
/// use tivirust_m3u::{M3uErrorKind, parse};
///
/// let playlist = parse(
///     "#EXTM3U\n#EXTINF:-1,News One\nhttps://stream.invalid/news-one.m3u8\n",
/// )?;
/// assert_eq!(playlist.channels()[0].name(), "News One");
///
/// let error = parse("#EXTM3U\nhttps://stream.invalid/orphan\n").unwrap_err();
/// assert_eq!(error.kind(), M3uErrorKind::UrlWithoutExtInf);
/// assert_eq!(error.line(), 2);
/// # Ok::<(), tivirust_m3u::M3uError>(())
/// ```
pub fn parse(input: &str) -> Result<Playlist, M3uError> {
    let input = input.strip_prefix('\u{feff}').unwrap_or(input);

    let mut channels = Vec::new();
    let mut header_line = None;
    let mut pending: Option<PendingEntry<'_>> = None;
    let mut next_extgrp: Option<&str> = None;

    for (index, raw_line) in input.lines().enumerate() {
        let line_number = index + 1;
        let line = raw_line.trim();
        if line.is_empty() {
            continue;
        }

        if header_line.is_none() {
            if is_header(line) {
                header_line = Some(line_number);
                continue;
            }
            return Err(M3uError::new(line_number, M3uErrorKind::MissingHeader));
        }

        if let Some(payload) = line.strip_prefix("#EXTINF:") {
            if let Some(unfinished) = pending.take() {
                return Err(M3uError::new(
                    unfinished.line,
                    M3uErrorKind::ExtInfWithoutUrl,
                ));
            }
            let ext = parse_extinf(payload).map_err(|kind| M3uError::new(line_number, kind))?;
            pending = Some(PendingEntry {
                line: line_number,
                ext,
                extgrp: next_extgrp.take(),
            });
            continue;
        }

        if is_bare_extinf(line) {
            return Err(M3uError::new(line_number, M3uErrorKind::MalformedExtInf));
        }

        if let Some(payload) = line.strip_prefix("#EXTGRP:") {
            let group = payload.trim();
            let group = (!group.is_empty()).then_some(group);
            match &mut pending {
                Some(entry) => entry.extgrp = group,
                None => next_extgrp = group,
            }
            continue;
        }

        if line.starts_with('#') {
            continue;
        }

        let Some(entry) = pending.take() else {
            return Err(M3uError::new(line_number, M3uErrorKind::UrlWithoutExtInf));
        };
        let mut channel = Channel::new(entry.ext.name, line)
            .map_err(|error| M3uError::new(line_number, M3uErrorKind::InvalidChannel(error)))?;
        if let Some(epg_id) = entry.ext.epg_id {
            channel = channel.with_epg_id(epg_id);
        }
        if let Some(group) = entry.ext.group_title.or(entry.extgrp) {
            channel = channel.with_group(group);
        }
        if let Some(logo_url) = entry.ext.logo_url {
            channel = channel.with_logo_url(logo_url);
        }
        channels.push(channel);
    }

    let Some(header_line) = header_line else {
        return Err(M3uError::new(1, M3uErrorKind::MissingHeader));
    };

    if let Some(unfinished) = pending {
        return Err(M3uError::new(
            unfinished.line,
            M3uErrorKind::ExtInfWithoutUrl,
        ));
    }

    match Playlist::new(channels) {
        Ok(playlist) => Ok(playlist),
        Err(ValidationError::EmptyPlaylist) => {
            Err(M3uError::new(header_line, M3uErrorKind::EmptyPlaylist))
        }
        Err(error) => Err(M3uError::new(
            header_line,
            M3uErrorKind::InvalidChannel(error),
        )),
    }
}

/// A parsed `#EXTINF` waiting for its stream URL.
struct PendingEntry<'a> {
    /// 1-based line of the `#EXTINF` directive.
    line: usize,
    ext: ExtInf<'a>,
    /// Group supplied by `#EXTGRP`, used when the entry has no `group-title`.
    extgrp: Option<&'a str>,
}

/// Returns `true` for an `#EXTM3U` line, with or without trailing attributes.
fn is_header(line: &str) -> bool {
    line.strip_prefix("#EXTM3U")
        .is_some_and(|rest| rest.is_empty() || rest.starts_with(char::is_whitespace))
}

/// Returns `true` for an `#EXTINF` line that lacks the `:` after the directive
/// name (including `#EXTINF,Title`) and is therefore malformed rather than an
/// unknown directive.
fn is_bare_extinf(line: &str) -> bool {
    line.strip_prefix("#EXTINF").is_some_and(|rest| {
        rest.is_empty() || rest.starts_with(char::is_whitespace) || rest.starts_with(',')
    })
}
