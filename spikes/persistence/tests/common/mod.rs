#![allow(dead_code)]

use std::path::PathBuf;

use tempfile::TempDir;
use tivirust_storage_spike::{
    CryptoContext, DesktopKeyHost, LATEST_VERSION, RefreshOptions, RefreshReport, SnapshotEntry,
    Source, SourceInput, bootstrap_keys, create_source, open_and_migrate, refresh_channels,
};

pub const T0: i64 = 1_800_000_000;
pub const T1: i64 = 1_800_000_060;
pub const T2: i64 = 1_800_000_120;
pub const DAY: i64 = 86_400;

pub fn open_fresh(dir: &TempDir, file: &str) -> (rusqlite::Connection, PathBuf) {
    let path = dir.path().join(file);
    let (conn, report) = open_and_migrate(&path, T0).expect("open_and_migrate");
    assert_eq!(report.to_version, LATEST_VERSION);
    (conn, path)
}

pub fn bootstrap<'a>(conn: &rusqlite::Connection, host: &'a DesktopKeyHost) -> CryptoContext<'a> {
    bootstrap_keys(conn, host, T0).expect("bootstrap_keys");
    CryptoContext::load(conn, host).expect("CryptoContext::load")
}

pub fn m3u_source(conn: &rusqlite::Connection, crypto: &CryptoContext<'_>) -> Source {
    create_source(
        conn,
        crypto,
        &SourceInput::M3u {
            name: "Demo M3U sintética",
            url: tivirust_storage_spike::dataset::DEMO_SOURCE_URL,
        },
        T0,
    )
    .expect("create_source")
}

pub fn entry(name: &str, group: Option<&str>, tvg: Option<&str>, url: &str) -> SnapshotEntry {
    SnapshotEntry::new(name, group, tvg, None, url, None)
}

pub fn refresh(
    conn: &rusqlite::Connection,
    crypto: &CryptoContext<'_>,
    source_id: i64,
    entries: &[SnapshotEntry],
    now: i64,
) -> RefreshReport {
    refresh_channels(conn, crypto, source_id, entries, &RefreshOptions::new(now))
        .expect("refresh_channels")
}
