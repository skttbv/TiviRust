# Spike AG-003 — variante UniFFI (app Android mínima + Rust real)

- **Estado:** spike ejecutado y verificado en `emulator-5558`; cambios sin commitear (los integra el Lead).
- **Rama / worktree:** `spike/wave2-ffi-packaging` (worktree `wave2-ffi`).
- **Ámbito versionable:** `spikes/ffi/uniffi/**`. La evidencia, los artefactos y el keystore de desarrollo viven bajo `local/wave2-ffi/` y están ignorados por Git.
- **Fecha:** 2026-12-25.
- **Comparación:** variante **UniFFI** del contrato compartido de la ola 2. La variante **JNI manual** está en [`spikes/ffi/jni/README.md`](../jni/README.md); la decisión final corresponde a [ADR-0007](../../../docs/adr/0007-ffi-boundary.md) y a [docs/spikes/ffi-boundary.md](../../../docs/spikes/ffi-boundary.md). Aquí no se ejecuta ni se mide JNI: sus cifras se citan de su README, marcadas como tales.
- **Referencia TiviMate / clean-room:** no aplica. Es una tarea de infraestructura FFI; no se consultó la app ni se usó material de TiviMate. Todo dato es sintético (`.invalid` / `.test`) y de expresión propia.

## 1. Objetivo y resultado

Aplicación Android mínima (Kotlin, `android.app.Activity` + `TextView`, sin AndroidX) que llama a
una función Rust real a través de **UniFFI 0.33.0** y de los **bindings Kotlin generados**. El
parser es el `tivirust-m3u` real del workspace, por path (`../../../crates/tivirust-m3u`), no un
parser de mentira. La app muestra al arrancar los resultados de parsear fixtures sintéticos y el
error tipado de un fixture inválido.

**Resultado:** funciona de extremo a extremo y es reproducible byte a byte en dos builds limpios.

- **Emulador:** instalado y arrancado en `emulator-5558` (Android 15 / API 35, `arm64-v8a`,
  `sdk_gphone64_arm64`); `am start -W` → `Status: ok`, `LaunchState: COLD`, `TotalTime: 129`;
  PID 6211 vivo a los 4 y 6 s; `logcat -b crash` vacío (0 bytes); sin warnings/errores de la app
  en `logcat` (solo avisos genéricos de HWUI/debugger del emulador).
- **Pantalla observada:** `channel_count = 4`, `group_count = 2`,
  `first_channel = "Canal Ñandú — 24/7"`, `first_group = "Ñandú Noticias"`; segundo fixture con
  `first_channel = "Canal 🚀 Sin Grupo"` y `first_group = null`; error
  `SummaryException.InvalidPlaylist`, `line = 2`, `kind = ExtInfWithoutUrl`. Captura:
  `local/wave2-ffi/evidence/uniffi/screenshot.png`; dump: `local/wave2-ffi/evidence/uniffi/ui-dump.xml`.
- **APK (build-1 = build-2):**
  - `arm64-v8a`: **1332848 bytes**, SHA-256 `f30056b48736e73502c86a54835d72e947b6188e573560ae922e1fe9d281d012` (sin firmar: 1327680 bytes, `0cf136bfbdec224c27492af60941b75f424848f546af62a67f78acb6894fd6a7`).
  - `armeabi-v7a`: **1169012 bytes**, SHA-256 `9c089840acc4a1d2b17c4996659162add8894d76bcd7c3580067e7379fcce463` (sin firmar: 1163036 bytes, `a857424d2fd4a570935f2224a117589dd6ee2986af635a69677528a63b7d48d3`).
- **Bindings generados:** 1 fichero Kotlin, **1290 líneas / 50727 bytes**, SHA-256 `22f69e1d9c94741403efb4e67c0d715bd58cfae57f00f1ea7c89cd7f9cadd324`;
  regenerado en cada build limpio desde el cdylib arm64 (no versionado).
- **Build limpio:** 67.92 s (build-1) y 67.84 s (build-2), con `rust/target` y los
  directorios Gradle del proyecto borrados; las cachés de dependencias compartidas (`CARGO_HOME`,
  `GRADLE_USER_HOME`) quedan calientes. El desglose está en §6.1.
- **Coste principal de UniFFI:** el runtime **JNA** añade `libjnidispatch.so` por ABI
  (165.992 / 116.344 bytes en el APK) y ~1.029 métodos al DEX; el tree Rust pasa de 33 paquetes
  en el `Cargo.lock` de JNI a **91** aquí (50 terceros en el grafo target + 30 solo host de
  `uniffi-bindgen` + 8 solo-lock + 3 locales); y el build limpio suma ~36 s de compilación del
  CLI `uniffi-bindgen` desde cero. A cambio, **no se escribe ni una línea de glue FFI**: la
  frontera Rust escrita a mano son 142 líneas de producción (79 sin blancos ni comentarios) y el
  binding Kotlin entero (1.290 líneas) es generado.
- **Licencias nuevas:** 9 crates `uniffi*` + `uniffi_bindgen` en **MPL-2.0**; **JNA 5.17.0** en
  `LGPL-2.1-or-later OR Apache-2.0`; `kotlin-stdlib` 2.1.20 y `annotations` 13.0 en Apache-2.0.
  Sin coroutines. Compatibilidad evaluada como **evaluación de ingeniería, no asesoría legal**;
  pendiente de confirmación owner/legal antes de release (GOV-04; detalle en §9).

## 2. Estructura

```text
spikes/ffi/uniffi/
├── README.md                 este informe
├── .gitignore                target/, build/, .gradle/, .kotlin/, dist/, *.so, *.apk
├── build.sh                  build limpio: Rust x2 → bindgen → Gradle → apksigner → hashes
├── repro.sh                  dos builds limpios + comparación byte a byte
├── fixtures/
│   ├── success.m3u            4 canales, 2 grupos, Ñandú, —, un canal sin grupo (compartido con JNI)
│   ├── success_option_none.m3u  2 canales, 1 grupo, 🚀 (fuera del BMP), first_group=None
│   └── error.m3u              #EXTINF sin URL → line=2, kind=ExtInfWithoutUrl
├── rust/                     crate independiente con [workspace] vacío (no toca el workspace raíz)
│   ├── Cargo.toml            crate-type = ["cdylib", "lib"]; uniffi = "=0.33.0"; feature uniffi-bindgen
│   ├── Cargo.lock            versionado (91 paquetes; sha256 28fe11c275f86615b9d9d703a402a63ae2e020628d3a97fa86a0672b6effff80)
│   ├── uniffi.toml           package Kotlin, records inmutables, java_8_compatible, android
│   └── src/
│       ├── lib.rs            contrato UniFFI + 6 tests unitarios
│       └── bin/uniffi-bindgen.rs  `uniffi::uniffi_bindgen_main()` (solo feature uniffi-bindgen)
└── android/
    ├── settings.gradle.kts, build.gradle.kts, gradle.properties, local.properties.example
    └── app/
        ├── build.gradle.kts  AGP 8.7.3, Kotlin 2.1.20, splits por ABI, JNA 5.17.0@aar, sourceSets
        └── src/main/
            ├── AndroidManifest.xml
            ├── res/values/{strings,styles}.xml
            └── java/dev/tivirust/spike/uniffi/MainActivity.kt   Activity + TextView (154 líneas)
```

Rutas generadas (todas ignoradas por Git y recreadas por `build.sh`):

- `spikes/ffi/uniffi/rust/target/{aarch64-linux-android,armv7-linux-androideabi}/release/libtivirust_uniffi_spike.so`
- `spikes/ffi/uniffi/rust/target/jniLibs/<abi>/libtivirust_uniffi_spike.so` (lo lee Gradle vía `jniLibs.srcDir`)
- `spikes/ffi/uniffi/android/app/build/generated/uniffi/main/kotlin/dev/tivirust/spike/uniffi/bindings/tivirust_uniffi_spike.kt`
- `local/wave2-ffi/artifacts/uniffi/build-{1,2}/` (APKs, bindings de muestra, `build-meta.txt`, `SHA256SUMS`, logs)
- `local/wave2-ffi/evidence/uniffi/` (evidencia saneada del emulador y de las herramientas)

Los fixtures viven una sola vez en `fixtures/`; Android los lee como assets vía
`sourceSets["main"].assets.srcDir("../../fixtures")` y Rust los incluye con `include_str!` en los
tests, de modo que ambos lados usan exactamente el mismo texto.

## 3. Contrato real expuesto por UniFFI

El contrato es el mismo que la variante JNI (acordado con `jni-builder` el 2026-12-25):

```rust
#[uniffi::export]
pub fn summarize_playlist(m3u: String) -> Result<PlaylistSummary, SummaryError>;

#[derive(uniffi::Record)]
pub struct PlaylistSummary {
    pub channel_count: u32,
    pub group_count: u32,
    pub first_channel: String,
    pub first_group: Option<String>,
    pub names: Vec<String>,
}

#[derive(uniffi::Error)]
pub enum SummaryError {
    InvalidPlaylist { line: u32, kind: String },
}
```

Semántica (idéntica a JNI):

- `first_channel`: nombre del **primer** canal; `first_group`: `group-title` del **primer** canal
  (`None` si no tiene); `group_count`: nº de grupos no vacíos **distintos** de toda la lista;
  `channel_count`: nº de canales; `names`: nombres en orden de entrada.
