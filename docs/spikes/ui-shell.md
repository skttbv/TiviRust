# Spike de shell de UI (AG-001): NSH frente a Compose for TV

- **Estado:** evidencia y recomendación para [ADR-0002](../adr/0002-ui-shell-spike.md), que queda **Aceptada para Fase 1 con validación en TV real pendiente** (revisión ola 2, 2026-12-25).
- **Fecha:** 2026-12-25 · **Sesión:** ola 2, S6 · **Rama:** `feat/wave2-ui-shell`
- **Issues:** [#1](https://github.com/skttbv/TiviRust/issues/1) (AG-001) · [#10](https://github.com/skttbv/TiviRust/issues/10) (AG-008) · [#3](https://github.com/skttbv/TiviRust/issues/3) (AG-004)
- **Alcance:** investigación de NSH (Native Shell), demo mínima, prototipo propio de guía 10-foot con Compose for TV, contraste con TiviMate 6.0.0 y mediciones en emulador. **No es producto:** no crea `apps/android-tv`, no integra Media3 ni vídeo, no fija la arquitectura de la app.
- **Evidencia cruda (ignorada por Git):** `local/wave2-ui/**` — notas de observación, capturas propias, salidas de comandos, APK de la demo NSH, proyecto Gradle con caché y datos generados. No se versionan capturas, APK ni datos generados.
- **Decisiones visuales aplicadas:** [visual-spec.md](../visual-spec.md) (aprobada para Fase 1, D-01…D-13) y [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md).

> **TV real (2026-12-26, AG-011).** Este documento conserva la evidencia de **emulador** de la ola 2 y no se reescribe. La sesión AG-011 ejecutó el prototipo Compose for TV en TV real: **D02 (NVIDIA Shield)** lo ejecuta con **mando físico** (D-pad/OK/Back/MENÚ/long-press/búsqueda con teclado TV/ajustes/Detalle/Fuentes; 3.000/50.000; sin cierres ni excepciones en logcat de la app (sin logcat completo del sistema); legible y sin recortes según el owner, pero **márgenes demasiado amplios**; debug: frío 5,39–5,54 s, `gfxinfo` físico 41,46 % janky, PerfProbe p50 30/p95 107 ms; TalkBack/escala/RTL no cumplen); **D01 (TCL, 2 GB, 32 bits)** falla al arrancar por `OutOfMemoryError` 3/3 al generar 3.000/50.000 en memoria (P1). **ADR-0002 sigue condicionada; no se promueve a «Aceptada»; D-03 no se congela; recomendación HOLD.** Detalle y límites: [tv-real-2026-12-26.md](tv-real-2026-12-26.md). Las secciones §5 y §8–§9 conservan la foto de emulador a 2026-12-25.

> **Límite principal.** Todo se midió en `emulator-5554`: Android 15 (API 35), `sdk_gphone64_arm64`, `arm64-v8a`, 1920×1080, 320 dpi (960×540 dp), 60 Hz, AVD de teléfono/tableta con D-pad por `adb shell input keyevent`. **No es una TV Android real**: `ro.build.characteristics=emulator`, sin features `leanback`/`television`. No hay TV real, overscan, mando físico, TalkBack, 4K ni gama media. Un emulador no equivale a una TV real; todo resultado de este documento es **evidencia de emulador**.

## 0. Resumen ejecutivo

1. **NSH existe, es obtenible y compila.** Es **Native Shell** ([longbridge/nsh](https://github.com/longbridge/nsh), [nsh.dev](https://nsh.dev)): framework de UI nativo multi-plataforma en Rust, **Apache-2.0**, `v0.11.0` (tag `02c8f4fbae450c705340178e1ce34e49a44961c8`, 2026-12-23). Se construyó y ejecutó una demo Rust-only propia (4 botones con `nsh_base::button()`): build Android real en **9m49s en frío**, APK de **7.475.737 bytes** (`arm64-v8a`), `am start -W` **894 ms** en emulador y foco D-pad básico funcionando (`Down→A1`, `Right→A2`, `Center→A2`, `Down→B2`, `Enter→B2`, `Left→B1`).
2. **NSH no es un framework de Android TV.** La petición oficial de soporte TV OS ([#2103](https://github.com/longbridge/nsh/issues/2103), 2026-11-15) fue cerrada `NOT_PLANNED` por el mantenedor; no hay documentación, ejemplos ni tests de Android TV, y el manifiesto que genera `nsh package` **no declara `LEANBACK_LAUNCHER` ni banner TV**. Tiene foco D-pad básico (Android `FocusFinder` + `ArrowEntry`), `idiom() == "tv"` y correcciones recientes de hold/TalkBack, pero no hay foco TV-specific, restauración por identidad ni listas virtualizadas grandes. Es un framework de **10 semanas**, 18 releases estables y cambios de API rompedores.
3. **Prototipo Compose for TV propio, funcional y medido.** Paquete `org.tivirust.spike.guide`, app Kotlin de una actividad con `androidx.tv:tv-material 1.0.1` + Compose (BOM 2024.12.01). Implementa guía 10-foot con rail, grupos, carril de canales, timeline de 240 dp/h, 6 filas, preview estático, panel de información, detalle, hoja de Ajustes (7 filas), Búsqueda, Fuentes y Licencias; navegación D-pad propia, Back, foco atrapado en overlays y memoria de foco por ID. Datos sintéticos propios: **3.000 canales y 50.000 programas**. Resultados reales en emulador en §3.6 y en [guide-scale.md](guide-scale.md): arranque frío **1.755–2.205 ms** en tres medidas (incluye generación de 50.000 programas, 764 ms), `am start -W`; latencia de foco p50 14 / p95 25 ms; recorridos D-pad y scroll con `dumpsys gfxinfo`; memoria/CPU; sonda `Choreographer`.
4. **La comparación NSH ↔ Compose no es en igualdad de condiciones.** La demo NSH es un *probe* de 4 botones; el prototipo Compose es una guía completa con 3.000/50.000. Se comparan **condiciones de entorno, build, arranque y D-pad básico**, no funcionalidad ni rendimiento de guía. No se construyó una guía NSH a escala: no era viable en el timebox y NSH no tiene soporte TV ni listas virtualizadas documentadas. Cualquier comparación de rendimiento entre ambas demos sería engañosa y no se hace.
5. **Recomendación (ADR-0002):** **Jetpack Compose for TV (Kotlin) para Fase 1**, con el núcleo Rust detrás de la fachada/FFI de ADR-0001. **NSH evaluado y no seleccionado para Fase 1** (no por inexistente o no compilar, sino por falta de soporte Android TV, empaquetado no-Leanback, ausencia de validación TV/TalkBack/guía grande y coste de mantenimiento). NSH se reevalúa solo si se cumplen las condiciones de §6.2. La aceptación es **condicionada**: la validación en al menos una TV Android real (idealmente dos gamas) sigue pendiente y bloquea congelar la shell y pasar a producto.
6. **Límites de honestidad:** no se probó TV real, overscan, mando físico, TalkBack, 4K, RTL, escala de texto, gama media, Media3, preview en vivo ni una hora de uso. El emulador no es una TV Android TV y TiviMate, en esta imagen de teléfono, usa su layout compacto, no el layout TV de la spec (§4.1). La paridad visual completa **no se declara**.

## 1. Método, condiciones y límites

### 1.1 Sesión, agentes y write scopes

- **Sesión S6 (ola 2)**, rama `feat/wave2-ui-shell`, worktree `.worktrees/wave2-ui`; sin tocar el checkout principal, `main`, otros worktrees ni emuladores 5556/5558.
- **Agentes:** `lead` (integración, spec visual, documentación, verificación y PR); `reference-scout` (observación de TiviMate 6.0.0 en emulador; notas y capturas solo en `local/wave2-ui/reference/**`); `nsh-scout` (investigación NSH y demo; `spikes/ui-shell/nsh/**` y `local/wave2-ui/nsh/**`); `compose-builder` (prototipo Compose; `spikes/ui-shell/compose/**`, `local/wave2-ui/evidence/**` y cachés locales); un revisor adversarial con contexto fresco revisó el diff antes del PR (no participó en la autoría).
- **Emulador compartido** de forma secuencial: `reference-scout` (observación inicial de TiviMate y fuente sintética), `nsh-scout` (2–3 min para el probe), `compose-builder` (instalación del prototipo y mediciones). `emulator-5554` no se reinició, no se ejecutó `adb kill-server`, no se usó root ni se cambiaron ajustes del sistema; `ar.tvplayer.tv` no se desinstaló.
- **No se leyeron** informes internos ni análisis de costes; no se usaron datos reales, cuentas ni credenciales.

### 1.2 Dispositivo y entorno (observado)

| Hecho | Valor |
|---|---|
| Emulador | `emulator-5554`, AVD `TiviRust_TV_35` (imagen `sdk_gphone64_arm64`, `ro.build.characteristics=emulator`) |
| Android / ABI | Android 15 (API 35), `arm64-v8a` |
| Pantalla | 1920×1080, 320 dpi → 2 px/dp → lienzo lógico 960×540 dp, 60 Hz |
| Entrada | `adb shell input keyevent` (D-pad, OK, Back, Menú, long-press por `input keyevent --longpress`); **no hay mando físico** |
| Features TV | Sin `leanback` ni `television`; sí touchscreen → es un AVD de teléfono/tableta, **no** Android TV |
| TiviMate | `ar.tvplayer.tv` 6.0.0 (versionCode 1000006002), SHA-256 `83c88691…` = APK de referencia autorizado; con una lista M3U **sintética** propia de 16 canales cargada por `reference-scout` (EPG no aplicado) |
| Host | macOS arm64; JDK 21 (OpenJDK 21.0.9) para Compose; NSH usó Rust 1.98.1 local y NDK 28.0.13004108; Android SDK en `$HOME/Library/Android/sdk` |
| Red | Maven/Google y GitHub accesibles; `web_search` del harness falló con HTTP 402 (ver §2.2) |

### 1.3 Datos sintéticos

- **Prototipo Compose:** generador propio determinista (`SyntheticData.kt`), semilla `0x54564952555354` («TVIRUST»), **3.000 canales** y **50.000 programas** exactos: 2.820 canales con EPG (2.060 × 18 programas + 760 × 17 = 50.000) y 180 sin EPG; 12 grupos de 250 canales; pseudo-grupos Favoritos/Recientes/Todos los canales; títulos «Canal Demo 0001…», «Programa de ejemplo 00001…», longitudes variables (10–120 min), algunos títulos largos y repeticiones; ventana anclada al minuto actual del dispositivo, 22 h de horizonte. Sin listas, canales, URLs ni textos reales.
- **TiviMate (solo observación):** `reference-scout` sirvió una M3U/XMLTV sintética propia por HTTP local (`http://10.0.2.2:8765/demo.m3u`): 16 canales «Canal Demo 01…16», grupos «Cine Demo»/«Deportes Demo», streams `streams.demo.invalid`; el EPG no llegó a aplicarse. Esa lista es el único «estado» añadido a TiviMate y no contiene datos reales.
- **No se modificó** `tools/fixtures/**` (S7): el prototipo genera sus propios datos; los fixtures de `tools/fixtures/guide` siguen siendo la referencia de la tarea AG-004.

### 1.4 Protocolo de medición

Todas las salidas crudas están en `local/wave2-ui/evidence/` (Compose) y `local/wave2-ui/nsh/evidence/` (NSH), con los scripts en `spikes/ui-shell/compose/scripts/` y `spikes/ui-shell/nsh/README.md`.

- **Arranque:** `am force-stop <pkg>` → `am start -W -n <pkg>/<activity>` (frío); `input keyevent KEYCODE_HOME` → `am start -W` (caliente). Se registran `Status`, `LaunchState`, `TotalTime` y `WaitTime` tal cual.
- **D-pad y scroll:** se parte de la guía en estado inicial, se ejecuta una secuencia fija de `input keyevent` (izquierda/derecha/arriba/abajo/OK/MENÚ/BACK) y se capturan `dumpsys gfxinfo <pkg> reset` antes y `dumpsys gfxinfo <pkg>` después; se conserva el resumen literal (frames totales, janky frames, percentiles 50/90/95/99, missed vsync).
- **Latencia de foco:** `PerfProbe` registra, por cada tecla manejada que cambia el foco, el `eventTime` del `KeyEvent` y el primer callback de `Choreographer` posterior; `frameLatencyMs` = eventTime→callback (incluye el retardo de inyección/dispatch del emulador) e `inputAgeMs` = eventTime→recepción en la app. Es una aproximación a «entrada→primer frame», **no** mide scan-out, brillo del panel ni latencia de un mando físico; los callbacks se cuantizan por vsync (60 Hz ≈ 16,7 ms). Se informa mediana/p95/máx. con los valores reales.
- **Memoria/CPU:** `dumpsys meminfo <pkg>` (TOTAL PSS/RSS, Java/Native/Graphics) y `top -b -n 1` (filtrado por PID), en reposo y tras el recorrido.
- **Capturas:** `adb exec-out screencap -p` (1920×1080 PNG) con datos sintéticos, guardadas en `local/wave2-ui/evidence/screenshots/`; **no se versionan**.
- **Tiempos de generación de datos:** log de `onCreate` con `genMs`, `totalInitMs`, `channels`, `programs`, `density`, `fontScale`.

### 1.5 Límites de la evidencia

- Emulador de teléfono/tableta, **no TV real**; sin overscan, brillo bajo, 4K, gama media, mando físico, TalkBack, RTL, escala de texto ni uso de 1 hora.
- Prototipo **sin Media3, sin reproducción, sin preview en vivo, sin red ni persistencia**; preview estático/fallback conforme a D-02. La pantalla «Buscar» tiene un campo con IME y búsqueda local sobre los datos; no hay fuentes externas.
- **TiviMate en `emulator-5554` usa su layout compacto** (tarjetas, lista plana, 39 dp, 320 dp/h) y no el layout TV con rail+grupos del corpus `05`–`07`; por tanto la comparación de composición con el prototipo (que sigue la spec aprobada) es **parcial** y no en TV real (§4).
- La demo NSH es mínima y no comparable en carga con la guía Compose (§2.5, §5).
- No se ejecutó un APK de release, ni firma de producción, ni AAB, ni SBOM completo, ni auditoría de licencias transitivas.

## 2. NSH (Native Shell): qué es, qué se pudo probar y qué bloquea

### 2.1 Identidad y estado del proyecto (verificado en fuentes públicas)

| Campo | Valor |
|---|---|
| Proyecto | **Native Shell (NSH)** — [github.com/longbridge/nsh](https://github.com/longbridge/nsh) · [nsh.dev](https://nsh.dev) |
| Qué es | Framework de UI nativo multi-plataforma en Rust: iOS, Android, macOS, Windows, Linux y web. En Android usa **vistas Android nativas + `StaticLayout`**; no requiere WebView. Se escribe en TSX sobre QuickJS (modo por defecto) o como app **Rust-only** (`--template rust`, sin QuickJS; usado en la demo). |
| Versión fijada | **`v0.11.0`**, tag `02c8f4fbae450c705340178e1ce34e49a44961c8`, publicado el 2026-12-23T11:51:08Z; CLI `nsh 0.11.0 (02c8f4f)` |
| Licencia | **Apache-2.0** (README, `Cargo.toml`, `LICENSE-APACHE`, crates.io: Copyright 2026 Longbridge). La API de GitHub devuelve `NOASSERTION` porque no detecta el archivo; no se usa ese campo como licencia. Compatible con GPL-3.0-or-later. |
| Autor | Longbridge |
| Actividad | Repo creado el **2026-10-14**; 18 releases estables en 10 semanas (`v0.1.0` 2026-10-17 → `v0.11.0` 2026-12-23), 5.577 estrellas, 491 forks, 92 issues abiertas; último commit de `main` observado 2026-12-25T06:15:41Z. |
| Crate de Android | `nsh-platform-android` 0.11.0 (Apache-2.0, Rust ≥1.97), crates `nsh-core`, `nsh-base`, `nsh-cli` 0.11.0 en crates.io. Ojo: el crate `nsh` de crates.io es un shell CLI antiguo no relacionado (`nuta/nsh` 0.4.2); `nsh-rs` no existe (404); `nsh-ui` 0.1.0 es una librería de componentes de terceros. |
| Plataformas Android | API 26+, `arm64-v8a`/`armeabi-v7a`/`x86_64`; el CLI empaqueta con las build-tools del SDK, sin Gradle. |

### 2.2 Cómo se buscó y qué fuentes se usaron

- La herramienta `web_search` del harness falló en las 5 consultas con **HTTP 402 Insufficient Balance** (`api.deepseek.com/v1/tools/search`, 2026-12-25 ~08:53:40Z). Quedó registrado; no se usó como evidencia. Fallback con `curl`: Bing 200 pero ruidoso (homónimos: NSH Digital Signage, NSH USA, National Society for Histotechnology), DuckDuckGo 202, Brave 429. **La evidencia sólida es de fuentes primarias**: crates.io API, GitHub API, documentación oficial en `nsh.dev`, el código del tag `v0.11.0` (clon superficial, 135 MB) y la release `nsh-macos-arm64.tar.gz` (108 MiB, SHA-256 verificado).
- Registro completo de peticiones, fechas UTC, códigos HTTP y consultas: `local/wave2-ui/nsh/report.md` y `local/wave2-ui/nsh/evidence/http-log.tsv` / `gh-log.tsv` (ignorados por Git).
- Fuentes clave: <https://github.com/longbridge/nsh> · <https://github.com/longbridge/nsh/releases/tag/v0.11.0> · <https://nsh.dev/docs/android> · <https://nsh.dev/docs/rust> · <https://nsh.dev/docs/accessibility> · <https://github.com/longbridge/nsh/issues/2103> · <https://crates.io/crates/nsh-platform-android>.
- **No se usó** Patina ni su fork como base ni referencia (AGENTS.md); solo se cita la issue pública de NSH que lo menciona.

### 2.3 Android TV: qué hay y qué no (verificado en código y docs del tag)

**Hay:** `idiom()` devuelve `"tv"` en Android TV (`UI_MODE_TYPE_TELEVISION`); foco direccional básico con `FocusFinder` de Android y `ArrowEntry` (la primera flecha enfoca el primer stop visible, #2361); teclas de hold/cancelación (#4271, #4884); documentación de accesibilidad (labels, roles, estados, TalkBack, tamaño de texto, movimiento reducido) y bugs de TalkBack corregidos (#2315, #6959).

**No hay:**

- **Soporte oficial de Android TV.** La issue [#2103](https://github.com/longbridge/nsh/issues/2103) («Support the TV OS family…», 2026-11-15) fue cerrada **`NOT_PLANNED`** el 2026-11-16 por el mantenedor: el soporte TV queda fuera del alcance de NSH. La issue pedía Android TV/Google TV, tvOS, Tizen y webOS; describía como trabajo pendiente foco/navegación compartidos, restauración de foco, listas virtualizadas y empaquetado TV.
- **Empaquetado Leanback.** La plantilla del manifiesto Android (`nsh-cli`) solo declara `MAIN` + `android.intent.category.LAUNCHER`; en el tag `v0.11.0` no hay `LEANBACK_LAUNCHER`, `android.software.leanback`, banner TV ni features de televisión. El APK se puede instalar por ADB, pero no aparecería en el launcher estándar de Android TV. La demo lo confirma con `aapt2 dump badging` (§2.4).
- **Documentación, ejemplos, tests o guía de TV.** Cero resultados de Android TV/Leanback/D-pad/mando en README, docs de Android/Rust/accesibilidad/plataformas/CLI y `llms.txt`, salvo la tabla de `idiom`. No hay tests de Android TV.
- **Foco/restauración TV-specific y listas virtualizadas grandes**, que son justo el caso de una guía IPTV de 3.000 canales.
- **Validación en TV real**, TalkBack en TV, teclas de canal/volumen/medios, overscan ni rendimiento.

### 2.4 Demo mínima Rust-only: diseño, build y ejecución (real)

Se partió de `nsh init dpad-probe --template rust`. La UI propia (`spikes/ui-shell/nsh/demo/src/lib.rs`, ~110 líneas) pinta título, ayuda, estado (`Presses`/`Last`) y cuatro botones `A1`, `A2`, `B1`, `B2` con `nsh_base::button()`; cada uno es un target enfocable con `focus_visible` (cambio de relleno) y `on_press`. Sin TSX, sin QuickJS, sin WebView y sin código de TiviMate.

**Build** (desde `local/wave2-ui/nsh/demo/dpad-probe`, con `nsh` 0.11.0 y Rust 1.98.1 local + target `aarch64-linux-android`, NDK 28.0.13004108):

```sh
nsh package --target android --abi arm64-v8a
```

Salida real (resumida; completa en `local/wave2-ui/nsh/evidence/android-build.log`):

```text
✓ Built the Rust crate nsh-app-dpad-probe (1m 15s)
✓ Built libnsh.so of nsh-app-dpad-probe for arm64-v8a (8m 11s)
✓ Packaged .nsh/out/DPad Probe.apk (arm64-v8a) (1.7s)
real 9m49.423s
```

- APK: `DPad Probe.apk`, **7.475.737 bytes**, SHA-256 `eeb8a9c6…ad602`, `minSdk 26`, `targetSdk 36`, `compileSdk 36`, `arm64-v8a`, firma debug; `libnsh.so` 14.856.968 B sin comprimir. **No** declara `LEANBACK_LAUNCHER` ni banner TV (solo `LAUNCHER`).
- Primer build en frío; **no se midió** rebuild en caliente ni otros ABI.
- Fricciones de entorno resueltas: `~/.rustup` no escribible → toolchain y `RUSTUP_HOME`/`CARGO_HOME` locales; `ANDROID_HOME`/`ANDROID_NDK_HOME` exportados; el CLI descarga runtime Android y TypeScript 7 en el primer build.

**Ejecución en `emulator-5554`** (Android 15, `arm64-v8a`, 1920×1080, 320 dpi; **no Android TV**):

- `adb install -r` → `Success`. `am start -W -n com.example.dpadprobe/com.longbridge.nsh.AppActivity` → `Status: ok`, `LaunchState: COLD`, **`TotalTime: 894 ms`**, `WaitTime: 905 ms` (dato de arranque del sistema en emulador, no benchmark).
- Foco D-pad real (capturas en `local/wave2-ui/nsh/evidence/screenshots/`, dumps en `evidence/ui/`):

| Paso | Tecla | Foco observado | Estado |
|---|---|---|---|
| 0 | — | ninguno (root) | `Presses: 0 · Last: A1` (detalle cosmético) |
| 1 | `DPAD_DOWN` | **A1** (`focused=true`) | sin cambio |
| 2 | `DPAD_RIGHT` | **A2** | sin cambio |
| 3 | `DPAD_CENTER` | A2 | **`Presses: 1 · Last: A2`** |
| 4 | `DPAD_DOWN` | **B2** | sin cambio |
| 5 | `ENTER` | B2 | **`Presses: 2 · Last: B2`** |
| 6 | `DPAD_LEFT` | **B1** | sin cambio |

- Sin `FATAL EXCEPTION` ni crashes en `logcat`; la primera flecha entra en la app y enfoca A1 (`ArrowEntry`/`FocusFinder`), y `DPAD_CENTER`/`ENTER` activan el botón enfocado. El foco se ve (relleno gris `ring` frente a negro `primary`).
- **No probado:** TV real/Leanback, TalkBack, teclas de canal/volumen/medios, long-press, Back/Home, ciclo de vida, guía 3.000/50.000, multi-ABI, AAB/release, integración con host Kotlin/Media3. El test de plantilla `App.test.tsx` se adaptó pero **no se ejecutó**.
- La demo versionable está en `spikes/ui-shell/nsh/` (código, `Cargo.lock` con `nsh-*` 0.11.0, `LICENSE-APACHE`, README con build/run). **No** se versionan `target/`, `.nsh/` ni el APK.

### 2.5 Qué prueba y qué no prueba la demo

**Prueba:** NSH v0.11.0 es obtenible (CLI, crates, runtime Android), **compila** una app Rust-only para Android con vistas nativas sin WebView/QuickJS, arranca en un Android 15 genérico y su D-pad básico mueve el foco y activa botones con `focus_visible`. No es un rumor ni un framework inexistente.

**No prueba:** Android TV/Leanback; TV real; TalkBack; teclas de mando; listas virtualizadas; guía a escala; rendimiento de UI; integración con Media3; release/AAB/SBOM; estabilidad a futuro. Por tanto **no permite comparar en igualdad de condiciones** con el prototipo Compose de guía: solo se comparan build, arranque y foco básico en el mismo emulador (§5).

### 2.6 Bloqueos concretos para adoptar NSH como shell de TV en Fase 1

1. **Android TV no es plataforma soportada** (issue #2103 `NOT_PLANNED`; sin `LEANBACK_LAUNCHER`/banner, docs ni tests TV).
2. **Sin validación en TV real, TalkBack ni guía grande** — no se cumplen los criterios 1–3 de ADR-0002.
3. **Foco y listas grandes sin resolver**: el foco es el `FocusFinder` de Android sobre vistas montadas; la propia issue #2103 enumera scopes de foco, restauración por identidad y revelado de ítems virtualizados como trabajo pendiente. Una guía IPTV es exactamente ese caso.
4. **Framework joven y de alto cambio**: 10 semanas de vida, 18 releases, rupturas de API en versiones menores, crates `nsh-*` acopladas a versión exacta, 92 issues abiertas, cadencia de 3–5 días. Adoptarlo implicaría pin + mantenimiento/upgrades frecuentes.
5. **Integración y empaquetado de producto sin evaluar**: `nsh.aar`/`NshView` dentro de un host Kotlin con Media3, AAB/release, multi-ABI y SBOM transitivo no se probaron.

> El bloqueo **no** es «NSH no existe» ni «no compila»: existe, es obtenible, compila y su D-pad básico funciona. El bloqueo es que **no es un framework de Android TV soportado ni validado**, y su madurez/ritmo no encajan con el riesgo del MVP.

## 3. Prototipo Compose for TV

### 3.1 Alcance y arquitectura

- **Ubicación:** `spikes/ui-shell/compose/` — app Android de un módulo (`:app`) en Kotlin con **Compose for TV**. `applicationId`/namespace `org.tivirust.spike.guide`; `versionName 0.1.0-spike`; `minSdk 23`, `compileSdk`/`targetSdk` 35; APK de depuración `arm64-v8a`. Manifest con `LAUNCHER` y `LEANBACK_LAUNCHER`, `android.software.leanback` y `android.hardware.touchscreen` como `required=false` (para que instale en el AVD de teléfono), `allowBackup=false`, orientación landscape y `singleTask`.
- **Dependencias fijadas:** Gradle wrapper **8.9**, AGP **8.7.3**, Kotlin **2.0.21** + plugin Compose, Compose BOM **2024.12.01** (UI/Foundation 1.7.6 resueltas), `androidx.tv:tv-material` **1.0.1**, `androidx.activity:activity-compose` **1.9.3**. Sin Navigation, Hilt, Media3, red, persistencia, librerías de iconos ni fuentes empaquetadas. Versiones y licencias en §9 y en `spikes/ui-shell/compose/README.md`.
- **Código propio** (≈3.300 líneas Kotlin + scripts):
  - `MainActivity.kt`: actividad única inmersiva; `dispatchKeyEvent` intercepta D-pad/OK/Menú/Back/Esc y long-press (temporizador de 400 ms; también `--longpress` por flag; la spec sugiere ~500 ms, se ajustará en TV real); el resto pasa al campo de búsqueda y al IME; registra la sonda de rendimiento.
  - `GuideState.kt`: **controlador de foco propio**, sin `focusRequester` de Compose. `Focus` sellado con IDs estables (`Rail`, `Group`, `Channel`, `Cell(channelId, programId)`, `SettingsRow`, `DetailAction`, `SearchResult`, `SourceRow`); pantallas `GUIDE/SEARCH/SOURCES`; overlays `SETTINGS/DETAIL/LICENSES`; mapa D-pad/OK/Menú/long-press/Back; foco atrapado; memoria de foco; ajustes; toasts; búsqueda local.
  - `GuideScreen.kt`, `OtherScreens.kt`, `App.kt`: guía, búsqueda, fuentes, hojas de Ajustes/Detalle/Licencias y toasts. `Icons.kt`: 14 iconos vectoriales dibujados con `Canvas` propio. `Tokens.kt`: tokens y geometría de la spec. `SyntheticData.kt`: generador determinista. `PerfProbe.kt` y `Formats.kt`.
  - Sin assets, textos, iconos ni fuentes de TiviMate. Sin fuentes ni imágenes empaquetadas: `FontFamily.SansSerif` (Roboto del sistema AOSP) y glifos propios.
- **Estado en memoria**, datos anclados al reloj del dispositivo; sin persistencia, red ni Media3. Un `kill` pierde ajustes y favoritos (a propósito en el spike).

### 3.2 Funcionalidad implementada (verificada en emulador)

| Área | Implementado | Capturas (1920×1080, propias) |
|---|---|---|
| P-01 Guía | Rail de 4 iconos (Buscar, Guía, Fuentes, Ajustes) con activo y foco; grupos con contador (Favoritos 130, Recientes 12, Todos los canales 3.000, 12 grupos de 250); carril de canal (nº, logo-inicial, nombre, actual, favorito); cabecera fecha/hora, marcas de 30 min y línea de «ahora»; 6 filas de 48 dp; celdas duración×4 dp/min con mínimo 48 dp; «Sin guía»; panel de información con rango, progreso y «A continuación»; preview estático 256×144; insignia «Spike». | `01`–`07`, `10`, `16`, `30` |
| D-pad, Back y memoria | Mapa de §6: rail ↔ grupos ↔ canal ↔ celda; Arriba/Abajo mantiene la hora; scroll mínimo; OK en grupo → primer canal/ahora; foco por ID al volver de hojas, búsqueda y detalle; Back cierra capas y en la raíz sale; MENÚ/long-press OK abren Detalle; foco atrapado en overlays. | `02`–`07`, `17`–`25`, `28`, `29`; logcat |
| P-09 Ajustes | 7 filas (VIS-11): Márgenes Normal/Amplios (aplica al instante; con Amplios se ven 5 filas), Reducir movimiento, Formato 24 h/12 h, Mostrar canales sin guía, Preview en la guía (estática, on/off), Licencias de código abierto + Versión/build informativa y nota de privacidad. | `08`–`16` |
| P-05 Detalle | Hoja 360×486 tras MENÚ o long-press OK: canal, título, rango, duración, progreso, estado, descripción, acciones Ver ahora / Añadir·Quitar favoritos / Cerrar; anillo modelo B; favorito actualiza la fila y avisa; Back restaura el foco de la celda. | `17`–`20` |
| P-06 Búsqueda (mínima) | Campo con IME y búsqueda local en **canales y programas**; resultados agrupados con contador; detalle desde un resultado; Back restaura el foco. | `21`–`25` |
| P-07 Fuentes (mínima) | Fuente sintética «Lista demo sintética» (3.000 canales) con estado «Cargada»; acciones informativas/toast; sin editor ni red. | `26`, `27` |
| P-10 Licencias | Página local con scroll y texto propio (código del spike, AndroidX/Compose Apache-2.0, Gradle/AGP, Roboto del sistema, datos sintéticos); sin enlaces externos (VIS-12). | `13`–`15` |
| Toasts | «Ver ahora» (no hay reproductor: informa de que el spike no reproduce), favoritos, fuentes y cambios de ajuste. | `19`, `27` |

**No implementado a propósito:** reproducción/Media3, reproductor y HUD, overlay de canales, menú contextual, editor de fuentes, estados de carga/error/offline, persistencia, TalkBack real, RTL, escala de texto, preview en vivo ni selección de audio/subtítulos. No hay acciones enfocables muertas: las no implementadas no son enfocables o muestran un estado/toast informativo. No hay tests unitarios/instrumentados: la verificación es el recorrido guionizado de `measure.sh`, los logs y las capturas.

### 3.3 Tokens y geometría aplicados

| Grupo | Aplicación en el prototipo |
|---|---|
| Color | `bg.base #101316`, `bg.surface #1D2023`, `bg.raised #2B2E31`, `bg.inset #060809`; `focus.fill #E1E3E5` + `text.inverse #0B0E12`; `focus.ring #FFFFFF`, `focus.edge #060809`; `accent #90CAF9`, `selection.fill #23384F`, `accent.subtle #15324A`; `text.primary #E8EBEE`, `text.secondary #B4BEC9`, `text.tertiary #9CA7B3`; scrim negro 60 %. |
| Tipografía | Escala 44/52, 32/40, 24/32, 20/28, 16/24, 14/20 sp, pesos 400/500 y `tnum` en horas, contadores y números; `FontFamily.SansSerif` del sistema (sin empaquetar Roboto). |
| Geometría | Safe 48/27 dp (`Normal`) y 64/36 dp (`Amplios`); rail 56, grupos 180, canal 224, timeline 404 visibles, 240 dp/h (4 dp/min), celda 44 + 4, mínimo 48 dp de celda, 6 filas (5 con `Amplios`), preview 256×144, info 360×144, hoja 360×486 (468 con `Amplios`), padding 24, radios 8/12. |
| Foco | Modelo A por inversión en celdas, filas de canal, grupos, filas de Ajustes y resultados; modelo B (hueco 2 + anillo 3 + filo 2 dp) en acciones de Detalle, campo de Búsqueda y piezas claras (`Ver ahora`, captura `17`); canal actual con `selection.fill` + barra/triángulo `accent`; programa actual `accent.subtle`; sin `scale` ni reflujo. |
| Movimiento | Apertura/cierre de hojas con fade + 24 dp de desplazamiento (180/140 ms; 0 con «Reducir movimiento»); resto de cambios directos; sin shimmer. |

Las constantes están en `Tokens.kt` (`Tokens`, `Typo`, `Geometry`). Las capturas de 1920×1080 confirman la composición: timeline desde x≈1017 px (508,5 dp), paso de fila 96 px (48 dp), preview 512×288 px (256×144 dp), hoja 720×972 px (360×486 dp). No se hizo una auditoría de píxeles exhaustiva; las diferencias visuales se registran en §4.

### 3.4 Datos sintéticos (3.000 canales / 50.000 programas)

- Generador propio `SyntheticData.kt` (semilla `0x54564952555354`): **3.000 canales** y **50.000 programas** exactos — 2.820 canales con EPG (2.060×18 + 760×17 = 50.000) y 180 sin EPG; 12 grupos de 250; pseudo-grupos Favoritos (130) y Recientes (12); horizonte de 22 h; duraciones 10–120 min; títulos/descripciones con plantillas propias («Canal Demo 0001…», «Programa de ejemplo 00001…»), algunos títulos largos. Anclado al minuto actual del dispositivo; sin red ni ficheros.
- En el arranque frío medido: `genMs=764`, `totalInitMs=820` (`onCreate`), `channels=3000`, `programs=50000`, `density=2.0`, `fontScale=1.0`.
- La escala y la virtualización se detallan en [guide-scale.md](guide-scale.md): solo se componen las filas visibles (`LazyColumn`) y las celdas de su ventana; `cellsByChannel` precomputa la geometría; la búsqueda recorre arrays indexados. **No se modifica** `tools/fixtures/**` (S7).

### 3.5 Build, instalación y ejecución reproducibles

Requisitos: JDK 21, Android SDK (platform 35 y build-tools), emulador `emulator-5554` encendido. Desde el worktree:

```sh
cd spikes/ui-shell/compose
# Crear local.properties con sdk.dir="$HOME/Library/Android/sdk" (ignorado por Git)
./scripts/build.sh     # Gradle wrapper 8.9 -> app/build/outputs/apk/debug/app-debug.apk
./scripts/install.sh   # solo acepta emulator-5554; adb install -r
./scripts/measure.sh   # tour D-pad + capturas + gfxinfo + meminfo + top + PerfProbe (~2 min)
```

`build.sh` fija por defecto `GRADLE_USER_HOME` bajo `local/wave2-ui/gradle-home` (ignorado), busca JDK 21 y `$HOME/Library/Android/sdk`, y copia el APK a `local/wave2-ui/compose/`. Salida real: `BUILD SUCCESSFUL`; APK del build medido **7.686.544 bytes** (`7,33 MiB`), SHA-256 `9117c537…c858ad`, `versionCode 1`, `versionName 0.1.0-spike`, `minSdk 23`, `targetSdk 35`; `adb install -r` → `Success`. El APK, el proyecto Gradle con caché, las capturas y las salidas viven en `local/` o en directorios ignorados (`build/`, `.gradle/`); **no se versionan**.

`measure.sh` rechaza cualquier serial distinto de `emulator-5554`, no ejecuta `adb kill-server`, no toca `ar.tvplayer.tv` y deja el prototipo en primer plano. Detalle de comandos y salidas en [guide-scale.md](guide-scale.md) §2 y §4.

### 3.6 Mediciones reales en `emulator-5554` (resumen)

Todo lo siguiente es **emulador Android 15 de teléfono/tableta**, no TV real. Salidas crudas en `local/wave2-ui/evidence/`; detalle y comandos en [guide-scale.md](guide-scale.md).

| Métrica | Resultado real | Lectura |
|---|---|---|
| Arranque frío `am force-stop` + `am start -W` | **2.205 ms** (#1), **2.005 ms** (#2), **1.755 ms** (final); `Status: ok`, `LaunchState: COLD`; `WaitTime` 1 ms más | Incluye generación de datos: `genMs=764`, `totalInitMs=820`. El arranque frío del producto vendrá de store/DB, no de generar 50.000 programas. |
| Volver a primer plano (`HOME` + `am start -W`) | `LaunchState: HOT`, **322 ms** | La actividad vuelve al frente; no es un arranque de proceso. |
| Foco D-pad (PerfProbe, `eventTime`→primer callback de `Choreographer`; n=155) | **p50 14 ms · p95 25 ms · máx 48 ms**; `frameDelay` p50 12 / p95 23 / máx 30; `inputAge` p50 2 / p95 4 ms | Todas las muestras por debajo de 120 ms. No incluye scan-out ni mando físico; cuantizado por vsync (60 Hz ≈ 16,7 ms). |
| `gfxinfo` — tour completo (388 frames) | 202 janky (**52,06 %**; legacy 27,06 %); p50 18 ms, p90 40, p95 53, p99 81; missed vsync 10; slow UI thread 57; slow draw 148 | El tour incluye apertura/cierre de hojas, búsqueda con IME y cambios de layout; build debug sobre GPU virtual por software. |
| `gfxinfo` — scroll stress (reset + 30×DOWN/10×UP; 123 frames) | 52 janky (**42,28 %**; legacy 15,45 %); p50 18 ms, p90 34, p95 46, p99 77; missed vsync 5; slow UI thread 18; slow draw 32 | Mejor que el tour, pero **no permite declarar 60 fps** ni un rendimiento de gama media. |
| Memoria (`dumpsys meminfo`) | Reposo: **PSS 113.921 KB** (~111 MiB), RSS 202.552 KB (~198 MiB), Java 50.048, Native 20.184. Tras tour: **PSS 136.292 KB** (~133 MiB), RSS 231.804 KB (~226 MiB), Java 56.632, Native 24.088. | En emulador; sin fuga medida ni uso de 1 h. |
| CPU (`top -b -n 1`, instantánea) | Reposo: 0,0 %, RES 203 M, TIME+ 0:03.51. Tras tour: 0,0 %, RES 224 M, TIME+ 0:08.34. | `top -b -n 1` es una foto, no una media; no se midió energía ni CPU sostenida. |
| Búsqueda | «Canal Demo 00» → 99 canales; «Programa de ejemplo 0012» → 10 programas; límite de 30 filas por sección con contador | Búsqueda local sobre 3.000/50.000 en el hilo principal; no se midió latencia de tecleo. |
| Capturas propias | 31 PNG 1920×1080 con datos sintéticos en `local/wave2-ui/evidence/screenshots/` | No versionadas. |

**Verificación independiente del Lead (2026-12-25T09:33:51Z, tras las mediciones):** `am force-stop` + `am start -W` → `Status: ok`, `LaunchState: COLD`, **TotalTime 2.125 ms**, `WaitTime 2.147 ms`; varias teclas D-pad movieron el foco a la fila 6 (celda «Programa de ejemplo 00091 · Edición especial»), actualizaron el panel a «Canal Demo 0006» y desplazaron el timeline; capturas en `local/wave2-ui/lead-verify/lead-0*.png`. Sin reset de `gfxinfo`, esa ventana dio 38 frames, 12 janky (31,58 %), p50 23 ms, p95 200 ms (incluye el arranque; no comparable con §4.3) y PSS 126.151 KB; la app quedó en primer plano. Es una comprobación de que el build instalado se comporta como describe `compose-builder`, no una segunda medición de rendimiento.

**Incidencia de guion corregida:** la primera pasada del tour (10:17–10:19 CEST) no llegó a la pantalla de Fuentes: tras cerrar el Detalle de un resultado, el IME seguía visible y el siguiente `BACK` lo consumió el sistema; las capturas `25`–`27` de esa pasada quedaron mal etiquetadas. Se corrigió la app (`MainActivity` oculta el IME tras cada tecla si el foco no está en el campo) y el guion, y se repitió el tour completo (10:23–10:25 CEST); **todos los números y capturas de este documento son de la pasada final**, en la que `25` muestra Búsqueda con el foco restaurado en el resultado, `26` Fuentes y `27` Fuentes con el toast. El hallazgo de usabilidad del IME (con el teclado visible, el primer Back lo consume el sistema y el segundo es Back de la app) se mantiene como observación y se validará con teclado TV. Ver [guide-scale.md](guide-scale.md) §4.7.

**Lectura de rendimiento:** el prototipo escala funcionalmente y la respuesta al foco es buena en el emulador, pero `gfxinfo` muestra jank significativo en un build **debug** con **GPU virtual software** (el histograma GPU incluye 25 frames del tour y 4 del scroll marcados 4950 ms, artefacto del emulador que no se interpreta como tiempo real). No se cumple ni se declara un objetivo de 60 fps ni de gama media: hace falta build release, TV/gama media real y perfilado antes de congelar (D-03/NV-04).

### 3.7 Límites del prototipo

- No es producto: sin Media3, reproducción, reproductor/HUD, overlay de canales, audio/subtítulos, red, persistencia, estados de carga/error/offline ni preview en vivo (D-02: tarjeta estática).
- Build de depuración; sin minify, sin baseline profile, sin medición de release ni de energía; GPU virtual software del emulador.
- Datos generados en memoria al arrancar (764 ms); no es un store ni un importador de EPG.
- Accesibilidad básica (semántica/etiquetas en nodos principales, foco propio), sin TalkBack ni auditoría; sin RTL, pseudo-localización ni escala de texto.
- Sin tests unitarios/instrumentados. Sin hilo de fondo para búsqueda; el IME del sistema tapa parte de la pantalla de Búsqueda y se comporta como teclado de teléfono, no como teclado TV.
- **Long-press OK = 400 ms** en el prototipo (la spec propone ~500 ms); es un ajuste de prueba, a validar con mando físico. En la primera pasada del tour el IME consumía un `BACK`; se corrigió la app (ocultar el IME tras cada tecla si el foco no está en el campo) y el guion, y se repitió la medición (§3.6).
- Otros límites observados: descripción del Detalle elipsada a 4 líneas (3 en `Amplios`) sin scroll; contadores de grupo ocultos si no caben (p. ej. «Todos los canales»); favorito como insignia de 12 dp sobre el logo; ajustes/favoritos sólo en memoria de sesión; licencias resumidas sin textos completos; en `Amplios` el ancho útil es 832 dp y el info/timeline pasan a 328/372 dp (5 filas).
- La comparación con TiviMate es parcial (§4): TiviMate, en esta imagen de teléfono, usa su layout compacto, no el layout TV de la spec; y no se probó en TV real.

## 4. Contraste con TiviMate 6.0.0 (emulador y referencia local)

### 4.1 Observación de TiviMate 6.0.0 en marcha

`reference-scout` observó TiviMate 6.0.0 (paquete `ar.tvplayer.tv`, SHA-256 del APK idéntico al de la referencia autorizada) en `emulator-5554`, con una lista M3U **sintética** propia de 16 canales y sin EPG aplicado. Dejó 22 capturas propias 1920×1080, 24 dumps de accesibilidad y notas con comandos y medidas en `local/wave2-ui/reference/` (ignorado por Git). Hechos observados:

- **Foco = inversión clara + texto oscuro, sin anillo, sombra ni `scale`:** fila de Ajustes `#E1E3E5`, botón del vacío `#E0E2E4`, fila del asistente y celda de guía `#DEDFE2`. En la guía, la fila enfocada resalta además el área de canal (`#25272A`).
- **Hoja lateral de Ajustes: 360×508 dp** en x 584–943,5 dp, y 16–523,5 dp (margen de 16 dp), radio 12 dp, fondo `#1D2023`, scrim negro al 60 % (`#101316`→`#060809`). Tarjeta `#2B2E31` con **10 filas de 344×40 dp**; la fila enfocada ocupa **todo el ancho de la tarjeta** (sin inset de 8 dp), radio 8 dp, título de hoja ~20 sp. **Wrap** Arriba/Abajo en Ajustes. «About»: solo versión y etiqueta de producto de pago; foco en contenedor desplazable sin señal visible; Back desde About restaura la fila «About»; **Back desde Ajustes vuelve al vacío con foco en «Add playlist», no en «Settings»**.
- **Guía con la lista sintética (EPG no aplicado):** layout **compacto de tarjetas** — preview 320×180 dp en (16,12), tarjeta de información ~592×180 dp en (352,12) con borde `#25272A`, lista plana de canales con paso de **39 dp**, celdas desde x=278 dp, timeline de **320 dp/h**, 8 filas visibles, **sin rail ni grupos visibles**. Foco inicial en fila 1 + primera celda; Derecha → celda 2 y auto-scroll del timeline; Abajo → fila 2 a la misma columna; Izquierda → fila/canal 2; celdas `#181B1E`/`#202326`, fila enfocada `#404245`, celda enfocada `#DEDFE2` con tramo transcurrido `#D0D1D4`; aviso inferior claro de 252×44,5 dp a 16 dp del borde.
- **Mismo APK, otro layout:** el corpus estático `05`–`07` (ADT-3/5556) sí muestra el layout TV con rail, grupos, preview en x≈316 dp, filas de ~40 dp y 320 dp/h. El AVD `emulator-5554` **no tiene features `leanback`/`television`** (`ro.build.characteristics=emulator`), así que TiviMate lo detecta como teléfono/tableta y usa su layout compacto. La causa exacta no se verificó; no se exploraron ajustes que pudieran cambiarla.
- **No observado en TiviMate:** reproductor/HUD (los streams `.invalid` no reproducen), overlay de canales, búsqueda, detalle, menús contextuales, diálogos, movimiento/tiempos, TalkBack, RTL, texto grande, 4K, overscan ni mando físico. El EPG no llegó a aplicarse (todo «No information»).

Estas observaciones se registraron en [visual-spec.md](../visual-spec.md): §2.2 (revisión ola 2), §4.5 (corrección de la afirmación sobre el inset de la fila enfocada) y §8.1 fila 25 (guía en emulador de teléfono). **La geometría aprobada D-03 no cambia**: el prototipo implementa el layout TV de la spec, no el layout compacto que TiviMate muestra en este AVD de teléfono.

### 4.2 Paridad y desviaciones (prototipo frente a TiviMate)

| Área | TiviMate 6.0.0 observado | Prototipo TiviRust (spec aprobada) | Veredicto |
|---|---|---|---|
| Superficies y acento | `#101316`, `#1D2023`, `#2B2E31`, `#E1E3E5`, `#90CAF9` | Mismos tokens | **Coincide** (VIS-01). |
| Foco | Inversión clara + texto oscuro; sin anillo | Inversión en filas/celdas/grupos + anillo blanco con filo (`2+3+2 dp`) en acciones/toggles claros | **Coincide en concepto**; el anillo es desviación propia aprobada (VIS-01) para piezas claras/vídeo. |
| Texto principal / secundario | `#F0F1F1` / `#606060` | `#E8EBEE` / `#B4BEC9` | **Desviación intencionada** (AA y expresión propia; VIS-01). |
| Hoja Ajustes | 360×508 dp a 16 dp, radio 12, scrim 60 % | 360×486 dp a 27 dp (safe 5 %), radio 12, scrim 60 % | **Desviación intencionada** por overscan (D-03; NV-03). |
| Título de hoja; filas | ~20 sp; 10 filas de 344×40 dp en tarjeta; wrap | 24 sp; 7 filas de 48 dp sin tarjeta, sobre `bg.surface`; sin wrap (tope) | **Desviación intencionada** (10-foot, 48 dp, 7 filas VIS-11); el wrap de Ajustes se registra como diferencia y candidato P2. |
| Back desde Ajustes | Al vacío, foco en «Add playlist» (no en el disparador) | Al disparador (rail Ajustes) | **Desviación intencionada** (spec §6.4/6.5: memoria de foco); se registra la diferencia. |
| About / Licencias | Solo versión; sin licencias | Página local con licencias y scroll, sin enlaces externos | **Desviación intencionada** (VIS-12, ADR-0004). |
| Layout de guía | Compacto en este AVD (tarjetas, lista plana, 39 dp, 320 dp/h, sin rail/grupos); layout TV en corpus ADT-3 | Rail 56 + grupos 180 + canal 224 + timeline 404; preview 256×144; info 360 sin tarjeta; 6 filas de 48 dp; 240 dp/h | **Diferencia mayor respecto a lo observado en este AVD**; el prototipo sigue la spec TV aprobada (D-03). Validar en TV real (NV-03/NV-10). |
| Densidad de filas y timeline | 39–40 dp; 320 dp/h | 48 dp (44+4); 240 dp/h | **Desviación intencionada** (D-03: 6 filas legibles, más horas visibles). |
| Preview | 320×180 con vídeo (negro sin señal) | 256×144 tarjeta estática + fallback **del canal enfocado** (no del sintonizado) | **Desviación intencionada** (VIS-02: estático en Fase 0; vivo condicionado); en Fase 1 el preview debe seguir al sintonizado o al foco según spec. |
| Panel de información | Tarjeta ~592×180 con borde, título 20 sp, meta 14 sp, descripción y siguiente | Texto sobre `bg.base`, 360×144, título 20/28, meta 16, siguiente; descripción en Detalle | **Desviación intencionada** (D-03; más filas de guía). |
| Foco de fila en guía | Resalta el área de canal (`#25272A`) y la celda enfocada | Foco solo en la celda/canal enfocado; canal actual con `selection.fill` | **Diferencia** (P2): añadir resaltado de fila enfocada es candidato a pulido. |
| Celdas en emisión | En TiviMate sin EPG no se observó; en la referencia estática la celda actual es más clara | `accent.subtle` + texto claro; celda enfocada `focus.fill` | **Parcial / no comparable** con EPG real (TiviMate no aplicó EPG). |
| Datos y densidad | 16 canales sintéticos, sin EPG | 3.000 canales / 50.000 programas con EPG | **No comparable**; la densidad de celdas y el scroll son distintos por diseño. |
| Búsqueda, Detalle, Ajustes propios, Licencias | Parcial o no observados | Implementados a nivel de spike (P-06, P-05, P-09, P-10) | **No comparable en TiviMate**; se contrastan con la spec. |
| Long-press OK | No probado en TiviMate | 400 ms; abre Detalle | **Desviación de prueba** frente a los ~500 ms de la spec; validar en TV. |
| RTL, TalkBack, escala de texto, movimiento, 4K/overscan, mando físico | No observados | No implementados/probados salvo hoja 180/140 ms | **`NO VERIFICADO`** en ambos. |

Conclusión de paridad: el prototipo reproduce la **gramática visual** de la spec aprobada (superficies oscuras, foco invertido, acento, densidad, jerarquía, composición TV) y coincide con TiviMate en el modelo de foco y la paleta base; las diferencias de composición y densidad son las **desviaciones aprobadas** de D-03/VIS-02/VIS-12 y las que impone el AVD de teléfono (TiviMate no muestra su layout TV en este emulador). **No se declara paridad visual completa** ni se ha hecho comparación perceptual en TV real (NV-10).

## 5. Evaluación de los criterios de ADR-0002

Criterios de [ADR-0002](../adr/0002-ui-shell-spike.md). La comparación **no es en igualdad de condiciones**: la demo NSH es un probe de 4 botones y el prototipo Compose es una guía con 3.000/50.000; se comparan entorno, build, arranque y D-pad básico, no funcionalidad ni rendimiento de guía.

| Criterio | NSH (demo mínima) | Compose for TV (prototipo) | Estado |
|---|---|---|---|
| 1. D-pad y foco: guía, listas, diálogos, ajustes, atrás; emulador + TV real | 4 botones; la primera flecha enfoca A1; flechas mueven foco y OK/Enter activan; sin listas, ajustes, atrás, long-press ni TV real | Guía/grupos/celdas/rail, Ajustes, Detalle, Búsqueda, Fuentes; Back, MENÚ, long-press y memoria de foco en emulador; **TV real no** | **Parcial en ambos; Compose cubre mucho más; TV real pendiente** |
| 2. Rendimiento 3.000/50.000 | No medido; solo arranque de app mínima (894 ms) | Medido en emulador: arranque 1,8–2,2 s (incl. `genMs=764`), foco p50 14/p95 25 ms, scroll con jank 42 % (`gfxinfo`) | **Parcial**: escala funcionalmente; no se declara 60 fps ni gama media; TV real pendiente |
| 3. Accesibilidad y TV: TalkBack, texto grande, contraste, teclas, Back/Home, lifecycle | Docs y fixes recientes de TalkBack/teclas; sin probar TalkBack ni TV | Semántica/etiquetas básicas y Back/Menú en emulador; **sin TalkBack**, sin escala de texto, sin RTL; sin TV | **No verificado** |
| 4. Integración con host Kotlin/Media3 y FFI | App Rust-only standalone; `nsh.aar`/`NshView` documentado, no probado con host/Media3 | Kotlin nativo (host Kotlin/Media3 natural); **sin Media3** en el spike; FFI no probado (ADR-0001) | **Parcial, favorable a Compose** |
| 5. Coste y riesgo: build, pin, ritmo, comunidad, docs | Apache-2.0; build real 9m49s en frío; repo de 10 semanas, 18 releases, rupturas de API, versión exacta acoplada, 92 issues | Gradle/AGP/Kotlin maduros; build reproducible; sin dependencias raras; comunidad y tooling Android amplios | **Compose favorable; NSH riesgo alto** |
| 6. Licencia y empaquetado | Apache-2.0 compatible; APK 7,13 MiB (`arm64-v8a`, debug), `libnsh.so` 14,86 MB; **sin `LEANBACK_LAUNCHER`/banner**; SBOM transitivo pendiente | Apache-2.0; APK 7,33 MiB debug con `LEANBACK_LAUNCHER`; deps fijadas; sin fuentes empaquetadas; sin release/AAB/SBOM | **Compatible; empaquetado de release pendiente** |

**Conclusión:** NSH **no supera** los criterios 1–3 tal como los exige ADR-0002 (TV real, TalkBack, guía a escala) y añade riesgo de framework joven sin soporte TV. Compose for TV cubre el prototipo completo, tiene mejor encaje de integración y menor riesgo, pero **tampoco cumple aún** los criterios en TV real ni TalkBack. Por eso la ADR no pasa a «Aceptado» pleno: queda **Aceptada para Fase 1 con validación en TV real pendiente** (decisión condicionada, §6).

## 6. Recomendación y condiciones

### 6.1 Recomendación

1. **Adoptar Jetpack Compose for TV (Kotlin) como shell de UI de Fase 1**, con el núcleo Rust detrás de la fachada/FFI de ADR-0001 y un host Kotlin fino para Media3, ciclo de vida y Keystore. **No adoptar NSH** para Fase 1. Estado de [ADR-0002](../adr/0002-ui-shell-spike.md): **«Aceptada para Fase 1 con validación en TV real pendiente»**.
2. **Qué autoriza y qué no.** Autoriza crear el esqueleto de `apps/android-tv` con Compose for TV y comenzar la implementación de Fase 1 (tokens, componentes, guía) sin añadir dependencias NSH al producto. **No** es aceptación plena: los criterios 1 (emulador **y TV real**) y 3 (TalkBack/TV) de ADR-0002 no se cumplen aún, y la validación en TV real sigue pendiente. Si falla, se reabre ADR-0002 y se reevalúa (incluida NSH).
3. **NSH queda evaluado y no seleccionado para Fase 1** — no porque no exista o no compile (se construyó y ejecutó una demo), sino por: ausencia de soporte oficial Android TV ([#2103](https://github.com/longbridge/nsh/issues/2103) `NOT_PLANNED`), empaquetado sin `LEANBACK_LAUNCHER`/banner, falta de validación TV/TalkBack/guía grande y foco virtualizado, y coste/riesgo de un framework de 10 semanas con rupturas de API. Se conserva el prototipo y la demo como evidencia, sin dependencia de producto.
4. **NSH se reevalúa solo si** se cumplen todas: (a) soporte Android TV oficial o capa TV externa mantenida (no un fork privado) con Leanback, banner y teclas de mando; (b) evidencia en TV real de D-pad/Back/long-press/TalkBack/lifecycle; (c) rendimiento con guía de 3.000/50.000 y listas virtualizadas; (d) estabilidad/plan de upgrades; (e) integración real con host Kotlin/Media3; (f) auditoría de licencias/SBOM transitivo. Mientras tanto, no se fija NSH en código de producción.

### 6.2 Condiciones para pasar a «Aceptada» (sin condiciones)

- **TV real (bloqueante):** validar en al menos una TV Android real (idealmente dos gamas, 1080p y, si hay, 4K) con mando físico: mapa D-pad completo, Back, Menú, long-press, foco inicial/memoria, bordes, overscan con recorte del 5 %, legibilidad a 2–3 m y ausencia de P0/P1.
- **Rendimiento en gama media:** build release, perfilado real, objetivo de fluidez con 3.000/50.000 y presupuesto de memoria; resolver el jank observado en emulador si se confirma en TV.
- **Accesibilidad:** TalkBack/Switch Access en las pantallas y overlays principales, escala de texto 1.3–2.0×, RTL forzado y pseudo-localización; sin P0/P1.
- **Media3 y preview:** la integración de reproducción y audio/subtítulos va en su tarea/ADR; el **preview en vivo** (VIS-02) solo se adopta si se mide que no daña scroll ni rendimiento en gama media; Fase 0 usa tarjeta estática/fallback.
- **Embalaje:** actualizar `docs/development.md` con los comandos oficiales, actualizar `docs/compliance/**`/SBOM al incorporar las dependencias de producto, y fijar versiones.

### 6.3 Consecuencias y siguientes pasos

- El prototipo de `spikes/ui-shell/**` **no se copia** a `apps/android-tv` ni se convierte en producto; `apps/android-tv` no se toca en este PR. La creación del esqueleto Compose for TV y la migración de tokens/componentes es una tarea de Fase 1 (issue derivada sugerida).
- Se añade la evidencia de la ola 2 a ADR-0002 y al [índice de ADR](../adr/README.md); `docs/visual-spec.md` queda aprobada para Fase 1 con la observación del layout compacto de TiviMate en AVD de teléfono.
- Quedan para Fase 1: perfilado/gfxinfo en TV/gama media, TalkBack, escala de texto, RTL, preview en vivo, Media3/HUD/overlay, estados de carga/error/offline, editor de fuentes, persistencia. La lista de lo no verificado está en §8.
- Riesgo principal: **falsa confianza por evidencia de emulador**. Mitigación: etiquetar todo como emulador, mantener `NO VERIFICADO` y no congelar la shell ni declarar paridad hasta la validación en TV real.

## 7. Reproducibilidad

### 7.1 Árbol versionado

```text
spikes/ui-shell/
├── README.md                 índice y cómo reproducir
├── compose/                  app Compose for TV (Kotlin), Gradle wrapper, scripts y README
│   ├── app/src/main/...      código propio (Kotlin) y recursos mínimos
│   ├── gradlew, gradle/      wrapper 8.9 (jar + properties)
│   └── scripts/              build.sh, install.sh, measure.sh, analyze_perf.py
└── nsh/                      demo NSH (Rust-only) versionable
    ├── LICENSE-APACHE        licencia de NSH (Apache-2.0)
    ├── README.md             build/run reproducibles y versiones
    └── demo/                 Cargo.toml/lock, nsh.json, src/lib.rs, App.test.tsx...
```

No se versionan: APK, `app/build/`, `.gradle/`, `local.properties`, `target/`, `.nsh/`, capturas, logs, datos generados ni la caché de Gradle (`local/wave2-ui/gradle-home/`). El `.gitignore` raíz cubre `local/`, `build/`, `.gradle/`, `*.apk`, `local.properties`; el `.gitignore` de la demo NSH cubre `target/` y `.nsh/`.

### 7.2 Comandos (probados)

**Compose for TV** (desde el worktree; requiere JDK 21, Android SDK y `emulator-5554` encendido):

```sh
cd spikes/ui-shell/compose
./scripts/build.sh      # Gradle 8.9 (wrapper); GRADLE_USER_HOME en local/wave2-ui/gradle-home
./scripts/install.sh    # solo emulator-5554; adb install -r
./scripts/measure.sh    # tour, capturas, gfxinfo, meminfo, top, PerfProbe (~2 min)
```

- Crear antes `spikes/ui-shell/compose/local.properties` con `sdk.dir=$HOME/Library/Android/sdk` (ignorado). Los scripts asumen `ANDROID_HOME` por defecto en `$HOME/Library/Android/sdk`, `JAVA_HOME` 21 y `GRADLE_USER_HOME` en `local/wave2-ui/gradle-home`.
- Evidencia generada: `local/wave2-ui/evidence/` (`launch-cold*.txt`, `launch-warm.txt`, `gfxinfo-*.txt`, `meminfo-*.txt`, `top*.txt`, `perf-probe-stats.txt`, `logcat-*.txt`, `screenshots/*.png`) y `local/wave2-ui/compose/tivirust-guide-spike-debug.apk`.
- `analyze_perf.py` recalcula la tabla de PerfProbe desde `logcat-tour.txt` y `logcat-scroll.txt` (misma salida que `perf-probe-stats.txt`).

**NSH** (desde `local/wave2-ui/nsh/demo/dpad-probe`, con `nsh` 0.11.0, Rust 1.98.1 + target `aarch64-linux-android`, NDK 28.0.13004108):

```sh
nsh package --target android --abi arm64-v8a
adb -s emulator-5554 install -r ".nsh/out/DPad Probe.apk"
adb -s emulator-5554 shell am start -W -n com.example.dpadprobe/com.longbridge.nsh.AppActivity
```

Pasos completos, variables `NSH_HOME`/`NSH_CACHE`/`RUSTUP_HOME`/`CARGO_HOME` y versiones fijadas: `spikes/ui-shell/nsh/README.md` y `local/wave2-ui/nsh/report.md`. El proyecto NSH de trabajo (`local/wave2-ui/nsh/demo/`, con `target/` de 2,6 GB y el APK) no se versiona; lo versionado es la fuente (10 ficheros, 144 KB).

### 7.3 Evidencia cruda (local, no versionada)

- `local/wave2-ui/reference/`: notas de observación de TiviMate (`notes.md`), checklist (`parity-checklist.md`), 22 capturas propias, 24 dumps, M3U/XMLTV sintéticos.
- `local/wave2-ui/nsh/`: informe (`report.md`), evidencias HTTP/GitHub, clon del tag, build log, APK, capturas y dumps de la demo.
- `local/wave2-ui/evidence/`: salidas de Compose y capturas finales.
- `local/wave2-ui/compose/`: APK del prototipo.

## 8. Lo no verificado y limitaciones

- **TV real:** ninguna. Todo lo medido es `emulator-5554` (Android 15, `sdk_gphone64_arm64`, `arm64-v8a`, 1920×1080, 320 dpi, 60 Hz, sin features `leanback`/`television`), con D-pad inyectado por ADB. Sin TV real, overscan, brillo bajo, 4K, gama media/baja ni mando físico (D-pad, OK largo, Menú, Back largo, CH+/−, teclas de color).
- **Accesibilidad:** TalkBack, Switch Access, escala de texto 1.3/1.5/2.0, RTL forzado, pseudo-localización, 32 idiomas, contraste percibido con sonda, foco de accesibilidad y anuncios. Sólo hay semántica/etiquetas básicas en el código.
- **Rendimiento:** no se declara 60 fps ni gama media; `gfxinfo` con jank en emulador software, build debug; sin release/minify/baseline profile, sin perfilado con Perfetto, sin consumo/energía ni uso de 1 h; `top` es una instantánea. El arranque incluye generación en memoria, no store/DB ni EPG real.
- **Reproducción y Media3:** reproductor, HUD, overlay de canales, zapping, audio/subtítulos, errores de stream, preview en vivo, estabilidad de una hora y 18/20 streams. El prototipo sólo tiene preview estático y un toast de «Ver ahora».
- **Estados y pantallas:** carga, error, offline, vacío sin fuentes, editor de fuentes, menú contextual, diálogos, fuentes múltiples, persistencia, refresco; todo fuera del spike.
- **NSH:** no se probó en TV real ni TalkBack; no se probaron teclas de canal/volumen/medios, long-press, Back/Home, ciclo de vida, guía 3.000/50.000, listas virtualizadas, multi-ABI, AAB/release, integración `nsh.aar`/host Kotlin/Media3 ni SBOM transitivo. `App.test.tsx` no se ejecutó. La demo no prueba una app de TV.
- **Comparación con TiviMate:** no hay comparación perceptual lado a lado en TV real; TiviMate en este AVD usa su layout compacto (no el TV) y su EPG no se aplicó; no se observaron reproductor, overlay, búsqueda, detalle, menús ni RTL. La comparación de composición es con la spec y con la referencia estática `05`–`07`.
- **Medición:** la primera pasada del tour se descartó por un defecto de guion (IME/Back); la pasada final es la evidencia de §3.6 y [guide-scale.md](guide-scale.md); el IME del sistema tapa parte de Búsqueda y su comportamiento con mando no se evaluó; latencia PerfProbe es `eventTime`→callback (no scan-out); `top` es una instantánea; `gfxinfo` incluye artefactos de GPU virtual.
- **Legal:** revisión de trade dress/licencias y SBOM de producto pendientes (NV-11).

## 9. Clean-room, licencias y procedencia

- **Código y assets propios.** El código de la app Compose, sus iconos (`Canvas` propio), textos y scripts son originales de esta sesión; la demo NSH parte de la plantilla oficial Apache-2.0 (`nsh init --template rust`), con su `LICENSE-APACHE` y la UI propia adaptada en `src/lib.rs`. No se empaquetan fuentes ni imágenes de diseño propias; las dependencias AndroidX aportan sus recursos estándar (p. ej. PNG de notificaciones, Apache-2.0), que no se inventarían uno a uno. **No** se copiaron ni incorporaron código, smali, layouts, recursos, textos, traducciones, iconos, fuentes, animaciones, datos, capturas ni logos de TiviMate ni de Patina. No se leyeron informes internos ni análisis de costes.
- **Referencia consultada.** TiviMate 6.0.0: capturas y recursos autorizados en `local/reference/tivimate/`, observación en `emulator-5554` y notas propias. Sus capturas están sólo en `local/wave2-ui/reference/shots/` (ignorado); **ninguna captura de TiviMate se versiona en `docs/`**. Los datos de canales/programas son sintéticos y propios.
- **Dependencias del prototipo Compose (fijadas; sólo spike, no producto):**

| Componente | Versión | Licencia | Uso |
|---|---|---|---|
| Gradle wrapper | 8.9 | Apache-2.0 | Build; no va en el APK |
| Android Gradle Plugin | 8.7.3 | Apache-2.0 | Build; no va en el APK |
| Kotlin (stdlib, plugin, coroutines) | 2.0.21 (+ transitivas) | Apache-2.0 | Lenguaje/runtime |
| Jetpack Compose BOM (UI, Foundation, Runtime, Animation) | 2024.12.01 (UI/Foundation 1.7.6) | Apache-2.0 | UI |
| `androidx.tv:tv-material` | 1.0.1 | Apache-2.0 | Tema Compose for TV |
| `androidx.activity:activity-compose` | 1.9.3 | Apache-2.0 | Activity + Compose |
| AndroidX Lifecycle (transitiva) | 2.8.3 | Apache-2.0 | Ciclo de vida |
| Roboto | del sistema Android (no empaquetada) | OFL-1.1 en el proyecto (ADR-0004); no se distribuye en el APK | Tipografía del sistema |

  Las versiones resueltas y el árbol de dependencias están en `local/wave2-ui/evidence/deps.log` (regenerable con `./gradlew :app:dependencies --configuration debugRuntimeClasspath`); el resumen legible y las licencias, en `spikes/ui-shell/compose/README.md`. No se incorporaron Phosphor, Noto ni Material Symbols en este spike (iconos propios de Canvas). Las dependencias AndroidX incluyen recursos estándar (p. ej. 52 PNG de notificaciones/llamadas, Apache-2.0) dentro del APK; no son assets de diseño ni de TiviMate.

- **NSH (sólo demo, no producto):** Native Shell `v0.11.0` (`nsh-cli`, `nsh-core`, `nsh-base`, `nsh-platform-android`), **Apache-2.0** (Copyright 2026 Longbridge); `LICENSE-APACHE` se conserva en `spikes/ui-shell/nsh/`. El `Cargo.lock` de la demo fija 389 paquetes (388 de registro); **no** se hizo auditoría de licencias transitivas ni SBOM — pendiente si se reevaluara. La demo parte de la plantilla oficial (`nsh init --template rust`) y su código UI es propio; no usa código de TiviMate/Patina.
- **SBOM e inventario de producto.** Las dependencias anteriores son del spike y no entran en el APK de producto ni en `tools/sbom`; en la ola 2 no se tocó `docs/compliance/**` y la integración de la ola 2 reconcilia allí el inventario y los avisos de los spikes ([inventario](../compliance/dependency-inventory.md), [avisos](../compliance/third-party-notices.md)). Sigue sin haber SBOM de producto ni assets de TiviMate. Al crear `apps/android-tv` en Fase 1 habrá que fijar versiones, actualizar inventario/SBOM/avisos y añadir los textos completos de licencias.
- **Privacidad:** sin red, cuentas, telemetría, credenciales ni datos reales; `allowBackup=false`; datos sintéticos `Canal Demo…`/`Programa de ejemplo…`; las URLs sintéticas `.invalid` sólo existen en la lista de prueba de TiviMate, no en el prototipo.

## 10. Fuentes consultadas (2026-12-25)

- **TiviRust:** [visual-spec.md](../visual-spec.md), [decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md), [ADR-0002](../adr/0002-ui-shell-spike.md), [ADR-0004](../adr/0004-visual-parity-and-open-assets.md), [ADR-0005](../adr/0005-tivimate-as-primary-reference.md), [tivimate-reference.md](../tivimate-reference.md), [clean-room.md](../clean-room.md), [reference-audit.md](../design/reference-audit.md), [wireframes.md](../design/wireframes.md), [guide-scale.md](guide-scale.md).
- **TiviMate 6.0.0 (referencia autorizada):** `local/reference/tivimate/` (APK, 119 recursos XML, `strings.tsv`, smali, capturas 1920×1080 y 2340×1080); observación en `emulator-5554` (notas en `local/wave2-ui/reference/notes.md`). Referencia vigente fijada por el proyecto; no se fijó otra versión.
- **NSH (Native Shell):** <https://github.com/longbridge/nsh> · <https://github.com/longbridge/nsh/releases/tag/v0.11.0> · <https://nsh.dev/docs> (Android, Rust, accesibilidad, instalación) · issue [#2103](https://github.com/longbridge/nsh/issues/2103) y [#2361](https://github.com/longbridge/nsh/issues/2361) · crates <https://crates.io/crates/nsh-platform-android>, <https://crates.io/crates/nsh-cli> · tag `02c8f4fbae450c705340178e1ce34e49a44961c8` · crates.io API y GitHub API (consultas y horas UTC en `local/wave2-ui/nsh/report.md` y `evidence/http-log.tsv`).
- **Android / Compose:** documentación de Jetpack Compose for TV (`androidx.tv:tv-material`), `dumpsys gfxinfo`, `Choreographer`, `am start -W`, `adb shell input keyevent`, packaging Leanback/`LEANBACK_LAUNCHER`. Versiones verificadas en Maven/Google y en el árbol de dependencias del build.
- **Búsqueda web:** `web_search` falló (HTTP 402); Bing/DDG/Brave se usaron sólo como indicio y **no** se citan como evidencia. La evidencia son las fuentes primarias anteriores.
- **Fecha/hora:** sesión 2026-12-25 (Europe/Madrid); las marcas de la evidencia están en UTC. `local/wave2-ui/**` se conserva como trazabilidad local y no se versiona.

## 11. Handoff y deuda

- **Estado:** spike completado con evidencia real de emulador; **no** cierra la validación en TV real ni la aceptación de paridad. ADR-0002 queda **Aceptada para Fase 1 con validación en TV real pendiente**; NSH evaluado y no seleccionado.
- **Decisión para el owner/revisor:** confirmar la recomendación Compose for TV y el plan de validación en TV real (equipos, quién, cuándo). La aceptación plena y el cierre de Fase 0 (AG-010) quedan fuera de esta sesión.
- **Tareas derivadas sugeridas (no creadas en esta sesión):**
  1. Esqueleto `apps/android-tv` con Compose for TV + host Kotlin fino + fachada Rust/FFI (Fase 1).
  2. Validación en TV real (bloqueante): ≥1–2 TVs, mando físico, 3.000/50.000, D-pad/Back/Menú/long-press, foco/memoria, overscan, legibilidad, TalkBack, 60 fps/memoria, 1 h.
  3. Perfilado y rendimiento en gama media: release, baseline profile, medir con Media3; resolver el jank de emulador si se reproduce.
  4. Preview en vivo (VIS-02) con Media3 y medición de scroll/energía; decidir estático vs vivo.
  5. Pulido de paridad: resaltado de fila enfocada en guía, wrap de Ajustes (opcional), comportamiento de Back con IME visible, teclado TV.
  6. Accesibilidad: TalkBack, escala de texto, RTL/pseudo-localización, contraste percibido.
  7. Actualizar `docs/development.md` con comandos oficiales y `docs/compliance/**`/SBOM al incorporar dependencias de producto.
  8. Fijar versión/commit de la referencia TiviMate y de Roboto/Phosphor al implementar; revisión legal (NV-11).
- **Riesgos abiertos:** jank en emulador software; rendimiento en TV/gama media desconocido; comparación TiviMate limitada por el AVD de teléfono; preview en vivo sin medir; NSH revisitable si cambia su soporte TV.
- **Archivos de evidencia:** `local/wave2-ui/reference/notes.md`, `local/wave2-ui/nsh/report.md`, `local/wave2-ui/evidence/*` y las capturas en `local/wave2-ui/evidence/screenshots/`. Los textos sugeridos para `docs/agents/status.md` y `CHANGELOG.md` se dejan en el PR (no se editan aquí).
