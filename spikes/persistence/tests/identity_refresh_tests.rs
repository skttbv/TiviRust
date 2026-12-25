mod common;

use common::{DAY, T0, T1, T2, bootstrap, entry, m3u_source, open_fresh, refresh};
use tivirust_storage_spike::normalize::normalize_key;
use tivirust_storage_spike::{
    AliasKind, Candidate, ChannelAlias, ExistingChannel, FingerprintKey, RefreshOptions,
    SnapshotEntry, StorageError, match_channels, prepare_candidates, refresh_channels,
};

fn fp_key() -> FingerprintKey {
    FingerprintKey::from_bytes("fp-test", [0x11; 32])
}

fn url_fp(url: &str) -> [u8; 32] {
    fp_key().fingerprint(url).expect("fingerprint")
}

fn candidates(entries: &[SnapshotEntry]) -> Vec<Candidate> {
    prepare_candidates(entries, &fp_key()).expect("prepare_candidates")
}

fn existing_channel(
    id: i64,
    name: &str,
    group: &str,
    tvg: Option<&str>,
    url: &str,
    ordinal: i64,
) -> ExistingChannel {
    ExistingChannel {
        id,
        name_key: normalize_key(name),
        group_key: normalize_key(group),
        tvg_id: tvg.map(str::to_string),
        stream_key: None,
        url_fingerprint: url_fp(url),
        ordinal,
        removed: false,
        stream_url_secret_id: 0,
        logo_url_secret_id: None,
    }
}

fn tombstone(mut channel: ExistingChannel) -> ExistingChannel {
    channel.removed = true;
    channel
}

fn entry_at(name: &str, group: Option<&str>, tvg: Option<&str>, url: &str) -> SnapshotEntry {
    SnapshotEntry::new(name, group, tvg, None, url, None)
}

// ---------------------------------------------------------------------------
// Pure identity matching tests (no database)
// ---------------------------------------------------------------------------

#[test]
fn level_5_matches_unique_name_and_group_when_tvg_and_url_change() {
    let channels = vec![existing_channel(
        101,
        "Canal Demo",
        "Noticias",
        Some("news.one"),
        "https://s.demo.invalid/a",
        0,
    )];
    let candidates = candidates(&[entry_at(
        "Canal Demo",
        Some("Noticias"),
        Some("news.one.hd"),
        "https://s.demo.invalid/b",
    )]);
    let result = match_channels(&candidates, &channels, &[]);
    assert_eq!(result.pairs.len(), 1);
    assert_eq!(result.pairs[0].candidate, 0);
    assert_eq!(result.pairs[0].channel_id, 101);
    assert_eq!(result.pairs[0].level, 5);
    assert!(!result.pairs[0].revived);
    assert!(result.unmatched_candidates.is_empty());
    assert!(result.unmatched_active.is_empty());
}

#[test]
fn level_5_requires_mutual_uniqueness() {
    // One old channel, two candidates with the same name+group but different tvg/url:
    // 2x1 is ambiguous, so neither candidate may pair through level 5.
    let old = vec![existing_channel(
        1,
        "Canal Demo",
        "Noticias",
        Some("t1"),
        "https://s.demo.invalid/old",
        0,
    )];
    let two = candidates(&[
        entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("t2"),
            "https://s.demo.invalid/a",
        ),
        entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("t3"),
            "https://s.demo.invalid/b",
        ),
    ]);
    let result = match_channels(&two, &old, &[]);
    assert!(result.pairs.is_empty());
    assert_eq!(result.unmatched_candidates, vec![0, 1]);
    assert_eq!(result.unmatched_active, vec![1]);

    // Two old channels with the same name+group, one new candidate: 1x2 is ambiguous too.
    let two_old = vec![
        existing_channel(
            1,
            "Canal Demo",
            "Noticias",
            Some("t1"),
            "https://s.demo.invalid/a",
            0,
        ),
        existing_channel(
            2,
            "Canal Demo",
            "Noticias",
            Some("t2"),
            "https://s.demo.invalid/b",
            1,
        ),
    ];
    let one = candidates(&[entry_at(
        "Canal Demo",
        Some("Noticias"),
        Some("t3"),
        "https://s.demo.invalid/c",
    )]);
    let result = match_channels(&one, &two_old, &[]);
    assert!(result.pairs.is_empty());
    assert_eq!(result.unmatched_candidates, vec![0]);
    assert_eq!(result.unmatched_active, vec![1, 2]);

    // Ambiguous collision while the two old channels still match strongly by tvg_id:
    // a third candidate with the same name+group gets a new row, never one of the old ids.
    let snapshot = candidates(&[
        entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("t1"),
            "https://s.demo.invalid/a",
        ),
        entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("t2"),
            "https://s.demo.invalid/b",
        ),
        entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("t3"),
            "https://s.demo.invalid/c",
        ),
    ]);
    let result = match_channels(&snapshot, &two_old, &[]);
    assert_eq!(result.pairs.len(), 2);
    assert!(result.pairs.iter().all(|pair| pair.level == 2));
    assert_eq!(result.unmatched_candidates, vec![2]);
    assert!(result.unmatched_active.is_empty());
}

#[test]
fn rename_and_signal_change_levels() {
    let base = || {
        existing_channel(
            101,
            "Canal Demo",
            "Noticias",
            Some("news.one"),
            "https://s.demo.invalid/a",
            0,
        )
    };

    // Name only change -> level 2 (tvg_id).
    let result = match_channels(
        &candidates(&[entry_at(
            "Canal Demo HD",
            Some("Noticias"),
            Some("news.one"),
            "https://s.demo.invalid/a",
        )]),
        &[base()],
        &[],
    );
    assert_eq!(result.pairs[0].level, 2);
    assert_eq!(result.pairs[0].channel_id, 101);

    // tvg_id only change, same name+group -> level 5 (checked before url_fp level 7).
    let result = match_channels(
        &candidates(&[entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("news.one.hd"),
            "https://s.demo.invalid/a",
        )]),
        &[base()],
        &[],
    );
    assert_eq!(result.pairs[0].level, 5);

    // tvg_id + name change, same URL -> level 7 (url_fp 1:1).
    let result = match_channels(
        &candidates(&[entry_at(
            "Demo 2",
            Some("Noticias"),
            Some("n2"),
            "https://s.demo.invalid/a",
        )]),
        &[base()],
        &[],
    );
    assert_eq!(result.pairs[0].level, 7);

    // Group only change -> level 2 (tvg_id).
    let result = match_channels(
        &candidates(&[entry_at(
            "Canal Demo",
            Some("Informativos"),
            Some("news.one"),
            "https://s.demo.invalid/a",
        )]),
        &[base()],
        &[],
    );
    assert_eq!(result.pairs[0].level, 2);

    // Name + URL change with same tvg_id -> level 2.
    let result = match_channels(
        &candidates(&[entry_at(
            "Demo 2",
            Some("Noticias"),
            Some("news.one"),
            "https://s.demo.invalid/b",
        )]),
        &[base()],
        &[],
    );
    assert_eq!(result.pairs[0].level, 2);

    // Everything changes at once -> no match (new row + old tombstone).
    let result = match_channels(
        &candidates(&[entry_at(
            "Demo 2",
            Some("Informativos"),
            Some("n2"),
            "https://s.demo.invalid/b",
        )]),
        &[base()],
        &[],
    );
    assert!(result.pairs.is_empty());
    assert_eq!(result.unmatched_candidates, vec![0]);
    assert_eq!(result.unmatched_active, vec![101]);
}

