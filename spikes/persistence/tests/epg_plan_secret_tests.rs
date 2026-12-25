mod common;

use std::path::Path;

use common::{T0, T1, bootstrap, entry, m3u_source, open_fresh, refresh};
use rusqlite::params;
use tivirust_storage_spike::dataset::{
    Dataset, MAIN_EPG_CHANNELS, MAIN_FAVORITES, MAIN_GROUPS, MAIN_HISTORY, MAIN_PROGRAMS,
    seed_user_data,
};
use tivirust_storage_spike::migrations::quick_check;
use tivirust_storage_spike::queries::{
    GUIDE_WINDOW, GUIDE_WINDOW_LIMITED, LIST_CHANNELS_BY_GROUP, LIST_CHANNELS_BY_SOURCE,
    LIST_CHANNELS_WINDOW, LIST_FAVORITES, PROGRAM_DETAIL, PURGE_EXPIRED_PROGRAMS,
    PURGE_TOMBSTONE_CANDIDATES, RECENT_HISTORY, RESOLVE_STREAM_SECRET, SEARCH_CHANNELS,
    explain_query_plan, guide_window, list_channels, list_channels_by_group, list_favorites,
    program_detail, recent_history, resolve_stream_url, search_channels,
};
use tivirust_storage_spike::secrets::open_secret;
use tivirust_storage_spike::{
    Aad, CryptoContext, DesktopKeyHost, EpgChannelInput, ProgramInput, Purpose, RefreshOptions,
    RetentionPolicy, SourceInput, StorageError, TriggerKind, assign_epg_source, create_epg_source,
    create_source, delete_epg_source, get_setting, record_watch, refresh_channels, refresh_epg,
    remap_epg_links, run_maintenance, set_setting, toggle_favorite,
};

fn program(title: &str, start: i64, stop: i64) -> ProgramInput {
    ProgramInput {
        start_utc: start,
        stop_utc: stop,
        title: title.to_string(),
        subtitle: None,
        description: None,
        category: Some("Noticias".to_string()),
        episode: None,
        rating: None,
    }
}

