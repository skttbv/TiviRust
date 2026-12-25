# SBOM del APK del spike de empaquetado y avisos de sus dependencias

- **Estado:** anexo de evidencia de un **spike** de Fase 0 (AG-006 / SBOM-D1). **No es el SBOM de release de TiviRust** ni una evaluación de vulnerabilidades ni un dictamen legal.
- **Fecha de evidencia:** 2026-12-25.
- **Integración de compliance:** 2026-12-25 (reconciliación con el inventario y los avisos de los spikes; el SBOM y la evidencia del APK no cambian).
- **Continuación de Fase 0:** 2026-12-25 (ADR-0007 aceptado y ruleset `Proteger main` configurado; no cambian este SBOM del spike ni el SBOM raíz; el gate de Fase 0 sigue abierto).
- **Perfil propio:** `tivirust-apk-cdx-1.5-subset-v1`, distinto del perfil raíz `tivirust-cdx-1.5-subset-v1`.
- **Ámbito:** APKs del spike `dev.tivirust.spike.packaging` (`arm64-v8a` y `armeabi-v7a`), sus componentes de runtime y las herramientas de build fijadas. No cubre la futura app Android de producto, Media3, FFmpeg, assets, ni el SBOM del workspace Cargo (que sigue en [`tivirust-sbom.cdx.json`](tivirust-sbom.cdx.json) y [`README.md`](README.md), sin cambios).
- **Relación con AG-006:** el empaquetado, la firma y la reproducibilidad se documentan en [`docs/spikes/packaging.md`](../../spikes/packaging.md). Este documento cubre el inventario, los hashes, las licencias/avisos y los límites del SBOM del APK/spike.

> **Límite de confianza.** Es un **subconjunto documentado de CycloneDX 1.5 JSON con perfil propio**, **no** validado contra el esquema JSON oficial de CycloneDX ni con `cyclonedx-cli` u otra herramienta de referencia. No se declara conformidad plena con CycloneDX ni certificación de ningún tipo. Los hashes son de **APKs de spike firmados con clave de desarrollo**, que **no se versionan en Git**; la evidencia versionada es la instantánea [`apk-artifacts.json`](apk-artifacts.json), no los binarios. La revisión de licencias es preliminar de ingeniería y no sustituye a [`../dependency-inventory.md`](../dependency-inventory.md) ni a [`../third-party-notices.md`](../third-party-notices.md). La integración de la ola 2 (2026-12-25) añadió el inventario y los avisos de los componentes de los spikes en `dependency-inventory.md` §4A y `third-party-notices.md` §1A; este anexo sigue siendo el SBOM del APK del spike de empaquetado y **no es un aviso de release**.

## 1. Ficheros

| Fichero | Papel |
|---|---|
| [`apk-artifacts.json`](apk-artifacts.json) | **Entrada de evidencia versionada.** Instantánea de los builds reales: nombres, ABIs, tamaños, SHA-256 de APKs firmados y sin firmar, hashes de `.so` y `classes.dex`, firma, inventario DEX, reproducibilidad y rutas de evidencia. Escrita desde las salidas reales de `run1`/`run2` (no generada por un build automático). |
| [`apk-spike-inventory.json`](apk-spike-inventory.json) | **Entrada de inventario versionada.** Componentes de runtime, herramientas build-only y relaciones de dependencia declarados. |
| [`tivirust-apk-spike-sbom.cdx.json`](tivirust-apk-spike-sbom.cdx.json) | Artefacto generado (JSON UTF-8, salto de línea final). |
| [`generate_apk_sbom.py`](../../../tools/sbom/generate_apk_sbom.py) | Generador determinista y `--check`. |
| [`validate_apk_sbom.py`](../../../tools/sbom/validate_apk_sbom.py) | Validador estructural, semántico, de frescura y de contenido prohibido. |
| [`apk_sbom_lib.py`](../../../tools/sbom/apk_sbom_lib.py) | Modelo, validación de entradas, cruces con el repositorio, serial y ensamblado canónico. |
| [`test_apk_sbom.py`](../../../tools/sbom/test_apk_sbom.py) | 34 tests nuevos del generador/validador (se suman a los 36 existentes). |
| [`README.md`](README.md) | SBOM raíz del workspace; el artefacto raíz `tivirust-sbom.cdx.json` no cambia (incluye un puntero a este anexo y la nota de integración). |
| [`docs/spikes/packaging.md`](../../spikes/packaging.md) | Evidencia de empaquetado, firma, reproducibilidad e inspección. |
| [`spikes/packaging/README.md`](../../../spikes/packaging/README.md) | Cómo reproducir el spike. |