- `slice`/lista vacía no puede ocurrir en éxito: `tivirust-m3u` devuelve `EmptyPlaylist`; el
  wrapper devuelve error tipado en vez de hacer `panic!` (sin `unwrap()`/`expect()` en producción).
- `kind` es un código estable e independiente del idioma: el nombre exacto de la variante
  `M3uErrorKind` (`MissingHeader`, `ExtInfWithoutUrl`, `UrlWithoutExtInf`, `MalformedExtInf`,
  `EmptyName`, `EmptyPlaylist`; `InvalidChannel` se reduce a `"InvalidChannel"`, sin payload).
  `line` es la línea 1-based que reporta el parser. El mapeo vive en un `match` exhaustivo en
  [`rust/src/lib.rs`](rust/src/lib.rs): si `tivirust-m3u` añade una variante, el compilador avisa.
- `SummaryError` implementa `Debug`, `Clone`, `PartialEq`, `Eq`, `Display` (`line N: KIND`),
  `std::error::Error` y `From<M3uError>`.

Lo que genera UniFFI en Kotlin (paquete `dev.tivirust.spike.uniffi.bindings`):

```kotlin
data class PlaylistSummary(
    val channelCount: UInt,
    val groupCount: UInt,
    val firstChannel: String,
    val firstGroup: String?,
    val names: List<String>,
)

sealed class SummaryException : kotlin.Exception() {
    class InvalidPlaylist(val line: UInt, val kind: String) : SummaryException()
}

@Throws(SummaryException::class)
fun summarizePlaylist(m3u: String): PlaylistSummary
```

- `u32` → `UInt` (sin saturación ni pérdida; Kotlin ≥1.5 estable), `Option<String>` → `String?`,
  `Vec<String>` → `List<String>`, record → `data class` inmutable (`generate_immutable_records = true`),
  error → jerarquía `sealed class` + `@Throws`. Los rustdoc se copian como KDoc al binding.
- El mensaje Kotlin del error es `line=2, kind=ExtInfWithoutUrl`; los campos tipados son
  `line: UInt` y `kind: String`.
- El binding verifica al inicializarse la versión de contrato y un **checksum de API** generado
  por bindgen (en este contrato: `36064`); un desajuste binding/.so lanza
  `RuntimeException("UniFFI API checksum mismatch: ...")` en tiempo de ejecución, no de compilación.
- Los nombres Rust `snake_case` se traducen a `camelCase` Kotlin; `SummaryError` se renombra a
  `SummaryException` (convención de UniFFI).

### Fixtures y tests

| Fixture | Intención | Resultado esperado (y observado) |
|---|---|---|
| [`fixtures/success.m3u`](fixtures/success.m3u) | 4 canales, 2 grupos, `tvg-id`, no ASCII (`Ñandú`, `—`), un canal sin grupo; idéntico al principal de JNI | `channel_count=4`, `group_count=2`, `first_channel="Canal Ñandú — 24/7"`, `first_group=Some("Ñandú Noticias")`, `names=["Canal Ñandú — 24/7", "Cine de Prueba", "Noticias Test", "Canal Sin Grupo"]` |
| [`fixtures/success_option_none.m3u`](fixtures/success_option_none.m3u) | Primera canal sin grupo + carácter suplementario `🚀` (U+1F680) | `channel_count=2`, `group_count=1`, `first_channel="Canal 🚀 Sin Grupo"`, `first_group=None`, `names=["Canal 🚀 Sin Grupo", "Cine de Prueba"]` |
| [`fixtures/error.m3u`](fixtures/error.m3u) | `#EXTM3U` + `#EXTINF:-1,Sin URL` sin URL | `SummaryException.InvalidPlaylist(line=2, kind="ExtInfWithoutUrl")` |

`cd spikes/ffi/uniffi/rust && cargo test --locked` → **6 tests, 0 fallos** (evidencia:
`local/wave2-ffi/evidence/uniffi/cargo-test.txt`):

- `success_fixture_matches_shared_contract`
- `first_group_is_none_when_first_channel_has_no_group`
- `supplementary_plane_string_survives_round_trip`
- `error_fixture_maps_line_and_stable_kind`
- `other_parser_errors_use_their_variant_names` (MissingHeader, UrlWithoutExtInf, EmptyName, EmptyPlaylist, MalformedExtInf)
- `empty_playlist_never_panics_and_reports_typed_error`

`cargo fmt --check` y `cargo clippy --locked --all-targets` pasan sin avisos (clippy compila también
`uniffi-bindgen`). No hay tests de instrumentación ni JUnit: la verificación en dispositivo es
manual con evidencia (§7).

## 4. Versiones fijadas

| Componente | Versión / valor | Notas |
|---|---|---|
| Rust / Cargo | **1.98.1** (`48a229cea 2026-09-01` / `797e8a9bc 2026-08-05`) | toolchain del worktree (`local/rustup`); crate en edition 2021 |
| Targets Rust | `aarch64-linux-android`, `armv7-linux-androideabi` | link con clang `*-android24-clang` (API 24 = minSdk) |
| **UniFFI / uniffi-bindgen** | **0.33.0** (`=0.33.0`) | última estable en crates.io a 2026-12-25; crates `uniffi*` MPL-2.0 |
| Backend Kotlin | JNA (por defecto en UniFFI 0.33) | **no** se usa el nuevo `uniffi-bindgen-kotlin-jni` experimental de 0.33 |
| **JNA** | **5.17.0** (`net.java.dev.jna:jna:5.17.0@aar`) | última en Maven Central; LGPL-2.1-or-later OR Apache-2.0 |
| Kotlin | **2.1.20** (`org.jetbrains.kotlin.android`) | `jvmTarget=17`; `kotlin-stdlib` 2.1.20 + `annotations` 13.0 |
| Gradle | **8.9** | `$GRADLE_DIST` del entorno local; sin wrapper JAR versionado |
| AGP | **8.7.3** (`com.android.application`) | |
| JDK | **21.0.9** (Oracle, `21.0.9+7-LTS`) | `sourceCompatibility`/`targetCompatibility` = 17 |
| compileSdk / targetSdk / minSdk | **35 / 35 / 24** | |
| NDK | **27.1.12297006** | `ndkVersion` en Gradle + linkers del script |
| build-tools | **36.0.0** (`apksigner`, `zipalign`) | `apkanalyzer` de cmdline-tools |
| Firmware emulador | Android 15 (API 35), `sdk_gphone64_arm64`, 1920×1080, 320 dpi | `emulator-5558`; **no es una TV real** |
| Firma de desarrollo | PKCS12 RSA 3072, alias `tivirust-dev`, SHA256withRSA | cert SHA-256 `c74b554d946060653fc6aa2e28d126ad608e3467599c01587737e3d7a4168b5a`; keystore y contraseñas solo en `local/wave2-ffi/dev-signing/` vía variables de entorno |
| AndroidX / coroutines | **ninguna / ninguna** | `android.useAndroidX=false`; el contrato es síncrono y el binding no importa `kotlinx.coroutines` |

No se instaló nada global: Rust, Gradle, JDK, SDK/NDK y cachés están en `local/` o el SDK ya
instalado; `ANDROID_USER_HOME` apunta a `local/wave2-ffi/android-user-home`. ktlint **no** está
instalado (se pasa `--no-format` a bindgen; ver §8.4).

## 5. Comandos exactos

Desde la raíz del worktree:

```bash
source local/wave2-ffi/env.sh
source local/wave2-ffi/dev-signing/env.sh

# Build limpio único (por defecto → spikes/ffi/uniffi/dist/out, ignorado)
spikes/ffi/uniffi/build.sh

# Dos builds limpios consecutivos + comparación byte a byte
spikes/ffi/uniffi/repro.sh
# → local/wave2-ffi/artifacts/uniffi/{build-1,build-2,repro-summary.txt}

# Tests Rust
(cd spikes/ffi/uniffi/rust && cargo test --locked && cargo fmt --check && cargo clippy --locked --all-targets)

# Emulador (con el lock compartido; evidencia final en local/wave2-ffi/evidence/uniffi/)
local/wave2-ffi/emu-lock.sh bash -c 'source local/wave2-ffi/env.sh
  adb -s emulator-5558 install -r local/wave2-ffi/artifacts/uniffi/build-1/tivirust-uniffi-spike-0.1.0-arm64-v8a-release.apk
  adb -s emulator-5558 shell am force-stop dev.tivirust.spike.uniffi
  adb -s emulator-5558 shell am start -W -n dev.tivirust.spike.uniffi/.MainActivity
  sleep 4
  adb -s emulator-5558 shell uiautomator dump /sdcard/uniffi-window.xml
  adb -s emulator-5558 exec-out cat /sdcard/uniffi-window.xml > local/wave2-ffi/evidence/uniffi/ui-dump.xml
  adb -s emulator-5558 exec-out screencap -p > local/wave2-ffi/evidence/uniffi/screenshot.png
  adb -s emulator-5558 logcat -d --pid=$(adb -s emulator-5558 shell pidof dev.tivirust.spike.uniffi) > local/wave2-ffi/evidence/uniffi/logcat-app.txt
  adb -s emulator-5558 logcat -d -b crash > local/wave2-ffi/evidence/uniffi/crash-buffer.txt'
```

`build.sh` acepta `--out DIR` (solo bajo `spikes/ffi/uniffi/dist/` o
`local/wave2-ffi/artifacts/`; borra ese directorio antes de construir) y `--no-clean`; si no
están exportadas las variables, carga `local/wave2-ffi/env.sh` y
`local/wave2-ffi/dev-signing/env.sh` (nunca imprime secretos). `repro.sh` usa
`ARTIFACTS_DIR` (por defecto `local/wave2-ffi/artifacts/uniffi`) y devuelve exit ≠ 0 si algo
difiere.

