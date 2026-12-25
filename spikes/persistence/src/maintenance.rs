//! Maintenance: tombstone retention, expired program purge and envelope GC hooks.

use std::collections::BTreeSet;

use rusqlite::{Connection, Transaction, TransactionBehavior, params};

use crate::error::StorageError;
use crate::queries::{PURGE_EXPIRED_PROGRAMS, PURGE_TOMBSTONE_CANDIDATES};
use crate::secrets::delete_secret;

/// Default tombstone retention: 90 days since `last_seen_at_utc` (DAT-04 / §4.5).
pub const DEFAULT_TOMBSTONE_RETENTION_DAYS: u32 = 90;
/// Default expired-program retention: 24 hours past `stop_utc` (proposal §7.1).
pub const DEFAULT_PROGRAM_RETENTION_HOURS: u32 = 24;

/// Retention parameters for [`run_maintenance`].
#[derive(Debug, Clone, Copy)]
pub struct RetentionPolicy {
    /// Purge tombstones without favorite/history when `now - last_seen >= N days`.
    pub tombstone_retention_days: u32,
    /// Purge programs whose `stop_utc < now - N hours`.
    pub program_retention_hours: u32,
}

impl Default for RetentionPolicy {
    fn default() -> Self {
        Self {
            tombstone_retention_days: DEFAULT_TOMBSTONE_RETENTION_DAYS,
            program_retention_hours: DEFAULT_PROGRAM_RETENTION_HOURS,
        }
    }
}

/// Result of one maintenance pass.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct MaintenanceReport {
    /// Tombstone channels deleted (without favorite/history and past retention).
    pub tombstones_purged: usize,
    /// Envelopes removed with those channels.
    pub envelopes_deleted: usize,
    /// Expired EPG programs deleted.
    pub programs_purged: usize,
}

/// Runs one maintenance pass in a single transaction.
///
/// Tombstone rule (DAT-04): only channels with `removed_at_utc IS NOT NULL`,
/// `last_seen_at_utc <= now - tombstone_retention_days`, and **no** favorite or history row
/// are purged; their stream/logo envelopes are removed after the channel row. Program rule:
/// `stop_utc < now - program_retention_hours` (uses `epg_programs_by_stop`).
pub fn run_maintenance(
    conn: &Connection,
    now_utc: i64,
    policy: &RetentionPolicy,
) -> Result<MaintenanceReport, StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let tombstone_cutoff = now_utc
        .checked_sub(i64::from(policy.tombstone_retention_days) * 86_400)
        .ok_or_else(|| {
            StorageError::Validation("tombstone retention cutoff overflow".to_string())
        })?;
    let program_cutoff = now_utc
        .checked_sub(i64::from(policy.program_retention_hours) * 3_600)
        .ok_or_else(|| StorageError::Validation("program retention cutoff overflow".to_string()))?;

    let candidates: Vec<(i64, i64, Option<i64>)> = {
        let mut stmt = tx.prepare(PURGE_TOMBSTONE_CANDIDATES)?;
        let rows = stmt.query_map([tombstone_cutoff], |row| {
            Ok((
                row.get::<_, i64>(0)?,
                row.get::<_, i64>(1)?,
                row.get::<_, Option<i64>>(2)?,
            ))
        })?;
        rows.collect::<Result<Vec<_>, _>>()?
    };
    let mut report = MaintenanceReport::default();
    for (channel_id, stream_secret_id, logo_secret_id) in candidates {
        let deleted = tx.execute("DELETE FROM channels WHERE id = ?1", [channel_id])?;
        if deleted == 0 {
            continue;
        }
        report.tombstones_purged += 1;
        let mut envelope_ids: BTreeSet<i64> = BTreeSet::new();
        envelope_ids.insert(stream_secret_id);
        if let Some(logo_secret_id) = logo_secret_id {
            envelope_ids.insert(logo_secret_id);
        }
        for envelope_id in envelope_ids {
            report.envelopes_deleted += delete_secret(&tx, envelope_id)?;
        }
    }

    report.programs_purged = tx.execute(PURGE_EXPIRED_PROGRAMS, params![program_cutoff])?;
    tx.commit()?;
    Ok(report)
}
