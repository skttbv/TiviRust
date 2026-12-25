mod common;

use std::collections::BTreeSet;

use common::{T0, T1, T2, entry, open_fresh, refresh};
use rusqlite::params;
use tivirust_storage_spike::dataset::DEMO_SOURCE_URL;
use tivirust_storage_spike::queries::resolve_stream_url;
use tivirust_storage_spike::secrets::{
    active_fingerprint_key, insert_secret, load_envelope_key, open_secret,
};
use tivirust_storage_spike::{
    Aad, CryptoContext, DesktopKeyHost, EnvelopeKey, EpgChannelInput, FingerprintKey, ProgramInput,
    Purpose, RefreshOptions, SourceInput, StorageError, bootstrap_keys, create_epg_source,
    create_source, delete_source, gc_orphan_secrets, rotate_envelope_key, rotate_fingerprint_key,
    toggle_favorite,
};

fn envelope_rows(conn: &rusqlite::Connection) -> Vec<(i64, String, String, Vec<u8>, Vec<u8>)> {
    let mut stmt = conn
        .prepare("SELECT id, purpose, key_id, nonce, ciphertext FROM secret_envelopes ORDER BY id")
        .expect("prepare");
    let rows = stmt
        .query_map([], |row| {
            Ok((
                row.get(0)?,
                row.get(1)?,
                row.get(2)?,
                row.get(3)?,
                row.get(4)?,
            ))
        })
        .expect("query");
    rows.map(|row| row.expect("row")).collect()
}

fn key_rows(conn: &rusqlite::Connection) -> Vec<(String, String, String)> {
    let mut stmt = conn
        .prepare("SELECT key_id, usage, state FROM crypto_keys ORDER BY key_id")
        .expect("prepare");
    let rows = stmt
        .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
        .expect("query");
    rows.map(|row| row.expect("row")).collect()
}

fn collect_expected(conn: &rusqlite::Connection, host: &DesktopKeyHost) -> Vec<(i64, Aad, String)> {
    let mut out: Vec<(i64, Aad, String)> = Vec::new();
    {
        let mut stmt = conn
            .prepare(
                "SELECT id, url_secret_id, username_secret_id, password_secret_id FROM sources",
            )
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| {
                Ok((
                    row.get::<_, i64>(0)?,
                    row.get::<_, i64>(1)?,
                    row.get::<_, Option<i64>>(2)?,
                    row.get::<_, Option<i64>>(3)?,
                ))
            })
            .expect("query");
        for row in rows {
            let (id, url, username, password) = row.expect("row");
            let aad = Aad::new(Purpose::SourceUrl, id);
            out.push((
                url,
                aad.clone(),
                open_secret(conn, host, url, &aad).expect("open url"),
            ));
            if let Some(secret) = username {
                let aad = Aad::new(Purpose::SourceUsername, id);
                out.push((
                    secret,
                    aad.clone(),
                    open_secret(conn, host, secret, &aad).expect("open username"),
                ));
            }
            if let Some(secret) = password {
                let aad = Aad::new(Purpose::SourcePassword, id);
                out.push((
                    secret,
                    aad.clone(),
                    open_secret(conn, host, secret, &aad).expect("open password"),
                ));
            }
        }
    }
    {
        let mut stmt = conn
            .prepare("SELECT id, url_secret_id FROM epg_sources")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get::<_, i64>(0)?, row.get::<_, i64>(1)?)))
            .expect("query");
        for row in rows {
            let (id, secret) = row.expect("row");
            let aad = Aad::new(Purpose::EpgSourceUrl, id);
            out.push((
                secret,
                aad.clone(),
                open_secret(conn, host, secret, &aad).expect("open epg url"),
            ));
        }
    }
    {
        let mut stmt = conn
            .prepare("SELECT id, stream_url_secret_id, logo_url_secret_id FROM channels")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| {
                Ok((
                    row.get::<_, i64>(0)?,
                    row.get::<_, i64>(1)?,
                    row.get::<_, Option<i64>>(2)?,
                ))
            })
            .expect("query");
        for row in rows {
            let (id, stream, logo) = row.expect("row");
            let aad = Aad::new(Purpose::ChannelStreamUrl, id);
            out.push((
                stream,
                aad.clone(),
                open_secret(conn, host, stream, &aad).expect("open stream"),
            ));
            if let Some(secret) = logo {
                let aad = Aad::new(Purpose::ChannelLogoUrl, id);
                out.push((
                    secret,
                    aad.clone(),
                    open_secret(conn, host, secret, &aad).expect("open logo"),
                ));
            }
        }
    }
    {
        let mut stmt = conn
            .prepare("SELECT id, icon_url_secret_id FROM epg_channels WHERE icon_url_secret_id IS NOT NULL")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get::<_, i64>(0)?, row.get::<_, i64>(1)?)))
            .expect("query");
        for row in rows {
            let (id, secret) = row.expect("row");
            let aad = Aad::new(Purpose::EpgChannelIconUrl, id);
            out.push((
                secret,
                aad.clone(),
                open_secret(conn, host, secret, &aad).expect("open icon"),
            ));
        }
    }
    out.sort_by_key(|(id, _, _)| *id);
    out
}