Pipeline de `build.sh` (todo con `--locked` y logs en `$OUT/logs/`):

1. **Limpieza** de `rust/target`, `android/app/build`, `android/build`, `android/.gradle` y `$OUT`.
   No se borran las cachés compartidas de Cargo/Gradle.
2. **Rust** para cada ABI:
   `cargo build --locked --manifest-path rust/Cargo.toml --release --lib --target <triple>`;
   copia a `rust/target/jniLibs/<abi>/`. Linkers y `RUSTFLAGS` de 16 KB se exportan como
   `CARGO_TARGET_<TRIPLE>_LINKER` / `CARGO_TARGET_AARCH64_LINUX_ANDROID_RUSTFLAGS`.
3. **Bindings Kotlin** con el binario `uniffi-bindgen` del propio crate (feature
   `uniffi-bindgen = ["uniffi/cli"]`, que no se compila en los targets Android):

   ```bash
   (cd rust && cargo run --quiet --locked --features uniffi-bindgen --bin uniffi-bindgen -- \
     generate target/aarch64-linux-android/release/libtivirust_uniffi_spike.so \
     --language kotlin --out-dir ../android/app/build/generated/uniffi/main/kotlin --no-format)
   ```

   En UniFFI 0.33 la ruta posicional a la librería autodetecta el modo librería; `--library` está
   deprecado. La metadata es independiente de ABI: una generación desde el cdylib arm64 sirve a
   los dos APK.
4. **Gradle:** `cd android && "$GRADLE_DIST/bin/gradle" --no-daemon --console=plain :app:assembleRelease`.
   El release va **sin** `signingConfig` (ver §6.2).
5. **Firma externa** por ABI con `apksigner` 36.0.0:
   `--ks-type PKCS12 --ks-key-alias "$TIVIRUST_DEV_KEY_ALIAS" --ks-pass env:TIVIRUST_DEV_KEYSTORE_PASSWORD --key-pass env:TIVIRUST_DEV_KEY_PASSWORD --min-sdk-version 24 --v1-signing-enabled false --v2-signing-enabled true --v3-signing-enabled false --v4-signing-enabled false`.
   Contraseñas por `env:` (no aparecen en `argv`).
6. **Verificación y métricas:** `apksigner verify --verbose --print-certs`, `zipalign -c -P 16 4`,
   comprobación de que el APK contiene exactamente `lib/<abi>/libtivirust_uniffi_spike.so` y
   `lib/<abi>/libjnidispatch.so` y ninguna otra ABI, `unzip -l`, tamaños, SHA-256, versiones y
   tiempos → `build-meta.txt` + `SHA256SUMS`.

Otras decisiones de build:

- **`strip = "debuginfo"` en Cargo release** (con `lto = true`, `codegen-units = 1`): el strip
  final lo hace AGP al empaquetar. Ver el bloqueo resuelto en §8.4.
- **Splits por ABI** (`splits.abi.include("arm64-v8a", "armeabi-v7a")`, `isUniversalApk=false`) en
  vez de un APK universal; **no** se usa `ndk.abiFilters` a la vez (AGP lo rechaza). Esto también
  filtra las demás ABIs de `libjnidispatch.so`.
- **16 KB:** `CARGO_TARGET_AARCH64_LINUX_ANDROID_RUSTFLAGS="-C link-arg=-Wl,-z,max-page-size=16384"`
  y comprobación con `llvm-readelf` de que el LOAD arm64 queda en `0x4000`; armv7 se queda en
  `0x1000`. JNA 5.17.0 ya trae su `libjnidispatch.so` arm64 a `0x4000`. `zipalign -c -P 16 4` OK.
- **Sin wrapper de Gradle** (no se versiona un JAR binario): se usa `$GRADLE_DIST` de 8.9.
- **Kotlin in-process** (`kotlin.compiler.execution.strategy=in-process`) y `ANDROID_USER_HOME`
  local: el daemon Kotlin intentaba escribir en `~/Library/Application Support/kotlin/daemon` del
  sandbox y caía a *fallback* con traza.

## 6. Resultados reales de build

Builds del 2026-12-25 (UTC): build-1 2026-12-25T09:16:25Z, build-2 2026-12-25T09:17:33Z; `repro-summary.txt`
2026-12-25T09:18:42Z. Cachés de dependencias calientes; salidas de proyecto borradas en cada build.

### 6.1 Tiempos

| Ejecución | Rust arm64 | Rust armv7 | Rust total | `uniffi-bindgen` (incl. compilar CLI host) | Gradle `assembleRelease` | Firma `apksigner` (2 ABI) | Total script |
|---|---:|---:|---:|---:|---:|---:|---:|
| **build-1** (limpio) | 9.44 s | 5.63 s | 15.07 s | 36.07 s | 15.74 s | 0.40 s | **67.92 s** |
| **build-2** (limpio) | 8.53 s | 5.30 s | 13.83 s | 35.83 s | 17.09 s | 0.47 s | **67.84 s** |

- La etapa `uniffi-bindgen` incluye compilar desde cero el binario host `uniffi-bindgen` y sus
  dependencias (`target/debug` se borra con `rust/target`); la generación en sí es una parte
  pequeña. No se ha medido por separado con el CLI ya compilado (sería bastante menor).
- `assembleRelease` incluye `compileReleaseKotlin`, `lintVitalRelease`, DEX, empaquetado y
  alineado; los plugins y dependencias ya están en la caché de Gradle.
- El total incluye limpieza, versiones, hashes y overhead de shell (~0,5 s además de las etapas).
- Son tiempos de build de esta máquina y con su carga; no son un benchmark de la app. La
  variación entre build-1 y build-2 (≈1 s) es ruido de máquina.

### 6.2 Tamaños, SHA-256 y reproducibilidad

| Artefacto | Bytes | SHA-256 | build-1 vs build-2 |
|---|---:|---|---|
| `.so` arm64 (`rust/target/.../release`, antes de AGP, `strip=debuginfo`) | 578392 | `93a9248bcecc328f960b1ae2adf2e1eb8a704363bfbf02fa548788dd41b768e6` | idéntico |
| `.so` armeabi-v7a (ídem) | 412924 | `05b51f3da14c2c1e3b8327c02c687128530e3d897c1d04cd58f615da2cca2647` | idéntico |
| **APK release arm64-v8a firmado** | **1332848** | **`f30056b48736e73502c86a54835d72e947b6188e573560ae922e1fe9d281d012`** | **idéntico** |
| APK arm64-v8a sin firmar | 1327680 | `0cf136bfbdec224c27492af60941b75f424848f546af62a67f78acb6894fd6a7` | idéntico |
| **APK release armeabi-v7a firmado** | **1169012** | **`9c089840acc4a1d2b17c4996659162add8894d76bcd7c3580067e7379fcce463`** | **idéntico** |
| APK armeabi-v7a sin firmar | 1163036 | `a857424d2fd4a570935f2224a117589dd6ee2986af635a69677528a63b7d48d3` | idéntico |
| Bindings Kotlin generados (`tivirust_uniffi_spike.kt`) | 50727 | `22f69e1d9c94741403efb4e67c0d715bd58cfae57f00f1ea7c89cd7f9cadd324` | idéntico |

- **`cmp` exit 0** en los cuatro APK (firmados y sin firmar, por ABI) y en el binding generado:
  **reproducible=yes** en `local/wave2-ffi/artifacts/uniffi/repro-summary.txt`; los
  `SHA256SUMS` de ambos builds son idénticos (copia en `local/wave2-ffi/evidence/uniffi/`).
- La firma externa añade 5168 bytes al APK arm64 sin firmar (1.327.680 → 1.332.848) y
  5976 al armv7 (1.163.036 → 1.169.012).
- **Contenido del APK arm64** (`unzip -l`, 21 entradas; 2.922.595 bytes sin comprimir,
  1.305.953 comprimidos; APK firmado 1.332.848 B): `classes.dex` 2.287.292; `lib/arm64-v8a/libtivirust_uniffi_spike.so`
  398224; `lib/arm64-v8a/libjnidispatch.so` 165992; assets de
  fixtures 587; `AndroidManifest.xml` 2.188; `resources.arsc` 960; `kotlin/**.kotlin_builtins`
  32.063 + `kotlin-tooling-metadata.json` 624; `META-INF/AL2.0` 10.174 y `META-INF/LGPL2.1`
  24.389 (textos de licencia que aporta JNA); `META-INF/com/android/build/gradle/app-metadata.properties`
  56 y `META-INF/version-control-info.textproto` 46. Los `.so` y `resources.arsc` van **stored**
  (sin comprimir); el resto deflactado.
- **APK armv7:** `classes.dex` 2.287.292 (idéntico); Rust `.so` 282728; JNA
  `libjnidispatch.so` 116344; resto igual. El REPL de JNA para las demás ABIs
  (`x86`, `x86_64`, `armeabi`, `mips*`) **no** entra: cada APK contiene exactamente dos `.so` y
  solo su ABI (comprobado en build.sh).
- **AGP strips nativas:** los cdylibs pasan de 578.392 / 412.924 B (con tabla de símbolos) a
  398.224 / 282.728 B dentro del APK. El `libjnidispatch.so` pasa de 176.520 / 126.496 B en el AAR
  a 165.992 / 116.344 B.
