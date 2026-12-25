//! Versioned migration runner: `schema_migrations` + `PRAGMA user_version`.
//!
//! Own runner (the annex notes `rusqlite_migration` 2.9 is incompatible with rusqlite 0.44).
//! Each pending migration runs in its own `BEGIN IMMEDIATE` transaction; before migrating an
//! existing database a consistent `VACUUM INTO` backup is created and verified (`quick_check`,
//! `user_version`, `application_id`). Checksums are SHA-256 of the immutable SQL text.
//!
//! Scope of this spike: rollback on failure, checksum/name verification, downgrade guard,
//! foreign `application_id` guard, backup creation/verification and post-migration
//! `quick_check`. Automatic restore from backup after a failed `quick_check` is **not**
//! implemented here; the verified backup is kept next to the database for an explicit
//! recovery step (declared limitation in README).

use std::fmt::Write as _;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::Duration;

use rusqlite::{
    Connection, OpenFlags, OptionalExtension, Transaction, TransactionBehavior, params,
};
use sha2::{Digest, Sha256};

use crate::error::StorageError;

/// `PRAGMA application_id` value: ASCII "TVRS" (0x54565253).
pub const APPLICATION_ID: i64 = 0x5456_5253;
/// Latest schema version compiled into this crate.
pub const LATEST_VERSION: i64 = 2;

/// One immutable migration step.
#[derive(Debug, Clone, Copy)]
pub struct Migration {
    /// Monotonic schema version (`PRAGMA user_version`).
    pub version: i64,
    /// Immutable name recorded in `schema_migrations`.
    pub name: &'static str,
    /// App version that introduced the migration.
    pub app_version: &'static str,
    /// SQL text applied as a single transaction; must not contain `BEGIN`/`COMMIT`/PRAGMAs.
    pub sql: &'static str,
}

/// Compiled migrations, in order. A published migration must never be edited.
pub const MIGRATIONS: &[Migration] = &[
    Migration {
        version: 1,
        name: "0001_init",
        app_version: "0.1.0",
        sql: include_str!("../migrations/0001_init.sql"),
    },
    Migration {
        version: 2,
        name: "0002_channel_sort_name",
        app_version: "0.1.0",
        sql: include_str!("../migrations/0002_channel_sort_name.sql"),
    },
];

/// Bootstrap table of the runner; created before migration 1 and not part of its SQL.
const BOOTSTRAP_SCHEMA_SQL: &str = "
CREATE TABLE IF NOT EXISTS schema_migrations (
    version        INTEGER PRIMARY KEY NOT NULL CHECK (version >= 1),
    name           TEXT NOT NULL CHECK (length(trim(name)) > 0),
    checksum       TEXT NOT NULL CHECK (length(checksum) = 64),
    applied_at_utc INTEGER NOT NULL,
    app_version    TEXT NOT NULL
) STRICT;
";

/// Options for one migration run.
#[derive(Debug, Clone, Copy)]
pub struct MigrationOptions {
    /// Create and verify a `VACUUM INTO` backup before migrating an existing database.
    pub backup: bool,
    /// Run `PRAGMA quick_check` before (existing DB) and after each applied migration.
    pub quick_check: bool,
    /// Logical timestamp (epoch UTC seconds) recorded in `schema_migrations`.
    pub now_utc: i64,
}

impl MigrationOptions {
    /// Defaults: backup on, quick_check on.
    pub fn new(now_utc: i64) -> Self {
        Self {
            backup: true,
            quick_check: true,
            now_utc,
        }
    }
}

/// Outcome of a migration run.
#[derive(Debug, Clone)]
pub struct MigrationReport {
    /// Schema version before running.
    pub from_version: i64,
    /// Schema version after running.
    pub to_version: i64,
    /// Versions applied in this run, in order.
    pub applied: Vec<i64>,
    /// Verified pre-migration backup, when one was created.
    pub backup_path: Option<PathBuf>,
}

/// Hex-encoded SHA-256 of the exact migration SQL bytes.
pub fn checksum_sql(sql: &str) -> String {
    let digest = Sha256::digest(sql.as_bytes());
    let mut out = String::with_capacity(64);
    for byte in digest {
        let _ = write!(&mut out, "{byte:02x}");
    }
    out
}

