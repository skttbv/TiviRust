# Runbook de validación en TV real (AG-011)

**Estado:** protocolo **ejecutado parcialmente el 2026-12-26** en D01 (TCL) y D02 (NVIDIA Shield); **gate NO cerrado**; recomendación **HOLD**; resultados en [tv-real-2026-12-26.md](../spikes/tv-real-2026-12-26.md) (0/20 a 1 h; el owner detuvo los soaks largos) · **Fecha:** 2026-12-25 (runbook), ejecución 2026-12-26 · **Issues:** AG-011 ([#29](https://github.com/skttbv/TiviRust/issues/29)), AG-010 ([#7](https://github.com/skttbv/TiviRust/issues/7)); informa [#2](https://github.com/skttbv/TiviRust/issues/2) y [#3](https://github.com/skttbv/TiviRust/issues/3) · **Decisión:** [CONT-02/CONT-03](../decisions/2026-12-25-continuacion-fase-0.md)

**Base documental:** [testing.md](../testing.md) (§5 matriz de dispositivos y §6 formato de evidencia), [roadmap](../roadmap.md) («Estado del gate (2026-12-26)» y Fase 0), [ADR-0002](../adr/0002-ui-shell-spike.md), [playback.md](../spikes/playback.md), [ui-shell.md](../spikes/ui-shell.md), [guide-scale.md](../spikes/guide-scale.md), [visual-spec](../visual-spec.md), [design/qa-checklist](../design/qa-checklist.md), [spikes/playback/README.md](../../spikes/playback/README.md), [spikes/ui-shell/README.md](../../spikes/ui-shell/README.md), [spikes/ui-shell/compose/README.md](../../spikes/ui-shell/compose/README.md), [tools/fixtures/streams/README.md](../../tools/fixtures/streams/README.md), [compliance](../compliance/README.md).

> **Ejecución y evidencia.** El protocolo se ejecutó **parcialmente** el 2026-12-26 en D01 (TCL) y D02 (NVIDIA Shield); resultados, límites y recomendación HOLD en [tv-real-2026-12-26.md](../spikes/tv-real-2026-12-26.md). **0/20 ejecuciones válidas de 1 h** (S03/S04 inválidos por suspensión del host, S05 detenido por el owner, S01 live fallido por borde live); el owner detuvo los soaks largos. El gate NO se cerró con la sesión. Este runbook conserva el protocolo; no es evidencia por sí mismo. Todo lo medido en la ola 2 es de **emuladores Android 15 de teléfono con perfil TV (D05–D07)** o de escritorio, y **no equivale a una TV real**.

## 0. Reglas de la sesión

1. **Solo TV Android real para lo que exige TV real.** Un emulador (Android TV o teléfono con perfil TV) no sustituye a D01/D02; sus resultados se etiquetan como emulador y no cuentan para los criterios de TV real.
2. **Datos sintéticos y loopback.** Listas, EPG, streams y subtítulos salen de `tools/fixtures/` (semillas fijas, `.invalid`/`.test` o loopback). Nada de listas, proveedores, cuentas, credenciales, backups `.tmb`, tokens ni capturas con datos personales. No se leen informes internos ni se versionan capturas de TiviMate.
3. **APKs y crudos no se versionan.** Los APKs se construyen desde fuentes versionadas del commit en prueba; se registra su SHA-256. Evidencia cruda y capturas viven en `local/tv-real/` (ignorado por Git). En issues/docs solo va el resumen saneado.
4. **18/20 se mide solo sobre los 20 jugables** (S01–S14 + S21–S26) con **ejecuciones de 1 h identificadas** (build, dispositivo, duración real, `manifest_sha256`, fecha). S15–S20 (4 de error + 2 de recuperación) se informan **aparte** y nunca cuentan como éxitos ni en el numerador. Un smoke no es una prueba de 1 h; un emulador no es una TV.
5. **La sesión no cierra el gate ni decide alcance o ADR.** Produce evidencia y una recomendación para #29 y AG-010; la aceptación de ADR-0002, el cierre de Fase 0 y el arranque de Fase 1 son del owner/Lead.
6. **Nada de cambios de producto.** Se instalan prototipos/harness de spike (`spikes/**`), no una app de producto (no existe). No se abre implementación de Fase 1 ni se modifica el alcance, la matriz o el criterio durante la sesión; si algo no encaja, se documenta y se escala.

## 1. Objetivo y decisiones que informa

La sesión busca evidencia real para:

- **#29 (AG-011):** confirmar D01/D02 (y D03 si procede), ejecutar la matriz de shell/guía y la de reproducción, y recomendar al owner si el gate puede cerrarse.
- **#7 (AG-010):** alimentar el «Estado del gate» con resultados de TV real: 18/20 a 1 h (o decisión explícita del owner sobre matriz/criterio), guía 3.000/50.000 usable con mando físico, overscan, legibilidad, TalkBack/escala/RTL y gama media.
- **ADR-0002:** cubrir la condición 1 (TV real) y parte de la 3 (accesibilidad); confirmar o reabrir la shell. Las condiciones 2 (release/perfilado/presupuesto) y 5 (empaquetado/SBOM) no se cierran con prototipos debug (ver §9).
- **#2 y #3:** actualizar AG-002 (reproducción) y AG-004 (guía/EPG) con evidencia de TV real o con los límites que impidan cerrarlos.
- **D-03:** validar o ajustar la geometría de la guía con datos reales; no se congela antes.

## 2. Dispositivos, cuentas y accesos

### 2.1 Qué se necesita

| ID | Qué es | Requisitos | Estado a 2026-12-25 |
|---|---|---|---|
| **D01** | TV Android real de gama media, 1080p. | Android 9–15; mando físico; 1080p; adb (USB o red) o, como mínimo, instalación local; red Ethernet/Wi-Fi para adb si aplica. Idealmente SoC tipo Amlogic de gama media/baja. | **Confirmada y usada el 2026-12-26:** TCL Smart TV, Android 11/API 30, `armeabi-v7a`, 1080p, 2 GB, Wi-Fi, adb por red (datos en el informe). Esta columna era la foto a 2026-12-25. |
| **D02** | Segunda TV Android real, idealmente 4K y de otro fabricante/gama. | Android 9–15; mando físico; 1080p mínimo; 4K opcional; adb o instalación local. | **Confirmada y usada el 2026-12-26:** NVIDIA Shield Android TV, Android 11/API 30, `arm64-v8a`, panel 4K con override 1920×1080, 3 GB, Wi-Fi + `NVIDIA SHIELD Remote` (misma pantalla que D01 por HDMI). |
| **D03** | Tercer entorno, **solo si el owner lo confirma**: otra TV real o un emulador Android TV con imagen TV. | Si es emulador, se etiqueta «emulador Android TV» y no sustituye a D01/D02. | No disponible en el host (sin AVD ni imagen Android TV); no es requisito si hay D01/D02. |

- **Mínimo para una sesión útil:** **una TV real** con mando físico y adb. Para el cierre del gate (al menos una TV real en la condición 1 de ADR-0002 y en #29) basta una TV válida; para el criterio de Fase 1 «dos TV reales de gama distinta» y para una validación más robusta se necesitan **D01 y D02**. Con una sola TV se registra la evidencia disponible y se declara el límite (no se afirma «dos TV»).
- **4K:** si D02 no es 4K o no hay contenidos 4K disponibles, se registra «4K no verificado»; no se simula ni se extrapola.
- **Android 9 y el harness de reproducción:** el prototipo de shell tiene `minSdk 23` (instala en Android 9+); el **harness Media3 tiene `minSdk 29` (Android 10+)**. En una TV Android 9 no se puede instalar el harness tal cual. No se cambia `minSdk` en la sesión; se documenta el límite y se pide una TV Android 10+ o una decisión del Lead/owner con build y verificación nuevos. Para la guía, Android 9 sí permite el prototipo.
- **adb es obligatorio para la sesión de reproducción:** las URLs del harness solo admiten loopback/`.invalid`/`.test`; el acceso al servidor del host exige `adb reverse` desde el dispositivo. Sin adb no hay forma de llegar al loopback del host ni de recoger evidencia; no se usa una IP LAN (el harness la rechaza). Sin adb, el prototipo de shell solo permite observación cualitativa y fotos, sin métricas (`am start -W`, `gfxinfo`, `meminfo`).
- **No se necesita cuenta ni servicio externo** para la prueba; no se conecta a proveedores reales. La red del host solo se usa para el build (dependencias Gradle) y, si acaso, `adb` por red.

### 2.2 Comprobación y registro de la TV

Antes de instalar nada, confirmar con el owner y anotar (sin publicar serial, MAC ni IP):

```bash
export TV="<serial-de-la-TV>"        # sale de: adb devices -l (no publicar el serial)
adb devices -l
adb -s "$TV" shell getprop ro.product.manufacturer
adb -s "$TV" shell getprop ro.product.model
adb -s "$TV" shell getprop ro.build.version.release
adb -s "$TV" shell getprop ro.build.version.sdk
adb -s "$TV" shell getprop ro.product.cpu.abi
adb -s "$TV" shell getprop ro.product.cpu.abilist
adb -s "$TV" shell getprop ro.build.characteristics
adb -s "$TV" shell wm size
adb -s "$TV" shell wm density
adb -s "$TV" shell settings get system font_scale
adb -s "$TV" shell dumpsys media.player > /tmp/media-player.txt   # guardar en local/tv-real/<ID>/device/
```

- Confirmar y registrar en [testing.md](../testing.md) §5: fabricante, modelo, Android/API, ABI, pantalla (resolución/densidad), red (Ethernet/Wi-Fi), mando físico disponible y responsable de acceso. Usar los alias **D01/D02/D03** en la documentación pública; no publicar números de serie ni direcciones.
- Comprobar el mando físico: D-pad, OK, Back, Menú, long-press OK; anotar si tiene CH+/−, volumen, Play/Pausa, Home u otras teclas. Si falta alguna, registrar el límite.
- Ajustes de la TV para la sesión: activar Opciones de desarrollador/depuración USB (o adb por red), autorizar el host; desactivar temporalmente protector de pantalla/ahorro de energía y actualizaciones automáticas para no interrumpir los soaks; anotar el modo de imagen (overscan: «Just Scan»/«Screen Fit»/«Original»/«16:9», etc.). **Restaurar** los ajustes personales (fuente, RTL, zoom, sueño, TalkBack, modo de imagen) al terminar.
- Con `adb shell dumpsys media.player` (salida completa guardada en local) se obtiene el inventario de decodificadores de la TV antes de la matriz: H.264, HEVC (8/10 bits), AAC, AC-3/E-AC-3, MP2, etc. No se asume que una TV tenga los mismos códecs que el emulador D05 ni que los tenga distintos: se registra lo observado.

## 3. Qué se instala y cómo se construye (solo desde fuentes versionadas)

Se instalan **prototipos/harness de spike**, no producto. Se construyen desde el commit en prueba (anotar `git rev-parse HEAD` y `git status --short`); **no se reutilizan APKs de `local/wave2-*` de sesiones anteriores**. Los APKs no se versionan; se registra tamaño y SHA-256.

Requisitos de host (según los README de cada spike): JDK 21, Android SDK con platform 35 y build-tools, `adb`; Python 3.10+; `ffmpeg`/`ffprobe` 8.0.1 solo para generar fixtures. El build descarga Gradle/dependencias (Google Maven, Maven Central, `services.gradle.org`); las pruebas en sí no acceden a red externa.

### 3.1 Preparación del host y fixtures

```bash
# Desde la raíz del repositorio
git rev-parse HEAD && git branch --show-current && git status --short

# Fixtures sintéticos desde limpio y verificación (host; ~2–3 min)
python3 tools/fixtures/generate.py clean
python3 tools/fixtures/generate.py all
python3 tools/fixtures/generate.py verify
# Anotar los conteos y el manifest_sha256 que imprime verify para streams, guide y sources.
# Referencia de la ola 2 (ffmpeg/ffprobe 8.0.1): streams manifest_sha256 d7cd14ca…;
# si cambia el generador o la build de ffmpeg, el valor válido es el de la sesión.
python3 tools/fixtures/generate.py list
```

Salidas en `tools/fixtures/out/` (ignorado). `out/streams/manifest.json` y `out/guide/manifest.json` son la fuente del `manifest_sha256` que hay que citar en cada evidencia. `tools/fixtures/out/` puede contener salidas de una generación previa: `clean` + `all` + `verify` deja la matriz de 26 escenarios y la guía 3.000/50.000.

### 3.2 Prototipo de shell y guía (Compose for TV)

Fuente: [`spikes/ui-shell/compose/`](../../spikes/ui-shell/compose/README.md). Requiere JDK 21, Android SDK 35 y Gradle 8.9 (wrapper).

```bash
cd spikes/ui-shell/compose
# local.properties está ignorado por Git; alternativa a ANDROID_HOME exportado
printf 'sdk.dir=%s\n' "${ANDROID_HOME:-$HOME/Library/Android/sdk}" > local.properties
./scripts/build.sh                 # Gradle 8.9; deja log y copia el APK a local/wave2-ui/compose/
cd ../../..
shasum -a 256 local/wave2-ui/compose/tivirust-guide-spike-debug.apk 2>/dev/null || \
  sha256sum local/wave2-ui/compose/tivirust-guide-spike-debug.apk

adb -s "$TV" install -r local/wave2-ui/compose/tivirust-guide-spike-debug.apk
adb -s "$TV" shell pm list packages | grep org.tivirust.spike.guide
```

- Paquete `org.tivirust.spike.guide`, Activity `org.tivirust.spike.guide/.MainActivity`. Se instala como app Android normal (declara `LAUNCHER` y `LEANBACK_LAUNCHER` propios); no es app de producto ni tiene servicios.
- **No usar `install.sh` ni `measure.sh` en TV real:** ambos rechazan cualquier serial distinto de `emulator-5554` (por diseño del spike). `build.sh` no tiene esa restricción. Para la TV se instala con `adb install` y se ejecuta el protocolo manual de §4.
- El prototipo es **debug** (sin release/minify/baseline profile), con UI y datos sintéticos en memoria; no tiene Media3, red, persistencia, TalkBack completo, RTL ni preview en vivo. Sus límites conocidos están en [spikes/ui-shell/compose/README.md](../../spikes/ui-shell/compose/README.md) §9 y [ui-shell.md](../spikes/ui-shell.md) §8.

### 3.3 Harness de reproducción Media3

Fuente: [`spikes/playback/`](../../spikes/playback/README.md). Requiere JDK 21, Android SDK 35 y Gradle 8.9 (el lanzador de texto lo obtiene); la TV debe ser **Android 10+ (API 29+)**.

```bash
cd spikes/playback
export JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-21.jdk/Contents/Home   # o el JDK 21 local
export ANDROID_HOME="$HOME/Library/Android/sdk"
./gradlew :app:assembleDebug
cd ../..
# APK (desde la raíz): local/wave2-playback/build/app/outputs/apk/debug/app-debug.apk
shasum -a 256 local/wave2-playback/build/app/outputs/apk/debug/app-debug.apk 2>/dev/null || \
  sha256sum local/wave2-playback/build/app/outputs/apk/debug/app-debug.apk

adb -s "$TV" shell getprop ro.build.version.sdk      # debe ser >= 29 para el harness
adb -s "$TV" install -r local/wave2-playback/build/app/outputs/apk/debug/app-debug.apk
adb -s "$TV" shell pm list packages | grep org.tivirust.spike.playback
```

- Paquete `org.tivirust.spike.playback`, Activity `org.tivirust.spike.playback/.PlaybackActivity`; sin launcher, se lanza con `am start`. Solo pide `INTERNET`; valida que la URL sea loopback/`.invalid`/`.test` y no tiene telemetría ni SDKs de terceros. El contrato completo de extras, eventos y límites está en [spikes/playback/README.md](../../spikes/playback/README.md) §4–§10.
- El APK de referencia de la ola 2 y su hash (`af9f1981…`, 10.891.242 B) son de **D05**; un build nuevo desde el commit de la sesión tendrá otro hash. Registra el de la sesión.
- Los scripts `run_scenario.sh` y `run_matrix.py` **sí** aceptan `--serial`/`--serial "$TV"`; su uso está en §5. No uses el valor por defecto (`emulator-5556`).
- La orquestación completa de la ola 2 (`runner/`) y los crudos viven en `local/wave2-playback/` (ignorado) y no se versionan; para la TV se usan los scripts versionados (runner de referencia) o se ejecuta `run_scenario.sh` por escenario.

### 3.4 FFI y packaging: opcionales y fuera de esta matriz

Los spikes de FFI (`spikes/ffi/`) y packaging (`spikes/packaging/`) no se instalan en D01/D02 para esta validación: no son producto, su evidencia es de emulador/escritorio y no demuestran TV real. Si el Lead quiere ampliar evidencia, se construyen y ejecutan por separado, se etiquetan como spike y **no** cuentan para la matriz de 18/20, la guía ni el cierre del gate. El APK de packaging no es una app de producto.

## 4. Sesión A — shell y guía en TV real

Duración orientativa: 45–90 min de interacción por TV (sin contar imprevistos). Todo lo que se registre debe distinguir lo observado de lo no verificado.

### 4.1 Preparación e instalación

1. Aplicar §2.2 y §3.2. Dejar la TV despierta y sin salvapantallas; cerrar apps que puedan tapar la pantalla; comprobar que la app instalada es la del commit registrado.
2. Arranque en frío: `am force-stop` + `am start -W` (tres veces); anotar `LaunchState`, `TotalTime`, `WaitTime`. Anotar `genMs`/`totalInitMs` y `channels=3000 programs=50000` en `logcat -s TiviRustSpike`.
3. Arranque en caliente: Home + `am start -W`; anotar `HOT`.
4. `dumpsys gfxinfo org.tivirust.spike.guide reset` justo antes del tour; `logcat -c`; `dumpsys meminfo` en reposo; captura inicial.

### 4.2 Matriz de pruebas

Usar el **mando físico** para todo el recorrido de foco y navegación. Se puede usar `adb shell input keyevent` solo para el estrés reproducible de scroll (30 abajo + 10 arriba) y capturas, indicando que esa parte no valida el mando físico. Si se usa el mando físico para el estrés, anotar el método y la duración.

| Área | Qué comprobar | Referencia / resultado a registrar |
|---|---|---|
| **D-pad y foco (guía)** | Rail (4 iconos: Buscar, Guía, Fuentes, Ajustes), grupos, columna de canales, celdas del timeline y filas; foco visible y predecible; scroll mínimo; OK; ↑↓/←→; foco al cambiar de grupo; memoria de foco. | Mapa implementado en [ui-shell/compose/README.md](../../spikes/ui-shell/compose/README.md) §4; contrastar con [visual-spec](../visual-spec.md) §6. Registrar cada paso, si el foco se pierde, se queda atrapado o el scroll salta. |
| **Long-press, MENÚ y Back** | MENÚ y long-press OK físico abren Detalle; valorar el umbral de 400 ms del prototipo frente al ~500 ms de la spec; Back cierra hojas y restaura foco por ID; Back en raíz sale; Home + volver conserva foco/estado de sesión. | Anotar si el mando dispara long-press, si compite con OK/MENÚ y si el umbral se siente corto/largo; registrar `overlay`/`focus` de logcat si aplica. |
| **Guía 3.000/50.000** | Carga con 3.000 canales y 50.000 programas; cambio de grupo; 6 filas (5 con «Márgenes Amplios»); celdas de 10 min; títulos largos; canales sin EPG («Sin guía»); búsqueda; hora actual y ancla. | Confirmar conteos en logcat; capturas propias; registrar especialidad de la ventana (el prototipo ancla a «ahora» del dispositivo). |
| **Detalle, Ajustes y Búsqueda** | Detalle: «Ver ahora» (solo toast en el spike), favorito, Cerrar. Ajustes: Márgenes Normal/Amplios, Reducir movimiento, 12/24 h, mostrar canales sin guía, preview, Licencias, Versión; cambios en memoria de sesión. Búsqueda: campo, teclado de la TV/mando, `Canal Demo 00` (99 canales) y `Programa de ejemplo 0012` (10 programas), OK, MENÚ, Back con IME visible. | Registrar teclado real de la TV, foco, Back con IME, resultados y contadores; anotar cualquier tecla que no responda o se quede atrapada. La persistencia y el reproductor no se evalúan aquí (no existen en el prototipo). |
| **Fuentes (mínima)** | Fuente sintética «Lista demo sintética» cargada; «Añadir fuente» no enfocable; OK muestra toast; Back devuelve a Guía. | Registrar si el flujo es comprensible con mando; no puntúa como importación real. |
| **Overscan y bordes** | Con el modo de imagen de la TV y con «Márgenes Amplios»: rail, cabecera, primera/última fila, panel de información, preview, hoja de Detalle/Ajustes, Licencias, toasts y foco no deben quedar cortados. Simular/observar el recorte de la TV (overscan) y comparar con las safe areas 48/27 dp y 64/36 dp. | Anotar modo de imagen, si la TV recorta, qué elementos se cortan y con qué márgenes; referencia [visual-spec](../visual-spec.md) §4.1 y [qa-checklist](../design/qa-checklist.md). |
| **Legibilidad a 2–3 m** | Títulos, texto secundario, celdas, contadores, foco y contraste a distancia de sofá (2–3 m medidos o estimados) con iluminación habitual. | Observador (owner/QA), distancia, iluminación, resultado por pantalla; anotar cualquier texto ilegible o foco poco visible. No es una medición de laboratorio. |
| **TalkBack / Switch Access** | Si la TV los ofrece: activar TalkBack y recorrer rail, guía, detalle, ajustes y búsqueda; registrar anuncios, orden de foco y bloqueos. | Si no está disponible en la TV, declararlo como límite del dispositivo (no como PASS). El prototipo solo tiene semántica/etiquetas básicas y no usa el foco de accesibilidad de Compose; los hallazgos se registran, no se corrigen en la sesión. |
| **Escala de texto** | Si la TV lo permite: 1,3× y 2,0× (Ajustes → Accesibilidad/Tamaño de fuente; o `adb shell settings put system font_scale 1,3` si el sistema lo admite y se restaura después). Reabrir la app y repetir guía, detalle, ajustes y búsqueda. | Registrar truncamientos, solapes y pérdida de foco; restaurar `1.0` al terminar. El prototipo usa alturas fijas en dp y no garantiza `fontScale > 1.0` (límite conocido). |
| **RTL / pseudo-localización** | Si la TV lo permite: activar «Force RTL layout direction» en Opciones de desarrollador (o equivalente) y reabrir la app; si hay pseudo-localización, probarla. | Registrar si la UI se refleja o se rompe; el prototipo declara `supportsRtl=false` y copy solo en español; se documenta como límite, no como PASS. Restaurar el ajuste. |
| **Arranque, jank y memoria** | `am start -W` en frío (×3) y caliente; `gfxinfo` del tour y del estrés de scroll; `PerfProbe` de teclas que cambian foco; `meminfo` en reposo y tras el tour; `top`/observación de fluidez. | Registrando que el build es **debug** y la GPU es la de la TV real (no la del emulador); no se declara 60 fps ni rendimiento de release sin medir; comparar con los valores de emulador de [guide-scale.md](../spikes/guide-scale.md) solo como referencia. |
| **Estabilidad de sesión** | 15–30 min de uso continuado con el mando (guía, grupos, búsqueda, ajustes, detalle); sin cierres, ANRs, foco perdido ni cuelgues. | Anotar duración, incidencias y estado final; no sustituye a un soak de 1 h de producto (no existe app de producto). |

**No evaluar en esta sesión como si fueran producto:** reproducción, zapping, HUD, overlay de canales, preview en vivo, persistencia entre procesos, multi-idioma, cuentas o red. El prototipo no los implementa; si se intenta «Ver ahora», solo debe verse el toast informativo. Se anota como «no aplica / no implementado en el prototipo».

### 4.3 Comandos de captura (manuales; la TV no usa `measure.sh`)

```bash
OUT="local/tv-real/D01/guide"      # D01/D02 según la TV; local/ está ignorado
mkdir -p "$OUT"

# Arranque frío (repetir 3 veces cambiando el nombre del fichero)
adb -s "$TV" shell am force-stop org.tivirust.spike.guide
adb -s "$TV" shell am start -W -n org.tivirust.spike.guide/.MainActivity | tee "$OUT/launch-cold-1.txt"
adb -s "$TV" exec-out screencap -p > "$OUT/01-guia-inicial.png"
adb -s "$TV" shell dumpsys meminfo org.tivirust.spike.guide > "$OUT/meminfo-idle.txt"
adb -s "$TV" logcat -d -v time -s TiviRustSpike:I > "$OUT/logcat-cold-1.txt"

# Tour con el mando físico (y capturas propias cuando el paso sea relevante)
adb -s "$TV" shell dumpsys gfxinfo org.tivirust.spike.guide reset > "$OUT/gfxinfo-reset.txt"
adb -s "$TV" logcat -c
# ... recorrido manual: rail, grupos, canal, timeline, detalle, ajustes, búsqueda, fuentes ...
adb -s "$TV" logcat -d -v time -s TiviRustSpike:I > "$OUT/logcat-tour.txt"
adb -s "$TV" shell dumpsys gfxinfo org.tivirust.spike.guide > "$OUT/gfxinfo-tour.txt"
adb -s "$TV" shell dumpsys meminfo org.tivirust.spike.guide > "$OUT/meminfo-after.txt"

# Estrés de scroll reproducible (30 abajo + 10 arriba; sustituir si se hace con mando físico)
adb -s "$TV" shell dumpsys gfxinfo org.tivirust.spike.guide reset > "$OUT/gfxinfo-scroll-reset.txt"
adb -s "$TV" logcat -c
for _ in $(seq 1 30); do adb -s "$TV" shell input keyevent KEYCODE_DPAD_DOWN; sleep 0.3; done
for _ in $(seq 1 10); do adb -s "$TV" shell input keyevent KEYCODE_DPAD_UP; sleep 0.3; done
adb -s "$TV" shell dumpsys gfxinfo org.tivirust.spike.guide > "$OUT/gfxinfo-scroll.txt"
adb -s "$TV" logcat -d -v time -s TiviRustSpike:I > "$OUT/logcat-scroll.txt"

# Percentiles de PerfProbe a partir de los logcat (script versionado)
python3 spikes/ui-shell/compose/scripts/analyze_perf.py \
  "$OUT/logcat-cold-1.txt" "$OUT/logcat-tour.txt" "$OUT/logcat-scroll.txt" > "$OUT/perf-probe-stats.txt"

# Arranque caliente
adb -s "$TV" shell input keyevent KEYCODE_HOME; sleep 2
adb -s "$TV" shell am start -W -n org.tivirust.spike.guide/.MainActivity | tee "$OUT/launch-warm.txt"
```

- La secuencia de pasos del tour es la de `spikes/ui-shell/compose/scripts/measure.sh` (que **no** se ejecuta tal cual porque rechaza seriales distintos de `emulator-5554`); los comandos de arriba son el equivalente manual mínimo. Si se prepara una copia local no versionada adaptada a la TV, se documenta y no se presenta como script versionado.
- Guardar el inventario de códecs y datos del dispositivo en `local/tv-real/<D>/device/` (salida de §2.2).
- Capturas: solo de la app y con datos sintéticos; sin notificaciones, cuentas, correo ni datos personales. No versionar.

### 4.4 Clasificación y evidencia

- Clasificar cada observación como **PASS**, **FAIL** o **no verificado/límite**, con pasos para reproducir y severidad si es defecto (P0/P1/P2). Un «no disponible en la TV» (TalkBack, RTL, 4K) es límite, no PASS.
- Registros a conservar por TV: datos del dispositivo (§2.2), `launch-cold-*.txt`, `launch-warm.txt`, `logcat-*.txt`, `gfxinfo-*.txt`, `meminfo-*.txt`, `perf-probe-stats.txt`, capturas propias, `apk-info` y SHA-256 del APK, commit. Todos en `local/tv-real/<D>/guide/` (no versionados).
- La ficha de evidencia por ejecución sigue [testing.md](../testing.md) §6; para la sesión de guía puede usarse una ficha agregada por TV que cite cada fichero crudo. No se copian crudos a `docs/`; el resumen saneado va al informe de sesión y a #29.

## 5. Sesión B — reproducción Media3 en TV real

Duración orientativa: smoke 10–20 min por TV; los soaks de 1 h dominan la sesión (§8). Antes de empezar: TV Android 10+ (API 29+), adb estable, host sin suspensión, pantalla despierta y sin protección de pantalla.

### 5.1 Preparación: fixtures, servidor, puente y códecs

1. Fixtures generados y verificados (§3.1); anotar `manifest_sha256` de streams.
2. Inventario de códecs de la TV (§2.2); guardar `dumpsys media.player` en `local/tv-real/<D>/device/`.
3. Comprobar que el puerto 8765 del host está libre y que la TV no tiene otro servidor que interfiera. `serve.py` escucha solo en `127.0.0.1` del host; la TV llega por `adb reverse`. No se usa `10.0.2.2` ni IP LAN (el harness las rechaza y no están soportadas).
4. `adb reverse` se pierde al desconectar o reiniciar el dispositivo: comprobarlo antes de cada bloque y antes de cada soak. Si el puente cae durante un soak, la ejecución se marca **inválida/BLOCKED** y se repite; no se cuenta.

```bash
# Opción A: run_matrix.py con --server-dir arranca y para su propio serve.py (recomendado para smoke)
# Opción B: servidor a mano + run_scenario.sh (para soaks o ejecuciones sueltas)
python3 tools/fixtures/streams/serve.py --out tools/fixtures/out/streams --port 8765 &
curl -fsS http://127.0.0.1:8765/__health        # debe indicar scenarios: 26
adb -s "$TV" reverse tcp:8765 tcp:8765
adb -s "$TV" reverse --list                     # debe aparecer tcp:8765 tcp:8765
```

- No arranques dos servidores en 8765. Si el smoke usa `run_matrix.py --server-dir`, no arranques antes otro `serve.py` en 8765.
- Pantalla despierta: `adb -s "$TV" shell input keyevent KEYCODE_WAKEUP`; `adb -s "$TV" shell wm dismiss-keyguard`. Desactivar en la TV el ahorro de energía/protector de pantalla durante la sesión y restaurarlo después. El harness no tiene foreground service; no se garantiza que la TV no se duerma: anotar si ocurre y repetir la ejecución.

### 5.2 Smoke de los 26 escenarios

```bash
OUT="local/tv-real/D01/smoke"       # D01/D02
mkdir -p "$OUT"
python3 spikes/playback/scripts/run_matrix.py --all \
  --fixtures-dir tools/fixtures/out/streams \
  --out "$OUT" \
  --serial "$TV" \
  --server-dir tools/fixtures/out/streams \
  --attach-sidecars --screenshot-at 3
```

- `run_matrix.py` ejecuta los 26 escenarios en serie con topes cortos (VOD ~20–27 s, live ventana + 10 s, S16 75 s, S18/S19 60 s, S15/S17/S20 30 s), resetea los contadores de fallos antes de S18/S19 y escribe `matrix-results.json` y una carpeta por ejecución con `raw.jsonl`, `app_files.jsonl`, `summary.json`, `result.json`, `logcat.txt`, `command.txt` y captura. Es el runner de referencia versionado; no es el runner completo de la ola 2 (que era local).
- El extra `--attach-sidecars` añade el `subtitle_url` de S10; sin él, S10 no muestra subtítulos (limitación del harness, no fallo fatal). El resto de extras de pistas (S06 `spa`, S03/S09/S26 texto `spa`) los usa el runner o se pasan a mano si se ejecuta un escenario suelto; ver ejemplos en [spikes/playback/README.md](../../spikes/playback/README.md) §3.
- **No cuentes el smoke como 1 h.** El smoke informa de apertura, primer frame, pistas, errores/recuperación y limitaciones de códec; el 18/20 a 1 h se mide en §5.3.

### 5.3 Ejecuciones de 1 hora: los 20 jugables

**Qué exige el criterio:** al menos **18 de los 20 jugables** (S01–S14 + S21–S26) con una ejecución identificada de **1 h real** en TV real, o una **decisión explícita del owner** sobre matriz/criterio registrada en #29/#7. Un soak de 8 s en bucle durante 3.600 s mide estabilidad del reproductor/proceso (como el soak S21 de la ola 2), no un directo real de 1 h; se documenta así.

**Clave con la matriz actual (sin cambiar nada):**

- **17 jugables son VOD/progresivos** (S03–S14, S21, S22, S24–S26): se pueden repetir en bucle con `--loop true` durante 3.600.000 ms (receta 1 de [streams README](../../tools/fixtures/streams/README.md)).
- **3 jugables son live de ventana finita** (S01, S02, S23): con los fixtures estáticos agotan su ventana (~12–20 s) y terminan con `PlaylistStuckException`/`ERROR_CODE_IO_UNSPECIFIED`; **no aguantan 1 h con el fixture actual** (comprobado en emulador D05; en TV se espera el mismo comportamiento del fixture, no un fallo del reproductor).
- Por tanto, **con la matriz estática el techo es 17/20 a 1 h**. Para llegar a 18/20 hay que añadir al menos una ejecución de 1 h de S01, S02 o S23 con una fuente live continua, o que el owner decida explícitamente cómo se mide/cuenta. Para S01 existe la **receta 3** del README de streams (HLS live de 1 h, `EVENT` sin `ENDLIST`, 4 s por segmento): **solo se midió a 30 s** en Fase 0 y su generación a 1 h es una estimación (~160 s, ~670 MiB); usarla es una ejecución nueva, con fuente **no versionada** (local, ignorada) que hay que identificar (comando, hash del manifiesto/segmentos, duración) y aprobar con el Lead/owner como extensión de la matriz. Para S02 (4K HEVC + AC-3) y S23 (ABR live 1080p+720p) **no hay receta versionada equivalente**; generar fuentes ad hoc requiere aprobación y no se improvisa en la sesión.

**Ejecución de los 17 VOD/progresivos (uno a uno, con `run_scenario.sh`):**

`run_scenario.sh` acepta `--serial`, arranca y para su propio servidor si se pasa `--server-dir` y escribe la evidencia en `--out`. El ejemplo siguiente es S03; repite por escenario con la URL y los extras de la tabla. Alternativamente, ejecuta a mano el equivalente a los ejemplos de `am start` del README del harness.

```bash
OUT="local/tv-real/D01/soak/S03"
spikes/playback/scripts/run_scenario.sh \
  --scenario S03 \
  --url http://127.0.0.1:8765/hls/vod-1080p-avc-aac-subs/master.m3u8 \
  --duration-ms 3600000 --loop true \
  --run-id "soak-D01-S03-$(date -u +%Y%m%dT%H%M%SZ)" \
  --serial "$TV" --out "$OUT" --wait-grace 60 \
  --text-lang spa --text-enabled true \
  --server-dir tools/fixtures/out/streams
```

| ID | URL (base `http://127.0.0.1:8765`; `scenarios.json` es la fuente de verdad) | Extras recomendados | Notas |
|---|---|---|---|
| S03 | `/hls/vod-1080p-avc-aac-subs/master.m3u8` | `--text-lang spa --text-enabled true` | WebVTT; comprobar subtítulo visible en captura/observación si es posible. |
| S04 | `/hls/vod-4k-hevc-aac51-fmp4/master.m3u8` | — | HEVC 4K software; depende del decodificador de la TV. |
| S05 | `/hls/vod-abr-1080p-720p-avc-aac/master.m3u8` | — | ABR VOD. |
| S06 | `/hls/vod-1080p-multiaudio/master.m3u8` | `--audio-lang spa` | Multiaudio; `spa` estéreo por defecto. |
| S07 | `/ts/progressive-1080p-avc-mp2.ts` | — | Audio MP2: solo OK pleno si la TV lo decodifica; si no, vídeo solo → no cuenta como OK. |
| S08 | `/ts/progressive-1080p-hevc-aac51.ts` | — | HEVC 1080p + AAC 5.1. |
| S09 | `/vod/movie-1080p-avc-aac-movtext.mp4` | `--text-lang spa --text-enabled true` | `mov_text` incrustado. |
| S10 | `/vod/movie-1080p-avc-ac3.mp4` | `--subtitle-url http://127.0.0.1:8765/vod/movie-1080p-avc-ac3.es.vtt` | Audio AC-3: solo OK pleno si la TV lo decodifica; el sidecar es extensión del harness. Sin `--subtitle-url` no muestra subtítulos (no es fallo fatal). |
| S11 | `/vod/movie-4k-hevc-aac51.mp4` | — | HEVC 4K VOD. |
| S12 | `/catchup/archive/prog-001/index.m3u8` | — | Catch-up HLS VOD; no implica funcionalidad de catch-up en producto (fuera del MVP). |
| S13 | `/hls/vod-1080p50-avc-aac/index.m3u8` | — | 1080p50. |
| S14 | `/vod/movie-1080p-hevc10-aac-movtext.mp4` | `--text-lang spa --text-enabled true` | HEVC Main 10; si la TV no lo decodifica, error de dispositivo → no cuenta como OK. |
| S21 | `/hls/vod-1080p-avc-aac-fmp4/master.m3u8` | — | fMP4/CMAF 1080p H.264/AAC; escenario del soak S21 de la ola 2. |
| S22 | `/ts/progressive-1080p-avc-aac.ts` | — | TS progresivo H.264/AAC. |
| S24 | `/hls/vod-1080p-hevc-aac51/index.m3u8` | — | HEVC 1080p 8 bits + AAC 5.1. |
| S25 | `/vod/movie-1080p-avc-aac51.mp4` | — | MP4 1080p H.264 + AAC 5.1. |
| S26 | `/vod/movie-720p-avc-aac-movtext.mp4` | `--text-lang spa --text-enabled true` | MP4 720p + `mov_text`. |

- Verificar que cada ejecución sea realmente de 1 h: `summary.json` con `duration_ms ≥ 3.600.000` (el soak de referencia dio `3.600.107`), `loops` > 0 y sin `error` fatal. En un soak con `--loop true`, `summary.result=TIMEOUT`/`end_reason=timeout` al alcanzar el tope **es el fin normal**, no un fallo; no lo cuentes como error ni como `ENDED`. Si el resumen no existe, la duración es menor o hay error de red/puente, la ejecución es inválida y se repite.
- Guardar por ejecución `summary.json`, `raw.jsonl`, `app_files.jsonl`, `logcat.txt`, `command.txt`, `result.json`; comprobar que `raw.jsonl` y `app_files.jsonl` coinciden evento a evento (salida del propio script/resumen). Anotar `dropped_frames`, PSS/RSS/CPU, `load_error`/`retries`, pistas seleccionadas y duración real.

**S01/S02/S23 (live) a 1 h:**

- En el smoke deben aparecer como `PLAYED_LIVE_WINDOW` (vídeo/audio reproducidos hasta agotar la ventana finita; error terminal esperado del fixture). Eso **no** es 1 h ni un `ENDED` limpio.
- **S01 con receta 3** (opcional, previa aprobación): seguir la receta 3 de [streams README](../../tools/fixtures/streams/README.md) (el README escribe la salida en `local/ag-009/long/`; para la sesión se puede usar `local/tv-real/long/`, fuera de `out/streams` y no versionada) y servirla en 8766 para no mezclarla con la matriz de 8765:

```bash
# 1) Generar la fuente con la receta 3 del README de streams (no se duplica aquí; es un comando ffmpeg largo).
#    Salida esperada: local/tv-real/long/hls-live-1080p/index.m3u8 (sin EXT-X-ENDLIST).
# 2) Soak de 1 h de S01 contra esa fuente (el script arranca/para su servidor en 8766 y hace el reverse de 8766):
PORT=8766 spikes/playback/scripts/run_scenario.sh \
  --scenario S01 \
  --url http://127.0.0.1:8766/hls-live-1080p/index.m3u8 \
  --duration-ms 3600000 --loop false \
  --run-id "soak-D01-S01-live1h-$(date -u +%Y%m%dT%H%M%SZ)" \
  --serial "$TV" --out local/tv-real/D01/soak/S01-live1h --wait-grace 60 \
  --server-dir local/tv-real/long
```

- Si se usa la receta 3, registrar: comando exacto, hash/árbol de la fuente, que **no** es el fixture versionado de S01 (URL y duración de ventana distintas), que solo se había medido a 30 s en Fase 0, y que el resultado es una ejecución nueva de 1 h. Si el owner/Lead no aprueba la extensión, S01/S02/S23 quedan fuera del numerador de 1 h y el techo es 17/20.
- **S02 y S23:** sin fuente versionada de 1 h; no se generan ad hoc sin aprobación; se reportan como «ventana finita en smoke; no candidatos a 1 h con la matriz actual».

### 5.4 Errores y recuperación (S15–S20): aparte, nunca en el numerador

El smoke de §5.2 ya los ejecuta. En TV real se espera el mismo comportamiento cualitativo que en D05 (no se asume: se mide):

| ID | Modo | Esperado | Qué registrar en TV real |
|---|---|---|---|
| S15 | HTTP 404 | `ERROR` diagnosticable | Código HTTP y error terminal; sin crash; sin primer frame. |
| S16 | Stall de 30 s | `ERROR` por timeout (~35 s) | Timeouts de lectura y error terminal; duración real; no confundir con `TIMEOUT` del tope del harness. |
| S17 | Playlist malformada | `ERROR` de parseo | Error inmediato, sin reintentos, sin crash. |
| S18 | 503×3 → 200 | `RECOVERY_OK` | Reintentos de Media3, primer frame y finalización; duración. |
| S19 | Segmento truncado una vez | `RECOVERY_OK` | Reintento, primer frame y finalización. |
| S20 | DNS `.invalid` | `ERROR` de resolución | Sin tráfico a servicios reales; error terminal. |

Se informan como **6/6 esperados o diagnosticados** por separado, con la misma ficha; **no cuentan como éxitos del 18/20** y no se suman al numerador de jugables.

### 5.5 Clasificación y diagnóstico en TV real

Usar el mismo vocabulario que [playback.md](../spikes/playback.md) §4.3 y §7, adaptando la causa al dispositivo cuando aplique:

- **`PLAYED_TO_END` (OK pleno):** VOD/progresivo que llega a `ENDED` con `first_frame`, sin error fatal y con la pista de audio soportada y seleccionada cuando el escenario lleva audio (y subtítulo visible si el escenario lo incluye y se pasó el extra). Es el único resultado que cuenta como OK A/V en smoke.
- **`PLAYED_LIVE_WINDOW`:** S01/S02/S23 en smoke: primer frame, ventana agotada y error terminal esperado del fixture (`PlaylistStuckException`/`ERROR_CODE_IO_UNSPECIFIED`). Cuenta como «abre y reproduce la ventana» en smoke, **no** como `ENDED` limpio ni como 1 h con el fixture estático.
- **`PLAYED_VIDEO_ONLY`:** vídeo renderiza, pero el audio no está soportado por la TV (`tracks.supported:false`; p. ej. AC-3/MP2 ausentes). **No cuenta como OK pleno**; causa `device-audio-codec-missing` si se confirma con el inventario de códecs de la TV; no es fallo del reproductor, pero tampoco un éxito para el 18/20.
- **`ERROR`:** error fatal de Media3/red/códec. En S15–S17/S20 es lo esperado; en S14 (HEVC Main 10) u otro jugable por códec ausente es `device-video-codec-missing` (no OK); si el fallo no se explica por códec/dispositivo, es un hallazgo del reproductor/harness y se documenta.
- **`RECOVERY_OK`:** S18/S19 recuperan tras el fallo inyectado con reintentos de Media3; se reportan aparte (no suman al 18/20).
- **`TIMEOUT` en soak de 1 h:** fin normal al alcanzar el tope de 3.600.000 ms; se valida por `duration_ms ≥ 3.600.000`, `loops`, ausencia de `error` fatal. `TIMEOUT` en smoke o antes de 1 h es un fallo a diagnosticar.
- **`HARNESS_FAIL`/sin resumen:** ejecución inválida (puente, servidor, adb, tope mal puesto); se repite y se documenta la incidencia; no cuenta.

**Decodificadores y pistas:** guardar `dumpsys media.player` y los eventos `tracks` de cada escenario. Si un escenario falla o queda en vídeo solo, comprobar si el decodificador existe en la TV y si `tracks` marca `supported:false`. Un fallo de códec **no** se convierte en OK por «la TV debería tenerlo»; se registra la causa y su efecto en el recuento. Si la TV no decodifica AC-3/MP2/Main 10, el recuento máximo real baja; eso es un resultado, no algo a ocultar, y el owner decidirá si es aceptable o si hay que cambiar de dispositivo/matriz.

### 5.6 Evidencia y recogida

- Por ejecución: `summary.json`, `result.json`, `raw.jsonl`, `app_files.jsonl`, `logcat.txt`, `command.txt`, `am_start.txt`, `reverse.txt` y, en smoke, `screenshot.png` a los 3 s (solo si es seguro: sin notificaciones ni datos personales). Agregado del smoke: `matrix-results.json`.
- Por TV: `device/` con props, `wm size/density`, `dumpsys media.player`, salida de `adb reverse --list`, versión de Android/ABI, modo de red, modo de imagen y ajustes de accesibilidad usados y restaurados.
- Por soak: además, duración real (`summary.duration_ms`), `loops`, `dropped_frames`, PSS/RSS/CPU, `load_error`/`retries`, estado final y si la TV se durmió o el puente cayó (incidencia → repetición).
- Crudos en `local/tv-real/<D>/...` (ignorado por Git). En el informe de sesión y en #29 solo el resumen saneado con enlaces/rutas relativas al entorno local (sin rutas absolutas ni seriales). No se versionan APKs, logs, vídeos ni capturas crudas.

## 6. Registro de evidencia y actualización de documentos e issues

### 6.1 Evidencia

Cada ejecución y cada bloque de sesión se registra con la ficha de [testing.md](../testing.md) §6 (**sin datos reales ni personales**), con: tarea/issue, dataset y `manifest_sha256`, tipo de dispositivo y ID (D01/D02/D03), fabricante/modelo/Android/API/ABI/pantalla/red, build (commit, APK SHA-256), duración real, resultado, métricas, evidencia saneada y limitaciones. La tabla resumen de la sesión debe separar:

- **20 jugables:** smoke (A/V completo, vídeo solo, sin vídeo) y 1 h (N/20 con ejecuciones identificadas; qué escenarios y duración real).
- **S15–S20:** 6/6 esperados o diagnosticados, aparte, nunca en el numerador.
- **Guía:** 3.000/50.000, foco/tiempos/jank/memoria, D-pad físico, overscan, legibilidad, TalkBack/texto/RTL (verificado o límite), D-03.
- **Límites:** Android 9/10, 4K, códecs, live 1 h, TalkBack/RTL no disponibles, etc.

### 6.2 Actualización de documentos e issues (en el PR de resultados)

El orden recomendado y los responsables:

1. **#29 (AG-011):** adjuntar la tabla resumen y las fichas saneadas; marcar los criterios de aceptación alcanzados y los límites; cerrar solo si se cumplen (18/20 con 1 h o decisión del owner, guía usable, accesibilidad documentada, gate con recomendación). Si falta acceso o hay bloqueos, dejar abierto y explicar.
2. **`docs/testing.md`:** confirmar y rellenar §5 (D01/D02/D03: fabricante, modelo, Android, ABI, pantalla, red, responsable): cambiar «por confirmar» por los datos reales solo cuando el owner los confirme; añadir a las notas de uso el resultado de la sesión (verificado en TV real / límite). Actualizar §9 (limitaciones) con lo aprendido, **sin tocar** los datos históricos, los resultados de emulador ni las filas D05–D07. La tabla «qué evidencia desbloquea cada criterio» de §5.1 se actualiza con el estado real.
3. **`docs/roadmap.md`:** actualizar la tabla «Estado del gate» con fecha nueva, conservando la foto 2026-12-25 en el historial de Git/issue; cambiar solo las filas con evidencia nueva (18/20, guía en TV real, accesibilidad/overscan, ADR-0002/estado); mantener DVR/PiP fuera del MVP y las estimaciones. Si el gate no se cierra, dejarlo explícito y actualizar «Qué falta para cerrar el gate».
4. **#2 (AG-002) y #3 (AG-004):** actualizar con los resultados de TV real; cerrar solo si sus criterios se cumplen (18/20 con 1 h o decisión del owner; guía usable con mando en dispositivo real). Si no, mantener abiertas y enlazar la brecha exacta.
5. **ADR-0002:** el owner/Lead actualiza el estado. Con la condición 1 (TV real) y parte de la 3 superadas, puede proponerse «Aceptada» si también se cumplen las condiciones 2 y 5; si no, mantener «Aceptada para Fase 1 con validación en TV real pendiente» y documentar qué falta (release/perfilado/SBOM). Si la validación en TV real falla (D-pad, foco, legibilidad, rendimiento inaceptable), **reabrir** la ADR y reevaluar la shell (incluida NSH u otra opción con datos). No se cambia la ADR en el runbook ni en #29 sin el owner.
6. **#7 (AG-010):** solo después de #29 y con el resto de criterios revisados. Actualizar «Estado del gate», cerrar el gate únicamente si todos los criterios están verificados o con decisión explícita del owner, y entonces valorar el cierre de AG-010 y el desbloqueo de las issues de Fase 1. El gate **no se cierra por esta sesión**; si falta build/SBOM de producto, licencias/legal o marca, esas puertas siguen abiertas y se listan.
7. **`docs/agents/status.md`, `docs/agents/backlog.md`, `CHANGELOG.md`:** actualizar el estado real y el siguiente paso; `backlog` refleja las issues bloqueadas/desbloqueadas (solo el Lead las desbloquea); no se abren tareas de Fase 1 antes del cierre.
8. **Evidencia pública:** publicar en el PR/#29 solo resúmenes saneados; crudos y APKs quedan en local; sin seriales, MAC, IP, SSID, datos personales ni capturas de TiviMate. El PR con los resultados debe pasar por revisión independiente, DCO y los checks del ruleset; los merges a `main` son del owner o Lead designado.

## 7. Criterios de go/no-go de la sesión

La sesión emite una **recomendación**, no una decisión. La tabla orienta la recomendación al owner/Lead:

| Resultado de la sesión | Recomendación | Qué hacer |
|---|---|---|
| **GO** — al menos una TV real validada (idealmente D01 y D02 de gama distinta); **18/20** jugables con ejecuciones de 1 h identificadas en TV real, o decisión explícita del owner sobre matriz/criterio; fallos diagnosticados y acotados; S15–S20 aparte (6/6 esperados o diagnosticados); guía 3.000/50.000 usable con mando físico, foco visible/predictable/restaurable y sin P0/P1; overscan, legibilidad 2–3 m, TalkBack/texto/RTL/4K verificados o con límites explícitos; evidencia reproducible y saneada. | Recomendar a AG-010 que los criterios de TV real quedan cubiertos y proponer el estado de ADR-0002. | Actualizar gate, #29, #2/#3 y ADR-0002; AG-010 revisa el resto de criterios antes de cerrar el gate. |
| **HOLD / parcial** — TV real ejecutada pero falta 18/20 sin decisión del owner, o falta una segunda TV de gama distinta, o TalkBack/texto/RTL/overscan no se pudo evaluar, o la guía no llega a 3.000/50.000, o hay P0/P1 sin mitigar. | No cerrar el gate; documentar exactamente qué falta y repetir/ampliar la sesión. | Mantener #29 abierto; pedir el dispositivo o la decisión que falte; no abrir Fase 1. |
| **NO-GO / reapertura** — fallo sistemático de la shell en TV real (D-pad, foco, legibilidad o rendimiento que la hacen no viable), o de Media3 como reproductor en TV real, o 18/20 inalcanzable por límites de dispositivos sin que el owner acepte otro criterio/matriz. | No cerrar el gate; no iniciar Fase 1; reabrir ADR-0002/ADR-0007 con datos y replantear stack, dispositivo o matriz. | Documentar evidencia, escalar al owner; decidir con datos, no por intuición. |
| **BLOCKED** — sin acceso a TV real, TV Android 9 para un harness `minSdk 29`, adb sin `reverse`, o dispositivo que no permite la matriz. | No hay recomendación de go; es bloqueo de acceso/entorno. | Registrar el bloqueo, pedir el acceso/dispositivo al owner; no sustituir por emulador ni declarar criterios cumplidos. |

**Aunque la recomendación sea GO**, el gate de Fase 0 no queda cerrado por esta sesión: siguen fuera de su alcance el build/SBOM de producto, la revisión legal, la marca, la aceptación plena de ADR-0002 (condiciones 2 y 5) y la decisión final de AG-010. Y **GO** aquí no es go de release ni de Fase 1.

## 8. Duración orientativa y logística

Estimación de orden de magnitud, **no** compromiso:

- Preparación (host, build de prototipo y harness, fixtures, acceso y datos de TV): **1–2 h** por sesión; primera vez más por descargas de Gradle/dependencias.
- Sesión A (shell/guía, D-pad físico, overscan, legibilidad, TalkBack/texto/RTL, capturas y métricas): **45–90 min** por TV; más si TalkBack o ajustes requieren reinicios.
- Smoke de reproducción (26 escenarios): **~10–20 min** por TV.
- Soaks de 1 h: **17–18 h de reloj por TV** si se ejecutan los 17 VOD + S01 con receta 3; hasta **20 h** con fuentes live para S02/S23. Se pueden encadenar de noche/de forma desatendida **si** la TV no se duerme, el adb no cae y el host no suspende; si algo se interrumpe, la ejecución se repite. Con D01 y D02 en paralelo (dos hosts o puertos/reloj suficiente) el tiempo de pared baja; en serie se duplica.
- Total realista de la sesión: **2–4 días** para D01/D02 con preparación, smoke, guía y soaks, sin contar imprevistos ni la aprobación de cambios de matriz.

Logística: coordinar con el owner el acceso y la disponibilidad de las TVs (idealmente una ventana con las TV libres y sin uso doméstico durante los soaks); host dedicado o sin suspensión; `adb` estable; anotar fecha/hora UTC de cada ejecución; no dejar el servidor ni `adb reverse` activos al terminar; restaurar ajustes de la TV.

## 9. Límites: qué NO se puede cerrar con estos spikes

Aunque la sesión salga bien, **no** se puede cerrar con estos prototipos/harness:

- **Producto:** no hay app ni APK de producto (`apps/android-tv` solo tiene un `README.md` de marcador, sin app ni host Kotlin); no se validan flujos E2E de producto (primer arranque, importar lista/EPG reales, gestión de fuentes, favoritos/historial persistidos, búsqueda sobre store, ajustes persistentes, borrado, recuperación tras reinicio de app/TV).
- **Persistencia y seguridad:** no se valida ADR-0006 en Android (`tivirust-storage`, migraciones, AES-GCM, Keystore real, Auto Backup/D2D, borrado); el spike de persistencia es de escritorio.
- **Media3 en producto:** el harness aísla reproducción, pistas, errores y métricas; no valida la integración en el host de producto, el zapping real sobre la guía de producto, el HUD, el ciclo de vida completo, audio focus, PiP (fuera del MVP) ni recuperación de producto. El prototipo de shell no tiene reproductor.
- **Accesibilidad e i18n de producto:** el prototipo tiene semántica/etiquetas básicas, `supportsRtl=false`, copy solo en español, alturas fijas y sin TalkBack completo; los resultados de TalkBack/texto/RTL en TV real serán sobre el prototipo y no sustituyen la QA de producto. El harness no implementa accesibilidad.
- **Rendimiento de producto:** el prototipo es debug, sin release/minify/baseline profile, con datos sintéticos generados en memoria y sin store/EPG real; sus números en TV real informan, pero no cumplen por sí solos la condición 2 de ADR-0002 (release, perfilado real, presupuesto de memoria). El harness tampoco mide UI de guía ni zapping.
- **18/20 a 1 h:** solo se cumple si hay 18 ejecuciones de 1 h identificadas de los 20 jugables (los límites de códecs de la TV y los live S01/S02/S23 pueden impedirlo). Un GO de TV real no cambia el criterio ni la matriz; si no se alcanza, hace falta decisión explícita del owner. El smoke nunca se extrapola a 1 h.
- **Build/SBOM/licencias de producto:** el build reproducible del spike de packaging y su SBOM son de laboratorio (perfil propio, sin app de producto, `armeabi-v7a` no ejecutado en dispositivo, sin firma de release, sin validación oficial CycloneDX). La sesión de TV real no produce el build de producto, no firma release, no genera SBOM de producto ni sustituye la revisión legal profesional (`GOV-04`) ni la identidad de marca (`VIS-05`).
- **Plataforma:** el harness es `minSdk 29` (no instala en Android 9); el prototipo es debug y no es app de producto; no se valida `armeabi-v7a` de producto, Android 7–8, móvil/tablet, 4K si no hay TV 4K, ni AAB/F-Droid.
- **Contenido y red reales:** todo es sintético y loopback/`.invalid`/`.test`; no se prueba ningún proveedor real, lista real, EPG real ni comportamiento de red doméstica más allá del puente adb. Un resultado de TV real no demuestra compatibilidad universal de proveedores.
- **Fuera del MVP:** DVR, PiP, catch-up, timeshift, VOD/series, backup, Stalker, etc. no se validan (AG-005 pospuesta; no son criterio de salida).
- **La sesión no cierra AG-010 ni inicia Fase 1:** aunque recomiende GO, el cierre formal y el desbloqueo de las issues de Fase 1 son del owner/Lead tras revisar todos los criterios y este informe.

## 10. Referencias

- [docs/testing.md](../testing.md) — §5 matriz de dispositivos, §6 formato de evidencia, §7 datasets de AG-002/AG-004, §9 limitaciones.
- [docs/roadmap.md](../roadmap.md) — «Estado del gate (2026-12-25)», Fase 0, Fase 1 y criterios de salida.
- [docs/plans/phase-1.md](phase-1.md) — plan operativo del MVP (no iniciado; bloqueado por el gate).
- [docs/adr/0002-ui-shell-spike.md](../adr/0002-ui-shell-spike.md) — decisión condicionada y condiciones de aceptación.
- [docs/spikes/playback.md](../spikes/playback.md) — evidencia D05, matriz, soak S21, límites y vocabulario de resultados.
- [docs/spikes/ui-shell.md](../spikes/ui-shell.md) · [docs/spikes/guide-scale.md](../spikes/guide-scale.md) — evidencia D06, protocolo y límites de las mediciones de guía.
- [docs/spikes/packaging.md](../spikes/packaging.md) · [docs/spikes/ffi-boundary.md](../spikes/ffi-boundary.md) — spikes opcionales, no producto.
- [spikes/playback/README.md](../../spikes/playback/README.md) — contrato de extras, eventos, ejemplos `am start`, scripts y límites del harness.
- [spikes/ui-shell/compose/README.md](../../spikes/ui-shell/compose/README.md) — prototipo Compose for TV, mapa D-pad, versiones, límites y script `measure.sh` (solo `emulator-5554`).
- [tools/fixtures/streams/README.md](../../tools/fixtures/streams/README.md) — matriz de 26 escenarios, `serve.py`, `adb reverse`, recetas de 1 h y límites.
- [tools/fixtures/guide/README.md](../../tools/fixtures/guide/README.md) — guía 3.000/50.000 y su generador.
- [docs/visual-spec.md](../visual-spec.md) · [docs/design/qa-checklist.md](../design/qa-checklist.md) — overscan, legibilidad, foco, accesibilidad y QA.
- [docs/decisions/2026-12-25-continuacion-fase-0.md](../decisions/2026-12-25-continuacion-fase-0.md) — CONT-02/CONT-03 y alcance de la sesión.
- [docs/compliance/README.md](../compliance/README.md) — límites de licencias/SBOM y `GOV-04`.
- Issues: [#29](https://github.com/skttbv/TiviRust/issues/29) (AG-011), [#7](https://github.com/skttbv/TiviRust/issues/7) (AG-010), [#2](https://github.com/skttbv/TiviRust/issues/2), [#3](https://github.com/skttbv/TiviRust/issues/3), [#12](https://github.com/skttbv/TiviRust/issues/12), [#33](https://github.com/skttbv/TiviRust/issues/33), [#34](https://github.com/skttbv/TiviRust/issues/34), [#37](https://github.com/skttbv/TiviRust/issues/37).
