//! Integration tests for the public `parse` API.
//!
//! Every URL in these tests and in `tests/fixtures/sample.m3u` is synthetic and
//! uses the reserved `.invalid` top-level domain.

use tivirust_core::{Channel, ValidationError};
use tivirust_m3u::{M3uError, M3uErrorKind, parse};

fn channel(name: &str, stream_url: &str) -> Channel {
    Channel::new(name, stream_url).expect("test channel should be valid")
}

fn expect_error(input: &str) -> M3uError {
    match parse(input) {
        Ok(playlist) => panic!("expected a parse error, got {playlist:?}"),
        Err(error) => error,
    }
}

#[test]
fn parses_the_synthetic_fixture_with_bom_and_crlf() {
    let input = include_str!("fixtures/sample.m3u");
    assert!(
        input.starts_with('\u{feff}'),
        "fixture must start with a BOM"
    );
    assert!(input.contains("\r\n"), "fixture must use CRLF line endings");

    let playlist = parse(input).expect("fixture should parse");

    let expected = [
        channel("News One", "https://stream.invalid/news-one.m3u8")
            .with_epg_id("news.one")
            .with_group("News")
            .with_logo_url("https://cdn.invalid/logos/news-one.png"),
        channel(
            "Sports Two: Live & Loud",
            "https://stream.invalid/sports-two.m3u8",
        )
        .with_epg_id("sports.two")
        .with_group("Sports, Live")
        .with_logo_url("https://cdn.invalid/logos/sports-two.png"),
        channel("Docs Channel", "https://stream.invalid/docs.m3u8")
            .with_group("Documentaries")
            .with_logo_url("https://cdn.invalid/logos/docs.png"),
        channel("Local Radio, UK & IE", "https://radio.invalid/local-radio").with_group("Radio"),
        channel("Fallback Name", "https://stream.invalid/fallback.m3u8"),
        channel("Music One", "https://music.invalid/one").with_group("Music"),
    ];

    assert_eq!(playlist.channels(), expected.as_slice());
    assert_eq!(playlist.len(), 6);
}

#[test]
fn parses_a_minimal_playlist() {
    let playlist = parse("#EXTM3U\n#EXTINF:-1,News One\nhttps://stream.invalid/news-one.m3u8\n")
        .expect("minimal playlist should parse");

    assert_eq!(playlist.len(), 1);
    let channel = &playlist.channels()[0];
    assert_eq!(channel.name(), "News One");
    assert_eq!(channel.stream_url(), "https://stream.invalid/news-one.m3u8");
    assert_eq!(channel.epg_id(), None);
    assert_eq!(channel.group(), None);
    assert_eq!(channel.logo_url(), None);
}

#[test]
fn accepts_a_bom_and_blank_lines_before_the_header() {
    let input =
        "\u{feff}\n\n  #EXTM3U  \n\n#EXTINF:-1,News One\nhttps://stream.invalid/news-one.m3u8\n";
    let playlist = parse(input).expect("BOM and leading blank lines should be accepted");

    assert_eq!(playlist.channels()[0].name(), "News One");
}

#[test]
fn accepts_crlf_line_endings_without_a_bom() {
    let input = "#EXTM3U\r\n#EXTINF:-1 tvg-id=\"news.one\",News One\r\nhttps://stream.invalid/news-one.m3u8\r\n";
    let playlist = parse(input).expect("CRLF should be accepted");

    let channel = &playlist.channels()[0];
    assert_eq!(channel.name(), "News One");
    assert_eq!(channel.stream_url(), "https://stream.invalid/news-one.m3u8");
    assert_eq!(channel.epg_id(), Some("news.one"));
}

#[test]
fn ignores_blank_lines_between_entries_and_preserves_order() {
    let input = "\n#EXTM3U\n\n#EXTINF:-1,First\n\nhttps://stream.invalid/first\n\n\n#EXTINF:-1,Second\n   \nhttps://stream.invalid/second\n\n";
    let playlist = parse(input).expect("blank lines should be ignored");

    let names: Vec<&str> = playlist.channels().iter().map(Channel::name).collect();
    assert_eq!(names, ["First", "Second"]);
}

