-- =====================================================================
-- TiviRust · esquema SQLite v1 (AG-007, docs/spikes/persistence.md §3)
-- Requiere SQLite >= 3.38 (STRICT + json_valid). Fechas: epoch UTC (s).
-- No contiene BEGIN/COMMIT ni PRAGMAs de conexión: los gestiona el runner.
-- `schema_migrations` es el bootstrap del runner (ver src/migrations.rs).
-- application_id = 0x54565253 y user_version los fija el runner.
-- =====================================================================

-- Metadatos internos NO secretos (identity.version, identity.fingerprint_key_id, ...)
CREATE TABLE meta (
    key   TEXT PRIMARY KEY NOT NULL CHECK (length(key) BETWEEN 1 AND 128),
    value TEXT NOT NULL
) STRICT;

-- Metadatos de clave. El material en claro NUNCA se guarda aquí.
CREATE TABLE crypto_keys (
    key_id           TEXT PRIMARY KEY NOT NULL CHECK (length(key_id) BETWEEN 1 AND 64),
    usage            TEXT NOT NULL CHECK (usage IN ('envelope','fingerprint')),
    algorithm        TEXT NOT NULL CHECK (length(algorithm) BETWEEN 1 AND 64),
    state            TEXT NOT NULL CHECK (state IN ('active','retired')),
    keystore_alias   TEXT CHECK (keystore_alias IS NULL OR length(keystore_alias) BETWEEN 1 AND 255),
    wrapped_material BLOB,  -- clave de 32 B envuelta por el host; formato del host; NULL si no aplica
    created_at_utc   INTEGER NOT NULL,
    retired_at_utc   INTEGER,
    CHECK (state = 'active' OR retired_at_utc IS NOT NULL),
    CHECK (retired_at_utc IS NULL OR retired_at_utc >= created_at_utc)
) STRICT;

CREATE UNIQUE INDEX crypto_keys_one_active_per_usage
    ON crypto_keys (usage) WHERE state = 'active';

-- Catálogo de propósitos de sobre admitidos por la app (añadir uno = INSERT en migración)
CREATE TABLE secret_purposes (
    purpose TEXT PRIMARY KEY NOT NULL CHECK (length(purpose) BETWEEN 1 AND 64)
) STRICT;

INSERT INTO secret_purposes (purpose) VALUES
    ('source.url'), ('source.username'), ('source.password'),
    ('epg_source.url'), ('channel.stream_url'), ('channel.logo_url'),
    ('epg_channel.icon_url');

-- Sobres cifrados a nivel de campo: ciphertext = ciphertexto || tag (AES-256-GCM, tag 16 B)
CREATE TABLE secret_envelopes (
    id               INTEGER PRIMARY KEY NOT NULL,
    purpose          TEXT NOT NULL REFERENCES secret_purposes(purpose) ON DELETE RESTRICT,
    envelope_version INTEGER NOT NULL CHECK (envelope_version = 1),
    key_id           TEXT NOT NULL REFERENCES crypto_keys(key_id) ON DELETE RESTRICT,
    nonce            BLOB NOT NULL CHECK (length(nonce) BETWEEN 12 AND 24),
    ciphertext       BLOB NOT NULL CHECK (length(ciphertext) >= 16),
    created_at_utc   INTEGER NOT NULL,
    updated_at_utc   INTEGER NOT NULL,
    CHECK (updated_at_utc >= created_at_utc)
) STRICT;

CREATE UNIQUE INDEX secret_envelopes_nonce_uq ON secret_envelopes (key_id, nonce); -- guarda contra reutilización accidental
CREATE INDEX secret_envelopes_by_key ON secret_envelopes (key_id);