Evidencia local (ignorada por Git, no enlazable): `local/wave2-ffi/artifacts/packaging/run1/`, `run2/` (APKs, `SHA256SUMS`, `build-info.txt`, APKs sin firmar) y `local/wave2-ffi/evidence/packaging/` (`inspect/<abi>/`, `emulator/`, logs y comparaciones).

## 2. Perfil `tivirust-apk-cdx-1.5-subset-v1`

El documento tiene la forma general de CycloneDX 1.5 (`bomFormat`, `specVersion`, `serialNumber`, `version`, `metadata`, `components`, `dependencies`), restringida a este perfil:

| Campo | Contenido |
|---|---|
| `bomFormat` / `specVersion` | `"CycloneDX"` / `"1.5"`. |
| `serialNumber` | `urn:uuid` de UUIDv5 (RFC 4122) determinista: `uuid.uuid5(uuid.NAMESPACE_URL, profile + "\\n" + generador + "\\n" + "apk-artifacts:" + sha256(apk-artifacts.json) + "\\n" + "apk-inventory:" + sha256(apk-spike-inventory.json))`. No es aleatorio ni depende del reloj; cambia si cambian las entradas o el generador. |
| `version` | `1` (entero fijo del artefacto; no es la versión de la app). |
| `metadata.tools.components` | **13 herramientas build-only** (Gradle 8.9, AGP 8.7.3, Kotlin Gradle Plugin 2.1.20, Oracle JDK 21.0.9, NDK 27.1.12297006, rustc/cargo 1.98.1, targets Rust, Android Platform 35, Build-Tools 35.0.0, apksigner 0.9, zipalign 35.0.0). Cada una con `type`, `name`, `version`, `description`, `licenses`, `purl` opcional y propiedades `tivirust:sbom:scope=build-only`, `tivirust:sbom:tool:role` y `tivirust:sbom:tool:version-source`. No están en `components` ni en el APK. |
| `metadata.component` | Componente raíz de la app del spike: `type: "application"`, `bom-ref: "spike:tivirust-packaging-app"`, `name: "tivirust-packaging-spike"`, `version: "0.1.0-spike"`, `licenses: [{"expression": "GPL-3.0-or-later"}]`, propiedades `scope=spike`, `spike=true`, `not-for-release=true`, `application-id`, `version-code`. |
| `metadata.properties` | `tivirust:sbom:profile`, `scope=spike-apk`, SHA-256 de las dos entradas (`tivirust:sbom:input:apk-artifacts:sha256`, `tivirust:sbom:input:apk-inventory:sha256`), `tivirust:sbom:reproducibility:byte-identical=true`, `…:builds=run1,run2`, `tivirust:sbom:artifacts-versioned=false`, `tivirust:sbom:not-for-release=true`. |
| `components` | 12 componentes ordenados por `bom-ref`: **2 APKs** (`type: "file"`, `hashes` SHA-256, `properties` con ABI, bytes, build seleccionado, esquema de firma, huella del certificado, evidencia y `not-for-release`) y **10 de runtime** (`type: "library"`, `licenses`, `purl` cuando aplica, `hashes` en las `.so`, `properties` con `scope=runtime`, rol, forma de empaquetado, evidencia y ruta de fuente o ABI). |
| `dependencies` | 13 entradas ordenadas por `ref` (raíz + 12 componentes) y `dependsOn` ordenado; 14 aristas. La raíz apunta a los dos APKs; cada APK a su host Kotlin y a su `.so`; el host a `kotlin-stdlib`; `kotlin-stdlib` a `annotations`; cada `.so` al crate Rust del spike y a su `rust-std`; el crate a `tivirust-m3u`; y `tivirust-m3u` a `tivirust-core`. |

**Campos deliberadamente excluidos:** `timestamp` y cualquier fecha/hora; `commit`, `gitHead`, rama o `revision`; `lifecycles`, `authors`, `supplier`, `manufacture`, `externalReferences`, `evidence`, `vulnerabilities`, `services`, `compositions`, `annotations`, `signature`. Tampoco se incluyen rutas absolutas ni `file://`. El generador y el validador fallan si aparecen claves prohibidas, fechas ISO o rutas locales. La ausencia de `timestamp` es intencionada.

**No es un perfil oficial:** el subconjunto no se ha contrastado con `bom-1.5.schema.json` ni con `cyclonedx-cli`. Algunas expresiones de licencia de herramientas build-only usan `LicenseRef-…` (ver sección 5), que es sintaxis SPDX válida pero no una licencia SPDX estándar; por eso se marcan como build-only y se explican aparte.