#[test]
fn epg_refresh_upserts_icons_replaces_programs_and_preserves_manual_links() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "epg.db");
    let host = DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = m3u_source(&conn, &crypto);
    refresh(
        &conn,
        &crypto,
        source.id,
        &[
            entry(
                "Canal Uno",
                Some("Noticias"),
                Some("alpha"),
                "https://stream.demo.invalid/uno.m3u8?token=DEMO_TOKEN_EPG_U1",
            ),
            entry(
                "Canal Dos",
                Some("Noticias"),
                Some("beta"),
                "https://stream.demo.invalid/dos.m3u8?token=DEMO_TOKEN_EPG_D1",
            ),
        ],
        T0,
    );
    let channel_id = |tvg: &str| -> i64 {
        conn.query_row("SELECT id FROM channels WHERE tvg_id = ?1", [tvg], |row| {
            row.get(0)
        })
        .expect("channel id")
    };
    let uno_id = channel_id("alpha");
    let dos_id = channel_id("beta");
    let epg_source = create_epg_source(
        &conn,
        &crypto,
        "EPG Demo",
        "https://epg.demo.invalid/xmltv.xml?token=DEMO_EPG_TOKEN_01",
        T0,
    )
    .expect("epg source");
    assign_epg_source(&conn, source.id, epg_source.id, 0, T0).expect("assign");

    let alpha_icon = "https://cdn.demo.invalid/epg/alpha.png?token=DEMO_ICON_ALPHA1";
    let beta_icon_v1_none = None::<String>;
    let beta_icon_v2 = "https://cdn.demo.invalid/epg/beta.png?token=DEMO_ICON_BETA2";
    let v1 = vec![
        EpgChannelInput {
            epg_id: "alpha".to_string(),
            display_name: Some("Alfa EPG".to_string()),
            icon_url: Some(alpha_icon.to_string()),
            programs: vec![
                program("Alfa Uno", T0, T0 + 3_600),
                program("Alfa Dos", T0 + 3_600, T0 + 7_200),
            ],
        },
        EpgChannelInput {
            epg_id: "beta".to_string(),
            display_name: Some("Beta EPG".to_string()),
            icon_url: beta_icon_v1_none,
            programs: vec![program("Beta Uno", T0, T0 + 7_200)],
        },
    ];
    let report =
        refresh_epg(&conn, &crypto, epg_source.id, &v1, &RefreshOptions::new(T0)).expect("epg v1");
    assert_eq!(report.epg_channels_created, 2);
    assert_eq!(report.epg_channels_updated, 0);
    assert_eq!(report.programs_written, 3);
    let links = remap_epg_links(&conn, source.id, T0).expect("remap 1");
    assert_eq!(links.links_created, 2);
    assert_eq!(links.links_updated, 0);
    assert_eq!(links.links_removed, 0);

    let epg_ids: Vec<(i64, String, Option<i64>)> = {
        let mut stmt = conn
            .prepare("SELECT id, epg_id, icon_url_secret_id FROM epg_channels ORDER BY epg_id")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(epg_ids.len(), 2);
    let alpha_epg_id = epg_ids
        .iter()
        .find(|(_, epg_id, _)| epg_id == "alpha")
        .expect("alpha row")
        .0;
    let beta_epg_id = epg_ids
        .iter()
        .find(|(_, epg_id, _)| epg_id == "beta")
        .expect("beta row")
        .0;
    let alpha_icon_secret = epg_ids
        .iter()
        .find(|(_, epg_id, _)| epg_id == "alpha")
        .expect("alpha row")
        .2
        .expect("alpha icon");
    assert_eq!(
        epg_ids
            .iter()
            .find(|(_, epg_id, _)| epg_id == "beta")
            .expect("beta row")
            .2,
        None
    );
    assert_eq!(
        open_secret(
            &conn,
            &host,
            alpha_icon_secret,
            &Aad::new(Purpose::EpgChannelIconUrl, alpha_epg_id)
        )
        .expect("open icon"),
        alpha_icon
    );

    // Mark Canal Dos' link as manual (pointing to beta EPG).
    conn.execute(
        "UPDATE channel_epg_links SET match_kind = 'manual' WHERE channel_id = ?1",
        [dos_id],
    )
    .expect("manual link");
    let old_program_ids: Vec<i64> = {
        let mut stmt = conn
            .prepare("SELECT id FROM epg_programs ORDER BY id")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| row.get::<_, i64>(0))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    let alpha_program_id: i64 = conn
        .query_row("SELECT p.id FROM epg_programs p JOIN epg_channels ec ON ec.id = p.epg_channel_id WHERE ec.epg_id = 'alpha' ORDER BY p.start_utc LIMIT 1", [], |row| row.get(0))
        .expect("alpha program");
    assert_eq!(
        program_detail(&conn, alpha_program_id)
            .expect("detail")
            .map(|row| row.title),
        Some("Alfa Uno".to_string())
    );

    // v2: alpha keeps its icon, beta gains an icon, gamma is new; programs fully replaced.
    let v2 = vec![
        EpgChannelInput {
            epg_id: "alpha".to_string(),
            display_name: Some("Alfa EPG".to_string()),
            icon_url: Some(alpha_icon.to_string()),
            programs: vec![program("Alfa Nuevo", T0 + 7_200, T0 + 10_800)],
        },
        EpgChannelInput {
            epg_id: "beta".to_string(),
            display_name: Some("Beta EPG".to_string()),
            icon_url: Some(beta_icon_v2.to_string()),
            programs: vec![program("Beta Nuevo", T0 + 7_200, T0 + 10_800)],
        },
        EpgChannelInput {
            epg_id: "gamma".to_string(),
            display_name: Some("Gamma EPG".to_string()),
            icon_url: None,
            programs: vec![program("Gamma Uno", T0 + 7_200, T0 + 10_800)],
        },
    ];
    let report =
        refresh_epg(&conn, &crypto, epg_source.id, &v2, &RefreshOptions::new(T1)).expect("epg v2");
    assert_eq!(report.epg_channels_seen, 3);
    assert_eq!(report.epg_channels_created, 1);
    assert_eq!(report.epg_channels_updated, 2);
    assert_eq!(report.programs_seen, 3);
    assert_eq!(report.programs_written, 3);
    let epg_channel_count: i64 = conn
        .query_row("SELECT count(*) FROM epg_channels", [], |row| row.get(0))
        .expect("epg channels");
    assert_eq!(epg_channel_count, 3);
    let program_count: i64 = conn
        .query_row("SELECT count(*) FROM epg_programs", [], |row| row.get(0))
        .expect("programs");
    assert_eq!(program_count, 3);
    // EPG programs have no stable identity in v1 (schema comment): the source is replaced
    // wholesale, and SQLite may reuse the freed rowids for the new rows. Assert the old
    // content is gone and the new content is present, not that old ids disappear.
    let old_titles_left: i64 = conn
        .query_row(
            "SELECT count(*) FROM epg_programs WHERE title IN ('Alfa Uno', 'Alfa Dos', 'Beta Uno')",
            [],
            |row| row.get(0),
        )
        .expect("old titles");
    assert_eq!(old_titles_left, 0, "old program content must be replaced");
    for old_id in &old_program_ids {
        if let Some(row) = program_detail(&conn, *old_id).expect("detail") {
            assert!(!["Alfa Uno", "Alfa Dos", "Beta Uno"].contains(&row.title.as_str()));
        }
    }
    let beta_icon_secret: i64 = conn
        .query_row(
            "SELECT icon_url_secret_id FROM epg_channels WHERE epg_id = 'beta'",
            [],
            |row| row.get(0),
        )
        .expect("beta icon secret");
    assert_eq!(
        open_secret(
            &conn,
            &host,
            beta_icon_secret,
            &Aad::new(Purpose::EpgChannelIconUrl, beta_epg_id)
        )
        .expect("open beta icon"),
        beta_icon_v2
    );
    {
        let mut stmt = conn
            .prepare("SELECT id, epg_id FROM epg_channels WHERE epg_id = 'alpha'")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| {
                Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?))
            })
            .expect("query");
        let rows: Vec<_> = rows.map(|row| row.expect("row")).collect();
        assert_eq!(rows.len(), 1);
        assert_eq!(
            rows[0].0, alpha_epg_id,
            "upsert must keep the EPG channel id; icon unchanged"
        );
    }

    // Both channels now claim tvg_id "alpha": Canal Uno's auto link follows alpha; Canal Dos'
    // manual link (to beta) must not be overwritten by the automatic remap.
    refresh(
        &conn,
        &crypto,
        source.id,
        &[
            entry(
                "Canal Uno",
                Some("Noticias"),
                Some("alpha"),
                "https://stream.demo.invalid/uno.m3u8?token=DEMO_TOKEN_EPG_U1",
            ),
            entry(
                "Canal Dos",
                Some("Noticias"),
                Some("alpha"),
                "https://stream.demo.invalid/dos.m3u8?token=DEMO_TOKEN_EPG_D1",
            ),
        ],
        T1,
    );
    let links = remap_epg_links(&conn, source.id, T1).expect("remap 2");
    assert_eq!(links.manual_preserved, 1);
    let link_rows: Vec<(String, String, String)> = {
        let mut stmt = conn
            .prepare("SELECT c.name, l.match_kind, ec.epg_id FROM channel_epg_links l JOIN channels c ON c.id = l.channel_id JOIN epg_channels ec ON ec.id = l.epg_channel_id ORDER BY c.name")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(
        link_rows,
        vec![
            (
                "Canal Dos".to_string(),
                "manual".to_string(),
                "beta".to_string()
            ),
            (
                "Canal Uno".to_string(),
                "auto_tvg_id".to_string(),
                "alpha".to_string()
            ),
        ]
    );
    let _ = (uno_id, alpha_program_id);

    // Deleting the EPG source cascades channels/programs/links and removes its url + icon envelopes.
    let envelope_total_before: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("env count");
    let deleted = delete_epg_source(&conn, epg_source.id).expect("delete epg source");
    assert_eq!(deleted.epg_channels_deleted, 3);
    assert_eq!(deleted.programs_deleted, 3);
    // URL envelope + alpha icon + beta icon = 3 (gamma had no icon).
    assert_eq!(deleted.envelopes_deleted, 3);
    let envelope_total_after: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("env count");
    assert_eq!(envelope_total_before - envelope_total_after, 3);
    let links_left: i64 = conn
        .query_row("SELECT count(*) FROM channel_epg_links", [], |row| {
            row.get(0)
        })
        .expect("links");
    assert_eq!(links_left, 0);
    assert_eq!(
        tivirust_storage_spike::gc_orphan_secrets(&conn).expect("gc"),
        0
    );
}

