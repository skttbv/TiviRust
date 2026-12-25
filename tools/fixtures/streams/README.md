# Streams — 26 escenarios sintéticos para AG-009

Fixtures de vídeo, audio y subtítulos **100 % sintéticos** para cubrir los **20 streams jugables** de
[AG-002](../../../docs/roadmap.md) (issue #2) —S01–S14 + S21–S26— y **6 pruebas de error/recuperación**
aparte (S15–S20), sin hardware, sin red y sin contenido de terceros. La matriz
versionada es [`scenarios.json`](scenarios.json); el generador es [`generate.py`](generate.py); el servidor
de loopback con inyección de fallos es [`serve.py`](serve.py).

> **Estado de verificación (resumen):** generación determinista, `--check`, `ffprobe` y decodificación
> `ffmpeg` de todos los medios, **cero URLs externas en texto y medios**, estructura HLS, subtítulos,
> faststart, catálogo de catch-up, política de URLs y planificador de fallos **sí** están verificados en
> escritorio. La reproducción con Media3 de la ola 2 (harness propio en el emulador Android D05, que
> **no es una TV real**) se registra en [docs/spikes/playback.md](../../../docs/spikes/playback.md); este README no adelanta sus resultados.
> **No** se verifica aquí la reproducción real, la estabilidad de 1 h, el comportamiento de Media3 ante los
> fallos inyectados ni la resolución DNS real de `.invalid`; los resultados esperados de los escenarios
> son **hipótesis de diseño** hasta que haya ejecuciones identificadas en ese documento. Véanse
> [Verificación](#verificación-realizada-y-no-realizada) y [Limitaciones](#limitaciones).

## Puesta en marcha

Requisitos: Python 3.10 (solo biblioteca estándar), `ffmpeg` y `ffprobe` **8.0.1** (build con
`libx264`, `libx265`, `aac`, `ac3`, `mp2` y `mov_text`). No se instala nada y no se usa red.

```bash
# Generar todo (limpia la salida anterior y la reemplaza de forma segura) y autovalidar
python3 tools/fixtures/streams/generate.py

# Validar lo existente y demostrar determinismo byte a byte (no reescribe la salida)
python3 tools/fixtures/streams/generate.py --check

# Generar/validar en otro directorio
python3 tools/fixtures/streams/generate.py --out /tmp/streams-ag009
python3 tools/fixtures/streams/generate.py --out /tmp/streams-ag009 --check

# Servidor de loopback para reproducción manual y fallos inyectados (puerto 8765 por defecto)
python3 tools/fixtures/streams/serve.py
```

- Salida por defecto: `tools/fixtures/out/streams/` (ignorada por Git; nunca se versionan medios).
- El entrypoint común del proyecto, `tools/fixtures/generate.py`, invoca a este generador con
  `--out <out-root>/streams` (y `--check` para `verify`).
- El generador resuelve la salida por defecto y `scenarios.json` desde `__file__`: funciona desde cualquier
  directorio de trabajo. Un `--out` relativo se resuelve desde el directorio actual.
- No se arranca `serve.py` durante `generate.py` ni durante `--check`; la lógica de fallos se valida
  importando su planificador puro, sin abrir sockets.
- `generate.py` escribe primero en un directorio de staging, valida y solo entonces reemplaza la salida
  (se niega a sobrescribir rutas protegidas o directorios que no sean una salida de streams).

## Matriz de 26 escenarios

URL base de loopback: `http://127.0.0.1:8765/` (configurable con `serve.py --port`; las rutas de la tabla son
relativas a esa base salvo S20, que usa un dominio reservado). `Esperado` es el resultado **hipotético** para
el reproductor; `modo` es el `failure_mode` de la matriz.

| ID | Escenario | Familia | Vídeo | Audio | Subtítulos | Ruta | Esperado / modo |
|---|---|---|---|---|---|---|---|
| S01 | HLS live 1080p · H.264 + AAC estéreo | `hls-live` | H.264 High 1080p25 | AAC estéreo (spa) | — | `/hls/live-1080p-avc-aac/index.m3u8` | `playable` |
| S02 | HLS live 4K · HEVC + AC-3 5.1 | `hls-live` | HEVC Main 4K25 | AC-3 5.1 (spa) | — | `/hls/live-4k-hevc-ac3/index.m3u8` | `playable` |
| S03 | HLS VOD 1080p · H.264 + AAC estéreo + WebVTT | `hls-vod` | H.264 High 1080p25 | AAC estéreo (spa) | WebVTT in-band (spa) | `/hls/vod-1080p-avc-aac-subs/master.m3u8` | `playable` |
| S04 | HLS VOD fMP4 4K · HEVC + AAC 5.1 | `hls-vod` | HEVC Main 4K25 | AAC 5.1 (spa) | — | `/hls/vod-4k-hevc-aac51-fmp4/master.m3u8` | `playable` |
| S05 | HLS VOD ABR 1080p+720p · H.264 + AAC estéreo | `hls-vod` | H.264 High 1080p25 (+720p25) | AAC estéreo (spa) | — | `/hls/vod-abr-1080p-720p-avc-aac/master.m3u8` | `playable` |
| S06 | HLS VOD multiaudio 1080p · H.264 + AAC estéreo / AAC 5.1 | `hls-vod` | H.264 High 1080p25 | AAC estéreo (spa) + AAC 5.1 (eng) | — | `/hls/vod-1080p-multiaudio/master.m3u8` | `playable` |
| S07 | MPEG-TS progresivo 1080p · H.264 + MP2 estéreo | `mpegts-progressive` | H.264 High 1080p25 | MP2 estéreo (spa) | — | `/ts/progressive-1080p-avc-mp2.ts` | `playable` |
| S08 | MPEG-TS progresivo 1080p · HEVC + AAC 5.1 | `mpegts-progressive` | HEVC Main 1080p25 | AAC 5.1 (spa) | — | `/ts/progressive-1080p-hevc-aac51.ts` | `playable` |
| S09 | VOD MP4 1080p · H.264 + AAC estéreo + mov_text | `vod-mp4` | H.264 High 1080p25 | AAC estéreo (spa) | mov_text incrustado (spa) | `/vod/movie-1080p-avc-aac-movtext.mp4` | `playable` |
| S10 | VOD MP4 1080p · H.264 + AC-3 5.1 + sidecar SRT/WebVTT | `vod-mp4` | H.264 High 1080p25 | AC-3 5.1 (spa) | sidecar SRT + WebVTT (spa) | `/vod/movie-1080p-avc-ac3.mp4` | `playable` |
| S11 | VOD MP4 4K · HEVC + AAC 5.1 | `vod-mp4` | HEVC Main 4K25 | AAC 5.1 (spa) | — | `/vod/movie-4k-hevc-aac51.mp4` | `playable` |
| S12 | Catch-up HLS 1080p · H.264 + AAC estéreo + catálogo | `catch-up` | H.264 High 1080p25 | AAC estéreo (spa) | — | `/catchup/archive/prog-001/index.m3u8` | `playable` |
| S13 | HLS VOD 1080p50 · H.264 + AAC estéreo | `hls-vod` | H.264 High 1080p50 | AAC estéreo (spa) | — | `/hls/vod-1080p50-avc-aac/index.m3u8` | `playable` |
| S14 | VOD MP4 1080p · HEVC Main 10 + AAC estéreo + mov_text | `vod-mp4` | HEVC Main 10 (10 bits) 1080p25 | AAC estéreo (spa) | mov_text incrustado (spa) | `/vod/movie-1080p-hevc10-aac-movtext.mp4` | `playable` |
| S15 | Error HTTP 404 en la entrada | `fault-injection` | — | — | — | `/faults/not-found/index.m3u8` | `error` · `http-404` |
| S16 | Timeout/stall en el primer segmento | `fault-injection` | H.264 High 720p25 (nominal) | AAC estéreo (spa) | — | `/faults/stall/index.m3u8` | `error` · `timeout-stall` |
| S17 | Playlist HLS malformada | `fault-injection` | — | — | — | `/faults/malformed/index.m3u8` | `error` · `malformed-playlist` |
| S18 | Fallo transitorio 503×3 → 200 | `fault-injection` | H.264 High 720p25 | AAC estéreo (spa) | — | `/faults/flaky-503/index.m3u8` | `recovery` · `transient-503-then-200` |
| S19 | Caída a mitad de stream: segmento truncado una vez | `fault-injection` | H.264 High 720p25 | AAC estéreo (spa) | — | `/faults/drop-once/index.m3u8` | `recovery` · `midstream-drop-once-then-retry` |
| S20 | DNS inválido en dominio `.invalid` | `dns-invalid` | — | — | — | `http://iptv.invalid/live/index.m3u8` | `error` · `dns-invalid` |
| S21 | HLS VOD fMP4 1080p · H.264 + AAC estéreo + EXT-X-MAP | `hls-vod` | H.264 High 1080p25 | AAC estéreo (spa) | — | `/hls/vod-1080p-avc-aac-fmp4/master.m3u8` | `playable` |
| S22 | MPEG-TS progresivo 1080p · H.264 + AAC estéreo | `mpegts-progressive` | H.264 High 1080p25 | AAC estéreo (spa) | — | `/ts/progressive-1080p-avc-aac.ts` | `playable` |
| S23 | HLS live ABR 1080p+720p · H.264 + AAC estéreo (sin ENDLIST) | `hls-live` | H.264 High 1080p25 (+720p25) | AAC estéreo (spa) | — | `/hls/live-abr-1080p-720p-avc-aac/master.m3u8` | `playable` |
| S24 | HLS VOD 1080p · HEVC Main 8 bits + AAC 5.1 | `hls-vod` | HEVC Main 1080p25 | AAC 5.1 (spa) | — | `/hls/vod-1080p-hevc-aac51/index.m3u8` | `playable` |
| S25 | VOD MP4 faststart 1080p · H.264 + AAC 5.1 | `vod-mp4` | H.264 High 1080p25 | AAC 5.1 (spa) | — | `/vod/movie-1080p-avc-aac51.mp4` | `playable` |
| S26 | VOD MP4 faststart 720p · H.264 + AAC estéreo + mov_text | `vod-mp4` | H.264 High 720p25 | AAC estéreo (spa) | mov_text incrustado (spa) | `/vod/movie-720p-avc-aac-movtext.mp4` | `playable` |

**Conteos:** 26 escenarios = **20 `playable`** (S01–S14 + S21–S26) + **4 `error`** (S15, S16, S17, S20) +
**2 `recovery`** (S18, S19); en total 6 escenarios de error/recuperación. `scenarios.json` declara los
mismos conteos y el generador falla si dejan de cuadrar. La ampliación a 26 (6 jugables nuevos, S21–S26)
es la decisión **QA-02** de la ola 2; S15–S20 siguen aparte y no cuentan como éxitos (**QA-03**).

### Cobertura

- **Familias reproducibles:** HLS live (S01, S02, S23), HLS VOD (S03, S04, S05, S06, S13, S21, S24),
  MPEG-TS progresivo (S07, S08, S22), VOD MP4 faststart (S09, S10, S11, S14, S25, S26) y catch-up (S12).
- **Resoluciones y fps:** 1080p25 (mayoría; también S21, S22, S24 y S25), 1080p50 (S13), 720p25 (variante
  de S05, variante de S23, S26 y medios de S16/S18/S19), **4K UHD 3840×2160** en S02 (live), S04 (VOD
  fMP4) y S11 (VOD MP4); HEVC Main 10 de 10 bits en S14 y HEVC Main 8 bits 1080p en S24.
- **Contenedores/entrega:** HLS con segmentos MPEG-TS, HLS fMP4/CMAF con `#EXT-X-MAP` (S04 4K HEVC y
  S21 1080p H.264), másteres ABR con dos variantes VOD (S05) y live (S23), audio separado en HLS, MP4
  con `moov` antes de `mdat` (1080p y 720p), TS progresivo con `Accept-Ranges`.
- **Audio (4 configuraciones):** AAC-LC estéreo (S01, S03, S05, S06-es, S09, S12, S13, S14, S16, S18, S19,
  S21, S22, S23, S26), AAC-LC 5.1 (S04, S06-en, S08, S11, S24, S25), AC-3 5.1 (S02, S10), MP2 estéreo
  (S07). S06 prueba dos pistas alternativas (`spa` estéreo por defecto y `eng` 5.1) en rendiciones HLS
  separadas; para distinguirlas al cambiar de pista, `audio-es` usa un tono de 780 Hz y `audio-en` uno de
  880 Hz. **S21–S26 no usan AC-3 ni MP2:** solo H.264/HEVC Main 8 bits + AAC, pensados para ser
  decodificables en el emulador de la ola 2.
- **Subtítulos (3 formas):** WebVTT en HLS (S03, rendición `subs`), `mov_text` incrustado en MP4 (S09,
  S14, S26) y sidecars SRT + WebVTT junto al MP4 (S10). Todos con idioma `spa` y dos frases inventadas
  entre 0,5–3,5 s y 4,2–7,5 s.
- **Errores y recuperación:** 404 (S15), timeout/stall (S16), playlist malformada (S17), DNS `.invalid`
  (S20), fallo transitorio con recuperación (S18) y caída a mitad de stream con reintento (S19).
- **Cobertura nueva de la ola 2 (S21–S26):** fMP4 H.264 1080p (S21), TS progresivo H.264 + AAC (S22),
  HLS live ABR 1080p+720p (S23), HLS VOD HEVC Main 8 bits + AAC 5.1 (S24), MP4 faststart 1080p H.264 +
  AAC 5.1 (S25) y MP4 faststart 720p H.264 + AAC estéreo + `mov_text` (S26). `synthetic_source` usa
  hue/tone propios y distintos de S01–S14 (30/466, 50/606, 70/746, 90/840, 110/988, 130/1046).

### Escenarios de error y recuperación (detalle)

| ID | Modo | Inyección / artefacto | Conducta esperada (hipótesis de diseño; la evidencia de la ola 2 va en [docs/spikes/playback.md](../../../docs/spikes/playback.md)) |
|---|---|---|---|
| S15 | `http-404` | Cualquier ruta bajo `/faults/not-found/` recibe `404` `text/plain`; no existe archivo estático. | Error HTTP 404 inmediato; el reproductor no inicia reproducción. |
| S16 | `timeout-stall` | Playlist VOD 720p válida (2×4 s); cada `.ts` bajo `/faults/stall/` retrasa la respuesta **30 s** (configurable con `--stall-seconds`). | Con timeout de cliente < 30 s (p. ej. 5–10 s): timeout/stall y error o espera; con timeout > 30 s el segmento llega tras la espera. El retardo es local y determinista, no simula pérdida de paquetes. |
| S17 | `malformed-playlist` | `200` con texto que no es HLS: sin `#EXTM3U`, `#EXT-X-TARGETDURATION:banana`, `#EXTINF:not-a-number,`, URI inválida y `EXTINF` sin URI. `ffprobe` local lo rechaza. | Error de parseo; el reproductor no reproduce. El fallo está en el texto, no en la red. |
| S18 | `transient-503-then-200` | Las **3 primeras** peticiones `GET` a la playlist reciben `503` con `Retry-After: 1`; la 4.ª y siguientes reciben la playlist VOD 720p válida. Los segmentos siempre son `200`. `HEAD` no consume contador. | Si el reproductor reintenta la carga de la playlist con backoff, acaba reproduciendo; si agota sus reintentos antes de la 4.ª petición, muestra error. `--flaky-failures N` cambia el umbral. Contador por proceso: reiniciar o `POST /__admin/reset`. |
| S19 | `midstream-drop-once-then-retry` | Playlist VOD 720p de 4×2 s. El **primer** `GET` de `seg-002.ts` recibe `200` con `Content-Length` completo (330 504 bytes) pero solo 4 096 bytes de cuerpo y cierre de conexión; el reintento recibe el segmento completo. `seg-000`, `seg-001`, `seg-003` y la playlist se sirven normales. `HEAD` no consume la caída. | Si el reproductor reintenta el segmento fallido, continúa y termina el stream; si no reintenta, muestra error. `--drop-bytes N` cambia el corte. Contador por proceso: reiniciar o `POST /__admin/reset`. |
| S20 | `dns-invalid` | URL `http://iptv.invalid/live/index.m3u8`; sin servidor de loopback ni artefactos. `.invalid` está reservado por RFC 2606. | Error de resolución/conexión sin tráfico a ningún servicio real. No se ha hecho ninguna consulta DNS en la generación ni en la validación; debe confirmarse en el dispositivo/emulador. |

## `scenarios.json`: campos

[`scenarios.json`](scenarios.json) es la fuente de verdad de la matriz (se copia byte a byte a
`out/streams/scenarios.json`). Claves de cada escenario:

| Campo | Contenido |
|---|---|
| `id`, `slug`, `title` | `S01`…`S26` en orden estable, identificador kebab-case y título legible. |
| `family`, `category` | Familia técnica (`hls-live`, `hls-vod`, `mpegts-progressive`, `vod-mp4`, `catch-up`, `fault-injection`, `dns-invalid`) y categoría (`live`, `vod`, `progressive`, `catch-up`, `error`, `recovery`). |
| `protocol`, `container` | Protocolo de entrega (HLS, HTTP progresivo, HTTP/DNS…) y contenedor/empaquetado (MPEG-TS, fMP4, MP4 faststart, WebVTT, JSON…). |
| `expected`, `failure_mode`, `fault` | Resultado esperado (`playable`/`error`/`recovery`), modo de fallo/recuperación (`null` si es reproducible) y configuración que consume `serve.py`. |
| `url`, `path`, `auxiliary_urls` | URL de entrada, su pathname y URLs auxiliares (sidecars de S10; catálogo y segundo archivo de S12). Solo `http://127.0.0.1:8765/…` o dominios reservados `.invalid`/`.test`. |
| `duration_seconds`, `live` | Duración del medio principal (4–20 s; S23 12 s y S21/S22/S24–S26 8 s) y si la playlist es de directo (sin `#EXT-X-ENDLIST`). |
| `video` | `codec`, `label`, `profile`, `width`, `height`, `fps`, `pix_fmt`. `null` en S15/S17/S20. |
| `audio` | Lista de pistas: `codec`, `label`, `channels`, `channel_layout`, `sample_rate`, `language`, `role` (`main`/`alternate`), `default` y, en rendiciones HLS, `name`, `group`, `playlist`. |
| `subtitles` | Lista: `type` (`webvtt`/`mov_text`/`srt`), `delivery` (`in-band-hls`/`embedded`/`sidecar`), `language`, `label` y `group`/`playlist`/`segments` o `path`. |
| `variants` | Solo S05 (VOD) y S23 (live): variantes ABR con `id`, resolución, fps, códec y playlist. |
| `synthetic_source` | `pattern: "testsrc2"`, `hue_deg` y `tone_hz` usados para generar el clip (patrón y tono distinguibles por escenario). |
| `expected_behavior`, `notes` | Hipótesis de resultado y notas de diseño/limitaciones. |
| `artifacts` | Lista ordenada de artefactos relativos a la salida que pertenecen al escenario. El generador comprueba que el conjunto real coincide exactamente. |

Claves globales: `schema` (`tivirust.fixtures.streams.scenarios.v1`), `area: "streams"`, `seed: 20261224`,
`loopback`, `generator`, `server`, `policy`, `media`, `expected_counts` (`{scenarios: 26, playable: 20,
error: 4, recovery: 2}`) y `scenarios`.

**Política de URLs (aplicada por el generador):** solo se admite `http://127.0.0.1:8765/…` con ruta, sin
credenciales, query ni fragmento, o hosts con sufijo reservado `.invalid`/`.test` (sin puerto, sin
credenciales). Se rechazan dominios reales, `localhost`, otras IPs y otros esquemas. En la matriz actual el
único host reservado es `iptv.invalid` (S20). Los `.m3u8` generados usan **solo URIs relativas**; el catálogo
de catch-up usa `archive_url` relativas a él mismo. La búsqueda de URLs en texto generado no encuentra
ninguna distinta de las permitidas.

## Medios sintéticos y determinismo

- **Vídeo:** patrón generado al vuelo con `lavfi` (`testsrc2` + filtro `hue` con un giro distinto por
  escenario). No hay clips, imágenes, fuentes, iconos, música ni material de terceros.
- **Audio:** `sine` puro (tono por escenario; 780/880 Hz en las dos pistas de S06) remezclado al layout
  objetivo (estéreo o 5.1). Sin voces ni contenido real.
- **Subtítulos y catálogo:** texto inventado en español, generado por `generate.py`; el catálogo de catch-up
  es un esquema propio inventado (ver más abajo).
- **Semilla `20261224`:** identifica el dataset y se registra en `scenarios.json` y en el manifiesto. La
  generación **no usa aleatoriedad ni el reloj**: `testsrc2` y `sine` son deterministas y el único valor
  tipo fecha es la semilla. El catálogo de catch-up contiene fechas sintéticas fijas (2026-01-15/16) como
  datos de programa, no como marca de generación; los medios no llevan timestamps de generación.
- **Ajustes de determinismo y de política de URLs:** `-fflags +bitexact` (entrada y salida),
  `-flags:v/a +bitexact`, `-map_metadata -1`, `-movflags +faststart` en MP4, `-threads 4` fijado
  (x264/x265), `-bf 0`/`bframes=0`, keyframes forzados en cada frontera de segmento, `-muxdelay 0
  -muxpreload 0` para que los TS empiecen en PTS ≈ 0,02 s, `-bsf:v filter_units=remove_types=6` en H.264
  (retira todos los NAL SEI, incluido el banner de versión de libx264) y
  `-x265-params "log-level=error:bframes=0:info=0"` en HEVC (silencia el banner de libx265). Los MP4 no
  llevan `creation_time` y los artefactos no contienen rutas absolutas ni la ruta del worktree.
- **Determinismo comprobado:** dos generaciones completas (la de `generate.py` y la que hace `--check` en un
  directorio temporal) producen exactamente los mismos 91 archivos (90 artefactos + `manifest.json`) y el
  mismo `manifest.json` byte a byte; una generación completa con `--out-root` alternativo comparada con
  `diff -rq` tampoco muestra diferencias (ver [Verificación](#verificación-realizada-y-no-realizada)).
  El manifiesto incluye `sha256` y `bytes` de cada artefacto.
- **Límite de reproducibilidad:** los bytes dependen de la build de FFmpeg (8.0.1) y de libx264/libx265; el
  manifiesto registra `tool_versions`. Otra versión de FFmpeg o de los encoders puede cambiar los hashes
  aunque el contenido siga siendo equivalente. En el mismo host y versiones, la salida es byte a byte
  idéntica.
- **Cero URLs externas en texto y medios (sin excepciones):** los artefactos de texto solo contienen URIs
  relativas o las URLs permitidas de loopback/`.invalid`; de hecho, solo `scenarios.json` y
  `manifest.json` llevan URLs (`http://127.0.0.1:8765/…` e `http://iptv.invalid/…`), mientras que
  playlists, subtítulos y catálogo usan URIs relativas. En medios binarios no hay **ninguna** URL `http(s)`:
  el H.264 se filtra con `-bsf:v filter_units=remove_types=6`, que elimina todos los NAL SEI (donde libx264
  escribe su banner de versión con la URL de su proyecto), y x265 va con `info=0`. La validación escanea
  **todos** los binarios en busca de `http://`/`https://` y de marcadores de banner (`videolan`, `x265.org`,
  `x264 - core`), y falla ante cualquier coincidencia; no hay allowlist ni excepción. Tras el filtrado,
  `ffprobe` y la decodificación completa con `ffmpeg` siguen siendo correctos (ver
  [Verificación](#verificación-realizada-y-no-realizada)).

### Receta base (equivalente a la del generador)

```bash
# HLS VOD con segmentos MPEG-TS, 8 s, 2 segmentos, 1080p25 H.264 + AAC estéreo
ffmpeg -hide_banner -loglevel error -nostdin -y -fflags +bitexact \
  -f lavfi -i "testsrc2=size=1920x1080:rate=25:duration=8,hue=h=80" \
  -f lavfi -i "sine=frequency=520:sample_rate=48000:duration=8" \
  -map 0:v:0 -map 1:a:0 -t 8 \
  -c:v libx264 -preset veryfast -crf 30 -profile:v high -pix_fmt yuv420p \
    -g 50 -keyint_min 50 -sc_threshold 0 -threads 4 -bf 0 -flags:v +bitexact \
    -bsf:v filter_units=remove_types=6 \
  -force_key_frames "expr:gte(t,n_forced*4)" \
  -c:a aac -b:a 128k -ac 2 -ar 48000 -flags:a +bitexact -metadata:s:a:0 language=spa \
  -map_metadata -1 -fflags +bitexact \
  -f hls -hls_time 4 -hls_playlist_type vod \
  -hls_segment_filename "out/seg-%03d.ts" -muxdelay 0 -muxpreload 0 out/index.m3u8
```

Las diferencias por escenario están en `generate.py` (`build_dataset`): H.264 lleva siempre
`-bsf:v filter_units=remove_types=6`; 4K usa `libx265 -preset ultrafast -crf 34`; HEVC 1080p `-crf 30`;
S14 usa `-profile:v main10 -pix_fmt yuv420p10le`; 50 fps usa `-g 100`; MP4 usa `-movflags +faststart`
(y `-tag:v hvc1` en HEVC/HEVC Main 10); fMP4 usa `-hls_segment_type fmp4 -hls_fmp4_init_filename init.mp4`;
MP2 usa `-c:a mp2`; AC-3 usa `-c:a ac3 -b:a 384k -ac 6`; 5.1 usa `-ac 6`. En HEVC el banner del encoder se
evita con `info=0`; en H.264, con el filtro de unidades SEI.

**S21–S26 (ola 2):** S21 reutiliza `muxed_hls_fmp4` con una única variante H.264 y máster
`#EXT-X-VERSION:7` (como S04); S23 reutiliza el patrón ABR de dos variantes de S05 con
`normalize_hls_playlist(live=True)` (sin ENDLIST ni PLAYLIST-TYPE) y 3×4 s por variante; S24 usa
`muxed_hls_ts` directo, sin máster; S25/S26 usan `mp4_vod` (S26 con `subtitle_text`/`mov_text`); S22 usa
`progressive_ts` con H.264 + AAC. S21, S23, S25 y S26 llevan audio AAC en el mismo TS/MP4 (no hay
rendiciones de audio separadas).

### Comprobación manual con `ffprobe` y `ffmpeg`

```bash
OUT=tools/fixtures/out/streams

# MP4 4K: contenedor, duración, códecs, resolución, fps, audio 5.1
ffprobe -v error -show_entries \
  format=format_name,duration:stream=codec_type,codec_name,profile,width,height,r_frame_rate,channels,channel_layout \
  -of compact "$OUT/vod/movie-4k-hevc-aac51.mp4"

# HLS fMP4 4K a través del máster (muestra vídeo HEVC, audio AAC 5.1 y la duración)
ffprobe -v error -show_entries format=format_name,duration:stream=codec_type,codec_name,width,height,channels,channel_layout \
  -of compact "$OUT/hls/vod-4k-hevc-aac51-fmp4/master.m3u8"

# HLS con subtítulos WebVTT: la playlist de subtítulos se ve como flujo webvtt
ffprobe -v error -show_entries format=format_name,duration:stream=codec_type,codec_name \
  -of compact "$OUT/hls/vod-1080p-avc-aac-subs/subs/index.m3u8"

# Texto de subtítulos incrustado en MP4 (mov_text extraído como SRT)
ffmpeg -hide_banner -loglevel error -i "$OUT/vod/movie-1080p-avc-aac-movtext.mp4" -map 0:s:0 -f srt -

# La playlist malformada de S17 debe fallar (código de salida != 0)
ffprobe -v error "$OUT/faults/malformed/index.m3u8"; echo "exit=$?"

# Cero URLs http(s) y cero banner de encoder en medios binarios (debe imprimir 0)
find "$OUT" -type f \( -name '*.ts' -o -name '*.mp4' -o -name '*.m4s' \) -print0 \
  | xargs -0 grep -a -i -l -E 'https?://|videolan|x265\.org|x264 - core' | wc -l

# Decodificación H.264 y fMP4 con ffmpeg (sin errores)
ffmpeg -hide_banner -nostdin -v error -i "$OUT/vod/movie-1080p-avc-aac-movtext.mp4" -f null - && echo 'MP4 decodifica OK'
ffmpeg -hide_banner -nostdin -v error -i "$OUT/hls/vod-4k-hevc-aac51-fmp4/video/index.m3u8" -f null - && echo 'fMP4 decodifica OK'

# S21 (H.264 en fMP4) por el máster, y S23 (live ABR): 2 variantes, 3×4 s y sin ENDLIST
ffprobe -v error -show_entries stream=codec_name,profile,width,height,channels -of compact \
  "$OUT/hls/vod-1080p-avc-aac-fmp4/master.m3u8"
grep -c '^#EXT-X-STREAM-INF:' "$OUT/hls/live-abr-1080p-720p-avc-aac/master.m3u8"   # 2
grep -c '^#EXT-X-ENDLIST' "$OUT/hls/live-abr-1080p-720p-avc-aac/v1080/index.m3u8"  # 0

# Comprobar el faststart de un MP4: moov debe aparecer antes que mdat
python3 - "$OUT/vod/movie-4k-hevc-aac51.mp4" <<'PY'
import struct, sys
data = open(sys.argv[1], "rb").read()
offset, names = 0, []
while offset + 8 <= len(data):
    size, kind = struct.unpack(">I4s", data[offset:offset + 8])
    names.append(kind.decode("latin-1"))
    offset += size
print(names)  # ['ftyp', 'moov', 'free', 'mdat'] -> faststart
PY
```

## Catch-up sintético (inventado)

El catch-up **no** es un protocolo estándar ni reproduce la API de ningún proveedor: es un esquema propio
para poder probar la ruta de «archivo» sin datos reales. El escenario S12 ofrece:

- URL principal reproducible: `/catchup/archive/prog-001/index.m3u8` (HLS VOD 1080p25, H.264 + AAC estéreo,
  8 s, reproducible como cualquier VOD).
- Catálogo: `/catchup/catalog.json` (`schema: "tivirust.fixtures.catchup.v1"`, `synthetic: true`).
- Segundo archivo: `/catchup/archive/prog-002/index.m3u8` (mismo formato; hue 140 y 1397 Hz).

```json
{
  "schema": "tivirust.fixtures.catchup.v1",
  "synthetic": true,
  "channel": {"id": "sintetico-01", "name": "Canal sintético 01"},
  "window": {"start": "2026-01-15T18:00:00Z", "end": "2026-01-16T18:00:00Z", "duration_hours": 24},
  "programmes": [
    {
      "id": "prog-001", "title": "Programa sintético A",
      "start": "2026-01-15T20:00:00Z", "end": "2026-01-15T20:00:08Z",
      "duration_seconds": 8, "media_duration_seconds": 8,
      "archive_url": "archive/prog-001/index.m3u8"
    }
  ]
}
```

`archive_url` es relativa a la URL del catálogo (el cliente la resuelve; no hay URLs absolutas en el JSON).
Las fechas, títulos y la ventana son inventados y fijos; la duración real del clip (8 s) coincide con la
declarada. La lógica de catch-up de la app es futura: aquí solo se valida el catálogo, la coherencia de
fechas/duración y que los archivos referenciados existen y son HLS VOD válidos.

## Servidor de loopback (`serve.py`)

```bash
python3 tools/fixtures/streams/serve.py [--out DIR] [--port 8765] [--host 127.0.0.1]
    [--flaky-failures N] [--stall-seconds S] [--drop-bytes N] [--quiet]
```

- Escucha **solo** en `127.0.0.1` (cualquier otro `--host` se rechaza) y nunca abre conexiones salientes ni
  resuelve DNS. `--port` es configurable (por defecto 8765); si está ocupado, avisa y termina con código 2.
- `--out` sirve cualquier directorio (por defecto `tools/fixtures/out/streams`, resuelto desde `__file__`).
  Si no hay `manifest.json` (p. ej. un directorio de recetas largas) avisa pero sirve igualmente.
- Sirve los archivos estáticos con `Content-Type` adecuado, `Accept-Ranges: bytes`, `Range` de un solo tramo
  (`200`/`206`/`416`), `HEAD` y `Cache-Control: no-store`. No hay listado de directorios ni acceso fuera de
  `--out`: se rechazan `..` (también codificados), NUL, backslashes, rutas absolutas y enlaces que escapen.
- **No** se arranca durante `generate.py`/`--check`; para la sesión de AG-002 se lanza a mano.

### Acceso desde emulador o TV: `adb reverse`

`serve.py` escucha solo en el **loopback del host** (`127.0.0.1:8765`). En un emulador o en una TV,
`127.0.0.1:8765` es el propio dispositivo, no el host: sin un puente, las URLs de S01–S19 y S21–S26 no
llegan al servidor. Antes de reproducir, con el dispositivo/emulador conectado por `adb`:

```bash
adb reverse tcp:8765 tcp:8765    # loopback del dispositivo -> loopback del host
adb reverse --list               # debe aparecer tcp:8765 tcp:8765
```

El `adb reverse` se pierde al desconectar o reiniciar el dispositivo; repítelo. Si arrancas `serve.py --port
8766`, usa el mismo puerto en ambos lados del puente. `10.0.2.2` es una alternativa específica de algunos
emuladores que exigiría reescribir las URLs de la matriz; no está soportada por `scenarios.json` ni por
`serve.py`. En la ola 2 el puente se usa con el emulador Android D05 de `docs/testing.md` §5 (que **no es
una TV real**); el uso real y la evidencia de reproducción se registran en [docs/spikes/playback.md](../../../docs/spikes/playback.md), no
en este README.

### Rutas de control

| Ruta | Método | Efecto |
|---|---|---|
| `/__health` | GET/HEAD | JSON con `ok`, `area`, `seed`, `scenarios: 26`, `base_url`, overrides activos y endpoints. |
| `/__state` | GET/HEAD | Contadores en memoria de S18 (`flaky_503`) y S19 (`drop_once`), fallos restantes y parámetros. |
| `/__admin/reset` | POST | Reinicia los contadores de S18/S19 (no afecta a archivos). GET devuelve 405. |
| `/faults/not-found/*` | GET/HEAD | S15: `404` `text/plain` siempre. |
| `/faults/stall/index.m3u8` | GET/HEAD | S16: playlist VOD válida sin retardo. |
| `/faults/stall/*.ts` | GET/HEAD | S16: espera `--stall-seconds` (30 s por defecto) y sirve el segmento; si el cliente se va antes, se detecta y se libera el hilo. |
| `/faults/malformed/index.m3u8` | GET/HEAD | S17: `200` con la playlist malformada estática. |
| `/faults/flaky-503/index.m3u8` | GET/HEAD | S18: las `--flaky-failures` (3) primeras GET → `503` + `Retry-After: 1`; después `200` con la playlist. HEAD no consume contador. |
| `/faults/drop-once/seg-002.ts` | GET/HEAD | S19: primer GET → `200` con `Content-Length` real, solo `--drop-bytes` (4096) bytes y `Connection: close`; reintentos → archivo completo. HEAD no consume la caída. |
| resto | GET/HEAD | Archivos estáticos de la salida; si no existen, `404`. Otros métodos → `405`. |

Los contadores de S18/S19 son **por proceso**: reinicia con `POST /__admin/reset` o reiniciando el servidor.
Solo las peticiones `GET` a la ruta exacta de la playlist (S18) o al segmento objetivo (S19) avanzan el
contador; los segmentos de S18 y el resto de S19 no lo tocan. S20 (`iptv.invalid`) no pasa por el servidor.

### Ejemplos con `curl`

```bash
curl -i http://127.0.0.1:8765/hls/live-1080p-avc-aac/index.m3u8          # 200, sin ENDLIST
curl -s -o /tmp/movie.mp4 -w '%{http_code} %{size_download}\n' \
  http://127.0.0.1:8765/vod/movie-1080p-avc-aac-movtext.mp4              # 200
curl -s -D - -o /dev/null -H 'Range: bytes=0-1023' \
  http://127.0.0.1:8765/vod/movie-1080p-avc-aac-movtext.mp4              # 206 + Content-Range
curl -s -o /dev/null -w '%{http_code}\n' \
  http://127.0.0.1:8765/faults/not-found/index.m3u8                      # 404 (S15)

curl -s -X POST http://127.0.0.1:8765/__admin/reset                      # reinicia contadores
for i in 1 2 3 4; do
  curl -s -o /dev/null -w '%{http_code} ' http://127.0.0.1:8765/faults/flaky-503/index.m3u8
done; echo                                                               # 503 503 503 200 (S18)
curl -s -o /dev/null --max-time 2 http://127.0.0.1:8765/faults/stall/seg-000.ts
echo "curl exit=$?"                                                      # 28 (timeout; S16)

curl -s -X POST http://127.0.0.1:8765/__admin/reset                      # reinicia contadores
curl -s -o /tmp/seg.ts -w '%{http_code} %{size_download}\n' \
  http://127.0.0.1:8765/faults/drop-once/seg-002.ts                      # 200 4096 (curl sale con 18)
curl -s -o /tmp/seg.ts -w '%{http_code} %{size_download}\n' \
  http://127.0.0.1:8765/faults/drop-once/seg-002.ts                      # 200 330504 (completo)
```

## Recetas para la sesión de 1 h de AG-002

Los clips por defecto duran 8–20 s a propósito (generación y `--check` rápidos; salida ~85 MB). Para la
sesión de 1 h de AG-002 no hace falta cambiar el generador. Opciones, de menos a más coste:

1. **Repetir el clip corto en el reproductor** (recomendado para estabilidad de 1 h sin generar nada):
   repetir un VOD de 8 s ×450 o el live de 20 s ×180; los fallos de red se prueban con S15–S19 en pocos
   segundos. La estabilidad a 1 h se mide sobre el reproductor, no sobre el clip.
2. **Alargar un MP4/TS corto** con `-stream_loop` (sin recomprimir; conserva faststart):
   ```bash
   mkdir -p local/ag-009/long
   ffmpeg -hide_banner -loglevel error -nostdin -y -stream_loop -1 \
     -i tools/fixtures/out/streams/vod/movie-1080p-avc-aac-movtext.mp4 \
     -t 3600 -c copy -movflags +faststart local/ag-009/long/movie-1080p-loop-1h.mp4
   ```
   Probado a 30 s: `30,024 s`, átomos `ftyp → moov → free → mdat`, 7,37 MiB y sin URLs externas (el MP4
   de origen ya está filtrado). A 1 h ocupa ~0,9 GiB y tarda décimas de segundo. (Para un `.ts` progresivo,
   repetir en el reproductor o reencodear; no se recomienda `-stream_loop` con `-c copy` sobre TS por los
   saltos de PTS.)
3. **HLS live de 1 h** (playlist `EVENT` sin `#EXT-X-ENDLIST`, 4 s por segmento):
   ```bash
   mkdir -p local/ag-009/long/hls-live-1080p
   ffmpeg -hide_banner -loglevel error -nostdin -y -fflags +bitexact \
     -f lavfi -i "testsrc2=size=1920x1080:rate=25:duration=3600,hue=h=0" \
     -f lavfi -i "sine=frequency=440:sample_rate=48000:duration=3600" \
     -map 0:v:0 -map 1:a:0 -t 3600 \
     -c:v libx264 -preset veryfast -crf 34 -profile:v high -pix_fmt yuv420p \
       -g 50 -keyint_min 50 -sc_threshold 0 -threads 4 -bf 0 -flags:v +bitexact \
       -bsf:v filter_units=remove_types=6 \
     -force_key_frames "expr:gte(t,n_forced*4)" \
     -c:a aac -b:a 128k -ac 2 -ar 48000 -flags:a +bitexact -metadata:s:a:0 language=spa \
     -map_metadata -1 -fflags +bitexact \
     -f hls -hls_time 4 -hls_playlist_type event \
     -hls_segment_filename "local/ag-009/long/hls-live-1080p/seg-%03d.ts" \
     -muxdelay 0 -muxpreload 0 local/ag-009/long/hls-live-1080p/index.m3u8
   python3 - <<'PY'
   from pathlib import Path
   p = Path("local/ag-009/long/hls-live-1080p/index.m3u8")
   p.write_text(p.read_text(encoding="utf-8").replace("#EXT-X-ENDLIST\n", ""), encoding="utf-8")
   PY
   ```
   Medido a 30 s: 1,34 s, 8 segmentos, 5,59 MiB, 0 URLs/banners en los segmentos y decodificación OK del
   primer segmento → 1 h ≈ 160 s y ~670 MiB (estimación lineal; no se ejecutó 1 h). Es una ventana finita
   de 1 h sin `ENDLIST` y con `#EXT-X-PLAYLIST-TYPE:EVENT` (coherente con una playlist que aún crecería):
   el servidor no añade segmentos nuevos, así que sirve para medir reproducción sostenida, no el borde de
   un directo que avanza. El `-bsf:v filter_units=remove_types=6` mantiene la
   política de cero URLs externas también en el HLS largo.
4. **Servir el directorio largo** (ignorado; fuera del manifiesto) en otro puerto:
   ```bash
   python3 tools/fixtures/streams/serve.py --out local/ag-009/long --port 8766
   # URL: http://127.0.0.1:8766/hls-live-1080p/index.m3u8
   ```
   `serve.py` avisa de que no hay `manifest.json` y sirve el directorio tal cual. Los fallos inyectados
   siguen disponibles en 8766 para las rutas `/faults/...` si se copian los artefactos, pero para los
   escenarios de error conviene usar la salida normal en 8765.

No generes 1 h por defecto ni la guardes en `out/streams/`: `--check` exige que el directorio contenga
exactamente los 90 artefactos del manifiesto y fallaría con archivos extra.

## Inventario y manifiesto

Salida por defecto: `tools/fixtures/out/streams/` (ignorada por Git; **no** se versiona). Última generación
de referencia (ola 2, 2026-12-25, con el filtrado SEI de H.264): **90 artefactos**, **84 724 026 bytes**
(80,8 MiB) + `manifest.json` (16 130 bytes) = 91 archivos, 84 740 156 bytes. Tiempo medido en el host de
referencia (macOS arm64, ffmpeg 8.0.1): 35,3 s `generate` y 30,5 s `--check` en solitario (incluye 46
llamadas `ffprobe` y 66 decodificaciones `ffmpeg`); `generate.py all` completo ~101 s y `verify` ~82 s
para las tres áreas.

| Grupo | Archivos | Bytes | Contenido |
|---|---:|---:|---|
| `hls/` | 59 | 48 256 743 | S01–S06, S13, S21, S23, S24: playlists, segmentos TS/fMP4, init, WebVTT |
| `vod/` | 8 | 18 713 690 | S09–S11, S14, S25, S26: MP4 faststart y sidecars SRT/WebVTT de S10 |
| `ts/` | 3 | 9 472 944 | S07, S08 y S22: MPEG-TS progresivo |
| `catchup/` | 7 | 4 336 812 | S12: catálogo JSON y dos archivos HLS |
| `faults/` | 12 | 3 889 851 | S16–S19: playlists y segmentos para la inyección de fallos |
| raíz | 1 | 53 986 | `scenarios.json` (copia byte a byte de la matriz versionada) |
| `manifest.json` | 1 | 16 130 | Manifiesto (no se incluye a sí mismo en `artifacts`) |

Artefactos más pesados: `vod/movie-4k-hevc-aac51.mp4` (7,1 MB), `ts/progressive-1080p-hevc-aac51.ts`
(4,3 MB) y los tres segmentos 4K de S02 (~3,8–4,1 MB cada uno). Entre los nuevos (S21–S26) destacan
los segmentos de S24 (~2,16–2,23 MB), el TS de S22 (2,19 MB), el MP4 de S25 (2,10 MB), el MP4 de S26
(1,16 MB), los segmentos 1080p de S23 (~1,14–1,17 MB) y los `.m4s` de S21 (~1,04 MB cada uno). El
resto son clips de 8–20 s; no hay binarios versionados. Estructura completa por escenario: campo `artifacts` de cada escenario en
`scenarios.json` y lista `artifacts` del manifiesto.

`manifest.json` (determinista, sin timestamp ni rutas absolutas; claves ordenadas):

```json
{
  "schema": "tivirust.fixtures.streams.manifest.v1",
  "area": "streams",
  "seed": 20261224,
  "generator": "tools/fixtures/streams/generate.py",
  "server": "tools/fixtures/streams/serve.py",
  "loopback": {"host": "127.0.0.1", "port": 8765, "base_url": "http://127.0.0.1:8765/"},
  "tool_versions": {"ffmpeg": "8.0.1", "ffprobe": "8.0.1"},
  "counts": {"scenarios": 26, "playable": 20, "error": 4, "recovery": 2},
  "totals": {"artifacts": 90, "bytes": 84724026},
  "artifacts": [
    {"path": "catchup/archive/prog-001/index.m3u8", "bytes": 171, "sha256": "…"}
  ]
}
```

`artifacts` está ordenado por `path`, cada entrada tiene `path` relativo, `bytes` y `sha256`; no incluye
`manifest.json` ni rutas absolutas. El manifiesto se genera tras construir y antes de validar; `--check`
compara también el propio `manifest.json` byte a byte.

## Verificación realizada y no realizada

**Verificado en el host de la ola 2 (2026-12-25; macOS arm64, Python 3.10.2, ffmpeg/ffprobe 8.0.1;
comandos y salidas en `local/wave2-playback/notes-fixtures-ext/`, ignorado por Git):**

- Generación desde cero (`clean → all → verify`) y segunda pasada `--check` en solitario: 91 archivos
  idénticos byte a byte (90 artefactos + `manifest.json`), sin reescribir `out/streams`.
- Generación completa con `--out-root` alternativo (`local/wave2-playback/notes-fixtures-ext/out2`, ya
  borrado) y `diff -rq` contra `tools/fixtures/out`: sin diferencias (98 archivos de las tres áreas +
  agregado) y mismo `manifest_sha256` de streams y agregado.
- `scenarios.json`: exactamente 26 escenarios, IDs `S01`…`S26` únicos y ordenados, slugs únicos, conteos
  20/4/2, campos y tipos, coberturas obligatorias (familias, 1080p y 4K, HEVC, 50 fps, 4 configuraciones de
  audio, 3 formas de subtítulos, 6 modos de fallo/recuperación, un `.invalid`), cobertura específica de
  S21–S26 (fMP4 H.264, TS progresivo H.264+AAC, live ABR 1080p+720p, HEVC Main 8 bits 1080p, MP4 1080p
  H.264+AAC 5.1 y MP4 720p con `mov_text`), artefactos declarados únicos y ordenados, y política de URLs
  (loopback `127.0.0.1:8765` o `.invalid`/`.test`, sin credenciales, query ni fragmento). Toda URL de
  loopback apunta a un artefacto declarado (salvo el prefijo 404 de S15).
- `manifest.json`: esquema, área, semilla, versiones de herramientas, conteos, totales, orden, ausencia de
  autoinclusión, bytes y `sha256` de los 90 artefactos; el conjunto de archivos del directorio coincide
  exactamente con manifiesto + artefactos (sin extras, sin enlaces, sin `manifest.json` listado).
- `ffprobe` (46 llamadas en total, incluidas las de construcción de `CODECS`): contenedor, códec, perfil,
  resolución, fps, `pix_fmt`, canales, layout, `sample_rate` e idioma de cada medio reproducible y de los
  medios de S16/S18/S19; `start_time ≈ 0` en los TS progresivos S07/S08/S22; `hvc1` en HEVC MP4/fMP4;
  50 fps reales en S13; 4K 3840×2160 en S02/S04/S11; `Main 10` + `yuv420p10le` en S14.
- **Decodificación `ffmpeg`** (`validate_decoding`, 66 destinos con `-v error -f null -`): **66/66 OK** sin
  stderr — 45 `.ts` (todos los segmentos HLS TS, incluidos los de S01/S02/S23, audio solo de S06,
  S07/S08/S22 progresivos y medios de fallo), 6 `.mp4` VOD y 15 playlists HLS VOD (S03 vídeo, S04 y S21
  fMP4 con `init.mp4`+`.m4s`, S05 v1080/v720, S06 vídeo+audio-es+audio-en, S12 ambos archivos, S13, S16,
  S18, S19, S24). Los 6 másters (S03–S06, S21, S23) se validan estructuralmente con `validate_playlists`;
  sus variantes y medios son los que se decodifican. S01/S02/S23 no se pasan como playlist a `ffmpeg`
  porque, sin `ENDLIST`, su demuxer HLS espera segmentos nuevos (el servidor es estático); sus 14
  segmentos se decodifican individualmente. La rendición WebVTT de S03 se valida aparte. Esto cubre todos
  los H.264 (S01, S03, S05–S07, S09–S10, S12–S13, S16, S18, S19, S21–S23, S25–S26) y todos los HEVC
  (S02, S04, S08, S11, S14, S24).
- HLS: `#EXTM3U`, `TARGETDURATION ≥ max EXTINF`, sumas de `EXTINF` coherentes con la duración, URIs
  relativas existentes, VOD con `ENDLIST`, live sin `ENDLIST` ni `PLAYLIST-TYPE`, másters con `BANDWIDTH`,
  `RESOLUTION`, `FRAME-RATE`, `CODECS`, grupos `AUDIO`/`SUBTITLES` referenciados, `#EXT-X-MAP` + `init.mp4`
  y segmentos `.m4s` en S04 y S21, dos variantes con `BANDWIDTH` decreciente en S05 y S23, 3×4 s por
  variante y sin `ENDLIST`/`PLAYLIST-TYPE` en S23, dos rendiciones de audio y vídeo sin audio en S06.
- Subtítulos: WebVTT por segmentos con `X-TIMESTAMP-MAP` y cues locales en S03 (y `ffprobe` ve `webvtt` en
  la playlist y en cada `.vtt`); `mov_text` incrustado extraído con `ffmpeg` y comprobado (texto y timings)
  en S09/S14/S26; sidecars SRT y WebVTT de S10 comprobados con `ffprobe` (`subrip`/`webvtt`), texto y
  timings; S10 sin pista de subtítulos dentro del MP4.
- MP4: orden de átomos `ftyp → moov → … → mdat` (faststart) en S09/S10/S11/S14/S25/S26; sin `creation_time`.
- S17: `ffprobe` local devuelve código ≠ 0 y diagnóstico; el texto carece de `#EXTM3U`, tiene
  `TARGETDURATION:banana`, `EXTINF` no numérico y URI inválida.
- Catálogo de catch-up: esquema, `synthetic: true`, ventana, 2 programas, fechas UTC coherentes con
  `duration_seconds`, `archive_url` relativas existentes y HLS VOD válidos.
- **Cero URLs externas en bytes:** 57 binarios (45 `.ts`, 8 `.mp4` —6 VOD + 2 `init.mp4`— y 4 `.m4s`):
  **0 coincidencias** de `http://`, `https://`, `videolan`, `x265.org` o `x264 - core` (escaneo de bytes
  en la validación y `grep -a -r -i` manual). En texto solo `manifest.json` y `scenarios.json` contienen
  URLs (`http://127.0.0.1:8765/…`, `http://iptv.invalid/…`), todas permitidas; el resto de artefactos de
  texto usa URIs relativas o ningún enlace. Sin allowlist ni excepciones.
- Política de bytes: sin rutas absolutas de usuario, temporales ni `file://`, sin la ruta del worktree, sin
  `creation_time`, sin la marca de referencia en artefactos, sin banners de encoder en texto, sin patrones
  de credenciales en texto, y URLs de texto solo las permitidas.
- Planificador de fallos de `serve.py`, importado **sin arrancar el servidor**: 404 de S15; playlist sin
  retardo y `.ts` con 30 s de stall en S16; 200 estático de S17; 3×503 + `Retry-After` y 4.ª petición 200 en
  S18 (HEAD no consume, segmentos no consumen); truncado a 4096 bytes < tamaño del segmento y reintento
  completo en S19; rechazo de `..` y de rutas codificadas; S20 sin loopback.
- Servidor HTTP real (probado a mano con `curl` en la ola 2 sobre un puerto de loopback: `/__health` con
  `scenarios: 26`, estáticos nuevos de S21–S26, `Range`/206, y los fallos 404, 503×3→200, stall y truncado
  como en la ola 1). En la ola 1 se probaron además overrides, 405/400, `--quiet`, `--flaky-failures 1`,
  `--stall-seconds 1`, `--drop-bytes 1024`, rechazo de `--host 0.0.0.0` y de `--out` inexistente.
- Recetas de 30 s (no 1 h): `-stream_loop` genera un MP4 de 30,024 s con faststart y 7,37 MiB; el HLS live
  de 30 s (con `filter_units`) produce 8 segmentos, sin `ENDLIST`, 5,59 MiB, 0 URLs/banners, decodifica y
  se sirve con `serve.py --out` en 8766.

**No verificado en esta área (no hay que declararlo como hecho):**

- En este README no se verifica reproducción con Media3, tiempo hasta el primer frame, frames perdidos,
  memoria, CPU, cambio de pista de audio/subtítulos, seek ni estabilidad de 1 h. La evidencia de la ola 2
  con el harness Media3 en el emulador Android D05 (que **no es una TV real**) se registra en
  [docs/spikes/playback.md](../../../docs/spikes/playback.md); no se declara 18/20 estables 1 h sin ejecuciones identificadas allí.
- Decodificación en dispositivo de HEVC 4K, HEVC Main 10, AC-3 5.1, MP2, `mov_text` o WebVTT: `ffprobe` y
  `ffmpeg` en el host solo demuestran lo que contiene el archivo y que es decodificable en software; el
  soporte depende del TV/decoder (y del emulador de la ola 2, que no es una TV real).
- Comportamiento real de Media3 ante S15–S20 (reintentos, timeouts, backoff, recuperación): los resultados
  esperados son hipótesis de diseño; el servidor inyecta los fallos de forma determinista, pero que un
  reproductor concreto se recupere o falle según lo previsto debe medirse en el harness y registrarse en
  [docs/spikes/playback.md](../../../docs/spikes/playback.md).
- Alineación fina de `X-TIMESTAMP-MAP` y render de WebVTT en Media3; render de `mov_text`; carga de sidecars
  por la app; cambio entre las dos pistas de audio de S06.
- HLS live más allá de la ventana finita (S01, S02 y S23): el servidor es estático y no publica segmentos
  nuevos; el comportamiento de un reproductor al agotar la ventana es una hipótesis.
- Resolución DNS real de `iptv.invalid`: no se ha consultado DNS (ni en generación ni en validación) y no
  se ha probado en dispositivo; el fallo debe confirmarse allí, preferiblemente sin red o con NXDOMAIN.
- `serve.py` no es un servidor de producción: un solo hilo por petición, sin TLS, sin autenticación, solo
  loopback y con contadores en memoria.
- Que un reproductor use `Range` para seek en MP4/TS: el servidor lo soporta, el uso por Media3 no se ha
  medido aquí.

## Limitaciones

- **Clips cortos (8–20 s):** suficiente para formato y arranque; no para medir estabilidad de 1 h. Ver
  recetas arriba (repetir en reproductor, `-stream_loop`, HLS live de 1 h); no se genera 1 h por defecto.
- **HLS live finito y estático:** S01 (20 s, 5×4 s), S02 (12 s, 3×4 s) y las dos variantes de S23 (12 s,
  3×4 s cada una) no llevan `#EXT-X-ENDLIST`, pero el servidor devuelve siempre la misma ventana; no hay
  ventana deslizante ni actualizaciones. El escenario cubre la forma «live» de la playlist; para
  reproducción sostenida, receta de 1 h.
- **Catch-up inventado:** el esquema `tivirust.fixtures.catchup.v1` es propio y no representa la API de
  ningún proveedor; la matriz no modela atributos M3U de catch-up ni la lógica de la app.
- **Resultados esperados = hipótesis:** `expected`, `expected_behavior`, los modos de fallo y el umbral de
  S18 (3 fallos) están pensados para Media3 y no se miden en esta área; los resultados observados de la
  ola 2 se registran, si existen, en [docs/spikes/playback.md](../../../docs/spikes/playback.md). El enrutado de fallos sí está probado.
- **Dependencia de decodificadores:** HEVC 4K, HEVC Main 10, AC-3 5.1 y MP2 pueden no estar soportados en un
  dispositivo concreto; S14 (10 bits) y S02/S11 (4K) son los más exigentes. S07 (MP2) y S10 (AC-3)
  dependen del decodificador de audio; S14/S09/S26 (mov_text) y S03 (WebVTT) del render de subtítulos.
  **S21–S26 evitan AC-3 y MP2:** usan H.264 o HEVC Main 8 bits y AAC (estéreo o 5.1), presentes en la
  lista de decodificadores del emulador de la ola 2 (D05); que reproduzcan con Media3 se registra en
  [docs/spikes/playback.md](../../../docs/spikes/playback.md). S24 (HEVC 8 bits), S23 (live ABR) y S21 (fMP4 H.264) son los casos nuevos
  más exigentes; HEVC va por software en el emulador.
- **S06 audio de 7,9 s:** las rendiciones de audio duran 7,92 s (dos segmentos) frente a 8,0 s del vídeo
  para evitar un segmento residual de 0,02 s; la diferencia es intencionada y debe tolerarse. El vídeo de
  S06 no lleva audio muxado.
- **Determinismo ligado a la build:** los hashes dependen de ffmpeg 8.0.1 y de libx264/libx265 (y del
  filtrado `filter_units`); no se puede prometer el mismo hash con otra versión de FFmpeg. El catálogo
  catch-up usa fechas sintéticas fijas; no hay timestamps de generación.
- **Decodificación = software del host:** las 66 decodificaciones `ffmpeg` prueban que los archivos son
  decodificables y que el filtrado SEI no rompe HLS/MP4/fMP4, pero no sustituyen a Media3 ni al
  decodificador hardware de una TV.
- **`.invalid` no probado en vivo:** la política de URL se valida, pero la resolución DNS real no se ha
  ejecutado (ni debe ejecutarse en generación/validación).
- **S16, S18 y S19 usan clips 720p** (no 1080p) para que los fallos sean rápidos y ligeros; S16/S18/S19
  llevan H.264 + AAC estéreo y no son 4K. S26 es el único MP4 VOD a 720p; el resto de 720p son la variante
  ABR de S05, la variante de S23 y esos medios de fallo.

## Clean-room, datos y licencia

- Todo el contenido es sintético y generado localmente con `ffmpeg`/`lavfi`: patrones `testsrc2` + `hue`,
  tonos `sine` y textos inventados. No se copian ni incorporan clips, listas, EPG, fuentes, iconos, assets,
  textos ni marca de TiviMate ni de terceros; no se usa material de proveedores ni datos reales.
- Sin URLs reales ni externas: solo loopback y el dominio reservado `iptv.invalid` en escenarios; **cero
  URLs externas en texto y medios** (el banner SEI de libx264 se elimina con `filter_units=remove_types=6`
  y el de x265 con `info=0`). Sin credenciales, tokens ni datos personales. Las salidas generadas están
  ignoradas por Git y no se versionan binarios.
- Sin dependencias nuevas: Python 3.10 estándar + `ffmpeg`/`ffprobe` 8.0.1 ya instalados. Sin red.
- Licencia del proyecto: GPL-3.0-or-later. Este conjunto de fixtures forma parte del repositorio y se rige
  por ella; el método de referencia y clean-room está en [`docs/clean-room.md`](../../../docs/clean-room.md).
- Encaje en la documentación de pruebas: [`docs/testing.md`](../../../docs/testing.md) (sección 4.1) y
  [`docs/development.md`](../../../docs/development.md).

## Ficheros de esta área

| Fichero | Papel |
|---|---|
| [`generate.py`](generate.py) | Generador determinista, autovalidación y `--check` (sin red; no arranca el servidor). |
| [`serve.py`](serve.py) | Servidor de loopback y fallos inyectados S15–S19; planificador puro importable. |
| [`scenarios.json`](scenarios.json) | Matriz versionada de los 26 escenarios, campos y expectativas. |
| [`README.md`](README.md) | Este documento: matriz, diseño, comandos, recetas, verificación y límites. |
| `tools/fixtures/out/streams/` | Salida generada (ignorada): 90 artefactos + `manifest.json`; no se versiona. |
| `local/wave2-playback/notes-fixtures-ext/` | Evidencia local de la ola 2: comandos, salidas, hashes y límites (ignorada). |
