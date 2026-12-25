//! # TiviRust storage spike (`tivirust-storage-spike`)
//!
//! **Desktop-only spike crate, not product code.** It validates, on macOS with 100 %
//! synthetic data (`.invalid`/`.test` hosts, fixed seed), the assumptions of
//! [ADR-0006](../../docs/adr/0006-persistence-and-credentials.md) and the evidence annex
//! `docs/spikes/persistence.md`:
//!
//! - embedded SQLite via `rusqlite` 0.44 (`bundled`), own migration runner with
//!   `schema_migrations` + `PRAGMA user_version`, checksums, pre-migration `VACUUM INTO`
//!   backup and `quick_check`;
//! - the full v1 DDL (18 tables, partial indexes, CHECK/FK constraints, `STRICT`) plus a
//!   synthetic v2 migration used to measure v1→v2 with 3.000 channels / 50.000 programs;
//! - field-level AES-256-GCM envelopes with contextual AAD, random 96-bit nonces, a
//!   **desktop test key host** (not Android Keystore), key-loss paths and rotation;
//! - channel identity rules (`identity.version = 1`): levels 1–9, mutual uniqueness,
//!   tombstones, aliases, suspicious-snapshot guard, favorites/history preservation and
//!   tombstone purge after 90 days without favorite/history;
//! - representative queries (list, guide window, search, favorites/recent, stream
//!   decryption), `EXPLAIN QUERY PLAN` evidence and a reproducible release benchmark.
//!
//! ## Not verified here
//!
//! Android/NDK cross-compilation, Android Keystore/StrongBox, TEE or hardware-backed keys,
//! Auto Backup / D2D, real TV performance, `cargo audit`/`cargo deny`, SQLCipher, and a real
//! Keystore-backed host key provider. The benchmark runs on the host CPU, not on a TV.
//!
//! All cryptography in this crate is exercised with [`crypto::DesktopKeyHost`], an in-memory
//! simulator whose KEK is an ordinary key in process memory. `keystore_alias` is `NULL`.
//! See `README.md` for the reproducible commands, raw results and limits.

#![forbid(unsafe_code)]
#![deny(clippy::unwrap_used, clippy::expect_used)]

pub mod crypto;
pub mod dataset;
pub mod error;
pub mod identity;
pub mod maintenance;
pub mod migrations;
pub mod normalize;
pub mod queries;
pub mod refresh;
pub mod secrets;
pub mod sources;
pub mod userdata;

pub use crypto::{
    Aad, DesktopKeyHost, EnvelopeKey, FingerprintKey, Purpose, SealedField, random_bytes,
};
pub use error::StorageError;
pub use identity::{
    AliasKind, Candidate, ChannelAlias, ExistingChannel, MatchPair, MatchResult, SnapshotEntry,
    match_channels, prepare_candidates,
};
pub use maintenance::{MaintenanceReport, RetentionPolicy, run_maintenance};
pub use migrations::{
    APPLICATION_ID, LATEST_VERSION, MIGRATIONS, Migration, MigrationOptions, MigrationReport,
    checksum_sql, migrate, migrate_with, open_and_migrate, open_existing,
};
pub use queries::{
    ChannelListRow, FavoriteRow, GuideRow, HistoryRow, ProgramRow, ResolvedStreamUrl, SearchRow,
};
pub use refresh::{
    EpgChannelInput, EpgLinkReport, EpgRefreshReport, ProgramInput, RefreshOptions, RefreshReport,
    TriggerKind, refresh_channels, refresh_epg, remap_epg_links,
};
pub use secrets::{
    BootstrapReport, CryptoContext, EnvelopeRotationReport, FingerprintRotationReport,
    bootstrap_keys, gc_orphan_secrets, rotate_envelope_key, rotate_fingerprint_key,
};
pub use sources::{
    EpgSource, EpgSourceDeletionReport, Source, SourceDeletionReport, SourceInput,
    assign_epg_source, create_epg_source, create_source, delete_epg_source, delete_source,
    display_host_from_url,
};
pub use userdata::{get_setting, record_watch, set_setting, toggle_favorite};
