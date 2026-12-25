# Spike AG-003 — variante JNI manual (app Android mínima + Rust real)

- **Estado:** spike ejecutado y verificado en `emulator-5558`; cambios sin commitear (los integra el Lead).
- **Fecha de ejecución:** 2026-12-25.
- **Rama de trabajo:** `spike/wave2-ffi-packaging`.
- **Ámbito versionable:** `spikes/ffi/jni/**`. La evidencia, los artefactos y el keystore de desarrollo viven bajo `local/wave2-ffi/` y están ignorados por Git.
- **Comparación:** es la variante **JNI manual** del contrato compartido de la ola 2. La variante UniFFI se construye en paralelo en `spikes/ffi/uniffi/`; aquí no se ejecuta ni se mide. La comparación cuantitativa entre ambas es material del Lead/ADR-0007.

## 1. Objetivo y resultado

Construir una app Android mínima (Kotlin, `Activity` + `TextView`, sin AndroidX) que llame a una
función Rust real a través de **JNI escrito a mano**, usando el parser `tivirust-m3u` del
workspace por path, y medir lo que cuesta esa frontera: líneas y `unsafe`, manejo de tipos,
strings UTF-8, errores tipados, toolchain, build reproducible, tamaño del APK y mantenimiento.

Resultado observado:

- El crate `tivirust-jni-spike` (`cdylib`) compila con Rust 1.98.1 y NDK 27.1.12297006 para
  `arm64-v8a` y `armeabi-v7a`; `cargo test` (6 tests) y `cargo clippy -- -D warnings` pasan.
- Dos builds limpios consecutivos producen `.so`, APK sin firmar y APK firmado **idénticos byte a
  byte** (SHA-256 iguales; `cmp` exit 0). El APK firmado mide **1.414.662 bytes**.
- La app se instala y arranca en `emulator-5558` (Android 15 / API 35, `arm64-v8a`), muestra en
  pantalla los dos resúmenes de éxito y el error mapeado del fixture inválido, y no deja ninguna
  entrada en el buffer de crash para el paquete.
- La frontera escrita a mano para **una función, dos records, una lista, un `Option` y un error**
  ocupa ~172 líneas (128 en Rust + 44 en Kotlin; ~105 líneas de código sin comentarios ni blancos),
  con **1 atributo `unsafe`** (`#[unsafe(no_mangle)]`), **0 bloques `unsafe`** y **15 llamadas a la
  API JNI** en el lado Rust. No hay generador de bindings ni runtime FFI adicional.
- El APK está dominado por la Kotlin stdlib, que el plugin de Kotlin añade aunque la app no use
  AndroidX: `classes.dex` mide 2.052.240 bytes sin comprimir y, según `apkanalyzer`, contiene
  10.368 métodos, de ellos 10.307 en `kotlin.*` (99,4 %) y solo 38 métodos / 8 clases propias de
  `dev.tivirust.spike.jni`. Los `.so` aportan 448.064 B (arm64) y 312.384 B (armv7),
  almacenados sin comprimir.

## 2. Contrato real expuesto por JNI

La app invoca `NativeBridge.summarizePlaylist(m3u: String): PlaylistSummary` con el texto leído
de un asset. El símbolo exportado es
`Java_dev_tivirust_spike_jni_NativeBridge_summarizePlaylist`; como `NativeBridge` es un
`object` de Kotlin, el método JVM es de instancia y el segundo parámetro nativo es `this`
(`JObject`), no un `jclass`.

| Rust (`tivirust-jni-spike`) | JNI | Kotlin (`dev.tivirust.spike.jni`) |
|---|---|---|
| `PlaylistSummary { channel_count: u32, group_count: u32, first_channel: String, first_group: Option<String>, names: Vec<String> }` | `new_object` de `PlaylistSummary` con `(IILjava/lang/String;Ljava/lang/String;Ljava/util/List;)V`; `Option::None` → `JObject::null()`; `Vec<String>` → `java.util.ArrayList` | `data class PlaylistSummary(val channelCount: Int, val groupCount: Int, val firstChannel: String, val firstGroup: String?, val names: List<String>)` |
| `SummaryError { line: u32, kind: String }` | `new_object` de `SummaryException` con `(ILjava/lang/String;)V` + `env.throw(...)` | `class SummaryException(val line: Int, val kind: String) : Exception("line $line: $kind")` |
| `summarize_playlist(&str) -> Result<PlaylistSummary, SummaryError>` | `get_string` (MUTF-8 → UTF-8), parseo real, construcción del objeto o excepción | `external fun summarizePlaylist(m3u: String): PlaylistSummary` |

Semántica (acordada en la conversación de coordinación con `uniffi-builder`; el README de la
variante UniFFI es la fuente para su implementación):

- `channel_count`: número de canales devueltos por `tivirust_m3u::parse`.
- `group_count`: número de grupos **no vacíos distintos** (campo `group-title`, o `#EXTGRP` si el
  parser lo aplica), en el orden en que aparecen.
- `first_channel`: nombre del **primer** canal.
- `first_group`: grupo del **primer** canal; `None`/`null` si no tiene.
- `names`: nombres de todos los canales en orden de entrada.
- `SummaryError.line`: línea 1-based de `M3uError::line()`.
- `SummaryError.kind`: código estable de la variante de `M3uErrorKind`, producido por un `match`
  exhaustivo en `kind_code`: `MissingHeader`, `ExtInfWithoutUrl`, `UrlWithoutExtInf`,
  `MalformedExtInf`, `EmptyName`, `EmptyPlaylist`, `InvalidChannel`. Coincide con
  `format!("{:?}", kind)` para las variantes unitarias; el payload de `InvalidChannel` se
  descarta a propósito. Para el fixture inválido se obtiene `line = 2`,
  `kind = "ExtInfWithoutUrl"`.
- Un error de parseo se convierte en `SummaryException` con campos tipados; la app la captura y
  muestra `line`, `kind` y `message`.

Diferencias y decisiones concretas del mapeo:

- Rust usa `u32` para los contajes; el JNI y Kotlin usan `jint`/`Int` con signo. La conversión es
  `jint::try_from(u32).unwrap_or(jint::MAX)` (satura a `Int.MAX_VALUE`; no hay `unwrap()` ni
  pánico). No se probaron listas con más de `Int.MAX_VALUE` canales.
