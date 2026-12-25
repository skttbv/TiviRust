# TiviRust storage spike (`tivirust-storage-spike`)

**Spike de escritorio, no código de producto.** Crate Rust aislado (con `[workspace]` propio; NO es miembro del workspace raíz) que valida en macOS/aarch64, con datos 100 % sintéticos, los supuestos de [ADR-0006](../../docs/adr/0006-persistence-and-credentials.md) y del anexo [AG-007](../../docs/spikes/persistence.md):

- SQLite embebido con `rusqlite` 0.44.0 (`bundled`, SQLite 3.55.0), DDL v1 del anexo (18 tablas `STRICT`, índices parciales, CHECK/FK) y runner de migraciones propio (`schema_migrations` + `PRAGMA user_version`, checksums SHA-256, backup `VACUUM INTO` verificado, `quick_check`, rollback).
- Cifrado de campo AES-256-GCM con AAD contextual (`tivirust.secret.v1\0<purpose>\0<table>\0<id>\0<field>`), nonce aleatorio de 96 bits, tag de 128 bits, `secret_envelopes`, y **host de claves de prueba de escritorio** (`DesktopKeyHost`, KEK en memoria) — **no es Android Keystore**.
- Reglas de identidad `identity.version = 1` (niveles 1–9, unicidad mutua, alias, tombstones, guardia de snapshot <50 %, purga >90 días sin favorito/historial) y emparejamiento XOR en `match_channels`.
- EPG (upsert de canales, reemplazo de programas, enlaces `auto_tvg_id` y preservación de `manual`), favoritos/historial, ajustes validados, borrado de fuentes y GC de sobres.
- Consultas representativas, `EXPLAIN QUERY PLAN` y benchmark release reproducible con p50/p95, tamaños de BD/WAL y picos de WAL.

Evidencia cruda de la última ejecución:

- [`bench-results/bench-release-20261225-101400.txt`](bench-results/bench-release-20261225-101400.txt) — **ejecución canónica** (salida completa de `./target/release/bench`; equivale a `cargo run --release --bin bench` sin las líneas de Cargo).
- [`bench-results/bench-release-20261225-101617-repeat.txt`](bench-results/bench-release-20261225-101617-repeat.txt) — **repetición de variabilidad** del mismo binario, usada para el rango de p95.
- [`bench-results/cargo-test-20261225.txt`](bench-results/cargo-test-20261225.txt) — salida de `cargo test`.
- Informe de sesión con comandos, cifras, incidencias y texto sugerido para §9 del anexo: `local/wave2-data/storage-spike/report.md` (fuera de Git).

## Qué NO se ha verificado

Nada de esto debe leerse como verificado por este spike:

- **Android / NDK / `cargo-ndk`**: no se ha compilado ni ejecutado en Android. Solo macOS aarch64.
- **Android Keystore / TEE / StrongBox / hardware-backed**: no se ha usado. `DesktopKeyHost` mete una KEK de 32 B en memoria del proceso y envuelve/desenvuelve con AES-256-GCM; `keystore_alias` es `NULL`. No hay no-exportabilidad, ni atestación, ni medición de nivel de seguridad.
- **Auto Backup / D2D / `allowBackup` / `dataExtractionRules`**: no se ha probado en Android. Solo se simula la pérdida de la KEK abriendo la BD con otro host (la apertura de sobres falla con error tipado y los datos no secretos siguen legibles).
- **TV real / gama media / ABI arm64-v8a/armeabi-v7a / memoria**: las cifras son de un Apple M4 Pro de escritorio con caché caliente; no hay presupuesto de memoria (RSS) medido ni arranque en frío real.
- **`cargo audit` / `cargo deny` / SBOM / revisión de avisos**: no ejecutados; las versiones se fijaron en `Cargo.lock`.
- **SQLCipher** y **cifrado de historial/metadatos**: fuera del spike.
- **Restauración automática** desde el backup tras un `quick_check` fallido: el runner conserva el backup verificado y devuelve error; la restauración es un paso manual pendiente en Fase 1.
- **Corte de energía / durabilidad**: no se simula. Los benchmarks usan `synchronous=NORMAL` salvo la migración (`FULL`) y una comparativa puntual de toggle con `FULL`.
- **Parseo M3U/XMLTV, red, descarga y decodificación de URLs**: fuera de alcance; los benchmarks miden solo la parte de BD y cripto con snapshots ya en memoria.
- **Datos reales**: no hay ninguno; todos los hosts son `.invalid`, credenciales/tokens son marcadores `DEMO_*` y la semilla es fija.

## Entorno reproducible

| Componente | Versión / valor |
|---|---|
| Máquina | Apple M4 Pro, macOS 27.2.1 (Darwin 27.2.0 arm64), 24 GiB RAM |
| Rust | `rustc 1.98.1 (48a229cea 2026-09-01)`, `cargo 1.98.1` (rustup) |
| `rusqlite` | 0.44.0, feature `bundled` (`libsqlite3-sys` 0.41.0, SQLite **3.55.0**) |
| `aes-gcm` | 0.11.1 |
| `getrandom` | 0.4.4 |
| `zeroize` | 1.9.2 (feature `derive`) |
| `unicode-normalization` | 0.1.26 |
| `hmac` / `sha2` | 0.12.1 / 0.10.9 (HMAC-SHA-256 de huella y SHA-256 de checksums) |
| `serde_json` | 1.0.157 (validación de ajustes) |
| `tempfile` | 3.27.0 (BD temporales de tests/bench) |
| Crate | `tivirust-storage-spike` 0.1.0, edición 2024, licencia GPL-3.0-or-later (hereda la del repo) |

