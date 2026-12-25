# Spike de shell de UI — prototipo Compose for TV (guía 10-foot)

Prototipo **de spike, no producto**: app Android de un solo módulo escrita en Kotlin con Jetpack Compose
for TV (`androidx.tv.material3` + Compose Foundation/UI) que implementa una guía 10-foot con tokens y
geometría de [`docs/visual-spec.md`](../../../docs/visual-spec.md), datos sintéticos propios
(3.000 canales / 50.000 programas) y mediciones reales en **emulador**.

- **Paquete:** `org.tivirust.spike.guide` · **label:** `TiviRust · Guía (spike)` · **versión:** `0.1.0-spike` (versionCode 1)
- **APK debug medido:** 7.686.544 bytes · sha256 `9117c537ef82d4091f9715f5641d3aac45b347dfcde38e14d788023091c858ad`
- **Rama / HEAD del worktree al medir:** `feat/wave2-ui-shell` · `c5d48f299cb83f1aab60d905bdd827096d44a497` (sin commits; el árbol contiene además cambios del Lead en `docs/`)
- **Decisión de shell:** [ADR-0002](../../../docs/adr/0002-ui-shell-spike.md) (revisión ola 2): **Aceptada para Fase 1 con validación en TV real pendiente**. Este prototipo es evidencia del spike, no producto.
- **Medido solo en `emulator-5554`** (AVD `sdk_gphone64_arm64`, Android 15/API 35, arm64-v8a, 1920×1080, 320 dpi → 960×540 dp, 60 Hz, `ro.build.characteristics=emulator`, imagen `userdebug`). **No es una TV real ni un perfil TV de Google TV:** es un AVD de teléfono/tablet con UI de TV y modo inmersivo de la app. Ver "No verificado".
- **Evidencia cruda (ignorada por Git):** `local/wave2-ui/evidence/` y `local/wave2-ui/compose/`.

## 1. Qué implementa

Prioridad P0 completa, más extras P1 donde se indica. Copy en español, sin i18n (limitación).

| Área | Estado | Notas |
|---|---|---|
| Rail de 4 iconos (Buscar, Guía, Fuentes, Ajustes) | ✅ | 56 dp; activo con `selection.fill` + barra `accent`; foco invierte; `contentDescription`/`selected` básicos. |
| Columna de grupos | ✅ | 15 filas (Favoritos, Recientes, Todos los canales + 12 grupos «… Demo»), scroll mínimo, selección con OK, contador y **contador oculto si la etiqueta no cabe** (ver desviaciones). |
| Columna de canales | ✅ | 224 dp; nº, inicial, nombre, favorito (estrella), actual (barra + Play); `LazyColumn` virtualizada de 3.000; filas 44+4 dp; 6 visibles (5 en Amplios). |
| Timeline | ✅ | 240 dp/h (4 dp/min), mínimo 48 dp por celda con desplazamiento de las siguientes, 6 filas, scroll horizontal sincronizado con cabecera, línea de «ahora» + punto, marcas de 30 min, horizonte «ahora → +22 h», recorte a «ahora». |
| Panel de información | ✅ | 360 dp; canal (`accent`), título 20/28 w500 (2 líneas), rango + duración + barra 4 dp + %, «A continuación · hora · título»; sigue al foco; «Sin información de programa» si no hay EPG. |
| Preview | ✅ estático | 256×144, `bg.inset`, fallback logo + nombre + «Vista previa» + «Sin vídeo en el spike»; estado «Vista previa desactivada». **Sin vídeo en vivo** (no hay Media3). |
| Foco D-pad propio | ✅ | Controlador propio (`GuideState` + `dispatchKeyEvent`), no el sistema de foco de Compose; mapa de §6.3 implementado (ver §4). |
| Back | ✅ | Hoja/overlay → cierra y restaura foco por ID; Búsqueda/Fuentes → Guía con foco en el icono disparador; raíl/grupos → rejilla; rejilla → sale de la app (comprobado: vuelve NexusLauncher). Con IME visible, el primer Back lo consume el sistema (ver §8). |
| Memoria de sesión | ✅ | Grupo activo, scroll vertical/horizontal (estados `LazyListState`/`ScrollState` elevados), foco por ID de canal/programa, grupo, resultado, fila de ajustes; sobrevive a Home + reanudar (`28-warm-restaurado.png`). No persiste entre procesos. |
| Detalle de programa | ✅ | Hoja 360×486 a la derecha, scrim 60 %, abierta con **MENÚ** o **long-press OK** sobre celda/canal (y MENÚ sobre resultado de programa); título, canal, rango/duración/progreso/estado, descripción (4 líneas Normal / 3 Amplios, sin scroll), acciones «Ver ahora» (primaria con anillo+filo), «Añadir/Quitar de favoritos», «Cerrar»; foco atrapado; Back cierra y restaura. |
| Ajustes | ✅ | Hoja 360×486 con 6 filas enfocables + versión informativa no enfocable + nota de privacidad: Márgenes Normal/Amplios (aplica al instante → 832 dp útiles y 5 filas), Reducir movimiento, Formato de hora 24/12 h, Mostrar canales sin guía, Preview en la guía, Licencias de código abierto (hoja con scroll) y Versión. OK/Izq/Der cambian; toast; Back devuelve foco al icono Ajustes. |
| Buscar | ✅ funcional | Título, campo real (`BasicTextField` + IME), consulta prellenada `Canal Demo 00` (99 canales), edición con teclado/IME, resultados locales agrupados **Canales** y **Programas** (30 por grupo, contadores totales), scroll, OK en canal lo sintoniza, OK en programa abre Detalle, MENÚ abre Detalle, Back restaura foco en el resultado. |
| Fuentes | ✅ mínima | Título, fuente sintética «Lista demo sintética · 3.000 canales», estado «Cargada», «Añadir fuente» **no enfocable** con nota «No disponible en el spike», OK en la fuente muestra toast de solo lectura, Back vuelve a Guía con foco en el icono. |
| Toast no enfocable | ✅ P1 | Reutilizado para ajustes, sintonizar, favoritos y Fuentes; 3,6 s; no roba foco. |
| Reproductor/HUD, overlay de canales, menú contextual C-01, diálogos C-02, búsqueda de voz, 4K, RTL, persistencia, i18n | ❌ | No implementados a propósito; ver §7. OK en canal/celda **sintoniza** (marca canal actual + toast «sin vídeo en el spike»), no abre reproductor. |

