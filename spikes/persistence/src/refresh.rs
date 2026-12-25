//! Atomic refresh workflows: channel reconciliation, EPG replacement and EPG linking.
//!
//! Every refresh is a single `BEGIN IMMEDIATE` transaction. `refresh_runs` is inserted before
//! the transaction (outcome `NULL` = in progress) and updated to `ok` / `failed` afterwards;
//! a failure rolls back all channel/EPG changes and leaves a failed run row with a closed
//! error code. No URLs or secrets are ever included in errors or logs.

use std::collections::{HashMap, HashSet};

use rusqlite::{Connection, OptionalExtension, Transaction, TransactionBehavior, params};

use crate::crypto::{Aad, Purpose};
use crate::error::StorageError;
use crate::identity::{
    AliasKind, Candidate, ChannelAlias, ExistingChannel, SnapshotEntry, match_channels,
    prepare_candidates,
};
use crate::normalize::name_group_value;
use crate::secrets::{
    CryptoContext, delete_secret, insert_secret, open_secret, read_meta, update_secret, write_meta,
};

/// Default suspicious-snapshot threshold (percent of active channels).
pub const DEFAULT_SUSPICIOUS_THRESHOLD_PCT: u32 = 50;

/// Trigger recorded in `refresh_runs.trigger_kind`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TriggerKind {
    /// User-initiated refresh.
    Manual,
    /// Scheduled background refresh.
    Scheduled,
    /// Refresh performed at startup.
    Startup,
    /// Initial import of a source.
    Import,
}

impl TriggerKind {
    /// Database identifier.
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Manual => "manual",
            Self::Scheduled => "scheduled",
            Self::Startup => "startup",
            Self::Import => "import",
        }
    }
}

/// Options controlling one refresh operation.
#[derive(Debug, Clone, Copy)]
pub struct RefreshOptions {
    /// Logical clock (epoch UTC seconds) used for timestamps.
    pub now_utc: i64,
    /// Trigger kind recorded in `refresh_runs`.
    pub trigger: TriggerKind,
    /// When `true`, a snapshot below the threshold is accepted (explicit user confirmation).
    pub allow_suspicious_snapshot: bool,
    /// Minimum incoming/active percentage before a snapshot is considered suspicious.
    pub suspicious_threshold_pct: u32,
}

impl RefreshOptions {
    /// Default options: manual trigger, 50 % suspicious-snapshot threshold, no override.
    pub fn new(now_utc: i64) -> Self {
        Self {
            now_utc,
            trigger: TriggerKind::Manual,
            allow_suspicious_snapshot: false,
            suspicious_threshold_pct: DEFAULT_SUSPICIOUS_THRESHOLD_PCT,
        }
    }
}

/// Result of a successful channel refresh.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RefreshReport {
    /// `refresh_runs.id` of the completed run.
    pub run_id: i64,
    /// Entries in the incoming snapshot.
    pub channels_seen: usize,
    /// New channel rows inserted.
    pub channels_created: usize,
    /// Active channels paired with a candidate (values refreshed in place, `last_seen` updated).
    pub channels_updated: usize,
    /// Tombstones paired with a candidate by a strong signal and revived with the same id.
    pub channels_revived: usize,
    /// Active channels without a candidate, turned into tombstones.
    pub channels_removed: usize,
}

/// One program in an EPG snapshot.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ProgramInput {
    /// Start time (epoch UTC seconds).
    pub start_utc: i64,
    /// Stop time (epoch UTC seconds); must be strictly greater than `start_utc`.
    pub stop_utc: i64,
    /// Program title (non-empty after trim).
    pub title: String,
    /// Optional subtitle.
    pub subtitle: Option<String>,
    /// Optional description (free text, never treated as a URL store).
    pub description: Option<String>,
    /// Optional category.
    pub category: Option<String>,
    /// Optional episode identifier (e.g. `S01E02`).
    pub episode: Option<String>,
    /// Optional rating.
    pub rating: Option<String>,
}

/// One EPG channel and its programs in an EPG snapshot.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EpgChannelInput {
    /// XMLTV channel id (`<channel id="...">`), unique inside a snapshot.
    pub epg_id: String,
    /// Optional display name.
    pub display_name: Option<String>,
    /// Optional icon URL (stored encrypted as `epg_channel.icon_url`).
    pub icon_url: Option<String>,
    /// Programs for this channel.
    pub programs: Vec<ProgramInput>,
}

