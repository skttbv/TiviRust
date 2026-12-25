//! Representative read queries and hot-path SQL used by the app and the benchmark.
//!
//! SQL is kept in public constants so `EXPLAIN QUERY PLAN` tests and the benchmark run the
//! exact same statements the query functions use. Everything is parameterised.

use std::fmt;

use rusqlite::{Connection, OptionalExtension, params};
use zeroize::Zeroize;

use crate::crypto::{Aad, DesktopKeyHost, Purpose};
use crate::error::StorageError;
use crate::normalize::normalize_key;
use crate::secrets::open_secret;

/// Channel list for one source ordered by `ordinal`, with a favorite flag.
pub const LIST_CHANNELS_BY_SOURCE: &str = "\
SELECT c.id, c.name, c.group_id, c.group_key, c.tvg_id, c.stream_key, c.ordinal,
       (f.channel_id IS NOT NULL) AS is_favorite
FROM channels c
LEFT JOIN favorites f ON f.channel_id = c.id
WHERE c.source_id = ?1 AND c.removed_at_utc IS NULL
ORDER BY c.ordinal, c.id";

/// Channel list for one group ordered by `ordinal`, with a favorite flag.
pub const LIST_CHANNELS_BY_GROUP: &str = "\
SELECT c.id, c.name, c.group_id, c.group_key, c.tvg_id, c.stream_key, c.ordinal,
       (f.channel_id IS NOT NULL) AS is_favorite
FROM channels c
LEFT JOIN favorites f ON f.channel_id = c.id
WHERE c.group_id = ?1 AND c.removed_at_utc IS NULL
ORDER BY c.ordinal, c.id";

/// Visible window of channels (`ordinal >= ?2 AND ordinal < ?3`), with a favorite flag.
pub const LIST_CHANNELS_WINDOW: &str = "\
SELECT c.id, c.name, c.group_id, c.group_key, c.tvg_id, c.stream_key, c.ordinal,
       (f.channel_id IS NOT NULL) AS is_favorite
FROM channels c
LEFT JOIN favorites f ON f.channel_id = c.id
WHERE c.source_id = ?1 AND c.removed_at_utc IS NULL
  AND c.ordinal >= ?2 AND c.ordinal < ?3
ORDER BY c.ordinal, c.id";

/// EPG window for all active channels of a source overlapping `[?3, ?2)`.
pub const GUIDE_WINDOW: &str = "\
SELECT c.id, c.ordinal, p.id, p.start_utc, p.stop_utc, p.title, p.category
FROM channels c
JOIN channel_epg_links l ON l.channel_id = c.id
JOIN epg_programs p ON p.epg_channel_id = l.epg_channel_id
WHERE c.source_id = ?1 AND c.removed_at_utc IS NULL
  AND p.start_utc < ?2 AND p.stop_utc > ?3
ORDER BY c.ordinal, p.start_utc, p.id";

/// EPG window limited to an ordinal range (`?4 <= ordinal < ?5`).
pub const GUIDE_WINDOW_LIMITED: &str = "\
SELECT c.id, c.ordinal, p.id, p.start_utc, p.stop_utc, p.title, p.category
FROM channels c
JOIN channel_epg_links l ON l.channel_id = c.id
JOIN epg_programs p ON p.epg_channel_id = l.epg_channel_id
WHERE c.source_id = ?1 AND c.removed_at_utc IS NULL
  AND p.start_utc < ?2 AND p.stop_utc > ?3
  AND c.ordinal >= ?4 AND c.ordinal < ?5
ORDER BY c.ordinal, p.start_utc, p.id";

/// Program detail by primary key.
pub const PROGRAM_DETAIL: &str = "\
SELECT id, epg_channel_id, start_utc, stop_utc, title, subtitle, description, category, episode, rating, extra_json
FROM epg_programs
WHERE id = ?1";

/// Substring search over active channel `name_key` (escaped `LIKE`, bounded limit).
pub const SEARCH_CHANNELS: &str = "\
SELECT c.id, c.name, c.group_key, c.ordinal, c.tvg_id
FROM channels c
WHERE c.source_id = ?1 AND c.removed_at_utc IS NULL
  AND c.name_key LIKE ?2 ESCAPE '\\'
ORDER BY c.ordinal, c.id
LIMIT ?3";

/// Favorites (active channels only), ordered by channel ordinal.
pub const LIST_FAVORITES: &str = "\
SELECT c.id, c.name, c.group_key, c.ordinal, f.created_at_utc
FROM favorites f
JOIN channels c ON c.id = f.channel_id
WHERE c.removed_at_utc IS NULL
ORDER BY c.ordinal, c.id
LIMIT ?1";