-- Fuentes (playlists M3U o Xtream). usuario/contraseña solo para Xtream.
CREATE TABLE sources (
    id                  INTEGER PRIMARY KEY NOT NULL,
    kind                TEXT NOT NULL CHECK (kind IN ('m3u','xtream')),
    name                TEXT NOT NULL CHECK (length(trim(name)) > 0),
    enabled             INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0,1)),
    url_secret_id       INTEGER NOT NULL REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    username_secret_id  INTEGER REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    password_secret_id  INTEGER REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    display_host        TEXT CHECK (display_host IS NULL OR (
                            length(display_host) BETWEEN 1 AND 255
                            AND instr(display_host, '@') = 0
                            AND instr(display_host, '/') = 0
                            AND instr(display_host, '?') = 0
                            AND instr(display_host, '#') = 0)),
    etag                TEXT,
    last_modified       TEXT,
    last_attempt_at_utc INTEGER,
    last_ok_at_utc      INTEGER,
    last_error_code     TEXT CHECK (last_error_code IS NULL OR length(last_error_code) BETWEEN 1 AND 64),
    created_at_utc      INTEGER NOT NULL,
    updated_at_utc      INTEGER NOT NULL,
    CHECK (updated_at_utc >= created_at_utc),
    CHECK (kind <> 'xtream' OR (username_secret_id IS NOT NULL AND password_secret_id IS NOT NULL)),
    CHECK (kind <> 'm3u' OR (username_secret_id IS NULL AND password_secret_id IS NULL)),
    CHECK (last_ok_at_utc IS NULL OR last_attempt_at_utc IS NOT NULL)
) STRICT;

-- Fuentes EPG (XMLTV). v1 solo XMLTV remoto; otros formatos/fuentes locales = migración.
CREATE TABLE epg_sources (
    id                  INTEGER PRIMARY KEY NOT NULL,
    name                TEXT NOT NULL CHECK (length(trim(name)) > 0),
    enabled             INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0,1)),
    url_secret_id       INTEGER NOT NULL REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    display_host        TEXT CHECK (display_host IS NULL OR (
                            length(display_host) BETWEEN 1 AND 255
                            AND instr(display_host, '@') = 0
                            AND instr(display_host, '/') = 0
                            AND instr(display_host, '?') = 0
                            AND instr(display_host, '#') = 0)),
    etag                TEXT,
    last_modified       TEXT,
    last_attempt_at_utc INTEGER,
    last_ok_at_utc      INTEGER,
    last_error_code     TEXT CHECK (last_error_code IS NULL OR length(last_error_code) BETWEEN 1 AND 64),
    created_at_utc      INTEGER NOT NULL,
    updated_at_utc      INTEGER NOT NULL,
    CHECK (updated_at_utc >= created_at_utc),
    CHECK (last_ok_at_utc IS NULL OR last_attempt_at_utc IS NOT NULL)
) STRICT;

-- Historial de intentos de refresco (canales o EPG; exactamente uno de los dos FKs).
-- outcome NULL = en curso; al arrancar, un run NULL se marca 'interrupted'.
CREATE TABLE refresh_runs (
    id                   INTEGER PRIMARY KEY NOT NULL,
    source_id            INTEGER REFERENCES sources(id) ON DELETE CASCADE,
    epg_source_id        INTEGER REFERENCES epg_sources(id) ON DELETE CASCADE,
    trigger_kind         TEXT NOT NULL CHECK (trigger_kind IN ('manual','scheduled','startup','import')),
    started_at_utc       INTEGER NOT NULL,
    finished_at_utc      INTEGER,
    outcome              TEXT CHECK (outcome IS NULL OR outcome IN ('ok','failed','cancelled','interrupted')),
    http_status          INTEGER CHECK (http_status IS NULL OR http_status BETWEEN 100 AND 599),
    error_code           TEXT CHECK (error_code IS NULL OR length(error_code) BETWEEN 1 AND 64),
    channels_seen        INTEGER NOT NULL DEFAULT 0 CHECK (channels_seen >= 0),
    channels_created     INTEGER NOT NULL DEFAULT 0 CHECK (channels_created >= 0),
    channels_updated     INTEGER NOT NULL DEFAULT 0 CHECK (channels_updated >= 0),
    channels_revived     INTEGER NOT NULL DEFAULT 0 CHECK (channels_revived >= 0),
    channels_removed     INTEGER NOT NULL DEFAULT 0 CHECK (channels_removed >= 0),
    programs_seen        INTEGER NOT NULL DEFAULT 0 CHECK (programs_seen >= 0),
    programs_written     INTEGER NOT NULL DEFAULT 0 CHECK (programs_written >= 0),
    CHECK ((source_id IS NOT NULL) + (epg_source_id IS NOT NULL) = 1),
    CHECK (finished_at_utc IS NULL OR finished_at_utc >= started_at_utc),
    CHECK (outcome IS NULL OR finished_at_utc IS NOT NULL)
) STRICT;

CREATE INDEX refresh_runs_by_source ON refresh_runs (source_id, started_at_utc DESC);
CREATE INDEX refresh_runs_by_epg_source ON refresh_runs (epg_source_id, started_at_utc DESC);

