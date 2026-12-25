# TiviRust · spike de reproducción Media3 (`spikes/playback`)

**Qué es.** Un *harness* Android propio (Kotlin + Media3/ExoPlayer) para comprobar reproducción real de
los fixtures sintéticos de AG-009 y reunir evidencia estructurada de AG-002: apertura, primer frame,
pistas de audio/subtítulos, frames perdidos, memoria, CPU, errores y reintentos. Es la app de spike de
la sesión S7 (ola 2) y vive fuera de `apps/android-tv/`.

**Qué NO es.**

- No es la app de producto ni un esqueleto de UI: no decide la shell (compete a
  [ADR-0002](../../docs/adr/0002-ui-shell-spike.md), que ya eligió Compose for TV para Fase 1 con
  validación en TV real pendiente), no tiene navegación, ajustes, listas, EPG ni persistencia de producto.
- No usa TiviMate: ni código, ni assets, ni textos, ni iconos, ni marca. No se consultó la app de
  referencia para esta spike. El tema oscuro, la paleta, el layout y los textos son propios.
- No lleva analytics, ads, crash reporting, telemetría ni SDKs de terceros. Solo `INTERNET` y solo
  URLs sintéticas recibidas por intent (loopback `127.0.0.1`/`localhost` y hosts `.invalid`/`.test`).
- No versiona binarios: ni `gradle-wrapper.jar`, ni APK, ni `.gradle/`, ni `build/`, ni `.kotlin/`.
  Las salidas viven en `local/wave2-playback/` (ignorado por Git).

**Estado verificado (2026-12-25).** Compilada con Gradle 8.9 + JDK 21 + Android SDK 35, instalada y
probada en **`emulator-5556`** (AVD Android 15/API 35, `google_apis`, arm64-v8a, 1920×1080, 320 dpi,
4 vCPU, ~2 GB RAM, perfil TV con D-pad). **Es un emulador, no una TV real**: no mide overscan,
legibilidad a distancia, mando físico, TalkBack ni la gama media real. La matriz completa de 26
escenarios y el soak de 1 h los ejecutó `runner-metrics` con su propia orquestación; esta spike deja
el APK, el contrato y un smoke propio (ver §8). Los resultados de la matriz completa, los soaks y las
limitaciones de códec observadas están en [docs/spikes/playback.md](../../docs/spikes/playback.md).

---

## 1. Requisitos

Probado en macOS arm64 con:

- **JDK 21** para el build (p. ej. `/Library/Java/JavaVirtualMachines/jdk-21.jdk/Contents/Home`; no se
  empaqueta en la app). `gradlew` lo usa si `JAVA_HOME` no está exportado.
- **Android SDK**: `platforms/android-35` y `build-tools/35.0.0` en
  `$HOME/Library/Android/sdk` (o `ANDROID_HOME`). `platform-tools` (`adb`, `run-as`) y un emulador
  Android 15/API 35 `arm64-v8a` o dispositivo compatible con `minSdk 29`.
- **Python 3.10+** para `tools/fixtures/streams/serve.py`, los scripts y `generate.py`. `ffmpeg`/
  `ffprobe` 8.0.1 solo hacen falta para generar fixtures (no para esta app).
- Red para el **build**: Google Maven (`dl.google.com`), Maven Central y
  `services.gradle.org` (distribución de Gradle). En runtime la app no necesita red externa.
- Fixtures ya generados: `tools/fixtures/out/streams/` (26 escenarios; ver
  [README de streams](../../tools/fixtures/streams/README.md)). El smoke de esta spike usó ese
  directorio con `manifest.json` SHA-256
  `d7cd14cadcb837a31b260068e71ef48639e669df168855009e5825f38ae24b82`.
- Emulador asignado de la sesión: **`emulator-5556`**. No tocar otros emuladores.

## 2. Build

```bash
cd spikes/playback

export JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-21.jdk/Contents/Home
export ANDROID_HOME="$HOME/Library/Android/sdk"

./gradlew :app:assembleDebug
```

- `./gradlew` es un **script de texto** (no se versiona `gradle-wrapper.jar`, por la regla de no
  binarios). Usa Gradle **8.9**:
  - si ya existe `local/wave2-playback/gradle-8.9/`, lo usa;
  - si no, reutiliza una distribución 8.9 ya extraída en
    `~/.gradle/wrapper/dists/gradle-8.9-bin/*/gradle-8.9` (la copia a `local/`);
  - si no, descarga `gradle-8.9-bin.zip` de `services.gradle.org` a
    `local/wave2-playback/downloads/`, verifica su SHA-256 oficial
    (`d725d707bfabd4dfdc958c624003b3c80accc03f7037b5122c4b1d0ef15cecab`, publicado en
    `gradle-8.9-bin.zip.sha256`) y lo extrae en `local/wave2-playback/gradle-8.9/`.
- Todo el estado pesado queda dentro de `local/wave2-playback/` (ignorado por Git):
  `GRADLE_USER_HOME=local/wave2-playback/gradle-home` (se exporta por defecto),
  `gradle-project-cache/`, `build/` (dirigido con `layout.buildDirectory`),
  `kotlin-project-cache/` (estado persistente de Kotlin) y `android-user-home/`
  (`ANDROID_USER_HOME`, donde se crea el `debug.keystore`). Si `GRADLE_USER_HOME` ya viene
  exportado se respeta. `gradlew` también exporta `ANDROID_USER_HOME` para no escribir en
  `~/.android` (en entornos con `~/.android` no escribible el build fallaría al firmar el debug).
- Salida del APK: `local/wave2-playback/build/app/outputs/apk/debug/app-debug.apk`. Copa entregada:
  `local/wave2-playback/apk/tivirust-playback-spike-debug.apk`.
- Limpiar salidas: `./gradlew clean` (borra `local/wave2-playback/build/`). El build no escribe
  `.gradle/`, `.kotlin/` ni `build/` en `spikes/playback/`.
- `gradlew` tiene bit ejecutable (`100755`); `scripts/run_scenario.sh` y
  `scripts/run_matrix.py` también.

### Versiones exactas y licencias

Versiones fijadas en `build.gradle.kts`, `app/build.gradle.kts` y `gradle.properties`. El árbol
resuelto de runtime y el classpath de build se guardan (no versionados) en
`local/wave2-playback/media3-notes/dependencies-runtime.txt` y `dependencies-build.txt`.

**Runtime (APK; `debugRuntimeClasspath` resuelto):**

| Componente | Versión | Licencia | Origen |
|---|---|---|---|
| `androidx.media3:media3-{common,datasource,exoplayer,exoplayer-hls,ui}` | 1.6.1 | Apache-2.0 | Google Maven |
| `androidx.media3:media3-{database,container,decoder,extractor}` (transitivas) | 1.6.1 | Apache-2.0 | Google Maven |
| `org.jetbrains.kotlin:kotlin-stdlib` | 2.0.21 | Apache-2.0 | Maven Central |
| `org.jetbrains:annotations` | 13.0 | Apache-2.0 | Maven Central |
| `androidx.annotation:annotation` / `annotation-jvm` / `annotation-experimental` | 1.6.0 / 1.6.0 / 1.3.1 | Apache-2.0 | Google Maven |
| `androidx.collection:collection` | 1.2.0 | Apache-2.0 | Google Maven |
| `androidx.core:core` / `core-ktx` | 1.8.0 / 1.5.0 | Apache-2.0 | Google Maven |
| `androidx.exifinterface:exifinterface` | 1.3.6 | Apache-2.0 | Google Maven |
| `androidx.lifecycle:lifecycle-{common,runtime}`, `androidx.arch.core:core-{common,runtime}` | 2.3.1 / 2.1.0 | Apache-2.0 | Google Maven |
| `androidx.versionedparcelable:versionedparcelable`, `androidx.concurrent:concurrent-futures` | 1.1.1 / 1.0.0 | Apache-2.0 | Google Maven |
| `androidx.recyclerview:recyclerview`, `androidx.customview:customview`, `customview-poolingcontainer` | 1.3.0 / 1.0.0 / 1.0.0 | Apache-2.0 | Google Maven |
| `com.google.guava:guava` / `failureaccess` / `listenablefuture` | 33.3.1-android / 1.0.2 / 9999.0-empty | Apache-2.0 | Maven Central |