/// Opens (creating if needed) a database, configures PRAGMAs and runs pending migrations.
///
/// After migration the connection is left with `synchronous=NORMAL`, WAL, foreign keys on,
/// `trusted_schema=OFF` and a 5 s busy timeout.
pub fn open_and_migrate(
    path: &Path,
    now_utc: i64,
) -> Result<(Connection, MigrationReport), StorageError> {
    let conn = Connection::open(path)?;
    conn.busy_timeout(Duration::from_millis(5000))?;
    guard_foreign_or_future(&conn)?;
    configure_connection(&conn)?;
    let report = migrate_with(&conn, path, MIGRATIONS, &MigrationOptions::new(now_utc))?;
    conn.pragma_update(None, "synchronous", "NORMAL")?;
    Ok((conn, report))
}

/// Opens an existing, up-to-date TiviRust database on the hot path (no migration, no backup,
/// no `quick_check`). Verifies `application_id`, `user_version` and recorded checksums.
pub fn open_existing(path: &Path) -> Result<Connection, StorageError> {
    let flags = OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_NO_MUTEX;
    let conn = Connection::open_with_flags(path, flags)?;
    conn.busy_timeout(Duration::from_millis(5000))?;
    let app_id: i64 = conn.query_row("PRAGMA application_id", [], |row| row.get(0))?;
    if app_id != APPLICATION_ID {
        return Err(StorageError::NotATiviRustDatabase);
    }
    configure_connection(&conn)?;
    conn.pragma_update(None, "synchronous", "NORMAL")?;
    let user_version = verify_applied(&conn, MIGRATIONS)?;
    if user_version != LATEST_VERSION {
        return Err(StorageError::MigrationRequired {
            user_version,
            latest: LATEST_VERSION,
        });
    }
    Ok(conn)
}

/// Applies pending compiled migrations to an open connection.
pub fn migrate(
    conn: &Connection,
    db_path: &Path,
    opts: &MigrationOptions,
) -> Result<MigrationReport, StorageError> {
    migrate_with(conn, db_path, MIGRATIONS, opts)
}

/// Applies pending migrations from an explicit list (tests inject failing or altered lists).
pub fn migrate_with(
    conn: &Connection,
    db_path: &Path,
    migrations: &[Migration],
    opts: &MigrationOptions,
) -> Result<MigrationReport, StorageError> {
    conn.pragma_update(None, "synchronous", "FULL")?;
    let result = migrate_inner(conn, db_path, migrations, opts);
    let _ = conn.pragma_update(None, "synchronous", "NORMAL");
    result
}

/// Runtime PRAGMAs required by the annex for every connection.
pub fn configure_connection(conn: &Connection) -> Result<(), StorageError> {
    conn.pragma_update(None, "foreign_keys", "ON")?;
    conn.pragma_update(None, "trusted_schema", "OFF")?;
    let mode: String = conn.query_row("PRAGMA journal_mode=WAL", [], |row| row.get(0))?;
    if !mode.eq_ignore_ascii_case("wal") {
        return Err(StorageError::Validation(format!(
            "could not enable WAL journal mode (got {mode})"
        )));
    }
    Ok(())
}

/// Runs `PRAGMA quick_check` and returns `Ok(())` only when SQLite reports `ok`.
pub fn quick_check(conn: &Connection) -> Result<String, StorageError> {
    let status: String = conn.query_row("PRAGMA quick_check", [], |row| row.get(0))?;
    Ok(status)
}

fn quick_check_ok(conn: &Connection, context: &str) -> Result<(), StorageError> {
    let status = quick_check(conn)?;
    if status.eq_ignore_ascii_case("ok") {
        Ok(())
    } else {
        Err(StorageError::MigrationFailed {
            version: conn.query_row("PRAGMA user_version", [], |row| row.get(0))?,
            reason: format!("quick_check {context} returned: {status}"),
        })
    }
}

fn guard_foreign_or_future(conn: &Connection) -> Result<(), StorageError> {
    let app_id: i64 = conn.query_row("PRAGMA application_id", [], |row| row.get(0))?;
    if app_id != 0 && app_id != APPLICATION_ID {
        return Err(StorageError::NotATiviRustDatabase);
    }
    let user_version: i64 = conn.query_row("PRAGMA user_version", [], |row| row.get(0))?;
    if user_version > LATEST_VERSION {
        return Err(StorageError::SchemaTooNew {
            found: user_version,
            supported: LATEST_VERSION,
        });
    }
    Ok(())
}