#[test]
fn historical_aliases_only_match_through_level_8() {
    let old_url = "https://s.demo.invalid/old";
    let current_url = "https://s.demo.invalid/current";
    let candidate_url = "https://s.demo.invalid/candidate";

    // tvg_id alias: current tvg "news.two", historical alias "news.one".
    let channel = existing_channel(
        101,
        "Canal Demo",
        "Noticias",
        Some("news.two"),
        current_url,
        0,
    );
    let aliases = vec![ChannelAlias {
        channel_id: 101,
        kind: AliasKind::TvgId,
        value: b"news.one".to_vec(),
    }];
    let result = match_channels(
        &candidates(&[entry_at(
            "Demo 2",
            Some("Otro"),
            Some("news.one"),
            candidate_url,
        )]),
        &[channel.clone()],
        &aliases,
    );
    assert_eq!(result.pairs.len(), 1);
    assert_eq!(result.pairs[0].level, 8);
    assert_eq!(result.pairs[0].channel_id, 101);

    // name_group alias: old name+group stored as alias; candidate carries the old name+group
    // with a new tvg_id and URL while the channel's current name+group are different.
    let renamed = existing_channel(101, "Canal Nuevo", "Otro", Some("news.two"), current_url, 0);
    let aliases = vec![ChannelAlias {
        channel_id: 101,
        kind: AliasKind::NameGroup,
        value: tivirust_storage_spike::normalize::name_group_value("canal demo", "noticias"),
    }];
    let result = match_channels(
        &candidates(&[entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("otro"),
            candidate_url,
        )]),
        &[renamed],
        &aliases,
    );
    assert_eq!(result.pairs.len(), 1);
    assert_eq!(result.pairs[0].level, 8);
    let result = match_channels(
        &candidates(&[entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("otro"),
            candidate_url,
        )]),
        &[channel.clone()],
        &[],
    );
    assert_eq!(result.pairs.len(), 1);
    assert_eq!(result.pairs[0].level, 5);

    // url_fp alias: candidate brings back an old URL.
    let aliases = vec![ChannelAlias {
        channel_id: 101,
        kind: AliasKind::UrlFp,
        value: url_fp(old_url).to_vec(),
    }];
    let result = match_channels(
        &candidates(&[entry_at("Renombrado", Some("Otro"), None, old_url)]),
        &[channel],
        &aliases,
    );
    assert_eq!(result.pairs.len(), 1);
    assert_eq!(result.pairs[0].level, 8);
}

#[test]
fn tombstones_revive_only_with_strong_signals() {
    let base = || {
        tombstone(existing_channel(
            101,
            "Canal Demo",
            "Noticias",
            Some("news.one"),
            "https://s.demo.invalid/a",
            0,
        ))
    };

    // Strong tvg_id signal -> revived in phase B at level 2.
    let result = match_channels(
        &candidates(&[entry_at(
            "Nuevo Nombre",
            Some("Otro"),
            Some("news.one"),
            "https://s.demo.invalid/b",
        )]),
        &[base()],
        &[],
    );
    assert_eq!(result.pairs.len(), 1);
    assert!(result.pairs[0].revived);
    assert_eq!(result.pairs[0].channel_id, 101);
    assert_eq!(result.pairs[0].level, 2);

    // Strong URL fingerprint signal -> revived at level 7.
    let result = match_channels(
        &candidates(&[entry_at(
            "Nuevo Nombre",
            Some("Otro"),
            None,
            "https://s.demo.invalid/a",
        )]),
        &[base()],
        &[],
    );
    assert_eq!(result.pairs.len(), 1);
    assert!(result.pairs[0].revived);
    assert_eq!(result.pairs[0].level, 7);

    // Name + group only (no tvg_id, new URL): phase B must NOT revive a tombstone.
    let result = match_channels(
        &candidates(&[entry_at(
            "Canal Demo",
            Some("Noticias"),
            None,
            "https://s.demo.invalid/c",
        )]),
        &[base()],
        &[],
    );
    assert!(result.pairs.is_empty());
    assert_eq!(result.unmatched_candidates, vec![0]);
    assert!(result.unmatched_active.is_empty(), "already a tombstone");

    // A name_group alias is NOT a strong signal for tombstones.
    let aliases = vec![ChannelAlias {
        channel_id: 101,
        kind: AliasKind::NameGroup,
        value: tivirust_storage_spike::normalize::name_group_value("canal demo", "noticias"),
    }];
    let result = match_channels(
        &candidates(&[entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("other"),
            "https://s.demo.invalid/d",
        )]),
        &[base()],
        &aliases,
    );
    assert!(result.pairs.is_empty());

    // A tvg_id alias IS a strong signal for tombstones.
    let aliases = vec![ChannelAlias {
        channel_id: 101,
        kind: AliasKind::TvgId,
        value: b"old.tvg".to_vec(),
    }];
    let result = match_channels(
        &candidates(&[entry_at(
            "Canal Demo",
            Some("Noticias"),
            Some("old.tvg"),
            "https://s.demo.invalid/e",
        )]),
        &[base()],
        &aliases,
    );
    assert_eq!(result.pairs.len(), 1);
    assert!(result.pairs[0].revived);
    assert_eq!(result.pairs[0].level, 8);
}

#[test]
fn exact_duplicates_pair_by_occurrence_and_keep_existing_ids() {
    let old_two = vec![
        existing_channel(
            10,
            "Canal Dup",
            "Noticias",
            Some("dup"),
            "https://s.demo.invalid/dup",
            0,
        ),
        existing_channel(
            20,
            "Canal Dup",
            "Noticias",
            Some("dup"),
            "https://s.demo.invalid/dup",
            1,
        ),
    ];
    let three = candidates(&[
        entry_at(
            "Canal Dup",
            Some("Noticias"),
            Some("dup"),
            "https://s.demo.invalid/dup",
        ),
        entry_at(
            "Canal Dup",
            Some("Noticias"),
            Some("dup"),
            "https://s.demo.invalid/dup",
        ),
        entry_at(
            "Canal Dup",
            Some("Noticias"),
            Some("dup"),
            "https://s.demo.invalid/dup",
        ),
    ]);
    let result = match_channels(&three, &old_two, &[]);
    assert_eq!(result.pairs.len(), 2);
    assert!(result.pairs.iter().all(|pair| pair.level == 9));
    assert_eq!(result.pairs[0].channel_id, 10);
    assert_eq!(result.pairs[1].channel_id, 20);
    assert_eq!(result.unmatched_candidates, vec![2]);
    assert!(result.unmatched_active.is_empty());

    // Going from 2 old duplicates to 1 candidate: the extra old row is left unmatched
    // (to be tombstoned); the first one keeps its id through level 9.
    let one = candidates(&[entry_at(
        "Canal Dup",
        Some("Noticias"),
        Some("dup"),
        "https://s.demo.invalid/dup",
    )]);
    let result = match_channels(&one, &old_two, &[]);
    assert_eq!(result.pairs.len(), 1);
    assert_eq!(result.pairs[0].channel_id, 10);
    assert_eq!(result.pairs[0].level, 9);
    assert_eq!(result.unmatched_active, vec![20]);
}

