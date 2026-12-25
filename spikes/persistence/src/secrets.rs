//! Key management (desktop simulator) and envelope persistence.
//!
//! Data keys live wrapped in `crypto_keys.wrapped_material`; the host (simulated here by
//! [`DesktopKeyHost`]) wraps/unwraps them with its KEK. The active envelope key and the
//! active fingerprint key are loaded once per operation into [`CryptoContext`]; the KEK
//! itself never touches SQLite. **Android Keystore is not exercised by this crate.**

use std::collections::{BTreeMap, BTreeSet};

use rusqlite::{Connection, OptionalExtension, Transaction, TransactionBehavior, params};
use zeroize::Zeroizing;

use crate::crypto::{
    Aad, DesktopKeyHost, ENVELOPE_VERSION, EnvelopeKey, FingerprintKey, KEY_LEN, Purpose,
    random_bytes,
};
use crate::error::StorageError;

/// Active key material for one operation (loaded from wrapped material, held in memory only).
pub struct CryptoContext<'a> {
    /// Desktop test key host used for wrapping/unwrapping data keys.
    pub host: &'a DesktopKeyHost,
    /// Active field-encryption key.
    pub envelope_key: EnvelopeKey,
    /// Active URL-fingerprint key.
    pub fingerprint_key: FingerprintKey,
}

impl<'a> CryptoContext<'a> {
    /// Loads the active envelope and fingerprint keys, verifying `identity.fingerprint_key_id`.
    pub fn load(conn: &Connection, host: &'a DesktopKeyHost) -> Result<Self, StorageError> {
        let envelope_key = active_envelope_key(conn, host)?;
        let fingerprint_key = active_fingerprint_key(conn, host)?;
        let meta_fp = read_meta(conn, "identity.fingerprint_key_id")?;
        if meta_fp.as_deref() != Some(fingerprint_key.key_id()) {
            return Err(StorageError::KeyStateMismatch {
                detail: "identity.fingerprint_key_id does not match the active fingerprint key",
            });
        }
        Ok(Self {
            host,
            envelope_key,
            fingerprint_key,
        })
    }

    /// Computes the URL fingerprint with the active fingerprint key.
    pub fn fingerprint(&self, url: &str) -> Result<[u8; 32], StorageError> {
        self.fingerprint_key.fingerprint(url)
    }
}

/// Result of [`bootstrap_keys`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BootstrapReport {
    /// Active envelope key id.
    pub envelope_key_id: String,
    /// Active fingerprint key id.
    pub fingerprint_key_id: String,
    /// Whether the envelope key was created in this call.
    pub created_envelope: bool,
    /// Whether the fingerprint key was created in this call.
    pub created_fingerprint: bool,
}

/// Result of [`rotate_envelope_key`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EnvelopeRotationReport {
    /// Retired key id.
    pub old_key_id: String,
    /// New active key id.
    pub new_key_id: String,
    /// Envelopes re-encrypted with the new key.
    pub reencrypted: usize,
    /// Unreferenced envelopes removed before rotation.
    pub orphans_deleted: usize,
}

/// Result of [`rotate_fingerprint_key`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FingerprintRotationReport {
    /// Retired key id.
    pub old_key_id: String,
    /// New active key id.
    pub new_key_id: String,
    /// Channels whose `url_fingerprint` was recomputed.
    pub channels_rehashed: usize,
    /// Historical `url_fp` aliases discarded (cannot be recomputed).
    pub url_fp_aliases_dropped: usize,
}

#[derive(Debug, Clone)]
struct KeyRow {
    key_id: String,
    usage: String,
    #[allow(dead_code)]
    state: String,
    wrapped_material: Option<Vec<u8>>,
}

/// Creates the first active envelope and fingerprint keys if none exist (idempotent).
///
/// Desktop simulation: the host generates a KEK in memory and wraps each data key; only the
/// wrapped blob is stored. The `identity.fingerprint_key_id` meta entry is set to the active
/// fingerprint key.
pub fn bootstrap_keys(
    conn: &Connection,
    host: &DesktopKeyHost,
    now_utc: i64,
) -> Result<BootstrapReport, StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let (envelope_key_id, created_envelope) =
        ensure_active_key(&tx, host, "envelope", "env", now_utc)?;
    let (fingerprint_key_id, created_fingerprint) =
        ensure_active_key(&tx, host, "fingerprint", "fp", now_utc)?;
    write_meta(&tx, "identity.fingerprint_key_id", &fingerprint_key_id)?;
    insert_meta_if_absent(&tx, "identity.version", "1")?;
    let identity_version = read_meta(&tx, "identity.version")?;
    if identity_version.as_deref() != Some("1") {
        return Err(StorageError::KeyStateMismatch {
            detail: "unsupported identity.version",
        });
    }
    tx.commit()?;
    Ok(BootstrapReport {
        envelope_key_id,
        fingerprint_key_id,
        created_envelope,
        created_fingerprint,
    })
}