-- Grupos por fuente. name_key = normalización de name; identidad de grupo = (source_id, name_key).
CREATE TABLE groups (
    id                INTEGER PRIMARY KEY NOT NULL,
    source_id         INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    name              TEXT NOT NULL CHECK (length(trim(name)) > 0),
    name_key          TEXT NOT NULL CHECK (length(name_key) > 0),
    sort_order        INTEGER NOT NULL DEFAULT 0,
    first_seen_at_utc INTEGER NOT NULL,
    last_seen_at_utc  INTEGER NOT NULL,
    UNIQUE (source_id, name_key)
) STRICT;

-- Canales. id = identidad estable (sobrevive a renombrados). Señales actuales desnormalizadas
-- para el emparejamiento; group_key = '' significa "sin grupo".
CREATE TABLE channels (
    id                   INTEGER PRIMARY KEY NOT NULL,
    source_id            INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    group_id             INTEGER REFERENCES groups(id) ON DELETE SET NULL,
    group_key            TEXT NOT NULL DEFAULT '',
    name                 TEXT NOT NULL CHECK (length(trim(name)) > 0),
    name_key             TEXT NOT NULL CHECK (length(name_key) > 0),
    tvg_id               TEXT CHECK (tvg_id IS NULL OR length(trim(tvg_id)) > 0),
    stream_key           TEXT CHECK (stream_key IS NULL OR length(trim(stream_key)) > 0),
    url_fingerprint      BLOB NOT NULL CHECK (length(url_fingerprint) = 32), -- HMAC-SHA-256
    ordinal              INTEGER NOT NULL CHECK (ordinal >= 0),
    stream_url_secret_id INTEGER NOT NULL REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    logo_url_secret_id   INTEGER REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    first_seen_at_utc    INTEGER NOT NULL,
    last_seen_at_utc     INTEGER NOT NULL,
    removed_at_utc       INTEGER,          -- NULL = activo; fecha = tombstone
    last_seen_refresh_id INTEGER REFERENCES refresh_runs(id) ON DELETE SET NULL,
    CHECK (removed_at_utc IS NULL OR removed_at_utc >= first_seen_at_utc),
    CHECK (last_seen_at_utc >= first_seen_at_utc)
) STRICT;

CREATE UNIQUE INDEX channels_stream_key_uq
    ON channels (source_id, stream_key) WHERE stream_key IS NOT NULL AND removed_at_utc IS NULL;
CREATE INDEX channels_active_order
    ON channels (source_id, ordinal) WHERE removed_at_utc IS NULL;
CREATE INDEX channels_active_by_group
    ON channels (group_id, ordinal) WHERE removed_at_utc IS NULL;
CREATE INDEX channels_active_by_name
    ON channels (source_id, name_key) WHERE removed_at_utc IS NULL;
CREATE INDEX channels_by_source_all ON channels (source_id, removed_at_utc, ordinal);
CREATE INDEX channels_by_tvg_id ON channels (source_id, tvg_id) WHERE tvg_id IS NOT NULL;
CREATE INDEX channels_by_url_fp ON channels (source_id, url_fingerprint);
CREATE INDEX channels_by_last_seen_refresh ON channels (last_seen_refresh_id);

-- Alias históricos de señales (para cambios encadenados o reversiones).
-- value: tvg_id = bytes UTF-8; name_group = name_key || 0x1F || group_key; url_fp = 32 B.
CREATE TABLE channel_aliases (
    channel_id        INTEGER NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    kind              TEXT NOT NULL CHECK (kind IN ('tvg_id','name_group','url_fp')),
    value             BLOB NOT NULL CHECK (length(value) > 0),
    first_seen_at_utc INTEGER NOT NULL,
    last_seen_at_utc  INTEGER NOT NULL,
    PRIMARY KEY (channel_id, kind, value),
    CHECK (last_seen_at_utc >= first_seen_at_utc)
) STRICT;

CREATE INDEX channel_aliases_lookup ON channel_aliases (kind, value);

-- Asignación fuente ↔ fuente EPG (n:m, con prioridad; menor = antes).
CREATE TABLE source_epg_sources (
    source_id      INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    epg_source_id  INTEGER NOT NULL REFERENCES epg_sources(id) ON DELETE CASCADE,
    priority       INTEGER NOT NULL DEFAULT 0,
    created_at_utc INTEGER NOT NULL,
    PRIMARY KEY (source_id, epg_source_id)
) STRICT;