## 3. Política de artefactos, hashes y reproducibilidad

- **Los APKs no se versionan.** El repositorio solo guarda `apk-artifacts.json` con la foto de los builds reales y las rutas de la evidencia local. Un clon limpio no tiene los APKs; `--check` no los necesita.
- **Build seleccionado:** `run2`; `run1` se conserva como comparación. Ambos builds limpios (`spikes/packaging/build.sh`) produjeron **bytes idénticos** en los APKs firmados y sin firmar de ambos ABIs: `byte_identical=true`, `signed_apk_identical=true`, `unsigned_apk_identical=true`, `builds_compared=["run1","run2"]`. Evidencia: `local/wave2-ffi/evidence/packaging/reproducibility-run1-vs-run2.txt` y `SHA256SUMS-run*`.
- **Ámbito de la reproducibilidad:** mismo host (macOS 27.2.1 arm64), mismo worktree, mismas versiones fijadas y misma clave de desarrollo; los builds limpios borran productos de proyecto y `target/` pero conservan las cachés de dependencias. **No** se verificó entre hosts, sistemas operativos, versiones de toolchain o checkouts; **no** se verificó con `vcsInfo.include=true` (se desactivó para no depender de Git), R8/minify ni otro keystore. La reproducibilidad byte a byte **no** debe extrapolarse a un release. Ver [`docs/spikes/packaging.md`](../../spikes/packaging.md) §6 y §10.
- **Hashes:** todos son SHA-256 reales, en minúsculas, calculados sobre los APKs firmados de `run2` (también se registran los hashes de los APKs sin firmar de `run1`/`run2` en `builds[].unsigned`), sobre la `.so` empaquetada de cada ABI y sobre `classes.dex`. `apk-artifacts.json` también registra el tamaño y el hash de la `.so` y del DEX para poder cotejar el contenido real del APK; el generador exige que `artifacts[*].native_library`, `artifacts[*].classes_dex` y `artifacts[*].entry_count` coincidan con `inspection`.
- **Qué se verificó en el APK real (no solo en el manifiesto):** `unzip -l`, `zipinfo -v`, `aapt2 dump badging`, `apkanalyzer apk summary/file-size/manifest print/files list/dex list/dex packages`, `apksigner verify --verbose --print-certs`, `zipalign -c -P 16 4`, `readelf` de la `.so` y `unzip -p` de los metadatos. El inventario DEX de `apk-artifacts.json` (`inspection.dex_packages` y `dex_total_declared_classes=10351`) proviene de `apkanalyzer dex packages`; el generador comprueba que los paquetes esperados y sus recuentos estén presentes y sean coherentes. Detalle en [`docs/spikes/packaging.md`](../../spikes/packaging.md) §7.
- **Artefactos con hash:** `arm64-v8a` 1.160.475 B `2d10abdb5d367c98e9c94921f0d5e6c9ee53333925e051993445d685dd73de27`; `armeabi-v7a` 1.017.117 B `b33f731fde15e27fb48b4e58cb651d942489e3426fbc513376bb4aabdf9a6c45`. La evidencia y los tamaños de los APKs sin firmar están en `apk-artifacts.json` (`builds`) y en `local/wave2-ffi/evidence/packaging/SHA256SUMS-*`.

## 4. Componentes de runtime (entran en el APK)

Inventario derivado del DEX, del contenido del APK y de `spikes/packaging/rust/Cargo.lock`; no se listan dependencias «por si acaso». El grafo de `dependencies` sigue estas relaciones.