/// Loads an envelope data key by id from `crypto_keys`, unwrapping it through the host.
///
/// Both `active` and `retired` envelope keys are accepted (retired keys stay valid for
/// envelopes not yet rotated). `key_id` unknown -> [`StorageError::KeyUnknown`]; NULL wrapped
/// material -> [`StorageError::KeyUnavailable`]; malformed/wrong-KEK material ->
/// [`StorageError::KeyInvalid`].
pub fn load_envelope_key(
    conn: &Connection,
    host: &DesktopKeyHost,
    key_id: &str,
) -> Result<EnvelopeKey, StorageError> {
    let Some(row) = fetch_key_row(conn, key_id)? else {
        return Err(StorageError::KeyUnknown {
            key_id: key_id.to_string(),
        });
    };
    if row.usage != "envelope" {
        return Err(StorageError::KeyInvalid {
            key_id: key_id.to_string(),
        });
    }
    let wrapped = row
        .wrapped_material
        .ok_or_else(|| StorageError::KeyUnavailable {
            key_id: key_id.to_string(),
        })?;
    let raw = host.unwrap_key(key_id, "envelope", &wrapped)?;
    Ok(EnvelopeKey::from_bytes(key_id, *raw))
}

/// Loads the active field-encryption key.
pub fn active_envelope_key(
    conn: &Connection,
    host: &DesktopKeyHost,
) -> Result<EnvelopeKey, StorageError> {
    let row =
        active_key_row(conn, "envelope")?.ok_or(StorageError::NoActiveKey { usage: "envelope" })?;
    let wrapped = row
        .wrapped_material
        .ok_or_else(|| StorageError::KeyUnavailable {
            key_id: row.key_id.clone(),
        })?;
    let raw = host.unwrap_key(&row.key_id, "envelope", &wrapped)?;
    Ok(EnvelopeKey::from_bytes(row.key_id, *raw))
}

/// Loads the active fingerprint (HMAC) key.
pub fn active_fingerprint_key(
    conn: &Connection,
    host: &DesktopKeyHost,
) -> Result<FingerprintKey, StorageError> {
    let row = active_key_row(conn, "fingerprint")?.ok_or(StorageError::NoActiveKey {
        usage: "fingerprint",
    })?;
    let wrapped = row
        .wrapped_material
        .ok_or_else(|| StorageError::KeyUnavailable {
            key_id: row.key_id.clone(),
        })?;
    let raw = host.unwrap_key(&row.key_id, "fingerprint", &wrapped)?;
    Ok(FingerprintKey::from_bytes(row.key_id, *raw))
}

/// Seals `plaintext` into a new `secret_envelopes` row and returns its id.
///
/// The AAD is derived from `purpose` and `owner_id`; the caller must reserve `owner_id`
/// before calling (counter in `meta` for sources/channels, `MAX(id)+1` under `BEGIN IMMEDIATE`
/// for EPG entities) and insert the owner row afterwards with that explicit id.
pub fn insert_secret(
    conn: &Connection,
    key: &EnvelopeKey,
    purpose: Purpose,
    owner_id: i64,
    plaintext: &str,
    now_utc: i64,
) -> Result<i64, StorageError> {
    let aad = Aad::new(purpose, owner_id);
    let sealed = key.seal(&aad, plaintext.as_bytes())?;
    conn.execute(
        "INSERT INTO secret_envelopes (purpose, envelope_version, key_id, nonce, ciphertext, created_at_utc, updated_at_utc) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?6)",
        params![
            purpose.as_str(),
            ENVELOPE_VERSION,
            key.key_id(),
            sealed.nonce.as_slice(),
            sealed.ciphertext,
            now_utc
        ],
    )?;
    Ok(conn.last_insert_rowid())
}