#[test]
fn header_attributes_are_ignored() {
    let input = "#EXTM3U x-tvg-url=\"https://epg.invalid/guide.xml\" url-tvg=\"https://epg.invalid/guide.xml\"\n#EXTINF:-1,News One\nhttps://stream.invalid/news-one.m3u8\n";
    let playlist = parse(input).expect("header attributes should be ignored");

    assert_eq!(playlist.channels()[0].name(), "News One");
}

#[test]
fn ignores_unknown_directives_and_attributes() {
    let input = "\
#EXTM3U
# a plain comment, treated as an unknown directive
#EXTINF:-1 tvg-chno=\"7\" catchup=\"default\" tvg-id=\"news.one\",News One
#EXTVLCOPT:http-user-agent=SyntheticPlayer/1.0
#KODIPROP:inputstream.adaptive.manifest_type=hls
#EXT-X-CUSTOM-TAG:whatever
https://stream.invalid/news-one.m3u8
";
    let playlist = parse(input).expect("unknown directives and attributes should be ignored");

    let channel = &playlist.channels()[0];
    assert_eq!(channel.name(), "News One");
    assert_eq!(channel.epg_id(), Some("news.one"));
    assert_eq!(channel.group(), None);
    assert_eq!(channel.logo_url(), None);
}

#[test]
fn preserves_commas_in_titles() {
    let input = "#EXTM3U\n#EXTINF:-1,Local Radio, UK & IE\nhttps://radio.invalid/local-radio\n";
    let playlist = parse(input).expect("commas in titles should be preserved");

    assert_eq!(playlist.channels()[0].name(), "Local Radio, UK & IE");
}

#[test]
fn commas_inside_quoted_attributes_do_not_split_the_title() {
    let input = "#EXTM3U\n#EXTINF:-1 group-title=\"News, Sports\" tvg-id=\"mix,one\",The Daily\nhttps://stream.invalid/daily\n";
    let playlist = parse(input).expect("commas inside quoted attributes should be allowed");

    let channel = &playlist.channels()[0];
    assert_eq!(channel.name(), "The Daily");
    assert_eq!(channel.group(), Some("News, Sports"));
    assert_eq!(channel.epg_id(), Some("mix,one"));
}

#[test]
fn group_title_takes_precedence_over_extgrp() {
    let input = "\
#EXTM3U
#EXTINF:-1 group-title=\"News\",News One
#EXTGRP:Fallback
https://stream.invalid/news-one.m3u8
";
    let playlist = parse(input).expect("both group sources should parse");

    assert_eq!(playlist.channels()[0].group(), Some("News"));
}

#[test]
fn extgrp_after_extinf_supplies_the_group() {
    let input =
        "#EXTM3U\n#EXTINF:-1,News One\n#EXTGRP:News\nhttps://stream.invalid/news-one.m3u8\n";
    let playlist = parse(input).expect("#EXTGRP after #EXTINF should parse");

    assert_eq!(playlist.channels()[0].group(), Some("News"));
}

#[test]
fn extgrp_before_extinf_supplies_the_group() {
    let input =
        "#EXTM3U\n#EXTGRP:News\n#EXTINF:-1,News One\nhttps://stream.invalid/news-one.m3u8\n";
    let playlist = parse(input).expect("#EXTGRP before #EXTINF should parse");

    assert_eq!(playlist.channels()[0].group(), Some("News"));
}

#[test]
fn extgrp_applies_only_to_the_next_entry() {
    let input = "#EXTM3U\n#EXTINF:-1,First\n#EXTGRP:News\nhttps://stream.invalid/first\n#EXTINF:-1,Second\nhttps://stream.invalid/second\n";
    let playlist = parse(input).expect("playlist should parse");

    assert_eq!(playlist.channels()[0].group(), Some("News"));
    assert_eq!(playlist.channels()[1].group(), None);
}

#[test]
fn blank_group_title_falls_back_to_extgrp() {
    let input = "#EXTM3U\n#EXTGRP:News\n#EXTINF:-1 group-title=\"\",News One\nhttps://stream.invalid/news-one.m3u8\n";
    let playlist = parse(input).expect("empty group-title should fall back to #EXTGRP");

    assert_eq!(playlist.channels()[0].group(), Some("News"));
}