/// Result of a successful EPG refresh.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EpgRefreshReport {
    /// `refresh_runs.id` of the completed run.
    pub run_id: i64,
    /// EPG channels present in the snapshot.
    pub epg_channels_seen: usize,
    /// New `epg_channels` rows.
    pub epg_channels_created: usize,
    /// Existing `epg_channels` rows refreshed in place.
    pub epg_channels_updated: usize,
    /// Programs present in the snapshot.
    pub programs_seen: usize,
    /// Programs written.
    pub programs_written: usize,
}

/// Result of automatic EPG link recalculation (`auto_tvg_id`).
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct EpgLinkReport {
    /// New automatic links created.
    pub links_created: usize,
    /// Existing automatic links retargeted.
    pub links_updated: usize,
    /// Automatic links removed because the channel has no candidate anymore.
    pub links_removed: usize,
    /// Automatic links left untouched.
    pub unchanged: usize,
    /// Manual links preserved without modification.
    pub manual_preserved: usize,
}

/// Refreshes a source's channels from a snapshot.
///
/// Steps: normalise candidates → check suspicious-snapshot guard → match → tombstone unmatched
/// active channels → update matched channels (aliases, envelopes, groups) → insert new channels
/// with reserved ids → update counters and source status → commit.
pub fn refresh_channels(
    conn: &Connection,
    crypto: &CryptoContext<'_>,
    source_id: i64,
    entries: &[SnapshotEntry],
    opts: &RefreshOptions,
) -> Result<RefreshReport, StorageError> {
    let source_exists: Option<i64> = conn
        .query_row("SELECT 1 FROM sources WHERE id = ?1", [source_id], |row| {
            row.get(0)
        })
        .optional()?;
    if source_exists.is_none() {
        return Err(StorageError::NotFound("source"));
    }
    let candidates = prepare_candidates(entries, &crypto.fingerprint_key)?;
    conn.execute(
        "INSERT INTO refresh_runs (source_id, trigger_kind, started_at_utc, outcome) VALUES (?1, ?2, ?3, NULL)",
        params![source_id, opts.trigger.as_str(), opts.now_utc],
    )?;
    let run_id = conn.last_insert_rowid();
    match refresh_channels_inner(conn, crypto, source_id, &candidates, opts, run_id) {
        Ok(report) => Ok(report),
        Err(err) => {
            let code = match &err {
                StorageError::SuspiciousSnapshot { .. } => "suspicious_snapshot",
                StorageError::Validation(_) => "invalid_snapshot",
                _ => "refresh_failed",
            };
            let _ = conn.execute(
                "UPDATE refresh_runs SET finished_at_utc = ?1, outcome = 'failed', error_code = ?2 WHERE id = ?3 AND outcome IS NULL",
                params![opts.now_utc, code, run_id],
            );
            let _ = conn.execute(
                "UPDATE sources SET last_attempt_at_utc = ?1, last_error_code = ?2, updated_at_utc = ?1 WHERE id = ?3",
                params![opts.now_utc, code, source_id],
            );
            Err(err)
        }
    }
}