fn keys_by_id(conn: &rusqlite::Connection) -> BTreeSet<String> {
    key_rows(conn).into_iter().map(|(id, _, _)| id).collect()
}

// ---------------------------------------------------------------------------
// Pure AEAD and key-wrap tests
// ---------------------------------------------------------------------------

#[test]
fn aes_gcm_roundtrip_unique_nonces_and_tamper_detection() {
    let key = EnvelopeKey::generate("env-test").expect("key");
    let aad = Aad::new(Purpose::ChannelStreamUrl, 101);
    let plaintext = b"https://stream.demo.invalid/live/demo/1.m3u8?token=DEMO_TOKEN_AEAD_1";

    let sealed = key.seal(&aad, plaintext).expect("seal");
    assert_eq!(sealed.nonce.len(), 12);
    assert_eq!(sealed.ciphertext.len(), plaintext.len() + 16);
    assert!(
        !sealed
            .ciphertext
            .windows(9)
            .any(|window| window == b"DEMO_TOKEN" as &[u8])
    );
    let opened = key
        .open(&aad, &sealed.nonce, &sealed.ciphertext)
        .expect("open");
    assert_eq!(opened, plaintext);
    assert_eq!(
        format!("{key:?}"),
        "EnvelopeKey { key_id: \"env-test\", key: \"<redacted>\" }"
    );

    // Fresh nonce per seal: same plaintext yields different nonce and ciphertext.
    let mut nonces = BTreeSet::new();
    let mut ciphertexts = BTreeSet::new();
    for _ in 0..256 {
        let sealed = key.seal(&aad, plaintext).expect("seal");
        nonces.insert(sealed.nonce);
        ciphertexts.insert(sealed.ciphertext);
    }
    assert_eq!(nonces.len(), 256, "nonces must be unique across seals");
    assert_eq!(ciphertexts.len(), 256);

    // Tampered ciphertext / tag.
    let mut tampered = sealed.ciphertext.clone();
    tampered[0] ^= 0x01;
    assert!(matches!(
        key.open(&aad, &sealed.nonce, &tampered),
        Err(StorageError::DecryptFailed { .. })
    ));
    let mut tampered_tag = sealed.ciphertext.clone();
    let last = tampered_tag.len() - 1;
    tampered_tag[last] ^= 0x80;
    assert!(matches!(
        key.open(&aad, &sealed.nonce, &tampered_tag),
        Err(StorageError::DecryptFailed { .. })
    ));

    // Tampered nonce.
    let mut tampered_nonce = sealed.nonce;
    tampered_nonce[11] ^= 0x01;
    assert!(matches!(
        key.open(&aad, &tampered_nonce, &sealed.ciphertext),
        Err(StorageError::DecryptFailed { .. })
    ));

    // Malformed inputs do not panic.
    assert!(matches!(
        key.open(&aad, &sealed.nonce[..11], &sealed.ciphertext),
        Err(StorageError::DecryptFailed { .. })
    ));
    assert!(matches!(
        key.open(&aad, &sealed.nonce, &sealed.ciphertext[..15]),
        Err(StorageError::DecryptFailed { .. })
    ));

    // AAD binds purpose and owner id: transplanting to another row or field fails.
    let other_owner = Aad::new(Purpose::ChannelStreamUrl, 102);
    assert!(matches!(
        key.open(&other_owner, &sealed.nonce, &sealed.ciphertext),
        Err(StorageError::DecryptFailed { .. })
    ));
    let other_purpose = Aad::new(Purpose::ChannelLogoUrl, 101);
    assert!(matches!(
        key.open(&other_purpose, &sealed.nonce, &sealed.ciphertext),
        Err(StorageError::DecryptFailed { purpose })
            if purpose == "channel.logo_url"
    ));

    // A different key cannot open the envelope.
    let other_key = EnvelopeKey::generate("env-other").expect("key");
    assert!(matches!(
        other_key.open(&aad, &sealed.nonce, &sealed.ciphertext),
        Err(StorageError::DecryptFailed { .. })
    ));

    // Fingerprint key: deterministic, key-dependent HMAC-SHA-256 of the exact URL.
    let fp_a = FingerprintKey::from_bytes("fp-a", [1u8; 32]);
    let fp_b = FingerprintKey::from_bytes("fp-b", [2u8; 32]);
    let one = fp_a
        .fingerprint("https://stream.demo.invalid/a")
        .expect("fp");
    let two = fp_a
        .fingerprint("https://stream.demo.invalid/a")
        .expect("fp");
    let different_url = fp_a
        .fingerprint("https://stream.demo.invalid/a?token=x")
        .expect("fp");
    let different_key = fp_b
        .fingerprint("https://stream.demo.invalid/a")
        .expect("fp");
    assert_eq!(one, two);
    assert_eq!(one.len(), 32);
    assert_ne!(one, different_url);
    assert_ne!(one, different_key);
    assert_eq!(
        format!("{fp_a:?}"),
        "FingerprintKey { key_id: \"fp-a\", key: \"<redacted>\" }"
    );
}