#[test]
fn empty_metadata_values_are_absent() {
    let input = "#EXTM3U\n#EXTINF:-1 tvg-id=\"\" tvg-logo=\"   \" group-title=\"\",News One\nhttps://stream.invalid/news-one.m3u8\n";
    let playlist = parse(input).expect("empty metadata should parse");

    let channel = &playlist.channels()[0];
    assert_eq!(channel.epg_id(), None);
    assert_eq!(channel.logo_url(), None);
    assert_eq!(channel.group(), None);
}

#[test]
fn metadata_values_are_trimmed() {
    let input = "#EXTM3U\n#EXTINF:-1 tvg-id=\"  news.one  \" tvg-logo=\" https://cdn.invalid/logo.png \" group-title=\" News \",  News One  \nhttps://stream.invalid/news-one.m3u8  \n";
    let playlist = parse(input).expect("metadata should be trimmed");

    let channel = &playlist.channels()[0];
    assert_eq!(channel.name(), "News One");
    assert_eq!(channel.stream_url(), "https://stream.invalid/news-one.m3u8");
    assert_eq!(channel.epg_id(), Some("news.one"));
    assert_eq!(channel.logo_url(), Some("https://cdn.invalid/logo.png"));
    assert_eq!(channel.group(), Some("News"));
}

#[test]
fn tvg_name_is_the_fallback_when_the_title_is_empty() {
    let input = "#EXTM3U\n#EXTINF:-1 tvg-id=\"docs\" tvg-name=\"Docs Channel\",   \nhttps://stream.invalid/docs.m3u8\n";
    let playlist = parse(input).expect("tvg-name fallback should parse");

    let channel = &playlist.channels()[0];
    assert_eq!(channel.name(), "Docs Channel");
    assert_eq!(channel.epg_id(), Some("docs"));
}

#[test]
fn the_title_wins_over_tvg_name_when_both_are_present() {
    let input = "#EXTM3U\n#EXTINF:-1 tvg-name=\"Fallback Name\",Display Name\nhttps://stream.invalid/display\n";
    let playlist = parse(input).expect("title should be preferred over tvg-name");

    assert_eq!(playlist.channels()[0].name(), "Display Name");
}

#[test]
fn accepts_negative_zero_and_fractional_durations() {
    for duration in ["-1", "0", "12.5"] {
        let input =
            format!("#EXTM3U\n#EXTINF:{duration},News One\nhttps://stream.invalid/news-one.m3u8\n");
        let playlist = parse(&input).expect("valid duration should parse");

        assert_eq!(
            playlist.channels()[0].name(),
            "News One",
            "duration {duration}"
        );
    }
}

#[test]
fn stream_urls_are_kept_verbatim_including_query_and_fragment() {
    let url = "https://stream.invalid/live.m3u8?token=abc&channel=1#frag";
    let input = format!("#EXTM3U\n#EXTINF:-1,News One\n{url}\n");
    let playlist = parse(&input).expect("URL should be preserved");

    assert_eq!(playlist.channels()[0].stream_url(), url);
}

#[test]
fn handles_unicode_names_and_attributes() {
    let input = "#EXTM3U\n#EXTINF:-1 tvg-id=\"canal.ñ\" group-title=\"Noticias España\",Canal Ñandú — Noticias, 24h\nhttps://stream.invalid/uni?canal=ñ\n";
    let playlist = parse(input).expect("Unicode should be accepted");

    let channel = &playlist.channels()[0];
    assert_eq!(channel.name(), "Canal Ñandú — Noticias, 24h");
    assert_eq!(channel.epg_id(), Some("canal.ñ"));
    assert_eq!(channel.group(), Some("Noticias España"));
    assert_eq!(channel.stream_url(), "https://stream.invalid/uni?canal=ñ");
}