`cargo`/`rustc` no estaban en `PATH`; se usa el sysroot de rustup:

```bash
cd spikes/persistence
export PATH="$(/opt/homebrew/bin/rustup run 1.98.1 rustc --print sysroot)/bin:$PATH"

# En este entorno de agente ~/.cargo no era escribible por el sandbox; se usó un CARGO_HOME temporal:
export CARGO_HOME=/tmp/tivirust-storage-spike-cargo-home   # opcional fuera de este sandbox
```

## Comandos

```bash
# desde la raíz del worktree:
cd spikes/persistence

# Tests (47 tests; sin red; BD temporales; datos sintéticos)
cargo test

# Benchmark release (1 warm-up + n medidas por operación; crea BD temporales y las borra)
cargo run --release --bin bench
# equivalently, para guardar la salida cruda sin líneas de Cargo:
./target/release/bench | tee bench-results/bench-release-$(date +%Y%m%d-%H%M%S).txt
```

Resultado de la última ejecución (`2026-12-25`, macOS/aarch64, Apple M4 Pro):

- `cargo test`: **47 passed, 0 failed** — 6 unitarios (normalización/AAD/Debug redactado) + 8 de cripto/rotación + 5 de EPG/planes/escaneo de secretos/dataset principal + 20 de identidad/refresco/tombstones/purga + 7 de migración/esquema/CHECK/FK + 1 smoke.
- `./target/release/bench`: `benchmark completed successfully`, 0 violaciones de plan inesperadas.

**Nota de build (no afecta al resultado):** en esta máquina, el paso de `strip` de release emite
`warning: stripping debug info with rust-objcopy failed: signal: 6 (SIGABRT)` porque el binario
`rust-objcopy` de la toolchain no encuentra `libLLVM.dylib`. El binario release se enlaza y
ejecuta correctamente; es un aviso de la toolchain, no del crate. `cargo clippy --all-targets`
no da errores pero sí avisos de estilo (no se usó como gate); `cargo fmt` está aplicado y el
código de `src/` no contiene `unwrap()`/`expect()` (los tests sí los usan).

## Estructura

```text
spikes/persistence/
├── Cargo.toml / Cargo.lock        # workspace propio; dependencias fijadas
├── migrations/
│   ├── 0001_init.sql              # DDL v1 del anexo (sin schema_migrations; bootstrap del runner)
│   └── 0002_channel_sort_name.sql # v2 SINTÉTICA para medir v1→v2 (columna + backfill + índice)
├── src/
│   ├── lib.rs                     # API pública del spike
│   ├── migrations.rs              # runner: user_version, schema_migrations, backup, quick_check
│   ├── crypto.rs                  # AES-256-GCM, AAD, HMAC, DesktopKeyHost (simulador)
│   ├── secrets.rs                 # sobres, contexto de claves, rotación, GC
│   ├── normalize.rs               # name_key/group_key/tvg_id/stream_key/name_group
│   ├── identity.rs                # emparejamiento puro por niveles 1–9 + fase B
│   ├── refresh.rs                 # refresco de canales, EPG y enlaces EPG (transacciones)
│   ├── sources.rs                 # fuentes M3U/Xtream/EPG, borrado y cascadas + sobres
│   ├── queries.rs                 # SQL constante, consultas calientes, EXPLAIN
│   ├── userdata.rs                # favoritos, historial, ajustes
│   ├── maintenance.rs             # purga de tombstones y programas caducados
│   ├── dataset.rs                 # generador SplitMix64 determinista y fixtures
│   └── bin/bench.rs               # benchmark release reproducible
├── tests/                         # 47 tests (6 unitarios + 41 de integración)
└── bench-results/                 # salida cruda de test y benchmark
```

## Modelo de datos, migraciones y backup

- `0001_init.sql` reproduce el DDL v1 de `docs/spikes/persistence.md` §3: 18 tablas `STRICT`, CHECK/FK, índices parciales, `secret_purposes` (7), y semillas de `meta` (`identity.version=1`, `next_source_id=1`, `next_channel_id=1`). `schema_migrations` la crea el runner antes de la migración 1 (bootstrap, fuera del SQL de la migración), como indica el anexo.
- `0002_channel_sort_name.sql` es **sintética y solo para el spike**: `ALTER TABLE channels ADD COLUMN sort_name TEXT` + backfill `sort_name = name_key` (3.000 canales) + índice parcial `channels_active_by_sort`. No forma parte de la propuesta AG-007.
- Checksums SHA-256 de los SQL (registrados en `schema_migrations`):
  - `0001_init.sql`: `f33d42cbc65a7f031b9fa66335cf4a345f1a5cf06b586ed493f5af35d1f4a66d`
  - `0002_channel_sort_name.sql`: `85e1d83c8f4ec02fb2ca75aeec33e69dca62fc9c0c30b017727030e074d58a28`
- Apertura normal (`open_existing`): PRAGMAs (`foreign_keys=ON`, `busy_timeout=5000`, `trusted_schema=OFF`, WAL, `synchronous=NORMAL`), `application_id == 0x54565253`, `user_version == 2`, y verificación de nombre+checksum de lo aplicado; sin backup ni `quick_check` en caliente.
- `migrate` / `open_and_migrate` (instalación nueva o upgrade): `application_id=0` + sin tablas → nueva; `application_id` ajeno → `NotATiviRustDatabase`; `user_version` o fila de migración mayor que la compilada → `SchemaTooNew` sin escribir; checksum/nombre cambiado → `MigrationChecksumMismatch`; `user_version` y `schema_migrations` incoherentes → `SchemaStateMismatch`.
- Upgrade con datos: `synchronous=FULL`, `quick_check` inicial, `PRAGMA wal_checkpoint(TRUNCATE)`, `VACUUM INTO '<db>.backup-v<from>'`, verificación del backup abriéndolo en solo lectura (`quick_check`, `user_version`, `application_id`), una transacción `BEGIN IMMEDIATE` por migración, inserción en `schema_migrations`, `PRAGMA user_version=N`, `COMMIT`, `quick_check` posterior. Si la migración falla, rollback y el backup verificado se conserva; se reintenta en el siguiente arranque.
- **Límite conocido:** no hay restauración automática del backup si el `quick_check` posterior falla; el runner devuelve error y deja el backup junto a la BD. Tampoco se prueba `quick_check` inicial en el camino caliente (decisión del anexo §5.2 paso 7).