- **Firma** (`apksigner verify --verbose --print-certs`): v2 = true; v1/v3/v3.1/v4 = false; 1
  firmante RSA 3072; certificado de desarrollo
  `CN=TiviRust Dev Signing (NOT FOR RELEASE), OU=Development, O=TiviRust, C=ES`, SHA-256
  `c74b554d946060653fc6aa2e28d126ad608e3467599c01587737e3d7a4168b5a`.
- **Manifiesto** (`apkanalyzer manifest print`): `package="dev.tivirust.spike.uniffi"`,
  `minSdk 24`, `targetSdk 35`, `allowBackup="false"`, `usesCleartextTraffic="false"`,
  `extractNativeLibs="false"`, sin `<uses-permission>`, sin `debuggable`, una única
  `MainActivity` exportada con launcher. `applicationId` = namespace =
  `dev.tivirust.spike.uniffi`.
- **Alineado/16 KB:** `zipalign -c -P 16 4` OK en ambos APK; `llvm-readelf -l` (evidencia
  `local/wave2-ffi/evidence/uniffi/elf-load-align.txt`): los 4 `LOAD` del `.so` arm64 propio y los
  de `libjnidispatch.so` tienen `p_align=0x4000`; armv7 queda en `0x1000` (lo normal en 32-bit).
  El emulador usa páginas de 4 KB: la carga en un dispositivo de 16 KB **no** se ha probado.
- **DEX** (`apkanalyzer dex packages`, arm64): **11.782 métodos definidos / 14.045 referenciados /
  1.073.005 B** contabilizados por la herramienta; `kotlin.*` 10.307 métodos / 921.004 B;
  `com.sun.jna.*` 1.029 / 109.716 B; `dev.tivirust.spike.uniffi` 423 / 29.707 B, de los que
  **`...bindings` (generado) son 403 métodos / 26.387 B** y `MainActivity` 20 / 3.320 B;
  `org.intellij.lang.annotations` 18 / 2.112 B y `org.jetbrains.annotations` 5 / 610 B. No hay
  R8/minify: la Kotlin stdlib completa y JNA van enteros al DEX (`classes.dex` = 2.287.292 B).
- **Por qué es reproducible:** AGP normaliza las 21 marcas de tiempo ZIP a
  `1981-01-01 01:01:02` (`zipinfo -v`) y produce el APK sin firmar de forma determinista; el
  release va sin `signingConfig` y se firma fuera con `apksigner` v2-only y RSA PKCS#1 v1.5
  (determinista). La firma v2 integrada de AGP usa RSA-PSS aleatoria y **no** es reproducible
  (evidencia del Lead en `local/wave2-ffi/evidence/packaging/agp-signing-nondeterminism.txt`); por
  eso se externaliza. **Caveat VCS:** `META-INF/version-control-info.textproto` dice
  `generate_error_reason: NO_SUPPORTED_VCS_FOUND` en este worktree (los ficheros del spike aún no
  están commiteados); con el árbol commiteado AGP podría inyectar metadatos VCS y cambiar el hash
  entre commits (no verificado). No se fijó `vcsInfo.include=false`.

### 6.3 Código generado vs escrito a mano

| Pieza | Líneas | Naturaleza |
|---|---:|---|
| `tivirust_uniffi_spike.kt` (bindings UniFFI) | **1.290** (50.727 B) | **generado** por `uniffi-bindgen`: 1.058 líneas de runtime/FFI/converters + 232 de API (`PlaylistSummary`, `SummaryException`, `summarizePlaylist`, converters de record/error/Option/List) |
| `rust/src/lib.rs` producción | 142 (79 sin blancos ni comentarios) | escrito a mano: record, error, mapeo de `M3uErrorKind`, `summarize_playlist`, `uniffi::setup_scaffolding!()`; **0 líneas de glue FFI** |
| `rust/src/lib.rs` tests | 114 | escrito a mano (6 tests) |
| `rust/src/bin/uniffi-bindgen.rs` | 6 | escrito a mano (entrypoint CLI) |
| `MainActivity.kt` | 154 (118 sin blancos ni comentarios) | escrito a mano: UI, assets, presentación, `when` exhaustivo sobre la excepción; no es frontera FFI |
| Gradle + manifiesto + recursos + `uniffi.toml` + `Cargo.toml` + `.gitignore` + fixtures | ~300 | configuración/ datos sintéticos |
| `build.sh` + `repro.sh` | 505 | automatización de build/evidencia |

La frontera UniFFI escrita a mano es **~90 líneas de Rust de producción** (142 con docs) más
`uniffi.toml`; **ningún binding Kotlin a mano**. Para comparar, JNI manual declara en su README
~172 líneas de frontera escrita a mano (128 Rust + 44 Kotlin). El binding generado es ~7× las
líneas de la app que lo usa; es código de máquina para leer solo en caso de fallo.

## 7. Evidencia de emulador

- **Ruta local de la evidencia:** `local/wave2-ffi/evidence/uniffi/` (ignorada por Git; datos
  sintéticos, sin secretos). Ficheros: `screenshot.png`, `ui-dump.xml`, `ui-text.txt`, `install.txt`,
  `launch.txt`, `logcat-app.txt`, `crash-buffer.txt`, `activity-state.txt`, `emulator-info.txt`,
  `apkanalyzer-arm64.txt`, `apkanalyzer-dex-packages.txt`, `unzip-arm64.txt`, `unzip-armv7.txt`,
  `zipinfo-arm64.txt`, `elf-load-align.txt`, `cargo-metadata.json`, `cargo-tree-target.txt`,
  `cargo-tree-host-bindgen.txt`, `gradle-dependencies.txt`, `rust-crates.{md,tsv}`,
  `build-meta-build{1,2}.txt`, `repro-summary.txt`, `hashes.txt`.
- **Dispositivo:** `emulator-5558`, Android 15 (API 35), `arm64-v8a` (`abilist` solo arm64),
  modelo `sdk_gphone64_arm64`, device `emu64a`, 1920×1080, 320 dpi, `boot_completed=1`. Es un
  **emulador con imagen de teléfono y perfil TV**, no una TV real ni Android TV.
- **Build instalado:** APK firmado arm64-v8a de build-1, SHA-256 `f30056b48736e73502c86a54835d72e947b6188e573560ae922e1fe9d281d012`.
- **Instalación/arranque:** `adb install -r` → `Performing Streamed Install / Success`;
  `am start -W -n dev.tivirust.spike.uniffi/.MainActivity` → `Status: ok`, `LaunchState: COLD`,
  `Activity: dev.tivirust.spike.uniffi/.MainActivity`, `TotalTime: 129`, `WaitTime: 135`.
  PID 6211 a los 4 s y a los 6 s; actividad `topResumedActivity` = `dev.tivirust.spike.uniffi/.MainActivity`.
- **Sin crash:** `crash-buffer.txt` = 0 bytes; `logcat-app.txt` (22 líneas, filtrado por PID) no
  tiene errores de la app; solo `E st.spike.uniffi: Not starting debugger...` y avisos `HWUI`/EGL
  genéricos del emulador. `nativeloader` registra la carga de `base.apk!/lib/arm64-v8a/libjnidispatch.so` OK.
- **Timings mostrados por la app (una ejecución, no benchmark):** primera llamada
  `summarizePlaylist(success.m3u)` = **5,25 ms** (incluye inicialización de clases/JNA y
  registro de la librería); segunda llamada caliente = **0,05 ms**; primera llamada del
  segundo fixture = 0,05 ms. Varían entre arranques (en pruebas previas: 4,93–10,76 ms y
  0,04–0,07 ms; 11,88 ms en la verificación independiente del Lead). **No** se midió latencia
  JNI ni se hizo benchmark; el coste por llamada de JNA
  (buffers, conversiones, `Structure`/pointer) no está caracterizado.

Texto observado en pantalla (`ui-text.txt`; también en `screenshot.png` y `ui-dump.xml`):

```text
TiviRust — AG-003 · spike UniFFI · datos sintéticos (.invalid) · sin red · sin AndroidX
Paquete: dev.tivirust.spike.uniffi · sdk_gphone64_arm64 · Android 15 (API 35) · arm64-v8a
Bindings Kotlin generados con UniFFI 0.33.0 · backend JNA · sin coroutines

[1] summarizePlaylist(success.m3u) — Rust real vía UniFFI
    channel_count = 4 (UInt)
    group_count   = 2 (UInt)
    first_channel = "Canal Ñandú — 24/7"
    first_group   = "Ñandú Noticias" (String?)
    names (4)     = ["Canal Ñandú — 24/7", "Cine de Prueba", "Noticias Test", "Canal Sin Grupo"]

    llamada 1 (incluye carga JNA + init): 5,25 ms · llamada 2 (caliente): 0,05 ms

[2] summarizePlaylist(success_option_none.m3u)
    channel_count = 2 (UInt)
    group_count   = 1 (UInt)
    first_channel = "Canal 🚀 Sin Grupo"
    first_group   = null (String?)
    names (2)     = ["Canal 🚀 Sin Grupo", "Cine de Prueba"]

    llamada 1: 0,05 ms · firstGroup = null (sin group-title)

[3] summarizePlaylist(error.m3u) — error tipado capturado (SummaryException)
    SummaryException.InvalidPlaylist: line = 2 (UInt), kind = ExtInfWithoutUrl (String)
    message = line=2, kind=ExtInfWithoutUrl
```