/// Re-seals an existing envelope in place with a fresh nonce (and possibly a new key id).
pub fn update_secret(
    conn: &Connection,
    key: &EnvelopeKey,
    envelope_id: i64,
    purpose: Purpose,
    owner_id: i64,
    plaintext: &str,
    now_utc: i64,
) -> Result<(), StorageError> {
    let aad = Aad::new(purpose, owner_id);
    let sealed = key.seal(&aad, plaintext.as_bytes())?;
    let changed = conn.execute(
        "UPDATE secret_envelopes SET purpose = ?1, envelope_version = ?2, key_id = ?3, nonce = ?4, ciphertext = ?5, updated_at_utc = ?6 WHERE id = ?7",
        params![
            purpose.as_str(),
            ENVELOPE_VERSION,
            key.key_id(),
            sealed.nonce.as_slice(),
            sealed.ciphertext,
            now_utc,
            envelope_id
        ],
    )?;
    if changed != 1 {
        return Err(StorageError::NotFound("secret envelope"));
    }
    Ok(())
}

/// Opens an envelope by id, checking its stored purpose and decrypting with the key it
/// references (active or retired). Errors are typed; plaintext is never echoed in errors.
pub fn open_secret(
    conn: &Connection,
    host: &DesktopKeyHost,
    envelope_id: i64,
    aad: &Aad,
) -> Result<String, StorageError> {
    let row: Option<(String, String, Vec<u8>, Vec<u8>)> = conn
        .query_row(
            "SELECT purpose, key_id, nonce, ciphertext FROM secret_envelopes WHERE id = ?1",
            [envelope_id],
            |row| {
                Ok((
                    row.get::<_, String>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, Vec<u8>>(2)?,
                    row.get::<_, Vec<u8>>(3)?,
                ))
            },
        )
        .optional()?;
    let Some((purpose, key_id, nonce, ciphertext)) = row else {
        return Err(StorageError::NotFound("secret envelope"));
    };
    let expected = aad.purpose().as_str();
    if purpose != expected {
        return Err(StorageError::PurposeMismatch {
            expected,
            found: purpose,
        });
    }
    let key = load_envelope_key(conn, host, &key_id)?;
    let plaintext = key.open(aad, &nonce, &ciphertext)?;
    String::from_utf8(plaintext)
        .map_err(|_| StorageError::Validation("secret plaintext is not valid UTF-8".to_string()))
}

/// Deletes one envelope (fails with a `RESTRICT` FK error while still referenced).
pub fn delete_secret(conn: &Connection, envelope_id: i64) -> Result<usize, StorageError> {
    let changed = conn.execute("DELETE FROM secret_envelopes WHERE id = ?1", [envelope_id])?;
    Ok(changed)
}

/// Deletes envelopes not referenced by any owner column (maintenance GC).
pub fn gc_orphan_secrets(conn: &Connection) -> Result<usize, StorageError> {
    let changed = conn.execute(
        "DELETE FROM secret_envelopes
         WHERE NOT EXISTS (SELECT 1 FROM sources s WHERE s.url_secret_id = secret_envelopes.id OR s.username_secret_id = secret_envelopes.id OR s.password_secret_id = secret_envelopes.id)
           AND NOT EXISTS (SELECT 1 FROM epg_sources e WHERE e.url_secret_id = secret_envelopes.id)
           AND NOT EXISTS (SELECT 1 FROM channels c WHERE c.stream_url_secret_id = secret_envelopes.id OR c.logo_url_secret_id = secret_envelopes.id)
           AND NOT EXISTS (SELECT 1 FROM epg_channels ec WHERE ec.icon_url_secret_id = secret_envelopes.id)",
        [],
    )?;
    Ok(changed)
}

