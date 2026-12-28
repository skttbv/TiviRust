# Guía a escala (AG-004): 3.000 canales y 50.000 programas

- **Estado:** evidencia de la ola 2 (prototipo de spike), 2026-12-25. Complementa [ui-shell.md](ui-shell.md) y [ADR-0002](../adr/0002-ui-shell-spike.md).
- **Issues:** [#3](https://github.com/skttbv/TiviRust/issues/3) (AG-004) · [#1](https://github.com/skttbv/TiviRust/issues/1) (AG-001) · [#10](https://github.com/skttbv/TiviRust/issues/10) (AG-008)
- **Rama:** `feat/wave2-ui-shell` · **Sesión:** ola 2, S6
- **Alcance:** medir en `emulator-5554` el prototipo Compose for TV con el escenario de 3.000 canales / 50.000 programas de AG-004: arranque, foco D-pad, scroll, frames (`dumpsys gfxinfo`), memoria/CPU y búsqueda. **No es producto** ni TV real; no se modifica `tools/fixtures/**`.
- **Evidencia cruda (ignorada por Git):** `local/wave2-ui/evidence/**` (salidas y capturas), `local/wave2-ui/compose/*.apk`; scripts en `spikes/ui-shell/compose/scripts/`.

> **TV real (2026-12-26, AG-011).** Este documento conserva la evidencia de **emulador** de la ola 2 y no se reescribe. La sesión AG-011 ejecutó el prototipo en TV real: **D02 (NVIDIA Shield)** guía 3.000/50.000 con **mando físico** (D-pad/foco/memoria, rail, grupos, timeline, Ajustes, Detalle, Búsqueda con teclado TV, Fuentes; sin cierres ni excepciones en logcat de la app (sin logcat completo del sistema); legible y sin recortes según el owner; **márgenes demasiado amplios**; `gfxinfo` físico 685 frames / 284 janky = 41,46 %, p50 10 ms, p95 65 ms; frío 5,39–5,54 s, PSS ~152 MB; PerfProbe físico p50 30/p95 107 ms; debug); **D01 (TCL, 2 GB, `armeabi-v7a`)** no arranca: `OutOfMemoryError` 3/3 al generar 3.000/50.000 en memoria (P1). **D-03 no se congela; gama media no validada; recomendación HOLD.** Detalle y límites: [tv-real-2026-12-26.md](tv-real-2026-12-26.md). Las secciones de emulador se conservan como foto a 2026-12-25.

> **Límite principal.** Todo se midió en `emulator-5554`: Android 15 (API 35), `sdk_gphone64_arm64`, `arm64-v8a`, 1920×1080, 320 dpi (960×540 dp), 60 Hz; AVD de teléfono/tableta **sin features `leanback`/`television`**, con D-pad inyectado por `adb shell input keyevent`; GPU virtual por software y APK **debug**. **No es una TV Android real** y no hay TV real, gama media, mando físico, overscan, 4K, TalkBack ni uso de 1 hora.

## 0. Resumen ejecutivo

- **La escala funciona en el prototipo de emulador.** Se generan y cargan en memoria **3.000 canales** y **50.000 programas** exactos (`channels=3000 programs=50000` en logcat); la guía navega con foco D-pad, cambia de grupo, abre Ajustes/Detalle/Búsqueda/Fuentes y busca en canales y programas.
- **Arranque frío** (`am force-stop` + `am start -W`): **2.205 / 2.005 / 1.755 ms** en tres medidas; la generación de los 50.000 programas dentro de `onCreate` fue **764 ms** (`totalInitMs=820`). Volver al frente (`LaunchState: HOT`) fue **322 ms**. No es el arranque de un producto con store/DB/EPG; incluye generar los datos.
- **Foco D-pad** (sonda `Choreographer`, n=155): **p50 14 ms · p95 25 ms · máx 48 ms** desde el `eventTime` de la tecla hasta el primer callback de frame; `inputAge` p50 2 ms. Todas las muestras < 120 ms. No incluye scan-out ni mando físico.
- **Frames (`dumpsys gfxinfo`):** scroll stress (reset + 30×DOWN/10×UP, 123 frames): **52 janky (42,28 %)**; p50 18 ms, p95 46 ms. Tour completo (388 frames): **202 janky (52,06 %)**; p50 18 ms, p95 53 ms. **No se declara 60 fps** ni rendimiento de gama media: es un build debug con GPU virtual por software; el histograma GPU del emulador incluye valores 4950 ms que son artefacto.
- **Memoria:** PSS **113.921 KB → 136.292 KB** (≈111 → 133 MiB) y RSS **202.552 → 231.804 KB** (≈198 → 226 MiB) entre reposo y fin del tour. `top -b -n 1` dio 0,0 % CPU en ambas instantáneas (foto, no media); no se midió energía ni fuga.
- **Veredicto:** el escenario 3.000/50.000 es **viable funcionalmente** en el prototipo de emulador y D-03 se comporta como la spec (6 filas de 48 dp, timeline 404 dp, celdas mínimas 48 dp, cambio de grupo y búsqueda). **No** se puede congelar D-03 ni cerrar NV-04: falta TV/gama media real, build release, perfilado y 1 h de uso. No se declara paridad ni rendimiento de producto.

## 1. Escenario y datos sintéticos

- **Generador propio** (`spikes/ui-shell/compose/app/src/main/java/org/tivirust/spike/guide/SyntheticData.kt`), determinista, semilla `0x54564952555354` («TVIRUST»), sin red ni ficheros:
  - **3.000 canales**; **50.000 programas** exactos. 2.820 canales con EPG (2.060 × 18 + 760 × 17 = 50.000) y 180 sin EPG.
  - 12 grupos de 250 canales: Cine Demo, Deportes Demo, Documentales Demo, Series Demo, Infantil Demo, Noticias Demo, Música Demo, Cultura Demo, Viajes Demo, Cocina Demo, Naturaleza Demo, …; pseudo-grupos **Favoritos** (130), **Recientes** (12) y **Todos los canales** (3.000).
  - Ventana de **22 h** desde «ahora» (anclada al minuto actual del dispositivo); duraciones de 10–120 min; algunos títulos largos/«Edición especial»/«reposición»; descripciones sintéticas.
  - Canal `i` sin EPG cuando `(i-1) mod 50 ∈ {47,48,49}`. Ancho total del timeline `contentWidthDp = 5882.0` (22 h × 240 dp/h + margen).
  - Nombres inventados: «Canal Demo 0001…», «Programa de ejemplo 00001…»; sin canales, listas, URLs ni textos reales.
- **No se reutilizó ni modificó** `tools/fixtures/guide` (S7): el generador propio es suficiente para el spike y evita un asset generado versionado. Los fixtures de AG-009 siguen siendo la referencia de datos de la tarea.
- **Repetición:** el generador se ejecuta en cada arranque; con la misma semilla y el mismo minuto de anclaje produce los mismos canales/programas (el ancla temporal cambia con el reloj). No se escribió ningún fichero de datos.
- **Verificación de conteos:** logcat del arranque: `channels=3000 programs=50000`, `anchorMs=1798190580000`, `seed=23738770957620052`, `contentWidthDp=5882.0`.

## 2. Protocolo, entorno y comandos

**Dispositivo (observado):** `emulator-5554`, `sdk_gphone64_arm64`, Android 15 (API 35), `arm64-v8a`, 1920×1080, 320 dpi, 60 Hz, `ro.build.characteristics=emulator`; `font_scale=1.0`, `animator_duration_scale=null` (sin valor global; se dejó como estaba). No es Android TV (`leanback`/`television` ausentes).

**Build medido:** `org.tivirust.spike.guide` `0.1.0-spike` (versionCode 1), `minSdk 23`, `targetSdk 35`, APK debug `7.686.544 bytes`, SHA-256 `9117c537…c858ad`; Gradle 8.9, AGP 8.7.3, Kotlin 2.0.21, Compose BOM 2024.12.01, `androidx.tv:tv-material 1.0.1`, JDK 21.

**Comandos** (desde `spikes/ui-shell/compose`; requieren `local.properties` con `sdk.dir`, JDK 21 y Android SDK; ver `README.md`):

```sh
./scripts/build.sh      # ./gradlew --no-daemon :app:assembleDebug
./scripts/install.sh    # solo emulator-5554
./scripts/measure.sh    # tour guionizado + capturas + gfxinfo + meminfo + top + PerfProbe (~2 min)
python3 scripts/analyze_perf.py   # recalcula perf-probe-stats.txt desde los logcat
```

`measure.sh` fue la fuente de todos los números de §4. Secuencia (resumen): `am force-stop` + `am start -W` en frío; captura y `meminfo`/`top` en reposo; tour de D-pad (filas, timeline, grupos, Ajustes, Detalle, Búsqueda, Fuentes); `dumpsys gfxinfo` del tour; `meminfo`/`top` tras el tour; `HOME` + `am start -W` (HOT); prueba de Back en la raíz; 30×DOWN + 10×UP con `gfxinfo reset`/después; arranque frío final. Cada paso se registra en `measure-run.txt` con hora local.

**Definiciones de las métricas:**

- **Arranque:** salida literal de `am start -W`: `LaunchState: COLD|HOT`, `TotalTime`, `WaitTime` (ms). `HOT` = volver al frente; no es arranque de proceso.
- **`PerfProbe`:** en cada tecla que cambia el foco se guarda el `eventTime` del `KeyEvent` y se pide el siguiente callback de `Choreographer` en el hilo principal; `frameLatencyMs = uptime en el callback − eventTime`; `inputAgeMs = recepción en la app − eventTime`; `frameDelayMs = frameLatencyMs − inputAgeMs`. **No mide scan-out ni el panel**; incluye el retardo de `adb input`; está cuantizado por vsync (60 Hz ≈ 16,7 ms). Se calculan p50/p95/máx con `analyze_perf.py` (sin dependencias).
- **`gfxinfo`:** salida literal de `dumpsys gfxinfo org.tivirust.spike.guide` tras `... reset`. Se copian `Total frames rendered`, `Janky frames` (y su variante legacy de Android 15), percentiles 50/90/95/99, `Missed Vsync`, `Slow UI thread`, `Slow issue draw commands`, `Frame deadline missed` y el histograma GPU. Los porcentajes «janky» son los que reporta Android 15 en este emulador; no se reinterpretan como fps. El histograma GPU incluye `4950ms=25` (tour) y `4950ms=4` (scroll): frames fuera de rango/artefacto del emulador con GPU virtual, **no** una medición real de 4,95 s.
- **Memoria:** `dumpsys meminfo` (App Summary: `TOTAL PSS`, `TOTAL RSS`, Java Heap, Native Heap, Graphics) en reposo y tras el tour. `Graphics: 0` en esta build (Compose/GPU del emulador). `top -b -n 1` es una instantánea puntual; se reporta tal cual y no se usa como media de CPU.

## 3. Arquitectura para escala del prototipo

- **Datos en memoria** (`DemoData`): `channels: List<Channel>` (3.000), `programs: Array<Program>` (50.000), `programsByChannel`, `cellsByChannel: Array<List<CellLayout>>` (geometría de cada celda precomputada: `leftDp`, `widthDp`), `groups`, índice `searchTitlesLower` para programas. `Channel.programIds` y `Program` están tipados; no hay base de datos, red ni parseo.
- **Lista vertical virtualizada:** `LazyColumn` con `items(visible, key = { it.id })` y 6 filas visibles (48 dp); `userScrollEnabled = false` porque el foco lo mueve el controlador (`GuideState`) con `animateScrollToItem`/scroll mínimo. Sólo se componen las filas visibles.
- **Timeline por fila:** un contenedor `horizontalScroll(timelineScroll, enabled = false)` de `contentWidthDp` (5.882 dp) con las ~17–18 celdas de esa fila; las filas visibles (6) × ~18 celdas son el coste de composición. `TimelineCell` no es un `LazyRow`; el ancho total se recorre con `ScrollState`. La cabecera y la línea de «ahora» se posicionan con el mismo `contentWidthDp`.
- **Búsqueda:** `rebuildSearch()` recorre los 3.000 canales y los 50.000 títulos (arrays `nameLower`/`searchTitlesLower`) en el hilo principal; muestra hasta 30 filas por sección con contador y aviso «Mostrando 30 de N». No hay índice invertido ni hilo de fondo.
- **Cambio de grupo / filtros:** `visibleChannels(groupId)` materializa la lista del grupo (hasta 3.000); la guía usa `remember(state.activeGroupId, state.favorites, state.showNoEpg)`. Con «Mostrar canales sin guía» desactivado se ocultan los 180 canales sin EPG (se ve el contador del grupo bajar a 235 en Cine Demo).
- **Foco:** el controlador `GuideState` lleva el foco por IDs (`channelId`, `programId`) y calcula el vecino/scroll; no usa el foco de Compose para la navegación. `PerfProbe` mide la respuesta de ese camino.
- **Lo que no hay:** store, EPG real, importación, paginación de disco, búsqueda asíncrona, perfilado de release ni `BaselineProfile`. La generación y la búsqueda son trabajo en el hilo principal.

## 4. Resultados reales (emulador `emulator-5554`, 2026-12-25)

Pasada final de `measure.sh`: **10:23:04–10:25:11 CEST** (`09:23:04–09:25:11 UTC`). Salidas en `local/wave2-ui/evidence/`. La primera pasada (10:17–10:19) se descartó por un defecto de guion (IME/Back, §4.7); **todos los números y capturas de esta sección son de la pasada final**.

### 4.1 Arranque y generación de datos

```text
$ adb -s emulator-5554 shell am force-stop org.tivirust.spike.guide
$ adb -s emulator-5554 shell am start -W -n org.tivirust.spike.guide/.MainActivity
Starting: Intent { cmp=org.tivirust.spike.guide/.MainActivity }
Status: ok
LaunchState: COLD
Activity: org.tivirust.spike.guide/.MainActivity
TotalTime: 2205
WaitTime: 2206
Complete
```

| Medición | TotalTime | WaitTime | Notas |
|---|---:|---:|---|
| Frío #1 | **2.205 ms** | 2.206 | Tras instalar; primer arranque |
| Frío #2 | **2.005 ms** | 2.006 | Tras `force-stop` |
| Frío final | **1.755 ms** | 1.756 | Tras `force-stop` al final del tour |
| `HOME` + `am start -W` | **322 ms** | 326 | `LaunchState: HOT` (vuelve al frente) |

Log de `onCreate` (primer frío):

```text
app onCreate genMs=764 totalInitMs=820 channels=3000 programs=50000
anchorMs=1798190580000 generatedAtMs=1798190588244 seed=23738770957620052
contentWidthDp=5882.0 density=2.0 fontScale=1.0
```

Lectura: en frío, **764 ms de 1,8–2,2 s son generación de datos** en `onCreate` (no un store). El arranque de producto no se parece a esto: los datos vendrán de SQLite/EPG ya importados. No se midió arranque en caliente de proceso ni perfilado de `Application`/`Activity`.

### 4.2 Foco D-pad y navegación (PerfProbe, n=155)

Fuente: `perf-probe-stats.txt` (generado por `analyze_perf.py` desde `logcat-cold.txt`, `logcat-tour.txt`, `logcat-scroll.txt`).

| Métrica (ms) | n | mín | p50 | p95 | máx | media |
|---|---:|---:|---:|---:|---:|---:|
| `frameLatencyMs` (evento→callback) | 155 | 4 | **14** | **25** | **48** | 14,7 |
| `frameDelayMs` (dispatch→callback) | 155 | 2 | 12 | 23 | 30 | 12,7 |
| `inputAgeMs` (evento→dispatch) | 155 | 0 | 2 | 4 | 18 | 2,0 |

Por fase (`frameLatencyMs`):

| Fase | n | p50 | p95 | máx | claves |
|---|---:|---:|---:|---:|---|
| vertical (filas) | 6 | 20 | 48 | 48 | DOWN×4, UP×2 |
| timeline | 8 | 12 | 21 | 21 | LEFT×4, RIGHT×2, DOWN, UP |
| groups | 20 | 13 | 19 | 21 | DOWN×10, UP×9, OK |
| settings | 53 | 14 | 24 | 27 | DOWN×19, LEFT×7, RIGHT×10, UP×6, OK×7, BACK×4 |
| detail | 9 | 15 | 19 | 19 | DOWN, UP, OK×2, MENU×2, LONG_OK, BACK×2 |
| search | 14 | 10 | 30 | 30 | DOWN×4, UP×4, LEFT×2, OK×2, BACK×2 |
| sources | 5 | 18 | 24 | 24 | DOWN×2, OK×2, BACK |
| scroll stress | 40 | 14 | 25 | 45 | DOWN×30, UP×10 |

Por tecla: `DPAD_DOWN` n=71 p50 13/p95 29/máx 48; `DPAD_UP` n=33 13/23/23; `DPAD_LEFT` n=13 11/23/23; `DPAD_RIGHT` n=12 20/27/27; `OK` n=14 16/30/30; `BACK` n=9 13/24/24; `MENU` n=2 16/17; `LONG_OK` n=1 19.

Lectura: **todas las 155 muestras quedan por debajo de 120 ms** (máx 48 ms). La respuesta percibida de foco es buena en el emulador. Límites: no incluye scan-out/panel ni mando físico; el `eventTime` de `adb input` puede no reflejar el instante real de una pulsación física; el callback se cuantiza por vsync. No se midió la latencia de tecleo en Búsqueda ni de scroll continuo.

### 4.3 Scroll y frames (`dumpsys gfxinfo`)

Comandos reales (en `measure.sh`):

```sh
adb -s emulator-5554 shell dumpsys gfxinfo org.tivirust.spike.guide reset
# 30 × KEYCODE_DPAD_DOWN + 10 × KEYCODE_DPAD_UP (input keyevent; sleep ~0.26-0.30 s)
adb -s emulator-5554 shell dumpsys gfxinfo org.tivirust.spike.guide > local/wave2-ui/evidence/gfxinfo-scroll.txt
```

**Scroll stress (reset + 30×DOWN/10×UP, 123 frames):**

```text
Total frames rendered: 123
Janky frames: 52 (42.28%)
Janky frames (legacy): 19 (15.45%)
50th percentile: 18ms
90th percentile: 34ms
95th percentile: 46ms
99th percentile: 77ms
Number Missed Vsync: 5
Number High input latency: 76
Number Slow UI thread: 18
Number Slow bitmap uploads: 0
Number Slow issue draw commands: 32
Number Frame deadline missed: 52
Number Frame deadline missed (legacy): 16
50th gpu percentile: 12ms
90th gpu percentile: 17ms
95th gpu percentile: 19ms
99th gpu percentile: 4950ms
```

**Tour completo (388 frames; incluye apertura/cierre de hojas, Búsqueda con IME y cambios de layout):**

```text
Total frames rendered: 388
Janky frames: 202 (52.06%)
Janky frames (legacy): 105 (27.06%)
50th percentile: 18ms
90th percentile: 40ms
95th percentile: 53ms
99th percentile: 81ms
Number Missed Vsync: 10
Number High input latency: 250
Number Slow UI thread: 57
Number Slow bitmap uploads: 0
Number Slow issue draw commands: 148
Number Frame deadline missed: 202
Number Frame deadline missed (legacy): 56
50th gpu percentile: 13ms
90th gpu percentile: 21ms
95th gpu percentile: 4950ms
99th gpu percentile: 4950ms
```

Lectura honesta:

- **No se cumple ni se declara 60 fps.** El emulador reporta 42 % de frames «janky» en el scroll stress y 52 % en el tour; p50 18 ms y p95 46–53 ms. `Janky frames (legacy)` es menor (15,45 % / 27,06 %), pero se reportan ambos tal cual.
- Estas cifras son de un **APK debug** (sin R8/minify ni Baseline Profile) sobre **GPU virtual por software** (emulador con `-gpu swiftshader_indirect`, AVD de teléfono) y a **60 Hz**. El histograma GPU incluye 25 frames del tour y 4 del scroll a `4950ms` (el emulador agrupa ahí frames fuera de rango): es un artefacto, no un tiempo real; por eso los percentiles GPU 95/99 no se interpretan.
- El tour mezcla transiciones de hoja, apertura del IME del sistema y cambios de layout; el scroll stress es más representativo del desplazamiento, pero también incluye recomposición de timeline por fila.
- **No hay medición en TV real, gama media/baja, build release, Perfetto/Macrobenchmark, energía ni 1 h.** Por tanto no se puede concluir que el objetivo de fluidez de Fase 1 se cumpla; sólo que el prototipo escala y responde en emulador con margen de mejora claro (perfilado, reducción de recomposición, hardware real).

### 4.4 Memoria y CPU

`dumpsys meminfo org.tivirust.spike.guide` (App Summary; KB):

| Estado | TOTAL PSS | TOTAL RSS | Java Heap (PSS) | Native Heap (PSS) | Graphics |
|---|---:|---:|---:|---:|---:|
| Reposo tras arranque frío | **113.921 KB** (≈111 MiB) | **202.552 KB** (≈198 MiB) | 50.048 | 20.184 | 0 |
| Tras tour completo (≈1 min 40 s) | **136.292 KB** (≈133 MiB) | **231.804 KB** (≈226 MiB) | 56.632 | 24.088 | 0 |

`top -b -n 1` (toybox; instantánea, no media):

```text
  PID USER         PR  NI VIRT  RES  SHR S[%CPU] %MEM     TIME+ ARGS
 8920 u0_a209      10 -10  16G 203M  90M S  0.0  10.2   0:03.51 org.tivirust.spike.guide   # reposo
 8920 u0_a209      10 -10  16G 224M 102M S  0.0  11.3   0:08.34 org.tivirust.spike.guide   # tras tour
```

Lectura: el prototipo parte de ~111 MiB PSS en frío y sube ~22 MiB PSS tras el tour (búsqueda, hojas, caches de composición). No hay fuga medida (no se hizo prueba de 1 h ni `dumpsys meminfo` repetido), ni consumo de energía; `top -b -n 1` marca 0,0 % porque es una foto de un instante en reposo, **no** un promedio. `Graphics: 0` en esta build/emulador; no interpretar como ausencia de GPU.

### 4.5 Búsqueda y operaciones con 50.000 programas

- Búsqueda local (sin índice invertido; recorre 3.000 canales y 50.000 títulos en el hilo principal):
  - «Canal Demo 00» → **99 canales** (logcat: `query=13 chars channels=99 programs=0`);
  - «Programa de ejemplo 0012» → **10 programas** (`query=24 chars channels=0 programs=10`);
  - se muestran hasta 30 filas por sección con contador y aviso «Mostrando 30 de N»; los resultados de programa abren Detalle y Back restaura el foco.
- No se midió el tiempo de búsqueda con cronómetro ni el jank de tecleo; `PerfProbe` no se dispara con teclas de texto. El logcat sí registra los recuentos y la navegación.
- Cambio de grupo: OK en «Cine Demo» lleva foco al primer canal/celda y reinicia timeline; con «Mostrar canales sin guía» apagado, el contador de Cine Demo baja de 250 a 235 (se ocultan 15 canales sin EPG del grupo: 3 de cada 50; se ve en captura `12`/`16`). Los contadores se calculan sobre `visibleChannels`.
- Con 3.000 canales, el scroll vertical y el cambio de grupo se ejercitaron en el tour; no se hizo un barrido completo hasta el canal 3.000 ni medición de memory leak.

### 4.6 Capturas propias (31 PNG 1920×1080)

Ruta: `local/wave2-ui/evidence/screenshots/` (no versionadas). Selección:

| Captura | Estado |
|---|---|
| `01-guia-inicial.png` | Guía 3.000/50.000 con foco inicial en celda actual (canal 4), 6 filas, preview estático |
| `02-guia-scroll-canales.png`, `03-guia-timeline-derecha.png`, `04-guia-foco-canal.png` | Scroll vertical, scroll de timeline, foco en canal |
| `05-grupo-foco.png`, `06-grupos-scroll.png`, `07-grupo-seleccionado.png` | Foco en grupos, scroll, selección de grupo |
| `08-ajustes.png` … `16-guia-12h-sin-epg-preview-off.png` | Ajustes (7 filas), Márgenes Amplios (5 filas), 12 h, movimiento reducido, sin EPG, preview off, Licencias |
| `17-detalle.png` … `20-detalle-longpress.png` | Detalle, favorito, toast «Ver ahora», long-press OK |
| `21-buscar-campo.png` … `25-buscar-back-restaura-foco.png` | Búsqueda con IME, resultados de canales/programas, Detalle desde resultado, Back con foco restaurado |
| `26-fuentes.png`, `27-fuentes-toast.png` | Fuentes (lista sintética 3.000/50.000/180 sin guía) y toast |
| `30-guia-scroll-stress.png`, `00-guia-final.png` | Tras 30 DOWN/10 UP y estado final |
| `28-warm-restaurado.png`, `29-tras-back-raiz.png` | HOT y Back en raíz |

### 4.7 Incidencia de guion (IME/Back) y corrección

En la primera pasada del tour (10:17–10:19 CEST) la fase Búsqueda→Fuentes no llegó a Fuentes: tras cerrar el Detalle de un resultado, el IME del sistema seguía visible y el siguiente `BACK` lo consumió el sistema (no la app), de modo que la secuencia siguió en Búsqueda y las capturas `25`–`27` de esa pasada quedaron mal etiquetadas. Se corrigió el guion y se repitió el tour completo (10:23–10:25 CEST); los números de §4 y las capturas son de esta pasada final: `25` = Búsqueda con foco restaurado en el resultado, `26` = Fuentes, `27` = Fuentes con toast. El hallazgo de usabilidad —**con el IME visible, Back cierra el teclado del sistema antes de que la app reciba el evento**— se registra para Fase 1 (teclado TV/mando) y no se resolvió en el spike. Las salidas de la primera pasada se conservaron en `local/wave2-ui/evidence/` hasta la repetición; las definitivas son las de las 10:23–10:25.

## 5. Evaluación frente a D-03, NV-04 y los criterios de AG-004

- **D-03 (geometría aprobada; validar con 3.000/50.000 antes de congelar):**
  - Implementada y verificada en capturas/constantes: rail 56, grupos 180, canal 224, timeline 404 dp visibles, 240 dp/h (4 dp/min), celda 44 + hueco 4 = 48 dp, mínimo 48 dp de celda, 6 filas (5 en `Amplios`), preview 256×144, info 360, hoja 360×486 (468 en `Amplios`), safe 48/27 y 64/36.
  - Medidas en captura 1920×1080: timeline empieza en x≈1017 px (508,5 dp); paso de fila 96 px (48 dp); preview 512×288 px (256×144 dp); hoja 720×972 px (360×486 dp).
  - Con 3.000/50.000, la guía se mantiene usable: 6 filas, celdas de ancho según duración, filas sin EPG con «Sin guía», cambio de grupo y búsqueda.
  - **Veredicto:** D-03 se mantiene para Fase 1; **no se congela** hasta validar en TV real y con un budget de rendimiento aceptado. El jank de emulador no permite afirmar que la densidad sea suficiente en gama media.
- **NV-04 (rendimiento y jank; D-03; preview en vivo):** cobertura **parcial**. Medido: arranque, foco, scroll stress, tour, memoria y CPU en emulador. No medido: TV real/gama media, release, 60 fps objetivo, 1 h, energía, preview en vivo, cambio de grupo cronometrado, búsqueda cronometrada, zapping (no hay reproductor).
- **AG-004 (guía a escala):** el escenario y el prototipo están listos y medidos en emulador; los criterios de rendimiento de producto y TV real siguen pendientes.

## 6. Límites y lo no verificado

- Emulador de teléfono/tableta, no TV Android TV ni TV real; sin overscan, brillo, 4K, gama media/baja ni mando físico; `adb input keyevent` no tiene la latencia de un mando real.
- Build debug, GPU virtual software, 60 Hz; sin release, R8/minify, Baseline Profile, Perfetto ni Macrobenchmark.
- Sin uso de 1 hora, sin soak de memoria, sin energía ni temperatura; `top` es instantánea.
- Datos generados en memoria al arrancar (764 ms) y anclados al reloj; no se prueba SQLite/EPG/importación ni el coste de datos reales de una fuente M3U/XMLTV.
- Sin búsqueda cronometrada ni índice; sin barrido completo de las 3.000 filas; sin prueba de estrés de cambio de grupo continuo.
- Sin preview en vivo, Media3, reproductor/HUD, overlay de canales ni zapping.
- Sin TalkBack, escala de texto, RTL/pseudo-localización, 4K/overscan.
- La medición de foco es `eventTime`→callback; no es latencia percibida completa (scan-out). El turismo de capturas está guionizado con `sleep`; no es una grabación de pantalla.

## 7. Recomendaciones para Fase 1

1. **No congelar D-03 con estos datos.** Repetir el escenario 3.000/50.000 en al menos una TV real de gama media (idealmente dos) con mando físico y build release; registrar `gfxinfo`/Perfetto, memoria, 1 h y temperatura.
2. **Perfilar antes de optimizar:** medir build release + Baseline Profile; separar el coste de generación/carga de datos del de composición; revisar recomposición del timeline por fila y el uso de `horizontalScroll` con `contentWidthDp` grande; valorar `LazyRow`/ventana de celdas por tiempo si el perfil lo justifica; evitar trabajo en el hilo principal en búsqueda (índice o hilo con debounce) si el tecleo se nota.
3. **En producto, los datos no se generan en `onCreate`:** store SQLite/EPG ya importado, consultas por ventana y carga progresiva; el arranque medido aquí no representa al producto.
4. **Presupuesto de rendimiento propuesto (a validar):** foco p95 < 50 ms en TV real, sin frames > 2× vsync en scroll continuo, janky < 5 % en scroll stress de 30 s, PSS estable tras 1 h, arranque en frío de producto < 1,5 s en gama media. **Son objetivos, no mediciones**; se fijan con el owner en Fase 1.
5. **UI de Búsqueda con teclado TV:** definir el comportamiento de Back con IME visible (cerrar teclado → salir), y no depender del IME de teléfono.
6. **Accesibilidad y RTL** en la misma ronda de QA que el rendimiento; no se cubren en este spike.

## 8. Reproducibilidad

- **Rama/worktree:** `feat/wave2-ui-shell`, `.worktrees/wave2-ui`. **Fecha:** 2026-12-25. **Emulador:** `emulator-5554` (AVD `TiviRust_TV_35`, Android 15, 1920×1080, 320 dpi, `arm64-v8a`).
- **Comandos:** `spikes/ui-shell/compose/scripts/build.sh`, `install.sh`, `measure.sh`, `analyze_perf.py`; README en `spikes/ui-shell/compose/README.md`. `measure.sh` rechaza otro serial que no sea `emulator-5554`.
- **Salidas:** `local/wave2-ui/evidence/` — `measure-run.txt`, `launch-cold*.txt`, `launch-warm.txt`, `gfxinfo-tour.txt`, `gfxinfo-scroll.txt`, `gfxinfo-reset.txt`, `gfxinfo-scroll-reset.txt`, `meminfo-idle.txt`, `meminfo-after.txt`, `meminfo.txt`, `top-idle.txt`, `top-after.txt`, `top.txt`, `logcat-cold.txt`, `logcat-tour.txt`, `logcat-scroll.txt`, `perf-probe-stats.txt`, `screenshots/*.png`, `apk-info.txt`, `device-info.txt`, `install.txt`, `build.log`.
- **APK:** `local/wave2-ui/compose/tivirust-guide-spike-debug.apk`; hash y tamaño en `apk-info.txt`; no se versiona.
- **Sin estado oculto:** los datos se generan en el dispositivo; no hay ficheros de entrada ni red. La única dependencia temporal es el reloj del dispositivo (ancla de «ahora»).
- **Nota:** los logs de `logcat` y las capturas de TiviMate/NSH viven en `local/`; no se versionan. `local/` está ignorado por Git y no entra en el PR.

## 9. Fuentes y documentación relacionada

- [docs/spikes/ui-shell.md](ui-shell.md) — spike de shell (NSH, Compose, comparación con TiviMate, criterios ADR-0002).
- [docs/adr/0002-ui-shell-spike.md](../adr/0002-ui-shell-spike.md) — decisión condicionada y condiciones.
- [docs/visual-spec.md](../visual-spec.md) — tokens/geometría (D-03, NV-04; §4.2, §8.3).
- [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md) — decisiones del owner (VIS-01…VIS-13).
- [docs/design/reference-audit.md](../design/reference-audit.md) — referencia TiviMate 6.0.0 y mediciones.
- `local/wave2-ui/reference/notes.md` — observación de TiviMate en `emulator-5554` (local, no versionada).
- `local/wave2-ui/nsh/report.md` — investigación NSH (local, no versionada).