- `kind` es un código de variante, no el `Display` inglés del parser. El `message` de la
  excepción usa el formato `"line N: K"` (p. ej. `line 2: ExtInfWithoutUrl`); el `Display` real
  del parser (`line 2: missing stream URL after #EXTINF`) no se transporta.
- `PlaylistSummary` y `SummaryException` son clases Kotlin escritas a mano; sus nombres JVM y
  descriptores están duplicados como constantes en Rust. No hay comprobación en tiempo de
  compilación entre ambos lados; un cambio de firma solo se detecta al ejecutar.

### Fixtures sintéticos

Los tres ficheros son sintéticos, usan `.invalid` y son a la vez assets de la app y entradas de
los tests Rust (`include_str!`), de modo que ambos lados prueban exactamente el mismo texto.

| Fichero | Contenido | Resultado esperado |
|---|---|---|
| [`fixtures/playlist_ok.m3u`](fixtures/playlist_ok.m3u) | 4 canales, 2 grupos; `tvg-id`; nombre y grupo no ASCII; un canal sin grupo | `channel_count=4`, `group_count=2`, `first_channel="Canal Ñandú — 24/7"`, `first_group=Some("Ñandú Noticias")`, `names=["Canal Ñandú — 24/7", "Cine de Prueba", "Noticias Test", "Canal Sin Grupo"]` |
| [`fixtures/playlist_ungrouped.m3u`](fixtures/playlist_ungrouped.m3u) | primer canal sin grupo y con emoji fuera del BMP (`🚀`, U+1F680); segundo canal con grupo | `channel_count=2`, `group_count=1`, `first_channel="Canal 🚀 Sin Grupo"`, `first_group=None`, `names=["Canal 🚀 Sin Grupo", "Cine de Prueba"]` |
| [`fixtures/playlist_bad.m3u`](fixtures/playlist_bad.m3u) | `#EXTM3U` y `#EXTINF` sin URL en la línea 2 | `SummaryError { line: 2, kind: "ExtInfWithoutUrl" }` |

El segundo fixture de éxito se añadió para ejercitar `Option::None` en `first_group` y caracteres
suplementarios (pares sustitutos en la JVM) de extremo a extremo; el fixture principal mantiene
el primer canal con grupo para ejercitar `Some` y nombres/grupos no ASCII.

## 3. Estructura

```text
spikes/ffi/jni/
├── README.md
├── .gitignore
├── build.sh                                  # build limpio, strip, Gradle, firma, hashes y resumen
├── fixtures/
│   ├── playlist_ok.m3u
│   ├── playlist_ungrouped.m3u
│   └── playlist_bad.m3u
├── rust/
│   ├── Cargo.toml                            # workspace propio ([workspace] vacío), cdylib
│   ├── Cargo.lock
│   └── src/lib.rs                            # lógica de resumen + glue JNI + tests
└── android/
    ├── settings.gradle.kts
    ├── build.gradle.kts
    ├── gradle.properties
    └── app/
        ├── build.gradle.kts
        └── src/main/
            ├── AndroidManifest.xml
            ├── res/values/strings.xml
            └── kotlin/dev/tivirust/spike/jni/
                ├── MainActivity.kt
                └── NativeBridge.kt
```

- [`rust/Cargo.toml`](rust/Cargo.toml): crate independiente `tivirust-jni-spike` (`crate-type =
  ["cdylib"]`, `lib` name `tivirust_jni_spike`), `[workspace]` vacío para no tocar el workspace
  raíz, `jni = "=0.21.1"` y `tivirust-m3u = { path = "../../../../crates/tivirust-m3u" }`.
  `Cargo.lock` está versionado. No se modificó `Cargo.toml`/`Cargo.lock` raíz.
- [`rust/src/lib.rs`](rust/src/lib.rs): `PlaylistSummary`, `SummaryError`, la lógica
  `summarize_playlist` (tests unitarios incluidos) y el pegamento JNI. `#![deny(unsafe_code)]` con
  una única excepción localizada en el atributo de exportación.
- [`android/app/build.gradle.kts`](android/app/build.gradle.kts): AGP 8.7.3 + Kotlin 2.1.20,
  `applicationId`/`namespace` `dev.tivirust.spike.jni`, `compileSdk`/`targetSdk` 35, `minSdk` 24,
  `ndkVersion` 27.1.12297006, `abiFilters` arm64-v8a + armeabi-v7a, `jniLibs.srcDir("../../rust/target/jniLibs")`,
  `assets.srcDir("../../fixtures")`, `buildConfig = false`, sin AndroidX. El build de release se
  genera **sin** `signingConfig` y se firma fuera con `apksigner`; el build de debug usaría la
  configuración de desarrollo (no se construyó debug).
- [`android/app/src/main/kotlin/dev/tivirust/spike/jni/NativeBridge.kt`](android/app/src/main/kotlin/dev/tivirust/spike/jni/NativeBridge.kt):
  `object NativeBridge` con el método `external`, `PlaylistSummary` y `SummaryException`.
- [`android/app/src/main/kotlin/dev/tivirust/spike/jni/MainActivity.kt`](android/app/src/main/kotlin/dev/tivirust/spike/jni/MainActivity.kt):
  UI programática (sin layout XML): `ScrollView` + `TextView` monoespaciado, etiquetada «JNI» y
  «datos sintéticos». Lee los assets, llama a `NativeBridge`, muestra resultados y errores y
  registra el informe con el tag `TiviRustJniSpike`.
- [`build.sh`](build.sh): única entrada de build. Sin wrapper de Gradle versionado (se usa
  `$GRADLE_DIST`, ya instalado en `local/`); no hay binarios, `.so`, APK, keystore ni contraseñas
  en Git. Salidas en `spikes/ffi/jni/dist/` (ignorado): `dist/app-release.apk` (copia de la última
  ejecución), `dist/runs/<label>/app-release.apk`, `app-release-unsigned.apk`, `summary.txt`,
  `apksigner-verify.txt`, `zipalign-check.txt`.
- [`fixtures/`](fixtures/playlist_ok.m3u): el `.gitignore` raíz ignora `*.m3u` en todo el repo
  (salvo `crates/**/fixtures`); [`spikes/ffi/jni/.gitignore`](.gitignore) re-incluye
  explícitamente `fixtures/*.m3u` y añade `target/`, `build/`, `.gradle/`, `.kotlin/`, `dist/`,
  `*.so`, `*.apk`, `*.jks`, etc.