**Build (herramientas; no se empaquetan en el APK):**

| Componente | Versión | Licencia | Origen |
|---|---|---|---|
| Gradle | 8.9 | Apache-2.0 | `services.gradle.org` (distribución oficial) |
| Android Gradle Plugin (`com.android.application`) | 8.7.3 | Apache-2.0 | Google Maven |
| Kotlin Gradle Plugin (`org.jetbrains.kotlin.android`) | 2.0.21 | Apache-2.0 | Maven Central |
| JDK (solo build) | OpenJDK 21 | GPL-2.0-with-Classpath-exception | instalación local |
| Transitivas del classpath de build (Android Tools, Kotlin, ASM, Guava, gRPC/Netty, Protobuf, etc.) | ver `dependencies-build.txt` | Apache-2.0; BSD-3-Clause (ASM, Protobuf); MIT (algunas utilidades); GPL-2.0-with-Classpath-exception (JDK) | Google Maven / Maven Central |

Todas son compatibles con GPL-3.0-or-later. No hay SDKs de analytics, ads, redes sociales,
crash reporting ni telemetría. `settings.gradle.kts` solo declara `google()` y `mavenCentral()`
(además de la descarga de Gradle desde `services.gradle.org`); no hay JitPack ni repositorios
arbitrarios.

**Permisos del APK:** solo `android.permission.INTERNET`. `media3-exoplayer` declara
`ACCESS_NETWORK_STATE` para su scheduler (no usado aquí); el manifiesto lo retira con
`tools:node="remove"`. Media3 tolera su ausencia (`NetworkTypeObserver` captura
`SecurityException` y devuelve `NETWORK_TYPE_UNKNOWN`). `android:usesCleartextTraffic="true"` es
necesario para el loopback HTTP; la app rechaza cualquier host que no sea loopback o
`.invalid`/`.test` antes de crear el reproductor.

**APK de referencia de esta entrega (debug, sin minify):**

- Ruta: `local/wave2-playback/apk/tivirust-playback-spike-debug.apk`
- Tamaño: **10 891 242 bytes** · versión `0.1.0-spike` (versionCode `1`)
- SHA-256: **`af9f1981eab91f00e985ea964f714573c07e58a07e40009c659e3eef6866d16c`**
  (también en `local/wave2-playback/apk/SHA256SUMS`)
- Paquete: `org.tivirust.spike.playback` · Activity: `org.tivirust.spike.playback.PlaybackActivity`
  (componente `org.tivirust.spike.playback/.PlaybackActivity`) · label «TiviRust Playback Spike».
- El APK no está versionado; cualquier cambio de fuente cambia su SHA-256.

## 3. Instalación, servidor y ejecución

```bash
# 1) Instalar (emulador asignado)
adb -s emulator-5556 install -r local/wave2-playback/apk/tivirust-playback-spike-debug.apk

# 2) Servidor de loopback + puente adb reverse
python3 tools/fixtures/streams/serve.py --out tools/fixtures/out/streams --port 8765
adb -s emulator-5556 reverse tcp:8765 tcp:8765
adb -s emulator-5556 reverse --list

# 3) Lanzar un escenario
adb -s emulator-5556 shell am start -W \
  -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S09 \
  --es url http://127.0.0.1:8765/vod/movie-1080p-avc-aac-movtext.mp4 \
  --es run_id smoke-S09-001 \
  --el duration_ms 20000 \
  --ez loop false

# 4) Recoger evidencia
adb -s emulator-5556 logcat -d -s TiviRustPlayback:I
adb -s emulator-5556 exec-out run-as org.tivirust.spike.playback \
  cat files/runs/smoke-S09-001.jsonl
adb -s emulator-5556 exec-out run-as org.tivirust.spike.playback \
  cat files/runs/smoke-S09-001.summary.json
```

La Activity es `singleTask` (no tiene launcher). Si llega un intent nuevo mientras hay una
ejecución activa, la anterior se cierra ordenadamente con `summary` `STOPPED` / `end_reason
"replaced"` y arranca la nueva; aun así el runner debe esperar al `summary` antes de lanzar el
siguiente escenario. `am start -W` solo espera al arranque de la Activity, no al final de la
ejecución: hay que esperar el evento `summary` (por logcat o `run-as`).

### Scripts de conveniencia

```bash
# Un escenario; arranca/para su propio serve.py con --server-dir, hace adb reverse,
# limpia logcat, lanza am start -W, espera summary y recoge JSONL/logcat/captura.
spikes/playback/scripts/run_scenario.sh \
  --scenario S09 \
  --url http://127.0.0.1:8765/vod/movie-1080p-avc-aac-movtext.mp4 \
  --duration-ms 20000 --loop false --run-id smoke-S09-$(date -u +%Y%m%dT%H%M%SZ) \
  --out local/wave2-playback/media3-notes/smoke/S09 \
  --screenshot-at 3 \
  --server-dir tools/fixtures/out/streams

# Varios escenarios en serie (lee scenarios.json, elige topes según el runbook, agrega resultados)
python3 spikes/playback/scripts/run_matrix.py \
  --ids S01,S09,S15 \
  --fixtures-dir tools/fixtures/out/streams \
  --out local/wave2-playback/media3-notes/matrix-demo \
  --server-dir tools/fixtures/out/streams --screenshot-at 3
```

- `run_scenario.sh --help` lista todas las opciones (`--audio-lang`, `--text-lang`,
  `--text-enabled`, `--subtitle-url`, `--heartbeat-ms`, `--notes`, `--no-reverse`,
  `--no-force-stop`, `--serial`, `--wait-grace`). Si no se pasa `--server-dir`, **no** arranca
  servidor: avisa si `http://127.0.0.1:8765/__health` no responde. Con `--server-dir` falla si el
  puerto ya está ocupado y **para su servidor** al terminar (también en error).
- Cada ejecución deja en `--out`: `raw.jsonl` (extraído de logcat), `app_files.jsonl` (fichero
  interno vía `run-as`), `logcat.txt`, `summary.json`, `result.json`, `command.txt`,
  `am_start.txt`, `reverse.txt`, `run-as.err` y, si se pidió, `screenshot.png`.
- `run_matrix.py`: `--ids ...` o `--all`; topes: VOD `max(20000,(clip_s+15)·1000)`, live
  `clip_s·1000+10000`, S16 `75000`, S18/S19 `60000`, S15/S17/S20 `30000`; hace
  `POST /__admin/reset` antes de S18/S19; `--attach-sidecars` pasa `--subtitle-url` para S10. Es
  un runner de referencia básico; `runner-metrics` usa su propia orquestación.
