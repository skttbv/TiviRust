//! Parsing of the payload of an `#EXTINF` directive.

use crate::error::M3uErrorKind;

/// The values extracted from one `#EXTINF` directive.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) struct ExtInf<'a> {
    /// Display name, already resolved from the title or its `tvg-name` fallback.
    pub(crate) name: &'a str,
    pub(crate) epg_id: Option<&'a str>,
    pub(crate) logo_url: Option<&'a str>,
    pub(crate) group_title: Option<&'a str>,
}

/// Parses everything that follows the `#EXTINF:` prefix of a directive line.
pub(crate) fn parse_extinf(payload: &str) -> Result<ExtInf<'_>, M3uErrorKind> {
    let (spec, title) = split_title(payload).ok_or(M3uErrorKind::MalformedExtInf)?;
    let attributes = parse_spec(spec)?;

    let title = title.trim();
    let name = if title.is_empty() {
        attributes.tvg_name.unwrap_or("")
    } else {
        title
    };
    if name.is_empty() {
        return Err(M3uErrorKind::EmptyName);
    }

    Ok(ExtInf {
        name,
        epg_id: attributes.tvg_id,
        logo_url: attributes.tvg_logo,
        group_title: attributes.group_title,
    })
}

/// Attributes understood by the parser; unknown attributes are discarded.
#[derive(Debug, Default)]
struct Attributes<'a> {
    tvg_id: Option<&'a str>,
    tvg_name: Option<&'a str>,
    tvg_logo: Option<&'a str>,
    group_title: Option<&'a str>,
}

/// Splits an `#EXTINF` payload at the first comma that is not inside a quoted
/// attribute value.
fn split_title(payload: &str) -> Option<(&str, &str)> {
    let mut in_quotes = false;
    for (index, character) in payload.char_indices() {
        match character {
            '"' => in_quotes = !in_quotes,
            ',' if !in_quotes => return Some((&payload[..index], &payload[index + 1..])),
            _ => {}
        }
    }
    None
}

/// Validates the duration token and parses the attributes that follow it.
fn parse_spec(spec: &str) -> Result<Attributes<'_>, M3uErrorKind> {
    let spec = spec.trim_start();
    let duration_end = spec.find(char::is_whitespace).unwrap_or(spec.len());
    let (duration, rest) = spec.split_at(duration_end);
    if !is_duration(duration) {
        return Err(M3uErrorKind::MalformedExtInf);
    }
    parse_attributes(rest)
}

/// Returns `true` for a finite decimal duration such as `-1`, `0` or `12.5`.
fn is_duration(token: &str) -> bool {
    token.parse::<f64>().is_ok_and(f64::is_finite)
}

/// Parses whitespace-separated `key="value"` pairs.
fn parse_attributes(mut input: &str) -> Result<Attributes<'_>, M3uErrorKind> {
    let mut attributes = Attributes::default();
    loop {
        input = input.trim_start();
        if input.is_empty() {
            return Ok(attributes);
        }

        let (key, after_key) = input.split_once('=').ok_or(M3uErrorKind::MalformedExtInf)?;
        if !is_attribute_key(key) {
            return Err(M3uErrorKind::MalformedExtInf);
        }

        let quoted = after_key
            .strip_prefix('"')
            .ok_or(M3uErrorKind::MalformedExtInf)?;
        let closing_quote = quoted.find('"').ok_or(M3uErrorKind::MalformedExtInf)?;
        let (value, after_value) = quoted.split_at(closing_quote);
        let remaining = &after_value[1..];
        if !remaining.is_empty() && !remaining.starts_with(char::is_whitespace) {
            return Err(M3uErrorKind::MalformedExtInf);
        }

        let value = value.trim();
        let value = (!value.is_empty()).then_some(value);
        match key {
            "tvg-id" => attributes.tvg_id = value,
            "tvg-name" => attributes.tvg_name = value,
            "tvg-logo" => attributes.tvg_logo = value,
            "group-title" => attributes.group_title = value,
            _ => {}
        }
        input = remaining;
    }
}