## 4. Versiones y entorno

| Componente | Versión usada | Notas |
|---|---|---|
| Rust | 1.98.1 (`rustc 1.98.1 (48a229cea 2026-09-01)`, `cargo 1.98.1 (797e8a9bc 2026-08-05)`) | edition 2024, `rust-version = "1.98"`; targets `aarch64-linux-android` y `armv7-linux-androideabi` desde el rustup de `local/` |
| Android NDK | 27.1.12297006 | linker `aarch64-linux-android24-clang` y `armv7a-linux-androideabi24-clang` (API 24), `llvm-strip`; prebuilt `darwin-x86_64` sobre host macOS arm64 |
| JDK | OpenJDK 21.0.9 LTS (Oracle) | `JAVA_HOME` de `local/wave2-ffi/env.sh` |
| Gradle | 8.9 | `$GRADLE_DIST` (distribución local ya desempaquetada); sin `gradlew` versionado |
| Android Gradle Plugin | 8.7.3 | `android/build.gradle.kts` |
| Kotlin | 2.1.20 | plugin `org.jetbrains.kotlin.android`; `kotlin-stdlib:2.1.20` acaba en el APK |
| Android SDK | `compileSdk = 35`, `targetSdk = 35`, `minSdk = 24` | platform `android-35`; build-tools 36.0.0 para `apksigner`/`zipalign`; `apkanalyzer` de cmdline-tools |
| App | `dev.tivirust.spike.jni`, `versionCode = 1`, `versionName = "0.1.0-spike"` | label `TiviRust Spike JNI`, `allowBackup=false`, `extractNativeLibs=false`, sin permisos, sin AndroidX |
| `jni` (Rust) | `=0.21.1` | `Cargo.lock` versionado; Cargo ofrecía 0.22.5, se fija 0.21.1 |
| Firma de desarrollo | PKCS12 RSA 3072, alias `tivirust-dev`, SHA256withRSA | keystore y contraseñas solo en `local/wave2-ffi/dev-signing/` vía variables de entorno; nunca en Git; certificado SHA-256 `c74b554d946060653fc6aa2e28d126ad608e3467599c01587737e3d7a4168b5a` |
| Emulador | `emulator-5558`: Android 15 (API 35), `arm64-v8a`, `sdk_gphone64_arm64`, AVD `TiviRust_TV_35_C` | 1920×1080, 320 dpi; kernel `6.6.30-android15-8-...-4k`, página de 4096 B; imagen de teléfono con perfil TV, **no es una TV real** |

`android/gradle.properties` fija `android.useAndroidX=false` y
`kotlin.compiler.execution.strategy=in-process`. El segundo ajuste fue necesario en este sandbox:
el daemon de Kotlin intentaba escribir en el directorio de datos del usuario
(`~/Library/Application Support/kotlin/daemon/...`), el sandbox lo denegaba y la compilación caía
a un *fallback* in-process con una traza larga; forzarlo in-process evita el ruido y mantiene el
resultado byte a byte. `lintVitalRelease` imprime un aviso inofensivo porque `~/.android` no es
escribible; el build termina con éxito y sin errores de lint.

## 5. Comandos exactos

Desde la raíz del worktree:

```bash
source local/wave2-ffi/env.sh
source local/wave2-ffi/dev-signing/env.sh

# Dos builds limpios, cronometrados y con resumen en dist/runs/<label>/summary.txt
./spikes/ffi/jni/build.sh run1
./spikes/ffi/jni/build.sh run2
```

`build.sh` (si no se ha hecho *source* del entorno, intenta cargar
`local/wave2-ffi/env.sh` y `local/wave2-ffi/dev-signing/env.sh`; si faltan variables, falla con
mensaje claro). Hace, en este orden: borra `rust/target`, `android/build`, `android/app/build`,
`android/.gradle` y `dist/runs/<label>`; compila con `cargo build --release --locked` por target
con el linker del NDK (y `-C link-arg=-Wl,-z,max-page-size=16384` en arm64); copia a
`rust/target/jniLibs/<abi>/` y aplica `llvm-strip --strip-unneeded`; ejecuta
`"$GRADLE_DIST/bin/gradle" -p spikes/ffi/jni/android :app:assembleRelease --no-daemon --no-build-cache --console=plain`;
firma el APK unsigned con `apksigner` de build-tools 36.0.0 (`--v1-signing-enabled false
--v2-signing-enabled true --v3-signing-enabled false --v4-signing-enabled false`, contraseñas
pasadas con `env:VARIABLE`); verifica con `apksigner verify` y `zipalign -c -P 16 4`; y escribe
`summary.txt` con versiones, tiempos, tamaños y SHA-256. No imprime secretos.

Tests y lint Rust del crate:

```bash
cargo test --manifest-path spikes/ffi/jni/rust/Cargo.toml
cargo clippy --manifest-path spikes/ffi/jni/rust/Cargo.toml --all-targets -- -D warnings
```

Resultado: `6 passed; 0 failed` y `clippy` sin avisos (`-D warnings`).

Emulador (secuencia usada, serializada con `local/wave2-ffi/emu-lock.sh`):

```bash
local/wave2-ffi/emu-lock.sh bash -c '
source local/wave2-ffi/env.sh
EV=local/wave2-ffi/evidence/jni
adb -s emulator-5558 wait-for-device
adb -s emulator-5558 shell input keyevent KEYCODE_WAKEUP || true
adb -s emulator-5558 shell wm dismiss-keyguard || true
adb -s emulator-5558 install -r spikes/ffi/jni/dist/app-release.apk | tee "$EV/install.txt"
adb -s emulator-5558 shell am force-stop dev.tivirust.spike.jni
adb -s emulator-5558 shell am start -W -n dev.tivirust.spike.jni/.MainActivity | tee "$EV/am-start.txt"
sleep 3
adb -s emulator-5558 shell pidof dev.tivirust.spike.jni | tr -d "\r" > "$EV/pid.txt"
adb -s emulator-5558 shell uiautomator dump /sdcard/window.xml
adb -s emulator-5558 exec-out cat /sdcard/window.xml > "$EV/ui-dump.xml"
adb -s emulator-5558 exec-out screencap -p > "$EV/screenshot.png"
adb -s emulator-5558 logcat -d -v threadtime --pid="$(cat "$EV/pid.txt")" > "$EV/logcat-process.txt"
adb -s emulator-5558 logcat -d -v threadtime \
  | grep -E "TiviRustJniSpike|dev\.tivirust\.spike\.jni|AndroidRuntime" > "$EV/logcat-filtered.txt" || true
adb -s emulator-5558 logcat -d -b crash -v threadtime \
  | grep -i "dev.tivirust.spike.jni" > "$EV/crash-our-package.txt" || true
adb -s emulator-5558 shell dumpsys activity activities \
  | grep -E "mResumedActivity|topResumedActivity" | head -3 > "$EV/resumed-activity.txt" || true
adb -s emulator-5558 shell pidof dev.tivirust.spike.jni | tr -d "\r" > "$EV/pid-after.txt"
'
```