- Los scripts usan `adb` del `PATH` o `$ANDROID_HOME/platform-tools/adb`; por defecto
  `SERIAL=emulator-5556`, `PORT=8765`. No instalan el APK ni tocan otros emuladores.

### Ejemplos de `am start` por escenario

```bash
# S01 · HLS live 1080p (sin ENDLIST): tope 30 s; ver §5 sobre PlaylistStuckException
am start -W -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S01 --es url http://127.0.0.1:8765/hls/live-1080p-avc-aac/index.m3u8 \
  --es run_id smoke-S01-001 --el duration_ms 30000 --ez loop false

# S03 · HLS VOD con WebVTT: preferencia de subtítulos en español
am start -W -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S03 --es url http://127.0.0.1:8765/hls/vod-1080p-avc-aac-subs/master.m3u8 \
  --es run_id smoke-S03-001 --el duration_ms 20000 --ez loop false \
  --es text_lang spa --ez text_enabled true

# S06 · HLS multiaudio: preferir la pista inglesa (AAC 5.1)
am start -W -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S06 --es url http://127.0.0.1:8765/hls/vod-1080p-multiaudio/master.m3u8 \
  --es run_id smoke-S06-001 --el duration_ms 20000 --ez loop false --es audio_lang eng

# S09 · MP4 con mov_text; loop para soak corto de prueba (15 s)
am start -W -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S09 --es url http://127.0.0.1:8765/vod/movie-1080p-avc-aac-movtext.mp4 \
  --es run_id loop-S09-001 --el duration_ms 15000 --ez loop true

# S10 · sidecar de subtítulos (extensión opcional --es subtitle_url; ver §4)
am start -W -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S10 --es url http://127.0.0.1:8765/vod/movie-1080p-avc-ac3.mp4 \
  --es run_id smoke-S10-001 --el duration_ms 20000 --ez loop false \
  --es subtitle_url http://127.0.0.1:8765/vod/movie-1080p-avc-ac3.es.vtt

# S15 · error HTTP 404 (no crashea: error + summary ERROR)
am start -W -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S15 --es url http://127.0.0.1:8765/faults/not-found/index.m3u8 \
  --es run_id smoke-S15-001 --el duration_ms 30000 --ez loop false

# S20 · DNS inválido .invalid (sin red externa)
am start -W -n org.tivirust.spike.playback/.PlaybackActivity \
  --es scenario S20 --es url http://iptv.invalid/live/index.m3u8 \
  --es run_id smoke-S20-001 --el duration_ms 30000 --ez loop false
```

> `am start` debe invocarse con `adb -s emulator-5556 shell ...`; el ejemplo abrevia el prefijo.
> Para valores con espacios (`notes`) o caracteres especiales, usa el script (que los entrecomilla
> para el shell del dispositivo) o evita espacios.

## 4. Contrato de intent extras

Activity: `org.tivirust.spike.playback/.PlaybackActivity` (`exported=true`). Extras con `--es`
(string), `--el` (long) o `--ez` (boolean). El código también acepta números/booleanos como string
en extras numéricos/booleanos, por robustez.

| Extra | Tipo | Obligatorio | Defecto | Semántica |
|---|---|---|---|---|
| `scenario` | string | sí (en la práctica) | `UNKNOWN` | ID de escenario (`S01`…`S26`). Se sanea a `[A-Za-z0-9._-]`, máx. 40; se registra en todos los eventos y en la overlay. |
| `url` | string | sí | — | URL a reproducir. Solo hosts permitidos: `127.0.0.1`, `localhost`, `::1`, `*.invalid`, `*.test`. Si falta → `error` (`MISSING_URL`, código −1001) + `summary` `ERROR`; si el host no está permitido → `error` (`URL_NOT_ALLOWED`, −1002) + `summary` `ERROR`. Se descartan userinfo, query y fragmento; la URL saneada es la que se reproduce y se registra. `.m3u8` (path) → HLS; otro → progresivo/MP4/TS. |
| `run_id` | string | no | `run-<epoch ms>` | Correlación y nombre de fichero. Se sanea a `[A-Za-z0-9._-]`, sin `..`, máx. 80; si queda vacío se genera. Debe ser único por ejecución (el fichero se trunca al empezar). |
| `duration_ms` | long | no | `30000` | Tope de la ejecución desde el arranque del run (se acota a `[1000, 86400000]`; `<=0` → 30000). Al alcanzarlo: `summary` con `result:"TIMEOUT"` y `end_reason:"timeout"`, y fin. Para soak: `3600000`. |
| `loop` | boolean | no | `false` | `true`: en `STATE_ENDED` → `loop_restart`, `seekTo(0)`, `play()`, `loops++`, hasta `duration_ms`. `false`: en `STATE_ENDED` → `ended` + `summary` `ENDED` y fin. |
| `audio_lang` | string | no | ninguno | Idioma preferido de audio (`spa`, `eng`, `es`, `en`…). Normalizado a minúsculas; `auto`/`default`/vacío → sin preferencia. Si hay pista soportada que coincide (comparación directa y `es↔spa`, `en↔eng`), se selecciona con override; si no, se aplica `setPreferredAudioLanguage` y decide el selector estándar. Se registra en `run_start`, `tracks`, `heartbeat` y `summary`. |
| `text_lang` | string | no | ninguno | Idioma preferido de subtítulos. Sin él se elige la primera pista de subtítulos **autoral**; con él se prefiere la coincidencia. Ver §5 (selección de pistas). |
| `text_enabled` | boolean | no | `true` | `false`: no se selecciona ninguna pista de texto (tipo TEXT deshabilitado). `true`: se selecciona la pista autoral elegida; si no hay ninguna, el texto queda sin seleccionar (no se auto-selecciona CEA-608). |
| `heartbeat_ms` | long | no | `5000` si `duration_ms <= 120000`; `30000` si es mayor | Intervalo entre heartbeats (se acota: <500 → defecto; máximo 300000). El primer heartbeat es a ~1 s del arranque para tener línea base de memoria/CPU. |
| `notes` | string | no | — | Nota libre opcional; se sanea (URLs, MAC, rutas, tokens; máx. 240) y se incluye en `run_start` y `summary`. |
| `subtitle_url` | string | no | — | **Extensión opcional** (no está en el contrato mínimo del PLAN): sidecar SRT o WebVTT a adjuntar como `SubtitleConfiguration` (`application/x-subrip`/`text/vtt`; idioma `text_lang` o `und`; label `sidecar`). Útil para S10 (`.../movie-1080p-avc-ac3.es.vtt` o `.srt`). Se valida con la misma política de URLs; si no es válida se ignora (no se reproduce). |

Extras desconocidos se ignoran. `--es scenario` y `--es url` son el contrato de lanzamiento de
`runner-metrics`; el resto son opcionales.

## 5. Comportamiento, selección de pistas y semántica de resultados

### Fuente y red (Media3 estándar, sin parches de reintento)

- **HLS** (`url` con path `.m3u8`): `HlsMediaSource.Factory(DefaultHttpDataSource.Factory())` con
  `DefaultLoadErrorHandlingPolicy()` y `DefaultMediaSourceFactory` para el resto (MP4, TS, fMP4).