#[test]
fn parses_a_large_playlist() {
    const COUNT: usize = 2_000;

    let mut input = String::from("#EXTM3U\n");
    for index in 0..COUNT {
        input.push_str(&format!(
            "#EXTINF:-1 tvg-id=\"channel.{index}\" group-title=\"Group {}\",Channel {index}\nhttps://stream.invalid/channel-{index}.m3u8\n",
            index % 10
        ));
    }

    let playlist = parse(&input).expect("large playlist should parse");

    assert_eq!(playlist.len(), COUNT);
    assert_eq!(playlist.channels()[0].name(), "Channel 0");
    assert_eq!(playlist.channels()[COUNT - 1].name(), "Channel 1999");
    assert_eq!(playlist.channels()[COUNT - 1].group(), Some("Group 9"));
    assert_eq!(
        playlist.channels()[COUNT - 1].epg_id(),
        Some("channel.1999")
    );
}

#[test]
fn missing_header_is_reported_at_the_first_content_line() {
    let error = expect_error("#EXTINF:-1,News One\nhttps://stream.invalid/news-one.m3u8\n");

    assert_eq!(error.line(), 1);
    assert_eq!(error.kind(), M3uErrorKind::MissingHeader);
}

#[test]
fn missing_header_is_reported_after_leading_blank_lines() {
    let error = expect_error("\n\n#EXTINF:-1,News One\nhttps://stream.invalid/news-one.m3u8\n");

    assert_eq!(error.line(), 3);
    assert_eq!(error.kind(), M3uErrorKind::MissingHeader);
}

#[test]
fn empty_input_is_reported_as_missing_header_at_line_one() {
    for input in ["", "   ", "\n\n\t\n", "\u{feff}"] {
        let error = expect_error(input);

        assert_eq!(error.line(), 1, "input: {input:?}");
        assert_eq!(
            error.kind(),
            M3uErrorKind::MissingHeader,
            "input: {input:?}"
        );
    }
}

#[test]
fn extinf_without_url_at_end_of_input_is_reported_at_the_extinf_line() {
    let error = expect_error("#EXTM3U\n\n#EXTINF:-1,News One\n");

    assert_eq!(error.line(), 3);
    assert_eq!(error.kind(), M3uErrorKind::ExtInfWithoutUrl);
}

#[test]
fn extinf_followed_by_another_extinf_is_reported_at_the_first_extinf_line() {
    let input = "#EXTM3U\n#EXTINF:-1,First\n#EXTINF:-1,Second\nhttps://stream.invalid/second\n";
    let error = expect_error(input);

    assert_eq!(error.line(), 2);
    assert_eq!(error.kind(), M3uErrorKind::ExtInfWithoutUrl);
}

#[test]
fn url_without_extinf_is_reported_at_the_url_line() {
    let error = expect_error("#EXTM3U\nhttps://stream.invalid/orphan\n");

    assert_eq!(error.line(), 2);
    assert_eq!(error.kind(), M3uErrorKind::UrlWithoutExtInf);
}

#[test]
fn a_second_url_without_extinf_is_reported_at_its_line() {
    let input =
        "#EXTM3U\n#EXTINF:-1,News One\nhttps://stream.invalid/one\nhttps://stream.invalid/two\n";
    let error = expect_error(input);

    assert_eq!(error.line(), 4);
    assert_eq!(error.kind(), M3uErrorKind::UrlWithoutExtInf);
}

#[test]
fn malformed_extinf_without_comma_is_reported() {
    let error = expect_error(
        "#EXTM3U\n#EXTINF:-1 tvg-id=\"news.one\"\nhttps://stream.invalid/news-one.m3u8\n",
    );

    assert_eq!(error.line(), 2);
    assert_eq!(error.kind(), M3uErrorKind::MalformedExtInf);
}

#[test]
fn malformed_extinf_without_colon_is_reported() {
    let error =
        expect_error("#EXTM3U\n#EXTINF -1,News One\nhttps://stream.invalid/news-one.m3u8\n");

    assert_eq!(error.line(), 2);
    assert_eq!(error.kind(), M3uErrorKind::MalformedExtInf);
}