La pantalla cabe entera en 1920×1080 (14 sp monospace, sin scroll) para que la captura muestre a
la vez el éxito con `Some`/`None`, el emoji y el error tipado. La app atrapa `SummaryException`
con un `when` exhaustivo (`is SummaryException.InvalidPlaylist`); si UniFFI añade otra variante al
error, ese `when` deja de compilar hasta tratarla. El resto de fallos del host se muestran en el
`TextView` en vez de tumbar la actividad (defensivo; no ocurrió).

## 8. Lectura: ergonomía, tipos, errores, strings, toolchain y mantenimiento

### 8.1 Frontera tipada: lo que se escribe a mano

- Rust: el contrato son 2 tipos y 1 función anotados con `#[derive(uniffi::Record)]`,
  `#[derive(uniffi::Error)]` y `#[uniffi::export]`; `uniffi::setup_scaffolding!()` una vez. No hay
  `extern "C"`, símbolos `Java_*`, descriptores JVM, `JNIEnv`, referencias locales/globales ni
  `catch_unwind`. `#![forbid(unsafe_code)]`: **0 `unsafe`** en la crate del spike.
- Kotlin: no se escribe `external fun`, ni `data class` espejo, ni constructor JNI. Se importa el
  paquete generado y se llama a `summarizePlaylist(m3u)`. La app solo aporta UI y `when`.
- La frontera crece por anotaciones: una función nueva es un `#[uniffi::export]`; un campo nuevo,
  un campo en el struct; un error nuevo, una variante del enum. El binding se regenera.
- **Contraste con JNI manual** (según [`spikes/ffi/jni/README.md`](../jni/README.md)): su frontera
  escrita a mano es ~172 líneas (128 Rust + 44 Kotlin), con 15 llamadas a la API JNI, 4
  descriptores JVM escritos a mano, 1 atributo `#[unsafe(no_mangle)]`, y nombres de clase y
  excepción duplicados entre Rust y Kotlin; un cambio de firma solo se detecta al ejecutar
  (`NoSuchMethodError`). Aquí la desincronización de firmas la evita el generador (y el checksum
  de API lo detecta en arranque si se mezclan binding y `.so`).

### 8.2 Tipos y `Option`

- **Record:** `PlaylistSummary` → `data class` inmutable con `val` (gracias a
  `generate_immutable_records = true`), campos `camelCase`, `equals/hashCode/toString/copy`
  gratis, KDoc copiado del rustdoc. Orden de campos y tipos generados por bindgen; no hay
  descriptores que mantener. `Channel`, `Playlist` no cruzan (solo el resumen).
- **`u32` → `UInt`** (Kotlin): exacto, sin saturación. JNI manual mapea a `Int` con saturación a
  `Int.MAX_VALUE`; aquí no aplica. `UInt` requiere Kotlin ≥1.5 (estable).
- **`Option<String>` → `String?`**: probado en ejecución en ambos sentidos:
  `first_group = "Ñandú Noticias"` (`Some`) y `first_group = null` (`None`) en el segundo fixture.
  El converter generado escribe un byte 0/1 y `null` viaja como `null` Kotlin.
- **`Vec<String>` → `List<String>`**: lista inmutable generada con `FfiConverterSequenceString`;
  sin bucles JNI por elemento ni gestión manual de referencias locales.
- **`u32` de longitud:** `channel_count`/`group_count` se calculan con `u32::try_from(...).unwrap_or(u32::MAX)`
  (sin `unwrap()`/`expect()`); no se probaron listas > `u32::MAX`.
- **`SummaryError` → `sealed class SummaryException`** con subclase
  `InvalidPlaylist(line: UInt, kind: String)`; `@Throws(SummaryException::class)` en la función.
  El `when` sobre la clase sellada es exhaustivo en compilación.
- **Errores como datos:** `M3uErrorKind` se traduce con un `match` exhaustivo a códigos estables
  (mismos strings que JNI: `ExtInfWithoutUrl`, etc.); `InvalidChannel` pierde el payload a
  propósito. `From<M3uError>` construye el error. Añadir una variante a `M3uErrorKind` rompe la
  compilación de `error_kind_code` (bien) y, tras regenerar, la de cualquier `when` incompleto en
  Kotlin (bien). El mapeo de códigos sigue siendo manual, no generado.
- **Errores de transporte:** un fallo de JNA/formato saldría como `InternalException` u otra
  excepción de UniFFI; no se inyectó ningún fallo. Tampoco se forzó un pánico para comprobar su
  conversión (UniFFI captura pánicos y los convierte en `InternalException`, pero no está
  verificado aquí; el código de producción no tiene `unwrap`/`expect`).
- **Deserialización:** `SummaryError` se serializa como enum con variante (discriminante + campos);
  `PlaylistSummary` como `RustBuffer` con campos en orden fijo. El binding y el `.so` deben venir
  de la misma versión de UniFFI (checksum de API + versión de contrato).

### 8.3 Strings UTF-8

- `FfiConverterString` generado: al bajar Kotlin→Rust codifica en UTF-8 con
  `CharsetEncoder` y `CodingErrorAction.REPORT` (rechaza surrogates sueltos inválidos); al subir
  Rust→Kotlin decodifica con `Charsets.UTF_8`. No hay MUTF-8/CESU-8 manual ni `CString`.
- Probado de extremo a extremo: `Canal Ñandú — 24/7` (`Ñ` U+00D1, `—` U+2014), grupo
  `Ñandú Noticias`, y `Canal 🚀 Sin Grupo` (`🚀` U+1F680, fuera del BMP; en Java es un par
  sustituto y en UTF-8 son 4 bytes). El resumen Kotlin, el `TextView`, el dump de UI, el `logcat`
  y la captura muestran los caracteres correctos, sin U+FFFD. No se usó `toString()` con charset
  por defecto en ningún punto del camino.
- No probado: surrogates sueltos en la `String` de entrada (el encoder estricto debería lanzar),
  cadenas enormes, ni otros alfabetos. Rust solo emite UTF-8 válido, así que la ida es segura.

### 8.4 Toolchain y build

- **Dos sistemas de build + un tercer paso.** Cargo compila los cdylibs por ABI; `uniffi-bindgen`
  (binario host del propio crate) genera el Kotlin desde el `.so`; Gradle compila el Kotlin y
  empaqueta; `apksigner` firma. `build.sh` (395 líneas) orquesta todo; `repro.sh` (110) repite y
  compara. No hay `cargo-ndk` ni plugin Gradle de Rust, ni incremental entre Cargo y Gradle:
  `build.sh` es la entrada.
- **Bloqueo resuelto — metadata y strip:** con `[profile.release] strip = "symbols"` el `.so`
  Android se enlaza, pero `uniffi-bindgen` falla con `No UniFFI metadata found in ...so` (incluso
  con los símbolos `UNIFFI_META_*` visibles en `.dynsym`). Con `strip = "none"` funciona (4,6 MB);
  con **`strip = "debuginfo"`** (578 KB, conserva `.symtab`) también. Se adopta `debuginfo` y
  AGP/`llvm-strip` hace el strip final (398 KB en el APK). Es un detalle de UniFFI 0.33 en ELF
  Android que conviene documentar si se cambia el perfil de release.
- **`uniffi-bindgen` 0.33:** modo librería por ruta posicional (el flag `--library` está
  deprecado); `--no-format` porque ktlint no está instalado (si lo estuviera, el formateo podría
  cambiar el fichero generado; el build debe ser determinista). El binding se genera una vez
  (arm64) para ambos APK. Sin `--feature uniffi/cli` en dependencias normales: se aísla en una
  feature opcional para no compilar el CLI en Android.
- **Dependencias por defecto de UniFFI:** el grafo target incluye `cargo_metadata` y sus
  transitivas porque `uniffi` tiene `default = ["cargo-metadata", "macro-scaffolding"]`; son
  código no usado en el `.so` final (LTO lo elimina) pero sí se compilan. **Experimento no
  adoptado:** con `default-features = false, features = ["macro-scaffolding"]` compila y
  `uniffi-bindgen` genera, pero **deja de descubrir `uniffi.toml`** y usa el paquete por defecto
  (`uniffi.tivirust_uniffi_spike`), probablemente por depender `cargo_metadata` para localizar la
  raíz de la crate. No se forzó `--config`; se mantienen las features por defecto.
- **Splits vs `abiFilters`:** AGP falla si se declaran ambos
  (`Conflicting configuration ... in ndk abiFilters cannot be present when splits abi filters are set`).
  Se dejan solo los splits.
- **Kotlin daemon:** el sandbox no deja escribir en `~/Library/Application Support/kotlin/daemon`;
  el build caía a *fallback* con traza. Se fija `kotlin.compiler.execution.strategy=in-process` y
  `ANDROID_USER_HOME` local. Queda un aviso inocuo de `lintVital` sobre `~/.android` no escribible.
- **Firma no reproducible de AGP:** integrada usa RSA-PSS aleatoria; el release se deja sin
  `signingConfig` y se firma con `apksigner` 36.0.0 v2-only RSA PKCS#1 v1.5. Con la misma clave y
  el mismo APK sin firmar, las dos firmas son idénticas.
- **16 KB:** NDK 27 deja los LOAD arm64 en 4 KB por defecto; se añade
  `-C link-arg=-Wl,-z,max-page-size=16384` y se comprueba con `llvm-readelf`. JNA 5.17.0 ya viene
  a 16 KB. El emulador es de 4 KB: **la carga real en 16 KB no está probada**.