- **Timeouts por defecto de Media3 1.6.1**: `DefaultHttpDataSource.DEFAULT_CONNECT_TIMEOUT_MILLIS =
  8000` y `DEFAULT_READ_TIMEOUT_MILLIS = 8000` (no se tocan).
- **Política de errores por defecto**: `DefaultLoadErrorHandlingPolicy` con
  `DEFAULT_MIN_LOADABLE_RETRY_COUNT = 3` (6 para `DATA_TYPE_MEDIA_PROGRESSIVE_LIVE`), retraso
  `min((errorCount-1)·1000, 5000)` ms y sin reintento para `ParserException`, `FileNotFoundException`,
  `CleartextNotPermittedException`, `UnexpectedLoaderException` o posición fuera de rango. La
  spike **no implementa reintentos propios**: los reintentos que se vean son los de Media3.
- Al arrancar: `setMediaSource(...)`, `prepare()` y `play()`. `DefaultLoadControl` por defecto.
  Audio: `AudioAttributes` de película con `handleAudioFocus=false` para que el harness no se pause
  por cambios de foco. `PlayerView` con `SurfaceView`, sin controles, `resize_mode=fit`.
- Pantalla: `screenOrientation=landscape`, `FLAG_KEEP_SCREEN_ON`, `setShowWhenLocked(true)` +
  `setTurnScreenOn(true)`. **No** se entra en modo inmersivo (`hide system bars`): en Android 15 el
  primer *hide* con `BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE` muestra el diálogo de sistema «Viewing
  full screen», que taparía vídeo/subtítulos en las capturas. El tema oculta la barra de estado
  (`windowFullscreen`); la barra de navegación/píldora de gestos queda visible. No hay foreground
  service: la Activity debe permanecer en primer plano durante el soak.

### Selección de pistas

- **Audio:** `DefaultTrackSelector` estándar. Con `audio_lang`, si hay una pista **soportada** en ese
  idioma se fija con `TrackSelectionOverride`; si no, se aplica `setPreferredAudioLanguage` y
  decide el selector. Sin `audio_lang`, decide el selector por defecto (normalmente la pista marcada
  por defecto o la primera soportada).
- **Texto/subtítulos:** se elige explícitamente en `onTracksChanged`:
  - se prefieren pistas **autorales** (WebVTT `text/vtt`, SubRip, TTML, `mov_text`/`tx3g`) frente a
    captioning CEA-608/708. En HLS/TS Media3 expone una pista CEA-608 aunque el fixture no tenga
    subtítulos; la spike **no la auto-selecciona** (S01 sin `text_lang` queda con `text` vacío);
  - con `text_lang`, se prefiere la pista autoral cuyo idioma coincide (comparación directa y
    `es↔spa`, `en↔eng`); si no hay coincidencia, la primera autoral; solo si no hay autorales, se
    considera captioning coincidente;
  - si no hay pista autoral y no se pidió idioma, no se selecciona texto (tipo TEXT deshabilitado);
  - una pista no soportada por el reproductor no se fuerza (`supported:false` en `tracks`).
- **Subtítulos visibles:** `PlayerView` dibuja los cues en su `SubtitleView` interno; se fija
  tamaño grande (24 sp), sin estilos/tamaños embebidos (`setApplyEmbeddedStyles(false)`,
  `setApplyEmbeddedFontSizes(false)`), legible en 1080p. Ver capturas de S09/S03 en las notas
  locales.
- **Límite:** no hay cambio de pista en caliente ni menú de subtítulos (las preferencias se fijan
  al lanzar el intent). S10 no referencia sus sidecars dentro del MP4: sin `subtitle_url`, Media3
  no los descubre y `tracks` no muestra pista de texto. Con `subtitle_url` (extensión) se adjunta
  un sidecar; no fue cubierto por el smoke del builder (sí por `run_matrix.py --attach-sidecars` si
  el runner lo usa).
- Los `tracks` se emiten en cada `onTracksChanged` (p. ej. primera vez sin texto seleccionado y
  segunda ya con la pista elegida); **usar el último evento `tracks`** para el estado final.

### Resultado y `end_reason`

| `result` | `end_reason` | Cuándo | `playback_ended` | `ended_naturally` |
|---|---|---|---|---|
| `ENDED` | `ended` | `STATE_ENDED` con `loop=false` (VOD que termina) | `true` | `true` |
| `TIMEOUT` | `timeout` | se alcanza `duration_ms` sin `ENDED` ni error (live sin ENDLIST, loop, o VOD que no termina) | `true` si hubo algún `STATE_ENDED` (p. ej. loop), si no `false` | `false` |
| `ERROR` | `error` | `onPlayerError` (red, HTTP, parser, decoder…), URL inválida/faltante, o fallo al crear el reproductor | `true` si llegó a ENDED antes (raro), si no `false` | `false` |
| `STOPPED` | `stopped` / `replaced` / `destroyed` | Back, nuevo intent que reemplaza la ejecución, o `onDestroy` con ejecución activa | lo observado | `false` |

- `playback_ended` indica si se observó `STATE_ENDED` alguna vez; `ended_naturally` es
  `result == "ENDED"`. En un soak con `loop=true` el summary final es `TIMEOUT`/`timeout` con
  `loops=N`, `playback_ended=true`, `ended_naturally=false`: es lo esperado.
- **Live finito sin `ENDLIST` (S01/S02/S23) — comportamiento observado, no el hipotético del
  PLAN.** Con la playlist estática del fixture, Media3 1.6.1 agota la ventana y, al no cambiar la
  playlist en los reintentos de recarga, termina con `PlaylistStuckException` →
  `error_code 2000 ERROR_CODE_IO_UNSPECIFIED`, `error_category "io"`,
  `root_cause_class "...HlsPlaylistTracker$PlaylistStuckException"`, **no** con `TIMEOUT`. En S01 se
  observó a los 14,1 s con `max_position_ms=19871` (99 % de los 20 s), `startup_ms=363`, sin
  `load_error`. Es el fin natural de la ventana estática para Media3, no un fallo del harness ni del
  codec. Para clasificar el runner: si hay `first_frame`, `max_position_ms >= 0.8·clip` y el error
  es `PlaylistStuckException`/`ERROR_CODE_IO_UNSPECIFIED`, debe contarse como **ventana live
  consumida** (`PLAYED_LIVE_WINDOW`), no como `ERROR` genérico. El summary incluye `state`,
  `max_position_ms`, `error`, `playback_ended=false`, `error_category="io"`.
- **Errores de red/códec no crashean:** `onPlayerError` emite `error` + `summary` `ERROR` y termina
  la Activity. Un 404 produce `ERROR_CODE_IO_BAD_HTTP_STATUS` (2004); un host `.invalid` produce
  `ERROR_CODE_IO_NETWORK_CONNECTION_FAILED` (2001) con cadena hasta `UnknownHostException` /
  `GaiException`; ambos con `http_status` cuando aplica y `error_category`
  (`http_status`/`dns`/`timeout`/`parser`/`decoder`/`io`/`harness`/`other`).
- **Códigos propios del harness** (no son de Media3): `-1001 MISSING_URL`, `-1002
  URL_NOT_ALLOWED`, `-1010 PLAYER_INIT_FAILED`; `error_category="harness"`.
- **Loop:** el `summary` de un loop corto (S09, 15 s, `duration_ms=15000`) dio `TIMEOUT`, `loops=1`,
  `loop_restart` a los 8,58 s, `state=READY` al final y `max_position_ms=8003`. Ver §8.

