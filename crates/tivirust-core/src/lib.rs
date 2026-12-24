//! Core domain types for TiviRust.
//!
//! TiviRust is a local-first IPTV player for Android TV built around a Rust
//! core. This crate holds the small, I/O-free domain model shared by the rest
//! of the workspace: a [`Channel`], a [`Playlist`] and the [`ValidationError`]
//! raised when their invariants are violated.
//!
//! It depends only on the Rust standard library and performs no network,
//! file-system or Android work.
//!
//! # Invariants
//!
//! * Every [`Channel`] has a non-empty name and stream URL.
//! * Channel strings are trimmed: optional metadata is either absent or
//!   non-empty, and no stored string starts or ends with whitespace.
//! * Every [`Playlist`] contains at least one channel.
//!
//! Invariants are enforced at construction time; values that exist can be read
//! without further validation.
//!
//! # Example
//!
//! ```
//! use tivirust_core::{Channel, Playlist};
//!
//! let channel = Channel::new("News One", "https://stream.invalid/news-one.m3u8")?
//!     .with_epg_id("news.one")
//!     .with_group("News");
//!
//! let playlist = Playlist::new(vec![channel])?;
//! assert_eq!(playlist.len(), 1);
//! assert_eq!(playlist.channels()[0].group(), Some("News"));
//! # Ok::<(), tivirust_core::ValidationError>(())
//! ```

#![forbid(unsafe_code)]

use std::error::Error;
use std::fmt;
use std::slice;

/// A single IPTV channel: a display name, a stream URL and optional metadata.
///
/// Fields are private so the invariants described on [`Channel::new`] always
/// hold. Metadata starts unset and is attached with the `with_*` builder
/// methods.
///
/// # Example
///
/// ```
/// use tivirust_core::Channel;
///
/// let channel = Channel::new("News One", "https://stream.invalid/news-one.m3u8")?
///     .with_epg_id("news.one")
///     .with_logo_url("https://cdn.invalid/logos/news-one.png");
///
/// assert_eq!(channel.name(), "News One");
/// assert_eq!(channel.epg_id(), Some("news.one"));
/// assert_eq!(channel.group(), None);
/// # Ok::<(), tivirust_core::ValidationError>(())
/// ```
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Channel {
    name: String,
    stream_url: String,
    epg_id: Option<String>,
    group: Option<String>,
    logo_url: Option<String>,
}

impl Channel {
    /// Creates a channel from a display name and a stream URL.
    ///
    /// Both values are trimmed of leading and trailing whitespace before they
    /// are stored. Optional metadata starts unset and can be attached with the
    /// `with_*` builder methods.
    ///
    /// # Errors
    ///
    /// * [`ValidationError::EmptyChannelName`] if `name` is empty after trimming.
    /// * [`ValidationError::EmptyStreamUrl`] if `stream_url` is empty after trimming.
    ///
    /// # Example
    ///
    /// ```
    /// use tivirust_core::{Channel, ValidationError};
    ///
    /// let channel = Channel::new("  News One  ", " https://stream.invalid/news-one.m3u8 ")?;
    /// assert_eq!(channel.name(), "News One");
    /// assert_eq!(channel.epg_id(), None);
    ///
    /// assert_eq!(
    ///     Channel::new("", "https://stream.invalid/news-one.m3u8"),
    ///     Err(ValidationError::EmptyChannelName)
    /// );
    /// # Ok::<(), ValidationError>(())
    /// ```
    pub fn new(
        name: impl Into<String>,
        stream_url: impl Into<String>,
    ) -> Result<Self, ValidationError> {
        let name = name.into();
        let name = name.trim();
        if name.is_empty() {
            return Err(ValidationError::EmptyChannelName);
        }

        let stream_url = stream_url.into();
        let stream_url = stream_url.trim();
        if stream_url.is_empty() {
            return Err(ValidationError::EmptyStreamUrl);
        }

        Ok(Self {
            name: name.to_owned(),
            stream_url: stream_url.to_owned(),
            epg_id: None,
            group: None,
            logo_url: None,
        })
    }

    /// Returns the display name of the channel.
    #[must_use]
    pub fn name(&self) -> &str {
        &self.name
    }

    /// Returns the URL of the channel's stream.
    #[must_use]
    pub fn stream_url(&self) -> &str {
        &self.stream_url
    }

    /// Returns the channel's EPG identifier, if any.
    #[must_use]
    pub fn epg_id(&self) -> Option<&str> {
        self.epg_id.as_deref()
    }

