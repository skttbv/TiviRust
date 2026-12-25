//! Typed errors for the persistence spike.
//!
//! Error messages never contain plaintext secrets, URLs or credential values:
//! only non-secret identifiers (key ids, purpose names, versions, counts).

use std::fmt;

/// Errors returned by the storage spike.
#[derive(Debug)]
pub enum StorageError {
    /// SQLite failure (schema, constraint, I/O...).
    Sqlite(rusqlite::Error),
    /// Filesystem failure outside SQLite (backup copies, directory setup).
    Io(std::io::Error),
    /// A requested row does not exist.
    NotFound(&'static str),
    /// Invalid caller input or inconsistent snapshot. Messages are static and never echo values.
    Validation(String),
    /// No key material is available to unwrap the requested key (e.g. host key store missing).
    KeyUnavailable { key_id: String },
    /// No active key exists for the requested usage.
    NoActiveKey { usage: &'static str },
    /// The referenced key id does not exist in `crypto_keys`.
    KeyUnknown { key_id: String },
    /// Wrapped key material is malformed or fails host authentication.
    KeyInvalid { key_id: String },
    /// Key metadata and database state disagree (e.g. envelope key id mismatch).
    KeyStateMismatch { detail: &'static str },
    /// AEAD authentication failed for an envelope (tampered data, wrong AAD, wrong key or purpose).
    DecryptFailed { purpose: String },
    /// The stored envelope purpose does not match the purpose expected by the caller.
    PurposeMismatch {
        expected: &'static str,
        found: String,
    },
    /// CSPRNG / AEAD failure while sealing.
    CryptoFailed(&'static str),
    /// The database file is not a TiviRust database (foreign `application_id` or unexpected tables).
    NotATiviRustDatabase,
    /// The database schema is newer than this binary understands. Nothing was written.
    SchemaTooNew { found: i64, supported: i64 },
    /// `PRAGMA user_version` and `schema_migrations` disagree.
    SchemaStateMismatch {
        user_version: i64,
        migrations_max: Option<i64>,
    },
    /// The database is older than the latest compiled migration; run `migrate` / `open_and_migrate`.
    MigrationRequired { user_version: i64, latest: i64 },
    /// A previously applied migration has a different name or checksum than the compiled one.
    MigrationChecksumMismatch { version: i64, name: String },
    /// A migration failed and was rolled back.
    MigrationFailed { version: i64, reason: String },
    /// A pre-migration backup could not be created or verified; nothing was migrated.
    BackupFailed { reason: String },
    /// The incoming channel snapshot is smaller than the configured fraction of active channels.
    SuspiciousSnapshot {
        incoming: usize,
        active: usize,
        threshold_pct: u32,
    },
    /// A setting was rejected by shape/secret validation.
    InvalidSetting { key: String, reason: &'static str },
}

impl fmt::Display for StorageError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Sqlite(err) => write!(f, "sqlite error: {err}"),
            Self::Io(err) => write!(f, "io error: {err}"),
            Self::NotFound(what) => write!(f, "not found: {what}"),
            Self::Validation(reason) => write!(f, "validation error: {reason}"),
            Self::KeyUnavailable { key_id } => write!(f, "key unavailable: {key_id}"),
            Self::NoActiveKey { usage } => write!(f, "no active key for usage: {usage}"),
            Self::KeyUnknown { key_id } => write!(f, "unknown key id: {key_id}"),
            Self::KeyInvalid { key_id } => write!(f, "invalid wrapped key material: {key_id}"),
            Self::KeyStateMismatch { detail } => write!(f, "key state mismatch: {detail}"),
            Self::DecryptFailed { purpose } => {
                write!(f, "decryption failed for purpose {purpose}")
            }
            Self::PurposeMismatch { expected, found } => {
                write!(f, "purpose mismatch: expected {expected}, found {found}")
            }
            Self::CryptoFailed(reason) => write!(f, "crypto failure: {reason}"),
            Self::NotATiviRustDatabase => write!(f, "not a TiviRust database"),
            Self::SchemaTooNew { found, supported } => {
                write!(
                    f,
                    "schema version {found} is newer than supported {supported}"
                )
            }
            Self::SchemaStateMismatch {
                user_version,
                migrations_max,
            } => write!(
                f,
                "schema state mismatch: user_version={user_version}, migrations_max={migrations_max:?}"
            ),
            Self::MigrationRequired {
                user_version,
                latest,
            } => write!(
                f,
                "database schema {user_version} requires migration to {latest}"
            ),
            Self::MigrationChecksumMismatch { version, name } => {
                write!(f, "migration {version} ({name}) checksum or name mismatch")
            }
            Self::MigrationFailed { version, reason } => {
                write!(
                    f,
                    "migration {version} failed and was rolled back: {reason}"
                )
            }
            Self::BackupFailed { reason } => write!(f, "backup failed: {reason}"),
            Self::SuspiciousSnapshot {
                incoming,
                active,
                threshold_pct,
            } => write!(
                f,
                "suspicious snapshot: {incoming} incoming channels is below {threshold_pct}% of {active} active channels"
            ),
            Self::InvalidSetting { key, reason } => {
                write!(f, "invalid setting {key}: {reason}")
            }
        }
    }
}

impl std::error::Error for StorageError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Self::Sqlite(err) => Some(err),
            Self::Io(err) => Some(err),
            _ => None,
        }
    }
}

impl From<rusqlite::Error> for StorageError {
    fn from(err: rusqlite::Error) -> Self {
        Self::Sqlite(err)
    }
}

impl From<std::io::Error> for StorageError {
    fn from(err: std::io::Error) -> Self {
        Self::Io(err)
    }
}

impl From<serde_json::Error> for StorageError {
    fn from(_: serde_json::Error) -> Self {
        Self::Validation("invalid JSON".to_string())
    }
}
