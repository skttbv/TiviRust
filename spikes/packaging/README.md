# Spike de empaquetado reproducible por ABI (AG-006)

App Android mínima (`dev.tivirust.spike.packaging`) + `cdylib` Rust que llama al parser real `tivirust-m3u`, empaquetada en **dos APKs separados por ABI** (`arm64-v8a` y `armeabi-v7a`), firmada solo para desarrollo y medida en dos builds limpios. La evidencia completa está en [`docs/spikes/packaging.md`](../../docs/spikes/packaging.md); el SBOM del APK, en [`docs/compliance/sbom/APK-SBOM.md`](../../docs/compliance/sbom/APK-SBOM.md).

> **Spike de laboratorio, no producto ni release.** Datos 100 % sintéticos (`.invalid`), UI de prueba, clave de desarrollo en `local/` (ignorada), sin publicación. No decide la frontera FFI (ADR-0007, Lead).

## Qué contiene

```text
spikes/packaging/
├── build.sh                 # limpia → Rust por ABI → Gradle (unsigned) → zipalign → apksigner → verifica
├── compare_runs.py          # comparación byte a byte y por entrada de dos directorios de build (stdlib)
├── fixtures/
│   ├── valid.invalid.m3u    # 4 canales, 2 grupos, nombre no ASCII, canal sin grupo
│   └── invalid.invalid.m3u  # #EXTINF sin URL en la línea 4
├── rust/                    # crate propio (workspace propio), cdylib + rlib, sin deps externas
│   ├── Cargo.toml, Cargo.lock
│   └── src/lib.rs           # summarize/error protocol + entrada JNI
│   └── src/jni_abi.rs       # subconjunto mínimo de la tabla JNINativeInterface (233 slots)
└── android/                 # Gradle 8.9 + AGP 8.7.3 + Kotlin 2.1.20, sin AndroidX
    ├── settings.gradle.kts, build.gradle.kts, gradle.properties
    └── app/build.gradle.kts, app/src/main/{AndroidManifest.xml, java/..., res/...}
```

Los binarios y salidas (`rust/target`, `android/.gradle`, `**/build`, `jniLibs`, `*.so`, `*.apk`) están en el `.gitignore` local y no se versionan. La app no declara permisos, no usa red ni almacenamiento y lee dos fixtures sintéticos de `assets/`.

## Requisitos y versiones

Se ejecuta desde el worktree de la sesión wave-2, con las cachés dentro de `local/`:

```bash
source local/wave2-ffi/env.sh
source local/wave2-ffi/dev-signing/env.sh   # solo desarrollo; keystore y contraseñas en local/
```

Versiones fijadas y observadas: Gradle 8.9, AGP 8.7.3, Kotlin 2.1.20, JDK 21.0.9 (Oracle), compileSdk/targetSdk 35, minSdk 24, Android SDK Build-Tools **35.0.0** (AGP, `zipalign`, `apksigner`, `aapt2`), NDK 27.1.12297006 (r27b), Rust/Cargo 1.98.1 con targets `aarch64-linux-android` y `armv7-linux-androideabi`, Python 3.10.2 para el tooling. El detalle y la evidencia están en [`docs/spikes/packaging.md`](../../docs/spikes/packaging.md).

La primera ejecución necesita red para que Gradle descargue AGP/Kotlin (caché en `local/gradle-home`). Cargo compila `--offline --locked` sin dependencias externas.

## Construir y reproducir

```bash
# build limpio (borra target/, build/, .gradle/, jniLibs y la salida; conserva cachés de dependencias)
PACKAGING_BUILD_LABEL=run1 ./spikes/packaging/build.sh \
  --out local/wave2-ffi/artifacts/packaging/run1

# segunda ejecución limpia
PACKAGING_BUILD_LABEL=run2 ./spikes/packaging/build.sh \
  --out local/wave2-ffi/artifacts/packaging/run2

# comparación byte a byte + por entradas (contenido, CRC, orden, timestamps)
python3 spikes/packaging/compare_runs.py \
  local/wave2-ffi/artifacts/packaging/run1 \
  local/wave2-ffi/artifacts/packaging/run2
```

Resultado real de las dos ejecuciones (2026-12-25, mismo host/worktree): APKs **idénticos byte a byte**; ver `local/wave2-ffi/evidence/packaging/reproducibility-run1-vs-run2.txt`. Los hashes vigentes están en [`docs/compliance/sbom/apk-artifacts.json`](../../docs/compliance/sbom/apk-artifacts.json) (no se copian aquí para que no queden obsoletos).

`build.sh` deja en el directorio de salida los APKs con nombres estables (`tivirust-packaging-spike-<abi>.apk`), los APKs sin firmar en `unsigned/`, `SHA256SUMS`, `build-info.txt` (tiempos, tamaños, hashes), `verify-<abi>.txt` y `zipalign-<abi>.txt`. Imprime pasos y tiempos. El directorio debe quedar bajo `local/` del worktree; el script lo rechaza si no.

### Por qué la firma se hace fuera de AGP

El `signingConfig` integrado de AGP con RSA 3072 produjo dos APKs de igual tamaño pero distinto SHA-256: los 338 bytes diferentes caían todos en el bloque de firma v2 (RSA-PSS aleatoria); el contenido ZIP era idéntico. Por eso el release de Gradle queda **sin firmar** y `build.sh` firma cada ABI con `apksigner` externo: RSA PKCS#1 v1.5, **v2-only** (`--v1-signing-enabled false --v2-signing-enabled true --v3-signing-enabled false --v4-signing-enabled false --min-sdk-version 24`), y verifica con `apksigner verify --verbose --print-certs` y `zipalign -c -P 16 4`. Con `minSdk 24` (Android 7+) v2 es suficiente; no se usan v1, v3 ni v4.