Comprobación de crash: `crash-our-package.txt` quedó vacío (0 bytes) y el PID 5528 seguía vivo
tras la captura (`pid.txt` = `pid-after.txt` = `5528`).

## 6. Resultados reales de build

### 6.1 Tiempos

Medidos con `time.monotonic()` dentro de `build.sh`, en la misma máquina, en ejecuciones
consecutivas (2026-12-25, UTC 08:55–08:58). «Limpio» = se borran `rust/target` y los directorios
de build del proyecto Gradle; **no** se borran las cachés de dependencias (`CARGO_HOME`,
`GRADLE_USER_HOME`), que son compartidas y quedaron calientes tras el warm-up.

| Ejecución | Rust arm64 (cargo) | Rust armv7 (cargo) | Etapa Rust total | Gradle `assembleRelease` | Firma `apksigner` | Total script |
|---|---:|---:|---:|---:|---:|---:|
| warm-up (cachés frías; ver nota) | 16,73 s | 13,13 s | 30,09 s | 54,43 s | 0,42 s | 86,45 s |
| **run1** (limpio) | 4,63 s | 4,13 s | 8,87 s | 12,09 s | 0,21 s | **21,92 s** |
| **run2** (limpio) | 4,66 s | 4,24 s | 9,02 s | 13,60 s | 0,28 s | **23,68 s** |

- `finished_utc`: run1 `2026-12-25T08:58:08Z`, run2 `2026-12-25T08:58:36Z`.
- La etapa Rust incluye compilar ambos targets, copiar, `llvm-strip`, `sha256` y la
  sobrecarga de los helpers; por eso supera ligeramente la suma de los dos `cargo`.
- **warm-up**: primera compilación con `CARGO_HOME`/`GRADLE_USER_HOME` vacías; descargó crates,
  AGP, Kotlin y dependencias. Se hizo antes de añadir el flag de alineado 16 KB y de forzar
  Kotlin in-process, así que sus artefactos no son los finales y no entra en la comparación de
  hashes; solo indica el coste de arranque en frío. Evidencia: `local/wave2-ffi/evidence/jni/build-warmup.log`.
- `assembleRelease` incluye `compileReleaseKotlin`, `lintVitalRelease`, DEX, empaquetado y
  alineado. El tiempo varía con la carga de la máquina; no es una medida de rendimiento de la
  app.

### 6.2 Tamaños, SHA-256 y reproducibilidad

| Artefacto | Bytes | SHA-256 | run1 vs run2 |
|---|---:|---|---|
| `.so` arm64-v8a, sin strip | 650.488 | — | — |
| `.so` arm64-v8a, `llvm-strip --strip-unneeded` | 448.064 | `afd4720d726bb1fcbfb3905f6ce3065d897e8211cd46ea47b80cde1c9bc48547` | idéntico |
| `.so` armeabi-v7a, sin strip | 456.220 | — | — |
| `.so` armeabi-v7a, `llvm-strip --strip-unneeded` | 312.384 | `f759d8b919566ce693df252c542506d2ece39dbb532f9680b0623490020a0bd7` | idéntico |
| APK release **sin firmar** | 1.409.266 | `890fb81a8c7596fe66fe1aa3229b7aa0b426adc3cd859ef245232604318eb751` | idéntico |
| **APK release firmado** (`dist/app-release.apk`) | **1.414.662** | **`dadfc9ccbcea1c3328c6826c9a42ee5259c7cb1758eea66968e532f982288c3c`** | **idéntico** |

- `cmp` sobre ambos APK (firmado y sin firmar) y sobre los `.so` de run1/run2: exit 0. La firma
  externa añade 5.396 bytes al APK sin firmar.
- **Por ABI:** el APK es único con las dos ABIs. Los `.so` van almacenados sin comprimir
  (`Stored`): `lib/arm64-v8a/libtivirust_jni_spike.so` = 448.064 B (31,7 % del APK) en el offset
  622.592; `lib/armeabi-v7a/libtivirust_jni_spike.so` = 312.384 B (22,1 %) en el offset
  1.081.344. No se construyeron *splits* por ABI; una estimación aritmética del APK con una sola
  ABI sería 1.102.278 B (solo arm64) y 966.598 B (solo armv7), pero no está medida y el bloque de
  firma podría cambiar unas decenas de bytes, así que no se usa como resultado.
- **Contenido del APK** (`unzip -lv`, 19 ficheros): `classes.dex` 2.052.240 B sin comprimir /
  618.812 B deflactado; dos `.so`; tres assets (593 B sin comprimir); 8 `kotlin/*.kotlin_builtins`;
  `kotlin-tooling-metadata.json`; `AndroidManifest.xml`; `resources.arsc`; dos ficheros en
  `META-INF/` de AGP. Total sin comprimir 2.848.710 B; *payload* comprimido 1.392.472 B.
- **DEX** (`apkanalyzer dex packages --defined-only`): 10.368 métodos, 12.376 campos y 936.144 B
  de código/atributos contabilizados por la herramienta; `kotlin.*` aporta 10.307 métodos (99,4 %)
  y 920.862 B; `dev.tivirust.spike.jni` aporta 38 métodos, 41 campos y 4.456 B en 8 clases
  definidas (`MainActivity`, `NativeBridge`, `PlaylistSummary`, `SummaryException` y sus clases
  sintéticas/`R`); el resto son anotaciones de `org.intellij.lang.annotations` (18 métodos) y
  `org.jetbrains.annotations` (5). No hay R8/minify (`isMinifyEnabled = false`). La app apenas
  usa Kotlin, pero el plugin lo enlaza igual; es el principal coste de tamaño de esta variante
  frente a una app Java o con R8.
