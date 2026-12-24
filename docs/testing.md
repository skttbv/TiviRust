# Pruebas, datos sintéticos y dispositivos

**Estado:** activo · **Última revisión:** 2026-12-24 · **Tarea:** AG-009 ([#19](https://github.com/skttbv/TiviRust/issues/19))

Este documento explica cómo se generan, validan y referencian los datos sintéticos de TiviRust, cómo se registra la evidencia de pruebas y qué dispositivos existen realmente para probar. El inventario detallado de generadores, escenarios y salidas está en [`tools/fixtures/README.md`](../tools/fixtures/README.md).

> **Alcance de este documento.** Cubre generación y validación en escritorio, la matriz de dispositivos y el contrato de evidencia para los PoC. **No** verifica reproducción, UI, D-pad, DVR ni PiP. En la sesión AG-009 no hay TV real ni emulador Android TV disponibles, y todavía no existe app/APK propio: nada de lo que aparece aquí debe leerse como una prueba de reproducción.

## 1. Qué hay y qué no hay

- **Datos sintéticos:** 20 escenarios de stream (HLS, MPEG-TS progresivo, VOD y catch-up; 1080p y 4K; audio, subtítulos, error y recuperación), una guía de 3.000 canales y 50.000 programas y fixtures de M3U/Xtream. Todo se genera con semilla fija desde scripts versionados; las salidas no se versionan.
- **Verificado en esta tarea:** generación desde limpio, determinismo byte a byte, conteos exactos, XML/JSON válidos, información de `ffprobe` de los medios sintéticos, política de hosts y comprobaciones del parser M3U actual. Se ejecutó en el host de desarrollo (macOS arm64) que se describe en la sección 2.
- **No verificado:** reproducción con Media3, tiempos de primer frame, frames perdidos, memoria/CPU, estabilidad de una hora, zapping, subtítulos en pantalla, D-pad, scroll de la guía ni ningún comportamiento en TV real o emulador Android TV. No hay dispositivo conectado.
- **Fuera de alcance:** listas, EPG, URLs, cuentas o credenciales reales; informes internos y análisis de costes; material de TiviMate o de terceros. Todos los datos son inventados y usan `.invalid`, `.test` o loopback.

**Referencia TiviMate y paridad:** no aplica. Es una tarea de infraestructura de pruebas y datos sintéticos; no se consultó la app para este cambio, no se declara paridad funcional ni visual y no se ha incorporado expresión ajena. El método general está en [`tivimate-reference.md`](tivimate-reference.md) y los límites en [`clean-room.md`](clean-room.md).

## 2. Entorno comprobado (2026-12-24)

| Comprobación | Resultado observado | Consecuencia |
|---|---|---|
| Worktree / rama | `ag-009`; rama `feat/ag-009-fixtures`; base `1c04776` (`docs/tivimate-reference-path`); árbol limpio antes de empezar | El PR parte de `docs/tivimate-reference-path`; `main` está un commit por detrás |
| Host de desarrollo | macOS 27.2.1, arm64; no es un dispositivo objetivo | Solo se usa para generar y validar; no cuenta como TV |
| Python | 3.10.2 (solo biblioteca estándar) | Generadores sin dependencias externas |
| ffmpeg / ffprobe | 8.0.1; incluye `libx264`, `libx265`, AAC, AC-3 y MP2 | Medios sintéticos locales; versión registrada en el manifiesto de streams |
| `adb devices -l` | Sin dispositivos (`List of devices attached` vacío) | No hay TV real, caja Android TV ni emulador conectado ni autorizado |
| AVD disponibles | Uno: `Medium_Phone_API_35` (teléfono) | Aparece como AVD de **teléfono**; no es Android TV y no se ha iniciado |
| Imágenes de sistema | `android-35` (`google_apis`, `google_apis_playstore`, `arm64-v8a`) | No hay imagen de Android TV instalada |
| App TiviRust | No existe app Android/APK propio en Fase 0 | No hay build que instalar ni resultados de reproducción que registrar |

Datos del único AVD local, leídos de su configuración sin arrancarlo: perfil genérico `medium_phone`, Android 15 (API 35), `arm64-v8a`, 1080×2400 a 420 dpi, 2 GB de RAM, Play Store habilitado, `hw.dPad=no`. Es un emulador de móvil: **no sustituye a una TV ni a un emulador Android TV**. No se lanzó, no se instaló nada en él y no se usó para generar evidencia de esta tarea.

Comandos de comprobación usados (sin hardware): `adb devices -l`, `emulator -list-avds` (el binario del SDK local; puede no estar en `PATH`), `python3 --version`, `ffmpeg -version`, `ffprobe -version`, `sw_vers`, `uname -m`. No se conectó a ningún servicio, proveedor ni dispositivo externo.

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
- **`clean`** solo borra `<out-root>/<área>/` si contiene un `manifest.json` con el `area` esperado (y el agregado si tiene `area: "all"`); si no, deja el directorio intacto y termina con error. No sigue enlaces simbólicos. Así `clean --out-root` no puede arrasar un directorio ajeno que casualmente tenga `streams/`.
- **Sin red:** los generadores no descargan nada. El servidor de loopback de streams sirve todos los escenarios S01–S19 (no solo los de error) y se arranca a mano; escucha únicamente en `127.0.0.1`. Para alcanzarlo desde un emulador/TV hay que crear un puente `adb reverse` (sección 7).

Flujo reproducible desde estado limpio:

```bash
python3 tools/fixtures/generate.py clean
python3 tools/fixtures/generate.py all
python3 tools/fixtures/generate.py verify       # segunda pasada: no reescribe out
```

`all` y `verify` imprimen un resumen con los conteos y el `manifest_sha256` de cada área; el manifiesto agregado `tools/fixtures/out/manifest.json` contiene los mismos hashes. Esos valores son los que deben citar AG-002 y AG-004 (sección 7).

| Comprobación de cabecera | Valor esperado | Dónde se valida |
|---|---|---|
| Escenarios de stream | 20 (IDs únicos `S01`–`S20`) | `streams/generate.py --check` y entrypoint |
| Canales de guía | 3.000 | `guide/generate.py --check` y entrypoint |
| Programas de guía | 50.000 | `guide/generate.py --check` y entrypoint |
| Semilla | fija por área (streams y guide: `20261224`; sources no usa azar) | `out/<área>/manifest.json` |
| Determinismo | salida byte a byte idéntica en dos generaciones | `--check` de cada área y `verify` |

## 4. Inventario de datos

Las salidas viven en `tools/fixtures/out/` y están ignoradas. La fuente de verdad de detalles, recetas y columnas es el README de cada área; aquí se resume el contrato.

### 4.1 Streams — 20 escenarios sintéticos

- **README:** [`tools/fixtures/streams/README.md`](../tools/fixtures/streams/README.md)
- **Generador:** `tools/fixtures/streams/generate.py` (ffmpeg/ffprobe + Python estándar).
- **Semilla:** `20261224` (registrada en `out/streams/manifest.json`).
- **Conteo:** exactamente 20 escenarios: 14 reproducibles, 4 de error (`S15`, `S16`, `S17`, `S20`) y 2 de recuperación (`S18`, `S19`). La matriz versionada está en `tools/fixtures/streams/scenarios.json` y en el README; las salidas generadas incluyen `out/streams/scenarios.json`, manifiesto y medios.
- **Cobertura:** HLS live y HLS VOD, MPEG-TS progresivo, VOD MP4 faststart y catch-up; 1080p, 4K y una variante 720p/1080p50; audio AAC estéreo, AAC 5.1, AC-3 5.1 y MP2; subtítulos WebVTT in-band, `mov_text` y sidecar SRT/WebVTT; errores HTTP 404, playlist malformada, timeout/stall y DNS `.invalid`; fallo transitorio 503×3→200 y caída a mitad de stream con reintento. La tabla de los 20 escenarios, con resultado esperado y modo de fallo, está en el README de streams.
- **Servidor de loopback:** `tools/fixtures/streams/serve.py` sirve las salidas y los endpoints de fallo deterministas en `127.0.0.1:8765` (configurable). Lo usan **todos** los escenarios S01–S19 (los 14 reproducibles y los de error/recuperación); nunca se arranca durante la generación. En un emulador o TV, `127.0.0.1` es el propio dispositivo: hace falta `adb reverse tcp:8765 tcp:8765` en el host para que ese puerto llegue al servidor (ver §7; no probado en esta sesión por falta de dispositivo). Consulta el README para las rutas exactas.
- **Naturaleza de los medios:** clips cortos 100 % sintéticos (patrones de vídeo `lavfi`, audio sintetizado y subtítulos inventados), pensados como prueba de formato. La validación del host incluye 35 llamadas a `ffprobe` y 53 decodificaciones software con `ffmpeg -f null`; eso acredita el archivo, no el decodificador de un dispositivo ni Media3. Las recetas del README indican cómo alargar/loopear para la sesión de una hora de AG-002. Los resultados esperados de error/recuperación son **hipótesis de diseño** hasta que se midan con Media3.
- **No verificado:** reproducción real, estabilidad de 1 h, soporte de códecs en un dispositivo, semántica de catch-up de un proveedor real (el esquema es sintético) ni comportamiento de Media3 ante los fallos inyectados.

### 4.2 Guía / EPG — 3.000 canales y 50.000 programas

- **README:** [`tools/fixtures/guide/README.md`](../tools/fixtures/guide/README.md)
- **Generador:** `tools/fixtures/guide/generate.py` (solo Python estándar).
- **Semilla:** `20261224` (registrada en `out/guide/manifest.json`).
- **Conteo:** exactamente 3.000 canales y 50.000 programas. `guide.xml.gz` (XMLTV gzip) y `lineup.m3u` (3.000 canales) se generan juntos y se cruzan por `tvg-id`; el manifiesto y la cobertura quedan en `out/guide/`.
- **Cobertura:** ventana `2026-10-22T00:00:00Z`–`2026-10-29T00:00:00Z` anclada a `reference_time=2026-10-24T18:17:00Z` (no al reloj), con transición DST `2026-10-25T01:00:00Z`, offsets numéricos explícitos, `Europe/Madrid`/`Atlantic/Canary`/UTC, 2.880 canales con EPG y 120 sin EPG, 717 huecos, 300 títulos largos con Unicode y programas pasados/actuales/futuros respecto a la referencia. El desglose completo está en el README y en `out/guide/manifest.json`.
- **Formato:** XMLTV 1.0 UTF-8 válido y gzip determinista (`mtime=0`, sin nombre embebido); M3U compatible con la gramática del parser actual. No se versiona el dataset completo.
- **No verificado:** el futuro parser XMLTV (aún no existe), el almacenamiento/índices de AG-004, la UI de guía, D-pad ni rendimiento. Las fechas y textos son inventados; no es una EPG de proveedor.

### 4.3 Fuentes — M3U y Xtream sintéticos

- **README y contrato:** [`tools/fixtures/sources/README.md`](../tools/fixtures/sources/README.md)
- **Generador:** `tools/fixtures/sources/generate.py` (solo Python estándar).
- **Semilla:** no aplica (sin azar); los fixtures versionados son la entrada determinista y el manifiesto registra sus hashes.
- **Conteos:** 13 fixtures M3U válidos (35 canales), 21 inválidos y 17 ficheros Xtream (11 endpoints/acciones) que producen 3 derivados en `out/sources/`.
- **Contenido:** fixtures M3U pequeños y versionados (casos válidos y casos inválidos con error y línea esperados) y un conjunto JSON de respuestas tipo Xtream (`player_api.php`) coherente entre sí. Hosts `.invalid`/`.test`; marcadores de credenciales explícitamente sintéticos y no secretos. El `.gitignore` anidado re-incluye solo los `.m3u`/`.m3u8` pequeños de `sources/`; el resto del repo sigue bloqueando listas reales.
- **Coherencia con el parser actual:** los M3U válidos se comprueban contra `tivirust_m3u` (sin modificar la crate; ver README para el harness opcional) y los inválidos contra el `M3uErrorKind`/línea esperados. El parser **no** modela catch-up, pistas de audio/subtítulos, VOD/series ni valida dominios: se documenta como limitación, no se parchea.
- **Xtream:** contrato sintético propuesto para el futuro adaptador (issue [#13](https://github.com/skttbv/TiviRust/issues/13)); **no** existe adaptador ni se ha validado contra un proveedor real. Xtream no es un estándar único; las variantes quedan documentadas como abiertas.

### 4.4 Salida de referencia de la última ejecución local

Ejecución del 2026-12-24 en el host de la sección 2 (macOS arm64, Python 3.10.2, ffmpeg/ffprobe 8.0.1), con las salidas ignoradas por Git:

- `python3 tools/fixtures/generate.py clean && python3 tools/fixtures/generate.py all` → código 0 en ~50–60 s; `python3 tools/fixtures/generate.py verify` posterior → código 0 en ~28 s.
- Segunda generación completa con un `--out-root` distinto → `diff -rq` sin diferencias y mismo `manifest_sha256` agregado.
- Comprobaciones independientes del Lead: 20 escenarios, 3.000 canales y 50.000 programas, 3.000 entradas M3U, `gzip -t` y `xmllint --noout` OK, 28 ficheros JSON válidos, 0 URLs externas en 43 binarios y hosts permitidos en 88 ficheros de datos.
- `python3 tools/fixtures/sources/verify_with_parser.py` → 13/13 M3U válidos (35 canales) y 21/21 inválidos contra el parser Rust real (`rustc 1.98.1`).

| Manifiesto / artefacto | SHA-256 |
|---|---|
| `out/streams/manifest.json` | `aa8815f31b3de019b25712b7473229e05de26b763cd02452ce2e729c462ee071` |
| `out/guide/manifest.json` | `4c6fbcf26c8f2a8a4189c3d1166b84d568975016c7c84262228315c51aa06716` |
| `out/sources/manifest.json` | `d9e509e91a427514e3886cf3b8571b0ead704d8578da51bb33549780e25f8d66` |
| `out/manifest.json` (agregado) | `aaa2302932ec8afdfc2c7acad09f6a96c8d17b64b5d7707c4e6f56b0a40259ab` |
| `out/guide/guide.xml.gz` | `f3c43be22207650fef20b2945c37c55ddfd7d561f8ed6bcf4948d69493b8ad5d` |
| `out/guide/lineup.m3u` | `84af806e3c6c1e0184bdaf7aa211a9cbf5265f698208727a55211fbbaa5ddca2` |
| `out/sources/expected_m3u.json` | `34baf7dbb69c2514bfae7df858e0dba4f39e4e3d5aaf07aa13b37143cde46890` |
| `out/sources/xtream_summary.json` | `eccd8d8445e3e0e8bbdfd543c7b2124de7dcb630162a0056fff61addd0605cf3` |

Estos hashes corresponden a la ejecución de referencia y cambian si cambia un generador o la build de ffmpeg/zlib; los vigentes se obtienen con `verify` y de los manifiestos (`out/manifest.json` incluye `manifest_sha256` por área). Tamaños: streams 70 artefactos + manifiesto (67.326.950 B de artefactos); guide `guide.xml.gz` 880.804 B y `lineup.m3u` 634.117 B; sources 3 derivados.

## 5. Matriz de dispositivos

La matriz registra **disponibilidad y acceso**, no resultados de pruebas. Estados:

- **disponible:** presente y accesible en el entorno actual; no implica que se haya ejecutado una prueba.
- **por confirmar:** necesario para el plan de QA, pero el owner aún no ha confirmado modelo, especificaciones o acceso. No se inventan valores.
- **no disponible:** no existe en el entorno actual.

| ID | Tipo | Fabricante | Modelo | Android | ABI | Pantalla | Red | Responsable de acceso | Estado |
|---|---|---|---|---|---|---|---|---|---|
| D01 | TV real (gama media, 1080p) | por confirmar | por confirmar | por confirmar | por confirmar (objetivo `arm64-v8a`/`armeabi-v7a`) | por confirmar (objetivo 1080p) | por confirmar | owner (@skttbv) | **por confirmar** — sin modelo ni acceso confirmados |
| D02 | TV real (4K, gama alta) | por confirmar | por confirmar | por confirmar | por confirmar | por confirmar (objetivo 4K) | por confirmar | owner (@skttbv) | **por confirmar** — sin modelo ni acceso confirmados |
| D03 | Emulador Android TV | n/a (emulador) | por confirmar | por confirmar (imagen TV) | por confirmar | por confirmar | por confirmar | owner (@skttbv) | **no disponible** — no hay AVD ni imagen Android TV en el host |
| D04 | Emulador de teléfono Android (**no es Android TV**) | n/a (AVD genérico) | `Medium_Phone_API_35` | 15 (API 35) | `arm64-v8a` | 1080×2400, 420 dpi | virtual del emulador (no iniciada) | owner (@skttbv) | **disponible** como AVD local; no iniciado ni usado; `hw.dPad=no`; no cuenta para la matriz de TV |

Notas de uso:

- Hoy **no hay ningún dispositivo disponible para QA de Android TV**: D01–D03 no están confirmados o no existen en el entorno; D04 es un móvil y está explícitamente fuera de la matriz de TV.
- D01/D02/D03 se rellenan solo cuando el owner confirme modelo, Android, ABI, pantalla, red y acceso. Hasta entonces, cualquier resultado debe marcarse como no verificado y no puede citarse como prueba de TV.
- Un resultado en D04, si se llegara a usar para desarrollo, debe etiquetarse como **emulador de teléfono** y no puede contar para los criterios de Android TV, D-pad ni sofá.
- El host macOS del agente no es un dispositivo objetivo: solo ejecuta generación y validaciones de escritorio.

## 6. Formato de evidencia

Toda evidencia de reproducción, UI o rendimiento debe poder reproducirse y distinguir lo verificado de lo no verificado. Usa esta ficha (o una tabla equivalente) por ejecución y enlázala desde el issue/PR:

```text
### <ID> · <dataset/escenario> · <dispositivo>
- Tarea / PR: AG-XXX (#N)
- Dataset: <streams|guide>@<seed> · manifest_sha256=<sha256> · escenario=<S01…S20> / <ventana>
- Tipo de dispositivo: TV real | emulador Android TV | emulador de teléfono (no válido para TV) | escritorio
- Fabricante / modelo / ID: <D01…D04 o datos confirmados>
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
- **No maquilles:** si no se ejecutó, escribe «no verificado» y por qué. No se puede declarar un umbral agregado sin ejecuciones identificadas, build, dispositivo y duración; documenta la causa de cada fallo. La matriz de streams tiene 14 reproducibles y 6 de fallo/recuperación: **«18/20 estables 1 h» no se puede obtener contando S15–S20 como éxitos** (ver la nota de §7).
- **Fechas:** registra la fecha de la ejecución. El generador de guía usa un `reference_time` fijo, no el reloj: si el consumidor usa otro «ahora», decláralo.
- **Saneado:** solo URLs `.invalid`/`.test` o loopback; sin tokens, credenciales, seriales de dispositivo, MAC, rutas personales ni datos de usuario; logs y capturas saneados. Nada de capturas de TiviMate en `docs/`.
- **Procedencia:** si usas material de referencia de TiviMate para una comparación, indícalo como referencia y no lo incorpores como asset (véase [`tivimate-reference.md`](tivimate-reference.md)). Para esta tarea de infraestructura no aplica comparación de paridad.

## 7. Cómo referencian los datasets AG-002 y AG-004

Contrato común: **dataset + semilla + `manifest_sha256` + escenario/ventana**. Los generadores son la fuente de verdad; las salidas se regeneran, no se copian al repo.

- **AG-002 (Media3, [#2](https://github.com/skttbv/TiviRust/issues/2))**
  1. Genera y verifica streams: `python3 tools/fixtures/generate.py generate streams` y `python3 tools/fixtures/generate.py verify streams`.
  2. Arranca el servidor de loopback de streams en el host (`tools/fixtures/streams/serve.py`, ver su README) y usa las URLs de `tools/fixtures/out/streams/scenarios.json`. En un emulador/TV, `127.0.0.1:8765` apunta al propio dispositivo: antes de reproducir ejecuta `adb reverse tcp:8765 tcp:8765` en el host (y compruébalo con `adb reverse --list`) para que el loopback del dispositivo llegue al servidor del host. Si el puerto cambia, invierte el mismo puerto. No se ha podido probar el puente en esta sesión (sin dispositivo). La alternativa `10.0.2.2` solo existe en algunos emuladores y exigiría reescribir las URLs de la matriz; no está soportada.
  3. Identifica cada resultado con el ID de escenario (`S01`–`S20`), el resultado esperado y el observado, la duración, el dispositivo (D01–D04 o el que confirme el owner), Android, ABI, pantalla, red y build.
  4. Cita `out/streams/manifest.json` (o el `manifest_sha256` que imprime `verify`). Para la sesión de una hora, aplica las recetas de prolongación del README y registra la duración real; los clips por defecto son cortos.
  5. No copies los medios generados a `spikes/playback/` ni al PR: enlaza el manifiesto, la receta y el escenario.
- **AG-004 (guía/EPG, [#3](https://github.com/skttbv/TiviRust/issues/3))**
  1. Genera y verifica la guía: `python3 tools/fixtures/generate.py generate guide` y `python3 tools/fixtures/generate.py verify guide`.
  2. Usa `out/guide/guide.xml.gz` y `out/guide/lineup.m3u` (3.000 canales / 50.000 programas). Cita `seed`, `reference_time`, ventana y `manifest_sha256` en la evidencia; documenta la cobertura DST/huecos/canales sin EPG.
  3. No se versiona el XMLTV gzip ni el M3U completo; se regeneran con la semilla fija. Si el escenario necesita otra ventana o «ahora», declara la desviación respecto al `reference_time` del dataset.
  4. Un cambio de semilla, esquema o ventana invalida comparaciones previas: actualiza el manifiesto, la evidencia y avisa a AG-002/AG-004.
- **Resultados de ambos PoC:** no se incluyen en este documento ni en los generadores. Se registran en sus propios `docs/spikes/…` y PR; aquí solo se define el contrato de datos y la evidencia.

> **Decisión abierta del owner — encaje con el criterio «18/20» de AG-002.** La matriz S01–S20 es **14 reproducibles + 4 de error + 2 de recuperación** (6 de fallo/recuperación). El criterio de `docs/roadmap.md` e issue #2 («al menos 18 de 20 streams representativos abren y aguantan una hora») **no se puede cumplir contando los 20 de esta matriz como éxitos**: S15, S17 y S20 no reproducen por diseño, S16 es un stall de 30 s y S18/S19 dependen de que el reproductor reintente. AG-009 no modifica `docs/roadmap.md` ni la issue #2; es una decisión del owner/coordinación. Opciones: (a) que AG-002 reporte los 14 reproducibles por separado (14/14) y S15–S20 como pruebas de error/recuperación, y mida el 18/20 sobre un conjunto adicional de 6 streams reproducibles (variantes/recetas de los existentes); o (b) que el owner revise el criterio 18/20 de #2/roadmap. Hasta que se decida, **no debe declararse 18/20 ni contar S15–S20 como estables**; la evidencia debe separar 14 reproducibles y 6 de fallo/recuperación, con IDs y causa.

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

- **Sin hardware de destino:** no hay TV real ni emulador Android TV conectado; D01–D03 están por confirmar o no disponibles. No se ha lanzado el AVD de teléfono ni se ha instalado APK (no existe app propia). No se declara reproducción, estabilidad, D-pad, rendimiento ni paridad.
- **Streams:** los escenarios son clips cortos y sintéticos; los resultados esperados de error/recuperación son hipótesis hasta medirlos en Media3. El esquema de catch-up es inventado (no es la API de un proveedor). La decodificación de 10 bits/HEVC/AC-3 depende del dispositivo; `ffprobe` solo demuestra que el archivo contiene lo que dice el manifiesto. El servidor de fallos es local y determinista, no simula una red real.
- **Guía:** el XMLTV es un subconjunto sintético válido sintácticamente; el parser XMLTV futuro y la UI/índices de AG-004 no existen todavía. Las fechas, títulos y descripciones son inventados; el DST está cubierto en los datos, no verificado en un consumidor. No se valida contra un DTD/XSD externo (no se usa red).
- **Fuentes:** el contrato Xtream es una propuesta para el futuro adaptador; no se pierde de vista que Xtream no es un estándar único ni se prueba contra proveedores reales. El parser M3U actual ignora atributos `catchup*`/`tvg-chno`, no modela pistas de audio/subtítulo ni VOD/series y no valida hosts; estas limitaciones se documentan, no se cambian aquí.
- **Determinismo:** byte a byte en el mismo host y versiones de herramientas. La salida de vídeo depende de `ffmpeg`/`libx264`/`libx265` (versión registrada en el manifiesto de streams); otra versión puede cambiar los bytes. El gzip de la guía es determinista con `mtime=0`.
- **Matriz:** fabricante/modelo/Android/ABI/pantalla/red de los dispositivos reales están por confirmar y no se inventan; el owner debe completarlos y confirmar acceso.
- **Criterio 18/20 de AG-002:** la matriz tiene 14 reproducibles + 6 de fallo/recuperación; el 18/20 de #2/roadmap no se alcanza contando S15–S20 como estables y queda pendiente de decisión del owner (nota en §7). Tampoco se ha probado el puente `adb reverse` (sin dispositivo).
- **Handoff:** `docs/agents/status.md` y `CHANGELOG.md` no se editan en esta tarea (fuera de write scope); el texto sugerido para `status.md` va en el PR.

## 10. Referencias

- [`tools/fixtures/README.md`](../tools/fixtures/README.md) — inventario, comandos y enlaces a cada área.
- [`tools/fixtures/streams/README.md`](../tools/fixtures/streams/README.md) — matriz de los 20 escenarios y recetas.
- [`tools/fixtures/guide/README.md`](../tools/fixtures/guide/README.md) — diseño y cobertura de la guía.
- [`tools/fixtures/sources/README.md`](../tools/fixtures/sources/README.md) — fixtures M3U/Xtream y limitaciones del parser.
- [`AGENTS.md`](../AGENTS.md), [`clean-room.md`](clean-room.md), [`development.md`](development.md), [`tivimate-reference.md`](tivimate-reference.md).
- Issues: [#19](https://github.com/skttbv/TiviRust/issues/19) (AG-009), [#2](https://github.com/skttbv/TiviRust/issues/2) (AG-002), [#3](https://github.com/skttbv/TiviRust/issues/3) (AG-004).