`migrations_tests.rs` cubre: esquema completo (18 tablas, todas STRICT, 21 índices, checksums, 7 propósitos), upgrade v1→v2 con backup verificado y datos/favoritos/backfill intactos, checksum/nombre alterados, downgrade y `application_id` ajeno sin escrituras, `schema_migrations` incoherente, fallo inyectado a mitad con rollback de DDL y reintento correcto, `open_existing`, y CHECK/FK inválidos (Xtream/M3U, `display_host`, nonce/versión/propósito de sobre, `stop_utc > start_utc`, `json_valid`, límites de `settings`).

## Cifrado de campo y host de claves de prueba

- **Sobre:** `secret_envelopes(envelope_version=1, key_id, nonce 12 B aleatorio, ciphertext = ct‖tag de 16 B, purpose, created/updated)`. `secret_envelopes_nonce_uq(key_id, nonce)` es la red contra reutilización.
- **AAD:** `tivirust.secret.v1\0<purpose>\0<table>\0<owner_id>\0<field>`, con `owner_id` reservado antes del alta (contador `meta.next_source_id`/`next_channel_id`; `MAX(id)+1` bajo `BEGIN IMMEDIATE` para `epg_sources`/`epg_channels`). Un sobre no se puede trasplantar a otra fila, otro campo u otro propósito.
- **Propósitos:** `source.url`, `source.username`, `source.password`, `epg_source.url`, `channel.stream_url`, `channel.logo_url`, `epg_channel.icon_url`.
- **Huella:** `HMAC-SHA-256(clave_fp, URL exacta)` de 32 B en `channels.url_fingerprint`; nunca se guarda la URL en claro.
- **Claves:** `crypto_keys` guarda `wrapped_material` envuelto por el host; el contexto (`CryptoContext::load`) desenvuelve la clave activa de sobres y la de huella y comprueba `meta.identity.fingerprint_key_id`. `keystore_alias` es `NULL` (no hay Keystore en escritorio).
- **`DesktopKeyHost` (simulador de prueba):** KEK AES-256 de 32 B en memoria; `wrapped = [version=1][nonce 12][ct+tag 48]` con AAD `tivirust.keywrap.v1\0<key_id>\0<usage>`. Es un sustituto de pruebas, **no** Android Keystore; no aporta no-exportabilidad ni hardware backing.
- **Errores tipados, sin pánico y sin secretos en mensajes:** `KeyUnknown`, `KeyUnavailable` (material envuelto NULL), `KeyInvalid` (blob corrupto/KEK de otro host), `KeyStateMismatch`, `DecryptFailed`, `PurposeMismatch`, `CryptoFailed`. Nunca hay fallback a texto claro ni borrado de la BD.
- **Rotación de clave de sobres:** una transacción: retira la activa, crea la nueva activa, recorre todas las referencias (fuentes, canales, EPG) con su AAD, descifra con la clave antigua, recifra con nonce nuevo, elimina sobres huérfanos, borra la clave antigua cuando ya nada la referencia. Ante cualquier fallo de descifrado → rollback completo.
- **Rotación de huella:** una transacción: nueva `fp-N`, recalcula `channels.url_fingerprint` desde las URLs descifradas, elimina **solo** alias `url_fp`, conserva `tvg_id`/`name_group`, actualiza `meta.identity.fingerprint_key_id` y borra la clave antigua.
- **Redacción:** `EnvelopeKey`, `FingerprintKey` y `DesktopKeyHost` tienen `Debug` redactado y zeroizan en `Drop`; `ResolvedStreamUrl` tiene `Debug`/`Display` redactados y zeroiza al soltar; los errores no contienen URLs ni secretos.

`crypto_tests.rs` cubre: roundtrip AES-256-GCM, 12 B de nonce y unicidad en 256 sellados, tamper de ciphertext/tag/nonce, AAD de otra fila/otro propósito/clave errónea, entradas truncadas, wrap/unwrap y fallos del host (otro KEK, `key_id`/usage distintos, blob corrupto), sobre con AAD y propósito, hospedaje erróneo/`wrapped_material=NULL`/clave desconocida con datos no secretos legibles, `identity.fingerprint_key_id` incoherente, rotación de sobres (incluido huérfano y rollback con sobre manipulado), rotación de huella (rehash, alias, rollback con sobre manipulado) y GC de huérfanos.

### Escaneo de secretos

`secret_markers_absent_from_db_wal_and_backup` importa 300 canales / 300 EPG / 3.000 programas, hace checkpoint, crea un backup con `VACUUM INTO`, realiza una escritura posterior para dejar WAL con contenido, y busca marcadores sintéticos (`DEMO_TOKEN_`, `DEMO_LOGO_`, `DEMO_ICON_`, `DEMO_PASS_`, `DEMO_USER_`, `DEMO_EPG_TOKEN_`, `iptv.demo.invalid/playlist`, `epg.demo.invalid/xmltv`) en `.db`, `-wal`, `-shm` y backup: **0 apariciones**. Controles positivos: `Demo IPTV`, `Canal Demo 000` y `Noticias` sí aparecen en claro en la BD/backup. El host saneado (`iptv.demo.invalid`) sí queda en claro en `display_host`, por diseño (§2.2 del anexo).

