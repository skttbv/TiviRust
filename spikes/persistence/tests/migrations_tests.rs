mod common;

use std::collections::BTreeSet;

use common::{T0, bootstrap, entry, m3u_source, open_fresh, refresh};
use rusqlite::{Connection, params};
use tivirust_storage_spike::migrations::{APPLICATION_ID, configure_connection, quick_check};
use tivirust_storage_spike::{
    LATEST_VERSION, MIGRATIONS, Migration, MigrationOptions, Purpose, StorageError, checksum_sql,
    migrate, migrate_with, open_and_migrate, open_existing,
};

fn open_v1(dir: &tempfile::TempDir, file: &str) -> (Connection, std::path::PathBuf) {
    let path = dir.path().join(file);
    let conn = Connection::open(&path).expect("open raw");
    configure_connection(&conn).expect("configure");
    let report = migrate_with(&conn, &path, &MIGRATIONS[..1], &MigrationOptions::new(T0))
        .expect("v1 migration");
    assert_eq!(report.to_version, 1);
    (conn, path)
}

fn table_names(conn: &Connection) -> Vec<String> {
    let mut stmt = conn
        .prepare("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
        .expect("prepare");
    let rows = stmt
        .query_map([], |row| row.get::<_, String>(0))
        .expect("query");
    rows.map(|row| row.expect("row")).collect()
}

#[test]
fn fresh_database_has_full_v1_schema_and_latest_version() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "fresh.db");

    let tables = table_names(&conn);
    assert_eq!(tables.len(), 18, "expected 18 tables, got {tables:?}");
    let expected: BTreeSet<&str> = [
        "channel_aliases",
        "channel_epg_links",
        "channels",
        "crypto_keys",
        "epg_channels",
        "epg_programs",
        "epg_sources",
        "favorites",
        "groups",
        "meta",
        "refresh_runs",
        "schema_migrations",
        "secret_envelopes",
        "secret_purposes",
        "settings",
        "source_epg_sources",
        "sources",
        "watch_history",
    ]
    .into_iter()
    .collect();
    assert_eq!(
        tables.iter().map(String::as_str).collect::<BTreeSet<_>>(),
        expected
    );

    let non_strict: i64 = conn
        .query_row(
            "SELECT count(*) FROM pragma_table_list WHERE schema = 'main' AND name NOT LIKE 'sqlite_%' AND strict = 0",
            [],
            |row| row.get(0),
        )
        .expect("table_list");
    assert_eq!(non_strict, 0, "every user table must be STRICT");

    let user_version: i64 = conn
        .query_row("PRAGMA user_version", [], |row| row.get(0))
        .expect("user_version");
    assert_eq!(user_version, LATEST_VERSION);
    let app_id: i64 = conn
        .query_row("PRAGMA application_id", [], |row| row.get(0))
        .expect("application_id");
    assert_eq!(app_id, APPLICATION_ID);
    assert_eq!(quick_check(&conn).expect("quick_check"), "ok");
    assert_eq!(foreign_key_violations(&conn), 0);

    let foreign_keys: i64 = conn
        .query_row("PRAGMA foreign_keys", [], |row| row.get(0))
        .expect("foreign_keys");
    assert_eq!(foreign_keys, 1);
    let journal_mode: String = conn
        .query_row("PRAGMA journal_mode", [], |row| row.get(0))
        .expect("journal_mode");
    assert_eq!(journal_mode.to_ascii_lowercase(), "wal");
    let trusted: i64 = conn
        .query_row("PRAGMA trusted_schema", [], |row| row.get(0))
        .expect("trusted_schema");
    assert_eq!(trusted, 0);

    let migration_rows: Vec<(i64, String, String, String)> = {
        let mut stmt = conn
            .prepare("SELECT version, name, checksum, app_version FROM schema_migrations ORDER BY version")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| {
                Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?))
            })
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(migration_rows.len(), 2);
    assert_eq!(migration_rows[0].0, 1);
    assert_eq!(migration_rows[0].1, "0001_init");
    assert_eq!(migration_rows[0].2, checksum_sql(MIGRATIONS[0].sql));
    assert_eq!(migration_rows[0].2.len(), 64);
    assert_eq!(migration_rows[1].0, 2);
    assert_eq!(migration_rows[1].1, "0002_channel_sort_name");
    assert_eq!(migration_rows[1].2, checksum_sql(MIGRATIONS[1].sql));
    assert_eq!(migration_rows[1].3, "0.1.0");

    let purposes: Vec<String> = {
        let mut stmt = conn
            .prepare("SELECT purpose FROM secret_purposes ORDER BY purpose")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| row.get::<_, String>(0))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    let mut expected_purposes: Vec<&str> = Purpose::ALL
        .iter()
        .map(|purpose| purpose.as_str())
        .collect();
    expected_purposes.sort_unstable();
    assert_eq!(purposes, expected_purposes);

    let meta_rows: Vec<(String, String)> = {
        let mut stmt = conn
            .prepare("SELECT key, value FROM meta ORDER BY key")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert!(meta_rows.contains(&("identity.version".to_string(), "1".to_string())));
    assert!(meta_rows.contains(&("next_channel_id".to_string(), "1".to_string())));
    assert!(meta_rows.contains(&("next_source_id".to_string(), "1".to_string())));

    let expected_indexes = [
        "crypto_keys_one_active_per_usage",
        "secret_envelopes_nonce_uq",
        "secret_envelopes_by_key",
        "channels_stream_key_uq",
        "channels_active_order",
        "channels_active_by_group",
        "channels_active_by_name",
        "channels_by_source_all",
        "channels_by_tvg_id",
        "channels_by_url_fp",
        "channels_by_last_seen_refresh",
        "channel_aliases_lookup",
        "source_epg_sources_by_epg",
        "epg_channels_by_name",
        "epg_programs_window",
        "epg_programs_by_stop",
        "channel_epg_links_by_epg_channel",
        "watch_history_recent",
        "refresh_runs_by_source",
        "refresh_runs_by_epg_source",
        "channels_active_by_sort",
    ];
    for index in expected_indexes {
        let found: i64 = conn
            .query_row(
                "SELECT count(*) FROM sqlite_master WHERE type = 'index' AND name = ?1",
                [index],
                |row| row.get(0),
            )
            .expect("index lookup");
        assert_eq!(found, 1, "missing index {index}");
    }
}