fn refresh_channels_inner(
    conn: &Connection,
    crypto: &CryptoContext<'_>,
    source_id: i64,
    candidates: &[Candidate],
    opts: &RefreshOptions,
    run_id: i64,
) -> Result<RefreshReport, StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let now = opts.now_utc;
    let existing = load_existing_channels(&tx, source_id)?;
    let existing_by_id: HashMap<i64, &ExistingChannel> = existing
        .iter()
        .map(|channel| (channel.id, channel))
        .collect();
    let active_count = existing.iter().filter(|channel| !channel.removed).count();

    if active_count > 0 && !opts.allow_suspicious_snapshot && opts.suspicious_threshold_pct > 0 {
        let incoming_scaled = (candidates.len() as u64) * 100;
        let active_scaled = (active_count as u64) * u64::from(opts.suspicious_threshold_pct);
        if incoming_scaled < active_scaled {
            return Err(StorageError::SuspiciousSnapshot {
                incoming: candidates.len(),
                active: active_count,
                threshold_pct: opts.suspicious_threshold_pct,
            });
        }
    }

    let aliases = load_aliases(&tx, source_id)?;
    let outcome = match_channels(candidates, &existing, &aliases);
    let group_ids = ensure_groups(&tx, source_id, candidates, now)?;

    let mut created = 0usize;
    let mut updated = 0usize;
    let mut revived = 0usize;
    let mut removed = 0usize;

    // 1) Unmatched active channels become tombstones before any stream_key is reassigned,
    //    so they leave the partial unique index `channels_stream_key_uq`.
    for channel_id in &outcome.unmatched_active {
        tx.execute(
            "UPDATE channels SET removed_at_utc = ?1 WHERE id = ?2 AND removed_at_utc IS NULL",
            params![now, channel_id],
        )?;
        removed += 1;
    }

    // 2) Clear stream_key values that are about to change (handles swaps between channels).
    let mut keys_to_clear: Vec<i64> = Vec::new();
    for pair in &outcome.pairs {
        let candidate = &candidates[pair.candidate];
        let Some(old) = existing_by_id.get(&pair.channel_id) else {
            return Err(StorageError::Validation(
                "matched channel missing from snapshot state".to_string(),
            ));
        };
        if old.stream_key.is_some() && old.stream_key != candidate.stream_key {
            keys_to_clear.push(pair.channel_id);
        }
    }
    for channel_id in keys_to_clear {
        tx.execute(
            "UPDATE channels SET stream_key = NULL WHERE id = ?1",
            [channel_id],
        )?;
    }

    // 3) Update matched channels (active or revived) in candidate order.
    for pair in &outcome.pairs {
        let candidate = &candidates[pair.candidate];
        let Some(old) = existing_by_id.get(&pair.channel_id) else {
            return Err(StorageError::Validation(
                "matched channel missing from snapshot state".to_string(),
            ));
        };
        let channel_id = pair.channel_id;

        if old.tvg_id != candidate.tvg_id {
            if let Some(old_tvg_id) = &old.tvg_id {
                record_alias(
                    &tx,
                    channel_id,
                    AliasKind::TvgId,
                    old_tvg_id.as_bytes(),
                    now,
                )?;
            }
        }
        let old_name_group = name_group_value(&old.name_key, &old.group_key);
        let new_name_group = name_group_value(&candidate.name_key, &candidate.group_key);
        if old_name_group != new_name_group {
            record_alias(&tx, channel_id, AliasKind::NameGroup, &old_name_group, now)?;
        }
        if old.url_fingerprint != candidate.url_fingerprint {
            record_alias(&tx, channel_id, AliasKind::UrlFp, &old.url_fingerprint, now)?;
            update_secret(
                &tx,
                &crypto.envelope_key,
                old.stream_url_secret_id,
                Purpose::ChannelStreamUrl,
                channel_id,
                &candidate.stream_url,
                now,
            )?;
        }
        let logo_secret_id = reconcile_logo_secret(
            &tx,
            crypto,
            channel_id,
            old.logo_url_secret_id,
            candidate.logo_url.as_deref(),
            now,
        )?;
        let group_id = resolve_group_id(&group_ids, &candidate.group_key)?;
        tx.execute(
            "UPDATE channels SET name = ?1, name_key = ?2, group_id = ?3, group_key = ?4, tvg_id = ?5, stream_key = ?6, url_fingerprint = ?7, ordinal = ?8, logo_url_secret_id = ?9, last_seen_at_utc = ?10, last_seen_refresh_id = ?11, removed_at_utc = NULL WHERE id = ?12",
            params![
                &candidate.name,
                &candidate.name_key,
                group_id,
                &candidate.group_key,
                &candidate.tvg_id,
                &candidate.stream_key,
                candidate.url_fingerprint.as_slice(),
                candidate.ordinal as i64,
                logo_secret_id,
                now,
                run_id,
                channel_id
            ],
        )?;
        if old.removed {
            revived += 1;
        } else {
            updated += 1;
        }
    }

    // 4) Insert unmatched candidates as new rows with reserved ids from `meta`.
    let next_channel_id_text =
        read_meta(&tx, "next_channel_id")?.ok_or(StorageError::KeyStateMismatch {
            detail: "meta.next_channel_id is missing",
        })?;
    let mut next_channel_id =
        next_channel_id_text
            .parse::<i64>()
            .map_err(|_| StorageError::KeyStateMismatch {
                detail: "meta.next_channel_id is not an integer",
            })?;
    for candidate_index in &outcome.unmatched_candidates {
        let candidate = &candidates[*candidate_index];
        let channel_id = next_channel_id;
        next_channel_id = next_channel_id
            .checked_add(1)
            .ok_or(StorageError::KeyStateMismatch {
                detail: "channel id counter overflow",
            })?;
        let stream_secret_id = insert_secret(
            &tx,
            &crypto.envelope_key,
            Purpose::ChannelStreamUrl,
            channel_id,
            &candidate.stream_url,
            now,
        )?;
        let logo_secret_id = match candidate.logo_url.as_deref() {
            Some(url) => Some(insert_secret(
                &tx,
                &crypto.envelope_key,
                Purpose::ChannelLogoUrl,
                channel_id,
                url,
                now,
            )?),
            None => None,
        };
        let group_id = resolve_group_id(&group_ids, &candidate.group_key)?;
        tx.execute(
            "INSERT INTO channels (id, source_id, group_id, group_key, name, name_key, tvg_id, stream_key, url_fingerprint, ordinal, stream_url_secret_id, logo_url_secret_id, first_seen_at_utc, last_seen_at_utc, removed_at_utc, last_seen_refresh_id) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13, ?13, NULL, ?14)",
            params![
                channel_id,
                source_id,
                group_id,
                &candidate.group_key,
                &candidate.name,
                &candidate.name_key,
                &candidate.tvg_id,
                &candidate.stream_key,
                candidate.url_fingerprint.as_slice(),
                candidate.ordinal as i64,
                stream_secret_id,
                logo_secret_id,
                now,
                run_id
            ],
        )?;
        created += 1;
    }
    write_meta(&tx, "next_channel_id", &next_channel_id.to_string())?;

    // 5) Close the run and update source status.
    let seen = candidates.len() as i64;
    tx.execute(
        "UPDATE refresh_runs SET finished_at_utc = ?1, outcome = 'ok', error_code = NULL, channels_seen = ?2, channels_created = ?3, channels_updated = ?4, channels_revived = ?5, channels_removed = ?6 WHERE id = ?7",
        params![
            now,
            seen,
            created as i64,
            updated as i64,
            revived as i64,
            removed as i64,
            run_id
        ],
    )?;
    tx.execute(
        "UPDATE sources SET last_attempt_at_utc = ?1, last_ok_at_utc = ?1, last_error_code = NULL, updated_at_utc = ?1 WHERE id = ?2",
        params![now, source_id],
    )?;
    tx.commit()?;

    Ok(RefreshReport {
        run_id,
        channels_seen: candidates.len(),
        channels_created: created,
        channels_updated: updated,
        channels_revived: revived,
        channels_removed: removed,
    })
}

