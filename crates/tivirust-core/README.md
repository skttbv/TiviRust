# tivirust-core

I/O-free domain model for TiviRust, the local-first IPTV player for Android TV.
This crate is the small set of validated types shared by the rest of the
workspace:

- `Channel`: a non-empty display name and stream URL plus optional `epg_id`,
  `group` and `logo_url` metadata.
- `Playlist`: an ordered, non-empty list of channels.
- `ValidationError`: returned when a constructor invariant is violated
  (implemented with `Display` and `std::error::Error`).

All strings are trimmed on construction and optional metadata is either absent
or non-empty. The crate depends only on the Rust standard library and performs
no network, file-system or Android work.

## Example

```rust
use tivirust_core::{Channel, Playlist};

let channel = Channel::new("News One", "https://stream.invalid/news-one.m3u8")
    .expect("valid channel")
    .with_epg_id("news.one")
    .with_group("News");
let playlist = Playlist::new(vec![channel]).expect("non-empty playlist");

assert_eq!(playlist.len(), 1);
assert_eq!(playlist.channels()[0].group(), Some("News"));
```

## License

GPL-3.0-or-later. See the repository root for details.