## Identidad de canales (resumen operativo)

Implementado según §4.2–4.5 del anexo, en dos fases sobre una transacción `BEGIN IMMEDIATE`:

- **Fase A (activos):** niveles 1 `stream_key` → 2 `tvg_id` → 3 `(tvg_id, name_key)` → 4 `(tvg_id, url_fp)` → 5 `(name_key, group_key)` → 6 `(name_key, url_fp)` → 7 `url_fp` → 8 alias (`tvg_id`, `name_group`, `url_fp` en ese orden) → 9 tupla idéntica por ocurrencia. En cada nivel solo empareja si hay exactamente 1 candidato y 1 canal con la clave (mutual uniqueness); lo emparejado sale de las pools.
- **Fase B (tombstones):** solo si quedan candidatos sin pareja y solo con señales fuertes: niveles 1, 2, 4, 7 y alias `tvg_id`/`url_fp`. **No** se revive por `name+group` ni por ocurrencia.
- **Nivel 9:** se empareja la k-ésima por `ordinal` para `k < min(candidatos, canales)` dentro de la tupla idéntica. Es lo que exige el ejemplo §4.3 caso 4 (2→3 conserva ids 1 y 2 y la 3.ª es nueva; 3→2 deja la sobrante en tombstone). El texto de §4.2 («misma cardinalidad en ambos lados») es ambiguo frente a ese ejemplo; se implementó el comportamiento de §4.3 y conviene aclararlo en el anexo.
- **Alias:** antes de sobrescribir se guardan en `channel_aliases` los valores viejos que cambian (`tvg_id`, `name_group = name_key || 0x1F || group_key`, `url_fp` de 32 B). Un alias `name_group`/`url_fp` histórico solo sirve en Fase A; en Fase B solo `tvg_id` y `url_fp`.
- **Efectos en la misma transacción:** tombstones para activos sin pareja (primero, para liberar el índice único parcial de `stream_key`), limpieza previa de `stream_key` que cambian (soporta intercambios), actualización de filas emparejadas, creación de filas nuevas con ids de `meta.next_channel_id`, sobres de stream/logo (nuevo/actualizado/borrado), alias, grupos (upsert por `(source_id, name_key)`, sin podar los que quedan vacíos), contadores `refresh_runs` y estado `sources`.
- **Guardia de snapshot:** si hay activos y `incoming * 100 < active * threshold_pct` (50 por defecto) → `SuspiciousSnapshot`; se registra `refresh_runs.outcome='failed'`, `error_code='suspicious_snapshot'`, `sources.last_error_code`, y no se toca ningún canal. `allow_suspicious_snapshot=true` lo permite (confirmación explícita). Importación inicial con 0 activos nunca se marca.
- **Purga:** `run_maintenance` borra tombstones con `last_seen_at_utc <= now − 90 días`, sin fila en `favorites` ni `watch_history`, y sus sobres; y programas con `stop_utc < now − 24 h`. Un favorito o un historial mantienen vivo el tombstone indefinidamente. (Criterio `last_seen`, no `removed_at`, según §4.5.)
- **Contadores:** `channels_updated` = pares con canal activo (aunque los valores no cambien); `channels_revived` = pares con tombstone; `channels_created` = candidatos sin pareja; `channels_removed` = activos sin pareja. `seen = created + updated + revived`. Idempotencia comprobada: mismo snapshot → mismos ids, `created=0`, `removed=0`, favoritos/historial intactos.

`identity_refresh_tests.rs` (20 tests) cubre: nivel 5 con ambigüedad 2×1/1×2/2×2, renombrados por nivel (2/5/7), alias encadenados por `tvg_id`/`name_group`/`url_fp` (nivel 8), tombstones solo con señales fuertes (no por nombre+grupo ni alias `name_group`), duplicados exactos 2→3 y 3→2, `stream_key` nivel 1 y duplicados internos, swap de `stream_key`, índice único parcial con tombstone + activo compartiendo `stream_key`, colisión ambigua que crea fila nueva sin mover el favorito, cambio total → fila nueva + tombstone con favorito, reaparición fuerte vs solo nombre, grupos consistentes y no podados, guardia <50 %/exactamente 50 %/override, purga con límites de 90 días y referencias, borrado de fuente/EPG con cascadas y 0 sobres huérfanos, y Xtream.

## EPG, enlaces y consultas

- `refresh_epg`: upsert de canales EPG por `(epg_source_id, epg_id)` conservando su id; icono como sobre (`epg_channel.icon_url`); delete de todos los programas de la fuente + inserción en la misma transacción; `refresh_runs` con contadores. Los canales EPG que desaparecen no se borran (regla §4.2). **Los programas no tienen identidad estable en v1**: al reemplazarlos, SQLite puede reutilizar rowids; los tests verifican contenido reemplazado, no que los ids viejos desaparezcan.
- `remap_epg_links`: candidatos por prioridad de `source_epg_sources`, luego `epg_source_id`, luego `epg_channels.id`; `auto_tvg_id` se crea/actualiza/borra; `manual` nunca se pisa ni se borra.
- `queries.rs`: lista por fuente/grupo/ventana visible, ventana de guía 4 h (50 o 3.000 canales), detalle por PK, búsqueda `LIKE` escapada sobre `name_key` con `LIMIT`, favoritos, recientes, resolución/descifrado de stream, purga y `EXPLAIN QUERY PLAN` con las mismas constantes SQL que usan las funciones.

