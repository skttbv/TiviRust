//! Deterministic, layered channel identity matching (`identity.version = 1`).
//!
//! Pure logic: no database access. Given the existing channels of one source (active and
//! tombstones), their historical aliases and the normalised candidates of a new snapshot,
//! it returns stable pairs, unmatched candidates (to be inserted as new rows) and unmatched
//! active channels (to be tombstoned).
//!
//! Rules follow `docs/spikes/persistence.md` §4.2–4.4:
//! - each level pairs only *mutually unique* keys (exactly one candidate and one channel);
//! - levels 1–7 + alias level 8 + exact-tuple occurrence level 9 run against active channels;
//! - tombstones are only revived in a second phase with strong signals: levels 1, 2, 4, 7 and
//!   `tvg_id` / `url_fp` aliases (never by name+group or occurrence);
//! - level 9 pairs `min(candidates, channels)` by ordinal within an identical tuple, so
//!   2→3 duplicates keep the two existing ids and leave the third as a new row, and 3→2
//!   leaves the extra old row as tombstone (§4.3 case 4);
//! - no fuzzy scoring and no merging of existing rows.

use std::collections::{BTreeSet, HashMap, HashSet};

use crate::crypto::FingerprintKey;
use crate::error::StorageError;
use crate::normalize::{
    name_group_value, normalize_group, normalize_key, normalize_stream_key, normalize_tvg_id,
};

/// Version of the identity rules stored in `meta('identity.version')`.
pub const IDENTITY_VERSION: i64 = 1;

/// Raw channel entry produced by an adapter (M3U/Xtream) before normalisation.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SnapshotEntry {
    /// Visible channel name (non-empty after trim).
    pub name: String,
    /// Visible group name, if any.
    pub group: Option<String>,
    /// EPG identifier, exact after trim; empty means `None`.
    pub tvg_id: Option<String>,
    /// Xtream `stream_id`; `None` for M3U v1.
    pub stream_key: Option<String>,
    /// Exact stream URL (stored encrypted, never logged).
    pub stream_url: String,
    /// Logo URL, if any (stored encrypted).
    pub logo_url: Option<String>,
}

impl SnapshotEntry {
    /// Convenience constructor for tests and fixtures.
    pub fn new(
        name: &str,
        group: Option<&str>,
        tvg_id: Option<&str>,
        stream_key: Option<&str>,
        stream_url: &str,
        logo_url: Option<&str>,
    ) -> Self {
        Self {
            name: name.to_string(),
            group: group.map(str::to_string),
            tvg_id: tvg_id.map(str::to_string),
            stream_key: stream_key.map(str::to_string),
            stream_url: stream_url.to_string(),
            logo_url: logo_url.map(str::to_string),
        }
    }
}

/// Normalised snapshot candidate ready for matching and persistence.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Candidate {
    /// 0-based position in the snapshot; only used to break ties among indistinguishable
    /// duplicates (level 9) and to update `channels.ordinal`.
    pub ordinal: usize,
    /// Trimmed display name.
    pub name: String,
    /// `name_key` (NFKC, lowercased, collapsed).
    pub name_key: String,
    /// Trimmed group display name (`""` when the channel has no group).
    pub group: String,
    /// `group_key` (`""` when the channel has no group).
    pub group_key: String,
    /// Exact trimmed `tvg_id`.
    pub tvg_id: Option<String>,
    /// Xtream `stream_key`; duplicate keys inside one snapshot are nulled after the first
    /// occurrence (first by ordinal keeps the key).
    pub stream_key: Option<String>,
    /// HMAC-SHA-256 of the exact trimmed stream URL.
    pub url_fingerprint: [u8; 32],
    /// Trimmed plaintext stream URL (sealed before touching the database).
    pub stream_url: String,
    /// Trimmed plaintext logo URL, if any.
    pub logo_url: Option<String>,
}