/// Returns `true` for a non-empty attribute key made of ASCII letters, digits,
/// `-`, `_` or `.`.
fn is_attribute_key(key: &str) -> bool {
    !key.is_empty()
        && key.chars().all(|character| {
            character.is_ascii_alphanumeric() || matches!(character, '-' | '_' | '.')
        })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_a_title_only_entry() {
        let ext = parse_extinf("-1,News One").unwrap();

        assert_eq!(ext.name, "News One");
        assert_eq!(ext.epg_id, None);
        assert_eq!(ext.logo_url, None);
        assert_eq!(ext.group_title, None);
    }

    #[test]
    fn parses_all_known_attributes() {
        let ext = parse_extinf(
            r#"-1 tvg-id="news.one" tvg-name="Ignored Name" tvg-logo="https://cdn.invalid/logo.png" group-title="News",News One"#,
        )
        .unwrap();

        assert_eq!(ext.name, "News One");
        assert_eq!(ext.epg_id, Some("news.one"));
        assert_eq!(ext.logo_url, Some("https://cdn.invalid/logo.png"));
        assert_eq!(ext.group_title, Some("News"));
    }

    #[test]
    fn title_may_contain_commas() {
        let ext = parse_extinf("-1,News, Sports & More").unwrap();

        assert_eq!(ext.name, "News, Sports & More");
    }

    #[test]
    fn quoted_attributes_may_contain_commas_and_equals_signs() {
        let ext = parse_extinf(r#"-1 tvg-id="a=b, c" group-title="News, Sports",Title"#).unwrap();

        assert_eq!(ext.name, "Title");
        assert_eq!(ext.epg_id, Some("a=b, c"));
        assert_eq!(ext.group_title, Some("News, Sports"));
    }

    #[test]
    fn unknown_attributes_are_parsed_and_discarded() {
        let ext =
            parse_extinf(r#"-1 tvg-chno="7" catchup="default" tvg-id="news.one",Title"#).unwrap();

        assert_eq!(ext.name, "Title");
        assert_eq!(ext.epg_id, Some("news.one"));
    }

    #[test]
    fn the_last_duplicate_attribute_wins() {
        let ext = parse_extinf(r#"-1 tvg-id="first" tvg-id="last",Title"#).unwrap();

        assert_eq!(ext.epg_id, Some("last"));
    }

    #[test]
    fn attributes_are_trimmed_and_blank_values_are_absent() {
        let ext = parse_extinf(r#"-1 tvg-id="  news.one  " tvg-logo="   " group-title="",Title"#)
            .unwrap();

        assert_eq!(ext.epg_id, Some("news.one"));
        assert_eq!(ext.logo_url, None);
        assert_eq!(ext.group_title, None);
    }

    #[test]
    fn title_is_trimmed() {
        let ext = parse_extinf("-1,  News One  ").unwrap();

        assert_eq!(ext.name, "News One");
    }

    #[test]
    fn empty_title_falls_back_to_tvg_name() {
        let ext = parse_extinf(r#"-1 tvg-name="Fallback Name",   "#).unwrap();

        assert_eq!(ext.name, "Fallback Name");
    }

    #[test]
    fn empty_title_without_tvg_name_is_an_empty_name_error() {
        assert_eq!(parse_extinf("-1,").unwrap_err(), M3uErrorKind::EmptyName);
        assert_eq!(parse_extinf("-1,   ").unwrap_err(), M3uErrorKind::EmptyName);
        assert_eq!(
            parse_extinf(r#"-1 tvg-name="   ","#).unwrap_err(),
            M3uErrorKind::EmptyName
        );
    }

    #[test]
    fn durations_accept_integers_decimals_and_signs() {
        for payload in [
            "-1,Title",
            "0,Title",
            "12.5,Title",
            "+3,Title",
            "  -1,Title",
        ] {
            assert_eq!(
                parse_extinf(payload).unwrap().name,
                "Title",
                "payload: {payload:?}"
            );
        }
    }

    #[test]
    fn invalid_durations_are_rejected() {
        for payload in [
            ",Title",
            "abc,Title",
            "12s,Title",
            "NaN,Title",
            "inf,Title",
            "1e999,Title",
        ] {
            assert_eq!(
                parse_extinf(payload).unwrap_err(),
                M3uErrorKind::MalformedExtInf,
                "payload: {payload:?}"
            );
        }
    }

    #[test]
    fn missing_comma_is_malformed() {
        assert_eq!(
            parse_extinf(r#"-1 tvg-id="news.one""#).unwrap_err(),
            M3uErrorKind::MalformedExtInf
        );
    }

    #[test]
    fn unclosed_quote_is_malformed() {
        assert_eq!(
            parse_extinf(r#"-1 tvg-id="news.one,Title"#).unwrap_err(),
            M3uErrorKind::MalformedExtInf
        );
    }

    #[test]
    fn unquoted_attribute_values_are_malformed() {
        assert_eq!(
            parse_extinf("-1 tvg-id=news.one,Title").unwrap_err(),
            M3uErrorKind::MalformedExtInf
        );
    }

    #[test]
    fn text_after_a_closing_quote_is_malformed() {
        assert_eq!(
            parse_extinf(r#"-1 tvg-id="news.one"junk,Title"#).unwrap_err(),
            M3uErrorKind::MalformedExtInf
        );
    }

    #[test]
    fn invalid_attribute_keys_are_malformed() {
        assert_eq!(
            parse_extinf(r#"-1 tvg id="news.one",Title"#).unwrap_err(),
            M3uErrorKind::MalformedExtInf
        );
        assert_eq!(
            parse_extinf(r#"-1 ="news.one",Title"#).unwrap_err(),
            M3uErrorKind::MalformedExtInf
        );
        assert_eq!(
            parse_extinf(r#"-1 tvg-id,Title"#).unwrap_err(),
            M3uErrorKind::MalformedExtInf
        );
    }
}