/// Refreshes an EPG source: upserts EPG channels (by `(epg_source_id, epg_id)`), upserts
/// icon envelopes and replaces all programs of the source in one transaction.
pub fn refresh_epg(
    conn: &Connection,
    crypto: &CryptoContext<'_>,
    epg_source_id: i64,
    inputs: &[EpgChannelInput],
    opts: &RefreshOptions,
) -> Result<EpgRefreshReport, StorageError> {
    let source_exists: Option<i64> = conn
        .query_row(
            "SELECT 1 FROM epg_sources WHERE id = ?1",
            [epg_source_id],
            |row| row.get(0),
        )
        .optional()?;
    if source_exists.is_none() {
        return Err(StorageError::NotFound("epg_source"));
    }
    validate_epg_input(inputs)?;
    conn.execute(
        "INSERT INTO refresh_runs (epg_source_id, trigger_kind, started_at_utc, outcome) VALUES (?1, ?2, ?3, NULL)",
        params![epg_source_id, opts.trigger.as_str(), opts.now_utc],
    )?;
    let run_id = conn.last_insert_rowid();
    match refresh_epg_inner(conn, crypto, epg_source_id, inputs, opts, run_id) {
        Ok(report) => Ok(report),
        Err(err) => {
            let code = match &err {
                StorageError::Validation(_) => "invalid_snapshot",
                _ => "refresh_failed",
            };
            let _ = conn.execute(
                "UPDATE refresh_runs SET finished_at_utc = ?1, outcome = 'failed', error_code = ?2 WHERE id = ?3 AND outcome IS NULL",
                params![opts.now_utc, code, run_id],
            );
            let _ = conn.execute(
                "UPDATE epg_sources SET last_attempt_at_utc = ?1, last_error_code = ?2, updated_at_utc = ?1 WHERE id = ?3",
                params![opts.now_utc, code, epg_source_id],
            );
            Err(err)
        }
    }
}

fn validate_epg_input(inputs: &[EpgChannelInput]) -> Result<(), StorageError> {
    let mut seen: HashSet<&str> = HashSet::new();
    for input in inputs {
        let epg_id = input.epg_id.trim();
        if epg_id.is_empty() {
            return Err(StorageError::Validation(
                "epg_id must not be empty".to_string(),
            ));
        }
        if !seen.insert(epg_id) {
            return Err(StorageError::Validation(
                "duplicate epg_id in EPG snapshot".to_string(),
            ));
        }
        for program in &input.programs {
            if program.title.trim().is_empty() {
                return Err(StorageError::Validation(
                    "program title must not be empty".to_string(),
                ));
            }
            if program.stop_utc <= program.start_utc {
                return Err(StorageError::Validation(
                    "program stop_utc must be greater than start_utc".to_string(),
                ));
            }
        }
    }
    Ok(())
}