- **Firma** (`apksigner verify`): v2 = true, v1/v3/v3.1/v4 = false, 1 firmante; certificado
  `CN=TiviRust Dev Signing (NOT FOR RELEASE), OU=Development, O=TiviRust, C=ES`, RSA 3072,
  SHA-256 `c74b554d946060653fc6aa2e28d126ad608e3467599c01587737e3d7a4168b5a` (coincide con el
  certificado de desarrollo documentado). Es material de desarrollo, no de release.
- **Alineado y carga nativa**: `zipalign -c -P 16 4` termina OK; `android:extractNativeLibs="false"`
  y el logcat muestra `nativeloader: Load .../base.apk!/lib/arm64-v8a/libtivirust_jni_spike.so
  ...: ok`. El `.so` arm64 tiene los `LOAD` con `p_align = 0x4000` (16 KB) gracias a
  `-C link-arg=-Wl,-z,max-page-size=16384`; sin ese flag el enlazador de NDK 27 deja `0x1000`
  (4 KB). El `.so` armv7 mantiene `0x1000`.

**Por qué sale reproducible.** AGP normaliza las marcas de tiempo ZIP a `1981-01-01 01:01:02`
(comprobado con `zipinfo -v` en las 19 entradas) y produce el APK sin firmar de forma determinista.
El release se deja sin `signingConfig` y se firma después con `apksigner` 36.0.0 usando solo v2
y RSA PKCS#1 v1.5 (determinista). La evidencia del Lead en
`local/wave2-ffi/evidence/packaging/agp-signing-nondeterminism.txt` muestra que la firma v2
integrada de AGP usa RSA-PSS aleatoria: dos builds limpios con el mismo contenido difieren en 338
bytes dentro del bloque de firma. Por eso aquí se externaliza la firma. El
`META-INF/version-control-info.textproto` de este build dice `NO_SUPPORTED_VCS_FOUND` (worktree sin
commit); con commits, AGP podría inyectar metadatos VCS y el hash cambiar entre commits, no entre
builds del mismo commit (no verificado).

## 7. Evidencia de emulador

- **Ruta local de la evidencia:** `local/wave2-ffi/evidence/jni/` (ignorada por Git; todo el
  contenido es sintético y no lleva secretos).
- **Dispositivo:** `emulator-5558`, Android 15 (API 35), `arm64-v8a`,
  `sdk_gphone64_arm64`, AVD `TiviRust_TV_35_C`, 1920×1080, 320 dpi, kernel 4k con página de
  4096 B. Es un emulador, no una TV real ni Android TV.
- **Build instalado:** APK firmado `dadfc9cc...`, `versionCode=1`, `versionName=0.1.0-spike`,
  `primaryCpuAbi=arm64-v8a`.
- **Instalación/arranque:** `adb install -r` → `Performing Streamed Install / Success`;
  `am start -W` → `Status: ok`, `LaunchState: COLD`, `Activity:
  dev.tivirust.spike.jni/.MainActivity`, `TotalTime: 135`, `WaitTime: 137`; `pid=5528` antes y
  después; `topResumedActivity=... dev.tivirust.spike.jni/.MainActivity`.
- **Crash:** `crash-our-package.txt` vacío (ninguna entrada del paquete en `logcat -b crash`);
  PID vivo tras la captura.

Texto observado en `ui-dump.xml` (nodo `TextView`, paquete `dev.tivirust.spike.jni`; idéntico a
lo que muestra `screenshot.png`):

```text
TiviRust · Spike JNI manual (AG-003)
Datos sintéticos (.invalid) · parser Rust real tivirust-m3u vía JNI

[OK] Éxito · playlist_ok.m3u
  channel_count = 4
  group_count = 2
  first_channel = "Canal Ñandú — 24/7"
  first_group = "Ñandú Noticias"
  names = ["Canal Ñandú — 24/7", "Cine de Prueba", "Noticias Test", "Canal Sin Grupo"]

[OK] Éxito · playlist_ungrouped.m3u
  channel_count = 2
  group_count = 1
  first_channel = "Canal 🚀 Sin Grupo"
  first_group = null (Option::None)
  names = ["Canal 🚀 Sin Grupo", "Cine de Prueba"]

[ERROR] Fixture inválido · playlist_bad.m3u
  SummaryException capturada en Kotlin
  line = 2
  kind = "ExtInfWithoutUrl"
  message = "line 2: ExtInfWithoutUrl"

Fin del informe. Llamada JNI real; sin red, sin datos reales.
```

Logcat del proceso (`logcat-process.txt`), líneas propias relevantes:

```text
I TiviRustJniSpike: OK playlist_ok.m3u: channelCount=4 groupCount=2 firstChannel=Canal Ñandú — 24/7 firstGroup=Ñandú Noticias
I TiviRustJniSpike: OK playlist_ungrouped.m3u: channelCount=2 groupCount=1 firstChannel=Canal 🚀 Sin Grupo firstGroup=null
W TiviRustJniSpike: Mapped error for playlist_bad.m3u: line=2 kind=ExtInfWithoutUrl
```

La captura `screenshot.png` (1920×1080, 115.052 B, SHA-256
`7f44a15eb7d6a176fce5b29e9aebbd7db6b0d99a982b56017034446bcd829198`) muestra el informe completo
en pantalla, con `Ñ`, `—` y el emoji `🚀` renderizados correctamente. Ficheros de evidencia:
`screenshot.png`, `ui-dump.xml`, `logcat-process.txt`, `logcat-filtered.txt`,
`crash-our-package.txt`, `device-info.txt`, `install.txt`, `am-start.txt`, `pid.txt`,
`pid-after.txt`, `resumed-activity.txt`, `apk-info.txt`, `apk-info-extra.txt`,
`apk-zip-listing.txt`, `apksigner-verify.txt`, `zipalign-check.txt`, `summary-run1.txt`,
`summary-run2.txt`, `hashes.txt`, `build-run1.log`, `build-run2.log`, `build-warmup.log`,
`cargo-tree-arm64.txt`, `gradle-dependencies.txt`.

## 8. Lectura: ergonomía, tipos, errores, strings, toolchain y mantenimiento

### 8.1 Superficie escrita a mano

