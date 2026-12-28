# Pruebas, datos sintéticos y dispositivos

**Estado:** activo · **Última revisión:** 2026-12-26 (sesión de TV real AG-011: D01/D02) · **Tarea:** AG-009 ([#19](https://github.com/skttbv/TiviRust/issues/19)) · **Runbook TV real:** [docs/plans/tv-real-validation.md](plans/tv-real-validation.md) · **Sesión TV real:** [docs/spikes/tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md) · **Acceso:** AG-011 ([#29](https://github.com/skttbv/TiviRust/issues/29))

Este documento explica cómo se generan, validan y referencian los datos sintéticos de TiviRust, cómo se registra la evidencia de pruebas y qué dispositivos existen realmente para probar. El inventario detallado de generadores, escenarios y salidas está en [`tools/fixtures/README.md`](../tools/fixtures/README.md).

> **Alcance de este documento.** Cubre generación y validación en escritorio, la matriz de dispositivos y el contrato de evidencia para los PoC. **No** verifica por sí mismo la reproducción, la UI, el D-pad, DVR ni PiP. La evidencia de la ola 2 es de escritorio y de emuladores Android con perfil TV (D05–D07, §5), que **no son una TV real**, y se registra en [docs/spikes/playback.md](spikes/playback.md), [ui-shell.md](spikes/ui-shell.md) y [guide-scale.md](spikes/guide-scale.md). La **sesión AG-011 del 2026-12-26** aporta evidencia de TV real D01/D02 (prototipos/harness de spike, no producto) en [docs/spikes/tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md); el gate sigue NO cerrado. Sigue sin existir app/APK de producto: ninguna medición es de producto ni de release.
>
> **TV real a 2026-12-26:** sesión AG-011 ejecutada en **D01 (TCL Smart TV, Android 11/API 30, `armeabi-v7a`)** y **D02 (NVIDIA SHIELD Android TV, Android 11/API 30, `arm64-v8a`; conectada por HDMI a la misma TV que D01)**. D03 no se confirmó ni se usó. Resultados, límites y recomendación (HOLD) en [docs/spikes/tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md); §5.1 resume el estado por criterio. **El gate NO está cerrado** y [ADR-0002](adr/0002-ui-shell-spike.md) no cambia de estado. Los resultados de emulador D05–D07 se conservan etiquetados.

## 1. Qué hay y qué no hay

- **Datos sintéticos:** 26 escenarios de stream (20 jugables: S01–S14 + S21–S26; 4 de error y 2 de recuperación: S15–S20), una guía de 3.000 canales y 50.000 programas y fixtures de M3U/Xtream. Todo se genera con semilla fija desde scripts versionados; las salidas no se versionan.
- **Verificado en la ola 2:** la matriz ampliada a 26 (QA-02) se generó desde limpio, se verificó con `verify`/`--check` y se comparó con una generación en un `--out-root` alternativo (`diff -rq` sin diferencias); conteos exactos, XML/JSON válidos, información de `ffprobe` de los medios sintéticos, decodificación `ffmpeg`, política de hosts y comprobaciones del parser M3U actual. Se ejecutó en el host de desarrollo (macOS arm64; §2 y §4.4).
- **Evidencia de reproducción de la ola 2:** el harness Media3 sobre el emulador Android D05 (no es TV real) y sus resultados se registran en [docs/spikes/playback.md](spikes/playback.md); este documento no duplica esos resultados ni declara estabilidad de 1 h sin ejecuciones identificadas. **No verificado aquí:** tiempos de primer frame, frames perdidos, memoria/CPU, estabilidad de una hora, zapping, subtítulos en pantalla, D-pad, scroll de la guía ni comportamiento en TV real o emulador Android TV.
- **TV real:** D01 y D02 confirmados por el owner y usados en la sesión parcial AG-011 del 2026-12-26 (resultados en [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md)); D03 no confirmado. D02 fue el único dispositivo con intentos de soak de 1 h; **0 ejecuciones válidas de 1 h** (S03/S04 inválidos por suspensión del host; S05 detenido por el owner; S01 live falló por borde live). D01 solo smoke de playback y fallo de arranque de la guía. La TV real no es una app de producto: los resultados son de prototipos/harness de `spikes/`.
- **Fuera de alcance:** listas, EPG, URLs, cuentas o credenciales reales; informes internos y análisis de costes; material de TiviMate o de terceros. Todos los datos son inventados y usan `.invalid`, `.test` o loopback.

**Referencia TiviMate y paridad:** no aplica. Es una tarea de infraestructura de pruebas y datos sintéticos; no se consultó la app para este cambio, no se declara paridad funcional ni visual y no se ha incorporado expresión ajena. El método general está en [`tivimate-reference.md`](tivimate-reference.md) y los límites en [`clean-room.md`](clean-room.md).

## 2. Entorno comprobado el 2026-12-24 (foto previa a la ola 2)

> **Foto fechada.** Esta sección recoge el entorno de la tarea AG-009 el 2026-12-24. No describe la ola 2: el emulador D05, el harness Media3 y el resto del entorno del 2026-12-25 están en §2.1.

| Comprobación | Resultado observado | Consecuencia |
|---|---|---|
| Worktree / rama | `ag-009`; rama `feat/ag-009-fixtures`; base `1c04776` (`docs/tivimate-reference-path`); árbol limpio antes de empezar | El PR parte de `docs/tivimate-reference-path`; `main` está un commit por detrás |
| Host de desarrollo | macOS 27.2.1, arm64; no es un dispositivo objetivo | Solo se usa para generar y validar; no cuenta como TV |
| Python | 3.10.2 (solo biblioteca estándar) | Generadores sin dependencias externas |
| ffmpeg / ffprobe | 8.0.1; incluye `libx264`, `libx265`, AAC, AC-3 y MP2 | Medios sintéticos locales; versión registrada en el manifiesto de streams |
| `adb devices -l` | Sin dispositivos (`List of devices attached` vacío) | En esa fecha no hay TV real, caja Android TV ni emulador conectado ni autorizado; la ola 2 usa emuladores de teléfono con perfil TV (D05–D07; §2.1), que **no son TV real** |
| AVD disponibles | Uno en esa fecha: `Medium_Phone_API_35` (teléfono) | Aparece como AVD de **teléfono**; no es Android TV y no se ha iniciado. La ola 2 usa además el AVD `TiviRust_TV_35_B` (D05, §2.1) |
| Imágenes de sistema | `android-35` (`google_apis`, `google_apis_playstore`, `arm64-v8a`) | No hay imagen de Android TV instalada |
| App TiviRust | No existe app Android/APK de producto en Fase 0 (la ola 2 usa un harness de spike, §2.1) | No hay build de producto que instalar; la evidencia de reproducción de la ola 2 (spike, no producto) está en [docs/spikes/playback.md](spikes/playback.md) |

Datos del único AVD local en esa foto, leídos de su configuración sin arrancarlo: perfil genérico `medium_phone`, Android 15 (API 35), `arm64-v8a`, 1080×2400 a 420 dpi, 2 GB de RAM, Play Store habilitado, `hw.dPad=no`. Es un emulador de móvil: **no sustituye a una TV ni a un emulador Android TV**. No se lanzó, no se instaló nada en él y no se usó para generar evidencia de esa tarea.

Comandos de comprobación usados (sin hardware): `adb devices -l`, `emulator -list-avds` (el binario del SDK local; puede no estar en `PATH`), `python3 --version`, `ffmpeg -version`, `ffprobe -version`, `sw_vers`, `uname -m`. No se conectó a ningún servicio, proveedor ni dispositivo externo.

### 2.1 Entorno de la ola 2 (2026-12-25)

La ola 2 trabaja en la rama `feat/wave2-playback` (worktree aislado), sin tocar `main`. Host: macOS arm64, Python 3.10.2, ffmpeg/ffprobe 8.0.1. Para la reproducción se dispone de un **emulador Android** `emulator-5556` (AVD `TiviRust_TV_35_B`: Android 15/API 35, `google_apis`, `arm64-v8a`, 1920×1080, 320 dpi, perfil TV con D-pad, 4 vCPU y ~2 GB de RAM), que **no es una TV real** y se registra como **D05** en §5. El emulador declara decodificadores H.264, HEVC por software y AAC (sin AC-3/E-AC-3 ni MP2); por eso S21–S26 evitan AC-3 y MP2. El harness Media3 es un proyecto Gradle independiente bajo `spikes/playback/` (spike de QA, no app de producto ni decisión de shell de UI); su build, ejecución y resultados —incluidos los soaks y la matriz smoke— se registran en [docs/spikes/playback.md](spikes/playback.md). La generación y las validaciones de escritorio de esta ola se hicieron en este host; la compatibilidad del parser M3U se comprobó con `cargo test -p tivirust-m3u` y `tools/fixtures/sources/verify_with_parser.py` sobre el toolchain fijado.

## 3. Generación y verificación

Requisitos: Python 3 (biblioteca estándar) y, solo para streams, `ffmpeg`/`ffprobe` en `PATH`. No se instala nada y no se usa la red.

```bash
# Desde la raíz del repositorio
python3 tools/fixtures/generate.py all       # genera todo y luego verifica (incluye determinismo)
python3 tools/fixtures/generate.py generate  # solo genera y autovalida
python3 tools/fixtures/generate.py verify    # solo verifica salidas existentes + determinismo
python3 tools/fixtures/generate.py clean     # borra tools/fixtures/out (solo salidas generadas)
python3 tools/fixtures/generate.py list      # áreas y conteos de cabecera
```

El entrypoint común ejecuta los generadores de cada área (`tools/fixtures/<área>/generate.py`) en orden fijo, valida los conteos de cabecera y escribe un manifiesto agregado. Cada área se puede ejecutar por separado:

```bash
python3 tools/fixtures/streams/generate.py --out tools/fixtures/out/streams
python3 tools/fixtures/guide/generate.py --check
python3 tools/fixtures/sources/generate.py --check
```

- **Salida por defecto:** `tools/fixtures/out/<área>/`, ignorada por Git. Nunca se versiona: se regenera.
- **`--out-root DIR`** en el entrypoint (o `--out DIR` en cada área) permite generar en otro directorio, por ejemplo para comparar dos generaciones.
- **`--check`** de cada área valida las salidas existentes y, además, regenera en un directorio temporal y compara SHA-256 para demostrar determinismo; no reescribe la salida.
- **`verify`** equivale a `--check` en todas las áreas; cuando están las tres, comprueba además que el manifiesto agregado `out/manifest.json` coincide con los manifiestos de área.
- **`clean`** solo borra `<out-root>/<área>/` si contiene un `manifest.json` reconocido para esa área (`area` esperado; en `sources`, cuyo manifiesto schema 1 no lleva `area`, se identifica por `generator: tools/fixtures/sources/generate.py` y su lista `artifacts`) y el agregado si tiene `area: "all"`; si no, deja el directorio intacto y termina con error. No sigue enlaces simbólicos. Así `clean --out-root` no puede arrasar un directorio ajeno que casualmente tenga `streams/`.
- **Sin red:** los generadores no descargan nada. El servidor de loopback de streams sirve los escenarios estáticos S01–S19 y S21–S26 (no solo los de error; S20 es DNS `.invalid`) y se arranca a mano; escucha únicamente en `127.0.0.1`. Para alcanzarlo desde un emulador/TV hay que crear un puente `adb reverse` (sección 7).

Flujo reproducible desde estado limpio:

```bash
python3 tools/fixtures/generate.py clean
python3 tools/fixtures/generate.py all
python3 tools/fixtures/generate.py verify       # segunda pasada: no reescribe out
```

`all` y `verify` imprimen un resumen con los conteos y el `manifest_sha256` de cada área; el manifiesto agregado `tools/fixtures/out/manifest.json` contiene los mismos hashes. Esos valores son los que deben citar AG-002 y AG-004 (sección 7).

| Comprobación de cabecera | Valor esperado | Dónde se valida |
|---|---|---|
| Escenarios de stream | 26 (IDs únicos `S01`–`S26`: 20 jugables + 4 de error + 2 de recuperación) | `streams/generate.py --check` y entrypoint |
| Canales de guía | 3.000 | `guide/generate.py --check` y entrypoint |
| Programas de guía | 50.000 | `guide/generate.py --check` y entrypoint |
| Semilla | fija por área (streams y guide: `20261224`; sources no usa azar) | `out/<área>/manifest.json` |
| Determinismo | salida byte a byte idéntica en dos generaciones | `--check` de cada área y `verify` |

## 4. Inventario de datos

Las salidas viven en `tools/fixtures/out/` y están ignoradas. La fuente de verdad de detalles, recetas y columnas es el README de cada área; aquí se resume el contrato.

### 4.1 Streams — 26 escenarios sintéticos (20 jugables + 6 de error/recuperación)

- **README:** [`tools/fixtures/streams/README.md`](../tools/fixtures/streams/README.md)
- **Generador:** `tools/fixtures/streams/generate.py` (ffmpeg/ffprobe + Python estándar).
- **Semilla:** `20261224` (registrada en `out/streams/manifest.json`).
- **Conteo:** exactamente 26 escenarios: **20 jugables** (S01–S14 + S21–S26), **4 de error** (`S15`, `S16`, `S17`, `S20`) y **2 de recuperación** (`S18`, `S19`). La ampliación de 14 a 20 jugables es **QA-02** de la ola 2; S15–S20 siguen aparte. La matriz versionada está en `tools/fixtures/streams/scenarios.json` y en el README; las salidas generadas incluyen `out/streams/scenarios.json`, manifiesto y medios.
- **Cobertura:** HLS live y HLS VOD (TS, fMP4/CMAF y másters ABR), MPEG-TS progresivo, VOD MP4 faststart y catch-up; 1080p, 4K, 720p y un caso 1080p50; audio AAC estéreo, AAC 5.1, AC-3 5.1 y MP2; subtítulos WebVTT in-band, `mov_text` y sidecar SRT/WebVTT; errores HTTP 404, playlist malformada, timeout/stall y DNS `.invalid`; fallo transitorio 503×3→200 y caída a mitad de stream con reintento. **S21–S26 (ola 2):** HLS VOD fMP4 H.264/AAC, TS progresivo H.264/AAC, HLS live ABR 1080p+720p H.264/AAC sin `ENDLIST` (3×4 s por variante), HLS VOD HEVC Main 8 bits + AAC 5.1, MP4 faststart 1080p H.264 + AAC 5.1 y MP4 faststart 720p H.264 + AAC estéreo + `mov_text`. S21–S26 no usan AC-3 ni MP2 (códecs con decodificador en el emulador D05). La tabla de los 26 escenarios, con resultado esperado y modo de fallo, está en el README de streams.
- **Servidor de loopback:** `tools/fixtures/streams/serve.py` sirve las salidas y los endpoints de fallo deterministas en `127.0.0.1:8765` (configurable). Lo usan **todos** los escenarios salvo S20: S01–S19 y S21–S26 (los 20 jugables y los de error/recuperación con loopback); nunca se arranca durante la generación. En un emulador o TV, `127.0.0.1` es el propio dispositivo: hace falta `adb reverse tcp:8765 tcp:8765` en el host para que ese puerto llegue al servidor (ver §7; en la ola 2 se usa con el emulador D05, que no es una TV real, y la evidencia de reproducción se registra en [docs/spikes/playback.md](spikes/playback.md)). Consulta el README para las rutas exactas.
- **Naturaleza de los medios:** clips cortos 100 % sintéticos (patrones de vídeo `lavfi`, audio sintetizado y subtítulos inventados), pensados como prueba de formato. La validación del host incluye 46 llamadas a `ffprobe` y 66 decodificaciones software con `ffmpeg -f null` (45 `.ts`, 6 `.mp4` VOD y 15 playlists HLS VOD); eso acredita el archivo, no el decodificador de un dispositivo ni Media3. Las recetas del README indican cómo alargar/loopear para la sesión de una hora de AG-002. Los resultados esperados de error/recuperación son **hipótesis de diseño** hasta que se midan con Media3; la evidencia de la ola 2 se registra en [docs/spikes/playback.md](spikes/playback.md).
- **No verificado:** reproducción real, estabilidad de 1 h, soporte de códecs en una TV real, semántica de catch-up de un proveedor real (el esquema es sintético) ni comportamiento de Media3 ante los fallos inyectados. La evidencia de emulador de la ola 2 (D05, no TV real) está en [docs/spikes/playback.md](spikes/playback.md) y no se declara estabilidad de 1 h sin ejecuciones identificadas.

### 4.2 Guía / EPG — 3.000 canales y 50.000 programas

- **README:** [`tools/fixtures/guide/README.md`](../tools/fixtures/guide/README.md)
- **Generador:** `tools/fixtures/guide/generate.py` (solo Python estándar).
- **Semilla:** `20261224` (registrada en `out/guide/manifest.json`).
- **Conteo:** exactamente 3.000 canales y 50.000 programas. `guide.xml.gz` (XMLTV gzip) y `lineup.m3u` (3.000 canales) se generan juntos y se cruzan por `tvg-id`; el manifiesto y la cobertura quedan en `out/guide/`.
- **Cobertura:** ventana `2026-10-22T00:00:00Z`–`2026-10-29T00:00:00Z` anclada a `reference_time=2026-10-24T18:17:00Z` (no al reloj), con transición DST `2026-10-25T01:00:00Z`, offsets numéricos explícitos, `Europe/Madrid`/`Atlantic/Canary`/UTC, 2.880 canales con EPG y 120 sin EPG, 717 huecos, 300 títulos largos con Unicode y programas pasados/actuales/futuros respecto a la referencia. El desglose completo está en el README y en `out/guide/manifest.json`.
- **Formato:** XMLTV 1.0 UTF-8 válido y gzip determinista (`mtime=0`, sin nombre embebido); M3U compatible con la gramática del parser actual. No se versiona el dataset completo.
- **No verificado:** el futuro parser XMLTV (aún no existe), el almacenamiento/índices de AG-004 ni la UI de guía, D-pad o rendimiento de producto; la ola 2 solo midió un prototipo de guía en emulador ([ui-shell.md](spikes/ui-shell.md), [guide-scale.md](spikes/guide-scale.md)), no en TV real ni con la app de producto. Las fechas y textos son inventados; no es una EPG de proveedor.

### 4.3 Fuentes — M3U y Xtream sintéticos

- **README y contrato:** [`tools/fixtures/sources/README.md`](../tools/fixtures/sources/README.md)
- **Generador:** `tools/fixtures/sources/generate.py` (solo Python estándar).
- **Semilla:** no aplica (sin azar); los fixtures versionados son la entrada determinista y el manifiesto registra sus hashes.
- **Conteos:** 13 fixtures M3U válidos (35 canales), 21 inválidos y 17 ficheros Xtream (11 endpoints/acciones) que producen 3 derivados en `out/sources/`.
- **Contenido:** fixtures M3U pequeños y versionados (casos válidos y casos inválidos con error y línea esperados) y un conjunto JSON de respuestas tipo Xtream (`player_api.php`) coherente entre sí. Hosts `.invalid`/`.test`; marcadores de credenciales explícitamente sintéticos y no secretos. El `.gitignore` anidado re-incluye solo los `.m3u`/`.m3u8` pequeños de `sources/`; el resto del repo sigue bloqueando listas reales.
- **Coherencia con el parser actual:** los M3U válidos se comprueban contra `tivirust_m3u` (sin modificar la crate; ver README para el harness opcional) y los inválidos contra el `M3uErrorKind`/línea esperados. El parser **no** modela catch-up, pistas de audio/subtítulos, VOD/series ni valida dominios: se documenta como limitación, no se parchea.
- **Xtream:** contrato sintético propuesto para el futuro adaptador (issue [#13](https://github.com/skttbv/TiviRust/issues/13)); **no** existe adaptador ni se ha validado contra un proveedor real. Xtream no es un estándar único; las variantes quedan documentadas como abiertas.

### 4.4 Salida de referencia de la última ejecución local

Ejecución de la ola 2 (2026-12-25) en el host de §2.1 (macOS arm64, Python 3.10.2, ffmpeg/ffprobe 8.0.1), con las salidas ignoradas por Git y evidencia en `local/wave2-playback/notes-fixtures-ext/` (ignorada):

- `python3 tools/fixtures/generate.py clean && python3 tools/fixtures/generate.py all` → código 0 en ~101 s; `python3 tools/fixtures/generate.py verify` posterior → código 0 en ~82 s (medidos con `date +%s`; incluyen las tres áreas). `python3 tools/fixtures/streams/generate.py --check` en solitario → código 0 en ~30,5 s (y ~35,3 s `generate` en solitario).
- Segunda generación completa con `--out-root local/wave2-playback/notes-fixtures-ext/out2` → `diff -rq` sin diferencias (98 ficheros: 91 de streams + 3 de guide + 3 de sources + agregado) y mismo `manifest_sha256` agregado.
- La generación de streams reporta 26 escenarios (20 jugables, 4 de error, 2 de recuperación), 90 artefactos, 84.724.026 B, 46 llamadas `ffprobe` y 66 decodificaciones `ffmpeg`; `out/streams/manifest.json` ocupa 16.130 B. El servidor de loopback se probó con `curl` en un puerto de loopback: `/__health` con `scenarios: 26`, estáticos nuevos, `Range`/206 y fallos S15–S19 (404, 503×3→200, stall y truncado); el planificador de fallos se valida además sin arrancar el servidor.
- `cargo test -p tivirust-m3u` (toolchain fijado 1.98.1) → 40 tests + 2 doctests OK. `python3 tools/fixtures/sources/verify_with_parser.py` → 13/13 M3U válidos (35 canales) y 21/21 inválidos contra el parser Rust real (`rustc 1.98.1`).
- La evidencia de reproducción de la ola 2 (harness Media3 en el emulador D05, no TV real) no forma parte de esta ejecución de escritorio: se registra en [docs/spikes/playback.md](spikes/playback.md).

| Manifiesto / artefacto | SHA-256 |
|---|---|
| `out/streams/manifest.json` | `d7cd14cadcb837a31b260068e71ef48639e669df168855009e5825f38ae24b82` |
| `out/guide/manifest.json` | `4c6fbcf26c8f2a8a4189c3d1166b84d568975016c7c84262228315c51aa06716` |
| `out/sources/manifest.json` | `d9e509e91a427514e3886cf3b8571b0ead704d8578da51bb33549780e25f8d66` |
| `out/manifest.json` (agregado) | `35537a76327c837d22ebf4ce9a08528f2b15ff51b1046a3a9b71c4a4166e6d78` |
| `out/guide/guide.xml.gz` | `f3c43be22207650fef20b2945c37c55ddfd7d561f8ed6bcf4948d69493b8ad5d` |
| `out/guide/lineup.m3u` | `84af806e3c6c1e0184bdaf7aa211a9cbf5265f698208727a55211fbbaa5ddca2` |
| `out/sources/expected_m3u.json` | `34baf7dbb69c2514bfae7df858e0dba4f39e4e3d5aaf07aa13b37143cde46890` |
| `out/sources/xtream_summary.json` | `eccd8d8445e3e0e8bbdfd543c7b2124de7dcb630162a0056fff61addd0605cf3` |

Estos hashes corresponden a la ejecución de referencia y cambian si cambia un generador o la build de ffmpeg/zlib; los vigentes se obtienen con `verify` y de los manifiestos (`out/manifest.json` incluye `manifest_sha256` por área; ocupa 2.757 B). Tamaños: streams 90 artefactos + manifiesto (84.724.026 B de artefactos; manifiesto 16.130 B; 91 archivos en total, 84.740.156 B); guide `guide.xml.gz` 880.804 B y `lineup.m3u` 634.117 B; sources 3 derivados (43.275 B).

## 5. Matriz de dispositivos

La matriz registra **disponibilidad y acceso**. D01/D02 están confirmados por el owner y se usaron en la sesión AG-011 del 2026-12-26; el protocolo de validación está en [plans/tv-real-validation.md](plans/tv-real-validation.md) y los resultados en [docs/spikes/tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md). D03 no se confirmó. Estados:

- **disponible:** presente y accesible en el entorno actual; no implica que se haya ejecutado una prueba.
- **por confirmar:** necesario para el plan de QA, pero el owner aún no ha confirmado modelo, especificaciones o acceso. No se inventan valores.
- **no disponible:** no existe en el entorno actual.

| ID | Tipo | Fabricante | Modelo | Android | ABI | Pantalla | Red | Responsable de acceso | Estado |
|---|---|---|---|---|---|---|---|---|---|
| D01 | TV real (Android TV integrado, gama media/baja, 1080p) | TCL | `Smart TV` (`G07`; `ro.product.name=G07_4K_GB_NF`) | 11 (API 30) | `armeabi-v7a` (abilist `armeabi-v7a,armeabi`; 32 bits) | 1920×1080, 320 dpi (≈960×540 dp), 60 Hz | Wi-Fi (`wlan0`; `wifi_on=1`) | owner (@skttbv) | **disponible y usada 2026-12-26** — adb por red autorizado; mando físico del owner; 2 GB RAM, `heapgrowthlimit=192m`. **Guía: OOM 3/3**; smoke playback: 13 `PLAYED_TO_END` A/V + S01 live; límites S07/S02/S23/S05/S08/S26 (ver anexo) |
| D02 | TV real (caja Android TV, gama alta, 4K; misma pantalla que D01 por HDMI) | NVIDIA | `SHIELD Android TV` (`darcy`) | 11 (API 30) | `arm64-v8a` (abilist `arm64-v8a,armeabi-v7a,armeabi`) | Panel 3840×2160, 320 dpi; override `wm size` 1920×1080 (≈960×540 dp); `screencap` 3840×2160 | Wi-Fi (`wlan0`; `wifi_on=1`) | owner (@skttbv) | **disponible y usada 2026-12-26** — adb por red autorizado; mando físico `NVIDIA SHIELD Remote`; 3 GB RAM, `heapgrowthlimit=192m`. **Guía: funcional con mando**; **playback: smoke 20/20 A/V**; **1 h: 0/20 válidos; 18/20 NO demostrado** (S03/S04 inválidos por suspensión del host; S05 detenido por el owner; S01 live 14,6 s por borde live; reintento con `EXT-X-START` no ejecutado; techo estático 17/20) |
| D03 | No confirmado / no usado | — | — | — | — | — | — | owner (@skttbv) | **no confirmado** — no se usó ni se inventó sustituto; D04–D07 no se tocan |
| D04 | Emulador de teléfono Android (**no es Android TV**) | n/a (AVD genérico) | `Medium_Phone_API_35` | 15 (API 35) | `arm64-v8a` | 1080×2400, 420 dpi | virtual del emulador (no iniciada) | owner (@skttbv) | **disponible** como AVD local; no iniciado ni usado; `hw.dPad=no`; no cuenta para la matriz de TV |
| D05 | Emulador de teléfono Android con perfil TV (**no es Android TV ni TV real**) | n/a (emulador) | AVD `TiviRust_TV_35_B` (`emulator-5556`) | 15 (API 35), `google_apis` | `arm64-v8a` | 1920×1080, 320 dpi | virtual del emulador (loopback + `adb reverse` al host); 4 vCPU, ~2 GB RAM | owner (@skttbv) | **disponible** — usado en la ola 2 para el harness Media3; la evidencia se registra en [docs/spikes/playback.md](spikes/playback.md) |
| D06 | Emulador de teléfono Android con perfil TV (**no es Android TV ni TV real**) | n/a (emulador) | AVD `TiviRust_TV_35` (`emulator-5554`) | 15 (API 35) | `arm64-v8a` | 1920×1080, 320 dpi | virtual del emulador | owner (@skttbv) | **disponible** — usado en la ola 2 para el prototipo de shell de UI y la guía a escala; evidencia en [docs/spikes/ui-shell.md](spikes/ui-shell.md) y [docs/spikes/guide-scale.md](spikes/guide-scale.md) |
| D07 | Emulador de teléfono Android con perfil TV (**no es Android TV ni TV real**) | n/a (emulador) | AVD no documentado (`emulator-5558`) | 15 (API 35), `google_apis` | `arm64-v8a` | 1920×1080, 320 dpi | virtual del emulador | owner (@skttbv) | **disponible** — usado en la ola 2 para los spikes de FFI y de empaquetado; evidencia en [docs/spikes/ffi-boundary.md](spikes/ffi-boundary.md) y [docs/spikes/packaging.md](spikes/packaging.md) |

Notas de uso:

- **D01/D02 son TV reales** confirmadas por el owner el 2026-12-26 y usadas en la sesión AG-011; **D03 no se confirmó** y no se usó. D01 (TCL, `armeabi-v7a`, 2 GB) y D02 (NVIDIA Shield, `arm64-v8a`, 3 GB) son dispositivos Android TV reales distintos pero **comparten un solo panel TV**: la Shield se conecta por HDMI a la TCL; las pruebas se hicieron en serie. Para el criterio de Fase 1 «dos TV reales de gama distinta» esto da dos dispositivos reales, no dos paneles independientes; se documenta como límite. La guía solo pudo ejecutarse en D02 (D01: OOM del prototipo); los intentos de 1 h se hicieron solo en D02 y **0/20 fueron válidos**: el 18/20 a 1 h **no está demostrado**.
- **D05**, **D06** y **D07** son emuladores de teléfono Android con perfil TV usados en la ola 2 (D05: harness Media3, `emulator-5556`; D06: shell de UI y guía a escala, `emulator-5554`; D07: FFI y empaquetado, `emulator-5558`). **No son Android TV ni una TV real** (no miden overscan, legibilidad a distancia, mando físico, TalkBack ni gama media real) y no sustituyen a D01/D02. No se usaron en esta sesión.
- **Datos exactos de D01/D02** (modelo, Android/API, ABI, pantalla, red, acceso, RAM/heap, decodificadores): [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md) §1. No se publican seriales, IP, MAC ni SSID.
- Un resultado en D04, si se llegara a usar para desarrollo, debe etiquetarse como **emulador de teléfono** y no puede contar para los criterios de Android TV, D-pad ni sofá.
- Un resultado en D05, D06 o D07 debe etiquetarse como **emulador Android con perfil TV (no TV real)**. D05 corresponde al harness Media3 ([docs/spikes/playback.md](spikes/playback.md)); D06 al prototipo de shell de UI y guía a escala ([docs/spikes/ui-shell.md](spikes/ui-shell.md), [docs/spikes/guide-scale.md](spikes/guide-scale.md)); D07 a FFI y empaquetado ([docs/spikes/ffi-boundary.md](spikes/ffi-boundary.md), [docs/spikes/packaging.md](spikes/packaging.md)). Este documento solo describe disponibilidad y contrato.
- El host macOS del agente no es un dispositivo objetivo: solo ejecuta generación y validaciones de escritorio.

### 5.1 Qué evidencia desbloquea cada criterio (estado a 2026-12-26)

Ninguna ejecución en emulador desbloquea por sí sola un criterio que exija TV real, ejecuciones de 1 h o build de producto. La sesión de TV real se ejecutó el 2026-12-26 en D01/D02 con el [runbook](plans/tv-real-validation.md) y su evidencia está en [docs/spikes/tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md); el estado por criterio, en [roadmap.md](roadmap.md). **El gate sigue NO cerrado y la recomendación de la sesión es HOLD.**

| Criterio / decisión | Evidencia que lo desbloquea | Dónde se registra | Estado a 2026-12-26 |
|---|---|---|---|
| **18/20 jugables aguantando 1 h** (AG-002, [#2](https://github.com/skttbv/TiviRust/issues/2)) | Ejecuciones de 1 h **identificadas** (build, TV real, duración real ≥ 3.600 s, `manifest_sha256`, fecha) de al menos 18 de los 20 jugables (S01–S14 + S21–S26); S15–S20 aparte y nunca como éxitos; fallos diagnosticados. Con la matriz estática, 17 jugables son repetibles en bucle y S01/S02/S23 agotan su ventana finita: hacen falta fuentes live continuas o una decisión explícita del owner sobre matriz/criterio. | [#29](https://github.com/skttbv/TiviRust/issues/29), [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md), [roadmap](roadmap.md), [#2](https://github.com/skttbv/TiviRust/issues/2). | **NO demostrado — 0/20 ejecuciones válidas de 1 h.** D02 smoke: **20/20 A/V** (17 `PLAYED_TO_END` + S01/S02/S23 `PLAYED_LIVE_WINDOW`) y **6/6** error/recuperación; S15–S20 aparte. Intentos de 1 h inválidos: S03 (41m47s) y S04 (44,2 s) por **suspensión del host** (Clamshell Sleep); S05 detenido por el owner; S01 live falló a los 14,6 s por el borde live y el reintento con `EXT-X-START` (aprobado) no se ejecutó. Sin extensión S01, techo estático 17/20. D01 no es apta (13 `PLAYED_TO_END` A/V; S07/S02/S23/S05/S08/S26 con límites). **Falta repetir con host sin suspensión y TV sin interrupciones, o decisión explícita del owner sobre el criterio.** No implica cierre del gate. |
| **Guía 3.000/50.000 usable con mando en dispositivo real** (AG-004, [#3](https://github.com/skttbv/TiviRust/issues/3)) | Guía 3.000/50.000 navegable con **mando físico** en TV real D01/D02, foco visible, predecible y restaurable, sin P0/P1; evidencia de arranque, foco, scroll/jank, memoria, overscan y legibilidad; D-03 validado o ajustado. | [#29](https://github.com/skttbv/TiviRust/issues/29), runbook de TV real, [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md), §5 de este documento, [roadmap](roadmap.md), [#3](https://github.com/skttbv/TiviRust/issues/3). | **Parcial — D02 sí, D01 no.** D02: prototipo debug funcional con mando físico (D-pad/OK/Back/MENÚ/long-press/búsqueda/ajustes/Detalle; 3.000/50.000; legibilidad percibida como correcta a 1,0× y sin recortes según el owner; márgenes demasiado amplios; frío 5,4–5,5 s; `gfxinfo` físico 41,46 % janky; acceso/rendimiento no concluyentes). D01: **FAIL P1** por `OutOfMemoryError` 3/3 al generar 3.000/50.000 en memoria (2 GB, 32 bits, heap 192 MiB). **D-03 no se congela; gama media pendiente.** |
| **ADR-0002 y shell de UI** | Condición 1: TV real con mando físico (D-pad, Back, Menú, long-press, foco/memoria, bordes, overscan con recorte del 5 %, legibilidad a 2–3 m) sin P0/P1. Condición 3: TalkBack/Switch Access, escala de texto, RTL y pseudo-localización. Condiciones 2 (rendimiento release/gama media) y 5 (embalaje/SBOM de producto) no se cubren con prototipos debug; la 4 (Media3/producto) es de Fase 1. | [#29](https://github.com/skttbv/TiviRust/issues/29), runbook, [ADR-0002](adr/0002-ui-shell-spike.md), [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md), [roadmap](roadmap.md). | **Condicionada; no se promueve a «Aceptada».** Condición 1 parcial (D02 funcional, márgenes P2; D01 P1 OOM); condición 2 no (gama media/release); condición 3 no (TalkBack sin nodos enfocables, 1,3×/2,0× rotos, RTL no reflejado); 4–5 de Fase 1. Recomendación: mantener condicionada y revisar con el owner si se reabre; **sin cambio de estado en la ADR**. |
| **ADR de UI aceptada, alcance Must/Should/Won't cerrado y Fase 1 planificada** | Cierre formal en AG-010 con la propuesta de [plan de Fase 1](plans/phase-1.md) §2, la evidencia de TV real y la decisión del owner; estado de ADR-0002 resuelto. | [#7](https://github.com/skttbv/TiviRust/issues/7), [plan de Fase 1](plans/phase-1.md), [roadmap](roadmap.md), [backlog](agents/backlog.md). | **Parcial / abierto** — AG-010 abierto y gate **NO cerrado**; plan/runbook preparados; Must/Should/Won't propuesto. Recomendación de esta sesión: **HOLD**, no abrir Fase 1. |
| **Build reproducible y APK por ABI** | Para el gate: revisión por AG-010 de la evidencia disponible (spike por ABI reproducible, firma de desarrollo, `armeabi-v7a` sin ejecutar). Para producto/Fase 1: build reproducible de las dos ABI en CI, firma para QA, SBOM y avisos. Un APK de spike no es un APK de producto. | [packaging.md](spikes/packaging.md), [APK-SBOM](compliance/sbom/APK-SBOM.md), [roadmap](roadmap.md); producto en Fase 1 [#36](https://github.com/skttbv/TiviRust/issues/36). | **Parcial — solo spike**; build/SBOM de producto pendientes (Fase 1 #36, bloqueada). |
| **Licencias y procedencia revisadas; SBOM** | Revisión de ingeniería con límites, inventario/avisos/asset register al día, SBOM inicial reproducible y SBOM de producto validado, `NOTICE`/avisos de release y revisión legal profesional (`GOV-04`) antes de la primera release; altas fuera de ADR-0004 con aprobación del owner. | [docs/compliance/](compliance/README.md), CI `SBOM`, [#8](https://github.com/skttbv/TiviRust/issues/8), [#36](https://github.com/skttbv/TiviRust/issues/36), [roadmap](roadmap.md). | **Parcial** — revisión de ingeniería, SBOM raíz y SBOM del APK del spike; ruleset `Proteger main` configurado; faltan SBOM de producto, revisión legal y marca. |
| **TalkBack, escala de texto, RTL, overscan, 4K y gama media** | Pruebas en TV real D01/D02 con mando físico y ajustes reales: TalkBack/Switch Access si la TV lo permite, `font_scale` 1,3–2,0, RTL forzado, modo de imagen (overscan), legibilidad a 2–3 m, 4K si D02 es 4K; registrar como verificado o como límite explícito. | [#29](https://github.com/skttbv/TiviRust/issues/29), [runbook de TV real](plans/tv-real-validation.md), [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md), §5 de este documento, [qa-checklist](design/qa-checklist.md). | **Parcial / no cumple en accesibilidad.** D02: legibilidad correcta y **sin recortes** según el owner (modo de imagen/distancia/overscan no medidos); **márgenes demasiado amplios** (Normal y Amplios); TalkBack enlazado pero **sin nodos enfocables** (`focusable=false`); 1,3× trunca y 2,0× rompe/recorta; RTL forzado no se refleja; Switch Access y pseudo-localización no probados; **4K UI no verificado** (override 1920×1080; sí 4K de vídeo en playback). D01: guía no ejecutable (OOM); gama media **no validada**. |
| **Spec visual revisada y compatible con el shell (ADR-0004)** | Aprobación del owner y contraste en TV real con desviaciones registradas; no implica paridad visual ni identidad de marca. | [visual-spec.md](visual-spec.md), [design/](design/), [#29](https://github.com/skttbv/TiviRust/issues/29), [#37](https://github.com/skttbv/TiviRust/issues/37). | **Cumplido en lo documental** (aprobada el 2026-12-25); D02 aporta evidencia funcional y de legibilidad del prototipo, no paridad visual medida; márgenes percibidos como demasiado amplios; marca (`VIS-05`) antes de release. |
| **DVR y PiP** | No es criterio de salida del MVP ni del gate; AG-005 pospuesta a Fase 2/Fase 3. | [roadmap](roadmap.md), [#5](https://github.com/skttbv/TiviRust/issues/5)/[#6](https://github.com/skttbv/TiviRust/issues/6), [decisions](decisions/2026-12-25-continuacion-fase-0.md). | **Fuera del MVP; pospuesto.** |

## 6. Formato de evidencia

Toda evidencia de reproducción, UI o rendimiento debe poder reproducirse y distinguir lo verificado de lo no verificado. Usa esta ficha (o una tabla equivalente) por ejecución y enlázala desde el issue/PR:

> Para la **sesión de TV real** (D01/D02/D03), el protocolo, las matrices por sesión y la recogida de evidencia están en [docs/plans/tv-real-validation.md](plans/tv-real-validation.md); esta sección fija la ficha común. Un emulador no se etiqueta como TV real y S15–S20 no se cuentan como éxitos del 18/20.

```text
### <ID> · <dataset/escenario> · <dispositivo>
- Tarea / PR: AG-XXX (#N)
- Dataset: <streams|guide>@<seed> · manifest_sha256=<sha256> · escenario=<S01…S26> / <ventana>
- Tipo de dispositivo: TV real | emulador Android TV | emulador Android con perfil TV (no es TV real) | emulador de teléfono (no válido para TV) | escritorio
- Fabricante / modelo / ID: <D01…D07 o datos confirmados>
- Android / API: <versión> (<API>)
- ABI: <arm64-v8a | armeabi-v7a | x86_64>
- Pantalla: <resolución, densidad, overscan>
- Red: <Ethernet | Wi-Fi | virtual> · servidor <loopback>:<puerto>
- Build: <commit/PR, versión, SHA-256 del APK si existe>
- Duración: <mm:ss o 1 h>
- Carga: <dataset y escenario, semilla>
- Resultado: PASS | FAIL | BLOCKED | no verificado
- Métricas: <primer frame, frames perdidos, memoria, CPU, etc. si aplica>
- Evidencia saneada: <ruta o enlace al log/captura sin datos reales>
- Limitaciones: <lo que no cubre esta ejecución>
```

Reglas:

- **Dispositivo real vs. emulador:** indica siempre el tipo exacto. Un emulador de móvil no es Android TV; un emulador no demuestra el comportamiento de una TV real.
- **Datos:** cita el dataset, la semilla, el escenario y el `manifest_sha256`; no pegues el dataset generado ni lo commitas.
- **No maquilles:** si no se ejecutó, escribe «no verificado» y por qué. No se puede declarar un umbral agregado sin ejecuciones identificadas, build, dispositivo y duración; documenta la causa de cada fallo. La matriz de streams tiene 20 jugables (S01–S14 + S21–S26) y 6 de error/recuperación aparte (S15–S20): **el criterio «18/20» solo se mide sobre los 20 jugables y no se obtiene contando S15–S20 como éxitos** (ver la nota de §7).
- **Fechas:** registra la fecha de la ejecución. El generador de guía usa un `reference_time` fijo, no el reloj: si el consumidor usa otro «ahora», decláralo.
- **Saneado:** solo URLs `.invalid`/`.test` o loopback; sin tokens, credenciales, seriales de dispositivo, MAC, rutas personales ni datos de usuario; logs y capturas saneados. Nada de capturas de TiviMate en `docs/`.
- **Procedencia:** si usas material de referencia de TiviMate para una comparación, indícalo como referencia y no lo incorpores como asset (véase [`tivimate-reference.md`](tivimate-reference.md)). Para esta tarea de infraestructura no aplica comparación de paridad.

## 7. Cómo referencian los datasets AG-002 y AG-004

Contrato común: **dataset + semilla + `manifest_sha256` + escenario/ventana**. Los generadores son la fuente de verdad; las salidas se regeneran, no se copian al repo.

- **AG-002 (Media3, [#2](https://github.com/skttbv/TiviRust/issues/2))**
  1. Genera y verifica streams: `python3 tools/fixtures/generate.py generate streams` y `python3 tools/fixtures/generate.py verify streams`.
  2. Arranca el servidor de loopback de streams en el host (`tools/fixtures/streams/serve.py`, ver su README) y usa las URLs de `tools/fixtures/out/streams/scenarios.json`. En un emulador/TV, `127.0.0.1:8765` apunta al propio dispositivo: antes de reproducir ejecuta `adb reverse tcp:8765 tcp:8765` en el host (y compruébalo con `adb reverse --list`) para que el loopback del dispositivo llegue al servidor del host. Si el puerto cambia, invierte el mismo puerto. En la ola 2 el puente se usa con el emulador D05 (no es una TV real); su evidencia se registra en [docs/spikes/playback.md](spikes/playback.md). La alternativa `10.0.2.2` solo existe en algunos emuladores y exigiría reescribir las URLs de la matriz; no está soportada.
  3. Identifica cada resultado con el ID de escenario (`S01`–`S26`), el resultado esperado y el observado, la duración, el dispositivo (D01–D07 o el que confirme el owner), Android, ABI, pantalla, red y build. Separa los **20 jugables** (S01–S14 + S21–S26) de las **6 pruebas de error/recuperación** (S15–S20).
  4. Cita `out/streams/manifest.json` (o el `manifest_sha256` que imprime `verify`). Para la sesión de una hora, aplica las recetas de prolongación del README y registra la duración real; los clips por defecto son cortos. Los resultados observados de la ola 2 se registran en [docs/spikes/playback.md](spikes/playback.md).
  5. No copies los medios generados a `spikes/playback/` ni al PR: enlaza el manifiesto, la receta y el escenario.
- **AG-004 (guía/EPG, [#3](https://github.com/skttbv/TiviRust/issues/3))**
  1. Genera y verifica la guía: `python3 tools/fixtures/generate.py generate guide` y `python3 tools/fixtures/generate.py verify guide`.
  2. Usa `out/guide/guide.xml.gz` y `out/guide/lineup.m3u` (3.000 canales / 50.000 programas). Cita `seed`, `reference_time`, ventana y `manifest_sha256` en la evidencia; documenta la cobertura DST/huecos/canales sin EPG.
  3. No se versiona el XMLTV gzip ni el M3U completo; se regeneran con la semilla fija. Si el escenario necesita otra ventana o «ahora», declara la desviación respecto al `reference_time` del dataset.
  4. Un cambio de semilla, esquema o ventana invalida comparaciones previas: actualiza el manifiesto, la evidencia y avisa a AG-002/AG-004.
- **Resultados de ambos PoC:** no se incluyen en este documento ni en los generadores. Se registran en sus propios `docs/spikes/…` y PR; aquí solo se define el contrato de datos y la evidencia.

> **Criterio «18/20» — decisión QA-01..03 de la ola 2 (2026-12-25; [`docs/decisions/2026-12-25-wave-2.md`](decisions/2026-12-25-wave-2.md)).** La matriz tiene 26 escenarios: **20 jugables** (S01–S14 + S21–S26) y **6 de error/recuperación aparte** (S15–S20: 4 de error y 2 de recuperación). Se mantiene el criterio «al menos 18 de 20 streams representativos abren y aguantan una hora», pero **se mide solo sobre los 20 jugables**; S15–S20 no son éxitos ni cuentan para el numerador y se reportan aparte. **No se declara «18/20 estables 1 h» sin ejecuciones identificadas** (build, dispositivo, duración real, `manifest_sha256`, fecha): la evidencia de la ola 2 —harness Media3 en el emulador D05, que no es una TV real— se registra en [docs/spikes/playback.md](spikes/playback.md), con el resultado separado en «N/20 smoke» y «M/20 1 h». Este documento solo fija el contrato de datos y no fija resultados. El [runbook de TV real](plans/tv-real-validation.md) detalla cómo medir 1 h en D01/D02, que con la matriz estática solo 17 jugables son repetibles en bucle (S01/S02/S23 agotan su ventana finita) y que superar 17/20 exige fuentes live continuas o una decisión explícita del owner.

El manifiesto agregado `tools/fixtures/out/manifest.json` (generado por `generate.py all`) reúne los `manifest_sha256` de streams, guía y fuentes; es la referencia corta para citar en un PR.

## 8. Política de saneado y clean-room

- **Hosts permitidos en datos:** `.invalid`, `.test` y loopback (`127.0.0.1`/`localhost`). Cualquier dominio, IP pública, token o URL de proveedor es un fallo de revisión. Los generadores no acceden a la red; `.invalid` no se resuelve y el servidor de streams solo escucha en loopback.
- **Medios sin URLs:** el banner SEI que libx264 incrusta en H.264 se elimina con `-bsf:v filter_units=remove_types=6` (x265 va con `info=0`); la validación de streams escanea todos los binarios y falla si aparece `http(s)://` o un marcador de banner. En texto solo se admiten URLs loopback o `.invalid`/`.test`.
- **Credenciales:** solo marcadores inventados y explícitamente no secretos (por ejemplo `synthetic_user_ag009` / `synthetic-pass-not-a-secret`); no son válidos en ninguna parte y no deben sustituirse por valores reales. Nunca se imprimen URLs completas con credenciales en logs o evidencia.
- **Contenido:** vídeo/audio generados localmente con `lavfi` y subtítulos inventados; sin clips, listas, EPG, fuentes, iconos ni assets de TiviMate, proveedores o terceros. Sin contenido real ni `INFORME_*`; los informes internos y análisis de costes no se leen ni se enlazan.
- **Datos de usuario:** nada de listas reales, backups `.tmb`, cuentas, tokens, capturas con datos personales, seriales, MAC ni rutas personales.
- **Git:** `tools/fixtures/out/` y `tools/fixtures/**/__pycache__/` están ignorados. El `.gitignore` raíz bloquea `*.m3u`/`*.m3u8`; solo el `.gitignore` anidado de `tools/fixtures` re-incluye `sources/fixtures/m3u/**` (los fixtures pequeños y revisados), no cualquier lista que se deje en `sources/`. No se usa `git add -f` para saltarse esa política. Las salidas generadas y los binarios de medios no se commitean.
- **Si aparece material sospechoso o un secreto:** no se publica en un issue; sigue [`SECURITY.md`](../SECURITY.md) y [`clean-room.md`](clean-room.md).

## 9. Limitaciones conocidas

- **TV real (sesión parcial del 2026-12-26):** D01 (TCL, Android 11/API 30, `armeabi-v7a`, 2 GB) y D02 (NVIDIA Shield, Android 11/API 30, `arm64-v8a`, 3 GB; misma pantalla que D01 por HDMI) son TV reales confirmadas y usadas. **D03 no se confirmó**. D02: guía 3.000/50.000 funcional con mando físico en prototipo debug (márgenes demasiado amplios; jank/arranque no de release; accesibilidad no cumplida: TalkBack sin nodos enfocables, 1,3×/2,0× y RTL no aptos); playback **smoke 20/20 A/V** y **6/6 error/recuperación**; **1 h: 0/20 válidos; 18/20 NO demostrado** (S03/S04 inválidos por suspensión del host; S05 detenido por el owner; S01 live 14,6 s por borde live; reintento con `EXT-X-START` no ejecutado). **D01: la guía no arranca por `OutOfMemoryError` 3/3 al generar 3.000/50.000 en memoria** (gama media/32 bits, heap 192 MiB); playback smoke 13 `PLAYED_TO_END` A/V + S01 live, con S07 (MP2), S02/S23 y S05/S08/S26 sin primer frame de vídeo. **Gate NO cerrado; recomendación HOLD; ADR-0002 sin cambio de estado.** Detalle y límites en [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md).
- **TV real: límites y no verificado:** D01 solo se probó en playback smoke/retests (no 1 h, no guía); **D02 no tiene ninguna ejecución válida de 1 h** (los intentos se invalidaron por suspensión del host —el Mac entró en Clamshell Sleep—, borde live y parada del owner); D01 y D02 comparten panel (no son dos paneles independientes); **4K de UI no verificado** (override 1920×1080; sí 4K de vídeo en playback); overscan/modo de imagen/distancia/iluminación no medidos con sonda; TalkBack no confirmado por locución humana (solo árbol de accesibilidad); Switch Access y pseudo-localización no probados; «A/V» se basa en `first_frame` + pista de audio `supported`/`selected` + `audio_input_format`, sin audio audible ni contador de underruns; en D01 quedan S07 (MP2 `supported:false` pese a decodificador listado), S02/S23 sin vídeo (S02 intermitente; S23 2/2) y S05/S08/S26 `ENDED` sin `first_frame`. El harness de reproducción tiene `minSdk 29` (Android 10+): en una TV Android 9 no instala sin cambios; el prototipo de shell tiene `minSdk 23`. Fuentes XTREAM/M3U ofrecidas por el owner no se usaron (el harness solo admite loopback/`.invalid`/`.test` y no hay app de producto que importe XTREAM/M3U; sin credenciales en la sesión).
- **Streams:** los escenarios son clips cortos y sintéticos; los resultados esperados de error/recuperación son hipótesis hasta que se midan con Media3 (los resultados observados de la ola 2, si existen, están en [docs/spikes/playback.md](spikes/playback.md)). El esquema de catch-up es inventado (no es la API de un proveedor). La decodificación de 10 bits/HEVC/AC-3 depende del dispositivo; `ffprobe` solo demuestra que el archivo contiene lo que dice el manifiesto. El servidor de fallos es local y determinista, no simula una red real.
- **Guía:** el XMLTV es un subconjunto sintético válido sintácticamente; el parser XMLTV futuro y la UI/índices de AG-004 no existen como producto (la ola 2 midió un prototipo en emulador, no TV real: [guide-scale.md](spikes/guide-scale.md)). Las fechas, títulos y descripciones son inventados; el DST está cubierto en los datos, no verificado en un consumidor. No se valida contra un DTD/XSD externo (no se usa red).
- **Fuentes:** el contrato Xtream es una propuesta para el futuro adaptador; no se pierde de vista que Xtream no es un estándar único ni se prueba contra proveedores reales. El parser M3U actual ignora atributos `catchup*`/`tvg-chno`, no modela pistas de audio/subtítulo ni VOD/series y no valida hosts; estas limitaciones se documentan, no se cambian aquí.
- **Determinismo:** byte a byte en el mismo host y versiones de herramientas. La salida de vídeo depende de `ffmpeg`/`libx264`/`libx265` (versión registrada en el manifiesto de streams); otra versión puede cambiar los bytes. El gzip de la guía es determinista con `mtime=0`.
- **Matriz:** D01/D02 quedan registrados con los datos observados del owner y del dispositivo (modelo/Android/ABI/pantalla/red en §5 y en [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md)); no se publican seriales, IP, MAC ni SSID. D03 no confirmado. D05–D07 registran los datos observados de los emuladores de la ola 2, que no son una TV real y no se usaron en esta sesión.
- **Criterio 18/20 de AG-002:** resuelto en QA-01..03 (nota en §7): 20 jugables (S01–S14 + S21–S26) y 6 de error/recuperación aparte; el 18/20 se mide solo sobre los 20 jugables y no se declara estable 1 h sin ejecuciones identificadas. En la ola 2 el puente `adb reverse` se usa con el emulador D05 (no TV real). Para TV real, el runbook describe el puente, la matriz de 1 h y el techo de 17/20 con la matriz estática sin fuentes live adicionales.
- **Handoff:** la sesión AG-011 actualiza `docs/agents/status.md`, `docs/agents/backlog.md`, `docs/roadmap.md`, `CHANGELOG.md` y este documento en el PR `qa/ag-011-tv-real`; el gate sigue abierto y la siguiente decisión es de AG-010/owner (ver [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md) §6–§7).

## 10. Referencias

- [`tools/fixtures/README.md`](../tools/fixtures/README.md) — inventario, comandos y enlaces a cada área.
- [`tools/fixtures/streams/README.md`](../tools/fixtures/streams/README.md) — matriz de los 26 escenarios y recetas.
- [`tools/fixtures/guide/README.md`](../tools/fixtures/guide/README.md) — diseño y cobertura de la guía.
- [`tools/fixtures/sources/README.md`](../tools/fixtures/sources/README.md) — fixtures M3U/Xtream y limitaciones del parser.
- [`AGENTS.md`](../AGENTS.md), [`clean-room.md`](clean-room.md), [`development.md`](development.md), [`tivimate-reference.md`](tivimate-reference.md).
- [docs/plans/tv-real-validation.md](plans/tv-real-validation.md) — runbook ejecutable para D01/D02 (y D03 si procede): dispositivos, build, matriz, evidencia, go/no-go y límites.
- [docs/plans/phase-1.md](plans/phase-1.md) — plan de Fase 1 (no iniciado; bloqueado por el gate) y criterios de salida mapeados a evidencia.
- [docs/roadmap.md](roadmap.md) — «Estado del gate (2026-12-26)» y criterios de salida.
- Issues: [#19](https://github.com/skttbv/TiviRust/issues/19) (AG-009), [#2](https://github.com/skttbv/TiviRust/issues/2) (AG-002), [#3](https://github.com/skttbv/TiviRust/issues/3) (AG-004), [#29](https://github.com/skttbv/TiviRust/issues/29) (AG-011, TV real), [#7](https://github.com/skttbv/TiviRust/issues/7) (AG-010, cierre del gate).