- **Versiones y entorno:** todas fijadas en §4. Los targets Android se enlazan con API 24. Sin
  wrapper de Gradle; `$GRADLE_DIST` y `local/` son la fuente de toolchain. El binario `uniffi-bindgen`
  y sus ~30 crates solo-host se compilan en cada build limpio (~36 s); no se cachea fuera de
  `rust/target`.
- **Superficie de toolchain:** `uniffi` + `uniffi_bindgen` + `uniffi_core` + `uniffi_macros` +
  `uniffi_meta` + `uniffi_pipeline` + `uniffi_internal_macros` + `uniffi_parse_rs` + `uniffi_udl`
  (9 crates MPL-2.0, más ~40 transitivas de bindgen/CLI). El `Cargo.lock` tiene 91 paquetes.

### 8.5 Mantenimiento: qué cuesta cada cambio

- **Función nueva:** `#[uniffi::export]` + regenerar; aparece como función top-level en el mismo
  paquete Kotlin. Nada de símbolos ni descriptores.
- **Campo/tipo nuevo en un record:** añadir campo en Rust, regenerar; `data class` y converters
  se generan. Un cambio de tipo incompatible se ve al compilar Kotlin (no en runtime como con JNI
  manual).
- **Variante de error nueva:** añadir variante en Rust; actualizar `error_kind_code` (exhaustivo);
  regenerar; el `when` de la app deja de compilar si no se trata. No hay que escribir constructor
  JNI ni descriptor.
- **Enum con datos / records anidados / `HashMap` / `bytes` / objetos / callbacks:** UniFFI los
  soporta (según su manual), pero **no** se han probado aquí; el contrato solo usa record plano,
  `Option`, `Vec`, `u32`, `String` y un error con campos.
- **Async / coroutines:** el contrato es síncrono. Para funciones `async` UniFFI genera
  `suspend` y requiere `kotlinx-coroutines-core` (Apache-2.0; última 1.10.2 en Maven Central,
  **no incluida ni probada**). Aquí no hay coroutines en el APK. Un `Flow` o callback Rust→Kotlin
  no está cubierto.
- **Actualizar UniFFI:** versión fijada con `=`; hay que regenerar (los bindings no se versionan),
  revisar breaking changes del CHANGELOG y el checksum de API. 0.33 añade un backend Kotlin
  basado en JNI (`uniffi-bindgen-kotlin-jni`) aún experimental y un modo de generación desde
  fuentes (`src:<crate>`); ninguno se ha evaluado. UniFFI está en 0.x: cambios de API entre
  versiones son esperables; el lockfile y el checksum mitigan el desajuste.
- **Depuración:** el binding generado (1.290 líneas) no se toca a mano; un fallo suele ser
  contrato/versión o un panic de Rust. Los stack traces de JNA apuntan a `UniffiLib`/generated; no
  hay `--no-format` + ktlint que lo acomode. No se probó el flujo de depuración con `adb`/LLDB.
- **Coste de dependencias:** 91 crates en lock (vs 33 en JNI), 9 MPL-2.0, JNA runtime en el APK
  (+~1.432 métodos DEX y +166 KB `.so` arm64, compensado en parte por un `.so` Rust 50 KB menor
  que el de JNI), y +~38–40 s por build limpio (empezando por compilar el CLI). El build de Gradle
  en sí es comparable (13–15 s vs 12–14 s en JNI).
- **Valoración cualitativa (para ADR-0007):** UniFFI compra ergonomía y seguridad de tipos: una
  frontera declarativa, bindings generados, `Option`/`List`/`UInt`/errores tipados sin duplicar
  firmas, KDoc copiado y menos riesgo de desincronización; el precio es más dependencias
  (MPL-2.0 + JNA), un paso de generación y ~2,7× el tiempo de build limpio de la variante JNI. Es
  especialmente atractivo si la frontera crece (decenas de funciones, records anidados, enums con
  datos, errores, quizá async). JNI manual da control total y un árbol de dependencias mínimo, y
  puede ser razonable para una fachada pequeña y estable; su coste por tipo/símbolo y su riesgo de
  desajuste crecen a mano alzada. La decisión es del Lead/ADR con ambas variantes delante.

### 8.6 Comparación cualitativa con JNI (cifras de JNI citadas de su README)

> Fuente: [`spikes/ffi/jni/README.md`](../jni/README.md), leído el 2026-12-25. No se han
> re-ejecutado sus builds. Sus tiempos son de su máquina/ejecución; sirven como orden de magnitud.

| Aspecto | UniFFI (este spike) | JNI manual (según su README) |
|---|---|---|
| Frontera escrita a mano | ~90 líneas Rust de producción + `uniffi.toml`; 0 Kotlin de binding | ~172 líneas (128 Rust + 44 Kotlin), 15 llamadas JNI, 4 descriptores JVM |
| Glue generado | 1.290 líneas Kotlin (1 fichero) | ninguno; todo a mano |
| `unsafe` | 0 (`#![forbid(unsafe_code)]`) | 1 atributo `#[unsafe(no_mangle)]`; 0 bloques `unsafe` |
| Tipos / `Option` / lista | `data class` inmutable, `String?`, `List<String>`, `UInt` exacto, generados | `data class` y conversiones a mano; `u32`→`Int` con saturación; `Option`→nullable manual; `ArrayList` por `add` |
| Errores | `sealed class` generada + `@Throws`; campos tipados; `when` exhaustivo | clase `SummaryException` a mano + `throw` por JNI; campos duplicados |
| Strings | UTF-8 generado (encoder estricto); `Ñ`, `—`, `🚀` OK | MUTF-8/CESU-8 vía crate `jni` + `cesu8`; `Ñ`, `—`, `🚀` OK |
| Crate Rust directa | `uniffi = "=0.33.0"` (+ CLI opcional) | `jni = "=0.21.1"` |
| `Cargo.lock` / grafo | 91 paquetes; 50 terceros target + 3 locales + 30 solo-host + 8 solo-lock | 33 paquetes; ~21 en el grafo target |
| Licencias nuevas | MPL-2.0 (9 crates UniFFI), JNA dual LGPL/Apache, stdlib Apache-2.0 | todo MIT/Apache-2.0/Unlicense |
| `.so` Rust arm64 (en APK) | 398.224 B | 448.064 B |
| `classes.dex` | 2.287.292 B (JNA 1.029 métodos + bindings 403 + app 20) | 2.052.240 B (sin runtime FFI) |
| APK firmado | por ABI: **1.332.848 B** arm64 / **1.169.012 B** armv7 | **1.414.662 B** único universal (2 ABIs; arm64-only estimado 1.102.278 B **no medido**) |
| Limpieza de build | Rust ~14–15 s + bindgen ~36 s + Gradle ~16–17 s + firma ~0,4–0,5 s = **~68 s** | Rust ~9 s + Gradle ~12–14 s + firma ~0,2–0,3 s = **~22–24 s** |
| Reproducibilidad | 2 builds limpios idénticos (APK por ABI + bindings) | 2 builds limpios idénticos |
| Firma | externa v2-only RSA PKCS#1 v1.5 | externa v2-only RSA PKCS#1 v1.5 |
| Tests | 6 unitarios Rust; emulador manual | 6 unitarios Rust; emulador manual |
| Mantenimiento por tipo/función | anotación + regenerar; compilador ayuda | tocar Rust + Kotlin + descriptor; fallo en runtime |

Diferencias de empaquetado que impiden comparar tamaños «de tú a tú»: JNI genera un APK universal
con las dos ABIs; este spike genera **un APK por ABI** (por eso sus cifras de APK no son
directamente comparables; el `.so` y el DEX sí). El `libjnidispatch.so` de JNA (165.992 B arm64)
y sus ~1.029 métodos DEX son el sobrecoste principal de UniFFI; el `.so` Rust de UniFFI es
~50 KB menor que el de JNI.

## 9. Dependencias nuevas y licencias

No se toca el `Cargo.toml`/`Cargo.lock` raíz ni se añade nada a `tools/sbom` (otra tarea). Las
dependencias nuevas de esta variante son:

### Rust (crate standalone `spikes/ffi/uniffi/rust`)

- Directas: `uniffi = "=0.33.0"` (**MPL-2.0**), con el binario `uniffi-bindgen` detrás de la
  feature opcional `uniffi-bindgen = ["uniffi/cli"]`; `tivirust-m3u` por path
  (GPL-3.0-or-later, ya existente; arrastra `tivirust-core`).
- `rust/Cargo.lock` resuelve **91 paquetes** (con `--features uniffi-bindgen`):
  - **50 terceros en el grafo target Android** (+ 3 locales): `uniffi_core`, `uniffi_macros`,
    `uniffi_meta`, `uniffi_internal_macros`, `uniffi_pipeline`, `uniffi_parse_rs`, `uniffi_udl`,
    `anyhow`, `async-trait`, `bytes`, `camino`, `cargo_metadata`, `cargo-platform`, `serde*`,
    `serde_json`, `thiserror*`, `toml*`, `tempfile`, `rustix`, `linux-raw-sys`, `syn` (2.x y 3.x),
    `quote`, `proc-macro2`, `indexmap`, `hashbrown`, `heck`, `siphasher`, `winnow`, `nom`,
    `fastrand`, `getrandom`, `libc`, `bitflags`, `errno`, `equivalent`, `rustc-hash`,
    `static_assertions`, `once_cell`, `cfg-if`, `zmij`, `itoa`, `memchr`, `unicode-ident`, etc.
    (ver tabla completa en el apéndice).
  - **30 solo-host** (bindgen/CLI, no van al `.so` ni al APK): `uniffi_bindgen`, `clap*`,
    `askama*`, `goblin`, `scroll*`, `weedle2`, `basic-toml`, `glob`, `fs-err`, `codespan-reporting`,
    `termcolor`, `textwrap`, `smawk`, `unicode-width`, `plain`, `minimal-lexical`, `target-lexicon`,
    `semver`, `toml`/`serde` extra, `anstyle`, `strsim`, `winapi-util`, `cc`… (lista exacta en el
    TSV de evidencia).
  - **8 solo en lock** (plataformas no construidas): `windows-sys`/`windows-link` (2 versiones),
    `winapi-util`, `autocfg`, `percent-encoding`, `r-efi`.