/// Normalises raw entries into candidates: keys, trimmed identifiers, URL fingerprints and
/// duplicate `stream_key` handling. Rejects empty names/URLs with typed validation errors.
pub fn prepare_candidates(
    entries: &[SnapshotEntry],
    fingerprint_key: &FingerprintKey,
) -> Result<Vec<Candidate>, StorageError> {
    let mut candidates = Vec::with_capacity(entries.len());
    let mut seen_stream_keys: HashSet<String> = HashSet::new();
    for (ordinal, entry) in entries.iter().enumerate() {
        let name = entry.name.trim();
        if name.is_empty() {
            return Err(StorageError::Validation(
                "channel name must not be empty".to_string(),
            ));
        }
        let name_key = normalize_key(name);
        if name_key.is_empty() {
            return Err(StorageError::Validation(
                "channel name_key must not be empty".to_string(),
            ));
        }
        let group = normalize_group(entry.group.as_deref());
        let group_key = group.as_deref().map(normalize_key).unwrap_or_default();
        let tvg_id = normalize_tvg_id(entry.tvg_id.as_deref());
        let mut stream_key = normalize_stream_key(entry.stream_key.as_deref());
        if let Some(key) = &stream_key {
            if !seen_stream_keys.insert(key.clone()) {
                // Repeated stream_id among active entries: first occurrence keeps it.
                stream_key = None;
            }
        }
        let stream_url = entry.stream_url.trim();
        if stream_url.is_empty() {
            return Err(StorageError::Validation(
                "channel stream URL must not be empty".to_string(),
            ));
        }
        let logo_url = entry
            .logo_url
            .as_deref()
            .map(str::trim)
            .filter(|value| !value.is_empty())
            .map(str::to_string);
        let url_fingerprint = fingerprint_key.fingerprint(stream_url)?;
        candidates.push(Candidate {
            ordinal,
            name: name.to_string(),
            name_key,
            group: group.unwrap_or_default(),
            group_key,
            tvg_id,
            stream_key,
            url_fingerprint,
            stream_url: stream_url.to_string(),
            logo_url,
        });
    }
    Ok(candidates)
}

/// Kinds of historical channel alias stored in `channel_aliases`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum AliasKind {
    /// Previous `tvg_id` (UTF-8 bytes).
    TvgId,
    /// Previous `name_key || 0x1F || group_key` value.
    NameGroup,
    /// Previous 32-byte `url_fingerprint`.
    UrlFp,
}

impl AliasKind {
    /// Database identifier.
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::TvgId => "tvg_id",
            Self::NameGroup => "name_group",
            Self::UrlFp => "url_fp",
        }
    }

    /// Parses a database identifier.
    pub fn parse(value: &str) -> Option<Self> {
        match value {
            "tvg_id" => Some(Self::TvgId),
            "name_group" => Some(Self::NameGroup),
            "url_fp" => Some(Self::UrlFp),
            _ => None,
        }
    }
}

/// One historical signal value for a channel.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ChannelAlias {
    /// Owning channel id.
    pub channel_id: i64,
    /// Alias kind.
    pub kind: AliasKind,
    /// Raw alias value bytes.
    pub value: Vec<u8>,
}

/// Existing channel row loaded from the database for matching.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ExistingChannel {
    /// Stable channel id.
    pub id: i64,
    /// Current `name_key`.
    pub name_key: String,
    /// Current `group_key`.
    pub group_key: String,
    /// Current `tvg_id`.
    pub tvg_id: Option<String>,
    /// Current `stream_key`.
    pub stream_key: Option<String>,
    /// Current URL fingerprint.
    pub url_fingerprint: [u8; 32],
    /// Current ordinal.
    pub ordinal: i64,
    /// `true` when `removed_at_utc IS NOT NULL` (tombstone).
    pub removed: bool,
    /// Envelope id of the encrypted stream URL.
    pub stream_url_secret_id: i64,
    /// Envelope id of the encrypted logo URL, if any.
    pub logo_url_secret_id: Option<i64>,
}

/// A matched candidate ↔ existing channel pair.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MatchPair {
    /// Candidate index.
    pub candidate: usize,
    /// Existing channel id (stable).
    pub channel_id: i64,
    /// Matching level 1–9 that produced the pair.
    pub level: u8,
    /// `true` when the channel was a tombstone being revived (phase B).
    pub revived: bool,
}

/// Output of [`match_channels`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MatchResult {
    /// Pairs sorted by candidate index.
    pub pairs: Vec<MatchPair>,
    /// Candidate indexes without a match (become new rows).
    pub unmatched_candidates: Vec<usize>,
    /// Previously active channel ids without a match (become tombstones), ordered by
    /// `(ordinal, id)`.
    pub unmatched_active: Vec<i64>,
}

impl MatchResult {
    /// Returns the pair for a candidate index, if any.
    pub fn pair_for_candidate(&self, candidate: usize) -> Option<&MatchPair> {
        self.pairs.iter().find(|pair| pair.candidate == candidate)
    }
}