## 2. Arquitectura

```
spikes/ui-shell/compose/
├── settings.gradle.kts / build.gradle.kts / gradle.properties
├── gradlew, gradlew.bat, gradle/wrapper/…        (Gradle 8.9, wrapper estándar)
├── app/build.gradle.kts                          (AGP 8.7.3, Kotlin 2.0.21, Compose BOM 2024.12.01)
├── app/src/main/AndroidManifest.xml              (LAUNCHER + LEANBACK_LAUNCHER, minSdk 23, target/compile 35)
├── app/src/main/res/values/{strings,themes}.xml  (label y tema fullscreen)
├── app/src/main/java/org/tivirust/spike/guide/
│   ├── MainActivity.kt     Activity única, modo inmersivo, dispatchKeyEvent (D-pad/OK/MENÚ/Back/long-press 400 ms),
│   │                       sincronización del IME con el foco, Back con IME visible
│   ├── GuideState.kt       Controlador de foco/estado: Screen, Overlay, Focus (sealed), memoria por ID, búsqueda, ajustes, detalle
│   ├── SyntheticData.kt    Generador determinista (3.000/50.000) + geometría de celdas en dp
│   ├── Tokens.kt           Tokens de docs/visual-spec.md §3 y geometría §4
│   ├── App.kt              Tema tv-material, entrada Composable, Rail, SheetHost (animación 180/140 ms), ToastHost, ensureIndexVisible
│   ├── GuideScreen.kt      Guía: grupos, preview, info, cabecera timeline, filas/celdas, línea «ahora», scroll mínimo
│   ├── OtherScreens.kt     Buscar, Fuentes, Ajustes, Detalle, Licencias, anillo de foco (2+3+2 dp), botones
│   ├── Icons.kt            Iconos propios dibujados con Canvas (24×24 virtual); sin fuentes de iconos ni assets ajenos
│   ├── Formats.kt          Hora/rango en es-ES, 24/12 h, progreso y estado
│   └── PerfProbe.kt        timestamp de tecla → primer callback de Choreographer (tag TiviRustSpike)
└── scripts/{build,install,measure}.sh, analyze_perf.py
```

- **Foco propio, no Compose focus:** `GuideState` guarda `focus` (Rail/Group/Channel/Cell/SettingsRow/DetailAction/SourceRow/SearchResult/SearchField/LicensesBody), `guideGridFocus` (última celda/canal de la rejilla) y `overlayReturnFocus` (disparador). `MainActivity.dispatchKeyEvent` intercepta D-pad/OK/MENÚ/Back/ESCAPE y los enruta; las teclas imprimibles y el IME pasan al `BasicTextField`. Esto da transiciones deterministas, scroll mínimo propio y facilidad para medir latencia; el foco de accesibilidad de Compose no se usa (ver §7).
- **Render:** una única `Box` raíz; coordenadas en dp dentro del área segura (48/27 Normal; 64/36 Amplios); `LazyColumn` para filas (3.000 canales), grupos, ajustes y resultados; `horizontalScroll` compartido por cabecera y todas las filas del timeline; celdas posicionadas por `leftDp = (inicio - ancla) × 4 dp/min` con ensanchado mínimo de 48 dp.
- **Animación:** apertura de hoja 180 ms (fade + 24 dp), cierre 140 ms, toast 150 ms, scroll horizontal 140 ms; «Reducir movimiento» las reduce a 0 y hace el scroll inmediato (el foco siempre es inmediato). **No** se anima geometría de foco ni se usa scale/sombra.
- **Hilos:** generación de datos en el hilo principal en `onCreate` (medida: 764 ms en debug en el emulador; total init 820 ms) antes de `setContent`; no hay carga asíncrona ni skeleton.
- **ViewModel/Hilt/Navegación:** no usados (no hacen falta en el spike).