/// Most recent watched channels (active only).
pub const RECENT_HISTORY: &str = "\
SELECT h.channel_id, c.name, h.last_watched_at_utc, h.watch_count
FROM watch_history h
JOIN channels c ON c.id = h.channel_id
WHERE c.removed_at_utc IS NULL
ORDER BY h.last_watched_at_utc DESC, h.channel_id ASC
LIMIT ?1";

/// Envelope lookup for resolving a channel's stream URL.
pub const RESOLVE_STREAM_SECRET: &str = "\
SELECT stream_url_secret_id
FROM channels
WHERE id = ?1 AND removed_at_utc IS NULL";

/// Tombstone purge candidates (older than `?1`, without favorite or history).
pub const PURGE_TOMBSTONE_CANDIDATES: &str = "\
SELECT c.id, c.stream_url_secret_id, c.logo_url_secret_id
FROM channels c
WHERE c.removed_at_utc IS NOT NULL
  AND c.last_seen_at_utc <= ?1
  AND NOT EXISTS (SELECT 1 FROM favorites f WHERE f.channel_id = c.id)
  AND NOT EXISTS (SELECT 1 FROM watch_history h WHERE h.channel_id = c.id)
ORDER BY c.id";

/// Expired program purge.
pub const PURGE_EXPIRED_PROGRAMS: &str = "DELETE FROM epg_programs WHERE stop_utc < ?1";

/// Channel list row.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ChannelListRow {
    /// Channel id.
    pub id: i64,
    /// Visible name.
    pub name: String,
    /// Group id, if any.
    pub group_id: Option<i64>,
    /// Group key (`""` when ungrouped).
    pub group_key: String,
    /// `tvg_id`, if any.
    pub tvg_id: Option<String>,
    /// Xtream `stream_key`, if any.
    pub stream_key: Option<String>,
    /// Snapshot ordinal.
    pub ordinal: i64,
    /// Whether the channel is a favorite.
    pub is_favorite: bool,
}

/// Guide window row (one program for one channel).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GuideRow {
    /// Channel id.
    pub channel_id: i64,
    /// Channel ordinal.
    pub ordinal: i64,
    /// Program id.
    pub program_id: i64,
    /// Program start (epoch UTC seconds).
    pub start_utc: i64,
    /// Program stop (epoch UTC seconds).
    pub stop_utc: i64,
    /// Program title.
    pub title: String,
    /// Program category, if any.
    pub category: Option<String>,
}

/// Full program row by id.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ProgramRow {
    /// Program id.
    pub id: i64,
    /// EPG channel id.
    pub epg_channel_id: i64,
    /// Start time (epoch UTC seconds).
    pub start_utc: i64,
    /// Stop time (epoch UTC seconds).
    pub stop_utc: i64,
    /// Title.
    pub title: String,
    /// Subtitle.
    pub subtitle: Option<String>,
    /// Description.
    pub description: Option<String>,
    /// Category.
    pub category: Option<String>,
    /// Episode identifier.
    pub episode: Option<String>,
    /// Rating.
    pub rating: Option<String>,
    /// Allowlisted extra JSON (NULL in the synthetic dataset).
    pub extra_json: Option<String>,
}

/// Channel search row.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SearchRow {
    /// Channel id.
    pub id: i64,
    /// Visible name.
    pub name: String,
    /// Group key.
    pub group_key: String,
    /// Channel ordinal.
    pub ordinal: i64,
    /// `tvg_id`, if any.
    pub tvg_id: Option<String>,
}

/// Favorite row.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FavoriteRow {
    /// Channel id.
    pub channel_id: i64,
    /// Visible name.
    pub name: String,
    /// Group key.
    pub group_key: String,
    /// Channel ordinal.
    pub ordinal: i64,
    /// When the favorite was created.
    pub created_at_utc: i64,
}

/// Watch-history row.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HistoryRow {
    /// Channel id.
    pub channel_id: i64,
    /// Visible name.
    pub name: String,
    /// Last watched timestamp.
    pub last_watched_at_utc: i64,
    /// Cumulative watch count.
    pub watch_count: i64,
}

/// Resolved stream URL. Redacted in `Debug`/`Display`; zeroised on drop.
///
/// Callers must not log [`Self::expose`]; it exists only to hand the URL to the player.
pub struct ResolvedStreamUrl(String);

impl ResolvedStreamUrl {
    /// Exposes the plaintext URL to the playback layer. Never log or format this value.
    pub fn expose(&self) -> &str {
        &self.0
    }

    /// Length in bytes of the resolved URL (safe for diagnostics).
    pub fn len(&self) -> usize {
        self.0.len()
    }

    /// Whether the resolved URL is empty (never for valid rows).
    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }
}

