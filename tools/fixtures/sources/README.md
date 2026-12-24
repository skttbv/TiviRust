# Fixtures de fuentes sintéticas: M3U y Xtream (AG-009)

Fixtures pequeños, versionados y **100 % sintéticos** para ejercitar el parser M3U actual y preparar el futuro adaptador Xtream (issue #13). Todo el contenido es inventado: los hosts usan `.invalid` o `.test`, no hay listas, canales, cuentas, EPG ni URL de proveedores reales, y cualquier valor con aspecto de credencial es un marcador explícitamente no secreto (`synthetic_user_ag009`, `synthetic-pass-not-a-secret`, `synthetic-token-ag009`, `synthetic-session-ag009`, `synthetic-sid-*`). Los tests y generadores no acceden a la red.

- **M3U**: 13 fixtures válidos (35 canales) y 21 inválidos, con resultado esperado en `fixtures/m3u/expected.json`. Verificados contra el parser real `tivirust_m3u::parse` del worktree.
- **Xtream**: 16 ficheros JSON de respuesta sintética para `player_api.php` + `connection.json` (17 ficheros de contrato, más `expected.json` como inventario), con un contrato propuesto en [`contract.md`](contract.md). **No** son un estándar ni se han probado contra ningún proveedor real; el adaptador Xtream aún no existe.
- **Generador**: `generate.py` valida, materializa derivados deterministas en `tools/fixtures/out/sources/` (ignorado por Git) y comprueba determinismo con `--check`, sin necesitar Rust.
- **Verificación opcional con el parser real**: `verify_with_parser.py` (o `generate.py --parser-check`), con harness Rust temporal fuera del repositorio.

Procedencia: contenido propio e inventado para TiviRust; no se ha consultado ni copiado ninguna lista, proveedor, cuenta, EPG ni material de usuario.

## Estructura

```text
tools/fixtures/sources/
├── README.md                    # este documento
├── contract.md                  # contrato sintético propuesto para player_api.php
├── generate.py                  # validador + generador determinista (stdlib)
├── verify_with_parser.py        # verificación opcional contra el parser Rust real
└── fixtures/
    ├── m3u/
    │   ├── .gitattributes       # -text: preserva BOM, CRLF, tabs y espacios finales
    │   ├── expected.json        # verdad esperada: canales normalizados y errores
    │   ├── valid/               # 13 .m3u/.m3u8 válidos
    │   └── invalid/             # 21 .m3u inválidos con M3uErrorKind y línea
    └── xtream/
        ├── expected.json        # inventario y expectativas del contrato
        ├── connection.json      # perfil de conexión sintético (host .invalid)
        ├── auth_ok.json, auth_failed.json
        ├── get_live_categories.json, get_live_streams.json, get_live_streams_empty.json
        ├── get_vod_categories.json, get_vod_streams.json, get_vod_info.json
        ├── get_series_categories.json, get_series.json, get_series_info.json,
        │   get_series_info_empty.json
        ├── get_short_epg.json, get_short_epg_archive.json, get_short_epg_empty.json
        └── get_simple_data_table.json
```

Salidas generadas (ignoradas por Git, se regeneran con `generate.py`):

```text
tools/fixtures/out/sources/
├── expected_m3u.json            # modelo normalizado esperado por el parser
├── xtream_summary.json          # resumen coherente del contrato Xtream
└── manifest.json                # counts, inputs y artifacts con bytes y SHA-256
```

El `tools/fixtures/.gitignore` del Lead re-incluye solo `sources/fixtures/m3u/**/*.m3u` y `sources/fixtures/m3u/**/*.m3u8` y mantiene `out/` ignorado; cualquier otra `.m3u` bajo `sources/` seguiría bloqueada por el `.gitignore` raíz. Los `.m3u`/`.m3u8` de `fixtures/m3u/` aparecen como ficheros versionables; `fixtures/m3u/.gitattributes` anula la normalización de finales de línea solo en ese subárbol para que el fixture con BOM + CRLF y los que contienen tabuladores o espacios finales se conserven byte a byte. No se ha modificado `.gitignore` ni `.gitattributes` raíz.

## Comandos

Requisitos: Python 3.10+ y nada más para el flujo estándar (`generate.py`, `--check`). Para la verificación opcional con Rust hace falta la toolchain fijada en `rust-toolchain.toml` (Rust 1.98.1) accesible por `rustup`/`cargo`; `verify_with_parser.py` localiza el sysroot y añade sus binarios al `PATH` de su proceso hijo.

```bash
# 1. Validar fixtures y escribir derivados en tools/fixtures/out/sources/
python3 tools/fixtures/sources/generate.py

# 2. Validar y comprobar determinismo sin reescribir la salida
python3 tools/fixtures/sources/generate.py --check

# 3. Salida alternativa
python3 tools/fixtures/sources/generate.py --out /tmp/salida-sources
python3 tools/fixtures/sources/generate.py --check --out /tmp/salida-sources
```

`--out DIR` acepta ruta relativa al directorio actual o absoluta; por defecto es `tools/fixtures/out/sources` (resuelto desde la raíz del repositorio, no desde el cwd). `--check` regenera los tres artefactos en un directorio temporal del sistema, compara SHA-256 con los ficheros de `--out`, comprueba que no sobran ficheros y **no escribe** en `--out`. Si falta la salida o algo difiere, sale con código 1 indicando el fichero y los hashes.

```bash
# 4. Verificación opcional contra el parser Rust real (no la exige --check)
python3 tools/fixtures/sources/verify_with_parser.py
python3 tools/fixtures/sources/generate.py --check --parser-check
python3 tools/fixtures/sources/generate.py --parser-check
```

`verify_with_parser.py` lee la toolchain fijada, crea un harness Rust mínimo en el directorio temporal del sistema (`/tmp`/`$TMPDIR`), con dependencias de ruta **en solo lectura** a `crates/tivirust-core` y `crates/tivirust-m3u`, `CARGO_TARGET_DIR` y `Cargo.lock` dentro de ese temporal, y ejecuta cargo con `--offline`. Parsea todos los `.m3u`/`.m3u8` de `fixtures/m3u/{valid,invalid}` con `tivirust_m3u::parse` y compara nombre, URL, `epg_id`, `group`, `logo_url`, orden de canales, `M3uErrorKind` y línea 1-based con `fixtures/m3u/expected.json`. El temporal se borra al terminar (`--keep` lo conserva). No modifica el workspace, el `Cargo.lock` ni los fixtures del parser.

Códigos de salida: `0` correcto; `1` validación/verificación fallida; `2` (solo `verify_with_parser.py`) entorno/toolchain o fallo de compilación del harness.

La verificación contra el parser **no forma parte de `--check`**: el check estándar funciona sin cargo y sin red. En la última ejecución local, `--parser-check` verificó 13/13 válidos (35 canales) y 21/21 inválidos; el detalle está en la evidencia local ignorada `local/ag-009/sources/evidence.md`.

## Inventario M3U

`fixtures/m3u/expected.json` es la fuente de verdad: cada fixture válido declara la lista ordenada de canales normalizados (`name`, `stream_url`, `epg_id`, `group`, `logo_url`, con `null` para metadatos ausentes) y cada inválido declara `error.kind` y `error.line`. `generate.py` contrasta esos valores con su modelo de referencia de la gramática actual, con la política de hosts/credenciales y con el inventario en disco.

Válidos (`fixtures/m3u/valid/`):

| Fichero | Qué cubre |
|---|---|
| `01_canonical.m3u` | Lista canónica LF con atributos conocidos y orden preservado. |
| `02_bom_crlf.m3u` | BOM UTF-8 + CRLF, líneas en blanco, atributos del header, duraciones `-1` y `12.5`, coma en título. |
| `03_quoted_commas_equals.m3u` | Comas y `=` dentro de comillas; comas en títulos; duplicados (gana el último). |
| `04_commas_unicode_titles.m3u` | Comas y Unicode (español, japonés, ruso, emoji) en títulos, grupos y query de URL. |
| `05_extgrp_before_after.m3u` | `#EXTGRP` antes y después de `#EXTINF`, alcance de una entrada, prioridad de `group-title` y fallback con `group-title=""`. |
| `06_duplicate_unknown_attrs.m3u` | Duplicados de `tvg-id`/`tvg-logo`/`group-title`, atributos desconocidos (`catchup*`, `timeshift`, `tvg-chno`, `x_custom.flag`) y directivas ignoradas. |
| `07_tvg_name_fallback.m3u` | Título vacío → `tvg-name`; título no vacío gana; valores recortados y valores en blanco ausentes. |
| `08_labels_1080p_4k.m3u` | Etiquetas 1080p/4K/HDR en nombre y grupo, almacenadas como texto. |
| `09_urls_query_fragment.m3u` | Query y fragmento preservados; URL con puerto; host `.test`; espacios exteriores recortados. |
| `10_catchup_metadata.m3u` | `catchup`, `catchup-source`, `catchup-days`, `timeshift`, `tvg-chno`, `#KODIPROP`, `#EXTVLCOPT`: se aceptan y se ignoran. |
| `11_empty_metadata.m3u` | Metadatos vacíos/blancos ausentes; título recortado; tabuladores como separadores/espacios. |
| `12_synthetic_credentials.m3u` | Marcadores sintéticos no secretos en path y query, preservados literalmente; hosts `.invalid`. |
| `13_playlist_extension.m3u8` | La extensión `.m3u8` no cambia la gramática: es texto M3U extendido. |

Inválidos (`fixtures/m3u/invalid/`): 21 ficheros, uno o más por tipo de error.

| `M3uErrorKind` | Nº | Ficheros y línea esperada |
|---|---:|---|
| `MissingHeader` | 4 | `01_missing_header.m3u` (1), `02_missing_header_after_blanks.m3u` (3), `03_missing_header_comment_first.m3u` (1), `04_empty_input.m3u` (1) |
| `ExtInfWithoutUrl` | 2 | `07_extinf_without_url_eof.m3u` (3), `08_extinf_without_url_next_extinf.m3u` (2) |
| `UrlWithoutExtInf` | 2 | `09_url_without_extinf.m3u` (2), `10_second_url_without_extinf.m3u` (4) |
| `MalformedExtInf` | 9 | `11_malformed_extinf_missing_comma.m3u`, `12_malformed_extinf_bare_extinf_space.m3u`, `13_malformed_extinf_bare_comma.m3u`, `14_malformed_extinf_bad_duration.m3u`, `15_malformed_extinf_nan_duration.m3u`, `16_malformed_extinf_unclosed_quote.m3u`, `17_malformed_extinf_unquoted_value.m3u`, `18_malformed_extinf_junk_after_quote.m3u`, `19_malformed_extinf_bad_attr_key.m3u` (todas línea 2) |
| `EmptyName` | 2 | `20_empty_name_blank_title.m3u` (2), `21_empty_name_blank_tvg_name.m3u` (2) |
| `EmptyPlaylist` | 2 | `05_empty_playlist_header_only.m3u` (1), `06_empty_playlist_header_attrs_comments.m3u` (1) |

Total: 13 válidos (35 canales) + 21 inválidos = 34 fixtures M3U. `InvalidChannel` está reservado en el parser actual y no se emite para esta gramática; no se usa en los fixtures.

## Parser M3U actual: qué acepta, ignora y rechaza

Resumen del contrato implementado en `crates/tivirust-m3u` (solo lectura para esta tarea):

- **Acepta** un BOM UTF-8 opcional solo al principio; LF y CRLF; líneas en blanco y comentarios `#...` después del header; `#EXTM3U` como primera línea no vacía, con atributos opcionales ignorados; entradas `#EXTINF:<duración> [clave="valor" ...],<título>` seguidas de una URL en su propia línea (tras directivas ignoradas); duración finita (`-1`, `0`, `12.5`, `NaN` no); atributos separados por espacios con valores entrecomillados que pueden contener espacios, comas y `=`, sin escapes; valores recortados y vacíos tratados como ausentes; si una clave se repite gana la última; título tras la primera coma fuera de comillas (puede contener comas), recortado; fallback a `tvg-name` si el título queda vacío; `#EXTGRP:<grupo>` antes o después del `#EXTINF` de la entrada (solo la siguiente entrada; `group-title` no vacío tiene prioridad; si está vacío o ausente se usa `#EXTGRP`); URL recortada y guardada verbatim, incluyendo query y fragmento.
- **Atributos conocidos**: `tvg-id` → `epg_id`, `tvg-name` → solo fallback de nombre, `tvg-logo` → `logo_url`, `group-title` → `group`.
- **Ignora**: cualquier otro atributo (`catchup`, `catchup-source`, `catchup-days`, `timeshift`, `tvg-chno`, `tvg-shift`, atributos personalizados), atributos del header (`x-tvg-url`, `url-tvg`), directivas desconocidas (`#EXTVLCOPT`, `#KODIPROP`, `#EXT-X-...`, comentarios) y la duración. `#EXTINF` sin `:` seguido de espacio o coma, o solo, es `MalformedExtInf`; `#EXTINFO:` y similares son directivas desconocidas ignoradas.
- **Rechaza** de forma fail-fast con `M3uError` tipado y línea 1-based: `MissingHeader`, `ExtInfWithoutUrl`, `UrlWithoutExtInf`, `MalformedExtInf`, `EmptyName`, `EmptyPlaylist`. La entrada vacía o solo con espacios da `MissingHeader` en línea 1; un header sin canales da `EmptyPlaylist` en la línea del header; un `#EXTINF` sin URL da el error en la línea del `#EXTINF`.

Limitaciones y decisiones abiertas (el parser no se ha modificado):

- **Catch-up/DVR**: `catchup*`, `catchup-days`, `timeshift` y `tvg-chno` se aceptan pero se descartan; el modelo `Channel` no tiene campos de archivo, ventana horaria ni número de canal. Los fixtures `06` y `10` documentan esa pérdida; el contrato Xtream sí incluye `tv_archive`, `tv_archive_duration` y `has_archive` como propuesta para el futuro adaptador, pero el parser M3U actual no los expone.
- **Sin pistas de audio/subtítulo, VOD ni series**: el parser solo produce `Playlist`/`Channel` con nombre, URL y tres metadatos opcionales. No hay modelo para pistas, `#EXT-X-...` de HLS, películas, series ni episodios. Los `.m3u8` de estos fixtures son listas IPTV extendidas, no manifiestos HLS.
- **Calidad**: etiquetas como `1080p`, `4K` o `HDR` solo son texto en `name`/`group`; no se infiere calidad, códec ni resolución.
- **Identidad**: no hay identidad estable de canal más allá del nombre, la URL y el `tvg-id` tal cual; no se normaliza `tvg-id`, no se deduplica por nombre/URL/EPG y no se conserva `tvg-name` si el título no está vacío.
- **URLs y dominios**: el parser solo exige que la URL no esté vacía; no valida esquema, host, IP ni dominio, y no hace peticiones. La política `.invalid`/`.test` y los marcadores sintéticos los comprueba `generate.py` sobre los fixtures, no el parser.
- **Codificación**: UTF-8; un BOM solo se reconoce al inicio absoluto de la entrada. Las etiquetas de idioma/atributos con escapes (`\"`, `\\`) no tienen semántica: las comillas se cuentan literalmente y no hay secuencias de escape.
- **Duplicados**: último valor gana; no se diagnostica duplicado. Atributos desconocidos y directivas desconocidas no fallan, lo que es deliberado para tolerar listas reales.
- **`tvg-name`**: no se expone como campo aparte; solo se usa si el título está vacío. `#EXTGRP` se consume en la siguiente entrada aunque haya líneas intermedias ignoradas.
- **Errores**: `InvalidChannel` existe en el enum pero el parser actual no lo emite; no hay error para URLs inválidas ni para metadatos desconocidos. El primer error detiene el parseo.

El parser real es la autoridad; el modelo Python de `generate.py` es una réplica pequeña de esa gramática para validar los fixtures sin cargo y puede divergir en entradas no representadas. `verify_with_parser.py` comprueba ambos contra los fixtures actuales.

## Xtream: contrato sintético propuesto (no probado contra proveedor real)

El contrato completo —endpoint → fichero, shapes, tipos, convenciones de fechas, auth sintética, reglas de consistencia y decisiones abiertas— está en [`contract.md`](contract.md). Resumen:

- 16 ficheros JSON de respuesta + `connection.json` (perfil de conexión sintético; 17 ficheros de contrato, los que lista `expected.json` y resume `xtream_summary.json`) + `expected.json` (inventario versionado). 11 endpoints/acciones distintos: `player_api` (auth OK y fallo), `get_live_categories`, `get_live_streams`, `get_live_streams` vacío, `get_vod_categories`, `get_vod_streams`, `get_vod_info`, `get_series_categories`, `get_series`, `get_series_info` (con episodios y variante vacía), `get_short_epg` (normal, archivo y vacío), `get_simple_data_table`.
- **No es un estándar único**: Xtream Codes/`player_api.php` no tiene una especificación formal única y los proveedores reales varían en campos, tipos, zonas horarias, errores y extensiones. Estos JSON son un **contrato sintético propuesto** para el futuro adaptador (issue #13), inspirado en nombres de campo habituales del ecosistema; **no se han verificado contra ningún proveedor real** ni debe afirmarse compatibilidad con uno. El adaptador deberá ser tolerante y validar contra proveedores autorizados cuando exista.
- **Hosts**: todos los hosts son `.invalid`: `api.xtream.invalid:8080`, `cdn.xtream.invalid`, `stream.xtream.invalid`, `vod.xtream.invalid`, `trailer.invalid`, `catchup.xtream.invalid`. Base sintética: `http://api.xtream.invalid:8080/player_api.php`; no es resoluble ni se usa en red.
- **Credenciales**: `synthetic_user_ag009` / `synthetic-pass-not-a-secret` en `connection.json` y `auth_ok.json`, `synthetic-sid-*` en `custom_sid`, y marcadores `synthetic-token-ag009` / `synthetic-session-ag009` en URLs M3U. Son marcadores explícitamente no secretos, no credenciales reales; `auth_failed.json` no repite `password`.
- **Instantánea fija**: `2026-01-15T10:45:00Z` = epoch `1768473900`. Los listings EPG usan UTC con `start`/`end` `YYYY-MM-DD HH:MM:SS` y `start_timestamp`/`stop_timestamp` epoch en string que deben coincidir; `now_playing` y `has_archive` son enteros 0/1 con reglas sintéticas documentadas en `contract.md`.
- **Coherencia**: `category_id` de streams y series existe en sus categorías; `stream_id` y `series_id` únicos; `epg_channel_id` enlaza con `epg_listings[].epg_id`; `channel_id` es el `stream_id`; `get_vod_info` describe el stream 201 de `get_vod_streams`; `get_series_info` referencia series 301 y la variante vacía la 303; los listings solapados de `get_short_epg_archive` y `get_simple_data_table` comparten metadatos; las categorías 5 (live), 12 (VOD) y 22 (series) están vacías a propósito; stream 105 es el de archivo/catch-up (`tv_archive=1`); 106 tiene nulos explícitos; 108 omite campos opcionales; 203 tiene rating/icon nulos y sin `custom_sid`; 303 no tiene episodios; `get_live_streams_empty`, `get_short_epg_empty` y `get_series_info_empty` cubren listas vacías; hay Unicode y títulos con comas.
- **Fechas**: `added`, `last_modified`, `exp_date`, `created_at`, `start_timestamp`, `stop_timestamp` son strings de dígitos epoch Unix UTC; `timestamp_now` es entero; `releasedate`/`releaseDate` son fechas `YYYY-MM-DD`; `duration` `HH:MM:SS` debe corresponder a `duration_secs`; `rating` es string decimal 0..10 y `rating_5based` número 0..5. Los proveedores reales varían en estos formatos; el contrato fija una convención para los fixtures.
- **Fuera de alcance aquí**: `xmltv.php`, un `get_all_epg` completo, `get.php`/generación de M3U del servidor, `get_short_epg` con `limit`, paginación, cabeceras HTTP y códigos de estado. El dataset grande de EPG/XMLTV vive en `tools/fixtures/guide/`; estos ficheros Xtream son ejemplos pequeños de contrato. `get_all_epg` no se incluye porque no forma parte del contrato sintético acordado; si el adaptador lo necesita, se decidirá y ampliará con su propio fixture.

## Uso previsto por otras tareas

- **AG-002 (PoC de reproducción con Media3)**: puede usar los M3U válidos como listas pequeñas para importación, orden de canales, metadatos y manejo de errores con el parser real (`tivirust_m3u::parse`), y `expected_m3u.json` como oráculo de nombre/URL/EPG/grupo/logo. Los hosts `.invalid` **no son reproducibles**: para playback real de la PoC deben usarse los escenarios de `tools/fixtures/streams/` y apuntar las URLs al servidor local de loopback correspondiente. Los M3U inválidos sirven para probar estados de error y línea reportada. Los JSON Xtream no deben tratarse como compatibilidad de proveedor hasta que exista el adaptador de la issue #13.
- **AG-004 (PoC de guía y EPG a escala)**: puede usar los Xtream EPG pequeños (`get_short_epg*.json`, `get_simple_data_table.json`) para mapear `epg_channel_id` ↔ `epg_listings[].epg_id` y `stream_id` ↔ `channel_id`, probar `now_playing`/`has_archive`, canales sin EPG (`106`), archivo (`105`) y respuestas vacías; y los `tvg-id` de los M3U (`news.one`, `sports.two`, `docs.one`, `sports.ultra`, `news.archive`, `canal.ñ`, etc.) como identificadores EPG sintéticos coherentes con los `epg_channel_id` Xtream. El volumen de 3.000 canales / 50.000 programas y XMLTV/DST queda en `tools/fixtures/guide/`; estos fixtures no lo sustituyen.
- **Futuro adaptador Xtream (#13)**: `connection.json` + los JSON de `fixtures/xtream/` + `contract.md` + `xtream_summary.json` forman el contrato de entrada propuesto; no hay cliente ni servidor implementados. Cualquier cambio de forma debe reflejarse en fixtures, `contract.md`, `expected.json` y `generate.py`.

## Validación, determinismo y manifest

`generate.py` falla con código 1 y mensajes `ERROR:` si detecta cualquiera de estos problemas:

1. **M3U**: JSON esperado mal formado; fixtures declarados ausentes o no declarados; tamaño fuera de rango (válidos 1..4096 bytes, inválidos 0..4096); UTF-8 inválido; el modelo de referencia no produce exactamente los canales esperados (nombre, URL, EPG, grupo, logo y orden) o no produce el `M3uErrorKind`/línea esperados; URL de stream/logo o de cualquier texto fuera de `.invalid`/`.test`; IP literal; patrones de secreto real; parámetros de credencial o campos JSON de credencial no sintéticos.
2. **Xtream**: JSON mal formado; ficheros ausentes/extra; tamaño > 32768 bytes; política de hosts/credenciales; shapes estrictos (campos obligatorios, opcionales y desconocidos); tipos y rangos; unicidad de IDs; referencias de categorías, VOD info, series info y EPG; coincidencia de timestamps `start`/`end` con sus epoch; `now_playing` y `has_archive` según la instantánea y `tv_archive`; solapamiento coherente entre ficheros EPG; totales esperados; `snapshot_utc`/`snapshot_epoch`; `connection.json` y marcadores sintéticos.
3. **Inventario**: todo fichero de `fixtures/` debe estar esperado (no se admiten ficheros sueltos); `expected.json` de M3U y Xtream debe declarar todos los fixtures.

Los derivados son JSON con claves ordenadas (`sort_keys`), UTF-8, indentación de 2 espacios y salto final; no incluyen timestamps de generación, rutas absolutas, nombres de usuario del sistema ni salidas de cargo. `manifest.json` incluye `counts` (`artifacts: 2` y `output_files: 3`: los dos derivados más el propio manifest), `inputs` (todos los ficheros versionados de `fixtures/` con `path` relativo a `tools/fixtures/sources/`, `bytes` y `sha256`), `artifacts` (los derivados distintos del propio manifest, con `path` relativo al directorio de salida, `bytes` y `sha256`) y notas. El propio `manifest.json` no se autorreferencia en `artifacts`; `--check` verifica su SHA-256 contra la regeneración temporal.

Para añadir o cambiar un fixture: mantenerlo pequeño e inventado; actualizar `expected.json` (y `contract.md`/README si cambia el contrato); ejecutar `generate.py` y `generate.py --check`; si se toca M3U, ejecutar además `--parser-check`. No editar a mano `out/`.

## Límites y decisiones abiertas

- **Xtream no verificado contra proveedores reales**: el contrato es una propuesta; nombres, tipos y reglas pueden no coincidir con un panel concreto. Queda abierto para la issue #13: envelope de errores distinto de `auth=0`, `server_info.url` vs URL base, formatos de fecha/epoch, `epg_channel_id` alfanumérico (en estos fixtures incluye `canal.ñ`), semántica exacta de `has_archive`/`now_playing`, `get_all_epg`/`xmltv.php`, paginación y cabeceras. No afirmar compatibilidad con un proveedor real.
- **Parser M3U sin cambios**: no se ha tocado `crates/**`. Las limitaciones anteriores (catch-up, pistas, identidad, calidad, validación de dominios) son del parser actual; si el producto las necesita, se abordarán en su tarea/ADR.
- **Política de dominios solo en fixtures**: el parser real acepta cualquier URL no vacía; los tests que usen estos fixtures no deben asumir que el parser rechaza hosts reales. La garantía de que los fixtures no contienen hosts reales la da `generate.py`.
- **Verificación Rust opcional**: `--parser-check` depende de la toolchain instalada y de `--offline`; en un entorno sin Rust, `--check` sigue siendo el check estándar y la verificación con el parser queda pendiente de ejecutar donde haya toolchain. No se ha conectado a CI ni a `scripts/check.sh` (fuera del write scope de esta tarea).
- **Evidencia**: la ejecución local (comandos, resultados del parser, conteos, hashes, pruebas negativas y comprobaciones de `.gitignore`) se registra en `local/ag-009/sources/evidence.md`, que está ignorado por Git y no forma parte del PR.

## Procedencia y seguridad

Contenido 100 % sintético e inventado para TiviRust: nombres, títulos, tramas, identificadores, timestamps, URLs y credenciales son ficticios. Los hosts usan los TLD reservados `.invalid`/`.test`; las credenciales son marcadores que se autodescriben como no secretos (`synthetic-*`, `not-a-secret`). No se ha consultado ninguna lista, cuenta, EPG, proveedor, captura ni dato de usuario, ni material de TiviMate. Los fixtures no son una lista utilizable ni un cliente; cualquier usuario real debe aportar sus propias fuentes en runtime.
