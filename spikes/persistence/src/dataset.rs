//! Deterministic synthetic dataset generator (3.000 channels / 3.000 EPG channels /
//! 50.000 programs by default) and fixture helpers.
//!
//! Everything here is synthetic: hosts use `.invalid`, credentials/tokens use `DEMO_*`
//! markers and the PRNG is a fixed-seed SplitMix64. No wall clock, no network, no real data.
//! The logical clock is injected by the caller (`base_now_utc`).

use rusqlite::{Connection, params};

use crate::error::StorageError;
use crate::identity::SnapshotEntry;
use crate::refresh::{
    EpgChannelInput, ProgramInput, RefreshOptions, TriggerKind, refresh_channels,
};
use crate::secrets::CryptoContext;
use crate::userdata::{record_watch, toggle_favorite};

/// Deterministic logical "now" used by the benchmark (2027-01-15T08:00:00Z).
pub const BASE_NOW_UTC: i64 = 1_800_000_000;
/// Fixed PRNG seed for the main scenario (from the annex §6.1).
pub const MAIN_SEED: u64 = 0x5456_5207;

/// Main scenario: 3.000 channels.
pub const MAIN_CHANNELS: usize = 3_000;
/// Main scenario: 3.000 EPG channels.
pub const MAIN_EPG_CHANNELS: usize = 3_000;
/// Main scenario: 50.000 programs.
pub const MAIN_PROGRAMS: usize = 50_000;
/// Main scenario: ~60 groups.
pub const MAIN_GROUPS: usize = 60;
/// Main scenario: 500 favorites.
pub const MAIN_FAVORITES: usize = 500;
/// Main scenario: 300 watch-history rows.
pub const MAIN_HISTORY: usize = 300;

/// Synthetic source URL with a username/password marker in the query string.
pub const DEMO_SOURCE_URL: &str =
    "https://iptv.demo.invalid/playlist/demo.m3u?user=DEMO_USER_M3U_01&password=DEMO_PASS_M3U_01";
/// Synthetic EPG URL with a token marker.
pub const DEMO_EPG_URL: &str = "https://epg.demo.invalid/xmltv/demo.xml?token=DEMO_EPG_TOKEN_01";

const GROUP_NAMES: [&str; 60] = [
    "General",
    "Noticias",
    "Deportes",
    "Cine",
    "Infantil",
    "Documentales",
    "Música 🎵",
    "Cocina",
    "Viajes",
    "Series",
    "Religión",
    "Hogar",
    "Mundo",
    "Economía",
    "Cultura",
    "Ciencia",
    "Tecnología",
    "Motor",
    "Moda",
    "Salud",
    "Educación",
    "Negocios",
    "Política",
    "Historia",
    "Arte",
    "Teatro",
    "Danza",
    "Ópera",
    "Clásica",
    "Rock",
    "Pop",
    "Jazz",
    "Latina",
    "Flamenco",
    "Kids",
    "Anime",
    "Gaming",
    "Esports",
    "Pesca",
    "Caza",
    "Naturaleza",
    "Animales",
    "Jardinería",
    "Bricolaje",
    "Reformas",
    "Inmobiliaria",
    "Motor Sport",
    "Rally",
    "Fútbol",
    "Baloncesto",
    "Tenis",
    "Ciclismo",
    "Golf",
    "Rugby",
    "Boxeo",
    "Artes Marciales",
    "Ajedrez",
    "Póker",
    "Apuestas",
    "Loterías",
];

const NAME_WORDS: [&str; 10] = [
    "Canal",
    "Televisión",
    "Estación",
    "Señal",
    "Red",
    "Pantalla",
    "Emisión",
    "Cadena",
    "Hogar",
    "Mundo",
];

const TITLE_WORDS: [&str; 12] = [
    "Informe",
    "Crónica",
    "Debate",
    "Magacín",
    "Documental",
    "Concierto",
    "Tertulia",
    "Reportaje",
    "Entrevista",
    "Especial",
    "Resumen",
    "Estreno",
];

const CATEGORIES: [&str; 10] = [
    "Noticias",
    "Deportes",
    "Cine",
    "Series",
    "Documental",
    "Infantil",
    "Música",
    "Cultura",
    "Cocina",
    "Viajes",
];

const RATINGS: [&str; 4] = ["TV-G", "TV-PG", "TV-14", "PG-13"];

/// Deterministic synthetic dataset.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Dataset {
    /// Channel source display name.
    pub source_name: String,
    /// Channel source URL (contains synthetic credential markers; must stay encrypted).
    pub source_url: String,
    /// EPG source display name.
    pub epg_source_name: String,
    /// EPG source URL (contains a synthetic token marker; must stay encrypted).
    pub epg_url: String,
    /// Channel snapshot entries in ordinal order.
    pub channels: Vec<SnapshotEntry>,
    /// EPG channels with their programs.
    pub epg: Vec<EpgChannelInput>,
}

