# Contrato sintético propuesto para `player_api.php` (Xtream-like)

> **Estado:** propuesta de contrato sintético para el futuro adaptador Xtream (issue #13), **no implementado** y **no verificado contra ningún proveedor real**. Xtream Codes/`player_api.php` no tiene un estándar único y los paneles reales varían; estos JSON son datos inventados que fijan una forma de trabajo para TiviRust. No debe afirmarse compatibilidad con un proveedor concreto.

Esta carpeta (`fixtures/xtream/`) contiene respuestas JSON pequeñas, coherentes entre sí y versionadas, más un perfil de conexión y un manifiesto de expectativas (`expected.json`). Todo es inventado: hosts `.invalid`, cuentas y tokens `synthetic-*` explícitamente **no secretos**, sin red ni datos reales. Los nombres de campo se inspiran en los usos habituales de `player_api.php` en el ecosistema Xtream, pero el conjunto, los tipos y las reglas son los de este contrato.

## 1. Perfil de conexión y autenticación sintética

`connection.json`:

| Campo | Valor | Notas |
|---|---|---|
| `base_url` | `http://api.xtream.invalid:8080` | Host `.invalid` reservado; no resoluble. |
| `player_api_path` | `/player_api.php` | Ruta relativa a `base_url`. |
| `username` | `synthetic_user_ag009` | Marcador sintético; no es una cuenta. |
| `password` | `synthetic-pass-not-a-secret` | Marcador sintético; no es un secreto. |
| `output_format` | `m3u8` | Formato de salida pedido al servidor en este contrato. |
| `note` | texto | Declara que son marcadores sintéticos, no secretos y no reales. |

Los marcadores de credencial usados en todo el área son:

| Marcador | Dónde aparece | Qué es |
|---|---|---|
| `synthetic_user_ag009` | `connection.json`, `auth_ok.json` (`user_info.username`), `auth_failed.json`, URLs M3U de ejemplo | Usuario inventado, no real. |
| `synthetic-pass-not-a-secret` | `connection.json`, `auth_ok.json` (`user_info.password`), URL M3U de ejemplo | Contraseña inventada, no secreta. |
| `synthetic-token-ag009` | URLs de ejemplo de los M3U `03_quoted_commas_equals`, `09_urls_query_fragment` y `12_synthetic_credentials` | Token inventado, no secreto. |
| `synthetic-session-ag009` | URL de ejemplo de `09_urls_query_fragment` | Sesión inventada, no secreta. |
| `synthetic-sid-XXXX` | `custom_sid` de streams, VOD y episodios | Identificador de sesión sintético, no secreto. |

`auth_ok.json` repite el usuario y la contraseña sintéticos como haría una respuesta de autenticación; `auth_failed.json` no incluye `password`. Ninguno de estos valores permite acceso a nada: los hosts no existen y los marcadores se autodescriben como no secretos. En runtime, el adaptador real deberá tratar usuario/contraseña como datos sensibles (no imprimirlos ni loguear URLs completas); estos ficheros son solo fixtures de test.

## 2. Endpoints y ficheros

Convención de URL sintética: `{base_url}/player_api.php?username=...&password=...[&action=...]`. El parámetro `action` y los identificadores de consulta no forman parte del cuerpo de la respuesta y no se incluyen en los JSON. Las variantes de un mismo endpoint se distinguen por sufijo en el nombre del fichero; `expected.json` mapea cada fichero a su `kind`, `endpoint` y expectativas.

| Petición sintética | Fichero | Forma de la respuesta | Contenido |
|---|---|---|---|
| `player_api.php` (sin `action`), credenciales válidas | `auth_ok.json` | objeto `{user_info, server_info}` | `user_info.auth = 1`; cuenta sintética activa; `server_info` con `time_now`/`timestamp_now` de la instantánea. |
| `player_api.php` (sin `action`), credenciales inválidas | `auth_failed.json` | objeto `{user_info, server_info}` | `user_info.auth = 0`, `status = "Disabled"`; `exp_date = null`; sin `password`; `server_info` reducido. |
| `?action=get_live_categories` | `get_live_categories.json` | array de categorías | 5 categorías; la 5 está vacía. |
| `?action=get_live_streams` | `get_live_streams.json` | array de streams | 8 streams `live`; 105 con archivo; 106 con nulos; 108 con campos opcionales ausentes; Unicode en 102/107/108. |
| `?action=get_live_streams` (servidor sin directos) | `get_live_streams_empty.json` | array vacío `[]` | Borde de lista vacía. |
| `?action=get_vod_categories` | `get_vod_categories.json` | array de categorías | 3 categorías; la 12 está vacía. |
| `?action=get_vod_streams` | `get_vod_streams.json` | array de películas | 4 películas `movie`; 203 con `stream_icon`/`rating`/`rating_5based` nulos y sin `custom_sid`; 202/204 con comas/Unicode. |
| `?action=get_vod_info&vod_id=201` | `get_vod_info.json` | objeto `{info, movie_data}` | Ficha de la película 201; coherente con `get_vod_streams.json`. |
| `?action=get_series_categories` | `get_series_categories.json` | array de categorías | 3 categorías; la 22 está vacía. |
| `?action=get_series` | `get_series.json` | array de series | 3 series; 302 con comas/Unicode; 303 con nulos, `backdrop_path: []` y sin episodios. |
| `?action=get_series_info&series_id=301` | `get_series_info.json` | objeto `{seasons, episodes}` | 2 temporadas, 3 episodios; 301 referenciada en `get_series.json`. |
| `?action=get_series_info&series_id=303` | `get_series_info_empty.json` | objeto `{seasons: [], episodes: {}}` | Borde de serie sin episodios; 303 referenciada en `get_series.json`. |
| `?action=get_short_epg&stream_id=101` | `get_short_epg.json` | objeto `{epg_listings}` | 3 listings de `news.one`; ninguno archivable. |
| `?action=get_short_epg&stream_id=105` | `get_short_epg_archive.json` | objeto `{epg_listings}` | 2 listings de `news.archive`; canal con `tv_archive=1`; el actual es archivable y el futuro no. |
| `?action=get_short_epg&stream_id=106` | `get_short_epg_empty.json` | objeto `{epg_listings: []}` | Canal sin EPG (`epg_channel_id: null`). |
| `?action=get_simple_data_table&stream_id=105` | `get_simple_data_table.json` | objeto `{epg_listings}` | 4 listings de `news.archive`; solapa 2 intervalos con `get_short_epg_archive.json`. |
| Perfil de conexión (no es respuesta) | `connection.json` | objeto | Ver sección 1. |
| Inventario esperado (no es respuesta) | `expected.json` | objeto | `schema`, `snapshot_utc`, `snapshot_epoch`, `connection`, `files` con expectativas por fichero. |

Cuentas: 16 ficheros de respuesta + `connection.json` = 17 ficheros de contrato (los que lista `fixtures/xtream/expected.json` y resume `out/sources/xtream_summary.json`); más `expected.json` como inventario versionado. `generate.py` exige que no haya otros ficheros en `fixtures/xtream/`.

**Fuera de alcance de este contrato:** `xmltv.php`, un `get_all_epg` completo, `get.php`/generación de listas M3U por el servidor, paginación, cabeceras HTTP, códigos de estado HTTP, límites de conexión reales, `get_short_epg` con `limit` distinto del conjunto devuelto, y cualquier campo específico de un proveedor. El dataset grande de EPG/XMLTV está en `tools/fixtures/guide/`. Si el adaptador necesita `get_all_epg` o `xmltv.php`, se decidirá y añadirá con su propio fixture; no se afirma que este contrato los cubra.

## 3. Convenciones transversales

### 3.1 Instantánea temporal

Todos los ficheros describen una **instantánea estática** en `2026-01-15T10:45:00Z` (epoch UTC `1768473900`). `expected.json` declara `snapshot_utc` y `snapshot_epoch`; `auth_ok.json`/`auth_failed.json` llevan ese valor en `server_info.timestamp_now` (entero) y `server_info.time_now` (`YYYY-MM-DD HH:MM:SS`, UTC). No hay reloj real ni `now()`: `now_playing` y `has_archive` se calculan contra esa instantánea.

### 3.2 Fechas y duraciones

| Dato | Formato en los fixtures | Ejemplo | Notas |
|---|---|---|---|
| `start`, `end` (EPG) | string `YYYY-MM-DD HH:MM:SS`, UTC | `2026-01-15 10:30:00` | Sin offset textual; el contrato fija UTC. Deben corresponder a los epoch. |
| `start_timestamp`, `stop_timestamp` | string de dígitos, epoch Unix UTC en segundos | `1768473000` | Coinciden exactamente con `start`/`end`; `stop_timestamp > start_timestamp`. |
| `added`, `last_modified`, `exp_date`, `created_at` | string de dígitos, epoch Unix UTC | `1767225600` | `exp_date` de `auth_failed` es `null`; `last_modified` es epoch no fecha ISO. |
| `timestamp_now` (`server_info`) | entero, epoch Unix UTC | `1768473900` | El único epoch como número; los demás son strings. |
| `releasedate` (VOD), `releaseDate` (serie) | string `YYYY-MM-DD` | `2025-11-20` | Fecha sin hora; el nombre difiere entre VOD y serie a propósito. |
| `releasedate` (episodio) | string `YYYY-MM-DD` | `2025-09-01` | Igual que VOD. |
| `duration` | string `HH:MM:SS` | `01:38:00` | Debe corresponder a `duration_secs`. |
| `duration_secs` | entero > 0 | `5880` | Segundos. |
| `episode_run_time` | string de minutos | `45` | Minutos; en series 303 es `null`. |
| `bitrate` | entero > 0 | `4200` | kbps sintéticos. |

Los proveedores reales varían (epoch como número o string, fechas locales sin zona, campos ausentes, formatos `dd/mm/yyyy`, etc.). El adaptador debería parsear de forma tolerante y normalizar a UTC, pero **estos fixtures imponen las convenciones de la tabla**; no se ha validado su frecuencia en proveedores reales.

### 3.3 Ratings y contenedores

- `rating`: string decimal en `0..10` (p. ej. `"7.5"`); puede ser `null` en VOD/series (203, 303). En `get_vod_info.info` y en los episodios es obligatorio y no nulo.
- `rating_5based`: número JSON (int o float) en `0..5` (p. ej. `3.75`); puede ser `null` en VOD/series (203, 303).
- `container_extension`: extensión sin punto (`mp4`, `mkv`), minúsculas.
- `is_adult`: string `"0"`/`"1"`.
- `tv_archive`: entero `0`/`1`; `tv_archive_duration`: entero de días; si `tv_archive=1`, la duración es > 0 (stream 105: 7 días).

### 3.4 Nulos, ausentes y listas vacías

- Los campos **obligatorios** están siempre presentes con su tipo; los **opcionales** pueden estar ausentes, ser `null` o tener valor. El adaptador debe aceptar ambas formas para opcionales.
- Ejemplos deliberados: stream 106 tiene `stream_icon`, `epg_channel_id`, `custom_sid` a `null` y `direct_source: ""`; stream 108 omite por completo `stream_icon`, `epg_channel_id`, `custom_sid`, `tv_archive` y `tv_archive_duration`; película 203 tiene `stream_icon`, `rating`, `rating_5based` a `null` y omite `custom_sid`; serie 303 tiene `rating`, `rating_5based`, `youtube_trailer`, `episode_run_time` a `null` y `backdrop_path: []`; `auth_failed.user_info.exp_date` es `null`.
- Listas vacías: `get_live_streams_empty.json` (`[]`), `get_short_epg_empty.json` (`{"epg_listings": []}`), `get_series_info_empty.json` (`{"seasons": [], "episodes": {}}`), `backdrop_path: []` en 303, y categorías sin elementos (5, 12, 22).
- `generate.py` comprueba shape estricto: un campo no previsto en este contrato es un error de fixture; el adaptador real puede encontrar campos extra de proveedores y debería ignorarlos, pero estos fixtures no los modelan.

### 3.5 Identificadores

- `category_id`: string de dígitos (`"1"`..`"5"` live, `"10"`..`"12"` VOD, `"20"`..`"22"` series). `parent_id`: entero `0` (catálogo plano; no se modela jerarquía).
- `stream_id`: entero. Directos `101..108`; VOD `201..204`. Los espacios de IDs son disjuntos, pero el adaptador debería clavear por tipo además de por ID.
- `series_id`: entero `301..303`; `num` es el ordinal de presentación (no un ID).
- `episode.id`: string de dígitos (`"700101"`, `"700102"`, `"700201"`); `episode_num` y `season`/`season_number` son enteros.
- `epg_channel_id`: string; en este contrato puede ser alfanumérico e incluir Unicode (`"news.one"`, `"sports.two"`, `"news.archive"`, `"canal.ñ"`). Es una decisión sintética para enlazar con `tvg-id` de los M3U; un proveedor real suele usar IDs numéricos.
- `epg_listings[].id`: string de dígitos único en todos los ficheros EPG (`5001..5003`, `5101..5102`, `5201..5204`).
- `custom_sid`: marcador `synthetic-sid-...`; no es un SID real.

### 3.6 `translation`/`lang` e idioma

`epg_listings[].lang` es un string no vacío; en los fixtures es `"en"`. No se modelan traducciones múltiples ni el campo `translation` de otros productos. Los títulos con Unicode están en español, japonés y ruso en los datos de catálogo/EPG.

## 4. Shapes por entidad

Tipos JSON: `string`, `int`, `number`, `bool`, `null`, `array`, `object`. «Obligatorio» significa presente en todos los ficheros de esa entidad; «opcional» puede faltar o ser `null` salvo que se indique.

### 4.1 `auth_ok.json` y `auth_failed.json`

`user_info` (auth OK): `username` string (marcador), `password` string (marcador no secreto), `message` string (declara synthetic/no secreto), `auth` int (`1`), `status` string (`"Active"`), `exp_date` string de dígitos (epoch), `is_trial` `"0"`/`"1"`, `active_cons` string de dígitos, `created_at` string de dígitos, `max_connections` string de dígitos, `allowed_output_formats` array no vacío de `"m3u8"`/`"ts"`.

`user_info` (auth fallida): `username` string (marcador), `auth` int (`0`), `status` string (`"Disabled"`), `message` string (synthetic/no real), `exp_date` `null` (opcional; aquí presente y nulo). **No** incluye `password`.

`server_info` (auth OK): `url` string host `.invalid` (`"api.xtream.invalid"`, sin esquema), `port` `"8080"`, `https_port` `"8443"`, `server_protocol` `"http"`, `rtmp_port` `"1935"`, `timezone` `"UTC"`, `timestamp_now` int, `time_now` string UTC. `server_info` (auth fallida): `url`, `port`, `server_protocol`, `timezone`, `timestamp_now`, `time_now` (sin `https_port` ni `rtmp_port`; es una variante reducida deliberada).

### 4.2 Categorías (`get_live_categories`, `get_vod_categories`, `get_series_categories`)

Cada elemento: `category_id` string de dígitos, `category_name` string no vacío (puede llevar comas), `parent_id` int `0`. Totales: 5 live, 3 VOD, 3 series. Categorías vacías declaradas: live `5`, VOD `12`, series `22`.

### 4.3 Streams en directo (`get_live_streams.json`)

Obligatorios: `num` int (ordinal), `name` string no vacío, `stream_type` `"live"`, `stream_id` int, `category_id` string de dígitos.
Opcionales: `stream_icon` string URL `.invalid` o `null`, `epg_channel_id` string no vacío o `null`, `added` string de dígitos (epoch), `custom_sid` string `synthetic-sid-...` o `null`, `tv_archive` int `0`/`1`, `tv_archive_duration` int ≥ 0 (días; > 0 si `tv_archive=1`), `direct_source` string URL `.invalid` o `""`, `is_adult` `"0"`/`"1"`.

Datos sintéticos: 101 News One (`news.one`, cat 1, logo, `tv_archive=0`), 102 Sports, Live — 1080p (`sports.two`, cat 2), 103 Sports Ultra 4K (`sports.ultra`, cat 2), 104 Docs Channel (`docs.one`, cat 3), 105 Archive News (`news.archive`, cat 1, `tv_archive=1`, `tv_archive_duration=7`), 106 Local Radio, UK & IE (cat 4, `stream_icon`/`epg_channel_id`/`custom_sid` null, `direct_source` vacío), 107 Canal Ñandú — Noticias, 24h (`canal.ñ`, cat 1, Unicode), 108 News, Weather & More — 24h (cat 1, campos opcionales ausentes).

### 4.4 Películas VOD (`get_vod_streams.json`, `get_vod_info.json`)

`get_vod_streams.json`, cada elemento: obligatorios `num` int, `name` string, `stream_type` `"movie"`, `stream_id` int, `stream_icon` URL o `null`, `rating` string decimal o `null`, `rating_5based` number 0..5 o `null`, `added` string de dígitos, `category_id` string de dígitos, `container_extension` string, `direct_source` URL `.invalid`, `is_adult` `"0"`/`"1"`; opcional `custom_sid` string `synthetic-sid-...` o `null`.

- 201 `The Synthetic Signal` (cat 10, mp4, `"7.5"`, `3.75`, `synthetic-sid-0201`).
- 202 `Noche de Cine, Vol. 2` (cat 11, mkv, `"8.1"`, `4.05`, `synthetic-sid-0202`).
- 203 `Documental: El Archivo Infinito — Versión Extendida` (cat 10, mp4, `stream_icon`/`rating`/`rating_5based` nulos, sin `custom_sid`).
- 204 `Short, Weird & Unicode: 東京物語` (cat 11, mkv, `"6.9"`, `3.45`, `synthetic-sid-0204`).

`get_vod_info.json` (para `vod_id=201`): objeto con exactamente `info` y `movie_data`.

- `info`: `tmdb_id` string de dígitos (inventado), `name`, `o_name`, `cover_big` URL, `movie_image` URL (coincide con `stream_icon` de 201), `releasedate` fecha, `episode_run_time` minutos en string, `youtube_trailer` URL `.invalid` o `null`, `director`, `actors`, `country`, `genre`, `plot` (strings; `plot` no vacío), `rating`, `rating_5based`, `backdrop_path` array de URLs, `duration_secs`, `duration` (`HH:MM:SS`, coherente), `bitrate`.
- `movie_data`: `stream_id` (`201`), `name`, `added`, `category_id`, `container_extension`, `custom_sid`, `direct_source` (deben coincidir con el stream 201 de `get_vod_streams.json`; `movie_image` = `stream_icon`; ratings equivalentes).

### 4.5 Series (`get_series.json`, `get_series_info.json`)

`get_series.json`, cada elemento: `num` int, `name` string, `series_id` int, `cover` URL o `null`, `plot` string no vacío, `cast`/`director`/`genre` strings (pueden ser vacíos en 303), `releaseDate` fecha, `last_modified` epoch en string, `rating` string decimal o `null`, `rating_5based` number o `null`, `backdrop_path` array de URLs (puede ser `[]`), `youtube_trailer` URL o `null`, `episode_run_time` minutos en string o `null`, `category_id` string de dígitos.

- 301 `The Synthetic Chronicles` (cat 20, `"8.0"`, `4.0`, con episodios).
- 302 `Mini: El Último Tren, 1999` (cat 21, `"7.2"`, `3.6`, sin `get_series_info` en este contrato).
- 303 `Empty Series — No Episodes Yet` (cat 20, ratings/trailer/duración nulos, `backdrop_path: []`).

`get_series_info.json` (para `series_id=301`): objeto con exactamente `seasons` y `episodes`.

- `seasons`: array de `{season_number: int >= 1, name: string, cover: URL, episode_count: int}`; `episode_count` debe igualar el número de episodios de esa temporada. Temporadas 1 (2 episodios) y 2 (1 episodio); nombre de la temporada 2 con coma: `Season 2, The Return`.
- `episodes`: objeto cuyas claves son `str(season_number)` (`"1"`, `"2"`) y cuyos valores son arrays de episodios. Cada episodio: `id` string de dígitos, `episode_num` int secuencial desde 1, `title` string, `container_extension` string, `custom_sid` `synthetic-sid-...`, `added` epoch en string, `season` int (coincide con la clave), `direct_source` URL `.invalid`, `info` objeto con `tmdb_id` string de dígitos, `releasedate` fecha, `plot` string, `duration_secs` int, `duration` `HH:MM:SS` coherente, `movie_image` URL, `season` int (coincide), `rating` string decimal, `rating_5based` number. Episodios: 700101 (`Pilot, The Signal`, T1E1), 700102 (`Echoes, Part 2`, T1E2), 700201 (`Season Two, Episode One — 4K`, T2E1).
- `get_series_info_empty.json` (para `series_id=303`): `{"seasons": [], "episodes": {}}`.

### 4.6 EPG (`get_short_epg*.json`, `get_simple_data_table.json`)

Todos son objetos con exactamente la clave `epg_listings`, un array (posiblemente vacío). Cada listing tiene exactamente:

| Campo | Tipo | Regla |
|---|---|---|
| `id` | string de dígitos | Único en todos los ficheros EPG. |
| `epg_id` | string | Identificador del canal EPG; igual al `epg_channel_id` del stream objetivo (`news.one`, `news.archive`). |
| `title` | string no vacío | Título del programa. |
| `lang` | string no vacío | Idioma del listing (`en` en los fixtures). |
| `start`, `end` | string `YYYY-MM-DD HH:MM:SS` UTC | `end > start`. |
| `description` | string no vacío | Sinopsis inventada. |
| `channel_id` | string | Igual a `str(stream_id)` del stream objetivo (`"101"`, `"105"`, `"106"`). |
| `start_timestamp`, `stop_timestamp` | string de dígitos | Epoch UTC que debe coincidir exactamente con `start`/`end`. |
| `now_playing` | int `0`/`1` | `1` si `start <= instantánea < end`, si no `0`. |
| `has_archive` | int `0`/`1` | `1` si el stream tiene `tv_archive=1` y `start <= instantánea`; si no `0`. Un listing futuro no es archivable; uno ya iniciado de un canal con archivo sí. |

Reglas de coherencia EPG:

- El `stream_id` objetivo debe existir en `get_live_streams.json`; su `epg_channel_id` debe ser igual al `epg_id` de los listings (o `null` si la lista está vacía, como 106).
- `now_playing` y `has_archive` se derivan de la instantánea `2026-01-15T10:45:00Z` y de `tv_archive`; los fixtures no representan un reloj real.
- Los listings que describen el mismo stream e intervalo en ficheros distintos deben compartir `epg_id`, `title`, `description` y `lang` (aunque su `id` difiera). `get_short_epg_archive.json` y `get_simple_data_table.json` comparten exactamente 2 intervalos (10:00–11:00 y 11:00–12:00 del stream 105).
- `get_short_epg.json` (stream 101, `news.one`, sin archivo): 5001 10:00–10:30 (pasado), 5002 10:30–11:00 (en curso, `now_playing=1`), 5003 11:00–12:00 (futuro); `has_archive=0` en todos.
- `get_short_epg_archive.json` (stream 105, `news.archive`, archivo): 5101 10:00–11:00 (en curso, `now_playing=1`, `has_archive=1`), 5102 11:00–12:00 (futuro, ambos 0).
- `get_short_epg_empty.json` (stream 106, sin `epg_channel_id`): `[]`.
- `get_simple_data_table.json` (stream 105): 5201 08:00–09:00, 5202 09:00–10:00, 5203 10:00–11:00 (en curso), 5204 11:00–12:00; `now_playing=1` solo 5203; `has_archive=1` en 5201, 5202 y 5203; 0 en 5204.

## 5. Invariantes entre ficheros (comprobadas por `generate.py`)

1. `category_id` de cada stream live/VOD y de cada serie existe en las categorías de su tipo; las categorías vacías son exactamente live `5`, VOD `12`, series `22`.
2. `stream_id` únicos dentro de live y de VOD; `series_id` únicos; `num` únicos; `episode.id` únicos en `get_series_info*`; `epg_listings[].id` únicos entre todos los ficheros EPG.
3. `epg_channel_id` de directos único cuando no es `null`; `get_short_epg*` y `get_simple_data_table` apuntan a un stream existente y a su `epg_channel_id`; `channel_id` es `str(stream_id)`.
4. `get_short_epg_archive.json` y `get_simple_data_table.json` comparten 2 intervalos con los mismos metadatos; los listings con mismo stream+intervalo no se contradicen.
5. `get_vod_info.json` describe el stream 201 de `get_vod_streams.json`: `movie_data` coincide en `name`, `added`, `category_id`, `container_extension`, `custom_sid`, `direct_source`; `info.name`, `info.movie_image` (= `stream_icon`) y ratings coinciden.
6. `get_series_info.json` referencia `series_id=301` y `get_series_info_empty.json` referencia `series_id=303`, ambas presentes en `get_series.json`; `episode_count` de cada temporada coincide con su lista; `season`/`season_number`/claves de `episodes` concuerdan; `duration` concuerda con `duration_secs`.
7. `get_vod_info` y episodios de serie referencian URLs `.invalid`; `server_info.url` y todos los hosts son `.invalid`/`.test`; ningún literal IPv4; credenciales solo con marcadores sintéticos.
8. `auth_ok`/`auth_failed` comparten `timestamp_now`/`time_now` con la instantánea; `auth_ok` usa `auth=1` y `auth_failed` `auth=0`; `connection.json` usa los mismos marcadores y host base.

## 6. Decisiones abiertas para el futuro adaptador (#13)

Estas preguntas quedan explícitamente abiertas; el contrato actual es una base sintética, no una respuesta validada:

- **Envelope de error**: aquí solo se modela `auth=0` con `user_info`/`server_info`; no hay códigos de error, `message` de error general, HTTP 4xx/5xx ni rate limiting. ¿Cómo responde un panel real ante credenciales inválidas, cuenta caducada o límite de conexiones?
- **Construcción de URLs**: `connection.json` fija `base_url` + `/player_api.php`; el adaptador debe decidir cómo combinar `http`/`https`, `port`/`https_port`, `server_protocol` y `server_info.url`. Los fixtures usan `api.xtream.invalid:8080` y `server_info.url` sin esquema.
- **Tipos y formatos**: epoch como string vs entero, fechas locales vs UTC, `rating` string vs número, `custom_sid` nulo/ausente, campos extra de proveedor. El contrato fija una convención; el adaptador real necesitará tolerancia y pruebas contra paneles autorizados.
- **EPG**: `epg_channel_id` alfanumérico con Unicode es una simplificación para enlazar con `tvg-id`; los paneles reales suelen usar IDs numéricos. `get_all_epg`/`xmltv.php` no están modelados; `epg_id` vs `channel_id` puede variar. La semántica de `has_archive` es una regla sintética; `now_playing` no debería ser la única fuente (usar los timestamps).
- **VOD/series**: `get_vod_info` y `get_series_info` reales tienen campos muy variables; `episode_count` y ciertos campos de `info` son una comodidad de este contrato. No se modelan temporadas sin `episode_count`, episodios especiales, trailers múltiples ni categorías jerárquicas.
- **Transporte**: no se modelan cabeceras, user-agent, compresión, cookies, TLS, redirecciones ni timeouts; todo eso queda para el adaptador real y sus pruebas con proveedores autorizados.
- **Compatibilidad**: no se afirma que un panel real acepte este contrato tal cual. Cualquier afirmación de compatibilidad requerirá evidencia de pruebas contra proveedores autorizados y revisión de privacidad/seguridad.

## 7. Cómo ampliar o validar

1. Editar/añadir el JSON en `fixtures/xtream/` con datos inventados y hosts `.invalid`/`.test`; nada de valores reales.
2. Actualizar `expected.json` (fichero, `kind`, `endpoint`, conteos, IDs, expectativas) y, si cambia la forma, este contrato y el README.
3. Ejecutar `python3 tools/fixtures/sources/generate.py` y después `generate.py --check`; revisar `ERROR:` si falla. El generador valida shape, referencias, política de hosts/credenciales, fechas y totales, y escribe `out/sources/xtream_summary.json` y `manifest.json`.
4. Si se toca M3U, ejecutar además `python3 tools/fixtures/sources/generate.py --check --parser-check` (verificación opcional contra el parser Rust real; el check estándar no la exige).