La firma es **solo de desarrollo**: keystore `local/wave2-ffi/dev-signing/tivirust-dev.jks` (RSA 3072, alias `tivirust-dev`), contraseñas solo en `local/`, pasadas a `apksigner` con `--ks-pass env:…`/`--key-pass env:…`. Nunca se versiona el keystore ni se usa esta clave para release.

### Reproducibilidad y estado de Git

`app/build.gradle.kts` fija `vcsInfo.include = false` en `release`: sin ello AGP puede incrustar `META-INF/version-control-info.textproto` (en este worktree, `generate_error_reason: NO_SUPPORTED_VCS_FOUND`; en un checkout/CI, el SHA del commit), y el APK cambiaría con cada commit. Con la opción desactivada la entrada no existe (16 entradas por APK).

La reproducibilidad byte a byte está verificada **en este host (macOS 27.2.1 arm64), este worktree y estas versiones**, con los APKs sin firmar de AGP y la firma externa RSA v2. No está garantizada entre hosts, sistemas operativos o versiones distintas de toolchain; no se probó que `SOURCE_DATE_EPOCH` (fijado por higiene) sea la causa del timestamp ZIP fijo `1981-01-01 01:01:02` de AGP. No se probó con `vcsInfo.include=true`, R8/minify, otro keystore, ni en CI.

## Contrato mínimo del spike (no es la frontera FFI de producto)

`NativeBridge.analyze(m3u: String): String` → símbolo JNI `Java_dev_tivirust_spike_packaging_NativeBridge_analyze`. Devuelve texto línea a línea:

```text
OK
channels=4
groups=2
first=Canal Ñandú — 24/7
first_group=Noticias
names=Canal Ñandú — 24/7 | Noticias 24h | Deportes X | Señal sin grupo
```

o, ante un error del parser:

```text
ERROR
line=4
kind=ExtInfWithoutUrl
message=line 4: missing stream URL after #EXTINF
```

`kind` es un nombre estable del `M3uErrorKind`; `line` y `message` salen de `tivirust-m3u`. La cadena Java se lee/escribe como UTF-16; los pánicos se capturan con `catch_unwind` y se devuelven como `ERROR`/`kind=Panic` (los fallos JNI, como `kind=JniError`). El único `unsafe` está en la frontera JNI. El objetivo es medir empaquetado, no ergonomía FFI; la comparación JNI vs UniFFI va en el ADR-0007. Tests de host: `cd spikes/packaging/rust && cargo test --offline` (7 tests).

## Inspección y emulador

```bash
APK=local/wave2-ffi/artifacts/packaging/run2/tivirust-packaging-spike-arm64-v8a.apk
unzip -l "$APK"
zipinfo -v "$APK"
apkanalyzer apk summary "$APK"
apkanalyzer manifest print "$APK"
apkanalyzer files list "$APK"
apkanalyzer dex packages "$APK"
"$ANDROID_HOME/build-tools/35.0.0/aapt2" dump badging "$APK"
"$ANDROID_HOME/build-tools/35.0.0/apksigner" verify --verbose --print-certs "$APK"
"$ANDROID_HOME/build-tools/35.0.0/zipalign" -c -v -P 16 4 "$APK"
```

Cada APK contiene **solo** la `.so` de su ABI; `arm64-v8a` se instaló y arrancó en `emulator-5558` (Android 15/API 35, `arm64-v8a` only, 1920×1080, 320 dpi, perfil TV sobre imagen de teléfono `google_apis`, **no TV real**). La UI mostró la salida Rust real y el error mapeado; sin crash. Evidencia en `local/wave2-ffi/evidence/packaging/emulator/`. El APK `armeabi-v7a` solo se compiló/inspeccionó: el emulador no tiene ABI de 32 bits (`ro.product.cpu.abilist32` vacío).

## SBOM del APK/spike

- Perfil propio `tivirust-apk-cdx-1.5-subset-v1` (separado del SBOM raíz, que no se modifica).
- Entradas versionadas: [`docs/compliance/sbom/apk-artifacts.json`](../../docs/compliance/sbom/apk-artifacts.json) y [`docs/compliance/sbom/apk-spike-inventory.json`](../../docs/compliance/sbom/apk-spike-inventory.json).
- Artefacto: [`docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json`](../../docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json).
- Doc de perfil, licencias y límites: [`docs/compliance/sbom/APK-SBOM.md`](../../docs/compliance/sbom/APK-SBOM.md).

```bash
python3 tools/sbom/generate_apk_sbom.py --check
python3 tools/sbom/validate_apk_sbom.py --check
python3 -m unittest discover -s tools/sbom -p 'test_*.py'
```

## Límites

No es app de producto ni release; no hay firma release, Play/F-Droid, TV real, `armeabi-v7a` en ejecución, reproducibilidad entre hosts ni SBOM validado contra el esquema oficial CycloneDX. No se tocó `Cargo.toml`/`Cargo.lock` raíz, `scripts/`, `.github/`, `docs/compliance/*.md` fuera de `docs/compliance/sbom/**`, ni `spikes/ffi/**`. La rama no lleva commits de este subagente (los integra el Lead).