fn foreign_key_violations(conn: &Connection) -> usize {
    let mut stmt = conn.prepare("PRAGMA foreign_key_check").expect("fk check");
    let rows = stmt.query_map([], |_| Ok(())).expect("fk rows");
    rows.count()
}

#[test]
fn v1_then_v2_upgrade_creates_verified_backup_and_preserves_data() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, path) = open_v1(&dir, "upgrade.db");
    assert_eq!(table_names(&conn).len(), 18);

    let host = tivirust_storage_spike::DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = m3u_source(&conn, &crypto);
    let entries = vec![
        entry(
            "Canal Demo Uno",
            Some("Noticias"),
            Some("n1"),
            "https://stream.demo.invalid/1.m3u8?token=DEMO_TOKEN_U1",
        ),
        entry(
            "Canal Demo Dos",
            Some("Noticias"),
            Some("n2"),
            "https://stream.demo.invalid/2.m3u8?token=DEMO_TOKEN_U2",
        ),
        entry(
            "Canal Demo Tres",
            Some("Cine"),
            Some("n3"),
            "https://stream.demo.invalid/3.m3u8?token=DEMO_TOKEN_U3",
        ),
    ];
    let report = refresh(&conn, &crypto, source.id, &entries, T0);
    assert_eq!(report.channels_created, 3);
    tivirust_storage_spike::toggle_favorite(&conn, 2, T0).expect("favorite");

    let opts = MigrationOptions::new(T0 + 10);
    let report = migrate(&conn, &path, &opts).expect("upgrade");
    assert_eq!(report.from_version, 1);
    assert_eq!(report.to_version, 2);
    assert_eq!(report.applied, vec![2]);
    let backup = report.backup_path.expect("backup path");
    assert!(backup.exists(), "backup must exist next to the database");
    assert_eq!(
        backup,
        tivirust_storage_spike::migrations::backup_file_path(&path, 1)
    );

    // Backup: readable, verified, still at v1 and with the pre-migration data.
    {
        let backup_conn =
            Connection::open_with_flags(&backup, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY)
                .expect("open backup");
        let backup_version: i64 = backup_conn
            .query_row("PRAGMA user_version", [], |row| row.get(0))
            .expect("backup version");
        assert_eq!(backup_version, 1);
        let backup_channels: i64 = backup_conn
            .query_row("SELECT count(*) FROM channels", [], |row| row.get(0))
            .expect("backup channels");
        assert_eq!(backup_channels, 3);
        let backup_favorite: i64 = backup_conn
            .query_row(
                "SELECT count(*) FROM favorites WHERE channel_id = 2",
                [],
                |row| row.get(0),
            )
            .expect("backup favorite");
        assert_eq!(backup_favorite, 1);
        let backup_has_sort_name: i64 = backup_conn
            .query_row(
                "SELECT count(*) FROM pragma_table_info('channels') WHERE name = 'sort_name'",
                [],
                |row| row.get(0),
            )
            .expect("backup column");
        assert_eq!(backup_has_sort_name, 0);
    }

    // Main database migrated and intact.
    assert_eq!(quick_check(&conn).expect("quick_check"), "ok");
    let user_version: i64 = conn
        .query_row("PRAGMA user_version", [], |row| row.get(0))
        .expect("user_version");
    assert_eq!(user_version, 2);
    let channels: i64 = conn
        .query_row("SELECT count(*) FROM channels", [], |row| row.get(0))
        .expect("channels");
    assert_eq!(channels, 3);
    let favorites: i64 = conn
        .query_row(
            "SELECT count(*) FROM favorites WHERE channel_id = 2",
            [],
            |row| row.get(0),
        )
        .expect("favorites");
    assert_eq!(favorites, 1);
    let not_backfilled: i64 = conn
        .query_row(
            "SELECT count(*) FROM channels WHERE sort_name IS NULL OR sort_name <> name_key",
            [],
            |row| row.get(0),
        )
        .expect("backfill");
    assert_eq!(not_backfilled, 0);
    let migration_rows: i64 = conn
        .query_row("SELECT count(*) FROM schema_migrations", [], |row| {
            row.get(0)
        })
        .expect("migrations");
    assert_eq!(migration_rows, 2);
    assert_eq!(foreign_key_violations(&conn), 0);

    // A second migrate is a no-op and does not create another backup.
    let again = migrate(&conn, &path, &opts).expect("idempotent migrate");
    assert!(again.applied.is_empty());
    assert_eq!(again.to_version, 2);
    assert!(again.backup_path.is_none());

    drop(conn);
    // Hot path: opening the migrated database succeeds and checks headers/checksums.
    let reopened = open_existing(&path).expect("open_existing");
    let channels: i64 = reopened
        .query_row("SELECT count(*) FROM channels", [], |row| row.get(0))
        .expect("channels");
    assert_eq!(channels, 3);
}