fn refresh_epg_inner(
    conn: &Connection,
    crypto: &CryptoContext<'_>,
    epg_source_id: i64,
    inputs: &[EpgChannelInput],
    opts: &RefreshOptions,
    run_id: i64,
) -> Result<EpgRefreshReport, StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let now = opts.now_utc;

    let existing: HashMap<String, ExistingEpgChannel> = {
        let mut stmt = tx.prepare(
            "SELECT id, epg_id, display_name, icon_url_secret_id FROM epg_channels WHERE epg_source_id = ?1",
        )?;
        let rows = stmt.query_map([epg_source_id], |row| {
            Ok(ExistingEpgChannel {
                id: row.get(0)?,
                epg_id: row.get(1)?,
                display_name: row.get(2)?,
                icon_url_secret_id: row.get(3)?,
            })
        })?;
        let mut map = HashMap::new();
        for row in rows {
            let channel = row?;
            map.insert(channel.epg_id.clone(), channel);
        }
        map
    };

    let mut next_epg_channel_id: i64 = tx.query_row(
        "SELECT COALESCE(MAX(id), 0) + 1 FROM epg_channels",
        [],
        |row| row.get(0),
    )?;

    // Programs are replaced by EPG source in the same transaction.
    tx.execute(
        "DELETE FROM epg_programs WHERE epg_channel_id IN (SELECT id FROM epg_channels WHERE epg_source_id = ?1)",
        [epg_source_id],
    )?;

    let mut created = 0usize;
    let mut updated = 0usize;
    let mut programs_seen = 0usize;
    let mut programs_written = 0usize;

    let mut insert_program = tx.prepare(
        "INSERT INTO epg_programs (epg_channel_id, start_utc, stop_utc, title, subtitle, description, category, episode, rating) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)",
    )?;

    for input in inputs {
        let epg_id = input.epg_id.trim();
        let display_name = input
            .display_name
            .as_deref()
            .map(str::trim)
            .filter(|value| !value.is_empty());
        let display_name_key = display_name
            .map(crate::normalize::normalize_key)
            .filter(|value| !value.is_empty());
        let icon_url = input
            .icon_url
            .as_deref()
            .map(str::trim)
            .filter(|value| !value.is_empty());

        let channel_id = if let Some(old) = existing.get(epg_id) {
            let icon_secret_id =
                reconcile_icon_secret(&tx, crypto, old.id, old.icon_url_secret_id, icon_url, now)?;
            tx.execute(
                "UPDATE epg_channels SET display_name = ?1, display_name_key = ?2, icon_url_secret_id = ?3, last_seen_at_utc = ?4 WHERE id = ?5",
                params![display_name, display_name_key, icon_secret_id, now, old.id],
            )?;
            updated += 1;
            old.id
        } else {
            let id = next_epg_channel_id;
            next_epg_channel_id += 1;
            let icon_secret_id = match icon_url {
                Some(url) => Some(insert_secret(
                    &tx,
                    &crypto.envelope_key,
                    Purpose::EpgChannelIconUrl,
                    id,
                    url,
                    now,
                )?),
                None => None,
            };
            tx.execute(
                "INSERT INTO epg_channels (id, epg_source_id, epg_id, display_name, display_name_key, icon_url_secret_id, first_seen_at_utc, last_seen_at_utc) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?7)",
                params![
                    id,
                    epg_source_id,
                    epg_id,
                    display_name,
                    display_name_key,
                    icon_secret_id,
                    now
                ],
            )?;
            created += 1;
            id
        };

        for program in &input.programs {
            insert_program.execute(params![
                channel_id,
                program.start_utc,
                program.stop_utc,
                program.title.trim(),
                program.subtitle.as_deref().map(str::trim),
                program.description.as_deref(),
                program.category.as_deref(),
                program.episode.as_deref(),
                program.rating.as_deref()
            ])?;
            programs_seen += 1;
            programs_written += 1;
        }
    }
    drop(insert_program);

    tx.execute(
        "UPDATE refresh_runs SET finished_at_utc = ?1, outcome = 'ok', error_code = NULL, channels_seen = ?2, channels_created = ?3, channels_updated = ?4, programs_seen = ?5, programs_written = ?6 WHERE id = ?7",
        params![
            now,
            inputs.len() as i64,
            created as i64,
            updated as i64,
            programs_seen as i64,
            programs_written as i64,
            run_id
        ],
    )?;
    tx.execute(
        "UPDATE epg_sources SET last_attempt_at_utc = ?1, last_ok_at_utc = ?1, last_error_code = NULL, updated_at_utc = ?1 WHERE id = ?2",
        params![now, epg_source_id],
    )?;
    tx.commit()?;

    Ok(EpgRefreshReport {
        run_id,
        epg_channels_seen: inputs.len(),
        epg_channels_created: created,
        epg_channels_updated: updated,
        programs_seen,
        programs_written,
    })
}

