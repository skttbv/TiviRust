//! Error types returned when an M3U playlist cannot be parsed.

use std::error::Error;
use std::fmt;

use tivirust_core::ValidationError;

/// The category of problem found while parsing an M3U playlist.
///
/// Obtained from [`M3uError::kind`]. The associated [`M3uError`] also carries
/// the 1-based input line where the problem was detected.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum M3uErrorKind {
    /// The input does not start, after optional blank lines, with an `#EXTM3U` header.
    MissingHeader,
    /// An `#EXTINF` entry is not followed by a stream URL.
    ///
    /// Reported at the line of the `#EXTINF` directive, whether another
    /// `#EXTINF` starts before a URL or the input ends first.
    ExtInfWithoutUrl,
    /// A stream URL was found while no `#EXTINF` entry was waiting for it.
    UrlWithoutExtInf,
    /// An `#EXTINF` line does not follow the supported grammar.
    MalformedExtInf,
    /// An `#EXTINF` entry has an empty title and no non-empty `tvg-name`.
    EmptyName,
    /// The playlist has an `#EXTM3U` header but no channel entries.
    EmptyPlaylist,
    /// Reserved for a future domain validation failure.
    ///
    /// The current parser validates names and URLs before reaching this point,
    /// so it does not emit this variant today.
    InvalidChannel(ValidationError),
}

impl fmt::Display for M3uErrorKind {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::MissingHeader => formatter.write_str("missing #EXTM3U header"),
            Self::ExtInfWithoutUrl => formatter.write_str("missing stream URL after #EXTINF"),
            Self::UrlWithoutExtInf => formatter.write_str("stream URL without preceding #EXTINF"),
            Self::MalformedExtInf => formatter.write_str("malformed #EXTINF directive"),
            Self::EmptyName => formatter.write_str("empty channel name"),
            Self::EmptyPlaylist => formatter.write_str("playlist contains no channels"),
            Self::InvalidChannel(error) => write!(formatter, "invalid channel: {error}"),
        }
    }
}

/// A failure encountered while parsing an M3U playlist.
///
/// The error carries the 1-based number of the line where the first problem
/// was found, which is always a real line of the input for syntax errors. An
/// empty or blank-only input is reported at line 1, and a header-only playlist
/// is reported at the line of its `#EXTM3U` header.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct M3uError {
    line: usize,
    kind: M3uErrorKind,
}

impl M3uError {
    pub(crate) fn new(line: usize, kind: M3uErrorKind) -> Self {
        Self { line, kind }
    }

    /// Returns the 1-based line number where the problem was detected.
    #[must_use]
    pub fn line(&self) -> usize {
        self.line
    }

    /// Returns the category of problem that was detected.
    #[must_use]
    pub fn kind(&self) -> M3uErrorKind {
        self.kind
    }
}

impl fmt::Display for M3uError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "line {}: {}", self.line, self.kind)
    }
}

impl Error for M3uError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match &self.kind {
            M3uErrorKind::InvalidChannel(error) => Some(error),
            _ => None,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn display_includes_line_and_reason() {
        let error = M3uError::new(7, M3uErrorKind::MalformedExtInf);

        assert_eq!(error.line(), 7);
        assert_eq!(error.kind(), M3uErrorKind::MalformedExtInf);
        assert_eq!(error.to_string(), "line 7: malformed #EXTINF directive");
    }

    #[test]
    fn syntax_errors_have_no_source() {
        let error = M3uError::new(1, M3uErrorKind::MissingHeader);

        assert!(error.source().is_none());
    }

    #[test]
    fn invalid_channel_exposes_the_validation_error_as_source() {
        let error = M3uError::new(
            4,
            M3uErrorKind::InvalidChannel(ValidationError::EmptyStreamUrl),
        );
        let source = error
            .source()
            .expect("validation error should be the source");

        assert_eq!(source.to_string(), "stream URL must not be empty");
        assert!(source.downcast_ref::<ValidationError>().is_some());
        assert_eq!(
            error.to_string(),
            "line 4: invalid channel: stream URL must not be empty"
        );
    }
}