## 6. Evidencia JSONL (`tivirust.playback.evidence.v1`)

Cada evento es **una línea JSON** autocontenida con `schema`, `seq` (1..n), `ts` (epoch ms),
`run_id`, `event` y los campos del evento. Se escribe **a la vez**:

1. **logcat**, tag `TiviRustPlayback`, prefijo exacto **`TIVIRUST_EVIDENCE `** seguido del JSON
   compacto en la misma línea:
   `adb -s emulator-5556 logcat -d -s TiviRustPlayback:I`
   (extraer con `grep -F 'TIVIRUST_EVIDENCE ' | sed 's/^.*TIVIRUST_EVIDENCE //'`).
2. **fichero interno** `files/runs/<run_id>.jsonl` (se trunca al empezar el run), recuperable en
   debug con `adb -s emulator-5556 exec-out run-as org.tivirust.spike.playback cat
   files/runs/<run_id>.jsonl`. Además, el summary se escribe como
   `files/runs/<run_id>.summary.json` (útil si se pierde logcat).

El `summary` es el último evento del JSONL y siempre se emite (salvo muerte violenta del proceso).
Las escrituras se serializan en un hilo aparte y se hace `flush` por evento; al finalizar se espera
a vaciar la cola. Una línea de logcat nunca debe superar ~4 KB: si un evento excediera 3500
caracteres (no ocurrió en el smoke; máximo observado 2536), en logcat se emite `log_truncated` con
`original_event`/`original_chars` y el evento completo queda solo en el fichero. El fichero interno
es la fuente completa si hay discrepancias.

### Eventos

| `event` | Cuándo | Campos principales |
|---|---|---|
| `run_start` | primero, al arrancar el intent | `scenario`, `url` (saneada o null), `duration_ms` (tope), `loop`, `audio_lang`, `text_lang`, `text_enabled`, `heartbeat_ms`, `source_type` (`hls`/`progressive`), `app_version`, `version_code`, `media3_version`, `device` (model, manufacturer, device, android_release, sdk, abis, emulator, display{width_px,height_px,density_dpi,density,refresh_rate_hz}), `extras` (lo anterior + run_id + subtitle_url), `notes` (si vino). |
| `prepare` | justo después de `setMediaSource` + `prepare` + `play` | `elapsed_ms`, `source_type`, `data_source` (`DefaultHttpDataSource.Factory`/`DefaultMediaSourceFactory`), `load_error_handling_policy` (`DefaultLoadErrorHandlingPolicy`), `connect_timeout_ms:8000`, `read_timeout_ms:8000`, `media3_version`, preferencias. |
| `state` | cambia `playbackState`, `isPlaying`, `playWhenReady` (se deduplica por tupla) | `reason` (`playback_state_changed`/`play_when_ready_changed`/`is_playing_changed`), `elapsed_ms`, `playback_state` (1 IDLE, 2 BUFFERING, 3 READY, 4 ENDED), `state`, `is_buffering` (= `playback_state == BUFFERING`), `is_playing`, `play_when_ready`, `playback_suppression_reason`, `position_ms`, `dropped_frames`, `loops`. |
| `tracks` | cada `onTracksChanged` no vacío (normalmente 2: antes y después de aplicar la preferencia de texto) | `elapsed_ms`, `tracks[]` (`group`, `type`: video/audio/text/…, `adaptive_supported`, `supported`, `selected`, `formats[]` con `index`, `selected`, `supported`, `id`, `mime` [sampleMimeType o containerMimeType], `codecs`, `language`, `label`, `width`, `height`, `frame_rate`, `channels`, `sample_rate`, `bitrate`, `selection_flags`, `role_flags`), `selected{video[],audio[],text[]}` (solo pistas seleccionadas, mismo formato), `audio_lang_pref`, `text_lang_pref`, `text_enabled`. **Usar el último `tracks`.** `supported:false` en una pista explica limitaciones del emulador (AC-3/MP2, etc.). |
| `video_size` | `onVideoSizeChanged(VideoSize)` | `elapsed_ms`, `width`, `height`, `unapplied_rotation_degrees`, `pixel_width_height_ratio`. |
| `audio_input_format` | `AnalyticsListener.onAudioInputFormatChanged` | `elapsed_ms`, `format{...}`, `decoder_name` (si la API lo da), `loops`. |
| `video_input_format` | `AnalyticsListener.onVideoInputFormatChanged` | igual que el anterior (útil para cambios ABR). |
| `first_frame` | primer `onRenderedFirstFrame` | `elapsed_ms`, `startup_ms` (desde el inicio del run), `time_to_first_frame_ms` (desde `prepare`), `first_frame_ms` (alias de `startup_ms`), `render_time_ms` (elapsedRealtime del render), `loops`. Solo se emite el primero. |
| `dropped_frames` | `onDroppedVideoFrames`, si `droppedFrames > 0` (coalescido a ≥250 ms) | `elapsed_ms`, `dropped_frames` (**total acumulado**), `delta` (desde el último evento), `elapsed_ms_reported`, `position_ms`, `loops`. Media3 1.6.1 entrega los frames caídos *desde la última llamada*; se acumulan. Heartbeat y summary llevan siempre el total. |
| `heartbeat` | a ~1 s y luego cada `heartbeat_ms` | `elapsed_ms`, `position_ms`, `max_position_ms`, `media_duration_ms`, `playback_state`, `state`, `is_playing`, `is_buffering`, `play_when_ready`, `dropped_frames`, `loops`, `load_error_count`, `retries`, `selected_tracks{video[],audio[],text[]}`, `memory{pss_kb,rss_kb,java_heap_used_bytes,java_heap_max_bytes,native_heap_allocated_bytes}`, `cpu_seconds`. |
| `load_error` | `AnalyticsListener.onLoadError` (error de carga **no fatal**; Media3 puede recuperarse) | `elapsed_ms`, `elapsed_since_prepare_ms`, `uri` (saneada), `data_type`, `data_type_name`, `dataType` (alias), `track_type`, `track_type_name`, `error_class`, `error_type` (clase simple), `error_category` (`http_status`/`timeout`/`dns`/`parser`/`io`), `http_status`, `response_code` (alias), `message` (saneado, corto), `was_canceled`, `retry_count`/`retryCount`, `retry_count_source` (`onLoadStarted`/`unavailable`), `load_task_id`, `load_duration_ms`, `bytes_loaded`, `load_error_count` (no cancelados), `load_error_total`, `position_ms`. |
| `loop_restart` | `STATE_ENDED` con `loop=true` | `loop`/`loops` (nº de loop que empieza), `elapsed_ms`, `position_ms:0`, `max_position_ms`, `dropped_frames`, `startup_ms`. |
| `ended` | `STATE_ENDED` con `loop=false` | `elapsed_ms`, `position_ms`, `max_position_ms`, `playback_state:4`, `state:"ENDED"`, `playback_ended:true`, `loops`, `dropped_frames`, `startup_ms`, `time_to_first_frame_ms`, `load_error_count`. |
| `error` | `onPlayerError` o error del harness | `error_code` (int), `error_code_name`, `error_category`, `message` (saneado), `cause_chain[{class,message}]` (incluye la PlaybackException y sus causas), `root_cause_class`, `http_status` (si aplica), `elapsed_ms`, `elapsed_since_prepare_ms`, `position_ms`, `max_position_ms`, `playback_state`, `state`, `playback_ended`, `startup_ms`, `dropped_frames`, `loops`, `load_error_count`, `load_error_total`. |
| `summary` | último evento, siempre | ver abajo. |