fn migrate_inner(
    conn: &Connection,
    db_path: &Path,
    migrations: &[Migration],
    opts: &MigrationOptions,
) -> Result<MigrationReport, StorageError> {
    let mut previous = 0;
    for migration in migrations {
        if migration.version <= previous {
            return Err(StorageError::Validation(
                "migrations must be strictly ordered by version".to_string(),
            ));
        }
        previous = migration.version;
    }

    let app_id: i64 = conn.query_row("PRAGMA application_id", [], |row| row.get(0))?;
    let user_version: i64 = conn.query_row("PRAGMA user_version", [], |row| row.get(0))?;
    let other_objects: i64 = conn.query_row(
        "SELECT count(*) FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' AND name <> 'schema_migrations'",
        [],
        |row| row.get(0),
    )?;
    let fresh =
        user_version == 0 && other_objects == 0 && (app_id == 0 || app_id == APPLICATION_ID);

    let from_version = if fresh {
        0
    } else {
        if app_id != APPLICATION_ID {
            return Err(StorageError::NotATiviRustDatabase);
        }
        verify_applied(conn, migrations)?
    };

    let pending: Vec<&Migration> = migrations
        .iter()
        .filter(|migration| migration.version > from_version)
        .collect();
    let mut report = MigrationReport {
        from_version,
        to_version: from_version,
        applied: Vec::new(),
        backup_path: None,
    };
    if pending.is_empty() {
        return Ok(report);
    }

    if fresh {
        conn.pragma_update(None, "application_id", APPLICATION_ID)?;
        conn.execute_batch(BOOTSTRAP_SCHEMA_SQL)?;
    }

    if !fresh && opts.backup {
        let backup = backup_file_path(db_path, from_version);
        create_and_verify_backup(conn, &backup, from_version)?;
        report.backup_path = Some(backup);
    }

    if opts.quick_check && !fresh {
        quick_check_ok(conn, "before migration")?;
    }

    for migration in pending {
        let version = migration.version;
        let tx =
            Transaction::new_unchecked(conn, TransactionBehavior::Immediate).map_err(|err| {
                StorageError::MigrationFailed {
                    version,
                    reason: err.to_string(),
                }
            })?;
        let current: i64 = tx
            .query_row("PRAGMA user_version", [], |row| row.get(0))
            .map_err(|err| StorageError::MigrationFailed {
                version,
                reason: err.to_string(),
            })?;
        if current != version - 1 {
            return Err(StorageError::SchemaStateMismatch {
                user_version: current,
                migrations_max: Some(current),
            });
        }
        tx.execute_batch(migration.sql)
            .map_err(|err| StorageError::MigrationFailed {
                version,
                reason: err.to_string(),
            })?;
        tx.execute(
            "INSERT INTO schema_migrations (version, name, checksum, applied_at_utc, app_version) VALUES (?1, ?2, ?3, ?4, ?5)",
            params![
                version,
                migration.name,
                checksum_sql(migration.sql),
                opts.now_utc,
                migration.app_version
            ],
        )
        .map_err(|err| StorageError::MigrationFailed {
            version,
            reason: err.to_string(),
        })?;
        tx.pragma_update(None, "user_version", version)
            .map_err(|err| StorageError::MigrationFailed {
                version,
                reason: err.to_string(),
            })?;
        tx.commit().map_err(|err| StorageError::MigrationFailed {
            version,
            reason: err.to_string(),
        })?;
        if opts.quick_check {
            quick_check_ok(conn, "after migration")?;
        }
        report.applied.push(version);
        report.to_version = version;
    }
    Ok(report)
}