#[test]
fn desktop_key_host_wrap_roundtrip_and_failures() {
    let host = DesktopKeyHost::generate().expect("host");
    let raw_key = [0x5au8; 32];
    let wrapped = host.wrap_key("env-1", "envelope", &raw_key).expect("wrap");
    assert_eq!(wrapped.len(), 1 + 12 + 32 + 16);
    let unwrapped = host
        .unwrap_key("env-1", "envelope", &wrapped)
        .expect("unwrap");
    assert_eq!(*unwrapped, raw_key);

    // Another host (different KEK) cannot unwrap: backup restored on another device.
    let other_host = DesktopKeyHost::from_kek([0x11u8; 32]);
    assert!(matches!(
        other_host.unwrap_key("env-1", "envelope", &wrapped),
        Err(StorageError::KeyInvalid { key_id }) if key_id == "env-1"
    ));

    // AAD binds key_id and usage.
    assert!(matches!(
        host.unwrap_key("env-2", "envelope", &wrapped),
        Err(StorageError::KeyInvalid { .. })
    ));
    assert!(matches!(
        host.unwrap_key("env-1", "fingerprint", &wrapped),
        Err(StorageError::KeyInvalid { .. })
    ));

    // Tampered or malformed blobs are typed errors, never panics.
    let mut tampered = wrapped.clone();
    tampered[20] ^= 0x01;
    assert!(matches!(
        host.unwrap_key("env-1", "envelope", &tampered),
        Err(StorageError::KeyInvalid { .. })
    ));
    assert!(matches!(
        host.unwrap_key("env-1", "envelope", &wrapped[..60]),
        Err(StorageError::KeyInvalid { .. })
    ));
    assert!(matches!(
        host.unwrap_key("env-1", "envelope", &[0u8; 61]),
        Err(StorageError::KeyInvalid { .. })
    ));
}

// ---------------------------------------------------------------------------
// Database-backed envelope lifecycle
// ---------------------------------------------------------------------------

fn setup_data() -> (tempfile::TempDir, rusqlite::Connection, DesktopKeyHost, i64) {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "crypto.db");
    let host = DesktopKeyHost::generate().expect("host");
    bootstrap_keys(&conn, &host, T0).expect("bootstrap");
    let source_id = {
        let crypto = CryptoContext::load(&conn, &host).expect("ctx");
        let source = create_source(
            &conn,
            &crypto,
            &SourceInput::M3u {
                name: "Demo M3U sintética",
                url: DEMO_SOURCE_URL,
            },
            T0,
        )
        .expect("source");
        source.id
    };
    {
        let crypto = CryptoContext::load(&conn, &host).expect("ctx");
        refresh(
            &conn,
            &crypto,
            source_id,
            &[
                SnapshotWithLogo("Canal Demo Uno", "news.one", "U1").into(),
                SnapshotWithLogo("Canal Demo Dos", "news.two", "U2").into(),
            ],
            T0,
        );
    }
    (dir, conn, host, source_id)
}