| Componente (`bom-ref`) | Versión | Licencia SPDX | Origen / fuente | Dónde está en el APK | Evidencia |
|---|---|---|---|---|---|
| `spike:tivirust-packaging-android-host` | `0.1.0-spike` | `GPL-3.0-or-later` | `spikes/packaging/android` (código propio) | `classes.dex`, paquete `dev.tivirust.spike.packaging` (21 clases) | `apkanalyzer dex packages`; `unzip -l` |
| `spike:tivirust-packaging-rust-crate` | `0.1.0` | `GPL-3.0-or-later` | `spikes/packaging/rust` (código propio) | enlazado estáticamente en la `.so` | `Cargo.lock` del spike (3 paquetes locales); `readelf` |
| `spike:tivirust-packaging-native-arm64-v8a` | `0.1.0` | `GPL-3.0-or-later` | código propio del spike | `lib/arm64-v8a/libtivirust_packaging_spike.so` (516.608 B; SHA-256 `16c3fb07…d5f3`) | `unzip -p`, `readelf -h -n -d`, `apksigner` |
| `spike:tivirust-packaging-native-armeabi-v7a` | `0.1.0` | `GPL-3.0-or-later` | código propio del spike | `lib/armeabi-v7a/libtivirust_packaging_spike.so` (372.992 B; SHA-256 `a0aef76c…d3a0`) | ídem (ELF32 ARM; **no ejecutada**) |
| `pkg:cargo/tivirust-m3u@0.1.0` | `0.1.0` | `GPL-3.0-or-later` | `crates/tivirust-m3u` (dependencia por path del workspace) | enlazado estáticamente en ambas `.so` | `Cargo.lock`; fuentes del workspace |
| `pkg:cargo/tivirust-core@0.1.0` | `0.1.0` | `GPL-3.0-or-later` | `crates/tivirust-core` (dependencia por path de `tivirust-m3u`) | enlazado estáticamente en ambas `.so` | `Cargo.lock`; fuentes del workspace |
| `pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20` | `2.1.20` | `Apache-2.0` | Maven Central `org.jetbrains.kotlin:kotlin-stdlib:2.1.20` | DEX, paquete `kotlin` (10.307 clases) + recursos `kotlin/**/*.kotlin_builtins` | `releaseRuntimeClasspath`; `apkanalyzer dex packages`; `unzip -l` |
| `pkg:maven/org.jetbrains/annotations@13.0` | `13.0` | `Apache-2.0` | Maven Central `org.jetbrains:annotations:13.0` (dependencia compile de `kotlin-stdlib`) | DEX: `org.jetbrains.annotations` (5 clases) + `org.intellij.lang.annotations` (18 clases) | `releaseRuntimeClasspath`; `apkanalyzer dex packages` |
| `spike:rust-std-aarch64-linux-android` | `1.98.1` | `MIT OR Apache-2.0` | toolchain Rust 1.98.1, target `aarch64-linux-android` | estático en la `.so` arm64 | `rustc --version`; `rustup target list --installed`; `Cargo.lock` sin deps externas |
| `spike:rust-std-armv7-linux-androideabi` | `1.98.1` | `MIT OR Apache-2.0` | toolchain Rust 1.98.1, target `armv7-linux-androideabi` | estático en la `.so` armv7 | ídem |

Datos del DEX (`apkanalyzer dex packages`, idéntico en ambos ABIs): `dev.tivirust.spike.packaging` 21 clases / 2.395 B; `kotlin` 10.307 clases / 920.859 B; `org.jetbrains.annotations` 5 clases; `org.intellij.lang.annotations` 18 clases; total de clases declaradas 10.351. La línea `<TOTAL>` de la herramienta reporta métodos/bytes agregados que no coinciden con la suma de clases (ver la nota en [`docs/spikes/packaging.md`](../../spikes/packaging.md) §7.2); por eso el SBOM usa los recuentos de clases declaradas y los hashes, no el agregado de métodos.

**Lo que NO está en el APK** (comprobado con `unzip -l` y `apkanalyzer dex packages`): AndroidX, JNA, Media3/ExoPlayer, Compose, `kotlinx`, bibliotecas de red/JSON, `kotlin-stdlib-common`/`-jdk7`/`-jdk8` como artefactos con clases propias (Kotlin 2.1.20 ya las integra/relocaliza en `kotlin-stdlib`), el Kotlin Gradle Plugin, AGP, Gradle, JDK, NDK, Rust toolchain ni el `tivirust-core`/`tivirust-m3u` como JAR/DEX (van dentro de la `.so`). `kotlin-tooling-metadata.json` (624 B) y `META-INF/com/android/build/gradle/app-metadata.properties` (56 B) son metadatos de herramientas de build incluidos por AGP/Kotlin en el APK; se documentan como evidencia y no como componentes de runtime separados. `kotlin/**/*.kotlin_builtins` son recursos de `kotlin-stdlib`. Los dos fixtures `.m3u` de `assets/` son datos sintéticos propios del spike, no componentes de terceros.

## 5. Herramientas de build (build-only, fuera del APK)

Se listan en `metadata.tools.components` con `tivirust:sbom:scope=build-only`; **no** se redistribuyen en el APK.