Métricas del código versionable (sin README), con `wc -l` y líneas sin blancos ni comentarios:

| Pieza | Líneas totales | Líneas de código | Qué es |
|---|---:|---:|---|
| `rust/src/lib.rs` (producción, sin tests) | 266 | 159 | 81 líneas de docs/constantes/estructuras + 57 (44 de código) de resumen/mapeo + 128 (90 de código) de glue JNI y `catch_unwind` |
| `rust/src/lib.rs` (tests) | 91 | — | 6 tests unitarios |
| `NativeBridge.kt` | 44 | 15 | declaración `external` + 2 tipos espejo + `SummaryException` |
| `MainActivity.kt` | 106 | 90 | UI, lectura de assets y presentación (no es frontera FFI) |
| `build.sh` | 234 | 217 | orquestación de build, strip, firma, hashes y resumen |
| Gradle + manifiesto + recurso + `.gitignore` + fixtures + Cargo.toml | 196 | — | configuración |

La **frontera manual** para 1 función, 2 records, 1 lista, 1 `Option` y 1 error son ~172 líneas
(128 Rust + 44 Kotlin; ~105 de código). En el Rust de producción hay **15 llamadas a la API JNI**
(3 `find_class`, 3 `new_object`, 4 `new_string`, 1 `get_string`, 1 `call_method`, 1
`delete_local_ref`, 1 `throw`, 1 `throw_new`), además de 4 descriptores JVM escritos a mano
(`(IILjava/lang/String;Ljava/lang/String;Ljava/util/List;)V`, `(ILjava/lang/String;)V`, `()V`,
`(Ljava/lang/Object;)Z`), 2 nombres de clase de la app, 2 de clases del JDK y 1 de excepción de
pánico.

`unsafe`: **1 atributo**, `#[unsafe(no_mangle)]` (obligatorio en Rust 2024 para exportar el
símbolo con el nombre que JNI exige), con `#![deny(unsafe_code)]` en el crate y un
`#[allow(unsafe_code)]` localizado en la función exportada; **0 bloques `unsafe`**. La API del
crate `jni` 0.21.1 es segura; el único riesgo real es declarar mal el símbolo o los
descriptores. No hay `unwrap()` ni `expect()` en producción; solo `unwrap_or(...)` en
conversiones `u32`/`usize` → `jint`/`u32` con saturación. Los tests usan `expect`/`panic!`; el
`catch_unwind` se prueba con un test unitario de `guard_panics`, no con un pánico forzado en
dispositivo.

### 8.2 Tipos y `Option`

- **Record:** `PlaylistSummary` son 5 campos. El JNI usa `new_object` con un constructor
  posicional y un descriptor escrito a mano; Kotlin replica el `data class` a mano. Cambiar un
  campo, su orden o su tipo obliga a tocar Rust (constante + `JValue` + descriptor), Kotlin y
  documentación. No hay error en tiempo de compilación si se desincronizan: el fallo aparece como
  `NoSuchMethodError`/`ExceptionInInitializerError` en ejecución.
- **Enteros:** `u32` de Rust → `jint`/`Int` con signo, con saturación a `Int.MAX_VALUE`; es una
  decisión explícita para no usar `unwrap`, pero un contaje > 2^31-1 se recorta en silencio (no
  probado; irrelevante para listas realistas).
- **`Option<String>`:** `Some` → `JString`/`JObject`; `None` → `JObject::null()`; Kotlin lo ve
  como `String?` `null`. Probado en ejecución en ambos sentidos: `first_group="Ñandú Noticias"`
  (`Some`) y `first_group = null (Option::None)` (`None`).
- **Lista:** `Vec<String>` → `ArrayList<String>` creado con `new_object("java/util/ArrayList",
  "()V")` y un `add(Object)` por elemento (`call_method` busca el método por nombre cada vez; no
  se cachea `JMethodID`). Tras cada `add` se libera la referencia local del elemento con
  `delete_local_ref`, para que una lista larga no agote la tabla de referencias locales. Las
  referencias fijas (clase, lista, strings de campos) las libera la JVM al volver de la función
  nativa. No se usan referencias globales ni cachés de clases.
- **Records anidados:** no hay ninguno en el contrato; añadir uno exige repetir `find_class` +
  `new_object` + descriptor por cada tipo y pasar los objetos como `JValue::Object`. No hay
  mapeo automático de structs, `HashMap`, sellados, etc.
- **Errores como datos:** `SummaryError` no cruza como record; se convierte en una excepción
  Kotlin con dos campos. El enum `M3uErrorKind` se traduce con un `match` exhaustivo a códigos
  estables; añadir una variante en `tivirust-m3u` rompe la compilación de `kind_code` (bien),
  pero el payload de `InvalidChannel` se pierde a propósito.

### 8.3 Errores y excepciones

- Error de parseo → `SummaryException(line, kind)` construida con `new_object` y lanzada con
  `env.throw(...)`; el llamante Kotlin la captura tipada y muestra `line=2`,
  `kind="ExtInfWithoutUrl"`. Verificado en el emulador.
- `jni::errors::Error` se propaga con `?`; si una llamada JNI falla con una excepción Java
  pendiente, la función devuelve `null` y la JVM lanza esa excepción. No se inyectaron fallos
  (clase inexistente, OOM, etc.), así que ese camino no está probado de extremo a extremo.
- `FindClass("dev/tivirust/spike/jni/...")` funciona porque la llamada nativa parte del hilo
  principal de la app y usa su *class loader*. Desde un hilo nativo creado por Rust habría que
  adjuntarlo (`attach_current_thread`), cachear referencias globales a las clases y cuidar el
  *class loader*; nada de eso está implementado ni probado.
- Pánico: `catch_unwind(AssertUnwindSafe(...))` envuelve todo el despacho; si ocurre, se lanza
  `RuntimeException("native panic caught in summarizePlaylist")`. El mecanismo está cubierto por
  un test unitario de `guard_panics`; no se provocó un pánico real en el emulador.
- El código de producción no usa `unwrap()`/`expect()`; el parser `tivirust-m3u` no hace pánicos
  ante entrada inválida (su contrato) y devuelve `M3uError`.
- Coste de ergonomía: cada excepción nueva o cambio de campos de error obliga a duplicar clase
  Kotlin + constructor JNI + descriptor + función de lanzado. No hay un tipo `Result` sellado
  generado; se usa el mecanismo de excepciones de la JVM.

