# tivirust-m3u

Zero-dependency parser for extended M3U/M3U8 IPTV playlists, part of TiviRust.
`parse` turns playlist text into a validated `tivirust_core::Playlist` and
reports the first problem as an `M3uError` with a 1-based line number.

## Example

```rust
use tivirust_m3u::parse;

let playlist = parse(
    "#EXTM3U\n\
     #EXTINF:-1 tvg-id=\"news.one\" group-title=\"News\",News One\n\
     https://stream.invalid/news-one.m3u8\n",
)
.expect("valid playlist");

assert_eq!(playlist.channels()[0].name(), "News One");
assert_eq!(playlist.channels()[0].epg_id(), Some("news.one"));
```

## Supported syntax

- Optional UTF-8 BOM at the start; LF or CRLF line endings; blank lines anywhere.
- The first non-blank line must be `#EXTM3U`; header attributes are ignored.
- Each channel is an `#EXTINF:<duration> [key="value" ...],<title>` line followed
  by the stream URL on its own line (ignored `#` directives may sit in between).
  - `<duration>` must be a finite number (`-1`, `0`, `12.5`, ...).
  - Known attributes: `tvg-id`, `tvg-name`, `tvg-logo`, `group-title`. Values are
    double-quoted and may contain commas; unknown attributes are ignored.
  - `<title>` is everything after the first comma outside quotes. If it is
    empty, `tvg-name` is used as a fallback.
- `#EXTGRP:<group>` sets the group of the next entry when it has no non-empty
  `group-title`; it may appear before or after that entry's `#EXTINF`.
- Unknown `#` directives (for example `#EXTVLCOPT`, `#KODIPROP`) are ignored.
- A URL without a pending `#EXTINF`, an `#EXTINF` without a URL, a malformed
  `#EXTINF`, an empty channel name and a header-only playlist are errors.

See the crate documentation (`cargo doc -p tivirust-m3u --open`) for the
complete grammar, normalization rules and `M3uErrorKind` variants.

## Fixture

`tests/fixtures/sample.m3u` is a synthetic fixture (BOM + CRLF) whose URLs all
use the reserved `.invalid` top-level domain. No real playlist data is
included. Its BOM and CRLF line endings are intentional and protected from Git
normalization by `tests/fixtures/.gitattributes`.

## License

GPL-3.0-or-later. See the repository root for details.