**`summary` (campos):**

- Resultado: `result` (`ENDED|TIMEOUT|ERROR|STOPPED`), `end_reason` (`ended|timeout|error|stopped|replaced|destroyed`), `scenario`, `url`, `source_type`, `loop`.
- Tiempos: `started_at_epoch_ms`, `ended_at_epoch_ms`, `requested_duration_ms` (el `duration_ms` pedido), **`duration_ms` = duración real** (alias `duration_real_ms`, `elapsed_ms`), `heartbeat_ms`.
- Progreso: `loops`, `playback_ended` (bool), `ended_naturally` (bool), `playback_state`, `state`, `is_playing`, `is_buffering`, `play_when_ready`, `position_ms`, `max_position_ms`, `media_duration_ms`.
- Arranque: `startup_ms` (run→primer frame), `time_to_first_frame_ms` (prepare→primer frame), `first_frame_ms` (alias de `startup_ms`); `null` si no hubo frame.
- Contadores: `dropped_frames`, `load_error_count` (no cancelados), `load_error_canceled_count`, `load_error_total`, `retries` (nº de `onLoadStarted` con `retryCount>0`), `max_retry_count`.
- Recursos: `cpu_seconds` (CPU acumulada del proceso, utime+stime de `/proc/self/stat`), `memory` anidado con `{min,max,final}` para `pss_kb`, `rss_kb`, `java_heap_used_bytes`, `java_heap_max_bytes`, `native_heap_allocated_bytes` (+ `samples`); planos: `pss_min_kb`/`pss_max_kb`/`pss_final_kb`, `rss_min_kb`/`rss_max_kb`/`rss_final_kb`, y `pss_min`/`pss_max`/`pss_final`, `rss_min`/`rss_max`/`rss_final`, `java_heap_used_min/max/final`.
- Pistas y prefs: `selected_tracks{video[],audio[],text[]}`, `audio_lang_pref`, `text_lang_pref`, `text_enabled`, `subtitle_url`.
- Error (si `result=ERROR`): `error{error_code, code, error_code_name, name, error_category, message, cause_chain, http_status?}` y plano `error_code`, `error_code_name`, `error_category`, `error_message`, `http_status?`.
- Build: `app_version`, `version_code`, `media3_version`; `notes` si vino.

**Contadores de reintentos.** `onLoadError` de Media3 1.6.1 no recibe `retryCount`; la spike lo
deriva del último `onLoadStarted(..., retryCount)` del mismo `load_task_id` y lo publica en
`load_error.retry_count`/`retryCount` (`retry_count_source:"onLoadStarted"`). En S15 (404) se
observaron 4 `load_error` con `retry_count` 0,1,2,3 → `load_error_count=4`, `retries=3`,
`max_retry_count=3`; en S20 ocurrió lo mismo. `load_error_count` excluye cargas canceladas
(`was_canceled:true`), que se cuentan en `load_error_canceled_count` y `load_error_total`. Para
S16/S18/S19, `load_error` + `retries` son la evidencia de reintentos; `load_error.http_status`
distingue 503, etc.

**Saneado.** `url`, `uri`, `message` y cadenas libres pasan por un saneador: URLs solo si pasan la
política de loopback/`.invalid`/`.test` (si no, `<url-redacted>`), MAC → `<mac-redacted>`, rutas
personales bajo el home del usuario → `<path-redacted>`, y pares `token`/`password`/`passwd`/`pwd`/
`secret`/`authorization`/`bearer`/`api_key` con separador `=` o `:` → `<redacted>`. **Límite conocido:**
un valor `Bearer <token>` sin `=`/`:` entre medias no se redacta como caso especial; las URLs con
userinfo se rechazan antes de crear el reproductor y no se registran, y en esta spike no existen
credenciales ni tokens (solo URLs loopback/`.invalid`/`.test` y datos sintéticos). Endurecer el
saneador para portarlo a producto queda como tarea de integración. Espacios colapsados y longitud
acotada (≈500; causas 400). El `device` no incluye serial, IMEI, MAC ni cuentas: solo
`Build.MODEL/MANUFACTURER/DEVICE`, versión Android/SDK, ABI, resolución/densidad/refresh y flag de
emulador. No se leen ni registran identificadores del dispositivo.

## 7. Cómo recoger y verificar la evidencia

```bash
# logcat filtrado (una línea TIVIRUST_EVIDENCE por evento)
adb -s emulator-5556 logcat -d -v threadtime -s TiviRustPlayback:I

# JSONL extraído de logcat
adb -s emulator-5556 logcat -d -s TiviRustPlayback:I \
  | grep -F 'TIVIRUST_EVIDENCE ' | sed 's/^.*TIVIRUST_EVIDENCE //' > raw.jsonl

# Fichero interno (debe coincidir con raw.jsonl; fuente completa)
adb -s emulator-5556 exec-out run-as org.tivirust.spike.playback cat files/runs/<run_id>.jsonl

# Summary independiente
adb -s emulator-5556 exec-out run-as org.tivirust.spike.playback cat files/runs/<run_id>.summary.json

# Captura (usar --screenshot-at en el script, o a mano)
adb -s emulator-5556 exec-out screencap -p > screenshot.png

# Borrar runs internos antiguos (opcional)
adb -s emulator-5556 shell run-as org.tivirust.spike.playback rm -f files/runs/<run_id>.jsonl
```

Los scripts `run_scenario.sh` y `run_matrix.py` automatizan todo lo anterior y comprueban que el
número de eventos de `raw.jsonl` (logcat) coincide con `app_files.jsonl`
(`raw_matches_app_file_count`), sin comparar el contenido evento a evento. La igualdad de contenido
evento a evento se verificó en el smoke del builder (7/7) y en los 26 runs de la matriz (ver
[docs/spikes/playback.md](../../docs/spikes/playback.md)); si se promueven los scripts, conviene
endurecer esa comprobación para detectar diferencias de contenido y eventos `log_truncated`. El
fichero `files/runs/` está en el almacenamiento interno de la app (debug); se borra con
`adb shell pm clear org.tivirust.spike.playback` (no afecta al APK instalado). `am force-stop` no
borra los runs.

## 8. Smoke realizado por el builder (evidencia local, no versionada)

Entorno: **emulador `emulator-5556`** (Android 15/API 35, arm64-v8a, 1920×1080, 320 dpi, 4 vCPU,
~2 GB, perfil TV D-pad, `google_apis`), no TV real. Servidor `serve.py --out
tools/fixtures/out/streams --port 8765` arrancado y parado por `run_scenario.sh --server-dir`
(propio, ya detenido), `adb reverse tcp:8765 tcp:8765`. Fixtures: 26 escenarios,
`manifest.json` SHA-256 `d7cd14cadcb837a31b260068e71ef48639e669df168855009e5825f38ae24b82`.
APK final: SHA-256 `af9f1981…` (el de esta entrega). Fecha: 2026-12-25 (UTC).