impl Dataset {
    /// Generates the main scenario (3.000 channels, 60 groups, 3.000 EPG channels,
    /// 50.000 programs, seed `0x54565207`).
    pub fn main(base_now_utc: i64) -> Result<Self, StorageError> {
        Self::generate(
            MAIN_CHANNELS,
            MAIN_EPG_CHANNELS,
            MAIN_PROGRAMS,
            MAIN_GROUPS,
            MAIN_SEED,
            base_now_utc,
        )
    }

    /// Generates a scaled scenario. Constraints are validated and violations return a typed
    /// `Validation` error rather than panicking.
    ///
    /// - `dup_pairs = min(120, channels / 25, epg_channels / 2)` channels pairs share a
    ///   `tvg_id` (legitimate collision, 120 pairs for the main scenario);
    /// - `no_tvg = channels * 8 / 100` channels have no `tvg_id` (8 % for the main scenario);
    /// - the remaining channels get unique `tvg_id`s backed by EPG channels;
    /// - programs are distributed 10–40 per EPG channel and sum exactly to `programs`.
    pub fn generate(
        channels: usize,
        epg_channels: usize,
        programs: usize,
        groups: usize,
        seed: u64,
        base_now_utc: i64,
    ) -> Result<Self, StorageError> {
        if channels == 0 || epg_channels == 0 {
            return Err(StorageError::Validation(
                "dataset requires at least one channel and one EPG channel".to_string(),
            ));
        }
        if groups == 0 || groups > GROUP_NAMES.len() {
            return Err(StorageError::Validation(
                "dataset groups must be between 1 and 60".to_string(),
            ));
        }
        if programs < epg_channels * 10 || programs > epg_channels * 40 {
            return Err(StorageError::Validation(
                "dataset programs must be between 10 and 40 per EPG channel".to_string(),
            ));
        }
        let dup_pairs = 120usize.min(channels / 25).min(epg_channels / 2);
        let no_tvg = channels * 8 / 100;
        let remaining = channels.saturating_sub(2 * dup_pairs + no_tvg);
        if dup_pairs + remaining > epg_channels {
            return Err(StorageError::Validation(
                "not enough EPG channels for the requested unique tvg_id count".to_string(),
            ));
        }

        let mut rng = SplitMix64::new(seed);
        let total_weight = groups * (groups + 1) / 2;
        let mut entries = Vec::with_capacity(channels);
        for index in 0..channels {
            // The first `groups` channels seed every group (so all 60 exist); the rest are
            // assigned with decreasing weights (group 0 largest, group 59 smallest).
            let group_index = if index < groups {
                index
            } else {
                let mut weight_pick = rng.next_usize(total_weight);
                let mut candidate = 0usize;
                let mut weight = groups;
                while weight_pick >= weight && candidate + 1 < groups {
                    weight_pick -= weight;
                    candidate += 1;
                    weight -= 1;
                }
                candidate
            };
            let group_name = GROUP_NAMES[group_index];

            let mut name = format!("{} Demo {index:04}", NAME_WORDS[index % NAME_WORDS.len()]);
            if index % 7 == 0 {
                name.push_str(" · Ñandú");
            }
            if index % 11 == 0 {
                name.push_str(" ✨");
            }
            if index % 13 == 0 {
                name.push_str(" HD");
            }

            let tvg_id = if index < 2 * dup_pairs {
                Some(epg_id(index / 2))
            } else if index < 2 * dup_pairs + no_tvg {
                None
            } else {
                Some(epg_id(dup_pairs + (index - 2 * dup_pairs - no_tvg)))
            };

            let stream_host = index % 8;
            let token = rng.next_u64();
            let stream_url = format!(
                "https://stream-{stream_host:02}.demo.invalid/live/g{group_index:02}/{index:05}/master.m3u8?token=DEMO_TOKEN_{index:05}_{:08x}",
                (token & 0xFFFF_FFFF) as u32
            );
            let logo_url = if index % 5 < 3 {
                let logo_token = rng.next_u64();
                Some(format!(
                    "https://cdn.demo.invalid/logos/{index:05}.png?token=DEMO_LOGO_{index:05}_{:08x}",
                    (logo_token & 0xFFFF_FFFF) as u32
                ))
            } else {
                None
            };

            entries.push(SnapshotEntry {
                name,
                group: Some(group_name.to_string()),
                tvg_id,
                stream_key: None,
                stream_url,
                logo_url,
            });
        }

        // Program counts: 10 + ((k*7+3) % 13) (+1 for the first 2/3 of channels), adjusted to
        // hit `programs` exactly while staying within 10..=40 per channel.
        let mut counts: Vec<usize> = (0..epg_channels)
            .map(|k| 10 + ((k * 7 + 3) % 13) + usize::from(k < epg_channels * 2 / 3))
            .collect();
        let mut total: usize = counts.iter().sum();
        let mut cursor = 0usize;
        while total < programs {
            if counts[cursor] < 40 {
                counts[cursor] += 1;
                total += 1;
            }
            cursor = (cursor + 1) % epg_channels;
        }
        while total > programs {
            if counts[cursor] > 10 {
                counts[cursor] -= 1;
                total -= 1;
            }
            cursor = (cursor + 1) % epg_channels;
        }
        if total != programs {
            return Err(StorageError::Validation(
                "could not distribute programs within the 10..40 per-channel bounds".to_string(),
            ));
        }

        let window_start = base_now_utc - 24 * 3_600;
        let window_len = 72 * 3_600i64;
        let mut epg = Vec::with_capacity(epg_channels);
        let mut program_seq = 0usize;
        for (epg_index, count) in counts.iter().enumerate() {
            let icon_url = if epg_index % 2 == 0 {
                Some(format!(
                    "https://cdn.demo.invalid/epg-icons/{epg_index:05}.png?token=DEMO_ICON_{epg_index:05}"
                ))
            } else {
                None
            };
            let mut programs = Vec::with_capacity(*count);
            for slot in 0..*count {
                let start_utc = window_start + (slot as i64 * window_len) / (*count as i64);
                let stop_utc = window_start + ((slot as i64 + 1) * window_len) / (*count as i64);
                let title_word = TITLE_WORDS[(epg_index + slot) % TITLE_WORDS.len()];
                let mut title = format!("{title_word} {program_seq:05}");
                if program_seq % 9 == 0 {
                    title.push_str(" · edición especial");
                }
                let subtitle = if program_seq % 4 == 0 {
                    Some(format!("Edición {}", program_seq % 7 + 1))
                } else {
                    None
                };
                let description = if program_seq % 3 == 0 {
                    Some(format!(
                        "Sinopsis sintética del programa {program_seq:05}: contenido de relleno generado de forma determinista para medir consultas de guía; no describe ningún contenido real."
                    ))
                } else {
                    None
                };
                let category =
                    Some(CATEGORIES[(epg_index * 3 + slot) % CATEGORIES.len()].to_string());
                let episode = if slot % 5 == 0 {
                    Some(format!("S{:02}E{:02}", epg_index % 4 + 1, slot % 10 + 1))
                } else {
                    None
                };
                let rating = if slot % 4 == 0 {
                    Some(RATINGS[(epg_index + slot) % RATINGS.len()].to_string())
                } else {
                    None
                };
                programs.push(ProgramInput {
                    start_utc,
                    stop_utc,
                    title,
                    subtitle,
                    description,
                    category,
                    episode,
                    rating,
                });
                program_seq += 1;
            }
            epg.push(EpgChannelInput {
                epg_id: epg_id(epg_index),
                display_name: Some(format!(
                    "EPG {epg_index:05} {}",
                    TITLE_WORDS[epg_index % TITLE_WORDS.len()]
                )),
                icon_url,
                programs,
            });
        }

        Ok(Self {
            source_name: "Demo IPTV sintética".to_string(),
            source_url: DEMO_SOURCE_URL.to_string(),
            epg_source_name: "Demo EPG sintética".to_string(),
            epg_url: DEMO_EPG_URL.to_string(),
            channels: entries,
            epg,
        })
    }

