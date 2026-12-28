# Reproducción Media3 y cierre del hueco 18/20 (ola 2 · S7)

**Estado:** evidencia de la sesión S7 de la ola 2 · **Fecha:** 2026-12-25 · **Rama:** `feat/wave2-playback` · **Issues:** [#2](https://github.com/skttbv/TiviRust/issues/2) (AG-002), [#19](https://github.com/skttbv/TiviRust/issues/19) (AG-009) · **Decisión aplicada:** [QA-01…QA-03](../decisions/2026-12-25-wave-2.md)

> **TV real (2026-12-26, AG-011; sesión parcial).** Este documento conserva la evidencia de **emulador** de la ola 2 (D05, no TV real) y no se reescribe. La sesión AG-011 ejecutó el harness y la matriz en TV real: **D02 (NVIDIA Shield)** smoke **20/20 A/V** (17 `PLAYED_TO_END` + S01/S02/S23 `PLAYED_LIVE_WINDOW`), 0 drops, S15–S20 **6/6** aparte; **1 h: 0/20 válidos; 18/20 NO demostrado** (S01 live 14,6 s por borde live; S03 41m47s y S04 44,2 s inválidos por suspensión del host/Clamshell Sleep; S05 detenido por el owner; reintento de S01 con `EXT-X-START` aprobado pero no ejecutado; sin extensión, techo estático 17/20). **D01 (TCL, `armeabi-v7a`)** 13 `PLAYED_TO_END` A/V + S01 live, con S07 vídeo solo (MP2), S02/S23 sin primer frame (S23 2/2) y S05/S08/S26 `ENDED` sin `first_frame`. **El owner detuvo los soaks largos y pidió documentar HOLD/parcial; el gate NO se cierra; ADR-0002 sin cambio.** Evidencia, límites y recomendación HOLD: [tv-real-2026-12-26.md](tv-real-2026-12-26.md). Las secciones §8–§9 conservan la foto de emulador a 2026-12-25.

**Dispositivo de todas las ejecuciones:** emulador Android 15 (API 35) `google_apis`, `arm64-v8a`, perfil TV con D-pad, AVD `TiviRust_TV_35_B` (`emulator-5556`), 1920×1080, 320 dpi, 4 vCPU, ~2 GiB de RAM. **Es un emulador, no una TV real**; los resultados no miden overscan, legibilidad a distancia, mando físico, TalkBack ni la gama media real.

> **Resumen ejecutivo.**
> - **Matriz:** 26 escenarios = **20 jugables** (S01–S14 + S21–S26; se añaden S21–S26) + **4 de error** (S15–S17, S20) + **2 de recuperación** (S18, S19). Generación desde limpio, determinismo y conteos: verificados (`manifest_sha256` de streams `d7cd14ca…`). Criterio de `docs/roadmap.md` e issue #2 sin modificar (QA-01…QA-03).
> - **Smoke (26 escenarios, emulador `emulator-5556`, APK `af9f1981…`, `manifest_sha256` `d7cd14ca…`):** **16/20 jugables con reproducción completa vídeo+audio en smoke** (14 terminan en `ENDED` limpio; S01/S23 agotan su ventana live finita y no son candidatos a 1 h); **19/20 renderizan vídeo**; **3/20 son vídeo solo** (S02, S07, S10: el emulador no tiene decodificador AC-3 ni MP2); **1/20 falla sin vídeo** (S14: el emulador no tiene HEVC Main 10). **Errores/recuperación: 6/6 como se esperaba** (4 ERROR diagnosticados, 2 RECOVERY_OK con reintentos de Media3).
> - **Soak de 1 h:** **S21** (HLS VOD fMP4 1080p H.264/AAC, clip de 8 s en bucle) completó **3.600,107 s reales** de dispositivo (`summary.duration_ms`, de 09:23:01,815Z a 10:23:01,92Z; cierre del runner 10:23:03Z, wall 3601,8 s): 437 loops, 1 drop de ~90.003 frames (0,001 %), 0 `load_error`, 0 errores, PSS 68,1/75,1/72,5 MiB (mín/máx/final), CPU 199,18 s (5,47 % de 1 núcleo); detalle en §6. **M/20 1 h = 1/20 (solo S21)**; el resto de escenarios no tiene 1 h.
> - **Criterio 18/20:** **no se declara cumplido**. Criterio registrado como **«16/20 smoke (vídeo+audio; 14 `ENDED` + 2 ventana live finita)»** y **«1/20 1 h»**; el 18/20 exige 18 streams representativos aguantando una hora en ejecuciones identificadas y no se alcanza (ni en smoke A/V: 16/20; ni en 1 h: 1/20). No se extrapola de smoke a 1 h ni de emulador a TV real.

## 1. Encargo, decisiones y alcance

La ola 2 recibe del owner la decisión [QA-01…QA-03](../decisions/2026-12-25-wave-2.md): se mantiene el criterio «al menos 18 de 20 streams representativos abren y aguantan una hora»; la matriz de AG-009 se amplía con 6 escenarios reproducibles adicionales (S21–S26) para que el conjunto jugable sea de 20 (S01–S14 + S21–S26); S15–S20 siguen siendo 4 pruebas de error y 2 de recuperación (26 escenarios en total). El criterio 18/20 se mide **solo sobre los 20 jugables**; los fallos y recuperaciones se reportan aparte y no cuentan como éxitos; no se declara estabilidad de una hora sin ejecuciones identificadas.

Esta sesión hace tres cosas:

1. **Cierra el hueco de la matriz** en `tools/fixtures/streams/**` (escenarios S21–S26, generador, validador, servidor y documentación) y en [`docs/testing.md`](../testing.md), sin tocar `docs/roadmap.md` ni la issue #2.
2. **Construye un harness Media3 propio** en [`spikes/playback/`](../../spikes/playback/README.md): app Android de spike en Kotlin + AndroidX Media3/ExoPlayer que abre las URLs de los fixtures, muestra el vídeo, registra evidencia estructurada por escenario y permite smoke, errores/recuperación y soak con repetición.
3. **Mide de verdad** la matriz completa en un emulador Android 15 con servidor de loopback y `adb reverse`, distinguiendo limitaciones del emulador de fallos del reproductor, y lanza el soak de una hora que el tiempo permita completar.

**No** se modifica el criterio de la hoja de ruta ni de la issue; **no** se convierte el spike en app de producto ni se decide la shell de UI —[ADR-0002](../adr/0002-ui-shell-spike.md) ya eligió Compose for TV para Fase 1, con validación en TV real pendiente—. Este documento registra evidencia y límites; la conclusión de go/no-go corresponde al owner/Lead de integración.

**Referencia TiviMate y paridad:** no aplica. Es un spike de reproducción e infraestructura de pruebas con datos sintéticos; no se consultó TiviMate ni se incorpora expresión ajena (ni assets, ni código, ni textos, ni marca). El harness usa una UI mínima propia (fondo oscuro, `PlayerView` y overlay de estado) que no pretende paridad visual con ninguna app.

## 2. Cierre del hueco 18/20: matriz de 26 escenarios

La matriz versionada es [`tools/fixtures/streams/scenarios.json`](../../tools/fixtures/streams/scenarios.json). Queda así:

| Grupo | IDs | Nº | Criterio |
|---|---|---:|---|
| Jugables | `S01`–`S14` + `S21`–`S26` | 20 | Candidatos a «abre y aguanta 1 h»; el criterio 18/20 se mide solo aquí |
| Error | `S15`, `S16`, `S17`, `S20` | 4 | Deben fallar de forma diagnosticable; no cuentan como éxitos |
| Recuperación | `S18`, `S19` | 2 | Fallo transitorio/truncado; solo cuentan si el reproductor se recupera; no cuentan como éxitos del 18/20 |
| **Total** | `S01`–`S26` | **26** | `expected_counts: {scenarios: 26, playable: 20, error: 4, recovery: 2}` |

### 2.1 Escenarios añadidos S21–S26

Seis escenarios reproducibles nuevos, con clip sintético corto (8–12 s) como el resto, que cubren huecos de la matriz original y evitan a propósito AC-3/MP2 (audio que el emulador no decodifica) y HEVC Main 10/4K adicionales:

| ID | Escenario | Familia | Entrega | Vídeo | Audio | Subtítulos | Clip |
|---|---|---|---|---|---|---|---:|
| S21 | HLS VOD fMP4 (CMAF, `EXT-X-MAP`) 1080p25 · H.264 High + AAC estéreo | `hls-vod` | `/hls/vod-1080p-avc-aac-fmp4/master.m3u8` | H.264 High 1920×1080 25 | AAC-LC estéreo `spa` | — | 8 s (2×4 s fMP4) |
| S22 | MPEG-TS progresivo 1080p25 · H.264 High + AAC estéreo | `mpegts-progressive` | `/ts/progressive-1080p-avc-aac.ts` | H.264 High 1920×1080 25 | AAC-LC estéreo `spa` | — | 8 s |
| S23 | HLS live ABR máster 1080p+720p · H.264 High + AAC estéreo (ventana finita, sin `ENDLIST`) | `hls-live` | `/hls/live-abr-1080p-720p-avc-aac/master.m3u8` | H.264 High 1920×1080 25 + variante 1280×720 25 | AAC-LC estéreo `spa` | — | 12 s (3×4 s por variante) |
| S24 | HLS VOD 1080p25 · HEVC Main 8-bit + AAC 5.1 | `hls-vod` | `/hls/vod-1080p-hevc-aac51/index.m3u8` | HEVC Main 1920×1080 25 | AAC-LC 5.1 `spa` | — | 8 s (2×4 s TS) |
| S25 | VOD MP4 faststart 1080p25 · H.264 High + AAC 5.1 | `vod-mp4` | `/vod/movie-1080p-avc-aac51.mp4` | H.264 High 1920×1080 25 | AAC-LC 5.1 `spa` | — | 8 s |
| S26 | VOD MP4 faststart 720p25 · H.264 High + AAC estéreo + `mov_text` | `vod-mp4` | `/vod/movie-720p-avc-aac-movtext.mp4` | H.264 High 1280×720 25 | AAC-LC estéreo `spa` | `mov_text` incrustado `spa` | 8 s |

Por qué estos seis y no otros: S21 aporta fMP4/CMAF con H.264/AAC (la combinación fMP4 existente era 4K HEVC); S22 es el perfil más común de IPTV progresiva (H.264 + AAC en TS; S07 usaba MP2 y S08 HEVC + AAC 5.1); S23 añade un máster ABR **live** de dos variantes (S05 era VOD y S01 una sola variante); S24 cubre HEVC 8-bit 1080p en HLS con AAC 5.1 (S02/S04/S11 son 4K y S08 es TS progresivo); S25 añade AAC 5.1 a un MP4 H.264 (S10 usaba AC-3); S26 cubre VOD MP4 720p con `mov_text` (S09/S14 eran 1080p). Todos usan códecs que el emulador declara soportar (H.264/HEVC 8-bit/AAC; ver §4.2).

Los escenarios S01–S14 y S15–S20 conservan sus recetas, URLs y bytes; el generador solo añade los seis nuevos y actualiza conteos/validaciones. El README del área ([`tools/fixtures/streams/README.md`](../../tools/fixtures/streams/README.md)) documenta la matriz completa, recetas, cobertura, verificación y límites.

### 2.2 Generación, verificación y determinismo

Comandos ejecutados en el worktree (host macOS arm64, Python 3.10.2, ffmpeg/ffprobe 8.0.1; sin red; salidas en `tools/fixtures/out/`, ignoradas por Git; crudos en `local/wave2-playback/notes-fixtures-ext/`):

```bash
python3 tools/fixtures/generate.py clean     # exit 0
python3 tools/fixtures/generate.py all       # exit 0 (~101 s; genera, autovalida y escribe out/manifest.json)
python3 tools/fixtures/generate.py verify    # exit 0 (~82 s; regenera en temporal y compara SHA-256; no reescribe out)
python3 tools/fixtures/streams/generate.py --check   # exit 0 (~30,5 s; en solitario)
python3 tools/fixtures/generate.py --out-root local/wave2-playback/notes-fixtures-ext/out2 all  # exit 0
diff -rq tools/fixtures/out local/wave2-playback/notes-fixtures-ext/out2   # sin diferencias (98 ficheros)
```

Resultados exactos de la ejecución de referencia:

- **26 escenarios** = **20 jugables** (S01–S14 + S21–S26) + **4 de error** (S15, S16, S17, S20) + **2 de recuperación** (S18, S19). `out/streams/scenarios.json` es copia byte a byte de la matriz versionada.
- **Streams:** 90 artefactos, **84.724.026 B**; 91 archivos con `manifest.json` (16.130 B) = 84.740.156 B; 26 playlists HLS válidas (más la `.m3u8` malformada de S17: 27 ficheros `.m3u8` en total); 46 llamadas `ffprobe`; 66 decodificaciones `ffmpeg -f null` (45 `.ts`, 6 `.mp4` VOD y 15 playlists HLS VOD; los `init.mp4` fMP4 se decodifican a través de su playlist). Salida completa de `out/`: 98 ficheros, 86.324.355 B.
- **Hashes SHA-256:** `tools/fixtures/out/streams/manifest.json` = `d7cd14cadcb837a31b260068e71ef48639e669df168855009e5825f38ae24b82`; `tools/fixtures/out/manifest.json` (agregado) = `35537a76327c837d22ebf4ce9a08528f2b15ff51b1046a3a9b71c4a4166e6d78`; guide `4c6fbcf26c8f2a8a4189c3d1166b84d568975016c7c84262228315c51aa06716` y sources `d9e509e91a427514e3886cf3b8571b0ead704d8578da51bb33549780e25f8d66` (sin cambios).
- **Determinismo:** `verify` regeneró los 91 archivos de streams en un directorio temporal y los comparó por SHA-256: idénticos, sin reescribir `tools/fixtures/out`; una generación completa en `--out-root` alternativo produjo 98 ficheros idénticos y los mismos hashes de streams y agregado (`diff -rq` vacío). Depende de ffmpeg/ffprobe 8.0.1 y de libx264/libx265/zlib, como ya documentaba el README.
- **S01–S20 sin cambios de receta/hash:** comparados contra el manifiesto de línea base previo, 69 de los 70 artefactos existentes son idénticos byte a byte; el único distinto es `scenarios.json` (la matriz). S21–S26 añaden 20 artefactos nuevos (17.384.518 B).
- **Validaciones del generador:** esquema/campos, IDs ordenados y únicos S01…S26, URLs loopback/`.invalid`, artefactos declarados y existentes, `ffprobe` de códecs/resolución/fps/audio/subtítulos, faststart en los MP4, `EXT-X-MAP` y `.m4s` en fMP4 (S04/S21), máster ABR live con 2 variantes y sin `ENDLIST`/`PLAYLIST-TYPE` (S23), WebVTT/mov_text/sidecars, catálogo catch-up y planificador de fallos S15–S19 sin abrir sockets. Cero URLs externas en 57 binarios (45 `.ts`, 8 `.mp4` —6 VOD + 2 `init.mp4`—, 4 `.m4s`); en texto solo `manifest.json`/`scenarios.json` con URLs permitidas.
- **Servidor de loopback:** probado con `curl` en loopback: `/__health` con `scenarios: 26`, estáticos nuevos 200 y content-types, `Range`/206 en S25, S15 404, S18 503×3→200, S16 stall y S19 truncado (4096 B y reintento completo con el sha256 del artefacto). `serve.py` sigue sirviendo los fallos S15–S19 sin cambios funcionales.

### 2.3 Compatibilidad con el parser M3U actual

- `cargo test -p tivirust-m3u` (Rust 1.98.1) → **40 tests + 2 doctests OK** (sin tocar la crate ni `Cargo.lock`).
- `python3 tools/fixtures/sources/verify_with_parser.py` → **13/13 M3U válidos (35 canales)** y **21/21 inválidos** coinciden con `expected.json` contra `tivirust_m3u::parse` (rustc 1.98.1; harness temporal; repositorio sin cambios).
- La ampliación es solo de fixtures de streams; no se ha modificado el parser ni su contrato. Las limitaciones conocidas del parser actual (catch-up, pistas, VOD/series, hosts) siguen documentadas en `docs/testing.md` y `tools/fixtures/sources/README.md`.

## 3. Harness Media3 (`spikes/playback/`)

El harness es un proyecto Gradle independiente en [`spikes/playback/`](../../spikes/playback/README.md) (no toca `apps/android-tv/` ni decide la shell de UI; no es app de producto). Kotlin + AndroidX Media3/ExoPlayer con `PlayerView`, tema oscuro propio, overlay de estado y subtítulos visibles. El contrato completo, ejemplos y licencias están en el [README del harness](../../spikes/playback/README.md).

- **Build:** Gradle **8.9** (lanzador de texto propio `gradlew`, sin `gradle-wrapper.jar` ni binarios versionados), Android Gradle Plugin **8.7.3**, Kotlin **2.0.21**, JDK **21** (solo build), `compileSdk`/`targetSdk` **35**, `minSdk` 29. Comando: `./gradlew :app:assembleDebug` (desde `spikes/playback/`). Todo el estado de Gradle/Kotlin/Android y las salidas viven en `local/wave2-playback/` (ignorado por Git).
- **APK de esta evidencia:** `local/wave2-playback/apk/tivirust-playback-spike-debug.apk`, **10.891.242 B**, SHA-256 **`af9f1981eab91f00e985ea964f714573c07e58a07e40009c659e3eef6866d16c`**, paquete `org.tivirust.spike.playback`, Activity `org.tivirust.spike.playback/.PlaybackActivity`, versión `0.1.0-spike` (versionCode 1). Instalado en `emulator-5556`; el `base.apk` instalado tiene el mismo SHA-256. No versionado.
- **Permisos y red:** solo `INTERNET`; se retira `ACCESS_NETWORK_STATE` que declara `media3-exoplayer`. `usesCleartextTraffic=true` para loopback. La app valida la URL antes de crear el reproductor: solo `127.0.0.1`, `localhost`, `::1`, `.invalid` o `.test`; descarta userinfo, query y fragmento; rechaza cualquier otro host con `URL_NOT_ALLOWED`. Sin telemetría, analytics, ads ni crash reporting; repositorios solo Google Maven, Maven Central y la distribución oficial de Gradle.
- **Dependencias (runtime, Apache-2.0 todas):** `androidx.media3:media3-{common,datasource,exoplayer,exoplayer-hls,ui}:1.6.1` y transitivas (`media3-database/container/decoder/extractor`, AndroidX annotation/collection/core/lifecycle/recyclerview/etc., Guava 33.3.1-android, Kotlin stdlib 2.0.21). **Build:** Gradle 8.9, AGP 8.7.3, Kotlin Gradle Plugin 2.0.21 (Apache-2.0), JDK 21 (GPL-2.0-with-Classpath-exception, solo build), transitivas de classpath en `local/wave2-playback/media3-notes/dependencies-{runtime,build}.txt`. No hay SDKs de analytics/ads/redes sociales.
- **Fuente y reproducción:** HLS con `HlsMediaSource.Factory(DefaultHttpDataSource.Factory())` + `DefaultLoadErrorHandlingPolicy` para URLs `.m3u8`; `DefaultMediaSourceFactory` para MP4/TS. **Sin parches de reintento ni timeouts:** timeouts de Media3 1.6.1 (connect/read 8 s) y política por defecto (`DefaultLoadErrorHandlingPolicy`, `DEFAULT_MIN_LOADABLE_RETRY_COUNT = 3`; 6 para media progresiva live; retraso `min((n-1)·1000, 5000)` ms). Cualquier reintento observado es de Media3.
- **Contrato de lanzamiento:** `adb -s emulator-5556 shell am start -W -n org.tivirust.spike.playback/.PlaybackActivity --es scenario S09 --es url <url> --es run_id <id> --el duration_ms <ms> --ez loop false`; opcionales `audio_lang`, `text_lang`, `text_enabled`, `heartbeat_ms`, `notes` y `subtitle_url` (sidecar para S10; extensión del harness). `loop=true` repite el clip con `seekTo(0)`+`play()` en `STATE_ENDED` hasta `duration_ms`; sin `loop`, un VOD termina en `ENDED` y un error de Media3/red/códec emite `error` + `summary` y cierra sin crashear (un intent nuevo cierra la ejecución anterior como `STOPPED`/`replaced`).
- **Evidencia JSONL (`tivirust.playback.evidence.v1`):** cada evento se escribe a la vez en logcat (tag `TiviRustPlayback`, prefijo `TIVIRUST_EVIDENCE `) y en `files/runs/<run_id>.jsonl` (recuperable con `run-as` en debug) + `<run_id>.summary.json`. Eventos: `run_start`, `prepare`, `state`, `tracks` (último evento = estado final; incluye `supported` por pista), `video_size`, `audio_input_format`, `video_input_format`, `first_frame` (`startup_ms` desde el arranque del run y `time_to_first_frame_ms` desde `prepare`), `dropped_frames` (total acumulado), `heartbeat` (posición, estado, loops, PSS/RSS/heap/nativo, `cpu_seconds`, pistas seleccionadas), `load_error` (no fatal: tipo, `http_status`, `retry_count` derivado de `onLoadStarted`, `uri` saneada), `loop_restart`, `ended`, `error` (`error_code`, `error_code_name`, categoría, `cause_chain`, `root_cause_class`) y `summary` (`result`, `end_reason`, duración real, `startup_ms`, `time_to_first_frame_ms`, `dropped_frames`, `loops`, `max_position_ms`, memoria min/max/final, `cpu_seconds`, `selected_tracks`, `retries`, `error`). Saneado: URLs solo loopback/`.invalid`/`.test`; MAC, rutas personales y pares `token=`/`password=`/`authorization:` redactados; `Bearer <token>` sin separador no se redacta como caso especial (límite documentado en el README §6; en la spike no hay credenciales ni tokens); sin serial, IMEI, MAC ni cuentas; `device` solo modelo/fabricante/versión/ABI/pantalla/flag de emulador.
- **Ficheros:** `PlaybackActivity.kt`, `EvidenceLogger.kt`, `ProcessMetrics.kt`, `RunConfig.kt`, `Sanitize.kt`, recursos mínimos, `gradlew`, `scripts/run_scenario.sh`, `scripts/run_matrix.py` y `README.md`.
- **Smoke del builder con el APK final (emulador, no TV real):** S09 `ENDED` 8,82 s (startup 616 / ttff 557 ms, 0 drops, `mov_text` `es` visible en captura), S03 `ENDED` 8,80 s (WebVTT `es` visible), S06 `ENDED` 8,64 s (audio `en` de 6 canales con `--audio-lang eng`), S01 live finito → `PlaylistStuckException` a los 14,1 s con `max_position_ms=19871` (ver §4.3), S15 404 (`ERROR_CODE_IO_BAD_HTTP_STATUS`, 4 `load_error`, 3 retries), S20 DNS `.invalid` (2001, 4 `load_error`, 3 retries), loop de S09 15 s (`TIMEOUT`, `loops=1`). `raw.jsonl` (logcat) y `app_files.jsonl` (`run-as`) coincidieron evento a evento en las 7 ejecuciones. Evidencia local en `local/wave2-playback/media3-notes/` (no versionada). El builder no ejecutó la matriz completa ni el soak; esa es la evidencia de §5–§6.
- **Límites del harness:** sin foreground service ni PiP; sin cambio de pista en caliente ni menú; sin recuperación propia tras error; sin DASH/DRM/descarga offline; `is_buffering` derivado de `playbackState`; sin contadores de underrun de audio; UI mínima de spike (sin launcher; se lanza con `am start`).

## 4. Entorno, dispositivo y método

### 4.1 Host, emulador y herramientas

| Elemento | Valor comprobado |
|---|---|
| Host de build/medición | macOS 27.2.1, arm64; no es dispositivo objetivo |
| JDK / build | OpenJDK 21.0.9 (JDK 21), Gradle 8.9, Android Gradle Plugin 8.7.3, Kotlin 2.0.21, Media3 1.6.1 |
| SDK Android | `ANDROID_HOME` con `platforms/android-35`, `build-tools/35.0.0`, `platform-tools` (adb), `emulator` |
| Python / ffmpeg | Python 3.10.2; ffmpeg/ffprobe 8.0.1 (host, solo generación/validación de fixtures) |
| Emulador | `emulator-5556`, AVD `TiviRust_TV_35_B`; Android 15 (API 35), build `google/sdk_gphone64_arm64/emu64a:15/AE3A.240806.043/12960925:userdebug/dev-keys`; `google_apis`, `arm64-v8a`; 1920×1080, 320 dpi; 4 vCPU, 2.022.068 kB RAM; `ro.build.characteristics=emulator`; `ro.kernel.qemu=1` |
| Red de la prueba | Loopback: `serve.py` en `127.0.0.1:8765` del host + `adb -s emulator-5556 reverse tcp:8765 tcp:8765`; S20 usa `http://iptv.invalid/...` (dominio reservado, sin servidor). Sin tráfico a servicios reales |
| APK | `local/wave2-playback/apk/tivirust-playback-spike-debug.apk` · 10.891.242 B · SHA-256 `af9f1981eab91f00e985ea964f714573c07e58a07e40009c659e3eef6866d16c` · `org.tivirust.spike.playback` v0.1.0-spike (1). Instalado en `emulator-5556`: `pm path` + SHA-256 del `base.apk` instalado = mismo hash |

El build descargó Gradle, el plugin de Android y las dependencias de Google Maven/Maven Central (permitido para dependencias de build; licencias en el README del harness). Las pruebas en sí no acceden a red externa: solo loopback y `.invalid`.

### 4.2 Decodificadores del emulador y expectativas

Inventario de `dumpsys media.player` (2026-12-25) y de los XML de códecs del sistema:

| Tipo | Decodificadores disponibles | Consecuencia para la matriz |
|---|---|---|
| Vídeo H.264 | `c2.goldfish.h264.decoder` (acelerado del emulador) y `c2.android.avc.decoder` (software) | S01, S03, S05, S06, S09, S12, S13, S16, S18, S19, S21, S22, S23, S25, S26 decodificables |
| Vídeo HEVC | `c2.android.hevc.decoder` **solo software**, perfiles Main/High 5.2 (8 bits), hasta 4096×4096; sin Main 10 | S02, S04, S08, S11, S24 (8 bits) van por software; S14 (Main 10) no tiene decodificador |
| Vídeo AV1/VP8/VP9 | decodificadores software del sistema | No usados por la matriz |
| Audio AAC | `c2.android.aac.decoder` (hasta 6 canales) | S01, S03–S06, S08, S09, S11–S14, S16, S18, S19, S21–S26 |
| Audio MP3/Opus/Vorbis/FLAC/raw | decodificadores del sistema | No usados por la matriz |
| Audio AC-3 / E-AC-3 / MP2 | **ausentes** (no hay `audio/ac3`; `audio/mpeg` solo tiene `c2.android.mp3.decoder`) | S02 y S10 usan AC-3 5.1; S07 usa MP2. Media3 marca la pista `supported:false` y no la selecciona; el vídeo sigue reproduciéndose sin audio. El fallo es limitación del emulador, no del fixture ni de Media3 |

Los códecs de vídeo/audio de los fixtures se validan en el host con `ffprobe`/`ffmpeg` (software); eso acredita el archivo, no el decodificador de un dispositivo. El emulador es de perfil TV con D-pad, pero usa una imagen de teléfono `google_apis`; no es Android TV ni TV real.

### 4.3 Protocolo de ejecución y clasificación

- **Ejecución:** `runner-metrics` ejecutó la matriz en serie con un único `emulator-5556`, servidor `serve.py --out tools/fixtures/out/streams --port 8765` como job gestionado, `adb reverse tcp:8765 tcp:8765`, pantalla despierta/desbloqueada y sin otra carga en el emulador. Antes de S18 y S19 se reinició el contador del servidor (`POST /__admin/reset`). Crudos, capturas y agregados en `local/wave2-playback/runs/` y `local/wave2-playback/runner/` (ignorados).
- **Topes de ejecución:** VOD jugables `duration_ms = max(20 s, clip + 15 s)` (terminan antes si `ENDED`); live S01/S02/S23 `clip + 10 s` (el harness cierra por tope si no hay `ENDED`); S15/S17/S20 30 s; S16 75 s (stall de 30 s del servidor + timeout/reintentos de Media3); S18/S19 60 s. `am start` recibe cada extra citado como un solo argumento (ver incidencia en §5.3).
- **Clasificación por escenario:**
  - `PLAYED_TO_END`: VOD/progresivo que emite `ended` y `summary` `ENDED` con `first_frame` y sin error.
  - `PLAYED_LIVE_WINDOW` (**S01, S23**): `first_frame` presente, `max_position_ms ≥ 80 %` de la ventana y error terminal `PlaylistStuckException`/`ERROR_CODE_IO_UNSPECIFIED`. Media3 agota la ventana finita del fixture live estático y, al no publicar el servidor segmentos nuevos, la playlist se atasca. Cuenta como «abre y reproduce la ventana» en smoke, **no** como `ENDED` limpio ni como candidato a 1 h con el fixture estático; no es un fallo del reproductor.
  - `PLAYED_VIDEO_ONLY` (**S02, S07, S10**): el vídeo renderiza y termina/agota ventana, pero la única pista de audio queda `supported:false`/`selected:false` (AC-3/MP2 ausentes en el emulador) → **no cuenta como OK pleno**; causa `emulator-audio-codec-missing`.
  - `ERROR`: error fatal de Media3/red/códec. En S15/S16/S17/S20 es el resultado esperado; S14 falla antes del primer frame por códec de vídeo ausente (`emulator-video-codec-missing`).
  - `RECOVERY_OK`: S18/S19 recuperan tras los fallos inyectados (primer frame y reproducción completa con reintentos de Media3).
  - `TIMEOUT` / `HARNESS_FAIL`: sin `summary`, sin primer frame o cierre anómalo.
- **Métricas:** `startup_ms` = inicio del run → primer frame; `time_to_first_frame_ms` = `prepare` → primer frame; `dropped_frames` = contador acumulado del renderer de vídeo; PSS/RSS en KiB de los heartbeats (PSS de `ActivityManager.getProcessMemoryInfo`, RSS de `/proc/self/status`); `cpu_seconds` = utime+stime del proceso; `cpu_pct` = `Δcpu_seconds / Δwall × 100` (porcentaje **de un núcleo**; con 4 vCPU, dividir entre 4 para el total del dispositivo). Los heartbeats son cada 5 s en smoke y cada 30 s en soak. Los valores de CPU son acumulados del proceso e incluyen decodificación, red, render y sondeo. La tabla de §6.1 muestra CPU desde el primer heartbeat (~1 s) hasta el final del summary, por lo que en clips de ~8 s es una medida de arranque+corto recorrido, no de régimen permanente.
- **S18/S19 y contadores:** el servidor inyecta 503×3→200 en S18 y trunca el primer GET de `seg-002.ts` (4096 B) en S19; los contadores son por proceso y se reiniciaron antes de cada prueba. Los `load_error` y `retries` del harness documentan los reintentos estándar de Media3.

## 5. Evidencia: matriz smoke (26 escenarios)

**Ejecución:** 2026-12-25, `emulator-5556` (Android 15/API 35, `google_apis`, `arm64-v8a`, 1920×1080, 320 dpi, 4 vCPU, ~2 GiB, perfil TV con D-pad; **emulador, no TV real**), APK `af9f1981…`, fixtures `manifest_sha256=d7cd14cadcb837a31b260068e71ef48639e669df168855009e5825f38ae24b82`. Runs en `local/wave2-playback/runs/smoke/<run_id>/` (`raw.jsonl`, `summary.json`, `logcat.txt`, `meta.json`, `screenshot*.png`); agregado `results.json`; resumen `summary.md`; incidencias `incidents.json`.

### 5.1 20 escenarios jugables

Leyenda: **A/V** = reproducción completa (vídeo renderizado + pista de audio soportada y seleccionada cuando el escenario lleva audio); **PSS máx** = máximo de PSS (MiB) en heartbeats/summary; **CPU** = CPU acumulada del proceso / % de un núcleo (media ΔCPU/Δwall; 100 % = 1 núcleo de 4); **Máx pos** = `max_position_ms` (s).

| ID | Escenario | `observed` | A/V | Apertura ms | ttFF ms | Drops | PSS máx MiB | CPU s / % 1 núcleo | Máx pos s | Nota / causa |
|---|---|---|---|---:|---:|---:|---:|---|---:|---|
| S01 | HLS live 1080p · H.264/AAC estéreo | `PLAYED_LIVE_WINDOW` | Vídeo+audio | 422 | 356 | 0 | 66.4 | 2.69 / 6.9 % | 19.85 | Ventana 19,85/20 s; error terminal `PlaylistStuckException`; **no apto 1 h** con fixture estático |
| S02 | HLS live 4K · HEVC/AC-3 5.1 | `PLAYED_VIDEO_ONLY` | **Solo vídeo** (AC-3 no soportado) | 732 | 651 | 3 | 70.8 | 3.63 / 11.1 % | 11.86 | Vídeo 4K HEVC software ventana 11,86/12 s (3 drops); audio AC-3 `supported:false`; error terminal `PlaylistStuckException`; no apto 1 h |
| S03 | HLS VOD 1080p · H.264/AAC + WebVTT | `PLAYED_TO_END` | Vídeo+audio | 468 | 391 | 0 | 66.5 | 2.37 / 7.6 % | 8.00 | WebVTT `es` seleccionado (visible en captura del builder) |
| S04 | HLS VOD fMP4 4K · HEVC/AAC 5.1 | `PLAYED_TO_END` | Vídeo+audio | 456 | 388 | 0 | 77.4 | 2.19 / 10.3 % | 8.03 | HEVC 4K fMP4 software; 0 drops; AAC 5.1. `video supported:false` en `tracks` es un quirk de Media3; renderizó 3840×2160 |
| S05 | HLS VOD ABR 1080p+720p · H.264/AAC | `PLAYED_TO_END` | Vídeo+audio | 572 | 498 | 0 | 65.2 | 2.46 / 8.0 % | 8.01 | ABR 1080p+720p; sin errores |
| S06 | HLS VOD multiaudio 1080p · H.264/AAC | `PLAYED_TO_END` | Vídeo+audio | 382 | 305 | 0 | 66.3 | 2.82 / 13.6 % | 8.00 | Matriz con `audio_lang=spa`: audio `es` estéreo seleccionado; el builder con `--audio-lang eng` seleccionó `en` 6 canales |
| S07 | MPEG-TS progresivo 1080p · H.264/MP2 | `PLAYED_VIDEO_ONLY` | **Solo vídeo** (MP2 no soportado) | 539 | 462 | 0 | 74.9 | 2.45 / 5.1 % | 9.92 | Vídeo ENDED 1080p (9,92 s de clip de 10 s); audio MP2 `supported:false` (no seleccionado); 0 drops |
| S08 | MPEG-TS progresivo 1080p · HEVC/AAC 5.1 | `PLAYED_TO_END` | Vídeo+audio | 765 | 686 | 0 | 76.9 | 2.72 / 9.4 % | 8.01 | HEVC 1080p software; 0 drops; audio AAC 5.1 |
| S09 | VOD MP4 1080p · H.264/AAC + mov_text | `PLAYED_TO_END` | Vídeo+audio | 514 | 487 | 0 | 54.3 | 2.59 / 7.1 % | 8.01 | `mov_text` `es` seleccionado y visible (captura); 0 drops |
| S10 | VOD MP4 1080p · H.264/AC-3 + sidecars | `PLAYED_VIDEO_ONLY` | **Solo vídeo** (AC-3 no soportado) | 331 | 242 | 0 | 65.5 | 1.80 / 5.4 % | 8.00 | Vídeo ENDED; audio AC-3 no soportado; WebVTT sidecar `es` cargado con `subtitle_url` y visible en captura |
| S11 | VOD MP4 4K · HEVC/AAC 5.1 | `PLAYED_TO_END` | Vídeo+audio | 576 | 495 | 0 | 76.9 | 2.62 / 10.8 % | 8.01 | HEVC 4K MP4 software; 0 drops; audio AAC 5.1 |
| S12 | Catch-up HLS 1080p · H.264/AAC | `PLAYED_TO_END` | Vídeo+audio | 525 | 439 | 4 | 71.7 | 3.89 / 26.1 % | 8.01 | 4 drops de ~220 frames; resto OK |
| S13 | HLS VOD 1080p50 · H.264/AAC | `PLAYED_TO_END` | Vídeo+audio | 554 | 462 | 0 | 69.4 | 4.09 / 22.4 % | 8.00 | 1080p50; 0 drops |
| S14 | VOD MP4 1080p · HEVC Main 10/AAC + mov_text | `ERROR` | **Sin vídeo** (Main 10 no soportado) | — | — | 0 | 62.5 | 2.79 / — | 0.00 | HEVC Main 10 `hvc1.2.4.L120.90` con `supported:false`; error 1004 antes de first frame (ver §7) |
| S21 | HLS VOD fMP4 1080p · H.264/AAC | `PLAYED_TO_END` | Vídeo+audio | 545 | 471 | 0 | 65.6 | 2.45 / 9.7 % | 8.03 | fMP4 H.264/AAC; 0 drops; 8,89 s reales |
| S22 | MPEG-TS progresivo 1080p · H.264/AAC | `PLAYED_TO_END` | Vídeo+audio | 636 | 557 | 0 | 74.4 | 2.80 / 9.3 % | 8.00 | TS progresivo H.264/AAC; 0 drops |
| S23 | HLS live ABR 1080p+720p · H.264/AAC | `PLAYED_LIVE_WINDOW` | Vídeo+audio | 527 | 446 | 0 | 69.3 | 3.63 / 10.6 % | 11.87 | ABR live: 1080p y 720p seleccionados; ventana 11,87/12 s; `PlaylistStuckException`; **no apto 1 h** |
| S24 | HLS VOD 1080p · HEVC Main 8 bits/AAC 5.1 | `PLAYED_TO_END` | Vídeo+audio | 380 | 307 | 0 | 71.3 | 2.80 / 10.3 % | 8.01 | HEVC 1080p software; 0 drops; AAC 5.1 |
| S25 | VOD MP4 1080p · H.264/AAC 5.1 | `PLAYED_TO_END` | Vídeo+audio | 697 | 633 | 0 | 72.0 | 2.35 / 7.5 % | 8.00 | MP4 1080p H.264/AAC 5.1; 0 drops |
| S26 | VOD MP4 720p · H.264/AAC + mov_text | `PLAYED_TO_END` | Vídeo+audio | 408 | 330 | 0 | 64.6 | 2.25 / 9.0 % | 8.00 | MP4 720p; `mov_text` `es` seleccionado; 0 drops |

**Recuento smoke de los 20 jugables:**

- **16/20 con reproducción completa vídeo+audio en smoke**: 14 terminan en `ENDED` limpio (S03, S04, S05, S06, S08, S09, S11, S12, S13, S21, S22, S24, S25, S26) y 2 agotan la ventana live finita (S01, S23; no son VOD `ENDED` limpio ni candidatos a 1 h). S04/S11 renderizan 4K pese al quirk `supported:false` del vídeo.
- **3/20 vídeo solo** por códec de audio ausente en el emulador (S02, S07, S10: AC-3/MP2) → **no cuentan como OK pleno**.
- **1/20 sin vídeo** por códec de vídeo ausente en el emulador (S14: HEVC Main 10).
- **19/20 renderizan vídeo** (abren y muestran imagen); **0/20 fallos atribuibles al reproductor o al harness**.
- **1 h:** ver §6. El criterio «18/20» **no se declara cumplido**.

**Capturas:** las capturas de pantalla son locales y no versionadas (`local/wave2-playback/runs/smoke/<run_id>/screenshot*.png` y `media3-notes/smoke/`); muestran el HUD de depuración del emulador en la esquina superior izquierda, ajeno al harness. No se publican en el repositorio.

**Ventana live finita (explícito):** S01 se detuvo a los 14,14 s con `max_position_ms=19848` (99,2 % de 20 s); S23 a los 16,14 s con `max_position_ms=11870` (98,9 % de 12 s); S02 (solo vídeo) a los 14,16 s con `max_position_ms=11862` (98,9 % de 12 s). En los tres, el error terminal es `ERROR_CODE_IO_UNSPECIFIED` (2000) con causa raíz `HlsPlaylistTracker$PlaylistStuckException`, porque el servidor es estático y no publica segmentos nuevos; no es un `TIMEOUT` del harness ni un fallo del reproductor. **S01/S23 no pueden aguantar 1 h con el fixture live finito actual**; para una hora real de directo haría falta una fuente live continua (receta 3 del README de streams) o repetir en el reproductor, y eso no se ha ejecutado aquí.

**Pistas y subtítulos observados:**

- S03: WebVTT `es` seleccionado (builder, `--text-lang spa`; captura con subtítulo `[S03]`).
- S06: la matriz pasó `audio_lang=spa` y seleccionó el audio `es` estéreo; el builder con `--audio-lang eng` seleccionó el audio `en` AAC 6 canales. El camino sin preferencia de audio no se ejercitó en S06.
- S09 y S26: `mov_text` `es` seleccionado; captura de S09 con subtítulo `[S09]`.
- S10: el MP4 no declara sidecar; el runner pasó `--es subtitle_url http://127.0.0.1:8765/vod/movie-1080p-avc-ac3.es.vtt` y el subtítulo WebVTT `es` se seleccionó y muestra en captura (`[S10]`). Sin esa extensión del harness, S10 no tendría pista de texto (limitación documentada: S10 no auto-descubre sidecars).
- S01/S02/S23: Media3 expone una pista CEA-608; el harness no la auto-selecciona (sonido/subtítulos del fixture no incluyen subtítulos en esos escenarios).
- S14: sin primer frame; no hay subtítulos ni audio reproducidos.

### 5.2 Errores y recuperación (S15–S20; aparte, no cuentan como éxitos del 18/20)

| ID | Modo | `observed` | Esperado OK | Duración real s | `load_error` (no cancelados / total) | Retries | Error terminal | Detalle |
|---|---|---|---:|---:|---:|---:|---|---|
| S15 | HTTP 404 | `ERROR` | sí | 3.12 | 4 / 4 | 3 | `ERROR_CODE_IO_BAD_HTTP_STATUS` (2004), HTTP 404 | 4 `load_error` HTTP 404 (retry_count 0–3) y error fatal; sin primer frame |
| S16 | stall 30 s | `ERROR` | sí | 35.13 | 4 / 4 | 3 | `ERROR_CODE_IO_NETWORK_CONNECTION_TIMEOUT` (2002) | Timeouts de lectura de 8 s a los 8,10/16,11/25,12/35,12 s (`SocketTimeoutException`); 4.º intento agota reintentos → error fatal a los 35,13 s; sin primer frame |
| S17 | playlist malformada | `ERROR` | sí | 0.30 | 0 / 1 | 0 | `ERROR_CODE_PARSING_MANIFEST_MALFORMED` (3002) | `ParserException: Input does not start with the #EXTM3U header`; error inmediato, sin reintentos |
| S18 | 503×3→200 | `RECOVERY_OK` | sí | 12.27 | 3 / 3 | 3 | — | 3 `load_error` HTTP 503 (`Retry-After: 1`; 0,19/0,20/1,15 s), 3 reintentos; primer frame a 3,60 s (`ttFF` 3,49 s); `ENDED` con `max_position=8,008 s`; 0 drops |
| S19 | truncado una vez | `RECOVERY_OK` | sí | 8.63 | 1 / 1 | 1 | — | `ProtocolException: unexpected end of stream` a 0,55 s en `seg-002.ts`; 1 reintento; primer frame 0,47 s; `ENDED` con `max_position=8,004 s`; 1 drop |
| S20 | DNS `.invalid` | `ERROR` | sí | 3.19 | 4 / 4 | 3 | `ERROR_CODE_IO_NETWORK_CONNECTION_FAILED` (2001) | 4 `load_error` `UnknownHostException`/`GaiException` (`EAI_NODATA`), 3 reintentos; sin primer frame; sin tráfico a servicios reales (`.invalid`, RFC 2606) |

**Resultado errores/recuperación: 6/6 como se esperaba** (4/4 errores diagnosticados y 2/2 recuperaciones con reintentos estándar de Media3). S18 y S19 confirman que la política por defecto de Media3 recupera tanto el 503 transitorio de playlist como el segmento truncado a mitad de stream; no se añadió lógica de reintento propia. S16 confirma que el stall de 30 s supera los timeouts/reintentos por defecto y acaba en error de timeout a los ~35 s.

### 5.3 Incidencia del harness/runner (transparencia)

- **Primer intento de S16 inválido** (`smoke-S16-20261225T091654Z`): el runner pasaba los extras de `am start` como argumentos de `adb shell` sin entrecomillar; el valor `notes` con espacios («smoke matrix S16») se partió en el shell del dispositivo, `am` recibió `notes=smoke` y descartó los extras posteriores (`--el duration_ms 75000`, `--ez text_enabled`, `--ez loop`). El harness usó su `duration_ms` por defecto (30000) y S16 terminó por tope a los 30,09 s con 3 timeouts, antes de que Media3 agotara los reintentos. **No cuenta**: se conserva en `local/wave2-playback/runs/smoke/_invalid-attempts/`, y el S16 válido es el rerun `smoke-S16-20261225T092215Z` con `requested_duration_ms=75000` (verificado en `run_start` y `summary`) y error de timeout a los 35,13 s. El resto de runs de la matriz usó `duration_ms=30000` por defecto en vez del tope previsto; no alteró sus resultados porque todos terminaron (o agotaron ventana) antes de 30 s y `loop=false`/`text_enabled=true` son los valores por defecto. El runner corrigió el paso de extras con `shlex.quote` por valor y `notes` sin espacios; se documenta en `runs/incidents.json`.

## 6. Soak de una hora

### 6.1 Soak S21 — HLS VOD fMP4 1080p H.264/AAC (8 s en bucle)

- **Run:** `soak-S21-20261225T092301Z` · inicio **2026-12-25T09:23:01Z** (10:23:01 CET; `started_at_epoch_ms` = 09:23:01,815Z) · fin del `summary` del dispositivo **10:23:01,92Z** · cierre del runner/host **10:23:03Z** (`wall` 3601,8 s; `host_elapsed_s` 3601,54 s; incluye recogida) · **duración real del dispositivo 3.600,107 s** (`summary.duration_ms=3600107`, estricto ≥ 3.600.000; `requested_duration_ms=3600000`) · `duration_ms=3600000`, `loop=true` · escenario **S21** (`/hls/vod-1080p-avc-fmp4/master.m3u8`): HLS VOD fMP4 1080p25 H.264 + AAC estéreo, clip de 8 s (8.000 ms) repetido con `seekTo(0)+play()` en cada `STATE_ENDED`. Configuración estándar de Media3 (sin parches de reintento ni timeouts); heartbeats cada 30 s.
- **Resultado:** **1 h real completada** (`completed_1h=true`; verificación estricta: `summary.duration_ms=3.600.107 ms ≥ 3.600.000`). `summary.result=TIMEOUT`, `end_reason=timeout` (fin normal al alcanzar el tope con `loop=true`, no error), `playback_ended=true`, `ended_naturally=false`, estado final `READY`/playing; **`loops=437`**; `max_position_ms=8037`; **`dropped_frames=1`** de ~90.003 frames nominales (0,001 %; 1 evento `dropped_frames`); **`load_error_count=0`**, `load_error_total=0`, `retries=0`, `errors=0`, sin `error` fatal. Primer frame inicial: `startup_ms=766` / `time_to_first_frame_ms=662`. Heartbeats: **120** (~1 s y luego cada 30 s; 121 muestras de memoria; `host_timeline.log` de 09:23:16Z a 10:22:57Z sin huecos > 30 s).
- **Recursos del proceso:** PSS `69.749 / 76.876 / 74.291 KiB` = **68,1 / 75,1 / 72,5 MiB** (mín/máx/final); RSS `157.736 / 173.736 / 170.452 KiB` = 154,0 / 169,7 / 166,5 MiB; heap Java 6,0–11,9 MB (final 7,2 MB); heap nativo 24,7–28,9 MB (final 28,4 MB); CPU acumulada **199,18 s** en ~3.600 s = **5,47 % de un núcleo** (1,37 % de los 4 vCPU), calculada entre el primer heartbeat (1,12 s) y el final. PSS sin crecimiento sostenido: máximo 75,1 MiB a mitad de hora y final 72,5 MiB (oscila con el bucle; sin tendencia creciente clara en 1 h).
- **Lectura:** un VOD de 8 s en bucle durante 1 h a 1080p H.264/AAC se sostuvo sin error fatal, con 1 drop de ~90.000 frames, 0 errores de carga y memoria/CPU estables. Es una medida de estabilidad del reproductor/proceso, **no** de un directo de 1 h ni de un clip de 1 h; S21 es el único escenario con 1 h real.
- **Criterio:** **M/20 1 h = 1/20 (solo S21)**. El criterio 18/20 (≥ 18 de 20 aguantando 1 h) **no se demuestra ni se declara**: 1/20 con 1 h y 16/20 en smoke A/V (14 `ENDED` + 2 ventana live finita). No se extrapola el resto.
- **Evidencia:** `local/wave2-playback/runs/soak/soak-S21-20261225T092301Z/` (`raw.jsonl` con 1.880 eventos y `summary` final, `summary.json`, `logcat.txt`, `host_timeline.log`, `status.json`, `result.json`, `screenshot.png`), `runs/soak/index.jsonl`, `results.json` (`soaks[0]` con `observed=SOAK_COMPLETED_1H`, `cause=ok`; `criteria.soak_completed_1h_distinct_scenarios=1`, `soak_completed_1h_label="1/20 1 h"`), `summary.md`. `status.json`/`soak/index.jsonl` están sincronizados (`observed=SOAK_COMPLETED_1H`, `cause=ok`; `summary_result=TIMEOUT` como fin normal al tope).

## 7. Fallos diagnosticados: emulador frente a reproductor

Los cuatro fallos observados en los 20 jugables se explican por **limitaciones del emulador**, no por fallos de Media3 ni del harness (0/20 `player-error`/`harness-error`):

| Escenario | Qué falla | Causa raíz observada | Clasificación | ¿Fallo del reproductor/harness? |
|---|---|---|---|---|
| S02 | Audio AC-3 5.1 no se reproduce; vídeo 4K HEVC sí (ventana 11,86/12 s, 3 drops) | Sin decodificador AC-3/E-AC-3 en el emulador (`dumpsys media.player` no lista `audio/ac3`; `tracks`: `audio/ac3` `supported:false`, `selected:false`) | `emulator-audio-codec-missing` (`PLAYED_VIDEO_ONLY`) | No. Pista no soportada por el dispositivo; Media3 omite el audio y reproduce el vídeo |
| S07 | Audio MP2 no se reproduce; vídeo 1080p H.264 sí (`ENDED` a 9,92 s, 0 drops) | Sin decodificador MP2 en el emulador (`audio/mpeg` solo `c2.android.mp3.decoder`; `tracks`: `audio/mpeg-L2` `supported:false`) | `emulator-audio-codec-missing` (`PLAYED_VIDEO_ONLY`) | No. Misma causa de dispositivo |
| S10 | Audio AC-3 5.1 no se reproduce; vídeo 1080p H.264 + sidecar WebVTT sí (`ENDED`, 0 drops) | Sin decodificador AC-3; `tracks`: `audio/ac3` `supported:false`; subtítulo `es` por `subtitle_url` | `emulator-audio-codec-missing` (`PLAYED_VIDEO_ONLY`) | No. Misma causa de dispositivo |
| S14 | Sin vídeo ni primer frame; error a los 1,39 s | HEVC Main 10 (10 bits, `hvc1.2.4.L120.90`) `supported:false`: el emulador solo declara `c2.android.hevc.decoder` Main/High 5.2 (8 bits), sin Main 10. Al no haber pista de vídeo soportada, Media3 intenta el decodificador y falla; el error observado es `ERROR_CODE_FAILED_RUNTIME_CHECK` (1004) con `IllegalStateException: setSurface() is valid only at Executing states; currently at Released state` (ruta de fallo de inicialización del codec; S09/S25/S26 con H.264 MP4 renderizan sin este error) | `emulator-video-codec-missing` (`ERROR`) | No. Códec de vídeo no soportado por el dispositivo; el harness no crashea y emite `error`+`summary` |

**Otros hallazgos de Media3 observados (no son fallos):**

- **`tracks.supported:false` con reproducción correcta en S04/S11:** en los dos fMP4/MP4 HEVC 4K el `tracks` final marca el vídeo `supported:false` (`hvc1.1.6.L150.B0` / `hvc1.1.6.L150.90`) aunque el primer frame se renderizó a 3840×2160, `ENDED` con 0 drops y audio AAC 5.1 seleccionado. Es una peculiaridad de la evaluación de capacidades de Media3 para ese codec string, no un fallo de reproducción. No se usa `supported` como único criterio de éxito.
- **HEVC software 8 bits a 4K:** S04 y S11 decodificaron 4K HEVC (software) con 0 drops en clips de 8 s y ~2,2–2,6 s de CPU (~10 % de un núcleo); S24 (HEVC 1080p) 0 drops; S08 0 drops. No se observó ahogo de CPU en estos clips cortos; no se extrapola a 1 h.
- **Drops aislados:** S12 (catch-up HLS H.264 1080p) 4 drops de ~220 frames (~1,8 %); S19 1 drop; S02 3 drops; resto 0. No hay contadores de underrun de audio.
- **Live finito:** S01/S02/S23 terminan con `PlaylistStuckException` al agotar la ventana estática (ver §5.1); es comportamiento esperado del fixture, no del reproductor.

## 8. Criterio 18/20: qué está verificado y qué no

**Decisión aplicada:** QA-01 mantiene «al menos 18 de 20 streams representativos abren y aguantan una hora»; QA-02 amplía la matriz a 20 jugables (S01–S14 + S21–S26); QA-03 mide el 18/20 solo sobre los 20 jugables, con S15–S20 aparte y sin declarar estabilidad de 1 h sin ejecuciones identificadas.

**Lo verificado en esta sesión (emulador `emulator-5556`, no TV real):**

- La matriz tiene 26 escenarios reproducibles y deterministas: 20 jugables + 4 error + 2 recuperación; hashes, conteos y parser M3U verificados (§2).
- Harness Media3 propio compilado e instalado; 26/26 escenarios ejecutados en smoke; 20 jugables: **16/20 reproducción completa vídeo+audio**, 3/20 vídeo solo, 1/20 sin vídeo; 0 fallos de reproductor/harness; 6/6 errores/recuperación como se esperaba (§5).
- Soak **S21**: **1 h real completada** — 3.600,107 s (`summary.duration_ms=3.600.107 ≥ 3.600.000`), 437 loops, 1 drop de ~90.003 frames (0,001 %), 0 `load_error`, 0 errores, PSS 68,1/75,1/72,5 MiB, CPU 199,18 s (5,47 % de un núcleo); ver §6. **M/20 1 h = 1/20 (solo S21)**; el resto de jugables no tiene ejecución de 1 h.

**Lo que no está verificado / criterio no cumplido:**

- **«18/20 aguantan 1 h» no está demostrado.** En smoke, el mejor recuento de reproducción completa vídeo+audio es 16/20 (14 `ENDED` + 2 ventana live finita agotada; 19/20 si solo se exige vídeo), por debajo de 18 en A/V; y en 1 h solo hay **1/20** escenario completado (S21; 1/20 = «1/20 1 h»). No se extrapola el smoke a una hora ni S21 al resto. **No se declara 18/20.**
- En el emulador, 4 de los 20 jugables no se reproducen completos por códecs ausentes (S02/S07/S10 audio AC-3/MP2; S14 HEVC Main 10). Son limitaciones del dispositivo/emulador, no del reproductor; en una TV real con esos decodificadores el resultado podría cambiar, pero **no se ha medido**.
- S01 y S23 son live finitos estáticos: agotan su ventana y no aguantan 1 h con el fixture actual; haría falta una fuente live continua (receta 3 del README de streams) o repetir en el reproductor, no ejecutado en 1 h.
- No hay TV real ni emulador Android TV (D01–D03): no se miden overscan, distancia, mando físico, TalkBack, gama media real ni decodificadores hardware de TV.
- La sesión no ha probado zapping, cambio de pista en caliente, PiP, DVR ni UI de producto; no es el alcance de este spike.

**Lectura para el owner/Lead de integración:** el hueco de la matriz queda cerrado (20 jugables definidos, generados y medidos en smoke); el criterio 18/20 de 1 h **queda pendiente** de ejecuciones de 1 h en un dispositivo con soporte de los códecs de la matriz (o de una decisión del owner sobre matriz/criterio, que esta sesión no toma). Recomendación: repetir este harness y matriz en D01/D02 cuando el owner confirme acceso, con ejecuciones de 1 h por escenario; para el emulador, usar la lectura «16/20 smoke» / «1/20 1 h» y no presentarla como el 18/20.

## 9. No verificado y riesgos

- **TV real (D01–D03):** no disponible/confirmada; ningún resultado de emulador cuenta como prueba de TV real. Decodificadores hardware, HEVC 4K, AC-3/MP2, Main 10, overscan, legibilidad, mando físico y gama media quedan sin medir en TV.
- **1 h:** solo S21 completó 1 h real (VOD fMP4 1080p H.264/AAC de 8 s en bucle); los otros 19 jugables no tienen ejecución de 1 h. S01/S23 no son candidatos con el fixture estático (ventana finita). No hay datos de deriva térmica, memoria a largo plazo ni estabilidad de red real; un único proceso/emulador.
- **Codecs:** el emulador no decodifica AC-3/E-AC-3 ni MP2 y no tiene HEVC Main 10; los resultados de S02/S07/S10/S14 son limitación del emulador. No se probó la extensión FFmpeg de Media3 (no adoptada; cualquier adopción exige revisión de licencia/patentes según GOV-04). No se probó audio passthrough.
- **Recuperación:** S18/S19 recuperan con la política por defecto de Media3 en un servidor local determinista; no simula pérdida de paquetes, red móvil/Wi-Fi real, DNS lento ni servidores con otros tiempos. S16 mide timeout de lectura de 8 s por defecto; un cliente con otro timeout podría comportarse distinto.
- **S10 y sidecars:** el harness carga el WebVTT con la extensión `subtitle_url`; no se ha probado la autodetección de sidecars de una app de producto (no existe app de producto).
- **Tracks:** preferencias fijadas al lanzar (sin cambio en caliente); S06 alternativo `en` y S03 WebVTT `es` verificados en los smokes del builder con el mismo APK; el resto de combinaciones de pista no se probaron una a una.
- **Medidas:** PSS/RSS/CPU son del proceso del harness con heartbeats (5 s smoke / 30 s soak); CPU es Δ del proceso entre heartbeats, no perfilado por hilo ni energía; `dropped_frames` es el contador del renderer de vídeo (no hay underrun de audio ni frames presentados por HDMI). El emulador comparte CPU del host; los valores no son comparables a una TV.
- **Determinismo de fixtures:** ligado a ffmpeg/ffprobe 8.0.1 y libx264/libx265/zlib; otra build puede cambiar hashes. No se versionan medios ni APK.
- **Runner:** el primer intento de S16 es inválido y no cuenta (§5.3); el resto de runs usó `duration_ms` por defecto 30000 (sin efecto en sus resultados, documentado). La matriz se ejecutó en serie con el emulador despierto y sin otra carga; el soak S21 se ejecutó en background sin otra carga en el emulador (duración real 3.600,107 s; 437 loops; 1 drop; 0 errores). No se lanzó un segundo soak.
- **Licencias/Compliance:** el harness añade dependencias Gradle de spike (Apache-2.0) que no están en `Cargo.lock`/SBOM Rust; `docs/compliance/` no se edita en esta sesión (ver sugerencias en el PR). Cualquier promoción al producto debe pasar por ese inventario.

## 10. Reproducción

```bash
# 1) Fixtures desde limpio y verificación (host; Python 3.10.2 + ffmpeg/ffprobe 8.0.1)
python3 tools/fixtures/generate.py clean
python3 tools/fixtures/generate.py all
python3 tools/fixtures/generate.py verify
# manifest_sha256 esperado de streams: d7cd14cadcb837a31b260068e71ef48639e669df168855009e5825f38ae24b82

# 2) Build del harness (JDK 21 + Android SDK 35; Gradle 8.9 se descarga/gestiona en local/)
cd spikes/playback
export JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-21.jdk/Contents/Home
export ANDROID_HOME="$HOME/Library/Android/sdk"
./gradlew :app:assembleDebug
# APK: local/wave2-playback/build/app/outputs/apk/debug/app-debug.apk
cp ../../local/wave2-playback/build/app/outputs/apk/debug/app-debug.apk \
   ../../local/wave2-playback/apk/tivirust-playback-spike-debug.apk
# SHA-256 esperado del APK entregado: af9f1981eab91f00e985ea964f714573c07e58a07e40009c659e3eef6866d16c
cd ../..

# 3) Emulador asignado, instalación, loopback y puente
adb -s emulator-5556 install -r local/wave2-playback/apk/tivirust-playback-spike-debug.apk
python3 tools/fixtures/streams/serve.py --out tools/fixtures/out/streams --port 8765 &
adb -s emulator-5556 reverse tcp:8765 tcp:8765
adb -s emulator-5556 reverse --list
adb -s emulator-5556 shell input keyevent KEYCODE_WAKEUP
adb -s emulator-5556 shell wm dismiss-keyguard

# 4) Un escenario (ejemplo S21)
adb -s emulator-5556 shell am start -W -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S21 \
  --es url http://127.0.0.1:8765/hls/vod-1080p-avc-aac-fmp4/master.m3u8 \
  --es run_id smoke-S21-manual \
  --el duration_ms 23000 --ez loop false
# evidencia: logcat tag TiviRustPlayback con prefijo TIVIRUST_EVIDENCE ; fichero interno vía run-as

# 5) Soak de 1 h (S21 en bucle; el primer heartbeat es a ~1 s y luego cada 30 s)
adb -s emulator-5556 shell am start -W -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S21 \
  --es url http://127.0.0.1:8765/hls/vod-1080p-avc-aac-fmp4/master.m3u8 \
  --es run_id soak-S21-manual \
  --el duration_ms 3600000 --ez loop true

# 6) Orquestación de la matriz/soak usada en esta sesión (local, ignorada; reproducible en el worktree)
#    local/wave2-playback/runner/  y  local/wave2-playback/runs/  (ver RUNBOOK local y runner/README.md)
```

- Guía del harness y contrato completo de extras/eventos: [`spikes/playback/README.md`](../../spikes/playback/README.md).
- Scripts de conveniencia versionados: [`spikes/playback/scripts/run_scenario.sh`](../../spikes/playback/scripts/run_scenario.sh) y [`spikes/playback/scripts/run_matrix.py`](../../spikes/playback/scripts/run_matrix.py).
- La orquestación completa de la sesión (`runner/`) y los crudos (`runs/`) están en `local/wave2-playback/` (ignorado por Git); incluyen `runs/results.json`, `runs/summary.md`, `runs/ENV.md`, `runs/smoke/`, `runs/soak/` y capturas. El `runner` no se versiona en esta rama; puede promoverse a `spikes/playback/scripts/` en una tarea de integración si el Lead lo considera útil.

## 11. Clean-room, datos, licencias y privacidad

- **Datos:** todos los medios, playlists, catálogo catch-up, subtítulos y logs son sintéticos y locales; hosts `.invalid`/`.test` o loopback `127.0.0.1:8765`. No se usaron listas, URLs, credenciales, contenido ni cuentas reales. Los logs del harness se sanean a URLs loopback/`.invalid`, sin seriales, MAC ni rutas personales.
- **Clean-room:** no se consultó ni incorporó material de TiviMate en esta sesión; no hay assets, fuentes, iconos, textos ni código de terceros en el harness salvo dependencias con licencia compatible. La UI del harness es mínima y propia; no declara paridad visual.
- **Licencias:** dependencias del harness (AndroidX Media3, AndroidX, Kotlin, AGP/Gradle) son Apache-2.0 (ver detalle, versiones y avisos en [`spikes/playback/README.md`](../../spikes/playback/README.md)); son dependencias de un spike de build, no se añaden a `Cargo.toml`/`Cargo.lock` ni al SBOM Rust, y no se versionan APKs ni binarios. Cualquier incorporación al producto requerirá actualizar `docs/compliance/` en su PR (ver sugerencias en el PR).
- **Privacidad:** sin telemetría, analytics, crash reporting ni publicidad; el harness solo abre las URLs recibidas por intent y escribe logs locales en el emulador y en `local/` (ignorado). Sin credenciales.
- **Salidas generadas:** `tools/fixtures/out/**` y `local/**` están ignorados por Git; no se versionan medios, APKs, `build/`, `.gradle/` ni capturas. Las capturas y logs crudos quedan en `local/wave2-playback/runs/` para el owner/revisión.

## 12. Handoff y siguientes pasos

- **Estado de la tarea:** matriz 26/20 jugables cerrada y verificada; harness Media3 en `spikes/playback/` compilado, instalado y probado; matriz smoke completa (26 runs + 1 intento inválido documentado) en emulador; **soak S21 1 h completado** (3.600,107 s reales; 437 loops; 1 drop; 0 errores; §6); `docs/testing.md` y READMEs de fixtures actualizados. **Criterio «18/20 aguantan 1 h»: NO demostrado / no declarado** (registrado como «16/20 smoke» y «1/20 1 h»).
- **Siguiente paso 1 (owner/Lead de integración):** revisar este documento y el PR; decidir si el 16/20 smoke en emulador + limitaciones de códec documentadas bastan para la recomendación de Media3 (los 20 jugables abren vídeo en 19/20; 16/20 con audio completo; 0 fallos de Media3/harness) o si se exige repetir en TV real.
- **Siguiente paso 2 (device QA):** cuando D01/D02 estén disponibles, ejecutar la misma matriz y el harness en TV real con AC-3/MP2/Main 10 si los soporta; para el 18/20 de 1 h hacen falta 18 ejecuciones de 1 h identificadas (o revisar el criterio con el owner, sin cambiarlo silenciosamente).
- **Siguiente paso 3 (live 1 h):** si se quiere cubrir S01/S23 a 1 h, generar una fuente live continua (receta 3 del README de streams) y medir; no se ha hecho aquí.
- **Siguiente paso 4 (producto/compliance):** al promover el harness a app de producto, actualizar `docs/compliance/dependency-inventory.md` con Media3/Kotlin/AGP/Gradle versionados (hoy solo documentados en `spikes/playback/README.md`), revisar `third-party-notices.md`/SBOM del APK y decidir sobre la extensión FFmpeg solo si los fallos de códec en TV real la justifican (GOV-04).
- **Sugerencias para `docs/agents/status.md`, `CHANGELOG.md`, `docs/agents/backlog.md` y errata de `docs/compliance/`:** incluidas en el PR (no se editan aquí por scope). Resumen: AG-009 ampliado a 26 escenarios (20 jugables + 6 aparte); AG-002 con harness Media3 y evidencia de emulador (smoke 16/20 A/V; soak S21 1 h completado = 1/20 1 h); 18/20 1 h no demostrado; pendiente TV real y errata de compliance al integrar.

## Anexo A — Evidencia local no versionada

| Ruta local (ignorada) | Contenido |
|---|---|
| `local/wave2-playback/runs/ENV.md`, `runs/env.json` | Entorno, APK/SHA-256, manifiestos, emulador, comandos, `adb reverse`. `env.json` y `results.json` incluyen `ro.serialno` del emulador (serial sintético); redactarlo antes de compartir el directorio: no forma parte de la evidencia JSONL del harness ni de los docs |
| `local/wave2-playback/runs/results.json`, `runs/summary.md`, `runs/incidents.json` | Matriz smoke + soaks, agregados, clasificación, incidencias |
| `local/wave2-playback/runs/smoke/<run_id>/` | `raw.jsonl`, `summary.json`, `logcat.txt`, `meta.json`, `screenshot*.png`, `serve_slice.log` de cada run |
| `local/wave2-playback/runs/smoke/_invalid-attempts/` | Primer intento S16 inválido (no contado) |
| `local/wave2-playback/runs/soak/<run_id>/` | Crudos, heartbeats, `host_timeline.log`, `status.json` del soak |
| `local/wave2-playback/runner/` | Orquestación Python 3 stdlib de la matriz y el soak |
| `local/wave2-playback/media3-notes/` | Smokes y capturas del builder con el APK final; dependencias resueltas; `ENTREGA.md` |
| `local/wave2-playback/notes-fixtures-ext/` | Salidas de generación/verificación/determinismo/parser y `SUMMARY.md` |
| `local/wave2-playback/apk/SHA256SUMS` | SHA-256 del APK entregado |