/// Runs the two-phase, layered matching algorithm described in the module docs.
pub fn match_channels(
    candidates: &[Candidate],
    channels: &[ExistingChannel],
    aliases: &[ChannelAlias],
) -> MatchResult {
    let channels_by_id: HashMap<i64, &ExistingChannel> = channels
        .iter()
        .map(|channel| (channel.id, channel))
        .collect();
    let mut alias_map: HashMap<(i64, AliasKind), Vec<Vec<u8>>> = HashMap::new();
    for alias in aliases {
        alias_map
            .entry((alias.channel_id, alias.kind))
            .or_default()
            .push(alias.value.clone());
    }

    let mut candidate_pool: BTreeSet<usize> = (0..candidates.len()).collect();
    let mut active_pool: BTreeSet<i64> = channels
        .iter()
        .filter(|channel| !channel.removed)
        .map(|channel| channel.id)
        .collect();
    let mut pairs: Vec<MatchPair> = Vec::new();

    // ---- Phase A: active channels, levels 1..9 ----
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        1,
        false,
        |candidate| candidate.stream_key.clone(),
        |channel| channel.stream_key.clone(),
    );
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        2,
        false,
        |candidate| candidate.tvg_id.clone(),
        |channel| channel.tvg_id.clone(),
    );
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        3,
        false,
        |candidate| {
            candidate
                .tvg_id
                .as_ref()
                .map(|tvg| (tvg.clone(), candidate.name_key.clone()))
        },
        |channel| {
            channel
                .tvg_id
                .as_ref()
                .map(|tvg| (tvg.clone(), channel.name_key.clone()))
        },
    );
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        4,
        false,
        |candidate| {
            candidate
                .tvg_id
                .as_ref()
                .map(|tvg| (tvg.clone(), candidate.url_fingerprint))
        },
        |channel| {
            channel
                .tvg_id
                .as_ref()
                .map(|tvg| (tvg.clone(), channel.url_fingerprint))
        },
    );
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        5,
        false,
        |candidate| Some((candidate.name_key.clone(), candidate.group_key.clone())),
        |channel| Some((channel.name_key.clone(), channel.group_key.clone())),
    );
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        6,
        false,
        |candidate| Some((candidate.name_key.clone(), candidate.url_fingerprint)),
        |channel| Some((channel.name_key.clone(), channel.url_fingerprint)),
    );
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        7,
        false,
        |candidate| Some(candidate.url_fingerprint),
        |channel| Some(channel.url_fingerprint),
    );
    // Level 8: historical aliases, in the documented sub-order.
    apply_alias_level(
        candidates,
        &alias_map,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        AliasKind::TvgId,
        8,
        false,
    );
    apply_alias_level(
        candidates,
        &alias_map,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        AliasKind::NameGroup,
        8,
        false,
    );
    apply_alias_level(
        candidates,
        &alias_map,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
        AliasKind::UrlFp,
        8,
        false,
    );
    // Level 9: identical tuples, occurrence by ordinal within the class.
    apply_occurrence_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut active_pool,
        &mut pairs,
    );

    // ---- Phase B: tombstones, only strong signals (1, 2, 4, 7 + tvg_id/url_fp aliases) ----
    let mut tombstone_pool: BTreeSet<i64> = channels
        .iter()
        .filter(|channel| channel.removed)
        .map(|channel| channel.id)
        .collect();
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut tombstone_pool,
        &mut pairs,
        1,
        true,
        |candidate| candidate.stream_key.clone(),
        |channel| channel.stream_key.clone(),
    );
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut tombstone_pool,
        &mut pairs,
        2,
        true,
        |candidate| candidate.tvg_id.clone(),
        |channel| channel.tvg_id.clone(),
    );
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut tombstone_pool,
        &mut pairs,
        4,
        true,
        |candidate| {
            candidate
                .tvg_id
                .as_ref()
                .map(|tvg| (tvg.clone(), candidate.url_fingerprint))
        },
        |channel| {
            channel
                .tvg_id
                .as_ref()
                .map(|tvg| (tvg.clone(), channel.url_fingerprint))
        },
    );
    apply_keyed_level(
        candidates,
        &channels_by_id,
        &mut candidate_pool,
        &mut tombstone_pool,
        &mut pairs,
        7,
        true,
        |candidate| Some(candidate.url_fingerprint),
        |channel| Some(channel.url_fingerprint),
    );
    apply_alias_level(
        candidates,
        &alias_map,
        &mut candidate_pool,
        &mut tombstone_pool,
        &mut pairs,
        AliasKind::TvgId,
        8,
        true,
    );
    apply_alias_level(
        candidates,
        &alias_map,
        &mut candidate_pool,
        &mut tombstone_pool,
        &mut pairs,
        AliasKind::UrlFp,
        8,
        true,
    );

    pairs.sort_by_key(|pair| pair.candidate);
    let mut unmatched_active: Vec<i64> = active_pool.into_iter().collect();
    unmatched_active.sort_by_key(|id| {
        (
            channels_by_id
                .get(id)
                .map(|channel| channel.ordinal)
                .unwrap_or(i64::MAX),
            *id,
        )
    });
    MatchResult {
        pairs,
        unmatched_candidates: candidate_pool.into_iter().collect(),
        unmatched_active,
    }
}

