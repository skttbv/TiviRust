# Anexo AG-006: empaquetado reproducible por ABI, firma de desarrollo y SBOM del spike

- **Estado:** anexo de evidencia de un **spike** de Fase 0; no es una app de producto, no es una release y no fija por sí solo la frontera FFI. La frontera FFI está en [ADR-0007](../adr/0007-ffi-boundary.md), **Aceptado** el 2026-12-25 ([decisiones de continuación](../decisions/2026-12-25-continuacion-fase-0.md), CONT-01); no implementado en producto.
- **Fecha de evidencia:** 2026-12-25.
- **Issue:** [#4](https://github.com/skttbv/TiviRust/issues/4) (AG-006, empaquetado y SBOM) y línea SBOM-D1; coordinado con el SBOM inicial del workspace.
- **Ámbito:** `spikes/packaging/**`, `tools/sbom/**` (tooling nuevo de APK) y `docs/compliance/sbom/**` (SBOM del APK/spike). No se tocó el SBOM raíz ni `Cargo.toml`/`Cargo.lock` de la raíz.
- **Clean-room:** todo el código, los fixtures, los textos y la UI son propios y sintéticos. No se consultó ni usó material de TiviMate para este spike; los únicos datos son canales inventados con hosts `.invalid`. La referencia de producto/UX no aplica: es una pantalla de laboratorio, no una pantalla de producto.

Este documento reúne la evidencia real del spike de empaquetado: una app Android mínima que llama a una función Rust real a través de un `cdylib` JNI, dos APKs separados por ABI firmados con una clave de desarrollo, dos builds limpios comparados byte a byte, inspección de los APKs y ejecución del APK `arm64-v8a` en `emulator-5558`. El SBOM del APK/spike y sus límites están en [`docs/compliance/sbom/APK-SBOM.md`](../compliance/sbom/APK-SBOM.md).

> **Leer primero los límites.** Lo verificado es un build reproducible **en este host, este worktree y estas versiones fijadas**, ejecutado en un **emulador de teléfono con perfil TV**, no en una TV real. No hay firma de release, no hay publicación en Play/F-Droid, no hay ejecución `armeabi-v7a` y no se ha validado el SBOM contra el esquema oficial de CycloneDX. El detalle está en [No verificado](#no-verificado) y en [`APK-SBOM.md`](../compliance/sbom/APK-SBOM.md).

## 1. Resultado en una tabla

| Comprobación | Resultado observado |
|---|---|
| App y llamada Rust real | `dev.tivirust.spike.packaging` (Activity + TextView, sin AndroidX) llama por JNI al parser real `tivirust-m3u` con dos fixtures sintéticos. Muestra en pantalla `channels=4`, `groups=2`, `first=Canal Ñandú — 24/7` y el error mapeado `line=4`, `kind=ExtInfWithoutUrl`, `message=line 4: missing stream URL after #EXTINF`. |
| APKs por ABI | `tivirust-packaging-spike-arm64-v8a.apk` (1.160.475 B) y `tivirust-packaging-spike-armeabi-v7a.apk` (1.017.117 B); cada uno contiene **solo** `lib/<su ABI>/libtivirust_packaging_spike.so`. |
| Reproducibilidad byte a byte | **Sí** en dos builds limpios (`run1` y `run2`): SHA-256 idénticos en ambos ABIs, tanto el APK firmado como el APK sin firmar; 16/16 entradas con contenido, orden y metadatos idénticos. |
| Firma | **Solo desarrollo**, RSA 3072, `apksigner` externo, **APK Signature Scheme v2** únicamente; `v1=false`, `v3=false`, `v4=false`. El `signingConfig` integrado de AGP no era reproducible y se descartó. |
| Emulador `emulator-5558` | Android 15 / API 35, `arm64-v8a` (sin ABI de 32 bits), 1920×1080, 320 dpi, perfil TV sobre imagen de teléfono `google_apis`; instalación y arranque OK, sin `FATAL EXCEPTION`, salida Rust visible en `uiautomator`. |
| SBOM del APK/spike | Perfil propio `tivirust-apk-cdx-1.5-subset-v1`: 12 componentes (2 APKs + 10 de runtime), 13 herramientas build-only y 14 aristas; `serialNumber` UUIDv5 determinista; `generate_apk_sbom.py --check`, `validate_apk_sbom.py --check` y tests en verde. |
| Tests | `python3 -m unittest discover -s tools/sbom -p 'test_*.py'` → **70 tests OK** (36 originales + 34 nuevos). SBOM raíz sin cambios: SHA-256 `c680c11a…0ae6`, 2.916 B. |

## 2. Qué se construyó

### 2.1 Estructura

```text
spikes/packaging/
├── README.md                  # cómo reproducir y límites
├── build.sh                   # build limpio: Rust por ABI → Gradle → zipalign → apksigner → verificación
├── compare_runs.py            # comparación byte a byte de dos directorios de build (solo stdlib)
├── .gitignore                 # ignora target/, build/, .gradle/, *.so, APKs, dist/; re-incluye fixtures
├── fixtures/
│   ├── valid.invalid.m3u      # 4 canales, 2 grupos, nombre no ASCII, canal sin grupo
│   └── invalid.invalid.m3u    # #EXTINF sin URL en la línea 4
├── rust/
│   ├── Cargo.toml             # workspace propio; path dep a ../../../crates/tivirust-m3u
│   ├── Cargo.lock             # solo los 3 paquetes locales; sin dependencias externas
│   └── src/{lib.rs,jni_abi.rs}
└── android/
    ├── settings.gradle.kts, build.gradle.kts, gradle.properties
    └── app/
        ├── build.gradle.kts
        └── src/main/{AndroidManifest.xml, java/dev/tivirust/spike/packaging/*.kt, res/values/strings.xml}
```

Los directorios de salida (`spikes/packaging/rust/target`, `spikes/packaging/android/**/build`, `.gradle`, `jniLibs`, `.so`, `*.apk`) están ignorados; el repositorio no versiona binarios ni el keystore. Los APKs y la evidencia quedan en `local/wave2-ffi/artifacts/packaging/` y `local/wave2-ffi/evidence/packaging/` (ambos ignorados por Git).

### 2.2 Crate Rust y puente JNI mínimo

El crate `tivirust-packaging-spike` (`spikes/packaging/rust`) es un `cdylib` + `rlib` de su **propio workspace** (tabla `[workspace]` vacía), con una única dependencia por path al parser real del workspace: `tivirust-m3u = { path = "../../../crates/tivirust-m3u" }`. No añade ninguna dependencia Rust externa: `spikes/packaging/rust/Cargo.lock` contiene solo `tivirust-core`, `tivirust-m3u` y el crate del spike, todos con versión `0.1.0` y sin `source`.

Expone un único símbolo JNI, `Java_dev_tivirust_spike_packaging_NativeBridge_analyze(JNIEnv*, jclass, jstring) -> jstring`, que corresponde a `NativeBridge.analyze(m3u: String): String` en Kotlin. El protocolo (versión 1) es texto línea a línea:

- Éxito: `OK`, `channels=<n>`, `groups=<n>` (grupos no vacíos distintos), `first=<primer canal>`, `first_group=<grupo o vacío>`, `names=<nombres separados por " | ">`.
- Error: `ERROR`, `line=<línea 1-based de tivirust-m3u>`, `kind=<nombre estable del M3uErrorKind>`, `message=<Display de M3uError>`.
- Fallo de capa JNI o pánico capturado: `ERROR` con `line=0` y `kind=JniError` o `kind=Panic`. El pánico se captura con `catch_unwind` para que no cruce la frontera FFI.

El puente lee y devuelve la cadena Java como **UTF-16** (`GetStringLength`, `GetStringChars`, `ReleaseStringChars`, `NewString`), de modo que nombres no ASCII como `Canal Ñandú — 24/7` no dependen de las variantes de UTF-8 modificado de JNI. Para no introducir el crate `jni` (ni sus dependencias) en el APK, `jni_abi.rs` declara la tabla `JNINativeInterface` con **233 slots** en el orden del ABI público de JNI: 4 reservados + 229 funciones, con los seis campos tipados que se usan y relleno opaco para el resto. Una aserción de tamaño (`233 * size_of::<usize>()`) y un test de host comprueban el layout; un primer prototipo que omitió los 4 `reserved` provocó un `SIGSEGV` en el emulador, se diagnosticó con `logcat`/`tombstone` y se corrigió antes de esta evidencia.

**No es el objeto del spike la ergonomía FFI** (eso es la comparación JNI vs UniFFI del ADR-0007): el protocolo de texto es deliberadamente mínimo y no es un contrato de producto. El `unsafe` está confinado a la frontera JNI y a `catch_unwind`; el parser y el resto del crate son seguro. Hay 7 tests de host (`cargo test --offline` en `spikes/packaging/rust`) que ejercitan el resumen real, el error mapeado, el fixture inválido, entradas vacías y caracteres de control.

### 2.3 Host Kotlin y UI

`MainActivity` es una `android.app.Activity` con `ScrollView`/`LinearLayout`/`TextView` (sin AndroidX, sin Compose, sin recursos de tema propios: usa `@android:style/Theme.Material.Light.NoActionBar`). Al arrancar lee `assets/valid.invalid.m3u` y `assets/invalid.invalid.m3u` (copiados al APK desde `spikes/packaging/fixtures/`), llama dos veces a `NativeBridge.analyze` y pinta la salida **literal** de Rust junto a una cabecera que identifica el spike y los datos sintéticos. El manifiesto no declara permisos, desactiva backup y `usesCleartextTraffic="false"`; el `applicationId` es `dev.tivirust.spike.packaging`, `versionCode=1`, `versionName=0.1.0-spike`.

Fixtures sintéticos:

- `valid.invalid.m3u`: `#EXTM3U` + 4 canales (`Canal Ñandú — 24/7`, `Noticias 24h`, `Deportes X`, `Señal sin grupo`) en 2 grupos (`Noticias`, `Deportes`), URLs `https://stream.invalid/...`.
- `invalid.invalid.m3u`: `#EXTINF` en la línea 4 sin URL; el parser informa `line=4`, `kind=ExtInfWithoutUrl`, `message=line 4: missing stream URL after #EXTINF`.

La app no hace red, no lee almacenamiento y no usa datos reales.

## 3. Entorno y versiones fijadas

Todo se ejecutó en el worktree `wave2-ffi` (rama `spike/wave2-ffi-packaging`), con `source local/wave2-ffi/env.sh` y `source local/wave2-ffi/dev-signing/env.sh`. Las cachés de Rust, Cargo y Gradle viven bajo `local/` (`local/rustup`, `local/cargo-home`, `local/gradle-home`); no se instaló nada en el SDK ni se escribió en `~/.rustup`/`~/.cargo`/`~/.gradle`. Gradle emitió un aviso de que no podía escribir `~/.android/analytics.settings`; no afectó al build (las dependencias y la caché usadas están en `local/gradle-home`).

| Pieza | Versión usada | Cómo se observó |
|---|---|---|
| Host | macOS 27.2.1 (build 26B131), arm64, Apple M4 Pro | `sw_vers`, `uname -m`, `sysctl -n machdep.cpu.brand_string` |
| JDK | Oracle JDK 21.0.9 (build 21.0.9+7-LTS-338) | `java -version`; `JAVA_HOME` en `local/wave2-ffi/env.sh` |
| Gradle | 8.9 | `$GRADLE_DIST/bin/gradle --version` |
| Android Gradle Plugin | 8.7.3 | pin en `spikes/packaging/android/build.gradle.kts`; `META-INF/.../app-metadata.properties` del APK |
| Kotlin (plugin/compilador) | 2.1.20 | pin en `build.gradle.kts`; `kotlin-tooling-metadata.json` del APK |
| compileSdk / targetSdk | 35 / 35 | `app/build.gradle.kts`; `apkanalyzer manifest print` y `aapt2 dump badging` |
| minSdk | 24 | ídem |
| Android SDK Build-Tools | **35.0.0** (AGP, `apksigner`, `zipalign`, `aapt2`) | `buildToolsVersion = "35.0.0"`; `build-tools/35.0.0/source.properties`; `aapt2`/`apksigner`/`zipalign` invocados desde ahí |
| NDK | 27.1.12297006 (r27b) | `$ANDROID_NDK_HOME/source.properties` |
| Rust / Cargo | 1.98.1 / 1.98.1 | `rustc --version`, `cargo --version` (toolchain en `local/rustup`) |
| Targets Rust | `aarch64-linux-android`, `armv7-linux-androideabi` | `rustup target list --installed` en el toolchain local |
| Python (tooling SBOM/evidencia) | 3.10.2 | `python3 --version` |

`build-tools` 36.0.0/36.1.0 están instalados en el SDK, pero este spike fija y usa **35.0.0** en todos los pasos (AGP, `zipalign`, `apksigner`, `aapt2`). El rango de versiones del README de sesión se cumple; se registra la que se usó realmente.

`SOURCE_DATE_EPOCH=1798156800` (2026-12-25T00:00:00Z) se exporta en `build.sh` por higiene y se registra en `build-info.txt`. **No se comprobó que AGP lo consuma**: los timestamps ZIP observados son siempre `1981-01-01 01:01:02` (hora DOS, `unzip` muestra `01-01-1981 01:01`), un valor fijo de AGP que no coincide con la fecha epoch. No se hizo un experimento variando `SOURCE_DATE_EPOCH`; por tanto, no se afirma que AGP lo use ni que sea la causa de la reproducibilidad (la causa observada es que el timestamp es constante entre builds).

## 4. Firma de desarrollo y custodia

- **Solo desarrollo.** Keystore PKCS12 `local/wave2-ffi/dev-signing/tivirust-dev.jks`, alias `tivirust-dev`, clave **RSA 3072**, `SHA256withRSA`, validez 10.000 días, DN `CN=TiviRust Dev Signing (NOT FOR RELEASE), OU=Development, O=TiviRust, C=ES`. Certificado SHA-256: `c74b554d946060653fc6aa2e28d126ad608e3467599c01587737e3d7a4168b5a`.
- **Custodia:** el keystore y las contraseñas viven solo bajo `local/` (ignorado por Git; `*.jks`, `*.keystore` también están en el `.gitignore` raíz). `build.sh` sourcea `local/wave2-ffi/dev-signing/env.sh`; las contraseñas se pasan a `apksigner` con `--ks-pass env:...`/`--key-pass env:...`, no en la línea de comandos ni en logs. No se copió el keystore a `docs/`, `spikes/` ni al SBOM. Para una release hará falta una clave distinta, custodia real y un procedimiento de firma separado; esta clave y este certificado no son válidos para publicar.
- **Por qué no se usa la firma integrada de AGP:** dos builds limpios con `signingConfig` (RSA 3072, v1+v2) produjeron APKs del **mismo tamaño** (1.162.548 B `arm64-v8a`; 1.018.938 B `armeabi-v7a`) pero **distinto SHA-256**: `b26bbc5e…` vs `9e57fd2e…` en arm64 y `f1c944e5…` vs `10532e23…` en armv7. La comparación localizó **338 bytes distintos**, todos dentro del **APK Signing Block v2** (`arm64`: offsets 1.158.952–1.159.290; bloque 1.156.869–1.160.965); el prefijo, el directorio central, el EOCD y las 20 entradas ZIP tenían contenido idéntico. Es consistente con una firma RSA-PSS con sal aleatoria en v2. Evidencia: `local/wave2-ffi/evidence/packaging/agp-signing-nondeterminism.txt` (comparación de `warmup` y `build1`, build AGP con firma integrada, anterior a `vcsInfo.include=false`; el hallazgo de «solo cambia el bloque de firma» no depende del fichero de VCS, presente en ambos).
- **Solución adoptada:** el release de Gradle queda **sin firmar**; `build.sh` firma cada APK por ABI con `apksigner` de build-tools 35.0.0:

  ```bash
  "$APKSIGNER" sign \
    --ks "$TIVIRUST_DEV_KEYSTORE" --ks-type PKCS12 \
    --ks-key-alias "$TIVIRUST_DEV_KEY_ALIAS" \
    --ks-pass env:TIVIRUST_DEV_KEYSTORE_PASSWORD \
    --key-pass env:TIVIRUST_DEV_KEY_PASSWORD \
    --min-sdk-version 24 \
    --v1-signing-enabled false --v2-signing-enabled true \
    --v3-signing-enabled false --v4-signing-enabled false \
    --out "$dst" "$aligned"
  ```

  Con RSA PKCS#1 v1.5 en v2 y la misma entrada, la firma es determinista; `run1` y `run2` producen bytes idénticos (sección 6).
- **Esquema elegido y alternativas:** `minSdk 24` (Android 7+) admite APK Signature Scheme v2, por lo que **v1 (JAR) no es necesario** y se desactiva; v3 solo aporta rotación de claves (no aplica a esta clave de desarrollo); v4 es un sidecar `.idsig` que no se genera. `apksigner verify --verbose --print-certs` reporta: v1 `false`, v2 `true`, v3 `false`, v3.1 `false`, v4 `false`, 1 firmante, RSA 3072, certificado `c74b…`. Si se necesitara compatibilidad con Android <7 habría que bajar `minSdk` y reconsiderar v1; no es el caso. v1+v2 también se probó como opción, pero añade `META-INF/CERT.*` y tamaño sin beneficio para `minSdk 24`.
- **Alineación:** `zipalign -c -v -P 16 4` pasa en ambos APK firmados (`Verification succesful`; `.so` en offset 622.592, múltiplo de 16.384) y en los APK sin firmar de AGP; no fue necesario re-alinear. El script usa `-c -P 16 4` (16 KiB de página) y falla si no se cumple; si en otro entorno fallara, re-alinea el APK **sin firmar** antes de `apksigner` (nunca después).

## 5. Build reproducible: cómo se ejecuta

```bash
cd <raíz del worktree>
source local/wave2-ffi/env.sh
source local/wave2-ffi/dev-signing/env.sh

# build limpio medido (repetir con run2)
PACKAGING_BUILD_LABEL=run1 ./spikes/packaging/build.sh \
  --out local/wave2-ffi/artifacts/packaging/run1
```

`build.sh` hace, en este orden y con tiempos propios:

1. **Limpieza:** borra `spikes/packaging/rust/target`, `android/.gradle`, `android/build`, `android/app/build`, `android/.kotlin`, `app/src/main/jniLibs`, `app/.cxx` y el directorio de salida. **No** borra las cachés de dependencias (`local/gradle-home`, `local/cargo-home`), como permite la tarea.
2. **Rust por ABI:** `cargo build --release --offline --locked --target aarch64-linux-android` y `--target armv7-linux-androideabi`; copia cada `libtivirust_packaging_spike.so` a `app/src/main/jniLibs/<abi>/`. Enlaza con los `clang` del NDK 27 (`aarch64-linux-android24-clang`, `armv7a-linux-androideabi24-clang`). Fija `RUSTFLAGS` con `--remap-path-prefix` del worktree, `CARGO_HOME`, `RUSTUP_HOME`, NDK y Android SDK para no incrustar rutas locales; `CARGO_INCREMENTAL=0`.
3. **Gradle:** `$GRADLE_DIST/bin/gradle --no-daemon --console=plain --stacktrace :app:assembleRelease`. AGP 8.7.3 + Kotlin 2.1.20, `isMinifyEnabled=false`, `isShrinkResources=false`, `buildConfig=false`, `splits.abi` con `arm64-v8a` y `armeabi-v7a`, `isUniversalApk=false`, `useLegacyPackaging=false`. Salida **sin firmar**: `app-arm64-v8a-release-unsigned.apk` y `app-armeabi-v7a-release-unsigned.apk`.
4. **Firma externa:** copia el unsigned a `out/unsigned/…-unsigned.apk`, comprueba que solo contiene `lib/<abi>/libtivirust_packaging_spike.so`, `zipalign -c -P 16 4`, firma con `apksigner` (v2-only, RSA) al nombre estable `tivirust-packaging-spike-<abi>.apk`, y verifica con `apksigner verify --verbose --print-certs` y `zipalign -c -P 16 4`.
5. **Resumen:** escribe `SHA256SUMS`, `build-info.txt`, `verify-<abi>.txt`, `zipalign-<abi>.txt`, `unsigned/SHA256SUMS` y `gradle-build.log` en el directorio de salida; imprime tiempos y hashes.

Detalles de entorno que conviene saber al reproducir:

- **Caché caliente:** antes de las dos ejecuciones medidas se hizo un *warm-up* que descargó AGP/Kotlin y compiló una vez (requiere red la primera vez; el build de Gradle **no** usa `--offline`). `run1`/`run2` parten de cachés de dependencias ya pobladas; `build.sh` no las borra. El warm-up no se cuenta en la tabla de tiempos. En una máquina limpia, la primera ejecución será más lenta y necesita acceso a Google Maven/Maven Central.
- **Rust offline:** Cargo sí usa `--offline --locked`; no hay dependencias externas ni red en las builds de Rust. `Cargo.lock` está versionado en `spikes/packaging/rust/`.
- **JDK 21:** `JAVA_HOME` apunta al JDK 21.0.9; AGP 8.7.3 y Gradle 8.9 son compatibles. `gradle --version` muestra además su Kotlin embebido (1.9.23), que **no** es el Kotlin del proyecto (2.1.20, fijado por el plugin). La versión del plugin se puede leer en `kotlin-tooling-metadata.json` del APK.
- **VCS metadata:** `app/build.gradle.kts` fija `vcsInfo.include = false` en `release` para no incrustar `META-INF/version-control-info.textproto`. Sin esa opción, el build en este worktree (donde `.git` es un fichero) dejó ese fichero de 46 B con `generate_error_reason: NO_SUPPORTED_VCS_FOUND`; en un checkout normal o en CI AGP podría incrustar el SHA del commit y el APK cambiaría en cada commit. Observación previa a la mitigación en `local/wave2-ffi/evidence/packaging/vcs-metadata-before-mitigation.txt`; con `vcsInfo.include=false` la entrada **desaparece** (16 entradas en vez de 17). Es un requisito de reproducibilidad, no un detalle cosmético.
- **Salida de `build.sh`:** cada ejecución imprime los pasos y los tiempos; los logs de las dos ejecuciones están en `local/wave2-ffi/evidence/packaging/run1.log` y `run2.log`.

## 6. Reproducibilidad: dos builds limpios

Ejecuciones medidas (2026-12-25, misma máquina/worktree/fuente, `run1` y `run2`; entre ambas se borraron todos los productos de proyecto y `target/`):

| Build | Inicio UTC | Rust | Gradle | Total | `arm64-v8a` sin firmar | `armeabi-v7a` sin firmar |
|---|---:|---:|---:|---:|---|---|
| `run1` | 2026-12-25T09:12:24Z → 09:12:40Z | 2 s | 13 s | 16 s | 1.154.475 B · `8882b864…15756` | 1.010.861 B · `059917b3…c5eff` |
| `run2` | 2026-12-25T09:12:44Z → 09:12:59Z | 1 s | 13 s | 15 s | 1.154.475 B · `8882b864…15756` | 1.010.861 B · `059917b3…c5eff` |

Los tiempos son de reloj de pared (segundos enteros, `date +%s`), con las cachés de dependencias ya calientes tras el warm-up; varían algunas unidades entre ejecuciones (p. ej. el Rust de 1–2 s) sin afectar a los bytes. Antes de esta pareja se habían hecho otras dos ejecuciones limpias (09:02–09:03 UTC, 19 s y 16 s) que produjeron exactamente los mismos SHA-256; se repitieron al corregir el registro de `started_utc`/`finished_utc` en `build-info.txt` (la primera versión anotaba la hora de cierre como «inicio»). Las dos tabuladas son las que quedan en `run1/`, `run2/` y en la evidencia; las cuatro dieron el mismo resultado.

| APK firmado | Tamaño | SHA-256 (`run1` = `run2`) |
|---|---:|---|
| `tivirust-packaging-spike-arm64-v8a.apk` | 1.160.475 B | `2d10abdb5d367c98e9c94921f0d5e6c9ee53333925e051993445d685dd73de27` |
| `tivirust-packaging-spike-armeabi-v7a.apk` | 1.017.117 B | `b33f731fde15e27fb48b4e58cb651d942489e3426fbc513376bb4aabdf9a6c45` |

Hashes sin firmar completos: `arm64-v8a` `8882b864eb63e52a2fe6d78c1214a6f5be054c98d98f76b43352a53abe58188f`; `armeabi-v7a` `059917b3daed2319c6ffd5f82a02e60ba2c84a201c322c366279f2c05b5c5eff`. Los `SHA256SUMS` de ambas ejecuciones están en `local/wave2-ffi/evidence/packaging/SHA256SUMS-run1`, `SHA256SUMS-run2`, `SHA256SUMS-unsigned-run1` y `SHA256SUMS-unsigned-run2`.

La copia canónica de los APKs de `run2` está también en `local/wave2-ffi/artifacts/packaging/` (raíz del directorio de artefactos, junto a `SHA256SUMS` y `build-info.txt`; `sha256sum -c SHA256SUMS` → OK); `local/wave2-ffi/artifacts/packaging/run1/` y `run2/` conservan las dos ejecuciones completas (APKs firmados y sin firmar, `unsigned/`, logs y verificaciones). `warmup/` y `build1/` son los ensayos previos de firma integrada de AGP que se conservan solo como evidencia del hallazgo.

Comprobaciones ejecutadas (salida íntegra en `local/wave2-ffi/evidence/packaging/reproducibility-run1-vs-run2.txt`, generada con `python3 spikes/packaging/compare_runs.py …/run1 …/run2`):

```text
== arm64-v8a ==
  signed APK: bytes 1160475 / 1160475; sha256 2d10abdb…de27 / 2d10abdb…de27; byte-identical=True
  signed APK entries: entries=16/16 same_order=True content_diffs=0 metadata_diffs=0 => IDENTICAL ENTRY CONTENT
    timestamps: [(1981, 1, 1, 1, 1, 2)] / [(1981, 1, 1, 1, 1, 2)]
  unsigned APK …: byte-identical=True
== armeabi-v7a ==
  signed APK: bytes 1017117 / 1017117; sha256 b33f731f…6c45 / b33f731f…6c45; byte-identical=True
  signed APK entries: entries=16/16 same_order=True content_diffs=0 metadata_diffs=0 => IDENTICAL ENTRY CONTENT
  unsigned APK …: byte-identical=True
```

- `cmp -s` devuelve 0 para cada APK firmado y sin firmar (`run1` vs `run2`); `sha256sum` coincide; `unzip -l` muestra las mismas 16 entradas en el mismo orden y con los mismos tamaños; `zipinfo -v` muestra timestamps idénticos (`1981 Jan 1 01:01:02`), permisos `-rw-r--r--` y los mismos métodos de compresión.
- La comparación por entrada (`compare_runs.py`) recalcula SHA-256 del contenido descomprimido de cada entrada, CRC, tamaños y fecha: 0 diferencias de contenido y 0 de metadatos en ambos ABIs. `classes.dex` (2.048.676 B, SHA-256 `bb7f18ed…54c0`) y los assets son idénticos entre ABIs; solo cambia la `.so` nativa y su ruta `lib/<abi>/`.
- En la comparación de los APK firmados, la única diferencia esperable frente al unsigned es el bloque de firma (6.000 B en arm64; 6.256 B en armv7) y el relleno asociado; **no** hay diferencia de contenido. La firma RSA v2 de `apksigner` es determinista para la misma entrada.

**Qué hace determinista el resultado (observado):**

1. Toolchain y versiones fijadas (sección 3) y fuentes idénticas; el build parte de un estado limpio de productos de proyecto y de `target/`, conservando solo cachés de dependencias.
2. Rust: `--release --offline --locked`, sin dependencias externas, `CARGO_INCREMENTAL=0`, rutas absolutas remapeadas con `--remap-path-prefix`, enlazador NDK fijado y `strip = "debuginfo"` en el perfil. La `.so` resultante tiene el mismo SHA-256 en `run1` y `run2` (y también en los ensayos previos): `16c3fb07…d5f3` (arm64, 516.608 B) y `a0aef76c…d3a0` (armv7, 372.992 B).
3. AGP emite el APK sin firmar con timestamps ZIP fijos `1981-01-01 01:01:02` y orden estable de entradas; no hay `BuildConfig`, no hay minificación/optimización R8, no hay recursos variables ni fecha de build en el código. `META-INF/com/android/build/gradle/app-metadata.properties` contiene solo `appMetadataVersion=1.1` y `androidGradlePluginVersion=8.7.3`; `kotlin-tooling-metadata.json` solo versiones/plataforma, sin rutas ni fechas.
4. `vcsInfo.include=false` elimina la dependencia del estado de Git (ver arriba).
5. La firma se externaliza a `apksigner` con RSA PKCS#1 v1.5, v2-only; no se usa la firma integrada de AGP, que era aleatoria.

**Qué no está demostrado:** que el resultado sea idéntico entre hosts, sistemas operativos, versiones de AGP/Kotlin/NDK/Rust o rutas de checkout distintas; que `SOURCE_DATE_EPOCH` sea la causa del timestamp fijo (no se varió); que la reproducibilidad se mantenga si se activa minificación, se añaden recursos/dependencias o se usa otro keystore; ni que un APK de release (con clave real y quizá otro esquema de firma) sea reproducible. La reproducibilidad aquí es **de este spike, con clave de desarrollo, en este host/worktree y estas versiones**, y está condicionada a que `vcsInfo.include=false` siga activado. No se ha probado en CI ni en un checkout no-worktree.

## 7. Inspección de los APKs

Evidencia saneada en `local/wave2-ffi/evidence/packaging/inspect/<abi>/` (`unzip-l.txt`, `zipinfo-v.txt`, `apkanalyzer-manifest-print.txt`, `apkanalyzer-apk-summary.txt`, `apkanalyzer-apk-file-size.txt`, `apkanalyzer-files-list.txt`, `apkanalyzer-dex-list.txt`, `apkanalyzer-dex-packages.txt`, `aapt2-badging.txt`, `apksigner-verify.txt`, `zipalign-check.txt`, `native-so-readelf.txt`, `dex-package-evidence.txt`, `meta-*.txt`, `sha256sum.txt`, `bytes.txt`). Comandos usados (con `source local/wave2-ffi/env.sh`):

```bash
APK=local/wave2-ffi/artifacts/packaging/run2/tivirust-packaging-spike-<abi>.apk
unzip -l "$APK"
zipinfo -v "$APK"
apkanalyzer apk summary "$APK"        # dev.tivirust.spike.packaging  1  0.1.0-spike
apkanalyzer apk file-size "$APK"      # 1160475 / 1017117
apkanalyzer manifest print "$APK"
apkanalyzer files list "$APK"         # (el verbo es `files list`, no `apk files list`)
apkanalyzer dex list "$APK"           # classes.dex
apkanalyzer dex packages "$APK"       # inventario de clases por paquete
"$ANDROID_HOME/build-tools/35.0.0/aapt2" dump badging "$APK"
"$ANDROID_HOME/build-tools/35.0.0/apksigner" verify --verbose --print-certs "$APK"
"$ANDROID_HOME/build-tools/35.0.0/zipalign" -c -v -P 16 4 "$APK"
```

### 7.1 Contenido y aislamiento por ABI

`unzip -l` del APK `arm64-v8a` (16 entradas, 2.601.626 B sin comprimir; el de `armeabi-v7a` tiene las mismas 16 entradas sustituyendo `lib/arm64-v8a/…` por `lib/armeabi-v7a/…`):

```text
       56  01-01-1981 01:01   META-INF/com/android/build/gradle/app-metadata.properties
  2048676  01-01-1981 01:01   classes.dex
   516608  01-01-1981 01:01   lib/arm64-v8a/libtivirust_packaging_spike.so
      210  01-01-1981 01:01   assets/invalid.invalid.m3u
      457  01-01-1981 01:01   assets/valid.invalid.m3u
      624  01-01-1981 01:01   kotlin-tooling-metadata.json
      865  01-01-1981 01:01   kotlin/annotation/annotation.kotlin_builtins
     3635  01-01-1981 01:01   kotlin/collections/collections.kotlin_builtins
     2471  01-01-1981 01:01   kotlin/concurrent/atomics/atomics.kotlin_builtins
      137  01-01-1981 01:01   kotlin/coroutines/coroutines.kotlin_builtins
      583  01-01-1981 01:01   kotlin/internal/internal.kotlin_builtins
    18653  01-01-1981 01:01   kotlin/kotlin.kotlin_builtins
     3349  01-01-1981 01:01   kotlin/ranges/ranges.kotlin_builtins
     2370  01-01-1981 01:01   kotlin/reflect/reflect.kotlin_builtins
     2356  01-01-1981 01:01   AndroidManifest.xml
      576  01-01-1981 01:01   resources.arsc
```

- `arm64-v8a`: **solo** `lib/arm64-v8a/libtivirust_packaging_spike.so`; `lib/` contiene exactamente esa entrada. `aapt2 dump badging` → `native-code: 'arm64-v8a'`.
- `armeabi-v7a`: **solo** `lib/armeabi-v7a/libtivirust_packaging_spike.so`; `aapt2 dump badging` → `native-code: 'armeabi-v7a'`. No hay APK universal ni bibliotecas de otra ABI.
- `classes.dex` es un único DEX (2.048.676 B sin comprimir, 617.028 B deflated; SHA-256 `bb7f18ed792cca8d5172f56d980eff088880795f171f7a90af58dc78559d54c0`), idéntico en ambos ABIs.
- `.so` y `resources.arsc` se empaquetan **stored** (`compression method: none (stored)`), con `android:extractNativeLibs="false"` (manifiesto) y alineación de 16 KiB (`zipalign -c -P 16 4` OK; `.so` en offset 622.592). `classes.dex` y los `.kotlin_builtins` van deflated.
- `zipinfo -v`: 16/16 entradas con `file last modified on (DOS date/time): 1981 Jan 1 01:01:02`; atributos Unix `-rw-r--r--`. No hay `META-INF/CERT.*` (v2-only) ni `META-INF/version-control-info.textproto` (`vcsInfo.include=false`).
- Manifiesto (`apkanalyzer manifest print`): `package="dev.tivirust.spike.packaging"`, `versionCode=1`, `versionName="0.1.0-spike"`, `minSdkVersion=24`, `targetSdkVersion=35`, `compileSdkVersion=35`, `usesCleartextTraffic="false"`, `allowBackup="false"`, `extractNativeLibs="false"`, `MainActivity` exported con `LAUNCHER` y `LEANBACK_LAUNCHER`; **sin** `uses-permission`.
- El APK no contiene AndroidX, JNA, Media3, Compose, `kotlinx`, ni clases de `kotlin-stdlib-jdk7/jdk8` o `kotlin-stdlib-common` fuera de lo que ya está en `kotlin-stdlib` 2.1.20. `kotlin/**.kotlin_builtins` y `kotlin-tooling-metadata.json` provienen del artefacto Kotlin/plugin; se documentan en el SBOM como parte de `kotlin-stdlib` y como metadato de herramienta, no como componentes de runtime adicionales.

### 7.2 Inventario de runtime observado en el DEX

`apkanalyzer dex packages "$APK"` (idéntico en ambos ABIs):

| Paquete raíz / subpaquete | Clases declaradas | Métodos | Bytes | Componente asociado |
|---|---:|---:|---:|---|
| `dev.tivirust.spike.packaging` | 21 | 24 | 2.395 | código Kotlin propio (host) |
| `kotlin` (y subpaquetes) | 10.307 | 11.349 | 920.859 | `kotlin-stdlib` 2.1.20 |
| `org.jetbrains.annotations` | 5 | 5 | 610 | `annotations` 13.0 |
| `org.intellij.lang.annotations` | 18 | 18 | 2.112 | `annotations` 13.0 |
| **Suma de clases declaradas** | **10.351** | **11.396** | **925.976** | — |

La línea `<TOTAL>` que imprime `apkanalyzer` reporta 10.351 clases, 12.363 métodos y 934.112 bytes; las clases coinciden con la suma, pero sus métodos/bytes agregados no coinciden con la suma de las clases declaradas (11.396 / 925.976). Para el SBOM se usan los recuentos de **clases declaradas por paquete** (que sí suman 10.351) y los hashes del DEX; no se usa la cifra agregada de métodos/bytes como evidencia de componentes. Los archivos completos están en `local/wave2-ffi/evidence/packaging/inspect/<abi>/apkanalyzer-dex-packages.txt` y el resumen por paquete en `dex-package-evidence.txt`.

`gradle :app:dependencies --configuration releaseRuntimeClasspath` (capturado en `local/wave2-ffi/evidence/packaging/gradle-runtime-dependencies.txt`) resuelve exactamente `org.jetbrains.kotlin:kotlin-stdlib:2.1.20` → `org.jetbrains:annotations:13.0`. No hay otras dependencias de runtime. `tivirust-m3u` y `tivirust-core` no aparecen en el DEX: están enlazados estáticamente en la `.so` (el `Cargo.lock` del spike solo tiene los tres paquetes locales). Los `NEEDED` de la `.so` (`readelf -d`) son `libdl.so` y `libc.so`, bibliotecas del sistema Android no empaquetadas; no se listan como componentes del APK (no se distribuyen en él). La `.so` es `ELF64 AArch64` (arm64) / `ELF32 ARM` (armv7), `DYN (Shared object file)`.

### 7.3 Firma observada

`apksigner verify --verbose --print-certs` en ambos APKs: `Verifies`; v1 `false`; v2 `true`; v3/v3.1/v4 `false`; 1 firmante; DN `CN=TiviRust Dev Signing (NOT FOR RELEASE), OU=Development, O=TiviRust, C=ES`; certificado SHA-256 `c74b554d946060653fc6aa2e28d126ad608e3467599c01587737e3d7a4168b5a`; RSA 3072. Coincide con la sección 4. La firma es **de desarrollo** y el APK no es apto para distribución.

## 8. Ejecución en `emulator-5558`

Dispositivo observado (snapshot en `local/wave2-ffi/evidence/packaging/emulator/device.txt`):

- Modelo `sdk_gphone64_arm64`, dispositivo `emu64a`, fabricante Google; Android 15 (API 35), `REL`, parche de seguridad `2024-09-05`, build `userdebug`/`dev-keys`, `ro.kernel.qemu=1`, `ro.build.characteristics=emulator`.
- `ro.product.cpu.abi=arm64-v8a`; `ro.product.cpu.abilist=arm64-v8a`; `ro.product.cpu.abilist32=` (vacío); `abilist64=arm64-v8a`; `uname -m=aarch64`. Es un emulador **solo arm64**, sin ABI de 32 bits.
- Pantalla 1920×1080, densidad 320 dpi (`wm size`, `wm density`).
- **No es una TV real:** es una imagen de teléfono `google_apis` con perfil TV (el emulador de la sesión); no se probó en Android TV, TV box ni TV física. La app añade `LEANBACK_LAUNCHER` para que un lanzador TV la vea, pero la evidencia es de emulador.

Procedimiento (serializado con `local/wave2-ffi/emu-lock.sh`; salida en `local/wave2-ffi/evidence/packaging/emulator/`):

```bash
adb -s emulator-5558 install -r local/wave2-ffi/artifacts/packaging/run2/tivirust-packaging-spike-arm64-v8a.apk
adb -s emulator-5558 shell am force-stop dev.tivirust.spike.packaging
adb -s emulator-5558 shell am start -W -n dev.tivirust.spike.packaging/.MainActivity
adb -s emulator-5558 shell uiautomator dump /sdcard/packaging-ui.xml
adb -s emulator-5558 pull /sdcard/packaging-ui.xml local/wave2-ffi/evidence/packaging/emulator/ui.xml
adb -s emulator-5558 exec-out screencap -p > local/wave2-ffi/evidence/packaging/emulator/screen.png
```

Resultado: instalación `Success`; arranque en frío `Status: ok`, `LaunchState: COLD`, `TotalTime: 114`, `WaitTime: 115`; proceso PID 5947 (`pid.txt`); foco en `dev.tivirust.spike.packaging/.MainActivity` (`focus.txt`); `nativeloader` carga `…/base.apk!/lib/arm64-v8a/libtivirust_packaging_spike.so` y devuelve `ok` (`logcat.txt`); **0** líneas `FATAL EXCEPTION`/`UnsatisfiedLinkError` en el logcat capturado. `package.txt`: `versionName=0.1.0-spike`, `versionCode=1 minSdk=24 targetSdk=35`.

Texto visible extraído de `uiautomator dump` (`ui-text.txt`; captura `screen.png`, SHA-256 `e31f23f4…e223`):

```text
TiviRust · spike de empaquetado
APK por ABI · llamada Rust real vía JNI · datos sintéticos (.invalid)

Aplicación: dev.tivirust.spike.packaging
Versión: 0.1.0-spike

1) Fixture válido: assets/valid.invalid.m3u
   Estado: OK (canales y grupos parseados por Rust)
OK
channels=4
groups=2
first=Canal Ñandú — 24/7
first_group=Noticias
names=Canal Ñandú — 24/7 | Noticias 24h | Deportes X | Señal sin grupo

2) Fixture inválido: assets/invalid.invalid.m3u
   Estado: ERROR mapeado desde tivirust-m3u
ERROR
line=4
kind=ExtInfWithoutUrl
message=line 4: missing stream URL after #EXTINF

Los bloques anteriores son la salida literal del cdylib Rust. Spike de laboratorio: no es una app de producto ni una release.
```

La captura se revisó visualmente: cabecera, bloque válido, bloque de error y pie se ven completos en 1920×1080, sin recortes ni crash. La salida coincide con los hashes/valores esperados del parser real y con la ejecución de los tests de host; no está simulada en Kotlin (Kotlin solo lee los assets, llama a `NativeBridge.analyze` y pinta la cadena devuelta). El texto de la barra de estado queda claro sobre fondo claro (detalle cosmético sin relevancia para un spike).

**`armeabi-v7a` no se ejecutó.** El emulador es arm64-only (`abilist32` vacío) y la tarea así lo indica; el APK `armeabi-v7a` se compiló, firmó e inspeccionó (sección 7) pero no hay prueba de ejecución en dispositivo/emulador de 32 bits. Tampoco se probó en una TV real ni en Android <7.

## 9. SBOM del APK/spike y licencias

El detalle completo, perfil, esquema, comandos y límites está en [`docs/compliance/sbom/APK-SBOM.md`](../compliance/sbom/APK-SBOM.md); aquí solo el resumen y la relación con AG-006:

- **Perfil propio:** `tivirust-apk-cdx-1.5-subset-v1`, separado del perfil raíz `tivirust-cdx-1.5-subset-v1`. **No** se modificó `tivirust-sbom.cdx.json` (sigue SHA-256 `c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6`, 2.916 B), ni `generate_sbom.py`, `validate_sbom.py` ni los 36 tests originales; el SBOM raíz sigue siendo solo del workspace Cargo.
- **Entradas versionadas:** `docs/compliance/sbom/apk-artifacts.json` (hashes/tamaños/evidencia reales de `run2`, con `run1` como comparación; reproducibilidad `true`; sin APKs versionados) y `docs/compliance/sbom/apk-spike-inventory.json` (componentes de runtime, herramientas build-only y relaciones). El generador cruza esos datos con `Cargo.toml`/`Cargo.lock` del spike, los manifiestos de `tivirust-m3u`/`tivirust-core` y los pines de Gradle; falla en cerrado si algo no cuadra.
- **Artefacto:** `docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json` (28.805 B, SHA-256 `45e964fa4422025076bcd5aa19fff38364c6286a359658542b37201afed422c4`, `serialNumber` `urn:uuid:f6b7e212-f208-51bd-b1c3-e836926ecfc2`): 12 componentes (2 APK `type:file` con SHA-256 y tamaño + 10 de runtime), 13 herramientas en `metadata.tools.components` (scope `build-only`), 14 aristas; sin timestamps ni rutas absolutas; UUIDv5 derivado de las entradas.
- **Runtime que entra en el APK:** código Kotlin propio (GPL-3.0-or-later); crate Rust del spike y `.so` nativa por ABI (GPL-3.0-or-later); `tivirust-m3u` y `tivirust-core` 0.1.0 (GPL-3.0-or-later, enlazados estáticamente); `kotlin-stdlib` 2.1.20 y `annotations` 13.0 (Apache-2.0, en el DEX); `rust-std` 1.98.1 para cada target (MIT OR Apache-2.0, estática). **No** hay JNA, AndroidX, Media3 ni otras dependencias de runtime.
- **Build-only (fuera del APK):** Gradle 8.9, AGP 8.7.3, Kotlin Gradle Plugin 2.1.20, Oracle JDK 21.0.9, NDK 27.1.12297006, rustc/cargo 1.98.1 y targets, Android SDK Platform 35, Build-Tools 35.0.0, `apksigner` 0.9, `zipalign` 35.0.0. Se marcan `build-only`; no se redistribuyen en el APK. El JDK Oracle es NFTC y el SDK/build-tools usan la licencia del Android SDK (no SPDX estándar): se representan con `LicenseRef-…` propio y se documenta su carácter build-only. El NDK incluye `NOTICE` Apache-2.0 en el SDK; no se copia al APK.
- **Comandos y resultado:** `python3 tools/sbom/generate_apk_sbom.py --check` → OK; `python3 tools/sbom/validate_apk_sbom.py --check` → OK; `python3 -m unittest discover -s tools/sbom -p 'test_*.py'` → **70 tests OK** (36 originales + 34 nuevos); el SBOM raíz y sus checks siguen OK.
- **Límites:** subconjunto propio no validado contra el esquema oficial CycloneDX/`cyclonedx-cli`; no es un SBOM de release ni una evaluación de vulnerabilidades; los hashes son de APKs de spike firmados con clave de desarrollo y no versionados; las licencias/avisos son una revisión preliminar de ingeniería, no un dictamen legal. Los avisos de terceros y el inventario de dependencias de S5 no se editaron en esta tarea; se dejan textos sugeridos en el informe al Lead y en `local/wave2-ffi/notes/packaging-notes.md`.

## 10. Riesgos, límites y decisiones abiertas

- **Firma:** solo desarrollo; no usar el keystore del spike para release. La firma v2-only es adecuada para `minSdk 24`, pero un cambio de `minSdk` o el requisito de v3/rotación exigiría revisar el esquema. La custodia del keystore de desarrollo es local y no está auditada para producción.
- **Reproducibilidad acotada:** misma máquina, worktree y versiones; no hay build reproducible cross-host ni en CI. Depende de `vcsInfo.include=false`; cualquier actualización de AGP/Kotlin/NDK/Rust puede cambiar hashes y requiere repetir la medición y regenerar la evidencia/SBOM. `SOURCE_DATE_EPOCH` no está demostrado como mecanismo.
- **VCS metadata:** si se elimina `vcsInfo.include=false`, el APK volverá a depender del estado de Git (en worktree `NO_SUPPORTED_VCS_FOUND`; en checkout/CI podría incrustar el SHA).
- **Tamaño:** el APK pesa ~1,16 MB (arm64) / ~1,02 MB (armv7); ~2 MB de DEX son `kotlin-stdlib` (10.307 clases) y `annotations`. No se aplicó R8/minify para aislar la reproducibilidad; un release real necesitará evaluación de tamaño, ofuscación y avisos de licencia embebidos. El tamaño no es una medición de release.
- **`arm64-v8a` en emulador:** solo emulador con perfil TV sobre imagen de teléfono; no TV real, ni Android TV, ni `armeabi-v7a` ejecutado. La carga nativa y la UI se verificaron; no se probaron D-pad, foco TV, ciclo de vida, rotación ni rendimiento.
- **SBOM:** perfil propio y no oficial; `LicenseRef-…` para JDK/SDK/build-tools; no incluye los textos completos de licencias; no es un SBOM de release; no hay análisis CVE/VEX. Los avisos de S5 (`dependency-inventory.md`, `third-party-notices.md`) siguen pendientes de integrar por su dueño.
- **Integración:** no se modificaron `scripts/check.sh`, CI, `docs/agents/*`, `CHANGELOG.md`, ADR-0007 ni el SBOM raíz; el Lead integra. La rama no lleva commits de este subagente (lo hace el Lead).
- **Decisión FFI:** este anexo no decide JNI vs UniFFI; el puente JNI de aquí es mínimo y deliberadamente no ergonómico (protocolo de texto), solo para medir empaquetado.

## No verificado

- Ejecución en TV real o Android TV (solo `emulator-5558`, Android 15/API 35, imagen de teléfono `google_apis` con perfil TV).
- Ejecución del APK `armeabi-v7a` en emulador/dispositivo de 32 bits (el emulador es arm64-only); solo se compiló, firmó e inspeccionó.
- Firma de release, custodia real de clave, Play App Signing, Play/F-Droid, publicación o actualización.
- Reproducibilidad entre hosts, sistemas operativos, rutas de checkout o versiones distintas de Gradle/AGP/Kotlin/NDK/Rust; y reproducibilidad con `vcsInfo.include` activado, minificación/R8, otro keystore u otros recursos/dependencias.
- Que `SOURCE_DATE_EPOCH` influya en AGP o en el APK (solo se fijó por higiene; no se varió).
- Dispositivo real con páginas de 16 KiB (solo se comprobó `zipalign -c -P 16 4` y offsets); Android <7 (fuera de `minSdk 24`); comportamiento en Android TV/LEANBACK real.
- Validación del SBOM contra el esquema oficial de CycloneDX 1.5 o `cyclonedx-cli`; revisión legal profesional de licencias/avisos; análisis de vulnerabilidades/CVE.
- Integración en CI, `./scripts/check.sh` completo (no se tocó código Rust del workspace; los tests de host del crate del spike se ejecutaron con `cargo test --offline`), revisión independiente y merge.

## 11. Reproducción paso a paso (resumen)

```bash
# 0) entorno y firma (solo desarrollo; secretos en local/)
source local/wave2-ffi/env.sh
source local/wave2-ffi/dev-signing/env.sh

# 1) dos builds limpios
PACKAGING_BUILD_LABEL=run1 ./spikes/packaging/build.sh --out local/wave2-ffi/artifacts/packaging/run1
PACKAGING_BUILD_LABEL=run2 ./spikes/packaging/build.sh --out local/wave2-ffi/artifacts/packaging/run2

# 2) comparación byte a byte y por entradas
python3 spikes/packaging/compare_runs.py \
  local/wave2-ffi/artifacts/packaging/run1 local/wave2-ffi/artifacts/packaging/run2

# 3) tests de host del crate Rust del spike
( cd spikes/packaging/rust && cargo test --offline )

# 4) inspección (ejemplo arm64; repetir con armeabi-v7a)
APK=local/wave2-ffi/artifacts/packaging/run2/tivirust-packaging-spike-arm64-v8a.apk
unzip -l "$APK"
"$ANDROID_HOME/build-tools/35.0.0/apksigner" verify --verbose --print-certs "$APK"
"$ANDROID_HOME/build-tools/35.0.0/zipalign" -c -v -P 16 4 "$APK"
apkanalyzer apk summary "$APK"
apkanalyzer manifest print "$APK"
apkanalyzer dex packages "$APK" | head

# 5) SBOM del APK/spike y tests (sin red, solo stdlib)
python3 tools/sbom/generate_apk_sbom.py --check
python3 tools/sbom/validate_apk_sbom.py --check
python3 -m unittest discover -s tools/sbom -p 'test_*.py'

# 6) SBOM raíz intacto
python3 tools/sbom/generate_sbom.py --check
python3 tools/sbom/validate_sbom.py --check

# 7) documentación
python3 scripts/check-docs.py
```

La evidencia local (ignorada por Git) está en `local/wave2-ffi/evidence/packaging/`; los APKs están en `local/wave2-ffi/artifacts/packaging/` (copia canónica de `run2`) y en `local/wave2-ffi/artifacts/packaging/run1/` y `run2/` (mismos bytes). El guion de build es [`spikes/packaging/build.sh`](../../spikes/packaging/build.sh), el README del spike [`spikes/packaging/README.md`](../../spikes/packaging/README.md) y el SBOM del APK [`docs/compliance/sbom/APK-SBOM.md`](../compliance/sbom/APK-SBOM.md).

`python3 scripts/check-docs.py` pasa en la verificación integrada de la sesión (2026-12-25), una vez publicado `spikes/ffi/uniffi/README.md`: OK, 61 ficheros Markdown y 947 enlaces relativos (el `local/…` no se versiona ni se enlaza).

## Documentos relacionados

- [SBOM del APK/spike y licencias](../compliance/sbom/APK-SBOM.md)
- [SBOM inicial del workspace](../compliance/sbom/README.md)
- [Registro de evidencia de artefactos APK](../compliance/sbom/apk-artifacts.json) · [Inventario del spike](../compliance/sbom/apk-spike-inventory.json) · [SBOM generado](../compliance/sbom/tivirust-apk-spike-sbom.cdx.json)
- [README del spike de empaquetado](../../spikes/packaging/README.md) · [build.sh](../../spikes/packaging/build.sh) · [compare_runs.py](../../spikes/packaging/compare_runs.py)
- [Tooling SBOM del APK](../../tools/sbom/apk_sbom_lib.py) · [generador](../../tools/sbom/generate_apk_sbom.py) · [validador](../../tools/sbom/validate_apk_sbom.py) · [tests](../../tools/sbom/test_apk_sbom.py)
- [ADR-0001: núcleo Rust-first y host Android](../adr/0001-rust-first-android-host.md)
- [Clean-room y procedencia](../clean-room.md) · [Licencia del proyecto](../../LICENSE)