## 3. Datos sintéticos

- Generador en la app (`SyntheticData.generate()`), **sin assets ni datos versionados**; semilla fija `0x54564952555354` («TVIRUST»); ancla temporal = reloj del dispositivo truncado al minuto (registrada en logcat: `anchorMs`, `generatedAtMs`) → la guía abre alrededor de «ahora». Determinista para una misma semilla + minuto de arranque.
- **3.000 canales** `Canal Demo 0001…3000` en 12 grupos de 250 (`Cine Demo`, `Deportes Demo`, `Documentales Demo`, `Series Demo`, `Infantil Demo`, `Noticias Demo`, `Música Demo`, `Cultura Demo`, `Viajes Demo`, `Cocina Demo`, `Naturaleza Demo`, `Internacional Demo`) + pseudo-grupos Favoritos (130 iniciales: múltiplos de 23), Recientes (12) y Todos los canales.
- **180 canales sin EPG** (`(i-1) % 50 ∈ {47,48,49}`) → «Sin guía» y «Sin información de programa»; con «Mostrar canales sin guía» desactivado se ocultan (Favoritos 130→122, Cine Demo 250→235, Todos 3000→2820).
- **50.000 programas exactos**: 2.820 canales con EPG; 2.060 reciben 18 programas y 760 reciben 17 → 2.060×18 + 760×17 = 50.000 (comprobado con `check` en runtime). Cada canal cubre desde 5–90 min antes de «ahora» hasta «ahora + 22 h» (el último programa se alarga para cubrir el horizonte); duraciones 10/15/30/45/60/90/120 min (los de 10 min ejercitan el mínimo de 48 dp).
- Títulos `Programa de ejemplo 00000…49999` con variantes largas (`— Maratón especial con entrevistas…`, `· Edición especial`, `(reposición)`); descripciones sintéticas largas en 1 de cada 3; nada de dominios, listas ni EPG reales.
- **Coste de generación medido (debug, emulador):** `genMs=764`, `totalInitMs=820` (varía entre arranques: 647–777 ms en medidas previas).

## 4. Mapa D-pad implementado

- **Guía (R1 rail / R2 grupos / G canal / T celdas):** R1: ↑↓ iconos, → grupos, OK ejecuta (Buscar→Búsqueda con foco en campo; Guía→rejilla recordada; Fuentes→Fuentes; Ajustes→hoja). R2: ↑↓ grupo (no cambia selección), → canal de la última fila/primera, ← rail Guía, OK aplica grupo, vuelve timeline a «ahora» y enfoca la celda del programa actual del primer canal (o su canal si no hay EPG). G: ↑↓ canal, → celda activa a la hora de referencia (o no-op sin EPG), ← grupo, OK sintoniza, MENÚ/long-press detalle. T: ←→ celdas con scroll horizontal mínimo (en la primera, ← pasa a G), ↑↓ fila a **la misma hora** (programa activo a la hora de referencia; si el canal destino no tiene EPG, va a su G; en bordes no-op), OK sintoniza, MENÚ/long-press detalle.
- **Hora de referencia:** `max(ahora, inicio del programa enfocado)`; se actualiza al enfocar celdas y se conserva al subir/bajar; cambiar de grupo la reinicia a «ahora». Documentado como decisión propia (la spec no fija el instante exacto).
- **Búsqueda:** campo (↑↓ resultados / campo, ← campo→rail, OK abre IME, ↓ primer resultado, ↑ primer resultado→campo, OK/MENÚ). Resultados: ↑↓, ← campo, OK canal sintoniza / programa abre detalle, Back → Guía con foco en icono Buscar. **Fuentes:** → fuente, ← rail, OK toast, Back → Guía con foco en icono Fuentes.
- **Ajustes:** ↑↓ filas (scroll mínimo; al enfocar Licencias se revela también el pie con versión y privacidad); OK/Izq/Der cambian; OK en Licencias abre hoja; Back en Licencias vuelve a Ajustes con foco en Licencias; Back en Ajustes cierra y devuelve foco al icono Ajustes.
- **Detalle:** ↑↓/←→ entre las 3 acciones; OK ejecuta; Back cierra y restaura el disparador. Foco inicial en «Ver ahora».
- **Foco inicial:** celda del programa actual del canal actual (`Canal Demo 0004`, programa 00057 en la corrida; varía con la hora) en «Todos los canales»; el ancla real depende del reloj.
- **Scroll mínimo:** vertical `ensureIndexVisible` (scrollBy del delta justo); horizontal `scrollTo/animateScrollTo` del mínimo para mostrar la celda completa; grupos y ajustes igual. Sin animación de foco ni reflujo.