struct SnapshotWithLogo(&'static str, &'static str, &'static str);

impl From<SnapshotWithLogo> for tivirust_storage_spike::SnapshotEntry {
    fn from(value: SnapshotWithLogo) -> Self {
        tivirust_storage_spike::SnapshotEntry::new(
            value.0,
            Some("Noticias"),
            Some(value.1),
            None,
            &format!(
                "https://stream.demo.invalid/{}.m3u8?token=DEMO_TOKEN_{}",
                value.1, value.2
            ),
            Some(&format!(
                "https://cdn.demo.invalid/{}.png?token=DEMO_LOGO_{}",
                value.1, value.2
            )),
        )
    }
}

#[test]
fn envelopes_store_ciphertext_only_and_open_with_context_aad() {
    let (_dir, conn, host, source_id) = setup_data();
    let rows = envelope_rows(&conn);
    // 1 source URL + 2 channels * (stream + logo) = 5 envelopes.
    assert_eq!(rows.len(), 5);
    for (id, purpose, key_id, nonce, ciphertext) in &rows {
        assert_eq!(key_id, "env-1");
        assert_eq!(nonce.len(), 12);
        assert!(ciphertext.len() >= 16);
        assert!(
            Purpose::parse(purpose).is_some(),
            "purpose {purpose} (#{id})"
        );
        assert!(
            !ciphertext
                .windows(9)
                .any(|window| window == b"DEMO_TOKEN" as &[u8])
        );
        assert!(
            !ciphertext
                .windows(8)
                .any(|window| window == b"DEMO_LOGO" as &[u8])
        );
    }
    let source_url = open_secret(
        &conn,
        &host,
        {
            let id: i64 = conn
                .query_row(
                    "SELECT url_secret_id FROM sources WHERE id = ?1",
                    [source_id],
                    |row| row.get(0),
                )
                .expect("source url secret");
            id
        },
        &Aad::new(Purpose::SourceUrl, source_id),
    )
    .expect("open source url");
    assert_eq!(source_url, DEMO_SOURCE_URL);

    let channels = tivirust_storage_spike::queries::list_channels(&conn, source_id).expect("list");
    assert_eq!(channels.len(), 2);
    let resolved = resolve_stream_url(&conn, &host, channels[0].id).expect("resolve");
    assert!(resolved.expose().contains("DEMO_TOKEN_U1"));
    assert_eq!(resolved.len(), resolved.expose().len());
    let rendered = format!("{resolved:?} {resolved}");
    assert!(rendered.contains("<redacted>"));
    assert!(!rendered.contains("DEMO_TOKEN"));
    assert!(!rendered.contains("stream.demo.invalid"));

    // Purpose mismatch: opening a stream envelope with logo AAD fails before decryption.
    let stream_secret: i64 = conn
        .query_row(
            "SELECT stream_url_secret_id FROM channels WHERE id = ?1",
            [channels[0].id],
            |row| row.get(0),
        )
        .expect("stream secret");
    let err = open_secret(
        &conn,
        &host,
        stream_secret,
        &Aad::new(Purpose::ChannelLogoUrl, channels[0].id),
    )
    .unwrap_err();
    assert!(matches!(
        err,
        StorageError::PurposeMismatch {
            expected: "channel.logo_url",
            ..
        }
    ));

    // AAD transplant between rows: use row 2's ciphertext with row 1's AAD/key -> auth failure.
    let rows = envelope_rows(&conn);
    let channel_two = channels[1].id;
    let channel_two_stream: i64 = conn
        .query_row(
            "SELECT stream_url_secret_id FROM channels WHERE id = ?1",
            [channel_two],
            |row| row.get(0),
        )
        .expect("stream secret 2");
    let (_, _, _, nonce_two, ciphertext_two) = rows
        .iter()
        .find(|(id, _, _, _, _)| *id == channel_two_stream)
        .expect("row 2");
    let key_row: (String, Option<Vec<u8>>) = conn
        .query_row(
            "SELECT key_id, wrapped_material FROM crypto_keys WHERE key_id = 'env-1'",
            [],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .expect("key row");
    let raw = host
        .unwrap_key(
            &key_row.0,
            "envelope",
            key_row.1.as_deref().expect("wrapped"),
        )
        .expect("unwrap");
    let key = EnvelopeKey::from_bytes("env-1", *raw);
    let err = key
        .open(
            &Aad::new(Purpose::ChannelStreamUrl, channels[0].id),
            nonce_two,
            ciphertext_two,
        )
        .unwrap_err();
    assert!(matches!(err, StorageError::DecryptFailed { .. }));
}

#[test]
fn wrong_host_missing_or_unknown_key_is_typed_and_non_secret_data_stays_readable() {
    let (_dir, conn, host, source_id) = setup_data();
    let channels = tivirust_storage_spike::queries::list_channels(&conn, source_id).expect("list");
    let channel_id = channels[0].id;
    assert!(toggle_favorite(&conn, channel_id, T0).expect("favorite"));

    // Wrong host (e.g. backup restored on another TV): wrapped material fails to unwrap.
    let other_host = DesktopKeyHost::generate().expect("other host");
    let err = CryptoContext::load(&conn, &other_host)
        .err()
        .expect("must fail");
    assert!(matches!(err, StorageError::KeyInvalid { ref key_id } if key_id == "env-1"));
    let err = resolve_stream_url(&conn, &other_host, channel_id).unwrap_err();
    assert!(matches!(err, StorageError::KeyInvalid { .. }));
    assert!(!format!("{err}").contains("DEMO_TOKEN"));
    assert!(!format!("{err}").contains("demo.invalid"));
    // Non-secret data stays readable and nothing was deleted or decrypted to clear text.
    let channels_after =
        tivirust_storage_spike::queries::list_channels(&conn, source_id).expect("list");
    assert_eq!(channels_after.len(), 2);
    assert!(channels_after[0].is_favorite);
    let envelopes: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("env count");
    assert_eq!(envelopes, 5);

    // Unknown key id.
    let err = load_envelope_key(&conn, &host, "env-404").unwrap_err();
    assert!(matches!(err, StorageError::KeyUnknown { ref key_id } if key_id == "env-404"));

    // Missing wrapped material (e.g. Keystore key unavailable): NULL -> KeyUnavailable.
    let (wrapped,): (Option<Vec<u8>>,) = {
        let mut stmt = conn
            .prepare("SELECT wrapped_material FROM crypto_keys WHERE key_id = 'env-1'")
            .expect("prepare");
        let mut rows = stmt.query([]).expect("query");
        let row = rows.next().expect("row").expect("some row");
        (row.get(0).expect("wrapped"),)
    };
    conn.execute(
        "UPDATE crypto_keys SET wrapped_material = NULL WHERE key_id = 'env-1'",
        [],
    )
    .expect("null wrapped");
    let err = CryptoContext::load(&conn, &host).err().expect("must fail");
    assert!(matches!(err, StorageError::KeyUnavailable { ref key_id } if key_id == "env-1"));
    let err = resolve_stream_url(&conn, &host, channel_id).unwrap_err();
    assert!(matches!(err, StorageError::KeyUnavailable { .. }));
    let channels_after =
        tivirust_storage_spike::queries::list_channels(&conn, source_id).expect("list");
    assert_eq!(channels_after.len(), 2);

    // Corrupt wrapped material -> KeyInvalid, still typed.
    conn.execute(
        "UPDATE crypto_keys SET wrapped_material = ?1 WHERE key_id = 'env-1'",
        params![vec![0u8; 61]],
    )
    .expect("corrupt wrapped");
    let err = resolve_stream_url(&conn, &host, channel_id).unwrap_err();
    assert!(matches!(err, StorageError::KeyInvalid { .. }));

    // Restore the wrapped material: the data was never touched and opens again.
    conn.execute(
        "UPDATE crypto_keys SET wrapped_material = ?1 WHERE key_id = 'env-1'",
        params![wrapped],
    )
    .expect("restore wrapped");
    let resolved = resolve_stream_url(&conn, &host, channel_id).expect("resolve after restore");
    assert!(resolved.expose().contains("DEMO_TOKEN_U1"));
}

#[test]
fn fingerprint_key_metadata_mismatch_is_detected() {
    let (_dir, conn, host, _source_id) = setup_data();
    conn.execute(
        "UPDATE meta SET value = 'fp-999' WHERE key = 'identity.fingerprint_key_id'",
        [],
    )
    .expect("tamper meta");
    let err = CryptoContext::load(&conn, &host).err().expect("must fail");
    assert!(matches!(err, StorageError::KeyStateMismatch { .. }));
}

#[test]
fn envelope_key_rotation_reencrypts_every_referenced_envelope() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "rotate-env.db");
    let host = DesktopKeyHost::generate().expect("host");
    bootstrap_keys(&conn, &host, T0).expect("bootstrap");
    let (source_id, epg_source_id) = {
        let crypto = CryptoContext::load(&conn, &host).expect("ctx");
        let source = create_source(
            &conn,
            &crypto,
            &SourceInput::Xtream {
                name: "Demo Xtream sintética",
                url: "https://xtream.demo.invalid/player?username=DEMO_USER_XTREAM_01&password=DEMO_PASS_XTREAM_01",
                username: "DEMO_USER_XTREAM_01",
                password: "DEMO_PASS_XTREAM_01",
            },
            T0,
        )
        .expect("source");
        let epg = create_epg_source(
            &conn,
            &crypto,
            "EPG Demo",
            "https://epg.demo.invalid/x.xml?token=DEMO_EPG_TOKEN_01",
            T0,
        )
        .expect("epg");
        (source.id, epg.id)
    };
    {
        let crypto = CryptoContext::load(&conn, &host).expect("ctx");
        let entries = vec![
            tivirust_storage_spike::SnapshotEntry::new(
                "Canal Uno",
                Some("Noticias"),
                Some("news.one"),
                None,
                "https://stream.demo.invalid/1.m3u8?token=DEMO_TOKEN_ROT1",
                Some("https://cdn.demo.invalid/1.png?token=DEMO_LOGO_ROT1"),
            ),
            entry(
                "Canal Dos",
                Some("Noticias"),
                Some("news.two"),
                "https://stream.demo.invalid/2.m3u8?token=DEMO_TOKEN_ROT2",
            ),
            entry(
                "Canal Tres",
                Some("Cine"),
                Some("news.three"),
                "https://stream.demo.invalid/3.m3u8?token=DEMO_TOKEN_ROT3",
            ),
        ];
        refresh(&conn, &crypto, source_id, &entries, T0);
        let epg_inputs = vec![EpgChannelInput {
            epg_id: "news.one".to_string(),
            display_name: Some("Uno EPG".to_string()),
            icon_url: Some("https://cdn.demo.invalid/epg/1.png?token=DEMO_ICON_ROT1".to_string()),
            programs: vec![ProgramInput {
                start_utc: T0,
                stop_utc: T0 + 3_600,
                title: "Programa Demo".to_string(),
                subtitle: None,
                description: None,
                category: None,
                episode: None,
                rating: None,
            }],
        }];
        tivirust_storage_spike::refresh_epg(
            &conn,
            &crypto,
            epg_source_id,
            &epg_inputs,
            &RefreshOptions::new(T0),
        )
        .expect("refresh epg");
        tivirust_storage_spike::remap_epg_links(&conn, source_id, T0).expect("links");
    }
    let first_channel: i64 = conn
        .query_row(
            "SELECT id FROM channels ORDER BY ordinal LIMIT 1",
            [],
            |row| row.get(0),
        )
        .expect("channel");
    assert!(toggle_favorite(&conn, first_channel, T0).expect("favorite"));

    let expected = collect_expected(&conn, &host);
    // Xtream source: url+user+pass (3); 3 channels: stream(3) + logo(1) = 4; epg source url(1); epg icon(1) = 9.
    assert_eq!(expected.len(), 9);
    let before_rows = envelope_rows(&conn);
    let before_nonces: std::collections::BTreeMap<i64, Vec<u8>> = before_rows
        .iter()
        .map(|(id, _, _, nonce, _)| (*id, nonce.clone()))
        .collect();

    // Insert one orphan envelope to verify rotation's orphan cleanup.
    let orphan_id = {
        let crypto = CryptoContext::load(&conn, &host).expect("ctx");
        insert_secret(
            &conn,
            &crypto.envelope_key,
            Purpose::ChannelLogoUrl,
            999_999,
            "https://orphan.demo.invalid/x?token=DEMO_ORPHAN",
            T0,
        )
        .expect("orphan")
    };

    let report = rotate_envelope_key(&conn, &host, T1).expect("rotate envelope");
    assert_eq!(report.old_key_id, "env-1");
    assert_eq!(report.new_key_id, "env-2");
    assert_eq!(report.reencrypted, expected.len());
    assert_eq!(report.orphans_deleted, 1);

    // Keys: only env-2 active; env-1 and the orphan are gone; fp-1 untouched.
    let key_ids = keys_by_id(&conn);
    assert!(key_ids.contains("env-2"));
    assert!(key_ids.contains("fp-1"));
    assert!(!key_ids.contains("env-1"));
    let active: Vec<(String, String)> = {
        let mut stmt = conn
            .prepare("SELECT key_id, usage FROM crypto_keys WHERE state = 'active' ORDER BY usage")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(
        active,
        vec![
            ("env-2".to_string(), "envelope".to_string()),
            ("fp-1".to_string(), "fingerprint".to_string())
        ]
    );
    let orphan_gone: i64 = conn
        .query_row(
            "SELECT count(*) FROM secret_envelopes WHERE id = ?1",
            [orphan_id],
            |row| row.get(0),
        )
        .expect("orphan gone");
    assert_eq!(orphan_gone, 0);

    // Every referenced envelope: same plaintext, new key, new nonce, new ciphertext.
    let after_rows = envelope_rows(&conn);
    assert_eq!(after_rows.len(), expected.len());
    let after_by_id: std::collections::BTreeMap<i64, &(i64, String, String, Vec<u8>, Vec<u8>)> =
        after_rows.iter().map(|row| (row.0, row)).collect();
    for (envelope_id, aad, plaintext) in &expected {
        let row = after_by_id.get(envelope_id).expect("envelope row");
        assert_eq!(row.2, "env-2");
        assert_ne!(before_nonces.get(envelope_id).expect("old nonce"), &row.3);
        let opened = open_secret(&conn, &host, *envelope_id, aad).expect("open rotated");
        assert_eq!(&opened, plaintext);
    }

    // New writes use the new key; refresh on the same snapshot still matches (no new rows).
    let crypto = CryptoContext::load(&conn, &host).expect("ctx after rotation");
    assert_eq!(crypto.envelope_key.key_id(), "env-2");
    let entries = vec![
        tivirust_storage_spike::SnapshotEntry::new(
            "Canal Uno",
            Some("Noticias"),
            Some("news.one"),
            None,
            "https://stream.demo.invalid/1.m3u8?token=DEMO_TOKEN_ROT1",
            Some("https://cdn.demo.invalid/1.png?token=DEMO_LOGO_ROT1"),
        ),
        entry(
            "Canal Dos",
            Some("Noticias"),
            Some("news.two"),
            "https://stream.demo.invalid/2.m3u8?token=DEMO_TOKEN_ROT2",
        ),
        entry(
            "Canal Tres",
            Some("Cine"),
            Some("news.three"),
            "https://stream.demo.invalid/3.m3u8?token=DEMO_TOKEN_ROT3",
        ),
    ];
    let report = refresh(&conn, &crypto, source_id, &entries, T2);
    assert_eq!(report.channels_created, 0);
    assert_eq!(report.channels_updated, 3);
    assert_eq!(report.channels_removed, 0);
    let resolved = resolve_stream_url(&conn, &host, first_channel).expect("resolve");
    assert!(resolved.expose().contains("DEMO_TOKEN_ROT1"));
    let favorites: i64 = conn
        .query_row(
            "SELECT count(*) FROM favorites WHERE channel_id = ?1",
            [first_channel],
            |row| row.get(0),
        )
        .expect("favorite");
    assert_eq!(favorites, 1);

    // Failure path: tamper one envelope, rotation must roll back completely.
    let (target_id, target_purpose): (i64, String) = {
        let mut stmt = conn
            .prepare("SELECT id, purpose FROM secret_envelopes WHERE purpose = 'channel.logo_url' ORDER BY id LIMIT 1")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row"))
            .next()
            .expect("logo envelope")
    };
    let (ciphertext,): (Vec<u8>,) = {
        let mut stmt = conn
            .prepare("SELECT ciphertext FROM secret_envelopes WHERE id = ?1")
            .expect("prepare");
        let mut rows = stmt.query([target_id]).expect("query");
        let row = rows.next().expect("row").expect("some row");
        (row.get(0).expect("ciphertext"),)
    };
    let mut tampered = ciphertext;
    tampered[0] ^= 0xFF;
    conn.execute(
        "UPDATE secret_envelopes SET ciphertext = ?1 WHERE id = ?2",
        params![tampered, target_id],
    )
    .expect("tamper");
    let rows_before_failure = envelope_rows(&conn);
    let keys_before_failure = key_rows(&conn);

    let err = rotate_envelope_key(&conn, &host, T2 + 60).unwrap_err();
    match err {
        StorageError::DecryptFailed { purpose } => assert_eq!(purpose, target_purpose),
        other => panic!("expected DecryptFailed, got {other:?}"),
    }
    assert_eq!(
        key_rows(&conn),
        keys_before_failure,
        "failed rotation must roll back key changes"
    );
    assert_eq!(
        envelope_rows(&conn),
        rows_before_failure,
        "failed rotation must roll back every re-encrypted envelope"
    );
    // Without the tampered logo, the other envelopes are still readable.
    let other_channel: i64 = conn
        .query_row(
            "SELECT id FROM channels WHERE logo_url_secret_id IS NULL ORDER BY ordinal LIMIT 1",
            [],
            |row| row.get(0),
        )
        .expect("channel without logo");
    let resolved =
        resolve_stream_url(&conn, &host, other_channel).expect("other stream still resolves");
    assert!(
        resolved
            .expose()
            .starts_with("https://stream.demo.invalid/")
    );
}

#[test]
fn fingerprint_rotation_rehashes_channels_and_drops_only_url_fp_aliases() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (conn, _path) = open_fresh(&dir, "rotate-fp.db");
    let host = DesktopKeyHost::generate().expect("host");
    bootstrap_keys(&conn, &host, T0).expect("bootstrap");
    let source_id = {
        let crypto = CryptoContext::load(&conn, &host).expect("ctx");
        let source = create_source(
            &conn,
            &crypto,
            &SourceInput::M3u {
                name: "Demo M3U sintética",
                url: DEMO_SOURCE_URL,
            },
            T0,
        )
        .expect("source");
        source.id
    };
    let u_a1 = "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_FP_A1";
    let u_a2 = "https://stream.demo.invalid/a.m3u8?token=DEMO_TOKEN_FP_A2";
    let u_b1 = "https://stream.demo.invalid/b.m3u8?token=DEMO_TOKEN_FP_B1";
    let u_c1 = "https://stream.demo.invalid/c.m3u8?token=DEMO_TOKEN_FP_C1";
    {
        let crypto = CryptoContext::load(&conn, &host).expect("ctx");
        refresh(
            &conn,
            &crypto,
            source_id,
            &[
                entry("Canal A", Some("G"), Some("a"), u_a1),
                entry("Canal B", Some("G"), Some("b"), u_b1),
                entry("Canal C", Some("G"), Some("c"), u_c1),
            ],
            T0,
        );
        // T1 creates: url_fp alias on A (URL rotation), tvg_id alias on B (tvg change),
        // name_group alias on C (name change).
        refresh(
            &conn,
            &crypto,
            source_id,
            &[
                entry("Canal A", Some("G"), Some("a"), u_a2),
                entry("Canal B", Some("G"), Some("b2"), u_b1),
                entry("Canal C HD", Some("G"), Some("c"), u_c1),
            ],
            T1,
        );
    }
    let ids_before: Vec<i64> = {
        let mut stmt = conn
            .prepare("SELECT id FROM channels ORDER BY ordinal")
            .expect("prepare");
        let rows = stmt.query_map([], |row| row.get(0)).expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    let fingerprints_before: Vec<(i64, Vec<u8>)> = {
        let mut stmt = conn
            .prepare("SELECT id, url_fingerprint FROM channels ORDER BY id")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    let alias_counts: Vec<(String, i64)> = {
        let mut stmt = conn
            .prepare("SELECT kind, count(*) FROM channel_aliases GROUP BY kind ORDER BY kind")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(
        alias_counts,
        vec![
            ("name_group".to_string(), 1),
            ("tvg_id".to_string(), 1),
            ("url_fp".to_string(), 1)
        ]
    );

    let report = rotate_fingerprint_key(&conn, &host, T2).expect("rotate fingerprint");
    assert_eq!(report.old_key_id, "fp-1");
    assert_eq!(report.new_key_id, "fp-2");
    assert_eq!(report.channels_rehashed, 3);
    assert_eq!(report.url_fp_aliases_dropped, 1);

    // Updated meta and key rows; env-1 untouched.
    let meta_value: String = conn
        .query_row(
            "SELECT value FROM meta WHERE key = 'identity.fingerprint_key_id'",
            [],
            |row| row.get(0),
        )
        .expect("meta");
    assert_eq!(meta_value, "fp-2");
    let key_ids = keys_by_id(&conn);
    assert!(key_ids.contains("fp-2"));
    assert!(key_ids.contains("env-1"));
    assert!(!key_ids.contains("fp-1"));

    // Fingerprints were recomputed with the new key from the decrypted URLs.
    let fp_key = active_fingerprint_key(&conn, &host).expect("active fp");
    assert_eq!(fp_key.key_id(), "fp-2");
    let expected_urls = [u_a2, u_b1, u_c1];
    let fingerprints_after: Vec<(i64, Vec<u8>)> = {
        let mut stmt = conn
            .prepare("SELECT id, url_fingerprint FROM channels ORDER BY ordinal")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    for (index, (id, fingerprint)) in fingerprints_after.iter().enumerate() {
        let expected = fp_key.fingerprint(expected_urls[index]).expect("fp");
        assert_eq!(fingerprint.as_slice(), expected.as_slice());
        let old = fingerprints_before
            .iter()
            .find(|(old_id, _)| old_id == id)
            .expect("old fp");
        assert_ne!(
            &old.1, fingerprint,
            "fingerprint should change with the new key"
        );
    }

    // Only url_fp aliases are discarded.
    let aliases_after: Vec<(i64, String, Vec<u8>)> = {
        let mut stmt = conn
            .prepare(
                "SELECT channel_id, kind, value FROM channel_aliases ORDER BY kind, channel_id",
            )
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(aliases_after.len(), 2);
    assert!(
        aliases_after
            .iter()
            .any(|(_, kind, value)| kind == "tvg_id" && value == b"b")
    );
    assert!(
        aliases_after
            .iter()
            .any(|(_, kind, _)| kind == "name_group")
    );
    assert!(aliases_after.iter().all(|(_, kind, _)| kind != "url_fp"));

    // Refreshing with the current snapshot still matches all three ids (fingerprints are
    // consistent with the new key). Then a candidate with A's old URL cannot piggyback on
    // the dropped url_fp alias: it becomes a new row and old A becomes a tombstone.
    let crypto = CryptoContext::load(&conn, &host).expect("ctx");
    let report = refresh(
        &conn,
        &crypto,
        source_id,
        &[
            entry("Canal A", Some("G"), Some("a"), u_a2),
            entry("Canal B", Some("G"), Some("b2"), u_b1),
            entry("Canal C HD", Some("G"), Some("c"), u_c1),
        ],
        T2 + 60,
    );
    assert_eq!(report.channels_created, 0);
    assert_eq!(report.channels_updated, 3);
    let report = refresh(
        &conn,
        &crypto,
        source_id,
        &[
            entry("Canal A Antiguo", Some("G"), Some("z"), u_a1),
            entry("Canal B", Some("G"), Some("b2"), u_b1),
            entry("Canal C HD", Some("G"), Some("c"), u_c1),
        ],
        T2 + 120,
    );
    assert_eq!(report.channels_created, 1);
    assert_eq!(report.channels_removed, 1);
    assert_eq!(report.channels_updated, 2);
    let _ = ids_before;

    // Failure path: tamper a stream envelope -> rotation aborts and changes nothing.
    let fingerprints_before_failure: Vec<(i64, Vec<u8>)> = {
        let mut stmt = conn
            .prepare("SELECT id, url_fingerprint FROM channels ORDER BY id")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    let keys_before_failure = key_rows(&conn);
    let meta_before_failure: String = conn
        .query_row(
            "SELECT value FROM meta WHERE key = 'identity.fingerprint_key_id'",
            [],
            |row| row.get(0),
        )
        .expect("meta");
    let aliases_before_failure: i64 = conn
        .query_row("SELECT count(*) FROM channel_aliases", [], |row| row.get(0))
        .expect("aliases");
    let (target_id, ciphertext): (i64, Vec<u8>) = conn
        .query_row("SELECT id, ciphertext FROM secret_envelopes WHERE purpose = 'channel.stream_url' ORDER BY id LIMIT 1", [], |row| Ok((row.get(0)?, row.get(1)?)))
        .expect("stream envelope");
    let mut tampered = ciphertext;
    tampered[3] ^= 0x55;
    conn.execute(
        "UPDATE secret_envelopes SET ciphertext = ?1 WHERE id = ?2",
        params![tampered, target_id],
    )
    .expect("tamper");
    let err = rotate_fingerprint_key(&conn, &host, T2 + 240).unwrap_err();
    assert!(matches!(err, StorageError::DecryptFailed { .. }));
    assert_eq!(key_rows(&conn), keys_before_failure);
    let meta_after_failure: String = conn
        .query_row(
            "SELECT value FROM meta WHERE key = 'identity.fingerprint_key_id'",
            [],
            |row| row.get(0),
        )
        .expect("meta");
    assert_eq!(meta_after_failure, meta_before_failure);
    let fingerprints_after_failure: Vec<(i64, Vec<u8>)> = {
        let mut stmt = conn
            .prepare("SELECT id, url_fingerprint FROM channels ORDER BY id")
            .expect("prepare");
        let rows = stmt
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?)))
            .expect("query");
        rows.map(|row| row.expect("row")).collect()
    };
    assert_eq!(fingerprints_after_failure, fingerprints_before_failure);
    let aliases_after_failure: i64 = conn
        .query_row("SELECT count(*) FROM channel_aliases", [], |row| row.get(0))
        .expect("aliases");
    assert_eq!(aliases_after_failure, aliases_before_failure);
}

#[test]
fn orphan_gc_removes_only_unreferenced_envelopes() {
    let (_dir, conn, host, _source_id) = setup_data();
    let before: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("count");
    {
        let crypto = CryptoContext::load(&conn, &host).expect("ctx");
        insert_secret(
            &conn,
            &crypto.envelope_key,
            Purpose::ChannelLogoUrl,
            424_242,
            "https://orphan.demo.invalid/x?token=DEMO_ORPHAN_GC",
            T0,
        )
        .expect("orphan");
    }
    let during: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("count");
    assert_eq!(during, before + 1);
    assert_eq!(gc_orphan_secrets(&conn).expect("gc"), 1);
    let after: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("count");
    assert_eq!(after, before);

    // Deleting a source also leaves no orphan envelopes.
    let source_id: i64 = conn
        .query_row("SELECT id FROM sources ORDER BY id LIMIT 1", [], |row| {
            row.get(0)
        })
        .expect("source");
    delete_source(&conn, source_id).expect("delete source");
    assert_eq!(gc_orphan_secrets(&conn).expect("gc after delete"), 0);
    let remaining: i64 = conn
        .query_row("SELECT count(*) FROM secret_envelopes", [], |row| {
            row.get(0)
        })
        .expect("count");
    assert_eq!(remaining, 0);
}