#[test]
fn checksum_or_name_mismatch_is_rejected_before_touching_data() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, path) = open_v1(&dir, "checksum.db");
    let tampered = [
        Migration {
            version: 1,
            name: "0001_init",
            app_version: "0.1.0",
            sql: "-- edited after being applied\nSELECT 1;",
        },
        MIGRATIONS[1],
    ];
    let err = migrate_with(&conn, &path, &tampered, &MigrationOptions::new(T0)).unwrap_err();
    match err {
        StorageError::MigrationChecksumMismatch { version, .. } => assert_eq!(version, 1),
        other => panic!("expected checksum mismatch, got {other:?}"),
    }
    let user_version: i64 = conn
        .query_row("PRAGMA user_version", [], |row| row.get(0))
        .expect("user_version");
    assert_eq!(user_version, 1);
    let rows: i64 = conn
        .query_row("SELECT count(*) FROM schema_migrations", [], |row| {
            row.get(0)
        })
        .expect("rows");
    assert_eq!(rows, 1);

    // Name-only mismatch with intact SQL is also rejected.
    let renamed = [
        Migration {
            version: 1,
            name: "0001_renamed",
            app_version: "0.1.0",
            sql: MIGRATIONS[0].sql,
        },
        MIGRATIONS[1],
    ];
    let err = migrate_with(&conn, &path, &renamed, &MigrationOptions::new(T0)).unwrap_err();
    assert!(matches!(
        err,
        StorageError::MigrationChecksumMismatch { version: 1, .. }
    ));
}