Rutas locales (no versionadas): `local/wave2-playback/media3-notes/smoke/<S>/` con `raw.jsonl`,
`app_files.jsonl`, `logcat.txt`, `summary.json`, `result.json`, `command.txt`, `am_start.txt`,
`screenshot.png`; consolas en `media3-notes/smoke-<S>-console.txt`; IDs en
`media3-notes/smoke-run-ids.txt`.

| Run | Tope | Resultado | `startup_ms` / `time_to_first_frame_ms` | `dropped` | `loops` | `max_position_ms` | Notas |
|---|---|---|---|---|---|---|---|
| S09 (`smoke-S09-20261225T090637Z`) | 20 s | **ENDED** (`ended`), 8,82 s | 616 / 557 | 0 | 0 | 8011 | MP4 H.264 + AAC 2.0 + `mov_text`; texto `es` seleccionado (`tx3g`); `ended` + `summary`; captura con subtítulo visible. |
| S01 (`smoke-S01-20261225T090649Z`) | 30 s | **ERROR** (`error`), 14,13 s | 363 / 288 | 0 | 0 | 19871 | Live HLS 1080p: `ERROR_CODE_IO_UNSPECIFIED` (2000) con `PlaylistStuckException` al agotar la ventana estática; no es TIMEOUT. Texto no auto-seleccionado (CEA-608 ignorado); audio `es`; sin `load_error`. |
| S03 (`smoke-S03-20261225T090706Z`) | 20 s | **ENDED**, 8,80 s | 502 / 424 | 0 | 0 | 8003 | HLS VOD con WebVTT; `--text-lang spa` → texto `es` (`text/vtt`) seleccionado; captura con subtítulo visible. |
| S06 (`smoke-S06-20261225T090718Z`) | 20 s | **ENDED**, 8,64 s | 533 / 436 | 0 | 0 | 8002 | HLS multiaudio; `--audio-lang eng` → audio `en` AAC 6 canales seleccionado. |
| S15 (`smoke-S15-20261225T090729Z`) | 30 s | **ERROR** (`error`), 3,13 s | — | 0 | 0 | 0 | 404: `ERROR_CODE_IO_BAD_HTTP_STATUS` (2004), `http_status:404`, 4 `load_error` (retries 0–3), `retries=3`; no crashea; sin `first_frame`. |
| S20 (`smoke-S20-20261225T090813Z`) | 30 s | **ERROR** (`error`), 3,19 s | — | 0 | 0 | 0 | DNS `.invalid`: `ERROR_CODE_IO_NETWORK_CONNECTION_FAILED` (2001), cadena hasta `UnknownHostException`/`GaiException`; 4 `load_error`, `retries=3`; sin red externa. |
| S09 loop (`loop-S09-20261225T090755Z`) | 15 s | **TIMEOUT** (`timeout`), 15,05 s | 365 / 314 | 0 | **1** | 8003 | `--loop true`: `loop_restart` a 8,58 s (`loops=1`), segunda reproducción hasta el tope; `playback_ended=true`, `ended_naturally=false`, `state=READY`; captura a los 10 s. |

Verificado además: `raw.jsonl` (logcat) y `app_files.jsonl` (`run-as`) coinciden evento a evento en
las 7 ejecuciones; `logcat` contiene el prefijo `TIVIRUST_EVIDENCE `; `summary.json` se genera;
capturas de S09 (subtítulo `[S09] …`), S03 (subtítulo `[S03] …`), S01 y S06 muestran vídeo real y
overlay con scenario/estado/posición/run_id; la primera ejecución de S09 (antes de añadir `play()`)
quedó `TIMEOUT` con posición 0 y sirvió para corregir el harness; hay una captura con el diálogo
«Viewing full screen» de Android 15 en `smoke-attempts/` que motivó no entrar en modo inmersivo.
Esas ejecuciones previas **no** son evidencia del APK final.

**No verificado por el builder (lo ejecutó después `runner-metrics`):** matriz completa de 26
escenarios; soak de 1 h; AC-3/E-AC-3 (S02/S10), MP2 (S07), HEVC 4K (S02/S04/S11), HEVC Main 10
(S14), S16/S18/S19; S10 con `subtitle_url`; ningún TV real. Los resultados observados de la matriz y
de los soaks están en [docs/spikes/playback.md](../../docs/spikes/playback.md) (crudos en
`local/wave2-playback/runs/`, no versionados). S01/S02/S23 (live estático) se clasificaron como
ventana agotada al dar `PlaylistStuckException` (ver §5).

## 9. Soak / loop (1 h)

```bash
# Soak de 1 h con un VOD que se repite (p. ej. S09 o S21/S22); el proceso debe estar 3600 s activo.
spikes/playback/scripts/run_scenario.sh \
  --scenario S09 --url http://127.0.0.1:8765/vod/movie-1080p-avc-aac-movtext.mp4 \
  --duration-ms 3600000 --loop true --run-id soak-S09-001 \
  --out local/wave2-playback/media3-notes/soak/S09 \
  --server-dir tools/fixtures/out/streams
```

- `loop=true` repite el clip con `seekTo(0)` + `play()` en cada `STATE_ENDED`; el tope es
  `duration_ms`. Para `duration_ms > 120000`, `heartbeat_ms` por defecto es **30000** (30 s); se
  puede forzar con `--el heartbeat_ms`.
- El summary final de un loop es **`TIMEOUT`/`timeout`** con `loops=N`, `playback_ended=true`,
  `ended_naturally=false`, `max_position_ms≈duración del clip`, memoria/CPU acumuladas y
  `dropped_frames` total. No es un fallo: el fin lo marca el tope del harness. Para que el soak se
  registre como completado, el runner debe comprobar `elapsed_ms` real ≥ 3 600 000 y que haya
  heartbeats durante la hora.
- **Mantener la Activity en primer plano** y la pantalla encendida: `FLAG_KEEP_SCREEN_ON`,
  `setTurnScreenOn`, `setShowWhenLocked`. No hay foreground service; si el sistema destruye la
  Activity, se intenta emitir `summary` `STOPPED`/`destroyed`. En el emulador, no bloquear la
  pantalla ni cambiar de app durante el soak. No se tocaron ajustes de sistema.
- `loop` no ayuda en live sin ENDLIST (nunca llega a `ENDED`): para live se usa el tope
  `duration_ms`; a los ~14 s de ventana estática Media3 puede dar `PlaylistStuckException` (ver
  §5). El soak recomendado por el runbook es un VOD con `loop=true` (S21/S22/S25/S09…).
- Memoria: PSS (KB) de `ActivityManager.getProcessMemoryInfo(pid).totalPss`; RSS (KB) de
  `/proc/self/status` `VmRSS`; heap Java de `Runtime`; heap nativo de `Debug`. CPU acumulada del
  proceso (utime+stime / CLK_TCK); el runner calcula % con ΔCPU/Δwall (indicar si es por núcleo).
- El harness no mata ni reinicia el proceso entre loops; `dropped_frames` y memoria son del
  proceso completo.

## 10. Limitaciones conocidas

- **Emulador ≠ TV real.** `emulator-5556` es Android 15/API 35 `google_apis` arm64-v8a con perfil TV
  (D-pad); no mide overscan, distancia de visionado, mando físico, TalkBack ni gama media real.
- **Decodificadores del emulador:** hay H.264, HEVC software, AAC, MP3, Opus, Vorbis, FLAC; **no**
  hay AC-3/E-AC-3 ni MP2. S02/S10 (AC-3 5.1), S07 (MP2) pueden no reproducir audio (pista
  `supported:false` o sin pista de audio seleccionada; puede fallar el render); HEVC 4K (S02/S04/
  S11) y Main 10 (S14) van por software: lentitud/drops no equivalen a fallo del reproductor.