#[test]
fn malformed_extinf_without_colon_but_with_comma_is_reported() {
    let error = expect_error("#EXTM3U\n#EXTINF,News One\nhttps://stream.invalid/news-one.m3u8\n");

    assert_eq!(error.line(), 2);
    assert_eq!(error.kind(), M3uErrorKind::MalformedExtInf);
}

#[test]
fn unknown_directives_sharing_the_extinf_prefix_are_ignored() {
    let input = "#EXTM3U\n#EXTINFO:not an EXTINF directive\n#EXTINF:-1,News One\nhttps://stream.invalid/news-one.m3u8\n";
    let playlist = parse(input).expect("unknown directive should be ignored");

    assert_eq!(playlist.channels()[0].name(), "News One");
}

#[test]
fn malformed_extinf_with_an_invalid_duration_is_reported() {
    for duration in ["abc", "12s", "NaN"] {
        let input =
            format!("#EXTM3U\n#EXTINF:{duration},News One\nhttps://stream.invalid/news-one.m3u8\n");
        let error = expect_error(&input);

        assert_eq!(error.line(), 2, "duration: {duration}");
        assert_eq!(
            error.kind(),
            M3uErrorKind::MalformedExtInf,
            "duration: {duration}"
        );
    }
}

#[test]
fn malformed_extinf_with_an_unclosed_quote_is_reported() {
    let error = expect_error(
        "#EXTM3U\n#EXTINF:-1 tvg-id=\"news.one,News One\nhttps://stream.invalid/news-one.m3u8\n",
    );

    assert_eq!(error.line(), 2);
    assert_eq!(error.kind(), M3uErrorKind::MalformedExtInf);
}

#[test]
fn malformed_extinf_with_an_unquoted_attribute_value_is_reported() {
    let error = expect_error(
        "#EXTM3U\n#EXTINF:-1 tvg-id=news.one,News One\nhttps://stream.invalid/news-one.m3u8\n",
    );

    assert_eq!(error.line(), 2);
    assert_eq!(error.kind(), M3uErrorKind::MalformedExtInf);
}

#[test]
fn empty_title_without_tvg_name_is_reported_at_the_extinf_line() {
    for extinf in [
        "#EXTINF:-1,",
        "#EXTINF:-1,   ",
        "#EXTINF:-1 tvg-name=\"   \",",
    ] {
        let input = format!("#EXTM3U\n{extinf}\nhttps://stream.invalid/news-one.m3u8\n");
        let error = expect_error(&input);

        assert_eq!(error.line(), 2, "extinf: {extinf:?}");
        assert_eq!(error.kind(), M3uErrorKind::EmptyName, "extinf: {extinf:?}");
    }
}

#[test]
fn header_only_playlist_is_reported_as_empty_playlist() {
    for input in [
        "#EXTM3U",
        "#EXTM3U\n\n",
        "#EXTM3U x-tvg-url=\"https://epg.invalid/guide.xml\"\n",
    ] {
        let error = expect_error(input);

        assert_eq!(error.line(), 1, "input: {input:?}");
        assert_eq!(
            error.kind(),
            M3uErrorKind::EmptyPlaylist,
            "input: {input:?}"
        );
    }
}

#[test]
fn errors_display_the_line_and_reason_and_implement_std_error() {
    fn assert_std_error<E: std::error::Error + Send + Sync + 'static>() {}
    assert_std_error::<M3uError>();
    assert_std_error::<ValidationError>();

    let error = expect_error("#EXTM3U\nhttps://stream.invalid/orphan\n");
    assert_eq!(
        error.to_string(),
        "line 2: stream URL without preceding #EXTINF"
    );

    let as_error: &dyn std::error::Error = &error;
    assert!(as_error.source().is_none());
}

#[test]
fn parse_output_can_be_consumed_as_a_core_playlist() {
    let playlist: tivirust_core::Playlist =
        parse("#EXTM3U\n#EXTINF:-1,News One\nhttps://stream.invalid/news-one.m3u8\n")
            .expect("playlist should parse");

    let names: Vec<String> = playlist
        .into_iter()
        .map(|channel| channel.name().to_owned())
        .collect();
    assert_eq!(names, [String::from("News One")]);
}