| Rol | Herramienta | Versión | Licencia (expresión usada) | Notas de verificación |
|---|---|---|---|---|
| `gradle` | Gradle | 8.9 | `Apache-2.0` | `$GRADLE_DIST/bin/gradle --version` |
| `android-gradle-plugin` | Android Gradle Plugin | 8.7.3 | `Apache-2.0` | pin en `build.gradle.kts`; `app-metadata.properties` del APK |
| `kotlin-gradle-plugin` | Kotlin Gradle Plugin | 2.1.20 | `Apache-2.0` | pin; `kotlin-tooling-metadata.json` del APK |
| `jdk` | Oracle JDK | 21.0.9 | `LicenseRef-Oracle-JDK-NFTC` | `java -version` (Oracle Corporation); `$JAVA_HOME/legal/java.base/LICENSE` = Oracle No-Fee Terms and Conditions (NFTC) |
| `android-ndk` | Android NDK r27b | 27.1.12297006 | `Apache-2.0` | `$ANDROID_NDK_HOME/source.properties`; `NOTICE` Apache-2.0 en el SDK |
| `rustc` / `cargo` | Rust | 1.98.1 | `MIT OR Apache-2.0` | `rustc --version`, `cargo --version` |
| `rust-target-*` | Rust std (`aarch64-linux-android`, `armv7-linux-androideabi`) | 1.98.1 | `MIT OR Apache-2.0` | `rustup target list --installed` |
| `android-platform` | Android SDK Platform 35 | 35 | `LicenseRef-Android-SDK` | `platforms/android-35`; `compileSdk = 35` |
| `android-build-tools` | Android SDK Build-Tools | 35.0.0 | `LicenseRef-Android-SDK` | `build-tools/35.0.0/source.properties`; `buildToolsVersion = "35.0.0"` |
| `apksigner` | apksigner | 0.9 (build-tools 35.0.0) | `LicenseRef-Android-SDK` | `apksigner --version` → `0.9`; binario en `build-tools/35.0.0` |
| `zipalign` | zipalign | 35.0.0 | `LicenseRef-Android-SDK` | `build-tools/35.0.0/zipalign` |

`LicenseRef-Oracle-JDK-NFTC` y `LicenseRef-Android-SDK` son expresiones **propias** para herramientas build-only cuya licencia no tiene un identificador SPDX estándar (Oracle NFTC; Android SDK License). No se redistribuyen en el APK; para releases habría que revisar su uso y los avisos aplicables con el owner/compliance. El NDK y su toolchain incluyen componentes LLVM/AOSP con sus propios `NOTICE` en el SDK; aquí se resume la licencia del paquete NDK (Apache-2.0) y se marca build-only.

## 6. Licencias, obligaciones y avisos (resumen preliminar)

> No es asesoría legal. Es una revisión de ingeniería para decidir qué avisos hay que conservar y qué debe revisar compliance/owner antes de un release.