    /// Returns the channel's group, if any.
    #[must_use]
    pub fn group(&self) -> Option<&str> {
        self.group.as_deref()
    }

    /// Returns the URL of the channel's logo, if any.
    #[must_use]
    pub fn logo_url(&self) -> Option<&str> {
        self.logo_url.as_deref()
    }

    /// Sets the EPG identifier, for example the `tvg-id` of an M3U entry.
    ///
    /// Leading and trailing whitespace is trimmed. An empty or whitespace-only
    /// value leaves the metadata unset.
    #[must_use]
    pub fn with_epg_id(mut self, epg_id: impl Into<String>) -> Self {
        self.epg_id = normalize_optional(epg_id);
        self
    }

    /// Sets the display group, for example the `group-title` of an M3U entry.
    ///
    /// Leading and trailing whitespace is trimmed. An empty or whitespace-only
    /// value leaves the metadata unset.
    #[must_use]
    pub fn with_group(mut self, group: impl Into<String>) -> Self {
        self.group = normalize_optional(group);
        self
    }

    /// Sets the logo URL, for example the `tvg-logo` of an M3U entry.
    ///
    /// Leading and trailing whitespace is trimmed. An empty or whitespace-only
    /// value leaves the metadata unset.
    #[must_use]
    pub fn with_logo_url(mut self, logo_url: impl Into<String>) -> Self {
        self.logo_url = normalize_optional(logo_url);
        self
    }
}

/// An ordered, non-empty list of [`Channel`]s.
///
/// # Example
///
/// ```
/// use tivirust_core::{Channel, Playlist};
///
/// let first = Channel::new("News One", "https://stream.invalid/news-one.m3u8")?;
/// let second = Channel::new("Sports Two", "https://stream.invalid/sports-two.m3u8")?;
/// let playlist = Playlist::new(vec![first, second])?;
///
/// assert_eq!(playlist.len(), 2);
/// assert_eq!(playlist.channels()[1].name(), "Sports Two");
/// # Ok::<(), tivirust_core::ValidationError>(())
/// ```
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Playlist {
    channels: Vec<Channel>,
}

impl Playlist {
    /// Creates a playlist from `channels`, preserving their order.
    ///
    /// # Errors
    ///
    /// Returns [`ValidationError::EmptyPlaylist`] when `channels` is empty.
    pub fn new(channels: Vec<Channel>) -> Result<Self, ValidationError> {
        if channels.is_empty() {
            return Err(ValidationError::EmptyPlaylist);
        }
        Ok(Self { channels })
    }

    /// Returns the channels in playlist order.
    #[must_use]
    pub fn channels(&self) -> &[Channel] {
        &self.channels
    }

    /// Returns the number of channels in the playlist.
    #[must_use]
    pub fn len(&self) -> usize {
        self.channels.len()
    }

    /// Returns `true` if the playlist has no channels.
    ///
    /// A [`Playlist`] is non-empty by construction, so this always returns
    /// `false`. It exists for consistency with [`Playlist::len`].
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.channels.is_empty()
    }

    /// Consumes the playlist and returns its channels in order.
    #[must_use]
    pub fn into_channels(self) -> Vec<Channel> {
        self.channels
    }
}

impl<'a> IntoIterator for &'a Playlist {
    type Item = &'a Channel;
    type IntoIter = slice::Iter<'a, Channel>;

    fn into_iter(self) -> Self::IntoIter {
        self.channels.iter()
    }
}

impl IntoIterator for Playlist {
    type Item = Channel;
    type IntoIter = std::vec::IntoIter<Channel>;

    fn into_iter(self) -> Self::IntoIter {
        self.channels.into_iter()
    }
}

/// A domain invariant that was violated while building a [`Channel`] or [`Playlist`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ValidationError {
    /// A channel name was empty or contained only whitespace.
    EmptyChannelName,
    /// A stream URL was empty or contained only whitespace.
    EmptyStreamUrl,
    /// A playlist was created without any channels.
    EmptyPlaylist,
}

impl fmt::Display for ValidationError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(match self {
            Self::EmptyChannelName => "channel name must not be empty",
            Self::EmptyStreamUrl => "stream URL must not be empty",
            Self::EmptyPlaylist => "playlist must contain at least one channel",
        })
    }
}

impl Error for ValidationError {}