/// Rotates the active envelope key: retires the old key, creates a new active one and
/// re-encrypts every referenced envelope with a fresh nonce. Orphan envelopes are removed.
///
/// Everything happens in one transaction: any decryption failure rolls back key and data
/// state. The retired key is deleted only after no envelope references it.
pub fn rotate_envelope_key(
    conn: &Connection,
    host: &DesktopKeyHost,
    now_utc: i64,
) -> Result<EnvelopeRotationReport, StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let active =
        active_key_row(&tx, "envelope")?.ok_or(StorageError::NoActiveKey { usage: "envelope" })?;
    let old_key_id = active.key_id;
    let old_key = load_envelope_key(&tx, host, &old_key_id)?;
    let new_key_id = next_key_id(&tx, "envelope", "env")?;
    let new_raw = Zeroizing::new(random_bytes::<KEY_LEN>()?);
    let new_wrapped = host.wrap_key(&new_key_id, "envelope", &new_raw)?;
    let new_key = EnvelopeKey::from_bytes(new_key_id.clone(), *new_raw);

    // Retire first: the partial unique index allows only one active key per usage.
    tx.execute(
        "UPDATE crypto_keys SET state = 'retired', retired_at_utc = ?1 WHERE key_id = ?2",
        params![now_utc, &old_key_id],
    )?;
    tx.execute(
        "INSERT INTO crypto_keys (key_id, usage, algorithm, state, keystore_alias, wrapped_material, created_at_utc, retired_at_utc) VALUES (?1, 'envelope', 'AES-256-GCM', 'active', NULL, ?2, ?3, NULL)",
        params![&new_key_id, &new_wrapped, now_utc],
    )?;

    let bindings = collect_envelope_bindings(&tx)?;
    let bound_ids: BTreeSet<i64> = bindings.iter().map(|(id, _)| *id).collect();
    let all_ids: Vec<i64> = {
        let mut stmt = tx.prepare("SELECT id FROM secret_envelopes ORDER BY id")?;
        let rows = stmt.query_map([], |row| row.get::<_, i64>(0))?;
        rows.collect::<Result<Vec<_>, _>>()?
    };
    let mut orphans_deleted = 0usize;
    for id in &all_ids {
        if !bound_ids.contains(id) {
            tx.execute("DELETE FROM secret_envelopes WHERE id = ?1", [id])?;
            orphans_deleted += 1;
        }
    }

    let mut reencrypted = 0usize;
    for (envelope_id, aad) in &bindings {
        let row: Option<(String, String, Vec<u8>, Vec<u8>)> = tx
            .query_row(
                "SELECT purpose, key_id, nonce, ciphertext FROM secret_envelopes WHERE id = ?1",
                [envelope_id],
                |row| {
                    Ok((
                        row.get::<_, String>(0)?,
                        row.get::<_, String>(1)?,
                        row.get::<_, Vec<u8>>(2)?,
                        row.get::<_, Vec<u8>>(3)?,
                    ))
                },
            )
            .optional()?;
        let Some((purpose, key_id, nonce, ciphertext)) = row else {
            return Err(StorageError::NotFound("secret envelope"));
        };
        if key_id != old_key_id {
            return Err(StorageError::KeyStateMismatch {
                detail: "envelope is not encrypted with the active key during rotation",
            });
        }
        if purpose != aad.purpose().as_str() {
            return Err(StorageError::PurposeMismatch {
                expected: aad.purpose().as_str(),
                found: purpose,
            });
        }
        let plaintext = old_key.open(aad, &nonce, &ciphertext)?;
        let sealed = new_key.seal(aad, &plaintext)?;
        tx.execute(
            "UPDATE secret_envelopes SET key_id = ?1, nonce = ?2, ciphertext = ?3, updated_at_utc = ?4 WHERE id = ?5",
            params![
                &new_key_id,
                sealed.nonce.as_slice(),
                sealed.ciphertext,
                now_utc,
                envelope_id
            ],
        )?;
        reencrypted += 1;
    }

    let removed_keys = tx.execute(
        "DELETE FROM crypto_keys WHERE key_id = ?1 AND NOT EXISTS (SELECT 1 FROM secret_envelopes WHERE key_id = ?1)",
        [&old_key_id],
    )?;
    if removed_keys != 1 {
        return Err(StorageError::KeyStateMismatch {
            detail: "old envelope key is still referenced after rotation",
        });
    }
    tx.commit()?;
    Ok(EnvelopeRotationReport {
        old_key_id,
        new_key_id,
        reencrypted,
        orphans_deleted,
    })
}