#[allow(clippy::too_many_arguments)]
fn apply_keyed_level<K, CandidateKey, ChannelKey>(
    candidates: &[Candidate],
    channels_by_id: &HashMap<i64, &ExistingChannel>,
    candidate_pool: &mut BTreeSet<usize>,
    channel_pool: &mut BTreeSet<i64>,
    pairs: &mut Vec<MatchPair>,
    level: u8,
    revived: bool,
    candidate_key: CandidateKey,
    channel_key: ChannelKey,
) where
    K: Eq + std::hash::Hash,
    CandidateKey: Fn(&Candidate) -> Option<K>,
    ChannelKey: Fn(&ExistingChannel) -> Option<K>,
{
    let mut candidates_by_key: HashMap<K, Vec<usize>> = HashMap::new();
    for &candidate_index in candidate_pool.iter() {
        if let Some(key) = candidate_key(&candidates[candidate_index]) {
            candidates_by_key
                .entry(key)
                .or_default()
                .push(candidate_index);
        }
    }
    let mut channels_by_key: HashMap<K, Vec<i64>> = HashMap::new();
    for &channel_id in channel_pool.iter() {
        if let Some(channel) = channels_by_id.get(&channel_id) {
            if let Some(key) = channel_key(channel) {
                channels_by_key.entry(key).or_default().push(channel_id);
            }
        }
    }
    let mut matched: Vec<(usize, i64)> = Vec::new();
    for (key, candidate_ids) in &candidates_by_key {
        if candidate_ids.len() != 1 {
            continue;
        }
        if let Some(channel_ids) = channels_by_key.get(key) {
            if channel_ids.len() == 1 {
                matched.push((candidate_ids[0], channel_ids[0]));
            }
        }
    }
    matched.sort_unstable();
    for (candidate_index, channel_id) in matched {
        candidate_pool.remove(&candidate_index);
        channel_pool.remove(&channel_id);
        pairs.push(MatchPair {
            candidate: candidate_index,
            channel_id,
            level,
            revived,
        });
    }
}