## 5. Versiones y licencias

Todo lo añadido al APK es Apache-2.0 (AndroidX/Compose/Kotlin) y el código del spike es propio (el repo es GPL-3.0-or-later). No se empaqueta ninguna fuente, imagen ni icono de terceros; Roboto es la sans del sistema (OFL-1.1) y no se distribuye. No se ha usado nada de TiviMate (ni código, ni assets, ni textos, ni capturas).

| Componente | Versión | Licencia | Uso |
|---|---|---|---|
| Android Gradle Plugin | 8.7.3 | Apache-2.0 | build |
| Gradle (wrapper) | 8.9 | Apache-2.0 | build; `gradle-wrapper.jar` es el wrapper oficial |
| JDK | 21.0.9 (build) | GPL-2.0-with-Classpath-exception | build, no empaquetado |
| Kotlin + plugin Compose | 2.0.21 | Apache-2.0 | runtime/compilación |
| Compose BOM | 2024.12.01 → Compose UI/Foundation/Runtime/Animation **1.7.6** | Apache-2.0 | UI |
| `androidx.tv:tv-material` | 1.0.1 | Apache-2.0 | `MaterialTheme`/`Text` de Compose for TV |
| `androidx.activity:activity-compose` | 1.9.3 | Apache-2.0 | setContent / back dispatcher |
| Kotlin stdlib / kotlinx-coroutines (transitivas) | 2.0.21 / 1.7.3 | Apache-2.0 | runtime |
| Roboto del sistema (emulador) | provista por Android | OFL-1.1 (no empaquetada) | tipografía `FontFamily.SansSerif` |
| Iconos | propios | — | `Icons.kt` (Canvas) |

La hoja «Licencias de código abierto» muestra un resumen informativo con estos avisos; **no incluye los textos completos** de las licencias en el APK (limitación del spike; ver §7). No se ha generado SBOM.

## 6. Cómo se reproduce

Requisitos: JDK 21, Android SDK con platform 35 y build-tools 35.0.0, `adb` y un emulador arrancado. Gradle 8.9 se obtiene con el wrapper (se reutilizó la distribución cacheada en `local/wave2-ui/gradle-home/wrapper/dists/gradle-8.9-bin`, copiada de `.worktrees/wave2-ffi/local/gradle-home`; en una máquina sin caché, el wrapper la descarga). El `gradle` de Homebrew no se usa (falla por `libnative-platform.dylib`).

Desde la raíz del worktree:

```bash
# 0) SDK y JDK (los scripts usan estos valores por defecto; se pueden sobrescribir por entorno)
export JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-21.jdk/Contents/Home
export ANDROID_HOME="$HOME/Library/Android/sdk"
export GRADLE_USER_HOME="$PWD/local/wave2-ui/gradle-home"   # ya lo fijan los scripts
# local.properties (ignorado) es opcional si ANDROID_HOME está definido; si no:
printf 'sdk.dir=%s\n' "$ANDROID_HOME" > spikes/ui-shell/compose/local.properties

# 1) build (genera local/wave2-ui/evidence/build.log, apk-info.txt y copia el APK a local/wave2-ui/compose/)
spikes/ui-shell/compose/scripts/build.sh

# 2) instalar SOLO en emulator-5554 (se niega con otro serial)
spikes/ui-shell/compose/scripts/install.sh

# 3) medir (≈2 min; sobrescribe local/wave2-ui/evidence/*; exige la app instalada y 5554 libre)
spikes/ui-shell/compose/scripts/measure.sh
```

- Equivalente manual del build: `cd spikes/ui-shell/compose && GRADLE_USER_HOME=… ANDROID_USER_HOME=… ./gradlew --no-daemon :app:assembleDebug`. `gradle.properties` fija `kotlin.compiler.execution.strategy=in-process` para no depender de `~/.kotlin` (no escribible en el entorno de la sesión). `ANDROID_USER_HOME` apunta a `local/wave2-ui/gradle-home/android-user-home` porque `~/.android` no es escribible (keystore debug y analítica de AGP).
- `scripts/measure.sh` no toca 5556/5558, no hace `adb kill-server`, no reinicia emuladores, no usa root, no desinstala `ar.tvplayer.tv`; solo `force-stop`/`start` del paquete propio y teclas D-pad/OK/MENÚ/Back/Home inyectadas con `adb shell input keyevent`. Toma capturas con `adb exec-out screencap -p` (1920×1080 PNG) y salidas crudas de `dumpsys`/`top`/`logcat`.
- `scripts/analyze_perf.py logcat-cold.txt logcat-tour.txt logcat-scroll.txt` reproduce `perf-probe-stats.txt` a partir de los logs.
- **No se versiona:** APK, `build/`, `.gradle/`, `.kotlin/`, `local.properties`, `local/` (evidencia, gradería Gradle, APK). **Sí se versiona:** fuentes, wrapper (`gradlew`, `gradlew.bat`, `gradle-wrapper.jar`, `gradle-wrapper.properties`), scripts y este README. No hay datos sintéticos como asset (se generan en runtime).