#[test]
fn stream_key_is_level_1_and_duplicate_keys_are_nulled_after_first() {
    let entries = vec![
        SnapshotEntry::new(
            "Canal A",
            Some("G"),
            Some("t1"),
            Some(" 42 "),
            "https://s.demo.invalid/a",
            None,
        ),
        SnapshotEntry::new(
            "Canal B",
            Some("G"),
            Some("t2"),
            Some("42"),
            "https://s.demo.invalid/b",
            None,
        ),
    ];
    let prepared = candidates(&entries);
    assert_eq!(prepared[0].stream_key.as_deref(), Some("42"));
    assert_eq!(
        prepared[1].stream_key, None,
        "second duplicate stream_key is nulled"
    );

    let mut channel = existing_channel(
        7,
        "Viejo Nombre",
        "Otro",
        None,
        "https://s.demo.invalid/old",
        0,
    );
    channel.stream_key = Some("42".to_string());
    let candidate = candidates(&[SnapshotEntry::new(
        "Nuevo Nombre",
        Some("Nuevo"),
        Some("otro"),
        Some("42"),
        "https://s.demo.invalid/new",
        None,
    )]);
    let result = match_channels(&candidate, &[channel], &[]);
    assert_eq!(result.pairs.len(), 1);
    assert_eq!(result.pairs[0].level, 1);
    assert_eq!(result.pairs[0].channel_id, 7);
}

// ---------------------------------------------------------------------------
// Database-backed refresh tests
// ---------------------------------------------------------------------------

fn setup() -> (
    tempfile::TempDir,
    rusqlite::Connection,
    tivirust_storage_spike::DesktopKeyHost,
    tivirust_storage_spike::Source,
) {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "test.db");
    let host = tivirust_storage_spike::DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = m3u_source(&conn, &crypto);
    // Leak the borrowed crypto context by reading keys again inside each test; the returned
    // tuple carries the host so tests can rebuild `CryptoContext` cheaply.
    drop(crypto);
    (dir, conn, host, source)
}

fn crypto_for<'a>(
    conn: &rusqlite::Connection,
    host: &'a tivirust_storage_spike::DesktopKeyHost,
) -> tivirust_storage_spike::CryptoContext<'a> {
    tivirust_storage_spike::CryptoContext::load(conn, host).expect("crypto context")
}

fn channel_ids_by_name(conn: &rusqlite::Connection) -> Vec<(String, i64, Option<i64>)> {
    let mut stmt = conn
        .prepare("SELECT name, id, removed_at_utc FROM channels ORDER BY id")
        .expect("prepare");
    let rows = stmt
        .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
        .expect("query");
    rows.map(|row| row.expect("row")).collect()
}

fn alias_rows(conn: &rusqlite::Connection, channel_id: i64) -> Vec<(String, Vec<u8>)> {
    let mut stmt = conn
        .prepare(
            "SELECT kind, value FROM channel_aliases WHERE channel_id = ?1 ORDER BY kind, value",
        )
        .expect("prepare");
    let rows = stmt
        .query_map([channel_id], |row| Ok((row.get(0)?, row.get(1)?)))
        .expect("query");
    rows.map(|row| row.expect("row")).collect()
}

#[test]
fn idempotent_refresh_keeps_ids_favorites_and_history() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    let entries = vec![
        entry(
            "Canal Demo A",
            Some("Noticias"),
            Some("news.a"),
            "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_A1",
        ),
        entry(
            "Canal Demo B",
            Some("Noticias"),
            Some("news.b"),
            "https://stream.demo.invalid/b.m3u8?token=DEMO_TOKEN_B1",
        ),
        entry(
            "Canal Demo C",
            Some("Cine"),
            Some("cine.c"),
            "https://stream.demo.invalid/c.m3u8?token=DEMO_TOKEN_C1",
        ),
    ];
    let first = refresh(&conn, &crypto, source.id, &entries, T0);
    assert_eq!(first.channels_created, 3);
    assert_eq!(first.channels_updated, 0);
    assert_eq!(first.channels_revived, 0);
    assert_eq!(first.channels_removed, 0);
    let ids_before = channel_ids_by_name(&conn);
    assert_eq!(ids_before.len(), 3);
    assert!(ids_before.iter().all(|(_, _, removed)| removed.is_none()));

    let b_id = ids_before
        .iter()
        .find(|(name, _, _)| name == "Canal Demo B")
        .expect("b id")
        .1;
    assert!(tivirust_storage_spike::toggle_favorite(&conn, b_id, T0).expect("favorite"));
    tivirust_storage_spike::record_watch(&conn, b_id, T0).expect("watch");
    let favorites_before: i64 = conn
        .query_row("SELECT count(*) FROM favorites", [], |row| row.get(0))
        .expect("fav count");

    let second = refresh(&conn, &crypto, source.id, &entries, T1);
    assert_eq!(second.channels_seen, 3);
    assert_eq!(second.channels_created, 0);
    assert_eq!(second.channels_updated, 3);
    assert_eq!(second.channels_revived, 0);
    assert_eq!(second.channels_removed, 0);
    assert_eq!(channel_ids_by_name(&conn), ids_before);
    let favorites_after: i64 = conn
        .query_row("SELECT count(*) FROM favorites", [], |row| row.get(0))
        .expect("fav count");
    assert_eq!(favorites_after, favorites_before);
    let favorite_channel: i64 = conn
        .query_row("SELECT channel_id FROM favorites", [], |row| row.get(0))
        .expect("fav");
    assert_eq!(favorite_channel, b_id);
    let history_rows: i64 = conn
        .query_row("SELECT count(*) FROM watch_history", [], |row| row.get(0))
        .expect("hist");
    assert_eq!(history_rows, 1);
    let aliases: i64 = conn
        .query_row("SELECT count(*) FROM channel_aliases", [], |row| row.get(0))
        .expect("aliases");
    assert_eq!(aliases, 0, "no aliases when nothing changes");

    // Both runs are recorded as successful; source has last_ok_at_utc set.
    let runs: Vec<(String, i64, i64)> = {
        let mut stmt = conn
            .prepare(
                "SELECT outcome, channels_seen, channels_updated FROM refresh_runs ORDER BY id",
            )
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(runs.len(), 2);
    assert_eq!(runs[0], ("ok".to_string(), 3, 0));
    assert_eq!(runs[1], ("ok".to_string(), 3, 3));
    let last_ok: Option<i64> = conn
        .query_row(
            "SELECT last_ok_at_utc FROM sources WHERE id = ?1",
            [source.id],
            |row| row.get(0),
        )
        .expect("last_ok");
    assert_eq!(last_ok, Some(T1));
}

#[test]
fn rename_url_rotation_and_chained_alias_keep_the_same_id() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    let u1 = "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_V1";
    let u2 = "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_V2";
    let u3 = "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_V3";

    // T0: initial row.
    let first = refresh(
        &conn,
        &crypto,
        source.id,
        &[entry("Canal Demo", Some("Noticias"), Some("news.one"), u1)],
        T0,
    );
    assert_eq!(first.channels_created, 1);
    let original_id: i64 = conn
        .query_row("SELECT id FROM channels", [], |row| row.get(0))
        .expect("id");
    tivirust_storage_spike::toggle_favorite(&conn, original_id, T0).expect("favorite");
    tivirust_storage_spike::record_watch(&conn, original_id, T0).expect("watch");

    // T1: name + URL change, same tvg_id -> level 2; aliases name_group + url_fp recorded.
    let second = refresh(
        &conn,
        &crypto,
        source.id,
        &[entry(
            "Canal Demo HD",
            Some("Noticias"),
            Some("news.one"),
            u2,
        )],
        T1,
    );
    assert_eq!(second.channels_updated, 1);
    assert_eq!(second.channels_created, 0);
    let id_after_rename: i64 = conn
        .query_row("SELECT id FROM channels", [], |row| row.get(0))
        .expect("id");
    assert_eq!(id_after_rename, original_id);
    let aliases = alias_rows(&conn, original_id);
    let kinds: Vec<&str> = aliases.iter().map(|(kind, _)| kind.as_str()).collect();
    assert_eq!(kinds, vec!["name_group", "url_fp"]);

    // T2: tvg_id + name + group change, same URL -> level 7; tvg_id alias recorded.
    let third = refresh(
        &conn,
        &crypto,
        source.id,
        &[entry("Demo 2", Some("Informativos"), Some("news.two"), u2)],
        T2,
    );
    assert_eq!(third.channels_updated, 1);
    assert_eq!(third.channels_created, 0);
    let id_after_tvg: i64 = conn
        .query_row("SELECT id FROM channels", [], |row| row.get(0))
        .expect("id");
    assert_eq!(id_after_tvg, original_id);
    let aliases = alias_rows(&conn, original_id);
    assert!(
        aliases
            .iter()
            .any(|(kind, value)| kind == "tvg_id" && value == b"news.one")
    );

    // T3: back to the old tvg_id, with new URL + new name + new group -> alias level 8.
    let fourth = refresh(
        &conn,
        &crypto,
        source.id,
        &[entry(
            "Canal Demo Renacido",
            Some("Otro"),
            Some("news.one"),
            u3,
        )],
        T2 + 60,
    );
    assert_eq!(fourth.channels_updated, 1);
    assert_eq!(fourth.channels_created, 0);
    assert_eq!(fourth.channels_removed, 0);
    let ids = channel_ids_by_name(&conn);
    assert_eq!(ids.len(), 1);
    assert_eq!(ids[0].1, original_id);

    // Favorite and history stayed on the stable id the whole time.
    let favorite_channel: i64 = conn
        .query_row("SELECT channel_id FROM favorites", [], |row| row.get(0))
        .expect("fav");
    assert_eq!(favorite_channel, original_id);
    let history_channel: i64 = conn
        .query_row("SELECT channel_id FROM watch_history", [], |row| row.get(0))
        .expect("hist");
    assert_eq!(history_channel, original_id);
}