    /// Returns a mutated snapshot for refresh benchmarks: every 10th stream URL token is
    /// rotated, every 15th channel (offset 7, chosen so it never overlaps URL rotation) is
    /// renamed, the last 10 channels disappear and 10 new channels are appended. Resulting
    /// counts for the main scenario: 2.990 pairs + 10 new rows, 10 tombstones; a following
    /// refresh with the base snapshot revives the 10 tombstones by strong `tvg_id` signal
    /// and tombstones the 10 new channels.
    pub fn mutated_snapshot(&self) -> Vec<SnapshotEntry> {
        let mut entries = self.channels.clone();
        for (index, entry) in entries.iter_mut().enumerate() {
            if index % 10 == 0 {
                entry.stream_url = entry
                    .stream_url
                    .replace("token=DEMO_TOKEN_", "token=DEMO_TOKEN_v2_");
            }
            if index % 15 == 7 && entry.name.len() < 54 {
                entry.name.push_str(" HD");
            }
        }
        if entries.len() >= 10 {
            entries.truncate(entries.len() - 10);
        }
        for index in 0..10 {
            entries.push(SnapshotEntry {
                name: format!("Canal Nuevo Demo {index:02}"),
                group: Some("General".to_string()),
                tvg_id: Some(format!("demo.epg.new.{index:02}")),
                stream_key: None,
                stream_url: format!(
                    "https://stream-00.demo.invalid/live/new/{index:02}/index.m3u8?token=DEMO_TOKEN_NEW_{index:02}"
                ),
                logo_url: None,
            });
        }
        entries
    }
}