/// Recomputes automatic EPG links (`auto_tvg_id`) for active channels of a source.
///
/// Candidate order: assigned EPG sources by `priority` ascending, then `epg_source_id`, then
/// `epg_channels.id`. Manual links (`match_kind = 'manual'`) are never modified or removed.
pub fn remap_epg_links(
    conn: &Connection,
    source_id: i64,
    now_utc: i64,
) -> Result<EpgLinkReport, StorageError> {
    let source_exists: Option<i64> = conn
        .query_row("SELECT 1 FROM sources WHERE id = ?1", [source_id], |row| {
            row.get(0)
        })
        .optional()?;
    if source_exists.is_none() {
        return Err(StorageError::NotFound("source"));
    }
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let mut report = EpgLinkReport::default();

    let current_links: HashMap<i64, (i64, String)> = {
        let mut stmt = tx.prepare(
            "SELECT l.channel_id, l.epg_channel_id, l.match_kind FROM channel_epg_links l JOIN channels c ON c.id = l.channel_id WHERE c.source_id = ?1",
        )?;
        let rows = stmt.query_map([source_id], |row| {
            Ok((
                row.get::<_, i64>(0)?,
                (row.get::<_, i64>(1)?, row.get::<_, String>(2)?),
            ))
        })?;
        let mut map = HashMap::new();
        for row in rows {
            let (channel_id, value) = row?;
            map.insert(channel_id, value);
        }
        map
    };

    let mut desired: HashMap<i64, i64> = HashMap::new();
    {
        let mut stmt = tx.prepare(
            "SELECT c.id, ec.id
             FROM channels c
             JOIN source_epg_sources ses ON ses.source_id = c.source_id
             JOIN epg_channels ec ON ec.epg_source_id = ses.epg_source_id AND ec.epg_id = c.tvg_id
             WHERE c.source_id = ?1 AND c.removed_at_utc IS NULL AND c.tvg_id IS NOT NULL
             ORDER BY c.id, ses.priority, ses.epg_source_id, ec.id",
        )?;
        let rows = stmt.query_map([source_id], |row| {
            Ok((row.get::<_, i64>(0)?, row.get::<_, i64>(1)?))
        })?;
        for row in rows {
            let (channel_id, epg_channel_id) = row?;
            desired.entry(channel_id).or_insert(epg_channel_id);
        }
    }

    let channels: Vec<(i64, Option<String>)> = {
        let mut stmt = tx.prepare(
            "SELECT id, tvg_id FROM channels WHERE source_id = ?1 AND removed_at_utc IS NULL ORDER BY id",
        )?;
        let rows = stmt.query_map([source_id], |row| {
            Ok((row.get::<_, i64>(0)?, row.get::<_, Option<String>>(1)?))
        })?;
        rows.collect::<Result<Vec<_>, _>>()?
    };

    for (channel_id, tvg_id) in &channels {
        let existing = current_links.get(channel_id);
        if let Some((_, kind)) = existing {
            if kind == "manual" {
                report.manual_preserved += 1;
                continue;
            }
        }
        let target = if tvg_id.is_some() {
            desired.get(channel_id).copied()
        } else {
            None
        };
        match (existing, target) {
            (Some((existing_epg_id, kind)), Some(target_id))
                if *existing_epg_id == target_id && kind == "auto_tvg_id" =>
            {
                report.unchanged += 1;
            }
            (Some(_), Some(target_id)) => {
                tx.execute(
                    "UPDATE channel_epg_links SET epg_channel_id = ?1, match_kind = 'auto_tvg_id', updated_at_utc = ?2 WHERE channel_id = ?3 AND match_kind <> 'manual'",
                    params![target_id, now_utc, channel_id],
                )?;
                report.links_updated += 1;
            }
            (Some(_), None) => {
                tx.execute(
                    "DELETE FROM channel_epg_links WHERE channel_id = ?1 AND match_kind <> 'manual'",
                    [channel_id],
                )?;
                report.links_removed += 1;
            }
            (None, Some(target_id)) => {
                tx.execute(
                    "INSERT INTO channel_epg_links (channel_id, epg_channel_id, match_kind, created_at_utc, updated_at_utc) VALUES (?1, ?2, 'auto_tvg_id', ?3, ?3)",
                    params![channel_id, target_id, now_utc],
                )?;
                report.links_created += 1;
            }
            (None, None) => {}
        }
    }
    tx.commit()?;
    Ok(report)
}