impl fmt::Debug for ResolvedStreamUrl {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("ResolvedStreamUrl(<redacted>)")
    }
}

impl fmt::Display for ResolvedStreamUrl {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("<redacted>")
    }
}

impl Drop for ResolvedStreamUrl {
    fn drop(&mut self) {
        self.0.zeroize();
    }
}

fn map_channel_list_row(row: &rusqlite::Row<'_>) -> rusqlite::Result<ChannelListRow> {
    Ok(ChannelListRow {
        id: row.get(0)?,
        name: row.get(1)?,
        group_id: row.get(2)?,
        group_key: row.get(3)?,
        tvg_id: row.get(4)?,
        stream_key: row.get(5)?,
        ordinal: row.get(6)?,
        is_favorite: row.get(7)?,
    })
}

/// Lists all active channels of a source ordered by `ordinal`.
pub fn list_channels(
    conn: &Connection,
    source_id: i64,
) -> Result<Vec<ChannelListRow>, StorageError> {
    let mut stmt = conn.prepare(LIST_CHANNELS_BY_SOURCE)?;
    let rows = stmt.query_map([source_id], map_channel_list_row)?;
    let mut out = Vec::new();
    for row in rows {
        out.push(row?);
    }
    Ok(out)
}

/// Lists active channels of a group ordered by `ordinal`.
pub fn list_channels_by_group(
    conn: &Connection,
    group_id: i64,
) -> Result<Vec<ChannelListRow>, StorageError> {
    let mut stmt = conn.prepare(LIST_CHANNELS_BY_GROUP)?;
    let rows = stmt.query_map([group_id], map_channel_list_row)?;
    let mut out = Vec::new();
    for row in rows {
        out.push(row?);
    }
    Ok(out)
}

/// Lists a visible window of channels (`start_ordinal <= ordinal < start_ordinal + count`).
pub fn list_channels_window(
    conn: &Connection,
    source_id: i64,
    start_ordinal: i64,
    count: i64,
) -> Result<Vec<ChannelListRow>, StorageError> {
    let end_ordinal = start_ordinal.saturating_add(count);
    let mut stmt = conn.prepare(LIST_CHANNELS_WINDOW)?;
    let rows = stmt.query_map(
        params![source_id, start_ordinal, end_ordinal],
        map_channel_list_row,
    )?;
    let mut out = Vec::new();
    for row in rows {
        out.push(row?);
    }
    Ok(out)
}

/// Loads the EPG window `[window_start_utc, window_end_utc)` overlapping programs.
///
/// When `ordinal_range` is `Some((start, end))`, only channels with `start <= ordinal < end`
/// are included (visible screen); otherwise all active channels of the source are queried.
pub fn guide_window(
    conn: &Connection,
    source_id: i64,
    ordinal_range: Option<(i64, i64)>,
    window_start_utc: i64,
    window_end_utc: i64,
) -> Result<Vec<GuideRow>, StorageError> {
    let mut out = Vec::new();
    match ordinal_range {
        Some((ordinal_start, ordinal_end)) => {
            let mut stmt = conn.prepare(GUIDE_WINDOW_LIMITED)?;
            let rows = stmt.query_map(
                params![
                    source_id,
                    window_end_utc,
                    window_start_utc,
                    ordinal_start,
                    ordinal_end
                ],
                |row| {
                    Ok(GuideRow {
                        channel_id: row.get(0)?,
                        ordinal: row.get(1)?,
                        program_id: row.get(2)?,
                        start_utc: row.get(3)?,
                        stop_utc: row.get(4)?,
                        title: row.get(5)?,
                        category: row.get(6)?,
                    })
                },
            )?;
            for row in rows {
                out.push(row?);
            }
        }
        None => {
            let mut stmt = conn.prepare(GUIDE_WINDOW)?;
            let rows = stmt.query_map(
                params![source_id, window_end_utc, window_start_utc],
                |row| {
                    Ok(GuideRow {
                        channel_id: row.get(0)?,
                        ordinal: row.get(1)?,
                        program_id: row.get(2)?,
                        start_utc: row.get(3)?,
                        stop_utc: row.get(4)?,
                        title: row.get(5)?,
                        category: row.get(6)?,
                    })
                },
            )?;
            for row in rows {
                out.push(row?);
            }
        }
    }
    Ok(out)
}

/// Loads one program by primary key.
pub fn program_detail(
    conn: &Connection,
    program_id: i64,
) -> Result<Option<ProgramRow>, StorageError> {
    let row = conn
        .query_row(PROGRAM_DETAIL, [program_id], |row| {
            Ok(ProgramRow {
                id: row.get(0)?,
                epg_channel_id: row.get(1)?,
                start_utc: row.get(2)?,
                stop_utc: row.get(3)?,
                title: row.get(4)?,
                subtitle: row.get(5)?,
                description: row.get(6)?,
                category: row.get(7)?,
                episode: row.get(8)?,
                rating: row.get(9)?,
                extra_json: row.get(10)?,
            })
        })
        .optional()?;
    Ok(row)
}

