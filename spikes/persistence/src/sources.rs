//! Source repositories: create and delete M3U/Xtream and EPG sources with their envelopes.

use std::collections::BTreeSet;

use rusqlite::{Connection, OptionalExtension, Transaction, TransactionBehavior, params};

use crate::crypto::Purpose;
use crate::error::StorageError;
use crate::secrets::{CryptoContext, delete_secret, insert_secret, read_meta, write_meta};

/// Input required to create a source.
#[derive(Debug, Clone, Copy)]
pub enum SourceInput<'a> {
    /// M3U playlist URL (no username/password columns).
    M3u {
        /// Visible source name.
        name: &'a str,
        /// Playlist URL (may contain credentials; sealed as `source.url`).
        url: &'a str,
    },
    /// Xtream account: URL, username and password are all sealed.
    Xtream {
        /// Visible source name.
        name: &'a str,
        /// Base URL (sealed as `source.url`).
        url: &'a str,
        /// Xtream username (sealed as `source.username`).
        username: &'a str,
        /// Xtream password (sealed as `source.password`).
        password: &'a str,
    },
}

/// Created channel source (without plaintext credentials).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Source {
    /// Stable source id (from `meta.next_source_id`).
    pub id: i64,
    /// `m3u` or `xtream`.
    pub kind: String,
    /// Visible name.
    pub name: String,
    /// Sanitised `host[:port]` without scheme, path, query or userinfo.
    pub display_host: Option<String>,
    /// Envelope id of the source URL.
    pub url_secret_id: i64,
    /// Envelope id of the Xtream username, if any.
    pub username_secret_id: Option<i64>,
    /// Envelope id of the Xtream password, if any.
    pub password_secret_id: Option<i64>,
}

/// Created EPG source.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EpgSource {
    /// Stable EPG source id (`MAX(id)+1` under `BEGIN IMMEDIATE`).
    pub id: i64,
    /// Visible name.
    pub name: String,
    /// Sanitised `host[:port]`.
    pub display_host: Option<String>,
    /// Envelope id of the EPG URL.
    pub url_secret_id: i64,
}

/// Result of deleting a channel source.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SourceDeletionReport {
    /// Channel rows cascaded (active + tombstones).
    pub channels_deleted: usize,
    /// Envelopes removed after unlinking (source + channels).
    pub envelopes_deleted: usize,
}

/// Result of deleting an EPG source.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EpgSourceDeletionReport {
    /// EPG channel rows cascaded.
    pub epg_channels_deleted: usize,
    /// EPG program rows cascaded.
    pub programs_deleted: usize,
    /// Icon envelopes removed.
    pub envelopes_deleted: usize,
}

/// Creates a channel source and its encrypted URL/credential envelopes atomically.
///
/// The id is reserved from `meta.next_source_id` before sealing so the AAD can bind it.
pub fn create_source(
    conn: &Connection,
    crypto: &CryptoContext<'_>,
    input: &SourceInput<'_>,
    now_utc: i64,
) -> Result<Source, StorageError> {
    let (kind, name, url, username, password) = match input {
        SourceInput::M3u { name, url } => ("m3u", *name, *url, None, None),
        SourceInput::Xtream {
            name,
            url,
            username,
            password,
        } => ("xtream", *name, *url, Some(*username), Some(*password)),
    };
    let name = name.trim();
    if name.is_empty() {
        return Err(StorageError::Validation(
            "source name must not be empty".to_string(),
        ));
    }
    let url = url.trim();
    if url.is_empty() {
        return Err(StorageError::Validation(
            "source URL must not be empty".to_string(),
        ));
    }
    if let (Some(username), Some(password)) = (username, password) {
        if username.is_empty() || password.is_empty() {
            return Err(StorageError::Validation(
                "Xtream sources require non-empty username and password".to_string(),
            ));
        }
    }
    let display_host = display_host_from_url(url);

    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let next_source_id =
        read_meta(&tx, "next_source_id")?.ok_or(StorageError::KeyStateMismatch {
            detail: "meta.next_source_id is missing",
        })?;
    let source_id: i64 = next_source_id
        .parse()
        .map_err(|_| StorageError::KeyStateMismatch {
            detail: "meta.next_source_id is not an integer",
        })?;
    let following = source_id
        .checked_add(1)
        .ok_or(StorageError::KeyStateMismatch {
            detail: "source id counter overflow",
        })?;

    let url_secret_id = insert_secret(
        &tx,
        &crypto.envelope_key,
        Purpose::SourceUrl,
        source_id,
        url,
        now_utc,
    )?;
    let username_secret_id = match username {
        Some(username) => Some(insert_secret(
            &tx,
            &crypto.envelope_key,
            Purpose::SourceUsername,
            source_id,
            username,
            now_utc,
        )?),
        None => None,
    };
    let password_secret_id = match password {
        Some(password) => Some(insert_secret(
            &tx,
            &crypto.envelope_key,
            Purpose::SourcePassword,
            source_id,
            password,
            now_utc,
        )?),
        None => None,
    };

    tx.execute(
        "INSERT INTO sources (id, kind, name, enabled, url_secret_id, username_secret_id, password_secret_id, display_host, created_at_utc, updated_at_utc) VALUES (?1, ?2, ?3, 1, ?4, ?5, ?6, ?7, ?8, ?8)",
        params![
            source_id,
            kind,
            name,
            url_secret_id,
            username_secret_id,
            password_secret_id,
            display_host,
            now_utc
        ],
    )?;
    write_meta(&tx, "next_source_id", &following.to_string())?;
    tx.commit()?;

    Ok(Source {
        id: source_id,
        kind: kind.to_string(),
        name: name.to_string(),
        display_host,
        url_secret_id,
        username_secret_id,
        password_secret_id,
    })
}