#[test]
fn downgrade_and_foreign_database_are_rejected_without_writes() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, path) = open_v1(&dir, "future.db");
    conn.pragma_update(None, "user_version", 99)
        .expect("set future version");
    let err = migrate(&conn, &path, &MigrationOptions::new(T0)).unwrap_err();
    match err {
        StorageError::SchemaTooNew { found, supported } => {
            assert_eq!(found, 99);
            assert_eq!(supported, LATEST_VERSION);
        }
        other => panic!("expected SchemaTooNew, got {other:?}"),
    }
    let user_version: i64 = conn
        .query_row("PRAGMA user_version", [], |row| row.get(0))
        .expect("user_version");
    assert_eq!(user_version, 99, "downgrade guard must not write");
    let migration_rows: i64 = conn
        .query_row("SELECT count(*) FROM schema_migrations", [], |row| {
            row.get(0)
        })
        .expect("rows");
    assert_eq!(migration_rows, 1);
    drop(conn);

    // Foreign application_id.
    let foreign_path = dir.path().join("foreign.db");
    {
        let foreign = Connection::open(&foreign_path).expect("open foreign");
        foreign
            .execute_batch("CREATE TABLE someone_else (id INTEGER PRIMARY KEY, value TEXT);")
            .expect("create");
        foreign
            .pragma_update(None, "application_id", 12_345)
            .expect("app id");
    }
    let err = open_and_migrate(&foreign_path, T0).unwrap_err();
    assert!(matches!(err, StorageError::NotATiviRustDatabase));
    {
        let foreign = Connection::open(&foreign_path).expect("open foreign");
        let tables = table_names(&foreign);
        assert_eq!(tables, vec!["someone_else".to_string()]);
        let version: i64 = foreign
            .query_row("PRAGMA user_version", [], |row| row.get(0))
            .expect("version");
        assert_eq!(version, 0);
    }

    // application_id 0 with tables present is not adopted either.
    let unmarked_path = dir.path().join("unmarked.db");
    {
        let unmarked = Connection::open(&unmarked_path).expect("open unmarked");
        unmarked
            .execute_batch("CREATE TABLE stray (id INTEGER PRIMARY KEY);")
            .expect("create");
    }
    let err = open_and_migrate(&unmarked_path, T0).unwrap_err();
    assert!(matches!(err, StorageError::NotATiviRustDatabase));

    // schema_migrations mirror disagreement.
    let (conn, _) = open_v1(&dir, "mismatch.db");
    conn.pragma_update(None, "user_version", 2)
        .expect("bump only mirror");
    let err = migrate(
        &conn,
        &dir.path().join("mismatch.db"),
        &MigrationOptions::new(T0),
    )
    .unwrap_err();
    assert!(matches!(
        err,
        StorageError::SchemaStateMismatch {
            user_version: 2,
            migrations_max: Some(1)
        }
    ));
}