## 7. Resultados medidos (reales)

Corrida final: **2026-12-25 10:23–10:25 CET**, `emulator-5554`, APK sha256 `9117c53…` (arriba). Todo lo demás son salidas crudas en `local/wave2-ui/evidence/`. El emulador es **AVD de teléfono/tablet** (`sdk_gphone64_arm64`, `userdebug`, 60 Hz, 320 dpi, 1920×1080); la app usa modo inmersivo para ocultar las barras.

### 7.1 Arranque (`am start -W`)

| Caso | LaunchState | TotalTime | WaitTime |
|---|---|---:|---:|
| Frío #1 (tras instalar; primera apertura del proceso) | COLD | 2205 ms | 2206 ms |
| Frío #2 (force-stop + start) | COLD | 2005 ms | 2006 ms |
| Frío final (force-stop + start, estado deja app en primer plano) | COLD | 1755 ms | 1756 ms |
| Caliente (Home + `am start -W`; proceso vivo) | HOT | 322 ms | 326 ms |

`app onCreate`: `genMs=764`, `totalInitMs=820`, 3.000 canales / 50.000 programas, `anchorMs=1798190580000` (10:23 local), `density=2.0`, `fontScale=1.0`. La generación es síncrona antes del primer frame. (En arranques previos de prueba: 647–777 ms de generación.) El arranque varía entre ejecuciones; la primera apertura tras instalar suele ser la más lenta.

### 7.2 Respuesta percibida — PerfProbe (tecla → primer callback de Choreographer)

155 eventos medidos (D-pad, OK, MENÚ, Back, long-press) en el tour + estrés de scroll. **`frameLatencyMs` = timestamp del evento → primer callback de Choreographer en el hilo principal**; no incluye scan-out/pantalla y la entrada se inyecta por adb. Valores en ms:

| Ámbito | n | p50 | p95 | máx | media |
|---|---:|---:|---:|---:|---:|
| Todas las teclas | 155 | 14 | 25 | 48 | 14,7 |
| `frameDelayMs` (dispatch→frame) | 155 | 12 | 23 | 30 | 12,7 |
| `inputAgeMs` (timestamp→dispatch) | 155 | 2 | 4 | 18 | 2,0 |

Por fase: vertical p50 20/p95 48/máx 48 (n=6); timeline 12/21/21 (n=8); grupos 13/19/21 (n=20); ajustes 14/24/27 (n=53); detalle 15/19/19 (n=9); búsqueda 10/30/30 (n=14); fuentes 18/24/24 (n=5); estrés de scroll (40 pulsaciones) 14/25/45 (n=40). Por tecla: DOWN p50 13/p95 29 (n=71); RIGHT p50 20/p95 27 (n=12); OK p50 16/p95 30 (n=14); LONG_OK n=1 19 ms. Detalle y percentiles exactos en `perf-probe-stats.txt`. **No es una medición de TV real ni de mando físico**; son valores cuantizados por el vsync de 60 Hz del emulador.

### 7.3 `dumpsys gfxinfo` (reset antes / resumen después; salida cruda en `gfxinfo-tour.txt` y `gfxinfo-scroll.txt`)

| Ventana | Frames | Janky (moderno) | Janky legacy | p50 | p90 | p95 | p99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tour completo (frío + D-pad/hojas/búsqueda/fuentes) | 388 | 202 (52,06 %) | 105 (27,06 %) | 18 ms | 40 ms | 53 ms | 81 ms |
| Estrés de scroll (30 ↓ + 10 ↑) | 123 | 52 (42,28 %) | 19 (15,45 %) | 18 ms | 34 ms | 46 ms | 77 ms |

Contadores del tour: Missed Vsync 10; High input latency 250; Slow UI thread 57; Slow bitmap uploads 0; Slow issue draw commands 148; Frame deadline missed 202. Estrés: Missed Vsync 5; High input latency 76; Slow UI thread 18; Slow issue draw commands 32; Frame deadline missed 52. **Lectura honesta:** el jank de `gfxinfo` es alto en el emulador (52 % / 42 %); conviven con p50 de foco de 14 ms. Es un build **debug** sobre emulación de CPU/GPU por software, con frames de animación de hojas (180 ms) y scroll; no se ha aislado la causa ni comparado con release/TV real. El tour incluye esperas y animaciones; la ventana de gfxinfo cuenta todos los frames, no solo los de foco. No se presenta como rendimiento de producto.