- **Código propio del proyecto (`GPL-3.0-or-later`):** host Kotlin, crate Rust del spike, `.so` y `tivirust-m3u`/`tivirust-core`. Al distribuir un APK con GPL-3.0-or-later hay que ofrecer el código fuente correspondiente y conservar la licencia (`LICENSE`); en este spike no hay release. La app del spike no embebe el texto de la licencia; es un límite aceptado de laboratorio.
- **`kotlin-stdlib` 2.1.20 y `annotations` 13.0 (Apache-2.0):** Apache-2.0 exige conservar el aviso de copyright/licencia y el `NOTICE` si existe, e indicar cambios si se modifican. El APK del spike **no** incluye hoy los textos de licencia/NOTICE de estos artefactos (`unzip -l` no muestra `META-INF/LICENSE`). Antes de un release, el recipiente debe incluir los avisos (por ejemplo, pantalla «Acerca de / Licencias» y/o fichero de avisos). La integración ya lista `kotlin-stdlib` y `annotations` con su versión, fuente Maven Central y licencia Apache-2.0 en [`../dependency-inventory.md` §4A.7](../dependency-inventory.md#4a7-empaquetado-spike-con-sbom-propio) y [`../third-party-notices.md` §1A](../third-party-notices.md#1a-spikes-de-la-ola-2-no-producto-componentes-de-terceros-y-obligaciones-2026-12-25); sigue pendiente incluirlos en un APK de producto/release. Son compatibles con GPL-3.0-or-later.
- **Rust std `1.98.1` (`MIT OR Apache-2.0`):** se enlaza estáticamente en la `.so`; si se distribuye, conservar los avisos MIT/Apache aplicables (el proyecto puede elegir una de las dos licencias; el toolchain y `rust-std` se distribuyen bajo MIT OR Apache-2.0). No hay texto embebido en el APK; entra en los avisos de release.
- **Dependencias Rust:** el `Cargo.lock` del spike solo contiene los tres paquetes locales; no hay crates de terceros en la `.so`. Por tanto no hay avisos Rust externos nuevos que añadir por este spike.
- **Herramientas build-only (Gradle, AGP, Kotlin Gradle Plugin, NDK, Android SDK/build-tools, JDK):** no se redistribuyen en el APK. Se documentan para trazabilidad de la build; su licencia (Apache-2.0, NFTC, Android SDK License) no se convierte en obligación de distribución del APK por el mero uso como herramienta, pero cualquier redistribución del toolchain o de sus binarios sí requiere revisión. No se han copiado `NOTICE` del SDK al APK.
- **Avisos/inventario de la integración (resuelto el 2026-12-25):** la integración añadió `kotlin-stdlib` 2.1.20 y `annotations` 13.0 (runtime APK, Apache-2.0), la nota de `Rust std` (MIT OR Apache-2.0) y las herramientas build-only (Gradle 8.9, AGP 8.7.3, Kotlin 2.1.20, JDK 21.0.9 Oracle NFTC, NDK 27.1.12297006, Rust 1.98.1, Android Platform/Build-Tools 35.0.0) en [`../dependency-inventory.md` §4A.7](../dependency-inventory.md#4a7-empaquetado-spike-con-sbom-propio) y [`../third-party-notices.md` §1A](../third-party-notices.md#1a-spikes-de-la-ola-2-no-producto-componentes-de-terceros-y-obligaciones-2026-12-25). **Sigue pendiente** incluir los textos de licencia en un APK de producto/release y revisar la distribución del JDK/SDK; los APKs del spike no se versionan y no son release.

Coherencia con AGENTS.md: Apache-2.0, MIT y GPL-3.0-or-later son compatibles con GPL-3.0-or-later; no se añadió JNA, AndroidX, Media3 ni ninguna dependencia de runtime no justificada. `annotations` 13.0 entra de forma transitiva desde `kotlin-stdlib`; es Apache-2.0 y ya aparece en el DEX real.

## 7. Comandos y resultados

Todos los comandos se ejecutan desde la raíz del repositorio, sin red, con Python 3.10.2 y solo la biblioteca estándar:

```bash
# regenerar (escritura determinista; no editar el JSON a mano)
python3 tools/sbom/generate_apk_sbom.py

# comprobar frescura byte a byte sin escribir
python3 tools/sbom/generate_apk_sbom.py --check

# validar estructura, valores, hashes, grafo, serial, contenido prohibido y frescura
python3 tools/sbom/validate_apk_sbom.py --check

# suite completa (36 tests originales + 34 nuevos)
python3 -m unittest discover -s tools/sbom -p 'test_*.py'

# SBOM raíz intacto
python3 tools/sbom/generate_sbom.py --check
python3 tools/sbom/validate_sbom.py --check
```

**CI (integración 2026-12-25):** el Lead amplió el job `sbom` (`SBOM`) de `.github/workflows/ci.yml` para ejecutar los tests de `tools/sbom` (70), `validate_sbom.py --check`, `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check`; también actualizó `scripts/README.md`, `docs/development.md`, `docs/agents/workflow.md` y `scripts/tests/test_ci_workflow.py`. Esa cobertura ampliada se ejecutó en verde en el PR #28 (run `51840478446`, commit `d7b8373`); no se atribuye a S5/S8. La ejecución anterior del workflow (PR #24, run `51762577936`) solo cubría en el job `sbom` el `validate_sbom.py --check` del SBOM raíz. **Continuación (2026-12-25, CONT-06):** el ruleset `Proteger main` quedó **configurado** y exige PR + los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; 0 aprobaciones obligatorias por maintainer único (la revisión independiente sigue siendo requisito de proceso); sin bypass; el owner puede modificarlo. El gate de Fase 0 no está cerrado (#29/AG-011) y no hay release.

Resultados reales de la instantánea (2026-12-25):

```text
python3 tools/sbom/generate_apk_sbom.py
Wrote docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json (sha256 45e964fa4422025076bcd5aa19fff38364c6286a359658542b37201afed422c4; 28805 bytes; 12 components; 13 build-only tools; 14 dependency edge(s)).

python3 tools/sbom/generate_apk_sbom.py --check
OK: APK SBOM is up to date (docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json; sha256 45e964fa4422025076bcd5aa19fff38364c6286a359658542b37201afed422c4; 28805 bytes; 12 components; 13 build-only tools; 14 dependency edge(s)).

python3 tools/sbom/validate_apk_sbom.py --check
OK: APK SBOM validation passed (byte-identical to generated output) (docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json; sha256 45e964fa4422025076bcd5aa19fff38364c6286a359658542b37201afed422c4; 28805 bytes; 12 components; 13 build-only tools; 14 dependency edge(s)).

python3 -m unittest discover -s tools/sbom -p 'test_*.py'
Ran 70 tests in 0.392s
OK

python3 tools/sbom/generate_sbom.py --check
OK: SBOM is up to date (docs/compliance/sbom/tivirust-sbom.cdx.json; sha256 c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6; 2916 bytes; 2 components; 1 dependency edge(s)).
```

- `tivirust-apk-spike-sbom.cdx.json`: 28.805 B; SHA-256 `45e964fa4422025076bcd5aa19fff38364c6286a359658542b37201afed422c4`; `serialNumber` `urn:uuid:f6b7e212-f208-51bd-b1c3-e836926ecfc2`; 12 componentes, 13 herramientas, 14 aristas.
- Entradas: `apk-artifacts.json` SHA-256 `db93af265302391bfe8d0fbd1c5bbbdce1f48019a7aecbb46450649adb690591`; `apk-spike-inventory.json` SHA-256 `c264f10e7d5f97171b1f59a377e259e211c31495e4126dbb6c407a8af1960107`.
- **36 tests originales** (`test_sbom.py`) siguen pasando; **34 nuevos** (`test_apk_sbom.py`) cubren determinismo, `--check`, generación doble, manipulación del artefacto, hashes/tamaños/ABIs, componentes y licencias, herramientas build-only, grafo, serial, entradas malformadas/duplicadas, validación de las entradas, cambio de serial al cambiar el inventario y no regresión del SBOM raíz. Total 70.
- `python3 scripts/check-docs.py` pasó en la verificación integrada de la sesión (2026-12-25), una vez publicado el README de la variante UniFFI: OK, 61 ficheros Markdown y 947 enlaces relativos. En la reconciliación de integración (2026-12-25): `OK: 71 ficheros Markdown, 1641 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.` En la continuación (2026-12-25, con los planes nuevos): `OK: 74 ficheros Markdown, 1919 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.` Este documento, `docs/spikes/packaging.md`, `spikes/packaging/README.md` y `docs/compliance/sbom/README.md` no tienen enlaces rotos.

El validador comprueba, entre otras cosas: JSON UTF-8 estricto sin claves duplicadas; claves y orden de primer nivel; `bomFormat`/`specVersion`/`version`; `serialNumber` UUIDv5 y su valor derivado de las entradas; `metadata.tools.components` con 13 roles/versiones/licencias/scope build-only; componente raíz; propiedades de `metadata`; 12 componentes con tipos, `bom-ref` únicos y ordenados, licencias SPDX, `purl`, hashes de APK contra `apk-artifacts.json`, hashes de `.so`, ABI, scope runtime/artifact; 13 entradas de dependencias con referencias resueltas, orden y grafo exacto; escaneo de claves prohibidas (timestamp, commit, etc.) y de rutas absolutas/fechas ISO/`file://`; y con `--check`, igualdad byte a byte con la salida del generador.

## 8. Límites y «no verificado»

- **Perfil propio, no estándar validado.** No se contrastó con `bom-1.5.schema.json` ni `cyclonedx-cli`; no se afirma conformidad plena con CycloneDX 1.5. El perfil es restrictivo y fail-closed: rechaza dependencias/campos no previstos en lugar de omitirlos.
- **No es un SBOM de release ni de la app futura.** Cubre solo el spike de empaquetado (`dev.tivirust.spike.packaging`), sus APKs de desarrollo y sus componentes reales. No incluye Media3, FFmpeg, la app de producto, assets definitivos, otras dependencias, ni el SBOM del workspace Cargo (que sigue aparte). Los APKs no se versionan; su hash es el de una build local reproducible en este host, no una atestación de release.
- **No es evaluación de seguridad:** sin CVE/VEX, sin hashes de firma/atestaciones, sin SLSA. El análisis de riesgos de la firma de desarrollo y del keystore está en [`docs/spikes/packaging.md`](../../spikes/packaging.md) §4 y §10.
- **Licencias:** resumen preliminar de ingeniería, no dictamen legal; las obligaciones Apache-2.0/MIT de avisos no están completamente satisfechas en el APK del spike (no embebe textos) y deben resolverse antes de un release; `LicenseRef-…` para JDK/SDK es una representación propia de herramientas build-only. [`../dependency-inventory.md`](../dependency-inventory.md) y [`../third-party-notices.md`](../third-party-notices.md) fueron actualizados en la integración (2026-12-25) con el inventario y los avisos de los spikes; siguen sin ser avisos de release.
- **Reproducibilidad:** solo misma máquina/worktree/versiones/clave; no cross-host ni CI; no con `vcsInfo.include=true`; no con R8/minify; no se demostró el papel de `SOURCE_DATE_EPOCH`. Los hashes del SBOM cambiarían si cambia cualquier entrada o el generador; `--check` lo detecta.
- **Evidencia:** la instantánea `apk-artifacts.json` es editable a mano (como los manifiestos); el generador la cruza con `Cargo.toml`/`Cargo.lock`/Gradle y con la coherencia interna, pero **no puede recalcular los hashes de los APKs** porque los APKs no están versionados. La integridad de los hashes se apoya en la evidencia local y en la reproducibilidad documentada; una revisión independiente debería rehacer el build y comparar.
- **No verificado:** ejecución `armeabi-v7a`, TV real, firma release/Play/F-Droid, `cyclonedx-cli`, CI, revisión legal y revisión independiente.

## 9. Cuándo y cómo actualizar

Disparadores: cualquier cambio en `spikes/packaging/**`, en las versiones fijadas, en el keystore de desarrollo, en `apk-artifacts.json`/`apk-spike-inventory.json`, en el generador/perfil o en las entradas de dependencias reales.

1. Rehacer los **dos builds limpios** con `spikes/packaging/build.sh` y comparar (`compare_runs.py`). No actualizar hashes sin builds reales.
2. Actualizar `apk-artifacts.json` desde las salidas reales (`SHA256SUMS`, `build-info.txt`, `inspect/<abi>/`): hashes, tamaños, tiempos, DEX, `.so`, firma, reproducibilidad. Si cambia el inventario (por ejemplo, una dependencia nueva que aparezca en el DEX), actualizar `apk-spike-inventory.json`, `apk_sbom_lib.py` (roles/versiones esperadas) y la documentación de licencias/avisos.
3. Regenerar con `python3 tools/sbom/generate_apk_sbom.py`; **no editar el JSON a mano**.
4. Pasar `generate_apk_sbom.py --check`, `validate_apk_sbom.py --check`, la suite completa, los checks del SBOM raíz y `python3 scripts/check-docs.py`.
5. Revisar el diff del SBOM: solo deben cambiar hashes, serial, tamaños y componentes/versiones justificados. Un componente inesperado (p. ej. JNA o AndroidX) es un fallo de revisión.
6. Coordinar con compliance la actualización de `dependency-inventory.md`/`third-party-notices.md` y, cuando exista app de producto, con AG-006 para el SBOM de release (reutilizando o extendiendo este perfil).
   **Integración (2026-12-25):** la actualización de inventario/avisos ya está hecha (secciones 4A y 1A enlazadas arriba); el SBOM de release de la app de producto sigue pendiente y no se cubre con este perfil de spike. **Continuación:** ADR-0007 (UniFFI/JNA) queda aceptado para Fase 1, sin implementar; no añade dependencias a este APK de packaging (sigue sin JNA/AndroidX/Media3) ni cambia este perfil. Antes de un release de producto siguen pendientes la revisión legal (`GOV-04`), los avisos completos y la validación en TV real (#29/AG-011).

## Documentos relacionados

- [Evidencia de empaquetado, firma y reproducibilidad](../../spikes/packaging.md)
- [README del spike](../../../spikes/packaging/README.md) · [build.sh](../../../spikes/packaging/build.sh) · [compare_runs.py](../../../spikes/packaging/compare_runs.py)
- [SBOM inicial del workspace](README.md) · [tivirust-sbom.cdx.json](tivirust-sbom.cdx.json)
- [Entrada de evidencia de artefactos](apk-artifacts.json) · [Inventario del spike](apk-spike-inventory.json) · [SBOM del APK](tivirust-apk-spike-sbom.cdx.json)
- [Generador](../../../tools/sbom/generate_apk_sbom.py) · [Validador](../../../tools/sbom/validate_apk_sbom.py) · [Librería del perfil](../../../tools/sbom/apk_sbom_lib.py) · [Tests](../../../tools/sbom/test_apk_sbom.py)
- [Inventario de dependencias](../dependency-inventory.md) · [Avisos de terceros](../third-party-notices.md)
- [Decisiones de continuación de Fase 0 (2026-12-25)](../../decisions/2026-12-25-continuacion-fase-0.md) · [ADR-0007 (Aceptado 2026-12-25)](../../adr/0007-ffi-boundary.md) · [Plan de Fase 1](../../plans/phase-1.md) · [Runbook de TV real](../../plans/tv-real-validation.md)
- [Licencia del proyecto](../../../LICENSE) · [ADR-0003: licencia](../../adr/0003-license.md) · [ADR-0001: Rust-first y host Android](../../adr/0001-rust-first-android-host.md)
- [Clean-room y procedencia](../../clean-room.md)