#[test]
fn ambiguous_collision_creates_new_row_and_does_not_move_favorites() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    let a = entry(
        "Canal Duplicado",
        Some("Noticias"),
        Some("dup.a"),
        "https://stream.demo.invalid/dup-a.m3u8?token=DEMO_TOKEN_DUPA",
    );
    let b = entry(
        "Canal Duplicado",
        Some("Noticias"),
        Some("dup.b"),
        "https://stream.demo.invalid/dup-b.m3u8?token=DEMO_TOKEN_DUPB",
    );
    refresh(&conn, &crypto, source.id, &[a.clone(), b.clone()], T0);
    let ids = channel_ids_by_name(&conn);
    assert_eq!(ids.len(), 2);
    let a_id = ids[0].1;
    assert!(tivirust_storage_spike::toggle_favorite(&conn, a_id, T0).expect("favorite A"));

    // Third channel with the same name+group but new tvg_id and URL: level 5 is ambiguous
    // for the two old channels, which still match by tvg_id; the third becomes a new row.
    let c = entry(
        "Canal Duplicado",
        Some("Noticias"),
        Some("dup.c"),
        "https://stream.demo.invalid/dup-c.m3u8?token=DEMO_TOKEN_DUPC",
    );
    let report = refresh(&conn, &crypto, source.id, &[a, b, c], T1);
    assert_eq!(report.channels_created, 1);
    assert_eq!(report.channels_updated, 2);
    assert_eq!(report.channels_removed, 0);
    let ids = channel_ids_by_name(&conn);
    assert_eq!(ids.len(), 3);
    let favorite_channel: i64 = conn
        .query_row("SELECT channel_id FROM favorites", [], |row| row.get(0))
        .expect("fav");
    assert_eq!(
        favorite_channel, a_id,
        "favorite must not move to the new row"
    );
    let c_row: (i64, String, i64) = conn
        .query_row(
            "SELECT id, tvg_id, ordinal FROM channels WHERE tvg_id = 'dup.c'",
            [],
            |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
        )
        .expect("c row");
    assert_eq!(c_row.1, "dup.c");
    assert_eq!(c_row.2, 2);
    let c_id = c_row.0;
    assert_ne!(c_id, a_id);
    assert_eq!(
        ids.iter()
            .filter(|(_, _, removed)| removed.is_none())
            .count(),
        3
    );
}

#[test]
fn complete_rename_creates_new_row_and_keeps_old_favorite_on_tombstone() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    refresh(
        &conn,
        &crypto,
        source.id,
        &[entry(
            "Canal Original",
            Some("Noticias"),
            Some("orig.1"),
            "https://stream.demo.invalid/orig.m3u8?token=DEMO_TOKEN_ORIG1",
        )],
        T0,
    );
    let old_id: i64 = conn
        .query_row("SELECT id FROM channels", [], |row| row.get(0))
        .expect("old id");
    tivirust_storage_spike::toggle_favorite(&conn, old_id, T0).expect("favorite");

    // Everything changes at once: new row + old tombstone; favorite is not transferred.
    let report = refresh(
        &conn,
        &crypto,
        source.id,
        &[entry(
            "Canal Nuevo",
            Some("Cine"),
            Some("nuevo.1"),
            "https://stream.demo.invalid/nuevo.m3u8?token=DEMO_TOKEN_NUEVO1",
        )],
        T1,
    );
    assert_eq!(report.channels_created, 1);
    assert_eq!(report.channels_updated, 0);
    assert_eq!(report.channels_removed, 1);
    assert_eq!(report.channels_revived, 0);

    let rows = channel_ids_by_name(&conn);
    assert_eq!(rows.len(), 2);
    let old_row = rows
        .iter()
        .find(|(_, id, _)| *id == old_id)
        .expect("old row");
    assert!(old_row.2.is_some(), "old channel must be a tombstone");
    let new_row = rows
        .iter()
        .find(|(_, id, _)| *id != old_id)
        .expect("new row");
    assert!(new_row.2.is_none());
    assert!(new_row.1 > old_id);
    let favorite_channel: i64 = conn
        .query_row("SELECT channel_id FROM favorites", [], |row| row.get(0))
        .expect("fav");
    assert_eq!(favorite_channel, old_id);
    let active: i64 =
        tivirust_storage_spike::queries::count_active_channels(&conn, source.id).expect("active");
    assert_eq!(active, 1);
}