### 7.4 Memoria y CPU

| Métrica | En reposo (frío, guía inicial) | Tras el tour D-pad |
|---|---:|---:|
| TOTAL PSS (`dumpsys meminfo`) | 113.921 KB | 136.292 KB |
| TOTAL RSS | 202.552 KB | 231.804 KB |
| Java Heap | 50.048 KB | 56.632 KB |
| Native Heap | 20.184 KB | 24.088 KB |
| Graphics | 0 KB | 0 KB |
| `top -b -n 1` RES | 203 MB (10,2 % MEM) | 224 MB (11,3 % MEM) |
| `top` %CPU (muestra instantánea) | 0,0 % | 0,0 % |
| `top` TIME+ acumulado | 0:03,51 | 0:08,34 |

`top -b -n 1` es una **foto instantánea**, no una medida sostenida (0 % en ambos casos); no se ha medido CPU media, energía, temperatura ni crecimiento de memoria en 1 h. Con 2 GB de RAM en el emulador. Gráficos 0 KB es lo que reporta `dumpsys` (render por software/emulador). Archivos: `meminfo.txt` (idle + post-tour), `meminfo-idle.txt`, `meminfo-after.txt`, `top.txt`, `top-idle.txt`, `top-after.txt`.

### 7.5 Comprobaciones funcionales observadas (logcat + capturas)

- 115 eventos con PerfProbe en el tour (teclas D-pad/OK/MENÚ/Back/LONG_OK que cambiaron estado) + 40 en el estrés = 155; varias pulsaciones del guion son no-op o quedan fuera del probe (p. ej. ↓ sobre el último resultado). Sin crashes ni ANR en las líneas capturadas (`logcat -s TiviRustSpike`; no se hizo un barrido completo de errores del sistema).
- Back en raíz de la rejilla: `topResumedActivity` pasa a `NexusLauncherActivity` (`back-root.txt`); la app queda en segundo plano hasta el siguiente arranque.
- Back en hojas: Detalle y Ajustes cierran y restauran foco por ID (logcat: `overlay=none focus=cell_4_57` / `rail:settings` / `result_p_120`); Licencias → Ajustes con foco en Licencias → Back → rail Ajustes.
- Búsqueda: consulta `Canal Demo 00` → 99 canales, 0 programas; `Canal Demo 001` → 10 canales (`22-buscar-resultados-canales.png` muestra 99 con la consulta inicial); tras editar a `Programa de ejemplo 0012` → 0 canales, 10 programas; primer resultado `Programa de ejemplo 00120 (reposición)` (canal 7); OK abre Detalle del programa 120 (`24-detalle-desde-buscar.png`); Back restaura foco en el resultado (`25-...`); Back en raíz de Búsqueda vuelve a Guía con foco en el icono Buscar; Fuentes se abre desde el rail y su OK muestra toast de solo lectura (`26-fuentes.png`, `27-fuentes-toast.png`).
- Ajustes: Márgenes Amplios aplicado al instante y visible tras cerrar (`10-guia-margenes-amplios.png`, 5 filas, timeline 372 dp, info 328 dp); 12 h + sin EPG + preview off (`16-...png`: contadores 235/122/…, «Vista previa desactivada», cabecera «10:23 a. m.»); footer/versión visible al enfocar Licencias (`13-...png`); Licencias con scroll (`14/15-...png`).
- Detalle: favorito añadido cambia la etiqueta a «Quitar de favoritos» (`18-...png`); «Ver ahora» cierra, restaura foco y sintoniza el canal con toast (`19-...png`); MENÚ y long-press (`input keyevent --longpress 23`) abren la hoja (`20-...png`).
- Warm: tras Home + `am start -W`, la app vuelve con foco en el icono Fuentes y el estado de sesión (`28-warm-restaurado.png`).

### 7.6 Capturas finales (`local/wave2-ui/evidence/screenshots/`, PNG 1920×1080, propias y sintéticas)