- Licencias (de `cargo metadata`; tabla completa en el apéndice):

| Licencia (expresión SPDX) | Nº | Notas |
|---|---:|---|
| `MIT OR Apache-2.0` | 51 | transitivas mayoritarias |
| `MIT` | 12 | `bytes`, `cargo_metadata`, `camino`, … |
| `MPL-2.0` | 9 | las 9 crates `uniffi*` |
| `Apache-2.0 OR MIT` | 5 | `indexmap`, `equivalent`, `fastrand`, `rustc-hash`, `autocfg` |
| `Unlicense OR MIT` | 3 | `memchr`, `termcolor`, `winapi-util` |
| `GPL-3.0-or-later` | 3 | `tivirust-core`, `tivirust-m3u`, `tivirust-uniffi-spike` (propias) |
| `Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT` | 2 | `rustix`, `linux-raw-sys` |
| `MIT/Apache-2.0` | 2 | `minimal-lexical`, `plain` |
| `Apache-2.0` | 1 | `codespan-reporting` |
| `Apache-2.0 WITH LLVM-exception` | 1 | `target-lexicon` |
| `MIT OR Apache-2.0 OR LGPL-2.1-or-later` | 1 | `r-efi` (solo lock, UEFI) |
| `(MIT OR Apache-2.0) AND Unicode-3.0` | 1 | `unicode-ident` |

  Todas son permisivas o compatibles con GPL-3.0-or-later (MPL-2.0 es compatible con GPL-3.0;
  `LGPL-2.1-or-later` permite elegir GPL-3.0; `Unlicense`/`Unicode-3.0` son permisivas). Esta
  compatibilidad es una **evaluación de ingeniería, no un dictamen legal**: debe confirmarla el
  owner/legal antes de release (GOV-04). No hay `GPL-2.0-only`, propietarias ni copyleft
  incompatibles. **Obligaciones MPL-2.0:** se usan crates sin modificar; MPL-2.0 es copyleft por
  fichero y, si se parchearan, habría que publicar esos ficheros y conservar avisos. Los bindings
  generados no se versionan. Para distribución real hay que llevar avisos de terceros (ver SBOM/Lead).

### Kotlin/Gradle empaquetado en el APK (`gradle :app:dependencies --configuration releaseRuntimeClasspath`)

```text
+--- org.jetbrains.kotlin:kotlin-stdlib:2.1.20
|    \--- org.jetbrains:annotations:13.0
\--- net.java.dev.jna:jna:5.17.0
```

| Artefacto | Versión | Licencia | Presencia en el APK |
|---|---|---|---|
| `net.java.dev.jna:jna` (`@aar`) | 5.17.0 | **LGPL-2.1-or-later OR Apache-2.0** (elegir Apache-2.0 para distribución) | clases en DEX (1.029 métodos) + `libjnidispatch.so` arm64 165.992 B / armv7 116.344 B + `META-INF/AL2.0` + `META-INF/LGPL2.1` |
| `org.jetbrains.kotlin:kotlin-stdlib` | 2.1.20 | Apache-2.0 | DEX (10.307 métodos) + `kotlin/**.kotlin_builtins` (32.063 B) + `kotlin-tooling-metadata.json` |
| `org.jetbrains:annotations` | 13.0 | Apache-2.0 | DEX (5 métodos) |
| `kotlinx-coroutines-core` | — | — | **no incluida**: no hay funciones `async`/`suspend`; el binding no importa coroutines |
| `androidx.*` | — | — | **no incluida** (`android.useAndroidX=false`) |

- JNA es la única dependencia nativa extra: su AAR trae `libjnidispatch.so` para varias ABIs; los
  splits dejan solo la del APK. El AAR también aporta los textos `META-INF/AL2.0` (Apache-2.0) y
  `META-INF/LGPL2.1` que quedan en el APK (comprobado con `unzip -p`). No hay una pantalla de
  avisos de terceros en el spike; para producto hará falta (y conservar el aviso de JNA y de
  Kotlin stdlib).
- **Solo build (no van al APK):** AGP 8.7.3 y Kotlin Gradle plugin 2.1.20 (Apache-2.0), Gradle
  8.9 (Apache-2.0), build-tools 36.0.0 (`apksigner`/`zipalign`, Apache-2.0), JDK 21.0.9,
  NDK 27.1.12297006. `uniffi-bindgen` y sus crates son solo-host.
- El APK no pide **ningún permiso** y no declara red (`usesCleartextTraffic=false`); los fixtures
  son assets locales.

Lista exacta de los 91 crates (versión, licencia, ámbito) en el apéndice; también en
`local/wave2-ffi/evidence/uniffi/rust-crates.tsv` (para el SBOM) y en `rust/Cargo.lock`.

## 10. No verificado

- **TV real / Android TV:** solo `emulator-5558`, imagen de teléfono Android 15 con perfil TV;
  nada de D-pad, Leanback ni hardware real. Un emulador no demuestra comportamiento en TV.
- **`armeabi-v7a` en ejecución:** compila, se enlaza, se empaqueta (APK propio), pasa
  `zipalign`/`apksigner` y se inspecciona el ELF (`p_align=0x1000`); el emulador es solo arm64 y
  no se instaló en un dispositivo de 32 bits.
- **Android 24–34 y otras ABIs:** solo se instaló en API 35 arm64. No se probó `x86_64`, ni un
  Android antiguo (aunque `java_8_compatible=true` está pensado para minSdk 24 y no se usan APIs
  nuevas en el binding; no verificado en runtime).
- **Dispositivo con páginas de 16 KB:** ELF arm64 propio y JNA con `p_align=0x4000`, `zipalign -P16`
  OK; el emulador usa 4096 B y la carga real en 16 KB no se ha probado.
- **Rendimiento:** solo latencias de una llamada en la UI del emulador (5,25 ms fría / 0,05 ms
  caliente; varían); no es un benchmark, no hay comparación de latencia con JNI, ni listas
  grandes, ni memoria, ni CPU, ni concurrencia.
- **Hilos / callbacks / async / objetos:** no implementados ni probados: el contrato es una
  llamada síncrona de grano grueso. `kotlinx-coroutines` no está incluida ni probada; no hay
  `Flow`, callbacks Rust→Kotlin, interfaces, traits, enums con datos, records anidados ni `HashMap`.
- **Pánico y fallos de transporte:** no se forzó un pánico en Rust ni se inyectaron fallos
  JNA/UniFFI (`InternalException`, desajuste de checksum, OOM). `M3uErrorKind::InvalidChannel` no
  se emite hoy; su código `"InvalidChannel"` está cubierto por construcción, no por test.
- **R8/minify:** no usado (`isMinifyEnabled=false`); el APK lleva Kotlin stdlib, JNA y anotaciones
  completas. No se probó shrink, ProGuard rules de JNA ni `assembleBundle`/App Bundle.
- **Firma:** solo v2 con clave de desarrollo RSA 3072; no se probó v1/v3/v4, rotación de clave,
  `apksigner` con otra versión ni un release real. La reproducibilidad es de builds **sin
  commitear** en la misma máquina/path/versiones y con `NO_SUPPORTED_VCS_FOUND`; no se probó en
  otra máquina, otro path, otro `GRADLE_USER_HOME`, ni tras commitear (AGP podría inyectar
  `version-control-info.textproto` y cambiar el hash entre commits; no se fijó `vcsInfo.include=false`).
- **Reproducibilidad parcial:** las cachés de Cargo/Gradle estaban calientes; no se midió un
  build con `CARGO_HOME`/`GRADLE_USER_HOME` vacíos. El tiempo de bindgen incluye compilar el CLI
  host; no se separó la generación pura. No se comparó el binding generado con ktlint.
- **OpenSSL/red:** el build descarga crates/Maven si faltan en caché; no se probó `--offline`.
- **`uniffi-bindgen-kotlin-jni` (experimental en 0.33)** y generación desde fuentes (`src:`) no
  evaluados. Tampoco se probó la opción `default-features=false` más allá del experimento
  descrito (que rompe el descubrimiento de `uniffi.toml`).
- **SBOM/avisos legales formalizados:** este README deja tablas y evidencia para el SBOM; no se
  integra en `tools/sbom/**` ni se añaden avisos de terceros a la app (tarea de packaging/Lead).
- **CI:** no se ejecutó `./scripts/check.sh` sobre el workspace (el crate del spike es un
  workspace aparte y el script no lo incluye); `python3 scripts/check-docs.py` se pasa para
  comprobar la documentación versionable.

## 11. Referencias