fn resolve_group_id(
    group_ids: &HashMap<String, i64>,
    group_key: &str,
) -> Result<Option<i64>, StorageError> {
    if group_key.is_empty() {
        Ok(None)
    } else {
        group_ids
            .get(group_key)
            .copied()
            .map(Some)
            .ok_or_else(|| StorageError::Validation("group not prepared for snapshot".to_string()))
    }
}

fn record_alias(
    conn: &Connection,
    channel_id: i64,
    kind: AliasKind,
    value: &[u8],
    now_utc: i64,
) -> Result<(), StorageError> {
    conn.execute(
        "INSERT INTO channel_aliases (channel_id, kind, value, first_seen_at_utc, last_seen_at_utc) VALUES (?1, ?2, ?3, ?4, ?4) ON CONFLICT(channel_id, kind, value) DO UPDATE SET last_seen_at_utc = excluded.last_seen_at_utc",
        params![channel_id, kind.as_str(), value, now_utc],
    )?;
    Ok(())
}

fn reconcile_logo_secret(
    tx: &Transaction<'_>,
    crypto: &CryptoContext<'_>,
    channel_id: i64,
    old_secret_id: Option<i64>,
    new_url: Option<&str>,
    now_utc: i64,
) -> Result<Option<i64>, StorageError> {
    match (old_secret_id, new_url) {
        (None, None) => Ok(None),
        (None, Some(url)) => Ok(Some(insert_secret(
            tx,
            &crypto.envelope_key,
            Purpose::ChannelLogoUrl,
            channel_id,
            url,
            now_utc,
        )?)),
        (Some(secret_id), None) => {
            // Unlink before deleting the envelope (FK RESTRICT).
            tx.execute(
                "UPDATE channels SET logo_url_secret_id = NULL WHERE id = ?1",
                [channel_id],
            )?;
            delete_secret(tx, secret_id)?;
            Ok(None)
        }
        (Some(secret_id), Some(url)) => {
            let aad = Aad::new(Purpose::ChannelLogoUrl, channel_id);
            let old_url = open_secret(tx, crypto.host, secret_id, &aad)?;
            if old_url == url {
                Ok(Some(secret_id))
            } else {
                update_secret(
                    tx,
                    &crypto.envelope_key,
                    secret_id,
                    Purpose::ChannelLogoUrl,
                    channel_id,
                    url,
                    now_utc,
                )?;
                Ok(Some(secret_id))
            }
        }
    }
}

fn reconcile_icon_secret(
    tx: &Transaction<'_>,
    crypto: &CryptoContext<'_>,
    epg_channel_id: i64,
    old_secret_id: Option<i64>,
    new_url: Option<&str>,
    now_utc: i64,
) -> Result<Option<i64>, StorageError> {
    match (old_secret_id, new_url) {
        (None, None) => Ok(None),
        (None, Some(url)) => Ok(Some(insert_secret(
            tx,
            &crypto.envelope_key,
            Purpose::EpgChannelIconUrl,
            epg_channel_id,
            url,
            now_utc,
        )?)),
        (Some(secret_id), None) => {
            tx.execute(
                "UPDATE epg_channels SET icon_url_secret_id = NULL WHERE id = ?1",
                [epg_channel_id],
            )?;
            delete_secret(tx, secret_id)?;
            Ok(None)
        }
        (Some(secret_id), Some(url)) => {
            let aad = Aad::new(Purpose::EpgChannelIconUrl, epg_channel_id);
            let old_url = open_secret(tx, crypto.host, secret_id, &aad)?;
            if old_url == url {
                Ok(Some(secret_id))
            } else {
                update_secret(
                    tx,
                    &crypto.envelope_key,
                    secret_id,
                    Purpose::EpgChannelIconUrl,
                    epg_channel_id,
                    url,
                    now_utc,
                )?;
                Ok(Some(secret_id))
            }
        }
    }
}