#[test]
fn tombstone_revival_uses_strong_signals_only() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    let a = entry(
        "Canal Alfa",
        Some("Noticias"),
        Some("alfa.1"),
        "https://stream.demo.invalid/alfa.m3u8?token=DEMO_TOKEN_ALFA1",
    );
    let b = entry(
        "Canal Beta",
        Some("Cine"),
        Some("beta.1"),
        "https://stream.demo.invalid/beta.m3u8?token=DEMO_TOKEN_BETA1",
    );
    refresh(&conn, &crypto, source.id, &[a.clone(), b.clone()], T0);
    let ids = channel_ids_by_name(&conn);
    let a_id = ids
        .iter()
        .find(|(name, _, _)| name == "Canal Alfa")
        .expect("a")
        .1;
    tivirust_storage_spike::toggle_favorite(&conn, a_id, T0).expect("favorite");

    // A disappears -> tombstone, favorite untouched.
    let gone = refresh(&conn, &crypto, source.id, &[b.clone()], T1);
    assert_eq!(gone.channels_removed, 1);
    assert_eq!(gone.channels_updated, 1);
    let a_row: (Option<i64>, i64) = conn
        .query_row(
            "SELECT removed_at_utc, last_seen_at_utc FROM channels WHERE id = ?1",
            [a_id],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .expect("a row");
    assert_eq!(a_row, (Some(T1), T0));
    let favorite_channel: i64 = conn
        .query_row("SELECT channel_id FROM favorites", [], |row| row.get(0))
        .expect("fav");
    assert_eq!(favorite_channel, a_id);

    // Reappears with the same tvg_id but a new name and URL -> revived by level 2 (phase B).
    let revived = refresh(
        &conn,
        &crypto,
        source.id,
        &[
            b.clone(),
            entry(
                "Canal Alfa Renacido",
                Some("Otro"),
                Some("alfa.1"),
                "https://stream.demo.invalid/alfa2.m3u8?token=DEMO_TOKEN_ALFA2",
            ),
        ],
        T2,
    );
    assert_eq!(revived.channels_revived, 1);
    assert_eq!(revived.channels_created, 0);
    assert_eq!(revived.channels_removed, 0);
    let a_row: (Option<i64>, String) = conn
        .query_row(
            "SELECT removed_at_utc, name FROM channels WHERE id = ?1",
            [a_id],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .expect("a row");
    assert_eq!(a_row, (None, "Canal Alfa Renacido".to_string()));
    let favorite_channel: i64 = conn
        .query_row("SELECT channel_id FROM favorites", [], |row| row.get(0))
        .expect("fav");
    assert_eq!(favorite_channel, a_id);

    // Disappears again, then only name+group come back (no tvg_id, new URL): no revival.
    let gone_again = refresh(&conn, &crypto, source.id, &[b.clone()], T2 + 60);
    assert_eq!(gone_again.channels_removed, 1);
    let name_only = refresh(
        &conn,
        &crypto,
        source.id,
        &[
            b,
            entry(
                "Canal Alfa Renacido",
                Some("Otro"),
                None,
                "https://stream.demo.invalid/alfa3.m3u8?token=DEMO_TOKEN_ALFA3",
            ),
        ],
        T2 + 120,
    );
    assert_eq!(name_only.channels_created, 1);
    assert_eq!(name_only.channels_revived, 0);
    let old_row: Option<i64> = conn
        .query_row(
            "SELECT removed_at_utc FROM channels WHERE id = ?1",
            [a_id],
            |row| row.get(0),
        )
        .expect("old row");
    assert!(old_row.is_some(), "original row must stay a tombstone");
    let favorite_channel: i64 = conn
        .query_row("SELECT channel_id FROM favorites", [], |row| row.get(0))
        .expect("fav");
    assert_eq!(favorite_channel, a_id);
    let active: i64 =
        tivirust_storage_spike::queries::count_active_channels(&conn, source.id).expect("active");
    assert_eq!(active, 2);
}

#[test]
fn group_keys_stay_consistent_and_groups_are_not_pruned() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    refresh(
        &conn,
        &crypto,
        source.id,
        &[
            entry(
                "Canal Uno",
                Some("Noticias"),
                Some("n1"),
                "https://stream.demo.invalid/1.m3u8?token=DEMO_TOKEN_G1",
            ),
            entry(
                "Canal Dos",
                Some("Cine"),
                Some("n2"),
                "https://stream.demo.invalid/2.m3u8?token=DEMO_TOKEN_G2",
            ),
            entry(
                "Canal Tres",
                None,
                Some("n3"),
                "https://stream.demo.invalid/3.m3u8?token=DEMO_TOKEN_G3",
            ),
        ],
        T0,
    );
    let group_rows: Vec<(i64, String, i64)> = {
        let mut stmt = conn
            .prepare("SELECT id, name, source_id FROM groups ORDER BY id")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(group_rows.len(), 2);
    assert!(group_rows.iter().all(|(_, _, s)| *s == source.id));
    let noticias_id = group_rows
        .iter()
        .find(|(_, name, _)| name == "Noticias")
        .expect("noticias")
        .0;
    let movie_id = group_rows
        .iter()
        .find(|(_, name, _)| name == "Cine")
        .expect("cine")
        .0;

    // Move channel 1 to Cine and rename the group display name; empty group -> NULL group_id.
    refresh(
        &conn,
        &crypto,
        source.id,
        &[
            entry(
                "Canal Uno",
                Some("Cine"),
                Some("n1"),
                "https://stream.demo.invalid/1.m3u8?token=DEMO_TOKEN_G1",
            ),
            entry(
                "Canal Dos",
                Some("Cine"),
                Some("n2"),
                "https://stream.demo.invalid/2.m3u8?token=DEMO_TOKEN_G2",
            ),
            entry(
                "Canal Tres",
                None,
                Some("n3"),
                "https://stream.demo.invalid/3.m3u8?token=DEMO_TOKEN_G3",
            ),
        ],
        T1,
    );
    let rows: Vec<(String, Option<i64>, String, Option<i64>)> = {
        let mut stmt = conn
            .prepare("SELECT name, group_id, group_key, id FROM channels ORDER BY ordinal")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| {
                Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?))
            })
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(rows[0].1, Some(movie_id));
    assert_eq!(rows[0].2, "cine");
    assert_eq!(rows[1].1, Some(movie_id));
    assert_eq!(rows[1].2, "cine");
    assert_eq!(rows[2].1, None);
    assert_eq!(rows[2].2, "");

    // The Noticias group still exists even though no active channel uses it.
    let noticias_count: i64 = conn
        .query_row(
            "SELECT count(*) FROM groups WHERE id = ?1",
            [noticias_id],
            |row| row.get(0),
        )
        .expect("count");
    assert_eq!(noticias_count, 1);
    // Every non-null group_id belongs to the same source as the channel.
    let mismatched: i64 = conn
        .query_row(
            "SELECT count(*) FROM channels c JOIN groups g ON g.id = c.group_id WHERE c.source_id <> g.source_id",
            [],
            |row| row.get(0),
        )
        .expect("mismatch");
    assert_eq!(mismatched, 0);
}