### 8.4 Strings UTF-8 / MUTF-8

- JNI transporta strings en *modified UTF-8* (CESU-8). El crate `jni` 0.21.1 hace la conversión:
  `env.get_string(&JString)` → `JavaStr` → `String` Rust (UTF-8), y `env.new_string(&str)` →
  `JString`. No se usan `GetStringUTFChars`/`NewStringUTF` ni `CString` a mano; el crate arrastra
  `cesu8` y `combine` para ello.
- Probado de extremo a extremo con `Canal Ñandú — 24/7` (`Ñ` U+00D1, `—` U+2014), grupo
  `Ñandú Noticias` y `Canal 🚀 Sin Grupo` (`🚀` U+1F680, fuera del BMP: en la JVM es un par
  sustituto y en MUTF-8 son dos secuencias de 3 bytes). El resumen, el `TextView`, el dump de
  UI, el logcat y la captura muestran los caracteres correctos.
- No se probaron surrogates sueltos inválidos en la `String` de Java, ni cadenas enormes, ni
  otros alfabetos; `String` de Rust siempre es UTF-8 válido, así que la ida es seguro.
- El `TextView` usa `Typeface.MONOSPACE`; el emoji se renderiza con la fuente de emoji del
  sistema (visible en la captura).

### 8.5 Toolchain y build

- **Dos sistemas de build.** Cargo compila el `cdylib` por ABI y Gradle empaqueta el APK; no hay
  `cargo-ndk` ni plugin Gradle de Rust. `build.sh` (234 líneas) hace de puente: detecta host y
  toolchain del NDK, exporta `CARGO_TARGET_<TRIPLE>_LINKER`, compila con `--locked`, copia a
  `rust/target/jniLibs/<abi>/`, hace `llvm-strip`, ejecuta Gradle y firma. Ventaja: transparente
  y con pocas piezas; inconveniente: es build propio que mantener, Gradle no sabe que hay
  fuentes Rust (no hay incremental ni *up-to-date*; hay que ejecutar `build.sh` o limpiar), y la
  versión del NDK/linker está fijada en el script y en `ndkVersion`.
- **API level de enlace:** los `.so` enlazan con los clang `*-android24-clang` (minSdk 24).
  `jni` y `tivirust-m3u` son Rust puro; no hay C/C++ que compilar.
- **Alineado de página:** NDK 27 no alinea a 16 KB por defecto; se añadió
  `-C link-arg=-Wl,-z,max-page-size=16384` para arm64 y se verificó `p_align=0x4000` en los
  `LOAD`; `zipalign -c -P 16 4` OK. El emulador usa páginas de 4 KB, así que la carga en un
  dispositivo de 16 KB no está verificada.
- **Kotlin daemon:** en este sandbox el daemon intenta escribir en el directorio de datos del
  usuario y falla; se fuerza `kotlin.compiler.execution.strategy=in-process`. Con el daemon por
  defecto el build también terminaba, pero con una traza de error y un *fallback*; in-process es
  más limpio y determinista. El aviso de métricas de lint (`~/.android` no escribible) es
  inocuo.
- **Firma:** release sin `signingConfig` en Gradle; `apksigner` 36.0.0 externo con v2-only y la
  clave de desarrollo de `local/`. Debug usaría la misma clave de desarrollo para no crear
  `~/.android/debug.keystore` (no construido). Cualquier build de release real necesitará otro
  keystore y política de firma.
- **Versiones:** Rust, NDK, AGP, Kotlin, Gradle y JDK están fijados arriba. No se usó wrapper de
  Gradle para no versionar un JAR binario; se depende de `$GRADLE_DIST` del entorno local.

### 8.6 Mantenimiento: qué cuesta cada cambio

- **Función nueva:** escribir en Rust la función `extern "system"` con el nombre de símbolo
  (`Java_<paquete>_<clase>_<método>`), extraer parámetros, despachar, construir la respuesta y
  manejar errores; declarar el `external fun` en Kotlin. Nada se genera solo.
- **Tipo/record nuevo:** `data class` Kotlin + constante con nombre de clase + descriptor del
  constructor + orden de `JValue` + conversiones campo a campo. Si el tipo se anida o aparece
  en listas, repetir por cada nivel.
- **Campo o tipo cambiado:** tocar ambos lados y el descriptor; un despiste no lo detecta el
  compilador.
- **Variante de error nueva:** añadir el brazo al `match` de `kind_code` (el compilador avisa);
  si cambia la forma del error, nueva clase Kotlin, nuevo descriptor y nueva función de lanzado.
- **Listas grandes:** la implementación actual hace `find_method`/`call_method` por elemento y
  libera la referencia local de cada uno; para volúmenes grandes convendría cachear
  `JMethodID` (con `call_method_unchecked`) o construir un array. No se midió rendimiento.
- **Hilos, callbacks y async:** no hay soporte. Un callback Rust→Kotlin exigiría referencias
  globales a objetos Java, `JavaVM::attach_current_thread` y comprobar excepciones pendientes
  tras cada llamada, y probablemente `AttachCurrentThread`/`DetachCurrentThread`; un flujo
  async o `Flow` multiplicaría el código manual. El spike solo cubre una llamada síncrona de
  grano grueso desde el hilo principal, que es el patrón que ADR-0001 recomienda.
- **Pruebas:** la lógica de resumen tiene 6 tests Rust rápidos; el pegamento JNI solo se prueba
  ejecutando la app en un emulador/dispositivo (no hay JUnit, instrumentation ni tests de
  contrato entre ambos lados). Cada cambio de firma exige rebuild + instalación + captura.
- **Valoración cualitativa para el ADR:** JNI manual da control total y un coste de dependencias
  muy bajo (sin runtime FFI en el APK; solo `jni` y transitivas estáticas en el `.so`), y para
  una fachada pequeña y estable es perfectamente mantenible. A medida que crece la superficie
  (decenas de funciones, records anidados, enums con datos, callbacks, hilos, async), el coste
  por símbolo y el riesgo de desincronización de firmas crecen linealmente y recaen en quien
  mantiene el proyecto. UniFFI u otro generador intercambia ese trabajo manual por generación
  de bindings y una dependencia/runtime adicionales; la comparación cuantitativa y la decisión
  corresponden al Lead/ADR-0007 con la variante UniFFI delante.