| Archivo | Contenido |
|---|---|
| `00-guia-final.png` | Estado final dejado en primer plano: guía inicial (tras frío, tras limpiar estrés de scroll). |
| `01-guia-inicial.png` | Guía inicial tras frío #1: foco en celda del programa actual del canal 4. |
| `02-guia-scroll-canales.png`, `03-guia-timeline-derecha.png`, `04-guia-foco-canal.png` | Scroll vertical mínimo, scroll horizontal con foco en celda futura, foco en celda de canal. |
| `05-grupo-foco.png`, `06-grupos-scroll.png`, `07-grupo-seleccionado.png` | Foco en grupo distinto del activo, scroll de grupos, Cine Demo seleccionado con foco en primer canal. |
| `08-ajustes.png`, `09-ajustes-margenes-amplios.png` | Hoja de Ajustes y Márgenes=Amplios aplicado al instante. |
| `10-guia-margenes-amplios.png` | Guía con márgenes Amplios: 5 filas, timeline 372 dp. |
| `11-ajustes-12h-movimiento-reducido.png`, `12-ajustes-guia-sin-epg-preview-off.png`, `13-ajustes-licencias-pie.png` | Ajustes con 12 h/Reducir movimiento; sin EPG/Preview off; foco en Licencias con pie de versión y privacidad. |
| `14-licencias.png`, `15-licencias-scroll.png` | Hoja de Licencias y tras 4 ↓. |
| `16-guia-12h-sin-epg-preview-off.png` | Guía con 12 h, canales sin guía ocultos y preview desactivada. |
| `17-detalle.png`, `18-detalle-favorito.png`, `19-guia-ver-ahora-toast.png`, `20-detalle-longpress.png` | Detalle (anillo+filo en «Ver ahora»), favorito, «Ver ahora» con toast, long-press OK. |
| `21-buscar-campo.png` … `25-buscar-back-restaura-foco.png` | Buscar con IME, resultados de canales, resultados de programas, Detalle desde Buscar, Back restaura foco. |
| `26-fuentes.png`, `27-fuentes-toast.png` | Fuentes y toast de solo lectura. |
| `28-warm-restaurado.png` | Reanudación tras Home (foco en rail Fuentes). |
| `29-tras-back-raiz.png` | Escritorio tras Back en raíz de la guía. |
| `30-guia-scroll-stress.png` | Guía tras 30 ↓ + 10 ↑ (foco en canal 24, scroll virtualizado). |

Otras salidas: `device-info.txt`, `install.txt`, `launch-cold.txt`, `launch-warm.txt`, `launch-cold-2.txt`, `launch-cold-final.txt`, `dpad` → `logcat-tour.txt`/`dpad sequence` en `measure.sh` y `logcat-*`, `gfxinfo-reset.txt`, `gfxinfo-tour.txt`, `gfxinfo-scroll-reset.txt`, `gfxinfo-scroll.txt`, `meminfo*.txt`, `top*.txt`, `logcat-cold.txt`, `logcat-tour.txt`, `logcat-scroll.txt`, `logcat-perf.txt`, `logcat-after-back-root.txt`, `perf-probe-stats.txt`, `back-root.txt`, `final-state.txt`, `apk-info.txt`, `build.log`, `measure-run.txt`.

## 8. Incidencia de guion y correcciones (honestidad)

1. **Primera corrida (10:17–10:19, descartada y regenerada).** El guion de medición hacía `OK` en un resultado de programa, `Back`, y luego `↑`, `←`, `Back`. En esa versión el IME seguía visible tras mover el foco a un resultado (solo se ocultaba con `keyboard?.hide()`, que no bastó). Con el IME visible, el sistema consumió esas teclas: el `Back` cerró el teclado en vez de la hoja/resultado, y las capturas `25/26/27` de esa corrida quedaron mal etiquetadas (mostraban Detalle/Búsqueda en lugar de Fuentes). **Corrección aplicada:** `MainActivity` sincroniza el IME con el foco tras cada tecla (`InputMethodManager.hideSoftInputFromWindow` + `WindowInsetsControllerCompat.hide(ime)`), de modo que al bajar a resultados o salir del campo el teclado se cierra; además el guion final usa `Back` en la raíz de Búsqueda para volver a Guía y luego rail→Fuentes. **La corrida final (10:23–10:25) regeneró todas las capturas y salidas; `25/26/27` actuales son correctas (verificado en logcat y en imagen: Fuentes y su toast).** No quedan capturas mal etiquetadas en `local/wave2-ui/evidence/screenshots/`.
2. **Back con IME visible:** si el teclado está abierto, el primer Back lo oculta (lo consume el sistema; no llega a la app); el segundo Back ejecuta el Back de la app. `handleBackOrExit` también oculta el IME si detecta foco en el campo con teclado visible. En TV real con teclado del sistema el comportamiento puede variar (no verificado).
3. **Densidad / perfil del emulador:** el dispositivo disponible era `sdk_gphone64_arm64` userdebug (no una imagen Android TV). La app oculta barras con modo inmersivo; las capturas son 1920×1080 a 320 dpi (960×540 dp). No se ha probado en una imagen TV real de Google TV ni en TV física.
4. **Long-press:** umbral propio de **400 ms** (la spec dice ~500 ms) para poder verificarlo con `adb shell input keyevent --longpress 23`, que inyecta ~414 ms; con mando real el umbral sería 400 ms. El flag `FLAG_LONG_PRESS` también se acepta. Feedback visual = foco invertido inmediato (sin háptica).