CREATE INDEX source_epg_sources_by_epg ON source_epg_sources (epg_source_id);

-- Canales EPG (<channel id="...">), únicos por fuente EPG. Se hace upsert por (epg_source_id, epg_id).
CREATE TABLE epg_channels (
    id                 INTEGER PRIMARY KEY NOT NULL,
    epg_source_id      INTEGER NOT NULL REFERENCES epg_sources(id) ON DELETE CASCADE,
    epg_id             TEXT NOT NULL CHECK (length(trim(epg_id)) > 0),
    display_name       TEXT CHECK (display_name IS NULL OR length(trim(display_name)) > 0),
    display_name_key   TEXT,
    icon_url_secret_id INTEGER REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    first_seen_at_utc  INTEGER NOT NULL,
    last_seen_at_utc   INTEGER NOT NULL,
    UNIQUE (epg_source_id, epg_id)
) STRICT;

CREATE INDEX epg_channels_by_name ON epg_channels (epg_source_id, display_name_key);

-- Programas EPG. Sin identidad estable propia en v1 (nada los referencia aún): se reemplazan
-- por fuente EPG en una transacción. start/stop en UTC; stop_utc > start_utc.
CREATE TABLE epg_programs (
    id             INTEGER PRIMARY KEY NOT NULL,
    epg_channel_id INTEGER NOT NULL REFERENCES epg_channels(id) ON DELETE CASCADE,
    start_utc      INTEGER NOT NULL,
    stop_utc       INTEGER NOT NULL,
    title          TEXT NOT NULL CHECK (length(trim(title)) > 0),
    subtitle       TEXT,
    description    TEXT,
    category       TEXT,
    episode        TEXT,
    rating         TEXT,
    extra_json     TEXT CHECK (extra_json IS NULL OR json_valid(extra_json)),
    CHECK (stop_utc > start_utc)
) STRICT;

CREATE INDEX epg_programs_window ON epg_programs (epg_channel_id, start_utc, stop_utc);
CREATE INDEX epg_programs_by_stop ON epg_programs (stop_utc);

-- Mapeo canal ↔ canal EPG: como máximo UNO por canal; varios canales pueden apuntar al mismo.
-- 'manual' nunca lo pisa el remapeo automático; los 'auto_*' se recalculan.
CREATE TABLE channel_epg_links (
    channel_id     INTEGER PRIMARY KEY NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    epg_channel_id INTEGER NOT NULL REFERENCES epg_channels(id) ON DELETE CASCADE,
    match_kind     TEXT NOT NULL CHECK (match_kind IN ('auto_tvg_id','auto_name','manual')),
    created_at_utc INTEGER NOT NULL,
    updated_at_utc INTEGER NOT NULL,
    CHECK (updated_at_utc >= created_at_utc)
) STRICT;

CREATE INDEX channel_epg_links_by_epg_channel ON channel_epg_links (epg_channel_id);

-- Favoritos: una fila por canal. ON DELETE CASCADE solo al purgar de verdad el canal (con su favorito).
CREATE TABLE favorites (
    channel_id     INTEGER PRIMARY KEY NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    created_at_utc INTEGER NOT NULL
) STRICT;

-- Historial v1 = recientes por canal (upsert). Si producto pide log de eventos, tabla nueva.
CREATE TABLE watch_history (
    channel_id          INTEGER PRIMARY KEY NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    last_watched_at_utc INTEGER NOT NULL,
    watch_count         INTEGER NOT NULL DEFAULT 1 CHECK (watch_count >= 1)
) STRICT;

CREATE INDEX watch_history_recent ON watch_history (last_watched_at_utc DESC);

-- Ajustes de app: JSON canónico por clave (validación de forma/tipo por registro de claves).
-- NUNCA secretos aquí: tokens -> secret_envelopes con purpose propio.
CREATE TABLE settings (
    key            TEXT PRIMARY KEY NOT NULL CHECK (length(key) BETWEEN 1 AND 128),
    value_json     TEXT NOT NULL CHECK (json_valid(value_json) AND length(value_json) <= 65536),
    updated_at_utc INTEGER NOT NULL
) STRICT;

-- Semillas internas no secretas del v1.
INSERT INTO meta (key, value) VALUES
    ('identity.version', '1'),
    ('next_source_id', '1'),
    ('next_channel_id', '1');
