# Anexo AG-003: evidencia de la frontera Rust↔Kotlin (JNI manual frente a UniFFI)

- **Estado:** anexo de evidencia del [ADR-0007](../adr/0007-ffi-boundary.md), **Aceptado** el 2026-12-25 ([decisiones de continuación](../decisions/2026-12-25-continuacion-fase-0.md), CONT-01); la aceptación no implementa `tivirust-ffi` ni añade dependencias de producto (eso es Fase 1).
- **Fecha:** 2026-12-25
- **Issues:** [#17](https://github.com/skttbv/TiviRust/issues/17) (AG-003) y [#4](https://github.com/skttbv/TiviRust/issues/4) (AG-006, coordinación de empaquetado)
- **Rama:** `spike/wave2-ffi-packaging` · **Base:** `integration/wave-1` (`c5d48f2`)
- **Alcance:** evidencia del spike ejecutado en el emulador `emulator-5558`; **no es una TV real**. Todo dato de entrada es sintético (`.invalid`).
- **Evidencia de detalle:** [`spikes/ffi/jni/README.md`](../../spikes/ffi/jni/README.md) y [`spikes/ffi/uniffi/README.md`](../../spikes/ffi/uniffi/README.md). Este anexo no repite sus comandos: los resume, los compara y separa lo verificado de lo no verificado.

> **Límite de lectura.** El spike mide una superficie mínima (una función, un record, un `Option`, una lista y un error) en un emulador Android 15 (API 35) `arm64-v8a` con perfil TV sobre una imagen de teléfono. No demuestra rendimiento en una TV real, comportamiento bajo R8/minify, concurrencia, callbacks, ni el coste de la frontera completa de producto. Las cifras son de una máquina y un día concretos; no son un benchmark.

## 1. Método

- **Dos variantes en paralelo**, cada una en su propio árbol de proyecto y su propio crate Rust independiente (con `[workspace]` propio; no se modificó el `Cargo.toml`/`Cargo.lock` raíz ni el workspace del producto):
  - `spikes/ffi/jni/**`: JNI manual con el crate `jni` 0.21.1 y pegamento escrito a mano.
  - `spikes/ffi/uniffi/**`: UniFFI 0.33.0 (proc-macro + `uniffi-bindgen` para Kotlin + JNA 5.17.0).
- **Mismo contrato funcional y fixtures equivalentes** (coordinados entre ambos builders; el fixture principal y el de error son idénticos, el segundo fixture —`first_group = None`— solo difiere en una URL sintética):
  - `summarizePlaylist(m3u: String)` sobre el parser real `tivirust-m3u` del workspace (dependencia por path; no hay parser simulado).
  - Devuelve un resumen con `channel_count`, `group_count`, `first_channel`, `first_group: String?` y la lista `names`; los errores del parser se traducen a `line` + un código estable de `M3uErrorKind` (`ExtInfWithoutUrl`, etc.).
  - Fixture principal con 4 canales y 2 grupos, con `Canal Ñandú — 24/7`, `Cine de Prueba`, `Noticias Test` y un canal sin grupo; segundo fixture con `Canal 🚀 Sin Grupo` (`first_group = null`); fixture inválido para el error (`#EXTINF` sin URL).
- **App mínima** por variante: `Activity` + `TextView` (sin AndroidX), `applicationId` propio (`dev.tivirust.spike.jni` y `dev.tivirust.spike.uniffi`), que muestra en pantalla el resultado real de Rust y el error mapeado.
- **Mismo entorno de build:** Rust 1.98.1, NDK 27.1.12297006, JDK 21.0.9, Gradle 8.9, AGP 8.7.3, Kotlin 2.1.20, compileSdk/targetSdk 35, minSdk 24, `build-tools` 36.0.0 para `apksigner`/`zipalign`, firma RSA 3072 de desarrollo (v2-only, externa a AGP), `emulator-5558` (Android 15 / API 35, `arm64-v8a`, 1920×1080, 320 dpi, perfil TV sobre imagen de teléfono; kernel de 4 KB). Las cachés de dependencias estaban calientes en los builds cronometrados.
- **Cada variante** se compiló dos veces desde limpio, se instaló y arrancó en el emulador, se verificó la salida con `uiautomator dump` + captura y se comprobó que no hubiera crash del paquete. Evidencia local (ignorada, no versionada): `local/wave2-ffi/evidence/jni/` y `local/wave2-ffi/evidence/uniffi/`; artefactos en `spikes/ffi/jni/dist/` (JNI) y `local/wave2-ffi/artifacts/{packaging,uniffi}/` (packaging y UniFFI).

## 2. Resultados cuantitativos

| Dimensión | JNI manual | UniFFI 0.33.0 |
|---|---|---|
| Crate Rust del spike | `tivirust-jni-spike` (`cdylib`), `jni = "=0.21.1"` + `tivirust-m3u` por path | `tivirust-uniffi-spike` (`cdylib` + `lib`), `uniffi = "=0.33.0"` + `tivirust-m3u` por path |
| Bindings Kotlin | Escritos a mano: `NativeBridge.kt` (44 líneas) + `data class` + excepción | Generados por `uniffi-bindgen`: 1.290 líneas / 50.727 B (no se editan a mano) |
| Pegamento escrito a mano (1 función, 2 records, lista, `Option`, error) | ~172 líneas (128 Rust + 44 Kotlin); ~105 líneas de código; 15 llamadas a la API JNI y 4 descriptores JVM | Interfaz Rust con `#[derive(uniffi::Record)]`/`#[derive(uniffi::Error)]`/`#[uniffi::export]` (sin glue manual); 142 líneas de producción en `lib.rs` (79 sin blancos ni comentarios) + 114 de tests; 0 líneas de glue FFI escritas a mano |
| `unsafe` en la frontera | `#![deny(unsafe_code)]`; **1 atributo** `#[unsafe(no_mangle)]`, **0 bloques `unsafe`** (el crate `jni` encapsula la API) | `#![forbid(unsafe_code)]`; **0** en el crate propio (UniFFI genera el código interno) |
| APK release firmado | **Universal** (ambas ABI): **1.414.662 B** (`dadfc9cc…`); sin firmar 1.409.266 B | **Por ABI:** arm64-v8a **1.332.848 B** (`f30056b4…`); armeabi-v7a **1.169.012 B** (`9c089840…`); sin firmar 1.327.680 B (`0cf136bf…`) / 1.163.036 B (`a857424d…`) |
| `.so` nativo incluido | `libtivirust_jni_spike.so`: 448.064 B (arm64) y 312.384 B (armv7) | `libtivirust_uniffi_spike.so`: 398.224 B (arm64) y 282.728 B (armv7) **+ JNA** `libjnidispatch.so`: 165.992 B y 116.344 B |
| `classes.dex` | 2.052.240 B; 10.368 métodos, 12.376 campos, 936.144 B contabilizados (10.307 métodos de `kotlin.*`; 38 métodos propios en 8 clases) | 2.287.292 B; 11.782 métodos definidos, 14.045 referenciados, 1.073.005 B contabilizados (`kotlin.*` 10.307 métodos; JNA 1.029; `dev.tivirust.spike.uniffi` 423, de ellos 403 de los bindings generados) |
| Módulos en `Cargo.lock` del spike | 33 entradas (incluye deps solo-Windows) | 91 entradas (frente a 33 en JNI): ~50 terceros en el grafo target, ~30 solo host de `uniffi-bindgen`, 8 solo-lock y 3 locales |
| Dependencias runtime añadidas al APK | Ninguna de FFI: `kotlin-stdlib` 2.1.20 y `org.jetbrains:annotations` 13.0 (las añade el plugin de Kotlin) | `kotlin-stdlib` + `annotations` + **JNA 5.17.0** (`@aar`; aporta `libjnidispatch.so` y `META-INF/AL2.0`, `META-INF/LGPL2.1`); sin coroutines |
| Build limpio (run1 / run2, cachés calientes) | **21,92 s / 23,68 s** (Rust 8,87 / 9,02 s; Gradle 12,09 / 13,60 s; firma 0,21 / 0,28 s). Warm-up con cachés frías: 86,45 s | **67,92 s / 67,84 s** (Rust 15,07 / 13,83 s; **bindgen 36,07 / 35,83 s**; Gradle 15,74 / 17,09 s; firma 0,40 / 0,47 s) |
| Reproducibilidad de los APK del spike | run1 = run2 byte a byte (`.so`, unsigned y firmado; `cmp` OK) | run1 = run2 byte a byte (unsigned, firmado y Kotlin generado; `cmp` OK) |
| Latencia de la llamada | **No medida** (solo build/tiempos de arranque) | Primer `summarizePlaylist` (incluye carga JNA + init): 5,25 ms en la captura final y 11,88 ms en la verificación del Lead; rango ≈4,9–11,9 ms entre arranques; llamada caliente: 0,05 ms (medido en la app, no es benchmark) |
| Emulador (`emulator-5558`) | Instalado y arrancado; pantalla con éxito (2 fixtures) y error; sin crash | Instalado y arrancado; pantalla con éxito (2 fixtures) y error; sin crash |
| `armeabi-v7a` | Compilado/empaquetado/inspeccionado; no ejecutado (emulador solo arm64) | Compilado/empaquetado/inspeccionado; no ejecutado (emulador solo arm64) |

**Comparación de tamaño con un control común.** El packaging spike ([`packaging.md`](packaging.md)) construye una app mínima equivalente con JNI manual propio, por ABI, con el mismo AGP/Kotlin/minSdk y su propia crate Rust: 1.160.475 B (arm64) y 1.017.117 B (armv7). Frente a ella, la variante UniFFI ocupa **+172.373 B (+14,9 %)** en arm64 y **+151.895 B (+14,9 %)** en armv7. La mayor parte del delta es JNA (`libjnidispatch.so` + clases) y el `classes.dex` generado; no es un experimento de una sola variable (cambian también el crate Rust, la app y la versión de build-tools: 35.0.0 en packaging, 36.0.0 en UniFFI), así que se usa solo como orden de magnitud. El APK universal de JNI (1.414.662 B) no es directamente comparable con los APK por ABI: incluye dos `.so` y la misma Kotlin stdlib. Ninguna de las dos variantes usa R8/minify; la Kotlin stdlib domina el APK en ambos casos.

## 3. Lectura cualitativa

### 3.1 JNI manual: qué se observó

- **Viable y ligero en runtime:** no añade runtime FFI al APK; el crate `jni` y sus dependencias (`cesu8`, `combine`, `jni-sys`, etc.) se enlazan estáticamente en el `.so`. El APK es más pequeño que UniFFI y el build no necesita generador de bindings (≈22 s frente a ≈68 s en caliente).
- **Coste manual real:** una sola función con un record de 5 campos, un `Option`, una lista y un error exigió ~172 líneas de pegamento (128 Rust + 44 Kotlin), 4 descriptores JVM escritos a mano y 15 llamadas JNI. Cada campo, tipo, record anidado o variante de error nuevos se traducen a mano en ambos lados.
- **Desincronización sin diagnóstico de compilación:** un cambio de firma o de orden de campos no lo detecta el compilador; el fallo aparece como `NoSuchMethodError`/`ExceptionInInitializerError` en ejecución. En el spike de packaging, un primer intento de tabla JNI con campos reservados de menos provocó un crash de arranque que solo se vio en el emulador; se corrigió y se cubrió con aserciones de offset y tests host (ver [`packaging.md`](packaging.md)).
- **Errores y strings:** el error se construye y lanza a mano como excepción Kotlin (`SummaryException(line, kind)`); funciona y es tipado en Kotlin, pero no sale de un contrato generado. `jni` 0.21.1 convierte MUTF-8/CESU-8; se verificaron `Ñ`, `—` y un emoji fuera del BMP (`🚀`) de extremo a extremo. Sin el crate `jni`, la conversión de strings y referencias locales sería trabajo y riesgo adicional.
- **Seguridad:** el único `unsafe` es el atributo de exportación del símbolo (`#[unsafe(no_mangle)]`), con `#![deny(unsafe_code)]` y sin bloques `unsafe`; el riesgo se desplaza a declarar bien símbolos, descriptores y referencias locales. `catch_unwind` está probado con un test unitario, no con un pánico en dispositivo.
- **Techo de mantenimiento:** hilos, callbacks Rust→Kotlin, `Flow`/async, referencias globales o cachés de `JMethodID` no están implementados; el spike solo cubre una llamada síncrona de grano grueso desde el hilo principal.

### 3.2 UniFFI: qué se observó

- **Contrato tipado generado:** `#[derive(uniffi::Record)]`, `#[derive(uniffi::Error)]` y `#[uniffi::export]` producen datos, `Option`, listas y errores tipados en Kotlin (`SummaryException.InvalidPlaylist` con `line`/`kind`) sin escribir JNI ni descriptores. El crate propio queda con `#![forbid(unsafe_code)]`.
- **Ergonomía:** añadir campos o tipos es cambiar la definición Rust y regenerar; el compilador Rust comprueba el contrato. El código generado (1.290 líneas / 50.727 B) no se edita a mano y hay que regenerarlo con la **misma** versión de UniFFI que compila la librería.
- **Coste de build y toolchain:** el build limpio pasa de ≈22 s (JNI) a ≈68 s, de los cuales ≈36 s son `uniffi-bindgen` (incluye compilar el CLI host; se ejecuta contra el cdylib y el binario queda tras una feature opcional, no entra en el APK). Hay que fijar versión de UniFFI y de JNA, generar bindings en el build y resolver el classpath/JNA.
- **Tamaño y dependencias:** +172.373 B (arm64) y +151.895 B (armv7) frente al control de packaging; JNA añade `libjnidispatch.so` por ABI, 1.029 métodos y textos de licencia (`AL2.0`, `LGPL2.1`). El primer uso de la librería pagó 5,25 ms en la captura final y 11,88 ms en la verificación del Lead (rango ≈4,9–11,9 ms; carga JNA + init) y las llamadas siguientes 0,05 ms en el emulador; no es una medición en TV real ni de arranque en frío de la app. No se necesitaron coroutines para una API síncrona.
- **Licencias:** UniFFI es **MPL-2.0** (crate y bindgen); JNA 5.17.0 es **Apache-2.0 OR LGPL-2.1-or-later**. Ambas son compatibles con GPL-3.0-or-later según evaluación de ingeniería (MPL-2.0 §3.3 permite la licencia secundaria GPL-2.0-or-later; JNA se puede usar bajo Apache-2.0). Requieren conservar avisos (JNA ya los mete en el APK) y añadirse al inventario/avisos/SBOM de producto; no es asesoría legal. El código generado por UniFFI no lleva cabecera de licencia en el fichero emitido (el generador es MPL-2.0); el owner debería confirmar el tratamiento de avisos antes de release.

### 3.3 Lo que inclina la balanza

- La frontera de producto de TiviRust no será una función: canal, playlist, EPG, búsqueda, ajustes, eventos de reproducción y errores tipados. El coste por tipo/función de JNI manual crece linealmente y recae en el equipo; UniFFI lo traslada a definiciones Rust y generación comprobada por el compilador.
- El delta de APK (~+0,15–0,17 MB por ABI en el spike) y de build (~+35 s en limpio) es acotado y medible; puede reducirse con R8 (no probado) o con un perímetro de FFI de grano grueso.
- JNI manual sigue siendo una alternativa legítima para un punto caliente o una dependencia que no se quiera añadir; el spike demuestra que funciona y que es reproducible. No se recomienda como mecanismo por defecto.

## 4. Dependencias y licencias nuevas (resumen)

- **JNI:** `jni` 0.21.1 y su árbol (`jni-sys`, `cesu8`, `combine`, `bytes`, `memchr`, `cfg-if`, `log`, `thiserror`, `walkdir`, `same-file`, `syn`, `quote`, `proc-macro2`, `unicode-ident`), todo MIT/Apache-2.0/Unlicense/MIT y Unicode-3.0; permisivas y compatibles. `tivirust-m3u`/`tivirust-core` son GPL-3.0-or-later (código propio). Kotlin stdlib/annotations Apache-2.0.
- **UniFFI:** `uniffi` 0.33.0 (+ `uniffi_bindgen`, `uniffi_*`, `askama`, `camino`, `clap`, `weedle`, etc.; MPL-2.0 y permisivas — el árbol completo está en `spikes/ffi/uniffi/rust/Cargo.lock` y en el README de la variante); JNA 5.17.0 (Apache-2.0 OR LGPL-2.1-or-later); Kotlin stdlib/annotations Apache-2.0. Sin coroutines.
- El spike **no** modificó `Cargo.toml`/`Cargo.lock` raíz ni `docs/compliance/dependency-inventory.md`/`third-party-notices.md` (fuera de su write scope). Las altas para producto y el SBOM del APK de packaging están en [docs/compliance/sbom/APK-SBOM.md](../compliance/sbom/APK-SBOM.md); los textos sugeridos para inventario/avisos van en el PR.

## 5. Lo no verificado

- **TV real y Android TV:** solo `emulator-5558` (imagen de teléfono con perfil TV, Android 15/API 35, arm64). No hay D-pad, Leanback, overscan, mando físico, gama media ni Android 9–14.
- **`armeabi-v7a` en ejecución** y páginas de 16 KB en dispositivo real: los `.so` arm64 están alineados a 16 KB (`-C link-arg=-Wl,-z,max-page-size=16384`) y `zipalign -c -P 16 4` pasa, pero el emulador usa páginas de 4 KB.
- **Rendimiento:** JNI no midió latencia; UniFFI midió solo la llamada en la app (5,25 ms la primera con carga JNA en la captura final y 11,88 ms en la verificación del Lead, ≈4,9–11,9 ms entre arranques; 0,05 ms caliente). No hay benchmark JNI vs UniFFI, ni arranque en frío, ni memoria, ni listas grandes, ni comparación con TV real.
- **Concurrencia, hilos, callbacks, async/Flow, referencias globales, cancelación:** no implementados ni probados en ninguna variante.
- **R8/minify, `assembleBundle`/AAB, baseline profiles, 16 KB en release, ProGuard rules de JNA, ofuscación:** no probados. Las cifras de tamaño son sin minify.
- **Reproducibilidad cruzada:** los hashes iguales son de dos builds limpios en la misma máquina y worktree; no se probó otra máquina, otro path, otro OS ni CI. `META-INF/version-control-info.textproto` puede depender del estado de Git: en el worktree sale `NO_SUPPORTED_VCS_FOUND`; el packaging spike desactiva `vcsInfo.include` para evitarlo, los spikes FFI no (ver sus READMEs).
- **Firma de release, Play/F-Droid, AAB, claves de producción:** fuera de alcance; solo firma RSA de desarrollo en `local/`.
- **Cobertura de errores/strings:** se probó un tipo de error del parser y strings con `Ñ`, `—` y `🚀`; no todos los `M3uErrorKind`, surrogates inválidos, cadenas enormes ni todos los alfabetos.
- **Auditoría legal/licencias:** evaluación de ingeniería, no dictamen legal; MPL-2.0, JNA y avisos de release deben revisarse antes de publicar (GOV-04).
- **Producto:** no se ha creado `tivirust-ffi` ni se ha tocado la arquitectura de capas; este anexo informa el ADR-0007, ya **Aceptado** el 2026-12-25. La shell de UI ya está decidida para Fase 1 en [ADR-0002](../adr/0002-ui-shell-spike.md) (Compose for TV, condicionada a validación en TV real) y este spike no la decide.

## 6. Cómo reproducir

Cada variante documenta sus comandos exactos y sus requisitos en su README; el entorno compartido está en `local/wave2-ffi/README.md` (ignorado), con el keystore de desarrollo en `local/wave2-ffi/dev-signing/`. En resumen, desde la raíz del worktree:

```bash
source local/wave2-ffi/env.sh

# JNI manual (compila Rust por ABI, Gradle, firma externa, evidencia de build)
spikes/ffi/jni/build.sh

# UniFFI (Rust por ABI, uniffi-bindgen, Gradle, firma externa)
spikes/ffi/uniffi/build.sh --out local/wave2-ffi/artifacts/uniffi/build-local

# Empaquetado reproducible por ABI + SBOM del APK
spikes/packaging/build.sh --out local/wave2-ffi/artifacts/packaging/local
python3 tools/sbom/generate_apk_sbom.py --check
python3 tools/sbom/validate_apk_sbom.py --check

# Chequeos de documentación / workspace raíz
python3 scripts/check-docs.py
./scripts/check.sh
```

Las rutas de artefactos y evidencias son locales e ignoradas por Git; los READMEs de cada variante indican qué salida esperar, cómo instalar en `emulator-5558` y qué hashes se obtuvieron.

## 7. Documentos relacionados

- [ADR-0007: frontera Rust↔Kotlin](../adr/0007-ffi-boundary.md)
- [ADR-0001: Rust-first y host Android](../adr/0001-rust-first-android-host.md)
- [`spikes/ffi/jni/README.md`](../../spikes/ffi/jni/README.md) · [`spikes/ffi/uniffi/README.md`](../../spikes/ffi/uniffi/README.md)
- [Empaquetado reproducible, firma de desarrollo y SBOM del APK](packaging.md)
- [SBOM del APK del spike](../compliance/sbom/APK-SBOM.md)
- [Guía de pruebas](../testing.md) · [Clean-room](../clean-room.md) · [Arquitectura](../architecture.md)