## 9. Dependencias y licencias

No se añadió ninguna dependencia al workspace raíz. Dependencias **nuevas** de este spike:

- Rust directas: `jni = "=0.21.1"` (MIT/Apache-2.0) y `tivirust-m3u` por path
  (GPL-3.0-or-later, ya existente; arrastra `tivirust-core`, GPL-3.0-or-later).
- Kotlin/Gradle: `org.jetbrains.kotlin:kotlin-stdlib:2.1.20` (Apache-2.0), añadida
  automáticamente por el plugin de Kotlin, y su transitiva `org.jetbrains:annotations:13.0`
  (Apache-2.0). No hay AndroidX. Plugins de build: AGP 8.7.3 (Apache-2.0) y Kotlin Gradle plugin
  2.1.20 (Apache-2.0), fuera del APK.

Árbol Rust resuelto para `aarch64-linux-android` (el crate propio + 20 dependencias: 18 de
tercera parte/workspace normales y 2 build-dependencies de host). `Cargo.lock` lista 33 paquetes
porque incluye 12 dependencias solo-Windows que no se compilan en Android. Licencias según
`cargo metadata`:

| Crate | Versión | Licencia | Papel |
|---|---|---|---|
| `jni` | 0.21.1 | MIT/Apache-2.0 | API JNI segura |
| `jni-sys` / `jni-sys-macros` | 0.4.1 / 0.4.1 | MIT OR Apache-2.0 | bindings y macros de tipos JNI |
| `jni-sys` | 0.3.1 | MIT OR Apache-2.0 | shim que usa `jni` |
| `cesu8` | 1.1.0 | Apache-2.0/MIT | conversión MUTF-8 ↔ UTF-8 |
| `combine` | 4.6.10 | MIT | parser de bytes para `cesu8` |
| `bytes` | 1.12.2 | MIT | dependencia de `combine` |
| `memchr` | 2.8.4 | Unlicense OR MIT | dependencia de `combine` |
| `cfg-if` | 1.0.5 | MIT OR Apache-2.0 | dependencia de `jni` |
| `log` | 0.4.35 | MIT OR Apache-2.0 | dependencia de `jni` (no se usa logger) |
| `thiserror` / `thiserror-impl` | 1.0.69 / 1.0.69 | MIT OR Apache-2.0 | errores de `jni` |
| `walkdir` / `same-file` | 2.5.1 / 1.0.6 | Unlicense/MIT | build-dependency de `jni` (se compila para el host, no va al `.so`) |
| `syn`, `quote`, `proc-macro2`, `unicode-ident` | 2.0.119, 1.0.47, 1.0.107, 1.0.27 | MIT OR Apache-2.0; `unicode-ident` además Unicode-3.0 | macros proc de `jni-sys-macros`/`thiserror` (host, no van al `.so`) |
| `tivirust-jni-spike`, `tivirust-m3u`, `tivirust-core` | 0.1.0 | GPL-3.0-or-later | código propio |

No aparecen `once_cell`, `android_logger` ni `jni` 0.22.x. Todas las licencias de terceros son
permisivas y compatibles con GPL-3.0-or-later; no hay GPL-2.0-only ni componentes propietarios.
El crate `jni` arrastra un árbol de build no trivial para lo poco que hace el spike (macros,
`syn`, `walkdir`, etc.), aunque todo es de build/estático y no añade JARs al APK. La auditoría
SBOM del APK (incluidos avisos de terceros) corresponde a la tarea de packaging; aquí solo se
documentan las dependencias observadas.

## 10. No verificado

- **TV real, Android TV, D-pad, Leanback, Android < 15 y otros dispositivos:** solo se probó un
  emulador Android 15 (API 35) `arm64-v8a` con imagen de teléfono y perfil TV. No se probó
  ninguna TV ni caja real; la UI no es de TV (no hay navegación D-pad ni tema Leanback).
- **`armeabi-v7a` en ejecución:** compila, se marca, se empaqueta y pasa las comprobaciones ELF
  y `zipalign`, pero el emulador es solo arm64 y no se ejecutó. No se probó en dispositivo de
  32 bits.
- **Dispositivo con páginas de 16 KB:** el `.so` arm64 tiene `p_align=0x4000` y el ZIP está
  alineado a 16 KB, pero el emulador usa páginas de 4 KB (4096 B) y la carga real en un kernel
  de 16 KB no está verificada.
- **Otras ABIs (`x86_64`, etc.), Android 24–34, instalación fuera de `adb install -r`, firma v1
  o v3/v4, Play/App Bundle:** no probado. La firma v2-only se verificó con `apksigner` y en API
  35; en API 24–34 no se instaló.
- **Rendimiento de la llamada JNI:** no se midió latencia ni coste por llamada; los únicos
  tiempos son de build. No se probaron listas largas ni contajes > `Int.MAX_VALUE`.
- **Pánico/JNI fault injection:** `catch_unwind` y la conversión a `RuntimeException` están
  cubiertos por un test unitario del guard; no se forzó un pánico en el dispositivo ni se
  inyectaron fallos JNI (clase ausente, OOM, excepción pendiente).
- **Strings límite:** no se probaron surrogates sueltos inválidos, cadenas enormes ni todos los
  alfabetos; sí `Ñ`, `—`, acentos y un emoji fuera del BMP.
- **Hilos, callbacks, async, concurrencia:** no implementados ni probados; una llamada desde
  hilo de fondo o un callback Rust→Kotlin requerirían trabajo adicional (ver §8.6).
- **Reproducibilidad cruzada:** los hashes idénticos son de dos builds limpios en la misma
  máquina, mismo path y mismas versiones de toolchain. No se probó otra máquina, otro path,
  otro `GRADLE_USER_HOME`, otro `apksigner`/build-tools ni con cambios VCS commiteados.
- **Firma integrada de AGP:** el release se firma fuera; no se midió aquí el AGP-signing (la
  evidencia del Lead sí lo hace). El build de debug con `signingConfig` de desarrollo no se
  construyó.
- **R8/minify, `assembleBundle`, splits por ABI:** no usados; el APK incluye la Kotlin stdlib
  completa (10.307 clases) y no se generaron APKs por ABI ni un SBOM de avisos legales.
- **Variante UniFFI:** no ejecutada ni medida aquí; cualquier comparación de números debe
  tomarse de su README y de la evidencia del Lead.