/// Trims `value` and collapses an empty result to `None`.
fn normalize_optional(value: impl Into<String>) -> Option<String> {
    let value = value.into();
    let trimmed = value.trim();
    (!trimmed.is_empty()).then(|| trimmed.to_owned())
}

#[cfg(test)]
mod tests {
    use super::*;

    const STREAM: &str = "https://stream.invalid/news-one.m3u8";

    #[test]
    fn stored_fields_are_trimmed() {
        let channel = Channel::new("\tNews One ", format!(" {STREAM}\n"))
            .unwrap()
            .with_epg_id(" news.one ")
            .with_group(" News ")
            .with_logo_url(" https://cdn.invalid/logos/news-one.png ");

        assert_eq!(channel.name, "News One");
        assert_eq!(channel.stream_url, STREAM);
        assert_eq!(channel.epg_id.as_deref(), Some("news.one"));
        assert_eq!(channel.group.as_deref(), Some("News"));
        assert_eq!(
            channel.logo_url.as_deref(),
            Some("https://cdn.invalid/logos/news-one.png")
        );
    }

    #[test]
    fn new_channel_has_no_metadata() {
        let channel = Channel::new("News One", STREAM).unwrap();

        assert_eq!(channel.epg_id, None);
        assert_eq!(channel.group, None);
        assert_eq!(channel.logo_url, None);
    }

    #[test]
    fn new_channel_rejects_names_and_urls_that_are_blank() {
        for name in ["", " ", "\t\n"] {
            assert_eq!(
                Channel::new(name, STREAM),
                Err(ValidationError::EmptyChannelName)
            );
        }
        for url in ["", " ", "\t\n"] {
            assert_eq!(
                Channel::new("News One", url),
                Err(ValidationError::EmptyStreamUrl)
            );
        }
    }

    #[test]
    fn builders_normalize_blank_metadata_to_none() {
        let channel = Channel::new("News One", STREAM)
            .unwrap()
            .with_epg_id("news.one")
            .with_epg_id("   ")
            .with_group("")
            .with_logo_url("\t\n");

        assert_eq!(channel.epg_id, None);
        assert_eq!(channel.group, None);
        assert_eq!(channel.logo_url, None);
    }

    #[test]
    fn playlist_requires_at_least_one_channel() {
        assert_eq!(
            Playlist::new(Vec::new()),
            Err(ValidationError::EmptyPlaylist)
        );

        let playlist = Playlist::new(vec![Channel::new("News One", STREAM).unwrap()]).unwrap();
        assert_eq!(playlist.len(), 1);
        assert!(!playlist.is_empty());
    }

    #[test]
    fn playlist_into_channels_preserves_order() {
        let first = Channel::new("News One", STREAM).unwrap();
        let second = Channel::new("Sports Two", "https://stream.invalid/sports-two.m3u8").unwrap();
        let playlist = Playlist::new(vec![first.clone(), second.clone()]).unwrap();

        assert_eq!(playlist.channels(), &[first.clone(), second.clone()]);
        assert_eq!(playlist.into_channels(), vec![first, second]);
    }

    #[test]
    fn playlist_into_iterator_yields_references_then_values() {
        let playlist = Playlist::new(vec![
            Channel::new("News One", STREAM).unwrap(),
            Channel::new("Sports Two", "https://stream.invalid/sports-two.m3u8").unwrap(),
        ])
        .unwrap();

        let borrowed: Vec<&str> = (&playlist).into_iter().map(Channel::name).collect();
        assert_eq!(borrowed, ["News One", "Sports Two"]);

        let owned: Vec<String> = playlist
            .into_iter()
            .map(|channel| channel.name().to_owned())
            .collect();
        assert_eq!(owned, ["News One".to_owned(), "Sports Two".to_owned()]);
    }

    #[test]
    fn validation_errors_have_messages_and_are_std_errors() {
        fn assert_std_error<E: Error + Send + Sync + 'static>() {}
        assert_std_error::<ValidationError>();

        assert_eq!(
            ValidationError::EmptyChannelName.to_string(),
            "channel name must not be empty"
        );
        assert_eq!(
            ValidationError::EmptyStreamUrl.to_string(),
            "stream URL must not be empty"
        );
        assert_eq!(
            ValidationError::EmptyPlaylist.to_string(),
            "playlist must contain at least one channel"
        );

        let error: &dyn Error = &ValidationError::EmptyPlaylist;
        assert!(error.source().is_none());
    }
}