`epg_plan_secret_tests.rs` cubre: upsert/reemplazo EPG, iconos cifrados, `manual` preservado en remapeo, borrado de EPG con cascadas y sobres; planes reales; ajustes/favoritos/historial; escaneo de secretos; y el dataset principal 3.000/50.000 (determinismo, import, oráculo de refresco mutado/base, tamaño ≤ 40 MiB, `quick_check`/FK).

## Benchmark release: metodología

- Datos: `Dataset::main` determinista (semilla `0x54565207`, reloj lógico fijo `1800000000`, 8 s/`-`); 3.000 canales, exactamente 60 grupos, 120 pares con `tvg_id` compartido, 240 canales sin `tvg_id`, 3.000 canales EPG, 50.000 programas (10–23 por canal en el reparto real; el rango permitido es 10–40), 500 favoritos, 300 entradas de historial, 1 fuente M3U, 1 fuente EPG, 3 ajustes. Todos los hosts `.invalid`, marcadores `DEMO_*`.
- Percentiles por **nearest-rank** sobre la lista ordenada de muestras; se reportan p50/p95/p99/min/max/media en ms. Calentamiento (warm-up) antes de medir y `Instant` alrededor de cada operación; `--release`. La BD temporal vive en un `tempdir` y se borra al terminar.
- `n` por operación: fresh install n=20; import n=5 (1 warm-up; subpasos n=5); apertura/lecturas/descifrado n=100; guía 50 canales n=50; guía 3.000 n=20; toggle NORMAL n=100 y FULL n=30; refresco 3.000 n=10; refresco EPG n=10; mantenimiento n=10; migración v1→v2 n=5; rotación de claves 1 ejecución cada una.
- **Caveats:** es un host Apple M4 Pro de escritorio, no una TV; caché caliente; proceso único; los n pequeños (import/migración = 5) hacen que p95≈máximo; los benchmarks no incluyen parseo M3U/XMLTV, red ni UI; el setup de la purga (300 tombstones + 2.000 programas caducados por iteración) es **no cronometrado**; el refresco de canales alterna snapshot mutado/base (los contadores se verifican en cada iteración); la migración v1→v2 usa una copia del fichero v1 (`std::fs::copy`, no cronometrada) por iteración; la rotación se mide una sola vez y sobre una BD con tombstones retenidos de la purga.
- Las medidas de WAL son el tamaño del fichero `-wal` justo después del commit y antes de `wal_checkpoint(TRUNCATE)`; los tamaños de BD son tras checkpoint.

## Resultados reales (2026-12-25, macOS 27.2.1 / Apple M4 Pro / aarch64, release)

**Ejecución canónica:** `bench-results/bench-release-20261225-101400.txt` (tabla siguiente). La
**repetición** `bench-results/bench-release-20261225-101617-repeat.txt` se conserva como
comprobación de variabilidad; los rangos de p95 entre ambas están más abajo. Tiempos en milisegundos.

| Operación | n | p50 | p95 | Presupuesto §6.4 (host, no TV) |
|---|---:|---:|---:|---|
| Instalación nueva: abrir + 0001 + 0002 + `quick_check` | 20 | 2,122 | 3,228 | — |
| Import total (abrir+migrar+claves+datos+checkpoint) | 5 | 166,681 | 185,797 | — |
| ↳ import canales 3.000 (fuente+sobres+commit) | 5 | 52,895 | 61,401 | — |
| ↳ import EPG 3.000 canales / 50.000 programas | 5 | 99,745 | 111,211 | — |
| ↳ mapeo EPG 3.000 (`auto_tvg_id`) | 5 | 9,631 | 9,987 | — |
| ↳ semilla 500 favoritos + 300 historial + ajustes | 5 | 1,223 | 1,277 | — |
| Abrir BD existente + verificar esquema + leer ajuste | 100 | 0,195 | 0,242 | ≤ 20 ms |
| Lista de 3.000 canales (por fuente, materializada) | 100 | 0,961 | 2,780 | ≤ 50 ms |
| Lista de grupo (115 canales, grupo mayor) | 100 | 0,045 | 0,048 | — |
| Ventana visible de 50 canales | 100 | 0,030 | 0,034 | ≤ 10 ms |
| Guía 4 h × 50 canales (86 filas de programa) | 50 | 0,071 | 0,183 | ≤ 30 ms |
| Guía 4 h × 3.000 canales (4.831 filas) | 20 | 3,812 | 5,209 | ≤ 250 ms |
| Detalle de programa por PK | 100 | 0,003 | 0,003 | ≤ 5 ms |
| Búsqueda `canal` (común, limit 50, 50 filas) | 100 | 0,049 | 0,055 | ≤ 30 ms |
| Búsqueda `demo 0042` (rara, 1 fila) | 100 | 0,240 | 0,459 | ≤ 30 ms |
| Favoritos top 50 (de 500) | 100 | 0,284 | 0,723 | ≤ 10 ms |
| Recientes top 50 (de 300) | 100 | 0,019 | 0,019 | ≤ 10 ms |
| Toggle favorito + commit (`synchronous=NORMAL`) | 100 | 0,010 | 0,011 | ≤ 15 ms |
| Toggle favorito + commit (`synchronous=FULL`, comparativa) | 30 | 0,050 | 0,069 | — |
| Resolver/descifrar URL de stream (AES-256-GCM) | 100 | 0,007 | 0,008 | ≤ 2 ms |
| Refresco canales 3.000 (reconciliación+sobres+commit) | 10 | 123,169 | 141,175 | ≤ 1,0 s |
| Refresco EPG 50.000 (delete+insert+commit) | 10 | 129,967 | 155,054 | ≤ 2,5 s |
| Mantenimiento: 200 tombstones + 2.000 programas caducados | 10 | 112,023 | 125,607 | PF-16 ≤ 500 ms (solo programas) |
| Migración v1→v2 con 3.000/50.000 (backup+DDL+backfill+quick_check) | 5 | 101,314 | 107,573 | ≤ 3 s |
| Rotación clave de sobres (1 ejecución; 7.322 sobres) | 1 | 55,956 (total) | — | — |
| Rotación clave de huella (1 ejecución; 4.010 canales, 598 alias `url_fp`) | 1 | 27,921 (total) | — | — |