- Manual de UniFFI (v0.33): <https://mozilla.github.io/uniffi-rs/latest/>;
  [CHANGELOG v0.33.0](https://github.com/mozilla/uniffi-rs/blob/v0.33.0/CHANGELOG.md);
  configuración Kotlin y Gradle del manual.
- JNA 5.17.0: <https://github.com/java-native-access/jna>.
- [ADR-0001: Rust-first y host Android](../../../docs/adr/0001-rust-first-android-host.md).
- [ADR-0007: frontera FFI](../../../docs/adr/0007-ffi-boundary.md) y
  [docs/spikes/ffi-boundary.md](../../../docs/spikes/ffi-boundary.md) (decisión del Lead).
- Variante JNI: [`spikes/ffi/jni/README.md`](../jni/README.md).
- Reglas locales compartidas: `local/wave2-ffi/README.md` (ignorado).

## Apéndice A — crates Rust resueltos (91)

`cargo metadata --format-version 1 --locked --features uniffi-bindgen` + `cargo tree` target/host.
«android target graph» = alcanzable compilando el cdylib/target Android (incluye proc-macros);
«host bindgen only» = solo `uniffi-bindgen`/CLI; «lock only» = en el lock para otras plataformas,
no en este build; «local» = crates del workspace.

| Crate | Versión | Licencia (SPDX) | Ámbito |
|---|---|---|---|
| `anstyle` | 1.0.15 | MIT OR Apache-2.0 | host bindgen only |
| `anyhow` | 1.0.105 | MIT OR Apache-2.0 | android target graph |
| `askama` | 0.16.1 | MIT OR Apache-2.0 | host bindgen only |
| `askama_derive` | 0.16.1 | MIT OR Apache-2.0 | host bindgen only |
| `askama_macros` | 0.16.1 | MIT OR Apache-2.0 | host bindgen only |
| `askama_parser` | 0.16.1 | MIT OR Apache-2.0 | host bindgen only |
| `async-trait` | 0.1.92 | MIT OR Apache-2.0 | android target graph |
| `autocfg` | 1.5.2 | Apache-2.0 OR MIT | lock only (not in build) |
| `basic-toml` | 0.1.10 | MIT OR Apache-2.0 | host bindgen only |
| `bitflags` | 2.13.2 | MIT OR Apache-2.0 | android target graph |
| `bytes` | 1.12.2 | MIT | android target graph |
| `camino` | 1.2.6 | MIT OR Apache-2.0 | android target graph |
| `cargo-platform` | 0.3.5 | MIT OR Apache-2.0 | android target graph |
| `cargo_metadata` | 0.23.1 | MIT | android target graph |
| `cfg-if` | 1.0.5 | MIT OR Apache-2.0 | android target graph |
| `clap` | 4.6.10 | MIT OR Apache-2.0 | host bindgen only |
| `clap_builder` | 4.6.10 | MIT OR Apache-2.0 | host bindgen only |
| `clap_derive` | 4.6.9 | MIT OR Apache-2.0 | host bindgen only |
| `clap_lex` | 1.1.2 | MIT OR Apache-2.0 | host bindgen only |
| `codespan-reporting` | 0.13.1 | Apache-2.0 | host bindgen only |
| `equivalent` | 1.0.3 | Apache-2.0 OR MIT | android target graph |
| `errno` | 0.3.15 | MIT OR Apache-2.0 | android target graph |
| `fastrand` | 2.5.0 | Apache-2.0 OR MIT | android target graph |
| `fs-err` | 3.3.3 | MIT OR Apache-2.0 | android target graph |
| `getrandom` | 0.4.4 | MIT OR Apache-2.0 | android target graph |
| `glob` | 0.3.4 | MIT OR Apache-2.0 | host bindgen only |
| `goblin` | 0.8.2 | MIT | host bindgen only |
| `hashbrown` | 0.17.2 | MIT OR Apache-2.0 | android target graph |
| `heck` | 0.5.0 | MIT OR Apache-2.0 | android target graph |
| `indexmap` | 2.15.0 | Apache-2.0 OR MIT | android target graph |
| `itoa` | 1.0.19 | MIT OR Apache-2.0 | android target graph |
| `libc` | 0.2.192 | MIT OR Apache-2.0 | android target graph |
| `linux-raw-sys` | 0.12.1 | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | android target graph |
| `log` | 0.4.35 | MIT OR Apache-2.0 | host bindgen only |
| `memchr` | 2.8.4 | Unlicense OR MIT | android target graph |
| `minimal-lexical` | 0.2.1 | MIT/Apache-2.0 | host bindgen only |
| `nom` | 7.1.3 | MIT | host bindgen only |
| `once_cell` | 1.21.4 | MIT OR Apache-2.0 | android target graph |
| `percent-encoding` | 2.3.2 | MIT OR Apache-2.0 | lock only (not in build) |
| `plain` | 0.2.3 | MIT/Apache-2.0 | host bindgen only |
| `proc-macro2` | 1.0.107 | MIT OR Apache-2.0 | android target graph |
| `quote` | 1.0.47 | MIT OR Apache-2.0 | android target graph |
| `r-efi` | 7.2.0 | MIT OR Apache-2.0 OR LGPL-2.1-or-later | lock only (not in build) |
| `rustc-hash` | 2.1.5 | Apache-2.0 OR MIT | host bindgen only |
| `rustix` | 1.1.7 | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | android target graph |
| `scroll` | 0.12.0 | MIT | host bindgen only |
| `scroll_derive` | 0.12.1 | MIT | host bindgen only |
| `semver` | 1.0.28 | MIT OR Apache-2.0 | android target graph |
| `serde` | 1.0.230 | MIT OR Apache-2.0 | android target graph |
| `serde_core` | 1.0.230 | MIT OR Apache-2.0 | android target graph |
| `serde_derive` | 1.0.230 | MIT OR Apache-2.0 | android target graph |
| `serde_json` | 1.0.157 | MIT OR Apache-2.0 | android target graph |
| `serde_spanned` | 1.1.3 | MIT OR Apache-2.0 | android target graph |
| `siphasher` | 1.0.6 | MIT OR Apache-2.0 | android target graph |
| `smawk` | 0.3.3 | MIT | host bindgen only |
| `static_assertions` | 1.1.0 | MIT OR Apache-2.0 | android target graph |
| `strsim` | 0.11.1 | MIT | host bindgen only |
| `syn` | 2.0.119 | MIT OR Apache-2.0 | android target graph |
| `syn` | 3.0.10 | MIT OR Apache-2.0 | android target graph |
| `target-lexicon` | 0.13.6 | Apache-2.0 WITH LLVM-exception | host bindgen only |
| `tempfile` | 3.27.0 | MIT OR Apache-2.0 | android target graph |
| `termcolor` | 1.4.1 | Unlicense OR MIT | host bindgen only |
| `textwrap` | 0.16.4 | MIT | host bindgen only |
| `thiserror` | 2.0.24 | MIT OR Apache-2.0 | android target graph |
| `thiserror-impl` | 2.0.24 | MIT OR Apache-2.0 | android target graph |
| `tivirust-core` | 0.1.0 | GPL-3.0-or-later | local (workspace) |
| `tivirust-m3u` | 0.1.0 | GPL-3.0-or-later | local (workspace) |
| `tivirust-uniffi-spike` | 0.1.0 | GPL-3.0-or-later | local (workspace) |
| `toml` | 1.2.3+spec-1.1.0 | MIT OR Apache-2.0 | android target graph |
| `toml_datetime` | 1.1.3+spec-1.1.0 | MIT OR Apache-2.0 | android target graph |
| `toml_parser` | 1.1.7+spec-1.1.0 | MIT OR Apache-2.0 | android target graph |
| `toml_writer` | 1.2.0+spec-1.1.0 | MIT OR Apache-2.0 | android target graph |
| `unicode-ident` | 1.0.27 | (MIT OR Apache-2.0) AND Unicode-3.0 | android target graph |
| `unicode-width` | 0.2.3 | MIT OR Apache-2.0 | host bindgen only |
| `uniffi` | 0.33.0 | MPL-2.0 | android target graph |
| `uniffi_bindgen` | 0.33.0 | MPL-2.0 | host bindgen only |
| `uniffi_core` | 0.33.0 | MPL-2.0 | android target graph |
| `uniffi_internal_macros` | 0.33.0 | MPL-2.0 | android target graph |
| `uniffi_macros` | 0.33.0 | MPL-2.0 | android target graph |
| `uniffi_meta` | 0.33.0 | MPL-2.0 | android target graph |
| `uniffi_parse_rs` | 0.33.0 | MPL-2.0 | host bindgen only |
| `uniffi_pipeline` | 0.33.0 | MPL-2.0 | android target graph |
| `uniffi_udl` | 0.33.0 | MPL-2.0 | host bindgen only |
| `weedle2` | 5.0.0 | MIT | host bindgen only |
| `winapi-util` | 0.1.11 | Unlicense OR MIT | lock only (not in build) |
| `windows-link` | 0.101.0 | MIT OR Apache-2.0 | lock only (not in build) |
| `windows-link` | 0.2.1 | MIT OR Apache-2.0 | lock only (not in build) |
| `windows-sys` | 0.101.0 | MIT OR Apache-2.0 | lock only (not in build) |
| `windows-sys` | 0.61.2 | MIT OR Apache-2.0 | lock only (not in build) |
| `winnow` | 1.0.5 | MIT | android target graph |
| `zmij` | 1.0.23 | MIT | android target graph |