## 9. Desviaciones y limitaciones conocidas

**Desviaciones de la spec (intencionadas o de alcance):**
- **Preview** estático del canal **enfocado** (no del sintonizado), sin Media3 ni vídeo; «Ver ahora» solo sintoniza (marca actual + toast).
- **Reproductor/HUD, overlay de canales P-03, menú contextual C-01, diálogos C-02, editor P-08, estados de carga/vacío/error/offline, skeleton, búsqueda con historial**: no implementados. MENÚ/long-press en la rejilla abre directamente Detalle, no C-01.
- **Detalle:** descripción con elipsis a 4 líneas (Normal) / 3 (Amplios), **sin scroll**; no hay foco en el cuerpo de descripción. Acciones en columna (no en fila); Izq/Der y ↑↓ recorren las 3 acciones.
- **Ajustes:** valores en **memoria de sesión**, no persistentes (spec pide persistencia); «Versión» y nota de privacidad no enfocables; sin secciones adicionales; `Ajustes` no se abre desde ningún sitio salvo rail.
- **Amplios:** timeline 404→372 dp y **panel de información 360→328 dp** (preview sigue 256×144); 5 filas; sheet 360×468. La spec solo describe que el timeline absorbe la pérdida.
- **Columna de grupos:** el contador (micro) se oculta cuando la etiqueta no cabe (p. ej. «Todos los canales», «Documentales Demo», «Nacional…»): con 180 dp y 16 sp w500 no caben etiqueta + contador; se prefirió nombre completo. No hay grupos vacíos en los datos, así que «Ver todos los canales» no existe.
- **Canal:** la estrella de favorito es un **badge de 12 dp sobre el logo** (no un icono de 16 dp aparte) y el indicador de actual es barra de 3 dp + Play de 12 dp, para que «Canal Demo 000N» quepa completo en 220 dp; el número reserva 33 dp (4 dígitos), no 28. El nombre completo va en panel/detalle/Teléfono.
- **Foco modelo B** (anillo 3 dp + filo 2 dp, hueco 2 dp) se dibuja **fuera** de la pieza en botón primario y campo de búsqueda (7 dp); en filas/celdas/hojas se usa inversión (modelo A). El toggle de Ajustes no lleva anillo propio: la fila entera se invierte y el valor cambia de texto.
- **Búsqueda:** OK en canal lo sintoniza (no hay reproductor); MENÚ en resultado de canal muestra su programa actual; edición con IME/teclado; sin historial. Límite de 30 resultados por grupo con nota «Mostrando 30 de N». La tecla `MOVE_HOME/END/DEL` se pasan al campo; el D-pad se gestiona en la app.
- **Time/format:** fechas y horas con `es-ES`; 12 h usa `a. m./p. m.`; el rango de 12 h en el panel usa barra de 48 dp para caber.
- **Texto grande / RTL / i18n:** copy en español incrustado en Kotlin (sin recursos es/en); alturas fijas en dp → **no** se garantiza fontScale > 1.0; no se ha probado RTL forzado. La spec pide 1.0–2.0× y RTL preparado; queda fuera de este spike.
- **Iconos** propios (Canvas) con formas simples, no Phosphor; no se han añadido fuentes. `supportsRtl=false`.
- **Versión de la app:** `0.1.0-spike` (build 1), debug; sin release/minify; sin firma de release.

**No verificado (NO VERIFICADO):**
TV real (ninguna), overscan real, mandos físicos (D-pad/OK/MENÚ/Back/CH+/−), TalkBack/Switch Access (solo hay `contentDescription`/`selected`/`stateDescription`/`role` básicos; el foco de accesibilidad de Compose no se usa y no se ha ejecutado TalkBack), latencia de pantalla/scan-out, 4K o 4K a 320 dpi, otras densidades, 32 idiomas/RTL, escalado de texto 1.0–2.0×, Media3/preview vivo/audio/subtítulos/HUD, 1 h de uso, memoria sostenida/estrés prolongado, CPU media/energía/temperatura, release build, y comparación lado a lado con TiviMate (las capturas de TiviMate no están en esta carpeta ni en Git; viven en `local/wave2-ui/reference/`, fuera de este scope). `gfxinfo` alto en el emulador no debe extrapolarse a TV real.

## 10. Clean-room y procedencia

Código, copy, iconos, tokens y capturas son propios de esta tarea (sin copiar smali/XML/textos/iconos/fuentes de TiviMate). Los únicos valores coincidentes con la referencia son los tokens numéricos que fija `docs/visual-spec.md` (hex, dp, ms). Datos 100 % sintéticos generados en el dispositivo; no se han leído informes internos ni informes de coste. No se han usado assets de TiviMate ni capturas de terceros en la app, en `spikes/` ni en Git.