**Variabilidad observada (mismo binario, dos ejecuciones seguidas; el host de escritorio estaba compartido):** las cifras son **orientativas** y no una medición de TV. La tabla canónica es la de 101400; la repetición 101617 da el rango:

| Operación | p95 canónica (101400) | p95 repetición (101617) | Variación |
|---|---:|---:|---:|
| Fresh install | 3,228 | 5,803 | 1,80× |
| Import total | 185,797 | 216,748 | 1,17× |
| Import canales 3k | 61,401 | 74,598 | 1,21× |
| Import EPG 50k | 111,211 | 132,499 | 1,19× |
| Abrir BD existente | 0,242 | 0,289 | 1,19× |
| Lista 3.000 canales | 2,780 | 3,276 | 1,18× |
| Lista por grupo | 0,048 | 0,115 | 2,40× |
| Ventana visible 50 | 0,034 | 0,035 | 1,03× |
| Guía 4 h × 50 | 0,183 | 0,095 | 0,52× |
| Guía 4 h × 3.000 | 5,209 | 8,188 | 1,57× |
| Detalle de programa | 0,003 | 0,004 | 1,33× |
| Búsqueda común | 0,055 | 0,055 | 1,00× |
| Búsqueda rara | 0,459 | 0,262 | 0,57× |
| Favoritos top 50 | 0,723 | 0,745 | 1,03× |
| Recientes top 50 | 0,019 | 0,020 | 1,05× |
| Toggle NORMAL | 0,011 | 0,012 | 1,09× |
| Toggle FULL | 0,069 | 0,081 | 1,17× |
| Descifrado de stream | 0,008 | 0,007 | 0,88× |
| Refresco canales 3.000 | 141,175 | 209,175 | 1,48× |
| Refresco EPG 50.000 | 155,054 | 140,780 | 0,91× |
| Mantenimiento | 125,607 | 146,965 | 1,17× |
| Migración v1→v2 | 107,573 | 115,137 | 1,07× |

Las colas (p95/p99) de operaciones de milisegundos oscilan claramente entre pasadas (p. ej. lista
de 3.000 canales p95 2,78 → 3,28 ms; guía de 3.000 p95 5,21 → 8,19 ms; refresco de canales p95
141 → 209 ms; import canales p95 61 → 75 ms): son operaciones con `n` pequeño o sensibles a
planificación/caché del host. Hubo además dos ejecuciones completas previas (10:10 y 10:12, antes
del ajuste final del mensaje de planes y de `cargo fmt`; sus ficheros crudos no se conservaron):
en ellas `list channels` p95 fue ~0,91–0,95 ms, `guide 50` p95 ~0,072–0,074 ms y `favorites` p95
~0,26–0,28 ms (valores citados por el Lead para la de 10:10). Es decir, el rango observado entre
ejecuciones para esas tres operaciones es aprox. 0,91–3,28 ms, 0,072–0,183 ms y 0,26–0,75 ms.
**Conclusión:** úsense como orden de magnitud y margen amplio frente a presupuestos; la validación
de cotas de producto exige TV real (pendiente). Ninguna operación superó los presupuestos del
anexo en el host, pero la variabilidad refuerza que no deben presentarse como garantías.

**Tamaños y WAL:**

| Momento | BD | WAL | SHM | Notas |
|---|---:|---:|---:|---|
| Tras import + checkpoint | 10.440.704 B (**9,96 MiB**) | 0 B | 32.768 B | `page_size=4096`, `page_count=2549`, `freelist=0`; objetivo BD ≤ 40 MiB |
| Pico WAL tras commit de refresco canales 3.000 | — | **2.356.672 B (2,25 MiB)** | — | antes de checkpoint; luego se trunca a 0 |
| Pico WAL tras commit de refresco EPG 50.000 | — | **7.976.352 B (7,61 MiB)** | — | antes de checkpoint; luego se trunca a 0 |
| Tras refrescos + mantenimiento + checkpoint | 11.587.584 B (**11,05 MiB**) | 0 B | 32.768 B | `page_count=2829`, `freelist=57` |
| Backup v1 verificado (`VACUUM INTO`) | 10.088.448 B (9,62 MiB) | — | — | `user_version=1`; BD v1 origen 10.395.648 B (9,91 MiB) |
| BD tras migrar v1→v2 | 10.395.648 B (9,91 MiB) | — | — | `quick_check=ok`, `foreign_key_check` vacío, 3.000 canales / 50.000 programas / 500 favoritos |

Tras el checkpoint el WAL queda en 0 B (objetivo «WAL tras checkpoint ≤ 1 MiB» cumplido en host). **El pico de WAL durante refrescos supera 1 MiB** (2,25 MiB canales; 7,61 MiB EPG): el anexo pedía medir el pico, no lo presupuestaba; en TV habrá que vigilarlo (espacio en `no_backup` y tiempo de checkpoint). El tamaño de BD tras el dataset principal es 9,96 MiB, muy por debajo de 40 MiB.

