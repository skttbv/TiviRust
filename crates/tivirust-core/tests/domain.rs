//! Integration tests for the public `tivirust-core` API.

use std::error::Error;

use tivirust_core::{Channel, Playlist, ValidationError};

const STREAM: &str = "https://stream.invalid/news-one.m3u8";

fn assert_std_error<E: Error + Send + Sync + 'static>() {}

#[test]
fn channel_new_returns_trimmed_fields() {
    let channel = Channel::new("  News One\t", format!("\n{STREAM} ")).unwrap();

    assert_eq!(channel.name(), "News One");
    assert_eq!(channel.stream_url(), STREAM);
}

#[test]
fn channel_starts_without_metadata() {
    let channel = Channel::new("News One", STREAM).unwrap();

    assert_eq!(channel.epg_id(), None);
    assert_eq!(channel.group(), None);
    assert_eq!(channel.logo_url(), None);
}

#[test]
fn channel_builders_attach_trimmed_metadata() {
    let channel = Channel::new("News One", STREAM)
        .unwrap()
        .with_epg_id(" news.one ")
        .with_group(" News ")
        .with_logo_url(" https://cdn.invalid/logos/news-one.png ");

    assert_eq!(channel.epg_id(), Some("news.one"));
    assert_eq!(channel.group(), Some("News"));
    assert_eq!(
        channel.logo_url(),
        Some("https://cdn.invalid/logos/news-one.png")
    );
}

#[test]
fn channel_builders_treat_blank_values_as_absent() {
    let channel = Channel::new("News One", STREAM)
        .unwrap()
        .with_epg_id("news.one")
        .with_epg_id("")
        .with_group("   ")
        .with_logo_url("\t");

    assert_eq!(channel.epg_id(), None);
    assert_eq!(channel.group(), None);
    assert_eq!(channel.logo_url(), None);
}

#[test]
fn channel_new_rejects_blank_values() {
    let cases = [
        ("", STREAM, ValidationError::EmptyChannelName),
        ("   ", STREAM, ValidationError::EmptyChannelName),
        ("News One", "", ValidationError::EmptyStreamUrl),
        ("News One", " \t\n", ValidationError::EmptyStreamUrl),
    ];

    for (name, url, expected) in cases {
        assert_eq!(
            Channel::new(name, url),
            Err(expected),
            "name={name:?}, url={url:?}"
        );
    }
}

#[test]
fn playlist_new_rejects_an_empty_channel_list() {
    assert_eq!(
        Playlist::new(Vec::new()),
        Err(ValidationError::EmptyPlaylist)
    );
}

#[test]
fn playlist_preserves_channel_order() {
    let first = Channel::new("News One", STREAM).unwrap();
    let second = Channel::new("Sports Two", "https://stream.invalid/sports-two.m3u8").unwrap();
    let playlist = Playlist::new(vec![first.clone(), second.clone()]).unwrap();

    assert_eq!(playlist.len(), 2);
    assert!(!playlist.is_empty());
    assert_eq!(
        playlist.channels(),
        [first.clone(), second.clone()].as_slice()
    );
    assert_eq!(playlist.into_channels(), vec![first, second]);
}

#[test]
fn playlist_can_be_iterated_by_reference_and_by_value() {
    let playlist = Playlist::new(vec![
        Channel::new("News One", STREAM).unwrap(),
        Channel::new("Sports Two", "https://stream.invalid/sports-two.m3u8").unwrap(),
    ])
    .unwrap();

    let names: Vec<&str> = (&playlist).into_iter().map(Channel::name).collect();
    assert_eq!(names, ["News One", "Sports Two"]);

    let owned: Vec<String> = playlist
        .into_iter()
        .map(|channel| channel.name().to_owned())
        .collect();
    assert_eq!(owned, ["News One".to_owned(), "Sports Two".to_owned()]);
}

#[test]
fn validation_errors_have_messages_and_are_std_errors() {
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