/// Verifies `schema_migrations` rows against the compiled list and mirrors `user_version`.
fn verify_applied(conn: &Connection, migrations: &[Migration]) -> Result<i64, StorageError> {
    let supported = migrations.iter().map(|m| m.version).max().unwrap_or(0);
    let user_version: i64 = conn.query_row("PRAGMA user_version", [], |row| row.get(0))?;
    if user_version > supported {
        return Err(StorageError::SchemaTooNew {
            found: user_version,
            supported,
        });
    }
    let has_table: i64 = conn.query_row(
        "SELECT count(*) FROM sqlite_master WHERE type = 'table' AND name = 'schema_migrations'",
        [],
        |row| row.get(0),
    )?;
    if has_table == 0 {
        return Err(StorageError::SchemaStateMismatch {
            user_version,
            migrations_max: None,
        });
    }
    let mut statement =
        conn.prepare("SELECT version, name, checksum FROM schema_migrations ORDER BY version")?;
    let rows: Vec<(i64, String, String)> = statement
        .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))?
        .collect::<Result<Vec<_>, _>>()?;
    if rows.is_empty() {
        return Err(StorageError::SchemaStateMismatch {
            user_version,
            migrations_max: None,
        });
    }
    let mut max_row = 0;
    for (version, name, checksum) in &rows {
        if *version > supported {
            return Err(StorageError::SchemaTooNew {
                found: *version,
                supported,
            });
        }
        max_row = *version;
        let Some(migration) = migrations.iter().find(|m| m.version == *version) else {
            return Err(StorageError::SchemaStateMismatch {
                user_version,
                migrations_max: Some(max_row),
            });
        };
        if migration.name != name || checksum_sql(migration.sql) != *checksum {
            return Err(StorageError::MigrationChecksumMismatch {
                version: *version,
                name: migration.name.to_string(),
            });
        }
    }
    if max_row != user_version {
        return Err(StorageError::SchemaStateMismatch {
            user_version,
            migrations_max: Some(max_row),
        });
    }
    Ok(user_version)
}

/// Path of the verified pre-migration backup: `<db>.backup-v<from_version>`.
pub fn backup_file_path(db_path: &Path, from_version: i64) -> PathBuf {
    PathBuf::from(format!(
        "{}.backup-v{from_version}",
        db_path.to_string_lossy()
    ))
}

fn create_and_verify_backup(
    conn: &Connection,
    backup_path: &Path,
    expected_version: i64,
) -> Result<(), StorageError> {
    if backup_path.exists() {
        fs::remove_file(backup_path).map_err(|err| StorageError::BackupFailed {
            reason: format!("cannot remove stale backup file: {err}"),
        })?;
    }
    let backup_str = backup_path
        .to_str()
        .ok_or_else(|| StorageError::BackupFailed {
            reason: "backup path is not valid UTF-8".to_string(),
        })?;
    conn.query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
        Ok((
            row.get::<_, i64>(0)?,
            row.get::<_, i64>(1)?,
            row.get::<_, i64>(2)?,
        ))
    })?;
    conn.execute("VACUUM INTO ?1", params![backup_str])
        .map_err(|err| StorageError::BackupFailed {
            reason: format!("VACUUM INTO failed: {err}"),
        })?;

    let backup = Connection::open_with_flags(
        backup_path,
        OpenFlags::SQLITE_OPEN_READ_ONLY | OpenFlags::SQLITE_OPEN_NO_MUTEX,
    )
    .map_err(|err| StorageError::BackupFailed {
        reason: format!("cannot open backup: {err}"),
    })?;
    let status: String = backup
        .query_row("PRAGMA quick_check", [], |row| row.get(0))
        .map_err(|err| StorageError::BackupFailed {
            reason: format!("quick_check on backup failed: {err}"),
        })?;
    if !status.eq_ignore_ascii_case("ok") {
        return Err(StorageError::BackupFailed {
            reason: format!("backup quick_check returned: {status}"),
        });
    }
    let backup_version: i64 = backup.query_row("PRAGMA user_version", [], |row| row.get(0))?;
    let backup_app_id: i64 = backup.query_row("PRAGMA application_id", [], |row| row.get(0))?;
    if backup_version != expected_version || backup_app_id != APPLICATION_ID {
        return Err(StorageError::BackupFailed {
            reason: format!(
                "backup header mismatch (user_version={backup_version}, application_id={backup_app_id})"
            ),
        });
    }
    Ok(())
}

/// Reads a `meta` value. Used by tests and maintenance helpers.
pub fn meta_value(conn: &Connection, key: &str) -> Result<Option<String>, StorageError> {
    let value = conn
        .query_row("SELECT value FROM meta WHERE key = ?1", [key], |row| {
            row.get::<_, String>(0)
        })
        .optional()?;
    Ok(value)
}