#[test]
fn xtream_stream_key_change_level_5_and_duplicate_stream_keys() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "xtream.db");
    let host = tivirust_storage_spike::DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = tivirust_storage_spike::create_source(
        &conn,
        &crypto,
        &tivirust_storage_spike::SourceInput::Xtream {
            name: "Demo Xtream sintética",
            url: "https://xtream.demo.invalid:8443/player_api.php?username=DEMO_USER_XTREAM_01&password=DEMO_PASS_XTREAM_01",
            username: "DEMO_USER_XTREAM_01",
            password: "DEMO_PASS_XTREAM_01",
        },
        T0,
    )
    .expect("create xtream source");
    assert_eq!(source.kind, "xtream");
    assert!(source.username_secret_id.is_some());
    assert!(source.password_secret_id.is_some());
    assert_eq!(
        source.display_host.as_deref(),
        Some("xtream.demo.invalid:8443")
    );

    let e = |name: &str, group: &str, tvg: Option<&str>, stream_key: Option<&str>, url: &str| {
        SnapshotEntry::new(name, Some(group), tvg, stream_key, url, None)
    };
    let first = refresh(
        &conn,
        &crypto,
        source.id,
        &[
            e(
                "Canal X1",
                "Noticias",
                Some("x.1"),
                Some("42"),
                "https://xtream.demo.invalid/live/demo/42.m3u8?token=DEMO_TOKEN_X1",
            ),
            e(
                "Canal X2",
                "Noticias",
                Some("x.2"),
                Some("99"),
                "https://xtream.demo.invalid/live/demo/99.m3u8?token=DEMO_TOKEN_X2",
            ),
            e(
                "Canal X3",
                "Cine",
                Some("x.3"),
                Some("42"),
                "https://xtream.demo.invalid/live/demo/42b.m3u8?token=DEMO_TOKEN_X3",
            ),
        ],
        T0,
    );
    assert_eq!(first.channels_created, 3);
    let stream_keys: Vec<(String, Option<String>)> = {
        let mut stmt = conn
            .prepare("SELECT name, stream_key FROM channels ORDER BY ordinal")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(stream_keys[0].1.as_deref(), Some("42"));
    assert_eq!(stream_keys[1].1.as_deref(), Some("99"));
    assert_eq!(
        stream_keys[2].1, None,
        "repeated stream_id among active channels -> NULL"
    );

    // stream_id changes, name+group stay: level 5 keeps the same id and updates stream_key.
    let x1_id: i64 = conn
        .query_row(
            "SELECT id FROM channels WHERE name = 'Canal X1'",
            [],
            |row| row.get(0),
        )
        .expect("x1");
    let second = refresh(
        &conn,
        &crypto,
        source.id,
        &[
            e(
                "Canal X1",
                "Noticias",
                None,
                Some("77"),
                "https://xtream.demo.invalid/live/demo/77.m3u8?token=DEMO_TOKEN_X1B",
            ),
            e(
                "Canal X2",
                "Noticias",
                Some("x.2"),
                Some("99"),
                "https://xtream.demo.invalid/live/demo/99.m3u8?token=DEMO_TOKEN_X2",
            ),
            e(
                "Canal X3",
                "Cine",
                Some("x.3"),
                None,
                "https://xtream.demo.invalid/live/demo/42b.m3u8?token=DEMO_TOKEN_X3",
            ),
        ],
        T1,
    );
    assert_eq!(second.channels_created, 0);
    assert_eq!(second.channels_updated, 3);
    let x1_row: (i64, Option<String>) = conn
        .query_row(
            "SELECT id, stream_key FROM channels WHERE stream_key = '77'",
            [],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .expect("x1 row");
    assert_eq!(x1_row.0, x1_id);
}

#[test]
fn stream_key_swap_between_active_channels_does_not_violate_partial_unique_index() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "swap.db");
    let host = tivirust_storage_spike::DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = tivirust_storage_spike::create_source(
        &conn,
        &crypto,
        &tivirust_storage_spike::SourceInput::Xtream {
            name: "Demo Xtream swap",
            url: "https://xtream.demo.invalid/player",
            username: "DEMO_USER_XTREAM_02",
            password: "DEMO_PASS_XTREAM_02",
        },
        T0,
    )
    .expect("source");
    let e = |name: &str, group: &str, tvg: &str, stream_key: &str, url: &str| {
        SnapshotEntry::new(name, Some(group), Some(tvg), Some(stream_key), url, None)
    };
    refresh(
        &conn,
        &crypto,
        source.id,
        &[
            e(
                "Canal A",
                "G",
                "t1",
                "42",
                "https://xtream.demo.invalid/a.m3u8?token=DEMO_TOKEN_SWAP_A",
            ),
            e(
                "Canal B",
                "G",
                "t2",
                "99",
                "https://xtream.demo.invalid/b.m3u8?token=DEMO_TOKEN_SWAP_B",
            ),
        ],
        T0,
    );
    // Swap stream_key and tvg_id; level 1 pairs by stream_key, so each candidate follows
    // its stream_key to a row whose key is changing at the same time.
    let report = refresh(
        &conn,
        &crypto,
        source.id,
        &[
            e(
                "Canal A",
                "G",
                "t1",
                "99",
                "https://xtream.demo.invalid/a.m3u8?token=DEMO_TOKEN_SWAP_A",
            ),
            e(
                "Canal B",
                "G",
                "t2",
                "42",
                "https://xtream.demo.invalid/b.m3u8?token=DEMO_TOKEN_SWAP_B",
            ),
        ],
        T1,
    );
    assert_eq!(report.channels_created, 0);
    assert_eq!(report.channels_removed, 0);
    assert_eq!(report.channels_updated, 2);
    let rows: Vec<(String, Option<String>, Option<String>)> = {
        let mut stmt = conn
            .prepare("SELECT name, tvg_id, stream_key FROM channels ORDER BY stream_key")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(rows.len(), 2);
    assert_eq!(
        rows[0],
        (
            "Canal B".to_string(),
            Some("t2".to_string()),
            Some("42".to_string())
        )
    );
    assert_eq!(
        rows[1],
        (
            "Canal A".to_string(),
            Some("t1".to_string()),
            Some("99".to_string())
        )
    );
    assert_eq!(
        tivirust_storage_spike::queries::count_active_channels(&conn, source.id).expect("active"),
        2
    );
}

#[test]
fn tombstone_stream_key_does_not_block_an_active_channel_with_the_same_key() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "partial-index.db");
    let host = tivirust_storage_spike::DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = tivirust_storage_spike::create_source(
        &conn,
        &crypto,
        &tivirust_storage_spike::SourceInput::Xtream {
            name: "Demo Xtream partial",
            url: "https://xtream.demo.invalid/player",
            username: "DEMO_USER_XTREAM_03",
            password: "DEMO_PASS_XTREAM_03",
        },
        T0,
    )
    .expect("source");
    let e = |name: &str, tvg: &str, stream_key: &str, url: &str| {
        SnapshotEntry::new(name, Some("G"), Some(tvg), Some(stream_key), url, None)
    };
    refresh(
        &conn,
        &crypto,
        source.id,
        &[
            e(
                "Canal A",
                "t1",
                "42",
                "https://xtream.demo.invalid/a.m3u8?token=DEMO_TOKEN_PA",
            ),
            e(
                "Canal B",
                "t2",
                "99",
                "https://xtream.demo.invalid/b.m3u8?token=DEMO_TOKEN_PB",
            ),
        ],
        T0,
    );
    let ids: Vec<(String, i64)> = {
        let mut stmt = conn
            .prepare("SELECT name, id FROM channels ORDER BY id")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    let a_id = ids[0].1;
    let b_id = ids[1].1;
    // A disappears: tombstone keeps stream_key 42 (only active rows are in the unique index).
    let gone = refresh(
        &conn,
        &crypto,
        source.id,
        &[e(
            "Canal B",
            "t2",
            "99",
            "https://xtream.demo.invalid/b.m3u8?token=DEMO_TOKEN_PB",
        )],
        T1,
    );
    assert_eq!(gone.channels_removed, 1);
    let a_key: Option<String> = conn
        .query_row(
            "SELECT stream_key FROM channels WHERE id = ?1",
            [a_id],
            |row| row.get(0),
        )
        .expect("a key");
    assert_eq!(a_key.as_deref(), Some("42"));

    // Raw update: active B can take stream_key 42 while tombstone A keeps 42.
    conn.execute(
        "UPDATE channels SET stream_key = '42' WHERE id = ?1",
        [b_id],
    )
    .expect("partial unique index allows active + tombstone share");
    // B refresh keeps working; candidate carries stream_key 42 and matches B (level 1), A stays tombstone.
    let report = refresh(
        &conn,
        &crypto,
        source.id,
        &[e(
            "Canal B",
            "t2",
            "42",
            "https://xtream.demo.invalid/b.m3u8?token=DEMO_TOKEN_PB",
        )],
        T2,
    );
    assert_eq!(report.channels_updated, 1);
    assert_eq!(report.channels_removed, 0);
    let active: i64 =
        tivirust_storage_spike::queries::count_active_channels(&conn, source.id).expect("active");
    assert_eq!(active, 1);
    let a_removed: Option<i64> = conn
        .query_row(
            "SELECT removed_at_utc FROM channels WHERE id = ?1",
            [a_id],
            |row| row.get(0),
        )
        .expect("a removed");
    assert!(a_removed.is_some());
}