fn escape_like(term: &str) -> String {
    let mut out = String::with_capacity(term.len() + 2);
    for ch in term.chars() {
        match ch {
            '\\' => out.push_str("\\\\"),
            '%' => out.push_str("\\%"),
            '_' => out.push_str("\\_"),
            other => out.push(other),
        }
    }
    out
}

/// Substring search over normalised channel names, ordered by `ordinal`, bounded by `limit`.
pub fn search_channels(
    conn: &Connection,
    source_id: i64,
    term: &str,
    limit: i64,
) -> Result<Vec<SearchRow>, StorageError> {
    let normalized = normalize_key(term);
    if normalized.is_empty() {
        return Ok(Vec::new());
    }
    let pattern = format!("%{}%", escape_like(&normalized));
    let mut stmt = conn.prepare(SEARCH_CHANNELS)?;
    let rows = stmt.query_map(params![source_id, pattern, limit.max(1)], |row| {
        Ok(SearchRow {
            id: row.get(0)?,
            name: row.get(1)?,
            group_key: row.get(2)?,
            ordinal: row.get(3)?,
            tvg_id: row.get(4)?,
        })
    })?;
    let mut out = Vec::new();
    for row in rows {
        out.push(row?);
    }
    Ok(out)
}

/// Lists favorites of active channels ordered by ordinal.
pub fn list_favorites(conn: &Connection, limit: i64) -> Result<Vec<FavoriteRow>, StorageError> {
    let mut stmt = conn.prepare(LIST_FAVORITES)?;
    let rows = stmt.query_map([limit.max(1)], |row| {
        Ok(FavoriteRow {
            channel_id: row.get(0)?,
            name: row.get(1)?,
            group_key: row.get(2)?,
            ordinal: row.get(3)?,
            created_at_utc: row.get(4)?,
        })
    })?;
    let mut out = Vec::new();
    for row in rows {
        out.push(row?);
    }
    Ok(out)
}

/// Lists the most recently watched active channels.
pub fn recent_history(conn: &Connection, limit: i64) -> Result<Vec<HistoryRow>, StorageError> {
    let mut stmt = conn.prepare(RECENT_HISTORY)?;
    let rows = stmt.query_map([limit.max(1)], |row| {
        Ok(HistoryRow {
            channel_id: row.get(0)?,
            name: row.get(1)?,
            last_watched_at_utc: row.get(2)?,
            watch_count: row.get(3)?,
        })
    })?;
    let mut out = Vec::new();
    for row in rows {
        out.push(row?);
    }
    Ok(out)
}

/// Resolves and decrypts the stream URL of an active channel.
///
/// The returned wrapper is redacted in `Debug`/`Display`; errors never include the URL.
pub fn resolve_stream_url(
    conn: &Connection,
    host: &DesktopKeyHost,
    channel_id: i64,
) -> Result<ResolvedStreamUrl, StorageError> {
    let secret_id: Option<i64> = conn
        .query_row(RESOLVE_STREAM_SECRET, [channel_id], |row| row.get(0))
        .optional()?;
    let Some(secret_id) = secret_id else {
        return Err(StorageError::NotFound("channel"));
    };
    let aad = Aad::new(Purpose::ChannelStreamUrl, channel_id);
    let url = open_secret(conn, host, secret_id, &aad)?;
    Ok(ResolvedStreamUrl(url))
}

/// Counts active channels of a source.
pub fn count_active_channels(conn: &Connection, source_id: i64) -> Result<i64, StorageError> {
    let count: i64 = conn.query_row(
        "SELECT count(*) FROM channels WHERE source_id = ?1 AND removed_at_utc IS NULL",
        [source_id],
        |row| row.get(0),
    )?;
    Ok(count)
}

/// Runs `EXPLAIN QUERY PLAN` for `sql` and returns the detail lines.
pub fn explain_query_plan(
    conn: &Connection,
    sql: &str,
    params: &[&dyn rusqlite::ToSql],
) -> Result<Vec<String>, StorageError> {
    let explain_sql = format!("EXPLAIN QUERY PLAN {sql}");
    let mut stmt = conn.prepare(&explain_sql)?;
    let rows = stmt.query_map(rusqlite::params_from_iter(params.iter()), |row| {
        row.get::<_, String>(3)
    })?;
    let mut plan = Vec::new();
    for row in rows {
        plan.push(row?);
    }
    Ok(plan)
}
