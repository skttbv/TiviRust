mod common;

use common::{T0, bootstrap, entry, m3u_source, open_fresh, refresh};

#[test]
fn smoke_fresh_migration_source_and_refresh() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "smoke.db");
    let host = tivirust_storage_spike::DesktopKeyHost::generate().expect("host");
    let crypto = bootstrap(&conn, &host);
    let source = m3u_source(&conn, &crypto);
    let entries = vec![
        entry(
            "Canal Demo Uno",
            Some("Noticias"),
            Some("news.one"),
            "https://stream-01.demo.invalid/live/news/1.m3u8?token=DEMO_TOKEN_0001",
        ),
        entry(
            "Canal Demo Dos",
            Some("Noticias"),
            Some("news.two"),
            "https://stream-02.demo.invalid/live/news/2.m3u8?token=DEMO_TOKEN_0002",
        ),
    ];
    let report = refresh(&conn, &crypto, source.id, &entries, T0);
    assert_eq!(report.channels_created, 2);
    assert_eq!(report.channels_seen, 2);
}