**Refresco de 3.000 canales (detalle por iteración, verificado por el bench):** la iteración 1 (snapshot mutado) da `created=10, updated=2990, revived=0, removed=10, active=3000`; las iteraciones 2–10 alternan base/mutado y dan siempre `created=0, updated=2990, revived=10, removed=10, active=3000`. Totales en 10 pasadas: `created=10, updated=29900, revived=90, removed=100`. (Los 10 «nuevos» y los 10 eliminados alternan entre tombstone y revivido por `tvg_id`.) El mutado rota el token de URL de cada 10.º canal, renombra cada 15.º con offset 7 (sin solape con la rotación) y sustituye los 10 últimos por 10 nuevos.

**Refresco EPG:** en las 10 iteraciones `programs_written=50000`, `epg_channels created=0, updated=3000` (upsert); 3.000 canales EPG conservan su id.

**Mantenimiento:** cada iteración purga exactamente 200 tombstones (de 300 antiguos: 50 con favorito y 50 con historial se retienen), 200 sobres de stream y 2.000 programas caducados; quedan 100 tombstones retenidos por fuente. Totales: 2.000 tombstones, 2.000 sobres, 20.000 programas. La purga de tombstones **escanea `channels`** intencionadamente (ver planes); es mantenimiento fuera de la ruta caliente.

**Migración v1→v2:** cada iteración crea backup verificado (`VACUUM INTO`, 10.088.448 B), aplica `0002` (ALTER + backfill 3.000 filas + índice), `quick_check=ok`, 0 violaciones FK, `user_version=2`, 3.000 canales, 50.000 programas, 500 favoritos, 0 filas sin backfill.

**Rotación:** rotar la clave de sobres recifra 7.322 sobres en 55,956 ms; rotar la de huella recalcula 4.010 canales y descarta 598 alias `url_fp` en 27,921 ms (los `tvg_id`/`name_group` se conservan). Tras ambas, un refresco con el snapshot base da `created=0, removed=0, updated=3000` (identidad y huellas consistentes).

## EXPLAIN QUERY PLAN: planes reales y desviaciones

Los planes se ejecutan con las mismas constantes SQL que usan las funciones de consulta (`src/queries.rs`). El bench **falla** si aparece cualquier paso `SCAN ...` en una consulta caliente salvo los dos escaneos de índice pequeños aceptados y documentados (favoritos y recientes). Para no sobreexigir el literal, el check detecta cualquier `SCAN ` (alias incluido), no solo `SCAN channels`.

| Consulta | Plan real (resumen) | Lectura |
|---|---|---|
| Lista por fuente (3.000) | `SEARCH c USING INDEX channels_by_source_all (source_id=? AND removed_at_utc=?)` + `SEARCH f USING INTEGER PRIMARY KEY` (LEFT-JOIN) | SQLite elige `channels_by_source_all` en vez de `channels_active_order` (ambos sirven); sin escaneo de tabla |
| Lista por grupo | `SEARCH c USING INDEX channels_active_by_group (group_id=?)` + PK favoritos | índice esperado |
| Ventana visible 50 | `SEARCH c USING INDEX channels_active_order (source_id=? AND ordinal>? AND ordinal<?)` + PK favoritos | índice esperado |
| Guía 50 canales | `SEARCH c USING COVERING INDEX channels_active_order (...)` → `SEARCH l USING INTEGER PRIMARY KEY` → `SEARCH p USING INDEX epg_programs_window (epg_channel_id=? AND start_utc<?)`; `USE TEMP B-TREE FOR LAST 2 TERMS OF ORDER BY` | usa el índice de ventana; el ORDER BY por `c.ordinal, p.start_utc` deja un B-tree temporal pequeño (86 filas) |
| Guía 3.000 canales | `SEARCH c USING COVERING INDEX channels_by_source_all (...)` → `SEARCH l USING INTEGER PRIMARY KEY` → `SEARCH p USING INDEX epg_programs_window (...)`; `USE TEMP B-TREE FOR LAST 2 TERMS OF ORDER BY` | 4.831 filas; B-tree temporal sobre ese conjunto; p95 5,2 ms en host |
| Búsqueda `LIKE '%term%'` | `SEARCH c USING INDEX channels_by_source_all (source_id=? AND removed_at_utc=?)` + filtro `name_key LIKE` | **no** usa `channels_active_by_name` (el `%` inicial impide el prefijo); es un *seek* acotado por fuente sobre el índice, no un escaneo de tabla. Con 3.000 filas p95 ≤ 0,46 ms; **no hace falta FTS5** en host (pendiente validar en TV) |
| Favoritos top 50 | `SCAN c USING INDEX channels_active_by_group` → `SEARCH f USING INTEGER PRIMARY KEY`; `USE TEMP B-TREE FOR ORDER BY` | **escaneo de índice** sobre canales activos (500 favoritos, p95 0,72 ms, dentro de presupuesto); el `ORDER BY c.ordinal` hace que SQLite empiece por `c` en vez de `favorites`. Optimizable si en TV importa |
| Recientes top 50 | `SCAN h USING INDEX watch_history_recent` → `SEARCH c USING INTEGER PRIMARY KEY` | escaneo del índice de historial (300 filas, p95 0,019 ms); esperado |
| Detalle de programa | `SEARCH epg_programs USING INTEGER PRIMARY KEY (rowid=?)` | esperado |
| Resolver stream | `SEARCH channels USING INTEGER PRIMARY KEY (rowid=?)` | esperado |
| Purga de tombstones (mantenimiento) | `SCAN c` + subconsultas `SEARCH f USING INTEGER PRIMARY KEY` / `SEARCH h USING INTEGER PRIMARY KEY` | escaneo **intencional** de `channels` en mantenimiento (fuera de la ruta caliente) |
| Purga de programas caducados | `SEARCH epg_programs USING COVERING INDEX epg_programs_by_stop (stop_utc<?)` | índice esperado |