/// Rotates the fingerprint key: recomputes every `channels.url_fingerprint` from the current
/// (decrypted) stream URLs, drops historical `url_fp` aliases and preserves `tvg_id` /
/// `name_group` aliases. One transaction; any decryption failure rolls everything back.
pub fn rotate_fingerprint_key(
    conn: &Connection,
    host: &DesktopKeyHost,
    now_utc: i64,
) -> Result<FingerprintRotationReport, StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let active = active_key_row(&tx, "fingerprint")?.ok_or(StorageError::NoActiveKey {
        usage: "fingerprint",
    })?;
    let old_key_id = active.key_id;
    let new_key_id = next_key_id(&tx, "fingerprint", "fp")?;
    let new_raw = Zeroizing::new(random_bytes::<KEY_LEN>()?);
    let new_wrapped = host.wrap_key(&new_key_id, "fingerprint", &new_raw)?;
    let new_key = FingerprintKey::from_bytes(new_key_id.clone(), *new_raw);

    tx.execute(
        "UPDATE crypto_keys SET state = 'retired', retired_at_utc = ?1 WHERE key_id = ?2",
        params![now_utc, &old_key_id],
    )?;
    tx.execute(
        "INSERT INTO crypto_keys (key_id, usage, algorithm, state, keystore_alias, wrapped_material, created_at_utc, retired_at_utc) VALUES (?1, 'fingerprint', 'HMAC-SHA-256', 'active', NULL, ?2, ?3, NULL)",
        params![&new_key_id, &new_wrapped, now_utc],
    )?;

    let channels: Vec<(i64, i64)> = {
        let mut stmt = tx.prepare("SELECT id, stream_url_secret_id FROM channels ORDER BY id")?;
        let rows = stmt.query_map([], |row| Ok((row.get::<_, i64>(0)?, row.get::<_, i64>(1)?)))?;
        rows.collect::<Result<Vec<_>, _>>()?
    };
    let mut channels_rehashed = 0usize;
    for (channel_id, secret_id) in &channels {
        let aad = Aad::new(Purpose::ChannelStreamUrl, *channel_id);
        let url = open_secret(&tx, host, *secret_id, &aad)?;
        let fingerprint = new_key.fingerprint(&url)?;
        tx.execute(
            "UPDATE channels SET url_fingerprint = ?1 WHERE id = ?2",
            params![fingerprint.as_slice(), channel_id],
        )?;
        channels_rehashed += 1;
    }
    let url_fp_aliases_dropped =
        tx.execute("DELETE FROM channel_aliases WHERE kind = 'url_fp'", [])?;
    write_meta(&tx, "identity.fingerprint_key_id", &new_key_id)?;
    let removed_keys = tx.execute("DELETE FROM crypto_keys WHERE key_id = ?1", [&old_key_id])?;
    if removed_keys != 1 {
        return Err(StorageError::KeyStateMismatch {
            detail: "old fingerprint key could not be removed",
        });
    }
    tx.commit()?;
    Ok(FingerprintRotationReport {
        old_key_id,
        new_key_id,
        channels_rehashed,
        url_fp_aliases_dropped,
    })
}

/// Reads a `meta` value (non-secret metadata).
pub fn read_meta(conn: &Connection, key: &str) -> Result<Option<String>, StorageError> {
    let value = conn
        .query_row("SELECT value FROM meta WHERE key = ?1", [key], |row| {
            row.get::<_, String>(0)
        })
        .optional()?;
    Ok(value)
}

/// Upserts a `meta` value.
pub fn write_meta(conn: &Connection, key: &str, value: &str) -> Result<(), StorageError> {
    conn.execute(
        "INSERT INTO meta (key, value) VALUES (?1, ?2) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        params![key, value],
    )?;
    Ok(())
}

/// Inserts a `meta` key only if absent.
pub fn insert_meta_if_absent(
    conn: &Connection,
    key: &str,
    value: &str,
) -> Result<(), StorageError> {
    conn.execute(
        "INSERT INTO meta (key, value) VALUES (?1, ?2) ON CONFLICT(key) DO NOTHING",
        params![key, value],
    )?;
    Ok(())
}