fn plan(conn: &rusqlite::Connection, sql: &str, params: &[&dyn rusqlite::ToSql]) -> Vec<String> {
    explain_query_plan(conn, sql, params).expect("explain")
}

#[test]
fn query_plans_use_indexes_for_hot_queries() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "plans.db");
    let host = DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let dataset = Dataset::generate(300, 300, 3_000, 30, 0x5456_5207, T0).expect("dataset");
    let source = create_source(
        &conn,
        &crypto,
        &SourceInput::M3u {
            name: &dataset.source_name,
            url: &dataset.source_url,
        },
        T0,
    )
    .expect("source");
    let mut opts = RefreshOptions::new(T0);
    opts.trigger = TriggerKind::Import;
    refresh_channels(&conn, &crypto, source.id, &dataset.channels, &opts)
        .expect("refresh channels");
    let epg_source = create_epg_source(
        &conn,
        &crypto,
        &dataset.epg_source_name,
        &dataset.epg_url,
        T0,
    )
    .expect("epg source");
    assign_epg_source(&conn, source.id, epg_source.id, 0, T0).expect("assign");
    refresh_epg(&conn, &crypto, epg_source.id, &dataset.epg, &opts).expect("refresh epg");
    // 300 channels: 276 have a tvg_id (24 channels share 12 ids + 252 unique ids); 24 have none.
    assert_eq!(
        remap_epg_links(&conn, source.id, T0)
            .expect("remap")
            .links_created,
        276
    );
    seed_user_data(&conn, source.id, 50, 30, T0).expect("user data");

    let (group_id, _members): (i64, i64) = conn
        .query_row("SELECT group_id, count(*) FROM channels WHERE source_id = ?1 AND removed_at_utc IS NULL AND group_id IS NOT NULL GROUP BY group_id ORDER BY count(*) DESC LIMIT 1", [source.id], |row| Ok((row.get(0)?, row.get(1)?)))
        .expect("group");
    let group_rows = list_channels_by_group(&conn, group_id).expect("group list");
    assert!(!group_rows.is_empty());
    let program_id: i64 = conn
        .query_row(
            "SELECT id FROM epg_programs ORDER BY id LIMIT 1",
            [],
            |row| row.get(0),
        )
        .expect("program");
    let channel_id = list_channels(&conn, source.id).expect("channels")[0].id;
    let window_start = T0;
    let window_end = T0 + 4 * 3_600;

    let list_source_plan = plan(&conn, LIST_CHANNELS_BY_SOURCE, &[&source.id]);
    assert!(
        list_source_plan
            .iter()
            .any(|line| line.contains("SEARCH c USING")
                && line.contains("source_id=?")
                && line.contains("removed_at_utc=?")),
        "unexpected list plan: {list_source_plan:?}"
    );
    assert!(
        !list_source_plan
            .iter()
            .any(|line| line.contains("SCAN channels"))
    );

    let list_group_plan = plan(&conn, LIST_CHANNELS_BY_GROUP, &[&group_id]);
    assert!(
        list_group_plan
            .iter()
            .any(|line| line.contains("channels_active_by_group")),
        "unexpected group plan: {list_group_plan:?}"
    );
    assert!(
        !list_group_plan
            .iter()
            .any(|line| line.contains("SCAN channels"))
    );

    let window_plan = plan(&conn, LIST_CHANNELS_WINDOW, &[&source.id, &0i64, &50i64]);
    assert!(
        window_plan
            .iter()
            .any(|line| line.contains("channels_active_order") && line.contains("ordinal>?")),
        "unexpected window plan: {window_plan:?}"
    );
    assert!(
        !window_plan
            .iter()
            .any(|line| line.contains("SCAN channels"))
    );

    let guide_50_plan = plan(
        &conn,
        GUIDE_WINDOW_LIMITED,
        &[&source.id, &window_end, &window_start, &0i64, &50i64],
    );
    assert!(
        guide_50_plan
            .iter()
            .any(|line| line.contains("epg_programs_window") && line.contains("epg_channel_id=?")),
        "unexpected guide-50 plan: {guide_50_plan:?}"
    );
    assert!(
        guide_50_plan
            .iter()
            .any(|line| line.contains("SEARCH l USING INTEGER PRIMARY KEY")),
        "link lookup must be PK: {guide_50_plan:?}"
    );
    assert!(
        !guide_50_plan
            .iter()
            .any(|line| line.contains("SCAN epg_programs") || line.contains("SCAN channels"))
    );

    let guide_all_plan = plan(
        &conn,
        GUIDE_WINDOW,
        &[&source.id, &window_end, &window_start],
    );
    assert!(
        guide_all_plan
            .iter()
            .any(|line| line.contains("epg_programs_window")),
        "unexpected guide-all plan: {guide_all_plan:?}"
    );
    assert!(
        !guide_all_plan
            .iter()
            .any(|line| line.contains("SCAN epg_programs") || line.contains("SCAN channels"))
    );

    let pattern = "%canal%".to_string();
    let search_plan = plan(
        &conn,
        SEARCH_CHANNELS,
        &[
            &source.id as &dyn rusqlite::ToSql,
            &pattern as &dyn rusqlite::ToSql,
            &50i64 as &dyn rusqlite::ToSql,
        ],
    );
    assert!(
        search_plan
            .iter()
            .any(|line| line.starts_with("SEARCH c USING")),
        "search should seek within source: {search_plan:?}"
    );
    assert!(
        !search_plan
            .iter()
            .any(|line| line.contains("SCAN channels"))
    );
    // 300 channels: every 10th name starts with "Canal" -> 30 matches.
    assert_eq!(
        search_channels(&conn, source.id, "canal", 50)
            .expect("search")
            .len(),
        30
    );

    let favorites_plan = plan(&conn, LIST_FAVORITES, &[&50i64 as &dyn rusqlite::ToSql]);
    assert!(
        !favorites_plan
            .iter()
            .any(|line| line.contains("SCAN channels") || line.contains("SCAN epg_programs"))
    );
    assert_eq!(list_favorites(&conn, 50).expect("favorites").len(), 50);

    let recent_plan = plan(&conn, RECENT_HISTORY, &[&50i64 as &dyn rusqlite::ToSql]);
    assert!(
        recent_plan
            .iter()
            .any(|line| line.contains("watch_history_recent")),
        "unexpected recent plan: {recent_plan:?}"
    );
    assert!(
        !recent_plan
            .iter()
            .any(|line| line.contains("SCAN channels"))
    );
    assert_eq!(recent_history(&conn, 50).expect("recent").len(), 30);

    let detail_plan = plan(&conn, PROGRAM_DETAIL, &[&program_id]);
    assert!(
        detail_plan
            .iter()
            .any(|line| line.contains("SEARCH epg_programs USING INTEGER PRIMARY KEY")),
        "unexpected detail plan: {detail_plan:?}"
    );
    assert!(program_detail(&conn, program_id).expect("detail").is_some());

    let resolve_plan = plan(&conn, RESOLVE_STREAM_SECRET, &[&channel_id]);
    assert!(
        resolve_plan
            .iter()
            .any(|line| line.contains("INTEGER PRIMARY KEY")),
        "unexpected resolve plan: {resolve_plan:?}"
    );
    assert!(
        resolve_stream_url(&conn, &host, channel_id)
            .expect("resolve")
            .expose()
            .starts_with("https://")
    );

    let expired_plan = plan(&conn, PURGE_EXPIRED_PROGRAMS, &[&(T0 - 86_400)]);
    assert!(
        expired_plan
            .iter()
            .any(|line| line.contains("epg_programs_by_stop")),
        "unexpected purge plan: {expired_plan:?}"
    );
    let tombstone_plan = plan(&conn, PURGE_TOMBSTONE_CANDIDATES, &[&(T0 - 90 * 86_400)]);
    assert!(!tombstone_plan.is_empty());

    let guide_rows =
        guide_window(&conn, source.id, Some((0, 50)), window_start, window_end).expect("guide");
    assert!(!guide_rows.is_empty());
}