/// Creates an EPG source and its encrypted URL envelope atomically.
pub fn create_epg_source(
    conn: &Connection,
    crypto: &CryptoContext<'_>,
    name: &str,
    url: &str,
    now_utc: i64,
) -> Result<EpgSource, StorageError> {
    let name = name.trim();
    if name.is_empty() {
        return Err(StorageError::Validation(
            "EPG source name must not be empty".to_string(),
        ));
    }
    let url = url.trim();
    if url.is_empty() {
        return Err(StorageError::Validation(
            "EPG source URL must not be empty".to_string(),
        ));
    }
    let display_host = display_host_from_url(url);

    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let epg_source_id: i64 = tx.query_row(
        "SELECT COALESCE(MAX(id), 0) + 1 FROM epg_sources",
        [],
        |row| row.get(0),
    )?;
    let url_secret_id = insert_secret(
        &tx,
        &crypto.envelope_key,
        Purpose::EpgSourceUrl,
        epg_source_id,
        url,
        now_utc,
    )?;
    tx.execute(
        "INSERT INTO epg_sources (id, name, enabled, url_secret_id, display_host, created_at_utc, updated_at_utc) VALUES (?1, ?2, 1, ?3, ?4, ?5, ?5)",
        params![epg_source_id, name, url_secret_id, display_host, now_utc],
    )?;
    tx.commit()?;
    Ok(EpgSource {
        id: epg_source_id,
        name: name.to_string(),
        display_host,
        url_secret_id,
    })
}

/// Assigns an EPG source to a channel source with a priority (lower = preferred).
pub fn assign_epg_source(
    conn: &Connection,
    source_id: i64,
    epg_source_id: i64,
    priority: i64,
    now_utc: i64,
) -> Result<(), StorageError> {
    let source_exists: Option<i64> = conn
        .query_row("SELECT 1 FROM sources WHERE id = ?1", [source_id], |row| {
            row.get(0)
        })
        .optional()?;
    if source_exists.is_none() {
        return Err(StorageError::NotFound("source"));
    }
    let epg_exists: Option<i64> = conn
        .query_row(
            "SELECT 1 FROM epg_sources WHERE id = ?1",
            [epg_source_id],
            |row| row.get(0),
        )
        .optional()?;
    if epg_exists.is_none() {
        return Err(StorageError::NotFound("epg_source"));
    }
    conn.execute(
        "INSERT INTO source_epg_sources (source_id, epg_source_id, priority, created_at_utc) VALUES (?1, ?2, ?3, ?4) ON CONFLICT(source_id, epg_source_id) DO UPDATE SET priority = excluded.priority",
        params![source_id, epg_source_id, priority, now_utc],
    )?;
    Ok(())
}