/// Binds every referenced envelope to its owner AAD. Fails if one envelope is referenced
/// by more than one owner column.
fn collect_envelope_bindings(conn: &Connection) -> Result<Vec<(i64, Aad)>, StorageError> {
    let mut binding: BTreeMap<i64, Aad> = BTreeMap::new();
    let mut add = |envelope_id: i64, aad: Aad| -> Result<(), StorageError> {
        if binding.insert(envelope_id, aad).is_some() {
            return Err(StorageError::KeyStateMismatch {
                detail: "a secret envelope is referenced by more than one owner",
            });
        }
        Ok(())
    };

    {
        let mut stmt = conn.prepare(
            "SELECT id, url_secret_id, username_secret_id, password_secret_id FROM sources",
        )?;
        let rows = stmt.query_map([], |row| {
            Ok((
                row.get::<_, i64>(0)?,
                row.get::<_, i64>(1)?,
                row.get::<_, Option<i64>>(2)?,
                row.get::<_, Option<i64>>(3)?,
            ))
        })?;
        for row in rows {
            let (id, url, username, password) = row?;
            add(url, Aad::new(Purpose::SourceUrl, id))?;
            if let Some(username) = username {
                add(username, Aad::new(Purpose::SourceUsername, id))?;
            }
            if let Some(password) = password {
                add(password, Aad::new(Purpose::SourcePassword, id))?;
            }
        }
    }
    {
        let mut stmt = conn.prepare("SELECT id, url_secret_id FROM epg_sources")?;
        let rows = stmt.query_map([], |row| Ok((row.get::<_, i64>(0)?, row.get::<_, i64>(1)?)))?;
        for row in rows {
            let (id, url) = row?;
            add(url, Aad::new(Purpose::EpgSourceUrl, id))?;
        }
    }
    {
        let mut stmt =
            conn.prepare("SELECT id, stream_url_secret_id, logo_url_secret_id FROM channels")?;
        let rows = stmt.query_map([], |row| {
            Ok((
                row.get::<_, i64>(0)?,
                row.get::<_, i64>(1)?,
                row.get::<_, Option<i64>>(2)?,
            ))
        })?;
        for row in rows {
            let (id, stream, logo) = row?;
            add(stream, Aad::new(Purpose::ChannelStreamUrl, id))?;
            if let Some(logo) = logo {
                add(logo, Aad::new(Purpose::ChannelLogoUrl, id))?;
            }
        }
    }
    {
        let mut stmt = conn.prepare(
            "SELECT id, icon_url_secret_id FROM epg_channels WHERE icon_url_secret_id IS NOT NULL",
        )?;
        let rows = stmt.query_map([], |row| Ok((row.get::<_, i64>(0)?, row.get::<_, i64>(1)?)))?;
        for row in rows {
            let (id, icon) = row?;
            add(icon, Aad::new(Purpose::EpgChannelIconUrl, id))?;
        }
    }
    Ok(binding.into_iter().collect())
}

fn fetch_key_row(conn: &Connection, key_id: &str) -> Result<Option<KeyRow>, StorageError> {
    let row = conn
        .query_row(
            "SELECT key_id, usage, state, wrapped_material FROM crypto_keys WHERE key_id = ?1",
            [key_id],
            |row| {
                Ok(KeyRow {
                    key_id: row.get(0)?,
                    usage: row.get(1)?,
                    state: row.get(2)?,
                    wrapped_material: row.get(3)?,
                })
            },
        )
        .optional()?;
    Ok(row)
}

fn active_key_row(conn: &Connection, usage: &str) -> Result<Option<KeyRow>, StorageError> {
    let row = conn
        .query_row(
            "SELECT key_id, usage, state, wrapped_material FROM crypto_keys WHERE usage = ?1 AND state = 'active'",
            [usage],
            |row| {
                Ok(KeyRow {
                    key_id: row.get(0)?,
                    usage: row.get(1)?,
                    state: row.get(2)?,
                    wrapped_material: row.get(3)?,
                })
            },
        )
        .optional()?;
    Ok(row)
}

fn next_key_id(conn: &Connection, usage: &str, prefix: &str) -> Result<String, StorageError> {
    let existing: Vec<String> = {
        let mut stmt = conn.prepare("SELECT key_id FROM crypto_keys WHERE usage = ?1")?;
        let rows = stmt.query_map([usage], |row| row.get::<_, String>(0))?;
        rows.collect::<Result<Vec<_>, _>>()?
    };
    let mut n: u64 = 1;
    loop {
        let candidate = format!("{prefix}-{n}");
        if !existing.iter().any(|id| id == &candidate) {
            return Ok(candidate);
        }
        n += 1;
        if n > 100_000 {
            return Err(StorageError::KeyStateMismatch {
                detail: "no free key id available",
            });
        }
    }
}

fn ensure_active_key(
    tx: &Transaction<'_>,
    host: &DesktopKeyHost,
    usage: &str,
    prefix: &str,
    now_utc: i64,
) -> Result<(String, bool), StorageError> {
    if let Some(row) = active_key_row(tx, usage)? {
        return Ok((row.key_id, false));
    }
    let key_id = next_key_id(tx, usage, prefix)?;
    let raw = Zeroizing::new(random_bytes::<KEY_LEN>()?);
    let wrapped = host.wrap_key(&key_id, usage, &raw)?;
    tx.execute(
        "INSERT INTO crypto_keys (key_id, usage, algorithm, state, keystore_alias, wrapped_material, created_at_utc, retired_at_utc) VALUES (?1, ?2, 'AES-256-GCM', 'active', NULL, ?3, ?4, NULL)",
        params![&key_id, usage, &wrapped, now_utc],
    )?;
    Ok((key_id, true))
}