#[test]
fn settings_favorites_and_history_validation() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "userdata.db");
    let host = DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = m3u_source(&conn, &crypto);
    refresh(
        &conn,
        &crypto,
        source.id,
        &[
            entry(
                "Canal A",
                Some("G"),
                Some("a"),
                "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_UD_A",
            ),
            entry(
                "Canal B",
                Some("G"),
                Some("b"),
                "https://stream.demo.invalid/b.m3u8?token=DEMO_TOKEN_UD_B",
            ),
        ],
        T0,
    );
    let ids = list_channels(&conn, source.id).expect("list");
    let a_id = ids[0].id;
    let b_id = ids[1].id;

    assert!(matches!(
        toggle_favorite(&conn, 999_999, T0),
        Err(StorageError::NotFound("channel"))
    ));
    assert!(matches!(
        record_watch(&conn, 999_999, T0),
        Err(StorageError::NotFound("channel"))
    ));
    assert!(toggle_favorite(&conn, a_id, T0).expect("fav on"));
    assert!(!toggle_favorite(&conn, a_id, T0).expect("fav off"));
    assert!(toggle_favorite(&conn, a_id, T0).expect("fav on again"));
    assert!(toggle_favorite(&conn, b_id, T0).expect("fav b"));

    record_watch(&conn, a_id, T0).expect("watch 1");
    record_watch(&conn, a_id, T1).expect("watch 2");
    record_watch(&conn, a_id, T0).expect("watch older timestamp");
    let (last_watched, count): (i64, i64) = conn
        .query_row(
            "SELECT last_watched_at_utc, watch_count FROM watch_history WHERE channel_id = ?1",
            [a_id],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .expect("history row");
    assert_eq!(last_watched, T1, "last_watched must never move backwards");
    assert_eq!(count, 3);
    let favorites = list_favorites(&conn, 10).expect("favorites");
    assert_eq!(favorites.len(), 2);
    assert_eq!(favorites[0].channel_id, a_id);
    assert_eq!(favorites[1].channel_id, b_id);
    assert!(list_channels(&conn, source.id).expect("list")[0].is_favorite);
    let recent = recent_history(&conn, 10).expect("recent");
    assert_eq!(recent.len(), 1);
    assert_eq!(recent[0].channel_id, a_id);
    assert_eq!(recent[0].watch_count, 3);

    // Toggle on a tombstone is allowed (favorites survive disappearance). A was favorite,
    // so the toggle removes the favorite; its history row keeps it alive in maintenance.
    refresh(
        &conn,
        &crypto,
        source.id,
        &[entry(
            "Canal B",
            Some("G"),
            Some("b"),
            "https://stream.demo.invalid/b.m3u8?token=DEMO_TOKEN_UD_B",
        )],
        T1,
    );
    assert!(!toggle_favorite(&conn, a_id, T1).expect("toggle on tombstone"));
    let a_favorites: i64 = conn
        .query_row(
            "SELECT count(*) FROM favorites WHERE channel_id = ?1",
            [a_id],
            |row| row.get(0),
        )
        .expect("fav count");
    assert_eq!(a_favorites, 0);

    // Settings: canonical JSON, size limits and secret/URL guard.
    set_setting(&conn, "ui.theme", "\"dark\"", T0).expect("theme");
    assert_eq!(
        get_setting(&conn, "ui.theme").expect("get"),
        Some("\"dark\"".to_string())
    );
    set_setting(&conn, "demo.json", "{\"b\": 1, \"a\": [2, 3]}", T0).expect("json");
    assert_eq!(
        get_setting(&conn, "demo.json").expect("get"),
        Some("{\"a\":[2,3],\"b\":1}".to_string())
    );
    set_setting(&conn, "demo.number", "42", T0).expect("number");
    set_setting(&conn, "demo.bool", "true", T0).expect("bool");
    assert_eq!(
        get_setting(&conn, "missing.key").expect("get missing"),
        None
    );

    let invalid_json = set_setting(&conn, "demo.bad", "{not json", T0);
    assert!(matches!(
        invalid_json,
        Err(StorageError::InvalidSetting { .. })
    ));
    let long_key = "k".repeat(129);
    assert!(matches!(
        set_setting(&conn, &long_key, "1", T0),
        Err(StorageError::InvalidSetting { .. })
    ));
    let long_value = format!("\"{}\"", "x".repeat(66_000));
    assert!(matches!(
        set_setting(&conn, "demo.long", &long_value, T0),
        Err(StorageError::InvalidSetting { .. })
    ));
    assert!(matches!(
        set_setting(&conn, "auth.token", "\"abc\"", T0),
        Err(StorageError::InvalidSetting { .. })
    ));
    assert!(matches!(
        set_setting(
            &conn,
            "demo.nested",
            "{\"nested\":{\"password\":\"x\"}}",
            T0
        ),
        Err(StorageError::InvalidSetting { .. })
    ));
    assert!(matches!(
        set_setting(
            &conn,
            "demo.url",
            "{\"home\":\"https://example.invalid\"}",
            T0
        ),
        Err(StorageError::InvalidSetting { .. })
    ));
    assert_eq!(
        get_setting(&conn, "auth.token").expect("get rejected"),
        None
    );

    let report =
        run_maintenance(&conn, T0 + 90 * 86_400, &RetentionPolicy::default()).expect("maintenance");
    // Canal A is a tombstone with a favorite -> retained, nothing purged.
    assert_eq!(report, tivirust_storage_spike::MaintenanceReport::default());
}