#[test]
fn suspicious_snapshot_guard_aborts_without_touching_channels() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    let base = vec![
        entry(
            "Canal A",
            Some("G"),
            Some("a"),
            "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_SGA",
        ),
        entry(
            "Canal B",
            Some("G"),
            Some("b"),
            "https://stream.demo.invalid/b.m3u8?token=DEMO_TOKEN_SGB",
        ),
        entry(
            "Canal C",
            Some("G"),
            Some("c"),
            "https://stream.demo.invalid/c.m3u8?token=DEMO_TOKEN_SGC",
        ),
        entry(
            "Canal D",
            Some("G"),
            Some("d"),
            "https://stream.demo.invalid/d.m3u8?token=DEMO_TOKEN_SGD",
        ),
    ];
    refresh(&conn, &crypto, source.id, &base, T0);
    let a_id: i64 = conn
        .query_row("SELECT id FROM channels WHERE tvg_id = 'a'", [], |row| {
            row.get(0)
        })
        .expect("a");
    tivirust_storage_spike::toggle_favorite(&conn, a_id, T0).expect("favorite");
    let names_before = channel_ids_by_name(&conn);

    // 1 of 4 active channels (< 50 %) -> rejected.
    let err = refresh_channels(
        &conn,
        &crypto,
        source.id,
        &base[..1],
        &RefreshOptions::new(T1),
    )
    .unwrap_err();
    match err {
        StorageError::SuspiciousSnapshot {
            incoming,
            active,
            threshold_pct,
        } => {
            assert_eq!(incoming, 1);
            assert_eq!(active, 4);
            assert_eq!(threshold_pct, 50);
        }
        other => panic!("expected SuspiciousSnapshot, got {other:?}"),
    }
    assert_eq!(
        channel_ids_by_name(&conn),
        names_before,
        "guard must not modify channels"
    );
    assert_eq!(
        tivirust_storage_spike::queries::count_active_channels(&conn, source.id).expect("active"),
        4
    );
    let favorite_channel: i64 = conn
        .query_row("SELECT channel_id FROM favorites", [], |row| row.get(0))
        .expect("fav");
    assert_eq!(favorite_channel, a_id);
    let last_run: (Option<String>, Option<i64>, Option<String>) = conn
        .query_row(
            "SELECT outcome, finished_at_utc, error_code FROM refresh_runs ORDER BY id DESC LIMIT 1",
            [],
            |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
        )
        .expect("run");
    assert_eq!(
        last_run,
        (
            Some("failed".to_string()),
            Some(T1),
            Some("suspicious_snapshot".to_string())
        )
    );
    let source_error: Option<String> = conn
        .query_row(
            "SELECT last_error_code FROM sources WHERE id = ?1",
            [source.id],
            |row| row.get(0),
        )
        .expect("err");
    assert_eq!(source_error.as_deref(), Some("suspicious_snapshot"));

    // 2 of 4 active channels is exactly 50 %: allowed.
    let half = refresh(&conn, &crypto, source.id, &base[..2], T2);
    assert_eq!(half.channels_updated, 2);
    assert_eq!(half.channels_removed, 2);
    assert_eq!(
        tivirust_storage_spike::queries::count_active_channels(&conn, source.id).expect("active"),
        2
    );

    // Explicit confirmation allows a smaller snapshot (1 of 2).
    let mut opts = RefreshOptions::new(T2 + 60);
    opts.allow_suspicious_snapshot = true;
    let confirmed =
        refresh_channels(&conn, &crypto, source.id, &base[..1], &opts).expect("confirmed");
    assert_eq!(confirmed.channels_updated, 1);
    assert_eq!(confirmed.channels_removed, 1);
    assert_eq!(
        tivirust_storage_spike::queries::count_active_channels(&conn, source.id).expect("active"),
        1
    );
}

#[test]
fn initial_import_is_never_flagged_as_suspicious() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    let report = refresh(
        &conn,
        &crypto,
        source.id,
        &[entry(
            "Canal Único",
            Some("G"),
            Some("u"),
            "https://stream.demo.invalid/u.m3u8?token=DEMO_TOKEN_U1",
        )],
        T0,
    );
    assert_eq!(report.channels_created, 1);
}

#[test]
fn purge_retains_tombstones_with_favorite_or_history_and_respects_90_days() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    let mk = |name: &str, tvg: &str, token: &str| {
        SnapshotEntry::new(
            name,
            Some("G"),
            Some(tvg),
            None,
            &format!("https://stream.demo.invalid/{tvg}.m3u8?token=DEMO_TOKEN_{token}"),
            Some(&format!(
                "https://cdn.demo.invalid/logos/{tvg}.png?token=DEMO_LOGO_{token}"
            )),
        )
    };
    let a = mk("Canal Alfa", "a", "TA");
    let b = mk("Canal Beta", "b", "TB");
    let c = mk("Canal Gamma", "c", "TC");
    let d = mk("Canal Delta", "d", "TD");
    let e = mk("Canal Épsilon", "e", "TE");
    refresh(
        &conn,
        &crypto,
        source.id,
        &[a, b.clone(), c.clone(), d.clone(), e.clone()],
        T0,
    );
    let id_of = |tvg: &str| -> i64 {
        conn.query_row("SELECT id FROM channels WHERE tvg_id = ?1", [tvg], |row| {
            row.get(0)
        })
        .expect("id")
    };
    let (a_id, b_id, c_id, d_id) = (id_of("a"), id_of("b"), id_of("c"), id_of("d"));
    tivirust_storage_spike::toggle_favorite(&conn, b_id, T0).expect("fav B");
    tivirust_storage_spike::record_watch(&conn, c_id, T0).expect("hist C");

    // T1: A, B, C disappear (last_seen T0); D and E remain. 2 of 5 is below the default
    // 50 % suspicious threshold, so the test confirms the snapshot explicitly.
    let mut drop_opts = RefreshOptions::new(T1);
    drop_opts.allow_suspicious_snapshot = true;
    refresh_channels(
        &conn,
        &crypto,
        source.id,
        &[d.clone(), e.clone()],
        &drop_opts,
    )
    .expect("T1");
    // T2: D disappears (last_seen T1); E remains (1 of 2 = 50 %, allowed).
    refresh(&conn, &crypto, source.id, &[e.clone()], T2);

    // Exactly 90 days after T0: A (no refs) is purged; B (favorite) and C (history) stay;
    // D (last seen T1) is only 89 days old at this point.
    let policy = tivirust_storage_spike::RetentionPolicy::default();
    let report =
        tivirust_storage_spike::run_maintenance(&conn, T0 + 90 * DAY, &policy).expect("maint 1");
    assert_eq!(report.tombstones_purged, 1);
    assert_eq!(report.envelopes_deleted, 2, "A had stream + logo envelopes");
    assert_eq!(report.programs_purged, 0);
    let remaining: Vec<i64> = {
        let mut stmt = conn
            .prepare("SELECT id FROM channels WHERE removed_at_utc IS NOT NULL ORDER BY id")
            .expect("prepare");
        let rows = stmt.query_map([], |row| row.get(0)).expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert!(!remaining.contains(&a_id));
    assert!(remaining.contains(&b_id));
    assert!(remaining.contains(&c_id));
    assert!(remaining.contains(&d_id));
    let orphan_check: i64 = conn
        .query_row(
            "SELECT count(*) FROM secret_envelopes WHERE id NOT IN (SELECT stream_url_secret_id FROM channels UNION SELECT logo_url_secret_id FROM channels WHERE logo_url_secret_id IS NOT NULL UNION SELECT url_secret_id FROM sources UNION SELECT username_secret_id FROM sources WHERE username_secret_id IS NOT NULL UNION SELECT password_secret_id FROM sources WHERE password_secret_id IS NOT NULL UNION SELECT url_secret_id FROM epg_sources)",
            [],
            |row| row.get(0),
        )
        .expect("orphans");
    assert_eq!(orphan_check, 0);

    // One day later D is older than 90 days -> purged; B and C still retained.
    let report =
        tivirust_storage_spike::run_maintenance(&conn, T0 + 91 * DAY, &policy).expect("maint 2");
    assert_eq!(report.tombstones_purged, 1);
    assert_eq!(report.envelopes_deleted, 2);
    let d_exists: i64 = conn
        .query_row(
            "SELECT count(*) FROM channels WHERE id = ?1",
            [d_id],
            |row| row.get(0),
        )
        .expect("d");
    assert_eq!(d_exists, 0);

    // Removing B's favorite makes it eligible on the next pass; C stays due to history.
    assert!(
        !tivirust_storage_spike::toggle_favorite(&conn, b_id, T0 + 91 * DAY).expect("unfavorite")
    );
    let report =
        tivirust_storage_spike::run_maintenance(&conn, T0 + 91 * DAY, &policy).expect("maint 3");
    assert_eq!(report.tombstones_purged, 1);
    let b_exists: i64 = conn
        .query_row(
            "SELECT count(*) FROM channels WHERE id = ?1",
            [b_id],
            |row| row.get(0),
        )
        .expect("b");
    let c_exists: i64 = conn
        .query_row(
            "SELECT count(*) FROM channels WHERE id = ?1",
            [c_id],
            |row| row.get(0),
        )
        .expect("c");
    assert_eq!(b_exists, 0);
    assert_eq!(c_exists, 1);

    let report =
        tivirust_storage_spike::run_maintenance(&conn, T0 + 91 * DAY, &policy).expect("maint 4");
    assert_eq!(report, tivirust_storage_spike::MaintenanceReport::default());
}