/// Deletes a channel source with its channels/favorites/history/aliases and every envelope
/// it owned. Cascades handle rows; envelopes are unlinked and removed explicitly because
/// their FKs are `ON DELETE RESTRICT`.
pub fn delete_source(
    conn: &Connection,
    source_id: i64,
) -> Result<SourceDeletionReport, StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let source_row: Option<(i64, Option<i64>, Option<i64>)> = tx
        .query_row(
            "SELECT url_secret_id, username_secret_id, password_secret_id FROM sources WHERE id = ?1",
            [source_id],
            |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
        )
        .optional()?;
    let Some((url_secret, username_secret, password_secret)) = source_row else {
        return Err(StorageError::NotFound("source"));
    };
    let mut envelope_ids: BTreeSet<i64> = BTreeSet::new();
    envelope_ids.insert(url_secret);
    if let Some(id) = username_secret {
        envelope_ids.insert(id);
    }
    if let Some(id) = password_secret {
        envelope_ids.insert(id);
    }
    let channels: Vec<(i64, i64, Option<i64>)> = {
        let mut stmt = tx.prepare(
            "SELECT id, stream_url_secret_id, logo_url_secret_id FROM channels WHERE source_id = ?1",
        )?;
        let rows = stmt.query_map([source_id], |row| {
            Ok((
                row.get::<_, i64>(0)?,
                row.get::<_, i64>(1)?,
                row.get::<_, Option<i64>>(2)?,
            ))
        })?;
        rows.collect::<Result<Vec<_>, _>>()?
    };
    for (_, stream, logo) in &channels {
        envelope_ids.insert(*stream);
        if let Some(id) = logo {
            envelope_ids.insert(*id);
        }
    }
    let channels_deleted = tx.execute("DELETE FROM channels WHERE source_id = ?1", [source_id])?;
    tx.execute("DELETE FROM sources WHERE id = ?1", [source_id])?;
    let mut envelopes_deleted = 0usize;
    for envelope_id in &envelope_ids {
        envelopes_deleted += delete_secret(&tx, *envelope_id)?;
    }
    tx.commit()?;
    Ok(SourceDeletionReport {
        channels_deleted,
        envelopes_deleted,
    })
}

/// Deletes an EPG source with its EPG channels/programs/links and icon envelopes.
pub fn delete_epg_source(
    conn: &Connection,
    epg_source_id: i64,
) -> Result<EpgSourceDeletionReport, StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let url_secret_id: Option<i64> = tx
        .query_row(
            "SELECT url_secret_id FROM epg_sources WHERE id = ?1",
            [epg_source_id],
            |row| row.get(0),
        )
        .optional()?;
    let Some(url_secret_id) = url_secret_id else {
        return Err(StorageError::NotFound("epg_source"));
    };
    let icon_ids: Vec<i64> = {
        let mut stmt = tx.prepare(
            "SELECT icon_url_secret_id FROM epg_channels WHERE epg_source_id = ?1 AND icon_url_secret_id IS NOT NULL",
        )?;
        let rows = stmt.query_map([epg_source_id], |row| row.get::<_, i64>(0))?;
        rows.collect::<Result<Vec<_>, _>>()?
    };
    let epg_channels_deleted: i64 = tx.query_row(
        "SELECT count(*) FROM epg_channels WHERE epg_source_id = ?1",
        [epg_source_id],
        |row| row.get(0),
    )?;
    let programs_deleted: i64 = tx.query_row(
        "SELECT count(*) FROM epg_programs WHERE epg_channel_id IN (SELECT id FROM epg_channels WHERE epg_source_id = ?1)",
        [epg_source_id],
        |row| row.get(0),
    )?;
    tx.execute("DELETE FROM epg_sources WHERE id = ?1", [epg_source_id])?;
    let mut envelopes_deleted = delete_secret(&tx, url_secret_id)?;
    for icon_id in &icon_ids {
        envelopes_deleted += delete_secret(&tx, *icon_id)?;
    }
    tx.commit()?;
    Ok(EpgSourceDeletionReport {
        epg_channels_deleted: epg_channels_deleted as usize,
        programs_deleted: programs_deleted as usize,
        envelopes_deleted,
    })
}

/// Extracts a sanitised `host[:port]` from a URL (no scheme, path, query or userinfo).
///
/// Returns `None` when nothing suitable remains or forbidden characters (`@ / ? #`) appear.
pub fn display_host_from_url(url: &str) -> Option<String> {
    let after_scheme = match url.find("://") {
        Some(index) => &url[index + 3..],
        None => url,
    };
    let authority = after_scheme
        .split(['/', '?', '#'])
        .next()
        .unwrap_or_default();
    let host_port = match authority.rsplit_once('@') {
        Some((_, host)) => host,
        None => authority,
    }
    .trim();
    if host_port.is_empty()
        || host_port.len() > 255
        || host_port.contains(['@', '/', '?', '#'])
        || host_port.chars().any(char::is_whitespace)
    {
        None
    } else {
        Some(host_port.to_string())
    }
}