fn read_bytes(path: &Path) -> Vec<u8> {
    std::fs::read(path).unwrap_or_default()
}

fn contains(haystack: &[u8], needle: &[u8]) -> bool {
    haystack
        .windows(needle.len())
        .any(|window| window == needle)
}

#[test]
fn secret_markers_absent_from_db_wal_and_backup() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, db_path) = open_fresh(&dir, "scan.db");
    let host = DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let dataset = Dataset::generate(300, 300, 3_000, 30, 0x5456_5207, T0).expect("dataset");
    let mut opts = RefreshOptions::new(T0);
    opts.trigger = TriggerKind::Import;
    let source = create_source(
        &conn,
        &crypto,
        &SourceInput::M3u {
            name: &dataset.source_name,
            url: &dataset.source_url,
        },
        T0,
    )
    .expect("source");
    refresh_channels(&conn, &crypto, source.id, &dataset.channels, &opts)
        .expect("refresh channels");
    let epg_source = create_epg_source(
        &conn,
        &crypto,
        &dataset.epg_source_name,
        &dataset.epg_url,
        T0,
    )
    .expect("epg source");
    assign_epg_source(&conn, source.id, epg_source.id, 0, T0).expect("assign");
    refresh_epg(&conn, &crypto, epg_source.id, &dataset.epg, &opts).expect("refresh epg");
    remap_epg_links(&conn, source.id, T0).expect("links");
    seed_user_data(&conn, source.id, 50, 30, T0).expect("user data");
    set_setting(&conn, "ui.theme", "\"dark\"", T0).expect("setting");

    conn.query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
        Ok((
            row.get::<_, i64>(0)?,
            row.get::<_, i64>(1)?,
            row.get::<_, i64>(2)?,
        ))
    })
    .expect("checkpoint");
    let backup_path = dir.path().join("scan-backup.db");
    let backup_str = backup_path.to_str().expect("backup path");
    conn.execute("VACUUM INTO ?1", params![backup_str])
        .expect("vacuum into");
    // A user write after the checkpoint leaves content in the WAL to scan as well.
    let channel_id = list_channels(&conn, source.id).expect("channels")[0].id;
    toggle_favorite(&conn, channel_id, T0).expect("favorite write");

    let wal_path = std::path::PathBuf::from(format!("{}-wal", db_path.display()));
    let shm_path = std::path::PathBuf::from(format!("{}-shm", db_path.display()));
    let db_bytes = read_bytes(&db_path);
    let wal_bytes = read_bytes(&wal_path);
    let shm_bytes = read_bytes(&shm_path);
    let backup_bytes = read_bytes(&backup_path);
    assert!(
        wal_bytes.len() > 0,
        "WAL should contain the post-checkpoint write"
    );
    assert!(
        backup_bytes.len() > 1_000,
        "backup should be a real database"
    );

    let markers: [&[u8]; 8] = [
        b"DEMO_TOKEN_",
        b"DEMO_LOGO_",
        b"DEMO_ICON_",
        b"DEMO_PASS_",
        b"DEMO_USER_",
        b"DEMO_EPG_TOKEN_",
        b"iptv.demo.invalid/playlist",
        b"epg.demo.invalid/xmltv",
    ];
    let files: [(&str, &[u8]); 4] = [
        ("db", &db_bytes),
        ("wal", &wal_bytes),
        ("shm", &shm_bytes),
        ("backup", &backup_bytes),
    ];
    for (name, bytes) in files {
        for marker in markers {
            assert!(
                !contains(bytes, marker),
                "secret marker {marker:?} found in {name}"
            );
        }
    }

    // Positive controls: clear metadata must be present, proving the scan is meaningful.
    assert!(
        contains(&db_bytes, b"Demo IPTV"),
        "clear source name expected in db"
    );
    assert!(
        contains(&db_bytes, b"Canal Demo 000"),
        "clear channel name expected in db"
    );
    assert!(
        contains(&db_bytes, b"Noticias"),
        "clear group name expected in db"
    );
    assert!(
        contains(&backup_bytes, b"Demo IPTV"),
        "clear source name expected in backup"
    );
    let quick: String = conn
        .query_row("PRAGMA quick_check", [], |row| row.get(0))
        .expect("quick check");
    assert_eq!(quick.to_ascii_lowercase(), "ok");
}