fn ensure_groups(
    tx: &Transaction<'_>,
    source_id: i64,
    candidates: &[Candidate],
    now_utc: i64,
) -> Result<HashMap<String, i64>, StorageError> {
    let mut existing: HashMap<String, i64> = {
        let mut stmt = tx.prepare("SELECT id, name_key FROM groups WHERE source_id = ?1")?;
        let rows = stmt.query_map([source_id], |row| {
            Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?))
        })?;
        let mut map = HashMap::new();
        for row in rows {
            let (id, name_key) = row?;
            map.insert(name_key, id);
        }
        map
    };
    let mut next_sort_order: i64 = tx.query_row(
        "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM groups WHERE source_id = ?1",
        [source_id],
        |row| row.get(0),
    )?;
    let mut resolved: HashMap<String, i64> = HashMap::new();
    for candidate in candidates {
        if candidate.group_key.is_empty() || resolved.contains_key(&candidate.group_key) {
            continue;
        }
        let is_new = !existing.contains_key(&candidate.group_key);
        let sort_order = if is_new {
            let value = next_sort_order;
            next_sort_order += 1;
            value
        } else {
            0
        };
        let group_id: i64 = tx.query_row(
            "INSERT INTO groups (source_id, name, name_key, sort_order, first_seen_at_utc, last_seen_at_utc) VALUES (?1, ?2, ?3, ?4, ?5, ?5) ON CONFLICT(source_id, name_key) DO UPDATE SET name = excluded.name, last_seen_at_utc = excluded.last_seen_at_utc RETURNING id",
            params![source_id, candidate.group.as_str(), &candidate.group_key, sort_order, now_utc],
            |row| row.get(0),
        )?;
        existing.insert(candidate.group_key.clone(), group_id);
        resolved.insert(candidate.group_key.clone(), group_id);
    }
    Ok(resolved)
}

fn load_existing_channels(
    conn: &Connection,
    source_id: i64,
) -> Result<Vec<ExistingChannel>, StorageError> {
    let mut stmt = conn.prepare(
        "SELECT id, name_key, group_key, tvg_id, stream_key, url_fingerprint, ordinal, (removed_at_utc IS NOT NULL), stream_url_secret_id, logo_url_secret_id FROM channels WHERE source_id = ?1 ORDER BY id",
    )?;
    let rows = stmt.query_map([source_id], |row| {
        let fingerprint: Vec<u8> = row.get(5)?;
        Ok((
            ExistingChannel {
                id: row.get(0)?,
                name_key: row.get(1)?,
                group_key: row.get(2)?,
                tvg_id: row.get(3)?,
                stream_key: row.get(4)?,
                url_fingerprint: [0u8; 32],
                ordinal: row.get(6)?,
                removed: row.get(7)?,
                stream_url_secret_id: row.get(8)?,
                logo_url_secret_id: row.get(9)?,
            },
            fingerprint,
        ))
    })?;
    let mut channels = Vec::new();
    for row in rows {
        let (mut channel, fingerprint) = row?;
        let array: [u8; 32] = fingerprint.as_slice().try_into().map_err(|_| {
            StorageError::Validation("url_fingerprint blob is not 32 bytes".to_string())
        })?;
        channel.url_fingerprint = array;
        channels.push(channel);
    }
    Ok(channels)
}

fn load_aliases(conn: &Connection, source_id: i64) -> Result<Vec<ChannelAlias>, StorageError> {
    let mut stmt = conn.prepare(
        "SELECT a.channel_id, a.kind, a.value FROM channel_aliases a JOIN channels c ON c.id = a.channel_id WHERE c.source_id = ?1",
    )?;
    let rows = stmt.query_map([source_id], |row| {
        Ok((
            row.get::<_, i64>(0)?,
            row.get::<_, String>(1)?,
            row.get::<_, Vec<u8>>(2)?,
        ))
    })?;
    let mut aliases = Vec::new();
    for row in rows {
        let (channel_id, kind, value) = row?;
        let kind = AliasKind::parse(&kind)
            .ok_or_else(|| StorageError::Validation("unknown channel alias kind".to_string()))?;
        aliases.push(ChannelAlias {
            channel_id,
            kind,
            value,
        });
    }
    Ok(aliases)
}

#[derive(Debug, Clone)]
struct ExistingEpgChannel {
    id: i64,
    epg_id: String,
    #[allow(dead_code)]
    display_name: Option<String>,
    icon_url_secret_id: Option<i64>,
}