/// Returns the synthetic EPG id for an index (`demo.epg.00000` …).
pub fn epg_id(index: usize) -> String {
    format!("demo.epg.{index:05}")
}

/// Seeds 500 favorites and 300 history rows over active channels of a source (one transaction).
///
/// Deterministic selection: favorites take every `n/take`-th channel by ordinal; history takes
/// the following stride with timestamps descending from `now_utc`.
pub fn seed_user_data(
    conn: &Connection,
    source_id: i64,
    favorites: usize,
    history: usize,
    now_utc: i64,
) -> Result<(), StorageError> {
    let ids: Vec<i64> = {
        let mut stmt = conn.prepare(
            "SELECT id FROM channels WHERE source_id = ?1 AND removed_at_utc IS NULL ORDER BY ordinal, id",
        )?;
        let rows = stmt.query_map([source_id], |row| row.get::<_, i64>(0))?;
        rows.collect::<Result<Vec<_>, _>>()?
    };
    if ids.is_empty() {
        return Ok(());
    }
    let tx = rusqlite::Transaction::new_unchecked(conn, rusqlite::TransactionBehavior::Immediate)?;
    let fav_take = favorites.min(ids.len());
    if fav_take > 0 {
        let step = (ids.len() / fav_take).max(1);
        for index in 0..fav_take {
            let channel_id = ids[(index * step) % ids.len()];
            tx.execute(
                "INSERT OR IGNORE INTO favorites (channel_id, created_at_utc) VALUES (?1, ?2)",
                params![channel_id, now_utc - index as i64],
            )?;
        }
    }
    let hist_take = history.min(ids.len());
    if hist_take > 0 {
        let step = (ids.len() / hist_take).max(1);
        for index in 0..hist_take {
            let channel_id = ids[(1 + index * step) % ids.len()];
            let watched_at = now_utc - index as i64 * 60;
            tx.execute(
                "INSERT INTO watch_history (channel_id, last_watched_at_utc, watch_count) VALUES (?1, ?2, ?3) ON CONFLICT(channel_id) DO UPDATE SET last_watched_at_utc = excluded.last_watched_at_utc, watch_count = excluded.watch_count",
                params![channel_id, watched_at, 1 + (index as i64 % 5)],
            )?;
        }
    }
    tx.commit()?;
    Ok(())
}

/// Fixture helper for maintenance benchmarks/tests: turns a source's channels into old
/// tombstones and keeps `favorite_count` / `history_count` of them referenced by user data.
///
/// The caller creates `source_id` and imports `entries` at `last_seen_at_utc`; this function
/// then refreshes with an empty snapshot (explicit suspicious-snapshot override) at
/// `retired_at_utc`, so every channel becomes a tombstone with `last_seen_at_utc` and
/// `removed_at_utc = retired_at_utc`, and attaches favorites/history to the first ids.
pub fn create_legacy_tombstones(
    conn: &Connection,
    crypto: &CryptoContext<'_>,
    source_id: i64,
    entries: &[SnapshotEntry],
    last_seen_at_utc: i64,
    retired_at_utc: i64,
    favorite_count: usize,
    history_count: usize,
) -> Result<(), StorageError> {
    let mut import_opts = RefreshOptions::new(last_seen_at_utc);
    import_opts.trigger = TriggerKind::Import;
    refresh_channels(conn, crypto, source_id, entries, &import_opts)?;
    let mut retire_opts = RefreshOptions::new(retired_at_utc);
    retire_opts.allow_suspicious_snapshot = true;
    refresh_channels(conn, crypto, source_id, &[], &retire_opts)?;

    let ids: Vec<i64> = {
        let mut stmt = conn.prepare(
            "SELECT id FROM channels WHERE source_id = ?1 AND removed_at_utc IS NOT NULL ORDER BY ordinal, id",
        )?;
        let rows = stmt.query_map([source_id], |row| row.get::<_, i64>(0))?;
        rows.collect::<Result<Vec<_>, _>>()?
    };
    let fav_take = favorite_count.min(ids.len());
    for channel_id in ids.iter().take(fav_take) {
        toggle_favorite(conn, *channel_id, retired_at_utc)?;
    }
    let hist_start = fav_take;
    let hist_take = history_count.min(ids.len().saturating_sub(hist_start));
    for (offset, channel_id) in ids.iter().skip(hist_start).take(hist_take).enumerate() {
        record_watch(conn, *channel_id, retired_at_utc - offset as i64)?;
    }
    Ok(())
}

struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    fn next_usize(&mut self, bound: usize) -> usize {
        if bound == 0 {
            0
        } else {
            (self.next_u64() % bound as u64) as usize
        }
    }
}