#[test]
fn main_dataset_import_refresh_oracle_and_size_budget() {
    let deterministic = Dataset::main(T0).expect("main dataset");
    let same_again = Dataset::main(T0).expect("main dataset again");
    assert_eq!(deterministic, same_again, "generator must be deterministic");
    assert_eq!(deterministic.channels.len(), 3_000);
    assert_eq!(deterministic.epg.len(), MAIN_EPG_CHANNELS);
    assert_eq!(
        deterministic
            .epg
            .iter()
            .map(|channel| channel.programs.len())
            .sum::<usize>(),
        MAIN_PROGRAMS
    );
    let unique_groups: std::collections::BTreeSet<&str> = deterministic
        .channels
        .iter()
        .filter_map(|channel| channel.group.as_deref())
        .collect();
    assert_eq!(unique_groups.len(), MAIN_GROUPS);

    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, db_path) = open_fresh(&dir, "main.db");
    let host = DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let mut opts = RefreshOptions::new(T0);
    opts.trigger = TriggerKind::Import;
    let source = create_source(
        &conn,
        &crypto,
        &SourceInput::M3u {
            name: &deterministic.source_name,
            url: &deterministic.source_url,
        },
        T0,
    )
    .expect("source");
    let report = refresh_channels(&conn, &crypto, source.id, &deterministic.channels, &opts)
        .expect("channels");
    assert_eq!(report.channels_created, 3_000);
    let epg_source = create_epg_source(
        &conn,
        &crypto,
        &deterministic.epg_source_name,
        &deterministic.epg_url,
        T0,
    )
    .expect("epg source");
    assign_epg_source(&conn, source.id, epg_source.id, 0, T0).expect("assign");
    let epg_report =
        refresh_epg(&conn, &crypto, epg_source.id, &deterministic.epg, &opts).expect("epg");
    assert_eq!(epg_report.epg_channels_created, 3_000);
    assert_eq!(epg_report.programs_written, MAIN_PROGRAMS);
    let links = remap_epg_links(&conn, source.id, T0).expect("links");
    assert_eq!(
        links.links_created, 2_760,
        "2760 channels have a tvg_id backed by an EPG channel"
    );
    seed_user_data(&conn, source.id, MAIN_FAVORITES, MAIN_HISTORY, T0).expect("user data");

    let mutated = deterministic.mutated_snapshot();
    let report = refresh_channels(
        &conn,
        &crypto,
        source.id,
        &mutated,
        &RefreshOptions::new(T0 + 60),
    )
    .expect("mutated refresh");
    assert_eq!(
        (
            report.channels_created,
            report.channels_updated,
            report.channels_revived,
            report.channels_removed
        ),
        (10, 2_990, 0, 10)
    );
    let report = refresh_channels(
        &conn,
        &crypto,
        source.id,
        &deterministic.channels,
        &RefreshOptions::new(T0 + 120),
    )
    .expect("base refresh");
    assert_eq!(
        (
            report.channels_created,
            report.channels_updated,
            report.channels_revived,
            report.channels_removed
        ),
        (0, 2_990, 10, 10)
    );

    conn.query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
        Ok((
            row.get::<_, i64>(0)?,
            row.get::<_, i64>(1)?,
            row.get::<_, i64>(2)?,
        ))
    })
    .expect("checkpoint");
    let page_count: i64 = conn
        .query_row("PRAGMA page_count", [], |row| row.get(0))
        .expect("page_count");
    let page_size: i64 = conn
        .query_row("PRAGMA page_size", [], |row| row.get(0))
        .expect("page_size");
    let db_size = std::fs::metadata(&db_path).expect("metadata").len();
    assert!(
        page_count * page_size <= 40 * 1_048_576,
        "db exceeds 40 MiB budget: {} bytes",
        page_count * page_size
    );
    assert!(db_size <= 40 * 1_048_576);
    assert_eq!(
        quick_check(&conn)
            .expect("quick check")
            .to_ascii_lowercase(),
        "ok"
    );
    let fk_violations: i64 = {
        let mut stmt = conn.prepare("PRAGMA foreign_key_check").expect("fk");
        let rows = stmt.query_map([], |_| Ok(())).expect("rows");
        rows.count() as i64
    };
    assert_eq!(fk_violations, 0);
    assert_eq!(list_channels(&conn, source.id).expect("list").len(), 3_000);
    assert_eq!(
        list_favorites(&conn, 1_000).expect("favorites").len(),
        MAIN_FAVORITES
    );
    assert_eq!(
        recent_history(&conn, 1_000).expect("history").len(),
        MAIN_HISTORY
    );
}

fn _unused(_a: Aad, _c: CryptoContext<'_>, _p: Purpose, _h: DesktopKeyHost) {}