- **S01/S02/S23** (HLS live estático sin `ENDLIST`): Media3 1.6.1 termina con
  `PlaylistStuckException` (`ERROR_CODE_IO_UNSPECIFIED`) al agotar la ventana; no es `TIMEOUT` ni
  `ENDED`. Clasificación recomendada en §5.
- **S10** no descubre sidecars por sí solo; hay que pasar `subtitle_url` (extensión no incluida en
  el contrato mínimo del PLAN). `subtitle_url` no se probó en el smoke del builder.
- **Selección de texto:** sin `text_lang` se elige la primera pista autoral; con `text_lang` se
  prefiere coincidencia. CEA-608/708 no se auto-selecciona. No hay cambio de pista en caliente ni
  menú; no se prueban subtítulos forzados/roles.
- **`is_buffering` es derivado** (`playback_state == STATE_BUFFERING`): Media3 1.6.1 no expone
  `Player.isBuffering`/`onIsBufferingChanged` (API posterior). Los cambios de `state` se emiten por
  `playbackState`, `isPlaying` y `playWhenReady`.
- **Medidas:** PSS/RSS/heap/CPU son del proceso completo (incluye decoders, buffers y native); CPU
  es acumulada, no un % por sí sola; los heartbeats muestrean cada 5 s (smoke) o 30 s (soak) y el
  primer muestreo es a ~1 s. `dropped_frames` es el contador del renderer de vídeo; no hay
  contadores de audio underrun ni de frames presentados. El muestreo de memoria/CPU ocurre en el
  hilo principal (coste pequeño, puede coincidir con un drop).
- **Logcat:** `logd` trunca/dividde líneas largas; la spike mantiene los eventos por debajo de
  3500 caracteres y, si no, emite `log_truncated` quedando el evento completo en el fichero
  interno. El fichero en `files/runs/` es la fuente completa.
- **Activity en primer plano, sin FGS ni PiP:** si el sistema la destruye o se pulsa Back, el
  summary es `STOPPED` (`stopped`/`destroyed`/`replaced`). No hay recuperación tras muerte de
  proceso (el JSONL puede quedar sin summary; el runner debe tratar la ausencia como fallo de
  harness).
- **Sin reanudación tras error, sin reintento propio:** `onPlayerError` termina la ejecución; solo
  los reintentos estándar de Media3 (`DefaultLoadErrorHandlingPolicy`) actúan antes.
- **Sin drm, DASH, descarga offline, audio focus real, ni cambio de pista en caliente.** No hay
  UI de producto ni icono de launcher; se lanza con `am start -n`.
- **`gradlew`** es un lanzador de texto propio: no implementa el protocolo completo de
  `gradle-wrapper.jar`; requiere bash, curl/unzip (si hay que descargar Gradle) y JDK 21.
- **Smoke del builder** cubre S01/S03/S06/S09/S15/S20 y loop S09; no cubre la matriz completa ni
  el soak, que son responsabilidad de `runner-metrics`.

## 11. Clean-room, datos y Git

- **Clean-room de expresión:** implementación, tema, paleta, overlay, textos, nombres y manifiesto
  son propios; sin assets, código, textos, iconos, fuentes ni marca de TiviMate u otros clientes.
  No se usó la app de referencia. Sin capturas de TiviMate.
- **Datos 100 % sintéticos:** los fixtures son `testsrc2`/`sine`/textos inventados; URLs solo
  `127.0.0.1:8765` y `http://iptv.invalid/...`. Sin listas, credenciales, cuentas ni contenido de
  proveedores. La app rechaza hosts no sintéticos; sin red externa ni DNS real salvo el fallo
  `.invalid` de S20 (NXDOMAIN del emulador).
- **Sin telemetría ni SDKs de monetización.** Solo Media3/AndroidX/Kotlin/Guava (Apache-2.0) y las
  herramientas de build. `usesCleartextTraffic` es solo para el loopback; no hay red externa.
- **Git:** nada de binarios, APK, medios, `.gradle/`, `.kotlin/` ni `build/` en `spikes/playback/`
  (ver `.gitignore` y la redirección de salidas a `local/`). Las notas de evidencia viven en
  `local/wave2-playback/media3-notes/` y el APK en `local/wave2-playback/apk/` (ambos ignorados).
  Esta sesión no hace commits ni push; la integración es del Lead.

## 12. Ficheros

| Ruta | Papel |
|---|---|
| `settings.gradle.kts`, `build.gradle.kts`, `gradle.properties` | Proyecto Gradle Kotlin DSL; plugins y salidas locales; repos `google()`/`mavenCentral()`. |
| `app/build.gradle.kts` | `applicationId`, SDK 35/min 29, versión `0.1.0-spike`, dependencias Media3 1.6.1. |
| `gradlew` | Lanzador de texto: JDK 21/SDK/Gradle 8.9 + `GRADLE_USER_HOME`, build y cachés en `local/wave2-playback/`. Sin `gradle-wrapper.jar`. |
| `app/src/main/AndroidManifest.xml` | `INTERNET` únicamente (retira `ACCESS_NETWORK_STATE`), cleartext, Activity landscape `singleTask`, `showWhenLocked`/`turnScreenOn`. |
| `app/src/main/java/org/tivirust/spike/playback/PlaybackActivity.kt` | Activity, ExoPlayer/Media3, HLS/progresivo, estados, loop, errores, tracks, overlay, summary. |
| `…/EvidenceLogger.kt` | JSONL a logcat + `files/runs/<run_id>.jsonl` + `.summary.json`, cola ordenada, límite logcat. |
| `…/ProcessMetrics.kt` | PSS/RSS/heap/CPU del proceso. |
| `…/RunConfig.kt` | Parseo/normalización de extras y valores por defecto. |
| `…/Sanitize.kt` | Política de URLs sintéticas + saneado de texto. |
| `app/src/main/res/{layout,values,drawable}/…` | `PlayerView` + overlay, tema oscuro propio, colores, textos mínimos. |
| `scripts/run_scenario.sh` | Un escenario: reverse, logcat limpio, `am start -W`, espera `summary`, recogida y resumen. |
| `scripts/run_matrix.py` | Runner de referencia para varios escenarios a partir de `scenarios.json`. |
| `local/wave2-playback/apk/` | APK debug + `SHA256SUMS` (ignorado). |
| `local/wave2-playback/media3-notes/` | Notas de entrega, dependencias resueltas, smoke, capturas (ignorado). |

## 13. Enlaces útiles

- [AGENTS.md](../../AGENTS.md) · [docs/testing.md](../../docs/testing.md) (§7 AG-002 y streams) ·
  [docs/clean-room.md](../../docs/clean-room.md) ·
  [docs/decisions/2026-12-25-wave-2.md](../../docs/decisions/2026-12-25-wave-2.md) · [README de
  streams](../../tools/fixtures/streams/README.md).
- Herramientas: [`tools/fixtures/streams/serve.py`](../../tools/fixtures/streams/serve.py),
  [`tools/fixtures/streams/generate.py`](../../tools/fixtures/streams/generate.py),
  [`tools/fixtures/streams/scenarios.json`](../../tools/fixtures/streams/scenarios.json).