Conclusión: las consultas calientes evitan escaneos de tabla de `channels`/`epg_programs`/`epg_channels`. Las dos excepciones son escaneos de índice sobre tablas pequeñas (favoritos 500, historial 300), con p95 muy por debajo del presupuesto. La afirmación del anexo «Favoritos: SCAN favorites + SEARCH channels PK» no se cumple al pie de la letra con este `ORDER BY`; el plan real es el de la tabla.

## Limitaciones y notas de honestidad

- **Host de prueba, no Keystore:** toda la evidencia de claves es con `DesktopKeyHost`; no hay garantía de hardware-backed, StrongBox, TEE, no-exportabilidad, ni comportamiento de `KeyInfo.getSecurityLevel()`. La «pérdida de clave» se simula con un host de KEK distinto (→ `KeyInvalid`) o `wrapped_material=NULL` (→ `KeyUnavailable`); no con una invalidación real de Keystore.
- **`keystore_alias` NULL:** en escritorio no se usa alias de Keystore; el material envuelto es un blob de prueba con KEK en memoria. El formato del blob (`[version][nonce][ct+tag]` + AAD `keywrap`) es del simulador, no la especificación del host Android.
- **Sin Android/TV/NDK/Auto Backup/StrongBox**: no verificado; ver arriba.
- **Migración:** `0002` es sintética; el runner soporta backup verificado, checksum, downgrade guard, rollback y reintento, pero **no** restaura automáticamente el backup si `quick_check` falla después, ni hace `quick_check` en el camino caliente, ni gestiona un timeout cooperativo (`sqlite3_progress_handler`) ni concurrencia multiproceso (un solo proceso/una conexión). No se probó un backup corrupto ni la restauración.
- **No hay `quick_check` en `open_existing`** (decisión §5.2 paso 7); `open_existing` sí verifica `application_id`, `user_version` y checksums.
- **Purga de tombstones** usa `last_seen_at_utc <= now − 90 d` (≥ 90 días desde la última vez visto; §4.5), no `removed_at_utc`. Un canal que desaparece tras 100 días sin verse se purga en la siguiente pasada si no tiene favorito/historial.
- **Nivel 9** implementado como `min(candidatos, canales)` por `ordinal` dentro de la tupla idéntica (ver arriba); el anexo §4.2 y §4.3 deberían alinearse.
- **Contadores:** `channels_updated` cuenta pares activos aunque no cambie ningún valor; no es «filas modificadas». Idempotencia comprobada por ids y contadores `created/removed/revived`, no exigiendo `updated==0`.
- **Programas EPG:** sin identidad estable en v1; `refresh_epg` reemplaza por fuente y los rowids pueden reutilizarse. Cualquier referencia futura a programas exigirá clave estable + migración.
- **Búsqueda:** `LIKE` con `%` inicial y escape de `%`/`_`/`\`; se normaliza el término con `normalize_key`; sin FTS5. En el dataset, `canal` devuelve 50 (limitado) y `demo 0042` devuelve 1.
- **Refresco de canales:** un snapshot mutado con cambios simultáneos de nombre+URL en canales con `tvg_id` compartido o sin `tvg_id` produce correctamente filas nuevas + tombstones (señal insuficiente); el bench evita ese solape para tener un oráculo simple y los tests unitarios cubren la ambigüedad.
- **Ajustes:** validación propia de JSON, tamaño (≤ 65.536 B), claves prohibidas (`token`, `password`, `secret`, `url`, …) y valores con `://`; no hay registro de esquemas por clave más allá de esta allowlist. No es una frontera de seguridad: el esquema SQL solo exige `json_valid` y longitud.
- **`serde_json`/`tempfile`** son dependencias del spike (validación de ajustes y BD temporales), no una propuesta de dependencias de producto.
- **Memoria/RSS, arranque en frío, energía, emulador/TV:** no medidos.
- **No se ejecutó `./scripts/check.sh` raíz** para este crate porque es un workspace aislado (`[workspace]` propio) y no es miembro del workspace raíz; se ejecutaron `cargo test`, `cargo fmt`, `cargo clippy --all-targets` (sin errores; avisos de estilo) y el bench release en `spikes/persistence/`.
- **Sin commits ni push** (según la tarea); el cambio queda en el worktree para revisión del Lead.

## Evidencia y trazabilidad

- Salida cruda del bench release (canónica): [`bench-results/bench-release-20261225-101400.txt`](bench-results/bench-release-20261225-101400.txt).
- Salida cruda de la repetición de variabilidad: [`bench-results/bench-release-20261225-101617-repeat.txt`](bench-results/bench-release-20261225-101617-repeat.txt). Las ejecuciones intermedias 10:10 y 10:12 fueron válidas pero previas al ajuste del texto/check de planes; sus ficheros crudos no se conservaron (véase «Variabilidad observada»).
- Salida cruda de tests: [`bench-results/cargo-test-20261225.txt`](bench-results/cargo-test-20261225.txt).
- Informe de sesión y texto sugerido para §9 de `docs/spikes/persistence.md`: `local/wave2-data/storage-spike/report.md`.
- Decisiones aplicadas: `docs/decisions/2026-12-25-wave-2.md` §1 (DAT-01…DAT-08, PRIV-01…PRIV-05) y `docs/adr/0006-persistence-and-credentials.md`.