#[test]
fn failing_migration_rolls_back_and_retry_succeeds() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, path) = open_v1(&dir, "rollback.db");
    let host = tivirust_storage_spike::DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = m3u_source(&conn, &crypto);
    let entries = vec![
        entry(
            "Canal Demo Uno",
            Some("Noticias"),
            Some("n1"),
            "https://stream.demo.invalid/1.m3u8?token=DEMO_TOKEN_R1",
        ),
        entry(
            "Canal Demo Dos",
            Some("Noticias"),
            Some("n2"),
            "https://stream.demo.invalid/2.m3u8?token=DEMO_TOKEN_R2",
        ),
    ];
    refresh(&conn, &crypto, source.id, &entries, T0);
    let favorites_before: i64 = conn
        .query_row("SELECT count(*) FROM channels", [], |row| row.get(0))
        .expect("channels");

    let broken = [
        MIGRATIONS[0],
        Migration {
            version: 2,
            name: "0002_broken",
            app_version: "test",
            sql: "ALTER TABLE channels ADD COLUMN broken TEXT; INSERT INTO table_that_does_not_exist (value) VALUES (1);",
        },
    ];
    let err = migrate_with(&conn, &path, &broken, &MigrationOptions::new(T0 + 5)).unwrap_err();
    match err {
        StorageError::MigrationFailed { version, .. } => assert_eq!(version, 2),
        other => panic!("expected MigrationFailed, got {other:?}"),
    }
    let user_version: i64 = conn
        .query_row("PRAGMA user_version", [], |row| row.get(0))
        .expect("user_version");
    assert_eq!(
        user_version, 1,
        "failed migration must roll back user_version"
    );
    let has_broken: i64 = conn
        .query_row(
            "SELECT count(*) FROM pragma_table_info('channels') WHERE name = 'broken'",
            [],
            |row| row.get(0),
        )
        .expect("table_info");
    assert_eq!(has_broken, 0, "DDL of the failed migration must roll back");
    let rows: i64 = conn
        .query_row("SELECT count(*) FROM schema_migrations", [], |row| {
            row.get(0)
        })
        .expect("rows");
    assert_eq!(rows, 1);
    let channels: i64 = conn
        .query_row("SELECT count(*) FROM channels", [], |row| row.get(0))
        .expect("channels");
    assert_eq!(channels, favorites_before);
    let backup = tivirust_storage_spike::migrations::backup_file_path(&path, 1);
    assert!(
        backup.exists(),
        "the failed run must keep the verified backup"
    );

    // Retry with the real migration succeeds.
    let report = migrate(&conn, &path, &MigrationOptions::new(T0 + 10)).expect("retry");
    assert_eq!(report.applied, vec![2]);
    assert_eq!(report.to_version, 2);
    let channels: i64 = conn
        .query_row("SELECT count(*) FROM channels", [], |row| row.get(0))
        .expect("channels");
    assert_eq!(channels, favorites_before);
    assert_eq!(quick_check(&conn).expect("quick_check"), "ok");
}

#[test]
fn open_existing_requires_current_schema_and_valid_application_id() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (_conn, path) = open_v1(&dir, "old.db");
    let err = open_existing(&path).unwrap_err();
    assert!(matches!(
        err,
        StorageError::MigrationRequired {
            user_version: 1,
            latest: 2
        }
    ));

    let (conn, fresh_path) = open_fresh(&dir, "current.db");
    drop(conn);
    let conn = open_existing(&fresh_path).expect("hot open");
    let version: i64 = conn
        .query_row("PRAGMA user_version", [], |row| row.get(0))
        .expect("version");
    assert_eq!(version, LATEST_VERSION);
}

