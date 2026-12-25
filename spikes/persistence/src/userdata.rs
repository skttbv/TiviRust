//! User-data operations: favorites, watch history and validated settings.

use rusqlite::{Connection, OptionalExtension, Transaction, TransactionBehavior, params};
use serde_json::Value;

use crate::error::StorageError;

const MAX_SETTING_KEY_LEN: usize = 128;
const MAX_SETTING_VALUE_LEN: usize = 65_536;
const FORBIDDEN_SETTING_KEY_PARTS: [&str; 8] = [
    "token",
    "password",
    "passwd",
    "secret",
    "url",
    "credential",
    "cookie",
    "authorization",
];

/// Toggles a favorite for an existing channel (active or tombstone) and commits.
///
/// Returns the new state (`true` = favorite added, `false` = favorite removed).
pub fn toggle_favorite(
    conn: &Connection,
    channel_id: i64,
    now_utc: i64,
) -> Result<bool, StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let exists: Option<i64> = tx
        .query_row(
            "SELECT 1 FROM channels WHERE id = ?1",
            [channel_id],
            |row| row.get(0),
        )
        .optional()?;
    if exists.is_none() {
        return Err(StorageError::NotFound("channel"));
    }
    let deleted = tx.execute("DELETE FROM favorites WHERE channel_id = ?1", [channel_id])?;
    let now_favorite = if deleted > 0 {
        false
    } else {
        tx.execute(
            "INSERT INTO favorites (channel_id, created_at_utc) VALUES (?1, ?2)",
            params![channel_id, now_utc],
        )?;
        true
    };
    tx.commit()?;
    Ok(now_favorite)
}

/// Upserts a watch-history entry: `watch_count` increments and `last_watched_at_utc` moves
/// forward (never backwards). Commits.
pub fn record_watch(
    conn: &Connection,
    channel_id: i64,
    watched_at_utc: i64,
) -> Result<(), StorageError> {
    let tx = Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;
    let exists: Option<i64> = tx
        .query_row(
            "SELECT 1 FROM channels WHERE id = ?1",
            [channel_id],
            |row| row.get(0),
        )
        .optional()?;
    if exists.is_none() {
        return Err(StorageError::NotFound("channel"));
    }
    tx.execute(
        "INSERT INTO watch_history (channel_id, last_watched_at_utc, watch_count) VALUES (?1, ?2, 1)
         ON CONFLICT(channel_id) DO UPDATE SET
           last_watched_at_utc = MAX(watch_history.last_watched_at_utc, excluded.last_watched_at_utc),
           watch_count = watch_history.watch_count + 1",
        params![channel_id, watched_at_utc],
    )?;
    tx.commit()?;
    Ok(())
}

/// Stores a validated, canonicalised JSON setting. Settings never hold secrets or URLs.
pub fn set_setting(
    conn: &Connection,
    key: &str,
    value_json: &str,
    now_utc: i64,
) -> Result<(), StorageError> {
    if key.is_empty() || key.len() > MAX_SETTING_KEY_LEN {
        return Err(StorageError::InvalidSetting {
            key: key.to_string(),
            reason: "key length must be between 1 and 128 bytes",
        });
    }
    let key_lower = key.to_ascii_lowercase();
    if FORBIDDEN_SETTING_KEY_PARTS
        .iter()
        .any(|part| key_lower.contains(part))
    {
        return Err(StorageError::InvalidSetting {
            key: key.to_string(),
            reason: "secret-like keys are not allowed in settings",
        });
    }
    if value_json.len() > MAX_SETTING_VALUE_LEN {
        return Err(StorageError::InvalidSetting {
            key: key.to_string(),
            reason: "value exceeds 65536 bytes",
        });
    }
    let value: Value =
        serde_json::from_str(value_json).map_err(|_| StorageError::InvalidSetting {
            key: key.to_string(),
            reason: "value is not valid JSON",
        })?;
    validate_setting_value(&value).map_err(|reason| StorageError::InvalidSetting {
        key: key.to_string(),
        reason,
    })?;
    let canonical = serde_json::to_string(&value).map_err(|_| StorageError::InvalidSetting {
        key: key.to_string(),
        reason: "value could not be canonicalised",
    })?;
    if canonical.len() > MAX_SETTING_VALUE_LEN {
        return Err(StorageError::InvalidSetting {
            key: key.to_string(),
            reason: "canonical value exceeds 65536 bytes",
        });
    }
    conn.execute(
        "INSERT INTO settings (key, value_json, updated_at_utc) VALUES (?1, ?2, ?3) ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at_utc = excluded.updated_at_utc",
        params![key, canonical, now_utc],
    )?;
    Ok(())
}

/// Reads a setting as stored (canonical JSON string), if present.
pub fn get_setting(conn: &Connection, key: &str) -> Result<Option<String>, StorageError> {
    let value = conn
        .query_row(
            "SELECT value_json FROM settings WHERE key = ?1",
            [key],
            |row| row.get::<_, String>(0),
        )
        .optional()?;
    Ok(value)
}

fn validate_setting_value(value: &Value) -> Result<(), &'static str> {
    match value {
        Value::String(text) => {
            if text.contains("://") {
                return Err("URLs are not allowed in settings");
            }
            Ok(())
        }
        Value::Array(items) => {
            for item in items {
                validate_setting_value(item)?;
            }
            Ok(())
        }
        Value::Object(map) => {
            for (key, item) in map {
                let lower = key.to_ascii_lowercase();
                if FORBIDDEN_SETTING_KEY_PARTS
                    .iter()
                    .any(|part| lower.contains(part))
                {
                    return Err("secret-like keys are not allowed in settings");
                }
                validate_setting_value(item)?;
            }
            Ok(())
        }
        Value::Null | Value::Bool(_) | Value::Number(_) => Ok(()),
    }
}