#[allow(clippy::too_many_arguments)]
fn apply_alias_level(
    candidates: &[Candidate],
    aliases: &HashMap<(i64, AliasKind), Vec<Vec<u8>>>,
    candidate_pool: &mut BTreeSet<usize>,
    channel_pool: &mut BTreeSet<i64>,
    pairs: &mut Vec<MatchPair>,
    kind: AliasKind,
    level: u8,
    revived: bool,
) {
    let candidate_value = |candidate: &Candidate| -> Option<Vec<u8>> {
        match kind {
            AliasKind::TvgId => candidate.tvg_id.as_ref().map(|tvg| tvg.as_bytes().to_vec()),
            AliasKind::NameGroup => {
                Some(name_group_value(&candidate.name_key, &candidate.group_key))
            }
            AliasKind::UrlFp => Some(candidate.url_fingerprint.to_vec()),
        }
    };

    let mut candidates_by_value: HashMap<Vec<u8>, Vec<usize>> = HashMap::new();
    for &candidate_index in candidate_pool.iter() {
        if let Some(value) = candidate_value(&candidates[candidate_index]) {
            candidates_by_value
                .entry(value)
                .or_default()
                .push(candidate_index);
        }
    }
    let mut channels_by_value: HashMap<Vec<u8>, Vec<i64>> = HashMap::new();
    for &channel_id in channel_pool.iter() {
        if let Some(values) = aliases.get(&(channel_id, kind)) {
            for value in values {
                channels_by_value
                    .entry(value.clone())
                    .or_default()
                    .push(channel_id);
            }
        }
    }

    // Mutual uniqueness: value must point to exactly one candidate and one channel, and a
    // channel may only be paired through a single alias value in this sub-level.
    let mut pairs_per_channel: HashMap<i64, Vec<(usize, i64)>> = HashMap::new();
    for (value, candidate_ids) in &candidates_by_value {
        if candidate_ids.len() != 1 {
            continue;
        }
        if let Some(channel_ids) = channels_by_value.get(value) {
            if channel_ids.len() == 1 {
                pairs_per_channel
                    .entry(channel_ids[0])
                    .or_default()
                    .push((candidate_ids[0], channel_ids[0]));
            }
        }
    }
    let mut matched: Vec<(usize, i64)> = pairs_per_channel
        .into_values()
        .filter(|candidates_for_channel| candidates_for_channel.len() == 1)
        .map(|mut candidates_for_channel| candidates_for_channel.remove(0))
        .collect();
    matched.sort_unstable();
    for (candidate_index, channel_id) in matched {
        candidate_pool.remove(&candidate_index);
        channel_pool.remove(&channel_id);
        pairs.push(MatchPair {
            candidate: candidate_index,
            channel_id,
            level,
            revived,
        });
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
struct OccurrenceKey {
    stream_key: Option<String>,
    tvg_id: Option<String>,
    name_key: String,
    group_key: String,
    url_fingerprint: [u8; 32],
}

fn occurrence_key(candidate: &Candidate) -> OccurrenceKey {
    OccurrenceKey {
        stream_key: candidate.stream_key.clone(),
        tvg_id: candidate.tvg_id.clone(),
        name_key: candidate.name_key.clone(),
        group_key: candidate.group_key.clone(),
        url_fingerprint: candidate.url_fingerprint,
    }
}

fn existing_occurrence_key(channel: &ExistingChannel) -> OccurrenceKey {
    OccurrenceKey {
        stream_key: channel.stream_key.clone(),
        tvg_id: channel.tvg_id.clone(),
        name_key: channel.name_key.clone(),
        group_key: channel.group_key.clone(),
        url_fingerprint: channel.url_fingerprint,
    }
}

fn apply_occurrence_level(
    candidates: &[Candidate],
    channels_by_id: &HashMap<i64, &ExistingChannel>,
    candidate_pool: &mut BTreeSet<usize>,
    channel_pool: &mut BTreeSet<i64>,
    pairs: &mut Vec<MatchPair>,
) {
    let mut candidates_by_key: HashMap<OccurrenceKey, Vec<usize>> = HashMap::new();
    for &candidate_index in candidate_pool.iter() {
        candidates_by_key
            .entry(occurrence_key(&candidates[candidate_index]))
            .or_default()
            .push(candidate_index);
    }
    let mut channels_by_key: HashMap<OccurrenceKey, Vec<i64>> = HashMap::new();
    for &channel_id in channel_pool.iter() {
        if let Some(channel) = channels_by_id.get(&channel_id) {
            channels_by_key
                .entry(existing_occurrence_key(channel))
                .or_default()
                .push(channel_id);
        }
    }

    let mut matched: Vec<(usize, i64)> = Vec::new();
    for (key, mut candidate_ids) in candidates_by_key {
        let Some(mut channel_ids) = channels_by_key.remove(&key) else {
            continue;
        };
        candidate_ids.sort_by_key(|&index| (candidates[index].ordinal, index));
        channel_ids.sort_by_key(|&channel_id| {
            let ordinal = channels_by_id
                .get(&channel_id)
                .map(|channel| channel.ordinal)
                .unwrap_or(i64::MAX);
            (ordinal, channel_id)
        });
        // Indistinguishable duplicates: pair the k-th candidate with the k-th channel for
        // k < min(counts). §4.3 case 4 (2→3 keeps both ids, 3rd is new; 3→2 leaves a tombstone).
        let pair_count = candidate_ids.len().min(channel_ids.len());
        for index in 0..pair_count {
            matched.push((candidate_ids[index], channel_ids[index]));
        }
    }
    matched.sort_unstable();
    for (candidate_index, channel_id) in matched {
        candidate_pool.remove(&candidate_index);
        channel_pool.remove(&channel_id);
        pairs.push(MatchPair {
            candidate: candidate_index,
            channel_id,
            level: 9,
            revived: false,
        });
    }
}