#[test]
fn check_and_fk_constraints_reject_invalid_rows() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "checks.db");
    let host = tivirust_storage_spike::DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = m3u_source(&conn, &crypto);

    // Xtream requires username/password; M3U forbids them.
    let xtream_without_creds = conn.execute(
        "UPDATE sources SET kind = 'xtream' WHERE id = ?1",
        [source.id],
    );
    assert!(
        xtream_without_creds.is_err(),
        "xtream without credentials must fail"
    );
    let m3u_with_creds = conn.execute(
        "UPDATE sources SET username_secret_id = url_secret_id, password_secret_id = url_secret_id WHERE id = ?1",
        [source.id],
    );
    assert!(m3u_with_creds.is_err(), "M3U with credentials must fail");
    let host_with_path = conn.execute(
        "UPDATE sources SET display_host = 'host/path' WHERE id = ?1",
        [source.id],
    );
    assert!(host_with_path.is_err(), "display_host with '/' must fail");
    let host_with_userinfo = conn.execute(
        "UPDATE sources SET display_host = 'user@host' WHERE id = ?1",
        [source.id],
    );
    assert!(
        host_with_userinfo.is_err(),
        "display_host with '@' must fail"
    );

    // Favorites require an existing channel (FK).
    let orphan_favorite = conn.execute(
        "INSERT INTO favorites (channel_id, created_at_utc) VALUES (999999, ?1)",
        [T0],
    );
    assert!(orphan_favorite.is_err(), "favorite FK must be enforced");

    // EPG source + channel for program constraints.
    let epg_source = tivirust_storage_spike::create_epg_source(
        &conn,
        &crypto,
        "EPG Demo",
        "https://epg.demo.invalid/x.xml?token=DEMO_EPG_TOKEN_01",
        T0,
    )
    .expect("epg source");
    conn.execute(
        "INSERT INTO epg_channels (id, epg_source_id, epg_id, display_name, display_name_key, first_seen_at_utc, last_seen_at_utc) VALUES (1, ?1, 'epg.one', 'Uno', 'uno', ?2, ?2)",
        params![epg_source.id, T0],
    )
    .expect("insert epg channel");
    let bad_program = conn.execute(
        "INSERT INTO epg_programs (epg_channel_id, start_utc, stop_utc, title) VALUES (1, 100, 100, 'bad')",
        [],
    );
    assert!(
        bad_program.is_err(),
        "stop_utc must be greater than start_utc"
    );
    let bad_json = conn.execute(
        "INSERT INTO epg_programs (epg_channel_id, start_utc, stop_utc, title, extra_json) VALUES (1, 100, 200, 'bad', 'not json')",
        [],
    );
    assert!(bad_json.is_err(), "extra_json must be valid JSON");
    let good_json = conn.execute(
        "INSERT INTO epg_programs (epg_channel_id, start_utc, stop_utc, title, extra_json) VALUES (1, 100, 200, 'ok', '{\"lang\":\"es\"}')",
        [],
    );
    assert!(
        good_json.is_ok(),
        "valid extra_json must be accepted: {good_json:?}"
    );

    // Envelope invariants.
    let bad_nonce = conn.execute(
        "INSERT INTO secret_envelopes (purpose, envelope_version, key_id, nonce, ciphertext, created_at_utc, updated_at_utc) VALUES ('source.url', 1, ?1, X'0102', X'00112233445566778899AABBCCDDEEFF', ?2, ?2)",
        params!["env-1", T0],
    );
    assert!(bad_nonce.is_err(), "short nonce must be rejected");
    let bad_version = conn.execute(
        "INSERT INTO secret_envelopes (purpose, envelope_version, key_id, nonce, ciphertext, created_at_utc, updated_at_utc) VALUES ('source.url', 2, ?1, X'0102030405060708090A0B0C', X'00112233445566778899AABBCCDDEEFF', ?2, ?2)",
        params!["env-1", T0],
    );
    assert!(
        bad_version.is_err(),
        "envelope_version != 1 must be rejected"
    );
    let bad_purpose = conn.execute(
        "INSERT INTO secret_envelopes (purpose, envelope_version, key_id, nonce, ciphertext, created_at_utc, updated_at_utc) VALUES ('not.a.purpose', 1, ?1, X'0102030405060708090A0B0C', X'00112233445566778899AABBCCDDEEFF', ?2, ?2)",
        params!["env-1", T0],
    );
    assert!(bad_purpose.is_err(), "unknown purpose must be rejected");

    // Settings CHECK: invalid JSON and oversize values.
    let bad_setting = conn.execute(
        "INSERT INTO settings (key, value_json, updated_at_utc) VALUES ('ui.theme', 'not json', ?1)",
        [T0],
    );
    assert!(bad_setting.is_err());
    let long_value = format!("\"{}\"", "x".repeat(70_000));
    let long_setting = conn.execute(
        "INSERT INTO settings (key, value_json, updated_at_utc) VALUES ('ui.theme', ?1, ?2)",
        params![long_value, T0],
    );
    assert!(long_setting.is_err());
}