#[test]
fn delete_source_cascades_and_removes_owned_envelopes() {
    let (_dir, conn, host, source) = setup();
    let crypto = crypto_for(&conn, &host);
    let a = SnapshotEntry::new(
        "Canal Alfa",
        Some("G"),
        Some("a"),
        None,
        "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_DA",
        Some("https://cdn.demo.invalid/logos/a.png?token=DEMO_LOGO_DA"),
    );
    let b = entry(
        "Canal Beta",
        Some("G"),
        Some("b"),
        "https://stream.demo.invalid/b.m3u8?token=DEMO_TOKEN_DB",
    );
    refresh(&conn, &crypto, source.id, &[a.clone(), b], T0);
    let a_id: i64 = conn
        .query_row("SELECT id FROM channels WHERE tvg_id = 'a'", [], |row| {
            row.get(0)
        })
        .expect("a");
    // Rename A to create an alias, favorite it, add history.
    refresh(
        &conn,
        &crypto,
        source.id,
        &[
            entry(
                "Canal Alfa Renombrado",
                Some("G"),
                Some("a"),
                "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_DA",
            ),
            b2(),
        ],
        T1,
    );
    tivirust_storage_spike::toggle_favorite(&conn, a_id, T1).expect("fav");
    tivirust_storage_spike::record_watch(&conn, a_id, T1).expect("watch");

    let epg_source = tivirust_storage_spike::create_epg_source(
        &conn,
        &crypto,
        "EPG Demo",
        "https://epg.demo.invalid/x.xml?token=DEMO_EPG_TOKEN_01",
        T0,
    )
    .expect("epg");
    tivirust_storage_spike::assign_epg_source(&conn, source.id, epg_source.id, 0, T0)
        .expect("assign");
    let epg_input = tivirust_storage_spike::EpgChannelInput {
        epg_id: "a".to_string(),
        display_name: Some("Alfa EPG".to_string()),
        icon_url: Some("https://cdn.demo.invalid/epg-icons/a.png?token=DEMO_ICON_DA".to_string()),
        programs: vec![tivirust_storage_spike::ProgramInput {
            start_utc: T0,
            stop_utc: T0 + 3_600,
            title: "Programa Demo".to_string(),
            subtitle: None,
            description: None,
            category: None,
            episode: None,
            rating: None,
        }],
    };
    refresh_epg_helper(&conn, &crypto, epg_source.id, &[epg_input], T0);
    tivirust_storage_spike::remap_epg_links(&conn, source.id, T0).expect("links");
    let link_count: i64 = conn
        .query_row("SELECT count(*) FROM channel_epg_links", [], |row| {
            row.get(0)
        })
        .expect("links");
    assert!(link_count >= 1);

    let before_envelopes: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("envs");
    let report = tivirust_storage_spike::delete_source(&conn, source.id).expect("delete source");
    assert_eq!(report.channels_deleted, 2);
    // The T1 snapshot omitted A's logo, which already removed its logo envelope. The
    // source still owns: 1 source URL + 2 stream URLs (A and B) = 3 envelopes.
    assert_eq!(report.envelopes_deleted, 3);
    let after_envelopes: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("envs");
    assert_eq!(before_envelopes - after_envelopes, 3);

    for table in [
        "channels",
        "groups",
        "favorites",
        "watch_history",
        "channel_aliases",
        "channel_epg_links",
        "source_epg_sources",
    ] {
        let count: i64 = conn
            .query_row(&format!("SELECT count(*) FROM {table}"), [], |row| {
                row.get(0)
            })
            .expect("count");
        assert_eq!(
            count, 0,
            "table {table} should be empty after source deletion"
        );
    }
    let source_runs: i64 = conn
        .query_row(
            "SELECT count(*) FROM refresh_runs WHERE source_id = ?1",
            [source.id],
            |row| row.get(0),
        )
        .expect("source runs");
    assert_eq!(
        source_runs, 0,
        "channel refresh runs cascade with the source"
    );
    let epg_runs: i64 = conn
        .query_row(
            "SELECT count(*) FROM refresh_runs WHERE epg_source_id = ?1",
            [epg_source.id],
            |row| row.get(0),
        )
        .expect("epg runs");
    assert_eq!(
        epg_runs, 1,
        "EPG refresh runs stay while the EPG source exists"
    );
    // EPG data is independent from the channel source.
    let epg_channels: i64 = conn
        .query_row("SELECT count(*) FROM epg_channels", [], |row| row.get(0))
        .expect("epg channels");
    let programs: i64 = conn
        .query_row("SELECT count(*) FROM epg_programs", [], |row| row.get(0))
        .expect("programs");
    assert_eq!(epg_channels, 1);
    assert_eq!(programs, 1);
    let epg_report =
        tivirust_storage_spike::delete_epg_source(&conn, epg_source.id).expect("delete epg");
    assert_eq!(epg_report.epg_channels_deleted, 1);
    assert_eq!(epg_report.programs_deleted, 1);
    assert_eq!(
        epg_report.envelopes_deleted, 2,
        "EPG URL + one icon envelope"
    );
    let remaining_envelopes: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("envs");
    assert_eq!(
        remaining_envelopes, 0,
        "every envelope must be gone (no orphans)"
    );
    assert_eq!(
        tivirust_storage_spike::gc_orphan_secrets(&conn).expect("gc"),
        0
    );
    let fk_violations: i64 = {
        let mut stmt = conn.prepare("PRAGMA foreign_key_check").expect("fk");
        let rows = stmt.query_map([], |_| Ok(())).expect("rows");
        rows.count() as i64
    };
    assert_eq!(fk_violations, 0);
}

fn b2() -> SnapshotEntry {
    entry(
        "Canal Beta",
        Some("G"),
        Some("b"),
        "https://stream.demo.invalid/b.m3u8?token=DEMO_TOKEN_DB",
    )
}

fn refresh_epg_helper(
    conn: &rusqlite::Connection,
    crypto: &tivirust_storage_spike::CryptoContext<'_>,
    epg_source_id: i64,
    inputs: &[tivirust_storage_spike::EpgChannelInput],
    now: i64,
) -> tivirust_storage_spike::EpgRefreshReport {
    tivirust_storage_spike::refresh_epg(
        conn,
        crypto,
        epg_source_id,
        inputs,
        &RefreshOptions::new(now),
    )
    .expect("refresh_epg")
}
