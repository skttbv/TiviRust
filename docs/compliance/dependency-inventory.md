# Inventario de dependencias y licencias

**Estado:** revisión preliminar de ingeniería (Fase 0), actualizada con las decisiones aceptadas de la ola 2 · **Fecha:** 2026-12-24 · **Actualización ola 2:** 2026-12-25 · **Commit base:** `1c04776` (`1c047767292985c0d4436372df414282196b1ac8`) · **Issue:** [#8](https://github.com/skttbv/TiviRust/issues/8)

**Rama de trabajo:** `docs/issue-008-licensing-sbom` (revisión inicial); actualización en `docs/wave2-data-governance` · **Alcance:** foto de dependencias, licencias y compatibilidad con GPL-3.0-or-later en el estado actual de TiviRust.

**Documentos relacionados:** [Resumen de cumplimiento](README.md) · [Revisión de gobernanza](governance-review.md) · [Registro de riesgos de privacidad](privacy-risk-register.md) · [Avisos de terceros](third-party-notices.md) · [Registro de assets](asset-register.md) · [SBOM inicial](sbom/README.md) · [ADR-0001](../adr/0001-rust-first-android-host.md) · [ADR-0003](../adr/0003-license.md) · [ADR-0004](../adr/0004-visual-parity-and-open-assets.md) · [ADR-0005](../adr/0005-tivimate-as-primary-reference.md) · [Clean-room](../clean-room.md)

> **Aviso.** Este inventario es una **revisión de ingeniería preliminar**, no un dictamen legal ni una declaración de cumplimiento. No sustituye a asesoría legal profesional ni a la revisión independiente del PR. Refleja una **foto de Fase 0**: no hay app Android, APK, host Kotlin ni dependencias Rust de terceros. No modifica la licencia (GPL-3.0-or-later), el alcance, los assets aprobados ni ninguna ADR.

> **Actualización — ola 2 (2026-12-25).** La instrucción del owner del 2026-12-25, registrada en [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md), acepta AG-007/[ADR-0006](../adr/0006-persistence-and-credentials.md) y las decisiones de gobernanza `GOV-01`…`GOV-07` (que incluyen `DI-4`). Esta actualización **no añade dependencias al workspace**: `Cargo.toml` y `Cargo.lock` siguen describiendo solo las dos crates propias. En concreto:
>
> | Estado a 2026-12-25 | Qué incluye |
> |---|---|
> | **Aceptado (decisión del owner)** | AG-007/ADR-0006: SQLite embebido con `rusqlite` (`bundled`, síncrono) y cifrado de campo AES-256-GCM con claves envueltas por KEK no exportable de Android Keystore; sin SQLCipher en el MVP (DAT-01…DAT-08). `GOV-07`/`DI-4`: OpenJDK 21 **solo como toolchain de build, sin empaquetar el JDK** en la app; no se afirma versión ni distribución instalada. `GOV-02`/`DEC-02` y `GOV-03`/`DEC-03`: registros de avisos y assets adoptados como oficiales y gate de release. `GOV-04`/`DEC-04`: revisión legal profesional planificada antes de la primera release y antes de adoptar FFmpeg o redistribuir SDK; FFmpeg no se adopta sin ADR. |
> | **Ejecutado en esta rama** | Actualización de este inventario y de sus estados; documentación de gobernanza; automatismos de CI para DCO, secret scanning básico y comprobación del SBOM (ver [`governance-review.md`](governance-review.md)); spike de escritorio aislado en `spikes/persistence/` (fuera del workspace; **no** forma parte del producto ni de su `Cargo.lock`). |
> | **Pendiente de ejecutar** | Implementación de `tivirust-storage` y sus dependencias en **Fase 1**: hasta entonces `rusqlite`, cripto o normalización **no están en el producto** ni inventariadas como presentes; al fijarlas se actualizarán este inventario, el SBOM y los avisos. Host Android y versiones de Media3/Kotlin/Gradle/SDK/NDK; AG-006 (APK, SBOM del APK); configuración del ruleset en GitHub por el owner (no afirmada); revisión legal profesional; verificación en dispositivo. |

## 1. Propósito, alcance y método

### 1.1 Propósito

Dejar una foto verificable y fechada de qué componentes usa o tiene comprometidos TiviRust, con qué licencia, de qué fuente oficial y cómo encajan con **GPL-3.0-or-later**. El documento sirve para:

- abrir contribuciones y llegar a una release sin sorpresas de licencias;
- alimentar el [SBOM inicial](sbom/README.md) y el registro de [avisos de terceros](third-party-notices.md);
- distinguir lo que está realmente en el árbol y en el build de lo que solo está planificado o condicionado;
- hacer explícitos los huecos, las excepciones y lo que **requiere revisión legal**;
- cubrir el criterio de aceptación de la issue #8: «Compatibilidad con GPL justificada; excepciones y riesgos, explícitos».

**No es** una auditoría legal, un análisis de patentes, una revisión de marca/*trade dress*, un escaneo de vulnerabilidades ni el SBOM del APK. El SBOM inicial del workspace vive en [sbom/README.md](sbom/README.md); los avisos y su proceso, en [third-party-notices.md](third-party-notices.md).

### 1.2 Alcance

**Dentro del alcance**

- **Dependencias actuales:** workspace Rust (`tivirust-core`, `tivirust-m3u`), `Cargo.toml`, `Cargo.lock`, manifiestos de las crates, licencia propia, `publish = false` y relación entre crates.
- **Herramientas de desarrollo y CI:** Rust 1.98.1 (toolchain y `std`), Python 3, `actions/checkout`, Dependabot/GitHub y el runner de GitHub-hosted que usa el workflow, en la medida en que participan en el build o en la cadena de suministro actual.
- **Componentes planificados o condicionales solo si están comprometidos en `docs/`:** Media3, Kotlin, JDK 21, Gradle, Android SDK/NDK y FFmpeg condicional.
- **Assets aprobados pero todavía no incorporados:** Phosphor Icons, Roboto, Noto Sans y variantes, y Material Symbols como alternativa.
- **Evaluación de compatibilidad** con GPL-3.0-or-later por licencia y por componente, con obligaciones, excepciones, riesgos y disparadores de revisión legal.

**Fuera del alcance (no se decide ni se evalúa aquí)**

- Persistencia, cifrado y modelo de amenaza: **AG-007 / [#18](https://github.com/skttbv/TiviRust/issues/18)**. No se elige motor ni se recomienda candidato.
- Shell de UI: **ADR-0002 / AG-001 / [#1](https://github.com/skttbv/TiviRust/issues/1)**.
- Frontera Rust↔Kotlin: **AG-003 / [#17](https://github.com/skttbv/TiviRust/issues/17)**.
- Iconos, fuentes y tokens concretos: **AG-008 / [#10](https://github.com/skttbv/TiviRust/issues/10)**.
- Fixtures y matriz de dispositivos: **AG-009 / [#19](https://github.com/skttbv/TiviRust/issues/19)**.
- Empaquetado, firma y SBOM del APK: **AG-006 / [#4](https://github.com/skttbv/TiviRust/issues/4)**.
- Revisión de marca, *trade dress*, patentes o asesoría legal: fuera de esta revisión de ingeniería.
- Material de referencia TiviMate (`local/reference/tivimate/`) e informes internos: no se versionan, no forman parte del producto y no se inventarían aquí.

**Actualización ola 2:** AG-007/[ADR-0006](../adr/0006-persistence-and-credentials.md) quedó aceptado el 2026-12-25 (SQLite embebido con `rusqlite` `bundled` y cifrado de campo AES-256-GCM con Keystore; sin SQLCipher en el MVP). La implementación corresponde a Fase 1 y **no se ha hecho en esta rama**; las dependencias Rust que introducirá (`rusqlite`, criptografía, normalización, etc.) no están en `Cargo.toml`/`Cargo.lock` y no se declaran aquí como presentes. El spike de escritorio de la ola 2 es una crate aislada en `spikes/persistence/`, con su propio `Cargo.lock`, y no forma parte del workspace ni del producto.

La lista de «fuera de esta foto» está en la [sección 7](#7-fuera-de-esta-foto--sin-decisión). **Nada de lo que aparece allí se considera aprobado, planificado ni inventariado.**

### 1.3 Método y evidencia

1. **Lectura del contrato:** `AGENTS.md`, `docs/clean-room.md`, ADR-0001, ADR-0002, ADR-0003, ADR-0004 y ADR-0005, `docs/architecture.md`, `docs/roadmap.md`, `docs/development.md`, `docs/product-brief.md`, `docs/visual-spec.md`, `CONTRIBUTING.md`, `Cargo.toml`, `Cargo.lock`, los `Cargo.toml` de las dos crates, `.github/workflows/ci.yml`, `.github/dependabot.yml` y la issue #8.
2. **Evidencia directa del repo:** inspección de manifiestos, lock, configuración de CI y árbol versionado; `cargo metadata --locked --no-deps --format-version 1 --offline` y `cargo tree --workspace --locked --offline` con la toolchain fijada; conteos sobre `Cargo.lock`; búsqueda en `git ls-files` de assets, código Android/Gradle/Kotlin y binarios. El detalle está en la [sección 2](#2-evidencia-directa-del-workspace) y en la [sección 10](#10-fuentes-oficiales-y-verificación).
3. **Contraste con fuentes oficiales:** páginas de licencia o términos de cada proyecto, consultadas por HTTP directo el **2026-12-24**; las URLs y lo que se comprobó están en la [sección 10](#10-fuentes-oficiales-y-verificación). Cuando una fuente no respondió o no consta en la documentación, se indica «no verificado» y no se afirma el dato.
4. **Evaluación de compatibilidad:** criterios de ingeniería con la lista de licencias y la FAQ de la FSF, la página de compatibilidad GPL de la Apache Software Foundation, el texto oficial de la OFL y la propia documentación de cada proyecto. Se separa lo **hecho** (repo/fuente) de lo **evaluado** (juicio de ingeniería) y se marca la **revisión legal** cuando corresponde.
5. **Sin herramientas nuevas:** no se instalaron dependencias ni escáneres, no se modificó `Cargo.lock` y no se generó un SBOM en este documento. No se ejecutó build Android ni `./scripts/check.sh` como parte de esta tarea; la verificación propia del documento es `python3 scripts/check-docs.py` (ver [sección 10.4](#104-verificación-de-este-documento)).

### 1.4 Estados, versiones y convenciones

| Término | Significado en este documento |
|---|---|
| **presente** | Componente o herramienta verificable en el árbol, en el build del workspace o en la configuración de CI del commit base. |
| **planificado** | Comprometido explícitamente en documentación del proyecto (ADR, brief, arquitectura, guía, roadmap); no está en el árbol. |
| **condicional** | Solo se consideraría si se cumple una condición documentada; no está decidido ni incorporado. |
| **aprobado, no incorporado** | Familia o licencia aprobada en ADR-0004; no hay archivos en el repo ni en un APK. |
| **no fijada** | Versión, build o artefacto sin decisión documentada; no se inventa. |
| **no verificado** | No consta en `docs/` o no se pudo confirmar con la fuente; no se asume. |

**Hecho frente a evaluación.** «Está en `Cargo.lock`», «la licencia es Apache-2.0» o «la página oficial lo dice» son hechos con evidencia enlazada. «Compatible con GPL-3.0-or-later», «requiere revisión legal» o «encaja en principio» son evaluaciones de ingeniería, no opiniones jurídicas. Las obligaciones concretas de distribución se determinan con el texto completo de la licencia de la versión y el artefacto que se elija, y se confirman con revisión legal antes de una release.

La evaluación es **preliminar**. Una licencia o unos términos pueden cambiar entre versiones; cuando se fijen versiones (hoy «no fijadas»), este inventario, el SBOM y los avisos deben actualizarse.

## 2. Evidencia directa del workspace

### 2.1 Licencia del proyecto y metadatos

- **Licencia propia:** `GPL-3.0-or-later` (GNU General Public License v3.0 o posterior). Texto completo en [`LICENSE`](../../LICENSE); decisión en [ADR-0003](../adr/0003-license.md) y política en [`AGENTS.md`](../../AGENTS.md).
- **Contribuciones:** DCO 1.1 (`git commit -s`), sin CLA; [DCO](../../DCO) y [CONTRIBUTING.md](../../CONTRIBUTING.md).
- **Metadatos del workspace** ([`Cargo.toml`](../../Cargo.toml)): `version = "0.1.0"`, `edition = "2024"`, `rust-version = "1.98"`, `license = "GPL-3.0-or-later"`, `repository = "https://github.com/skttbv/TiviRust"`.
- **Crates publicables:** no. [`crates/tivirust-core/Cargo.toml`](../../crates/tivirust-core/Cargo.toml) y [`crates/tivirust-m3u/Cargo.toml`](../../crates/tivirust-m3u/Cargo.toml) declaran `publish = false`, por lo que no se publican en un registro de crates.
- **Propiedad:** las dos crates son código propio; no son componentes de terceros y no llevan aviso ajeno.

### 2.2 Manifiestos, lock y grafo de dependencias

| Comprobación | Resultado verificado |
|---|---|
| Miembros del workspace | `crates/tivirust-core` y `crates/tivirust-m3u`; `resolver = "3"`. No hay más miembros. |
| Versión y licencia | Ambas crates heredan `version = "0.1.0"` y `license = "GPL-3.0-or-later"` de `[workspace.package]`. |
| `tivirust-core` | Sin sección `[dependencies]`: **0 dependencias**. |
| `tivirust-m3u` | Única dependencia: `tivirust-core.workspace = true`, por ruta local. **1 dependencia**. No hay `[dev-dependencies]` ni `[build-dependencies]`. |
| `publish` | `publish = false` en las dos crates. |
| `Cargo.lock` | `version = 4`; **2 bloques `[[package]]`** (`tivirust-core` 0.1.0 y `tivirust-m3u` 0.1.0); **0 líneas `source =` o `checksum =`**; la única relación es `tivirust-m3u` → `tivirust-core`. |
| `cargo metadata --locked --no-deps --format-version 1 --offline` | 2 paquetes; `license = GPL-3.0-or-later`; `publish = []`; dependencias 0 y 1. |
| `cargo tree --workspace --locked --offline` | Solo los dos paquetes del workspace y la arista `tivirust-m3u` → `tivirust-core` (ver abajo). |
| Dependencias externas | **Ninguna**: no hay entradas de registry, git, crates.io, ni `[patch]`/`[replace]` ni dependencias de build/desarrollo de terceros. |
| Build scripts | No hay `build.rs` en el árbol ni dependencias de procedimiento. |
| Aspecto del grafo | `tivirust-m3u` depende de `tivirust-core`; la inversa no existe. |

Salida relevante de `cargo tree --workspace --locked --offline` (se omiten las rutas locales del worktree):

```text
tivirust-core v0.1.0

tivirust-m3u v0.1.0
└── tivirust-core v0.1.0
```

Conteos usados sobre [`Cargo.lock`](../../Cargo.lock): 2 coincidencias de `[[package]]` y 0 coincidencias de `source =`/`checksum =`. `Cargo.lock` es la fuente de verdad del grafo fijado; cualquier crate nueva aparecerá allí.

### 2.3 Qué existe y qué no existe en el árbol

- **Sí existe:** las dos crates Rust con sus tests y un fixture sintético, documentación, gobernanza, CI y plantillas.
- **No existe app Android/APK:** `apps/android-tv/` solo contiene su [`README.md`](../../apps/android-tv/README.md), que reserva el directorio y dice que todavía no hay app ni APK. No hay `settings.gradle`, `build.gradle`, `*.kt`, `AndroidManifest.xml`, `*.aar`, `*.jar` ni `*.so`.
- **No hay assets visuales versionados:** `git ls-files` no devuelve ningún `.ttf`, `.otf`, `.woff`, `.woff2`, `.svg`, `.png`, `.jpg`, `.jpeg`, `.webp` ni `.ico`. Tampoco hay directorios de recursos propios de UI.
- **No hay binario de producto ni APK/AAB** en el árbol versionado. El workspace Rust solo produce librerías y, en CI, binarios de test; no hay ningún artefacto de release.
- **No hay `Cargo.lock` de terceros ni vendor:** solo los dos paquetes propios; no hay `vendor/`.

### 2.4 Lectura de la evidencia

1. **Hoy no hay deuda de licencias de terceros en el árbol Cargo.** Lo único que entra en el build del workspace es código propio bajo GPL-3.0-or-later. No hay avisos ni textos de terceros que distribuir con un hipotético APK, porque ese APK no existe y no hay terceros en el build.
2. **Sí hay herramientas de terceros en el desarrollo y en CI.** No forman parte del binario del producto; se inventarían aparte en la [sección 3.2](#32-herramientas-de-desarrollo-y-ci-presentes-no-son-componentes-del-producto) por cadena de suministro. La excepción a resaltar es `std` de Rust, que se enlaza en los binarios Rust que se compilen (hoy, binarios de test/CI).
3. **La foto es pequeña y comprobable.** Cualquier dependencia, asset o herramienta nueva debe actualizar este documento, el [SBOM](sbom/README.md) y los [avisos](third-party-notices.md) en el mismo PR.

## 3. Inventario A — componentes actuales

### 3.1 Crates del workspace (presentes en el árbol y en el build)

| Componente | Versión | Licencia (SPDX) | Origen / fuente | Dependencias | `publish` | Presencia y relación con el producto |
|---|---|---|---|---|---|---|
| `tivirust-core` | 0.1.0 | `GPL-3.0-or-later` (propia) | Repo: [`crates/tivirust-core/Cargo.toml`](../../crates/tivirust-core/Cargo.toml), `src/` | Ninguna | `false` | **Presente** en el árbol y en el build/CI del workspace. Es código propio; formará parte del producto cuando exista el APK. Hoy no hay binario de producto. |
| `tivirust-m3u` | 0.1.0 | `GPL-3.0-or-later` (propia) | Repo: [`crates/tivirust-m3u/Cargo.toml`](../../crates/tivirust-m3u/Cargo.toml), `src/` | `tivirust-core` (ruta local) | `false` | **Presente** en el árbol y en el build/CI del workspace. Código propio; depende de `tivirust-core` vía path. Hoy no hay binario de producto. |

- **No son componentes de terceros.** Su licencia es la del proyecto; no generan avisos de terceros en el producto.
- **No hay un binario de producto todavía.** Los únicos binarios que se generan son los de test/CI; el workspace no declara un `[[bin]]` ni un objetivo Android.
- **Relación verificada:** `tivirust-m3u` → `tivirust-core`; no al revés. Coherente con [architecture.md](../architecture.md) (adaptadores dependen del dominio).

### 3.2 Herramientas de desarrollo y CI (presentes; no son componentes del producto)

Se listan porque participan en el build o en la cadena de suministro. **Ninguna se empaqueta como herramienta en el APK**; no generan avisos en el producto. La única matización es `std` de Rust, que se enlaza estáticamente en los binarios Rust (ver notas).

| Herramienta | Versión / fijado | Licencia | Presencia y relación con el binario | Fuente oficial |
|---|---|---|---|---|
| **Rust 1.98.1 (toolchain y `std`)** | `rust-toolchain.toml`: `channel = "1.98.1"`, `components = ["clippy", "rustfmt"]`, `profile = "minimal"`. En el entorno de la rama: toolchain activa 1.98.1 y `cargo 1.98.1`. | `MIT OR Apache-2.0` (dual) para lenguaje, `std`, Cargo, rustfmt y Clippy. | **Herramienta de desarrollo/CI; no se distribuye como herramienta.** `std` se enlaza estáticamente en los binarios Rust que se compilen: hoy solo binarios de test/CI; cuando exista el APK, el código Rust y su `std` irán dentro. No hay binario de producto todavía. | [rust-lang.org/policies/licenses](https://rust-lang.org/policies/licenses/); [`rust-toolchain.toml`](../../rust-toolchain.toml) |
| **Python 3** | Python 3; **versión no fijada** en el repo (`docs/development.md`; no hay `pyproject.toml`, `requirements.txt` ni lock). | `PSF-2.0` (Python Software Foundation License Version 2). | **Herramienta de desarrollo/CI; no forma parte del binario.** `scripts/check-docs.py` usa solo la biblioteca estándar; no se instalan paquetes. | [docs.python.org/3/license.html](https://docs.python.org/3/license.html) |
| **`actions/checkout`** | **`v7.0.1` fijado por SHA**: `3d3c42e5aac5ba805825da76410c181273ba90b1`. Verificado el 2026-12-24 que el tag `v7.0.1` apunta a ese commit. | `MIT` | **Solo CI** (job `rust`, paso «Checkout»); no forma parte del binario. Única acción externa del workflow; `persist-credentials: false`. | [github.com/actions/checkout](https://github.com/actions/checkout) · [LICENSE](https://github.com/actions/checkout/blob/main/LICENSE) |
| **Dependabot / GitHub (servicio)** | Servicio; sin versión. Configuración: [`.github/dependabot.yml`](../../.github/dependabot.yml) (actualizaciones semanales de `cargo` y `github-actions`, agrupadas, límite de 5 PRs). | No es una licencia OSS: **servicio regido por los Términos de Servicio de GitHub**; la documentación de Dependabot indica que está cubierto por ellos. | **Servicio de CI; no forma parte del binario ni es dependencia de runtime.** Abre PRs que pasan por revisión y CI como cualquier cambio. | [Dependabot version updates](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-version-updates) · [GitHub ToS](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service) |
| **GitHub-hosted runner (`ubuntu-latest`)** | Etiqueta móvil `ubuntu-latest`; **versión de imagen no fijada** (el workflow usa `runs-on: ubuntu-latest`). | Servicio de GitHub (ToS). El software preinstalado de la imagen tiene sus propias licencias, no inventariadas aquí. | **Infraestructura de CI; no forma parte del binario ni del repo.** | [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) |

Notas:

- **`std` de Rust.** A diferencia del resto de la toolchain, `std` no es solo una herramienta: se enlaza en los binarios Rust. Hoy no hay binario de producto; cuando exista el APK, sus avisos de copyright y licencia (MIT/Apache-2.0) deberán incorporarse al registro de avisos y al paquete. No se afirma que hoy haya que distribuirlos.
- **`rustup`.** [`docs/development.md`](../development.md) lo exige para instalar la toolchain. Es un instalador, no se distribuye con el producto; su licencia es dual MIT/Apache-2.0 ([rust-lang/rustup](https://github.com/rust-lang/rustup)).
- **`actions/checkout`.** Es la única acción externa de [`ci.yml`](../../.github/workflows/ci.yml). El workflow declara `permissions: contents: read`, un solo job y `persist-credentials: false`. El SHA y el comentario de versión coinciden con el tag `v7.0.1` verificado vía API de GitHub.
- **Dependabot.** La configuración cubre `cargo` y `github-actions`; no es una dependencia del producto. Sus PRs deben revisarse como cualquier otro cambio (licencia, avisos, CI).
- **Git (herramienta local).** Es requisito de desarrollo según `docs/development.md`; su licencia es `GPL-2.0-only` ([COPYING de Git](https://github.com/git/git/blob/master/COPYING)). Es un programa separado: no se enlaza ni se distribuye con TiviRust y su licencia no se combina con la obra GPLv3. No se incluye como componente del proyecto.
- **Entorno no inventariado.** `bash`, `awk`, `coreutils`, el sistema operativo local y el software preinstalado del runner no se enumeran uno a uno; no son dependencias del proyecto ni se distribuyen con él. Si se exige un inventario completo del entorno de build, habrá que añadirlo con su versión o imagen.

### 3.3 Avisos y SBOM en el estado actual

- **No hay componentes de terceros en el binario** porque no hay binario de producto. Por tanto, hoy **no hay avisos de terceros que distribuir**; el aviso de licencia aplicable es el [`LICENSE`](../../LICENSE) del propio proyecto (GPL-3.0-or-later).
- El **registro de avisos** y su proceso están en [third-party-notices.md](third-party-notices.md); es la fuente de verdad para la atribución futura y recoge las obligaciones de los assets aprobados. Junto con [`asset-register.md`](asset-register.md), quedó **adoptado como registro oficial y gate de release** por `DEC-02`/`GOV-02` y `DEC-03`/`GOV-03` (ola 2, 2026-12-25); se valorará un `NOTICE` raíz cuando exista APK. Todavía no hay APK ni terceros incorporados.
- El **SBOM inicial** del workspace está en [sbom/README.md](sbom/README.md); cubre solo los dos paquetes actuales. Este documento no lo sustituye ni genera otro.
- En cuanto se incorpore el primer componente o asset de terceros, este inventario, el SBOM y los avisos deben actualizarse en el mismo PR.

## 4. Inventario B — componentes planificados y condicionales

**Solo se listan componentes comprometidos en la documentación del proyecto.** Que aparezcan aquí **no** significa que estén adoptados en código, que sus versiones estén fijadas ni que formen parte del build actual: no están en `Cargo.lock`, no hay proyecto Android y no hay APK. La evidencia documental de cada uno se indica en la tabla y se detalla debajo.

### 4.1 Tabla resumen

| Componente | Uso / ámbito | Estado | Versión | Licencia o términos | Fuente oficial verificada | Evidencia en docs |
|---|---|---|---|---|---|---|
| **Media3** (AndroidX Media3 / ExoPlayer) | Reproducción en el host Android | **planificado** | **no fijada** | `Apache-2.0` | [LICENSE de androidx/media](https://github.com/androidx/media/blob/release/LICENSE) | [ADR-0001](../adr/0001-rust-first-android-host.md) (decisión 2–3); [product-brief](../product-brief.md) (Directo); [architecture](../architecture.md) (reproducción); [roadmap](../roadmap.md) (PoC 2) |
| **Kotlin** (lenguaje y stdlib si se empaqueta) | Host Android | **planificado** | **no fijada** | `Apache-2.0` | [Kotlin FAQ](https://kotlinlang.org/docs/faq.html); [LICENSE](https://github.com/JetBrains/kotlin/blob/master/license/LICENSE.txt) | [ADR-0001](../adr/0001-rust-first-android-host.md) (host Kotlin); [architecture](../architecture.md); [AGENTS.md](../../AGENTS.md) (host Kotlin fino) |
| **JDK 21** | Compilación del host Android | **planificado**; decisión `DI-4`/`GOV-07` (ola 2): **OpenJDK 21 solo como toolchain de build, sin empaquetar el JDK** | Mayor 21; distribución/versión instalada **no afirmadas** | Si es OpenJDK: `GPL-2.0-only WITH Classpath-exception-2.0` (GPLv2 + Classpath Exception). Otras distribuciones: términos propios, no elegidos. | [OpenJDK legal](https://openjdk.org/legal/); [GPLv2 + Classpath Exception](https://openjdk.org/legal/gplv2+ce.html) | [development.md](../development.md) §«Cuando exista el host Android» («JDK 21»); [README](../../README.md); [decisiones ola 2](../decisions/2026-12-25-wave-2.md) (`GOV-07`) |
| **Gradle** | Build del host Android | **planificado** | **no fijada** | `Apache-2.0` | [gradle.org/license](https://gradle.org/license/) (redirige a [LICENSE](https://github.com/gradle/gradle/blob/master/LICENSE)) | [AGENTS.md](../../AGENTS.md) §3 (Android/Media3/Gradle sin comandos aún); [issue #8](https://github.com/skttbv/TiviRust/issues/8) |
| **Android SDK** | Compilación del host Android | **planificado** | **no fijada** (nivel de API/SDK sin fijar) | **Android SDK License Agreement** (contrato; no es una licencia OSS estándar). Algunos componentes del SDK tienen licencias OSS propias. | [developer.android.com/studio/terms](https://developer.android.com/studio/terms) (Android Software Development Kit License Agreement); [AOSP licenses](https://source.android.com/docs/setup/about/licenses) (contexto AOSP) | [development.md](../development.md) §«Cuando exista el host Android»; [product-brief](../product-brief.md) (Android TV 9–15); [roadmap](../roadmap.md) (empaquetado) |
| **Android NDK** | Toolchain nativa para Android / Rust | **planificado** | **no fijada** | `Apache-2.0` en el `NOTICE` del código AOSP del NDK; la **descarga** exige aceptar el Android SDK License Agreement. Encaje a confirmar. | [NDK NOTICE](https://android.googlesource.com/platform/ndk/+/master/NOTICE); [NDK downloads](https://developer.android.com/ndk/downloads) | [ADR-0001](../adr/0001-rust-first-android-host.md) («dos toolchains: Rust y Android/NDK»); [architecture](../architecture.md); [development.md](../development.md) |
| **FFmpeg** (condicional; en su caso, vía extensión de Media3) | Solo si el PoC encuentra huecos reales de códecs/encapsulados | **condicional**; `DEC-04`/`GOV-04` (ola 2): no adoptar sin ADR y revisión legal | **no fijada**; build por definir | `LGPL-2.1-or-later` (build por defecto); `GPL-2.0-or-later` si se habilitan partes GPL; `--enable-nonfree` **prohibido** | [ffmpeg.org/legal.html](https://ffmpeg.org/legal.html) | [ADR-0001](../adr/0001-rust-first-android-host.md) (decisión 3); [architecture](../architecture.md) (reproducción); [ADR-0003](../adr/0003-license.md) (consecuencias) |

### 4.2 Notas por componente

#### 4.2.1 Media3 (AndroidX Media3 / ExoPlayer)

- **Hecho.** [ADR-0001](../adr/0001-rust-first-android-host.md) acepta que la reproducción use Media3 y que el host Android sea su dueño; el [product brief](../product-brief.md) incluye directo HLS/MPEG-TS/DASH con Media3; [architecture](../architecture.md) y la [hoja de ruta](../roadmap.md) lo sitúan en el PoC de reproducción. No hay código Android, dependencia Gradle, versión ni artefacto concreto en el repo.
- **Licencia.** `Apache-2.0`, según el [`LICENSE` de androidx/media](https://github.com/androidx/media/blob/release/LICENSE). Compatible con GPLv3 según la FSF y la Apache Software Foundation (ver [sección 6](#6-evaluación-de-compatibilidad-con-gpl-30-or-later)).
- **Obligaciones al incorporarlo.** Conservar la licencia y los avisos de copyright/atribución; incluir el `NOTICE` si el artefacto concreto lo trae; señalar archivos modificados; añadirlo al SBOM y a [third-party-notices.md](third-party-notices.md). Revisar sus dependencias transitivas cuando se fije versión.
- **Evaluación.** Compatible en principio con GPL-3.0-or-later; sin problema de licencia identificado en el proyecto Media3. **No verificado:** versión, artefactos (`media3-*`) concretos, dependencias transitivas y avisos exactos; no hay build todavía.
- **Revisión legal.** La incorporación normal exige cumplir avisos; la combinación con FFmpeg y el cumplimiento de avisos en el APK se marcan como **requieren revisión legal** (ver [sección 6.4](#64-disparadores-de-revisión-legal)).

#### 4.2.2 Kotlin

- **Hecho.** El host Android es una capa fina en Kotlin ([ADR-0001](../adr/0001-rust-first-android-host.md), [architecture](../architecture.md)); no hay código Kotlin ni versión del compilador o de la stdlib. La shell de UI sigue pendiente de [ADR-0002](../adr/0002-ui-shell-spike.md); este inventario no la elige.
- **Licencia.** `Apache-2.0`. La [FAQ de Kotlin](https://kotlinlang.org/docs/faq.html) dice que Kotlin se desarrolla bajo Apache 2.0; el [LICENSE de JetBrains/kotlin](https://github.com/JetBrains/kotlin/blob/master/license/LICENSE.txt) es Apache-2.0. Si la stdlib de Kotlin se empaqueta en el APK, aplican sus avisos; el compilador es herramienta de build.
- **Evaluación.** Compatible con GPL-3.0-or-later conservando licencia/avisos. **No verificado:** versión de Kotlin, stdlib empaquetada y avisos del artefacto concreto.
- **Revisión legal.** No se identifica un disparador específico más allá de los avisos generales en el APK.

#### 4.2.3 JDK 21

- **Hecho.** [`docs/development.md`](../development.md) menciona **JDK 21** para «cuando exista el host Android»; el README también lo cita como requisito futuro. No hay JDK en el árbol, no hay build Android y **no se afirma que OpenJDK ni una versión/distribución concreta estén instaladas**.
- **Decisión de la ola 2 (`DI-4`/`GOV-07`, aceptada el 2026-12-25).** Se usa **OpenJDK 21 solo como toolchain de build, sin empaquetar el JDK en la app**. No se elige ni se afirma aquí una distribución instalada (Temurin, Oracle JDK u otra) ni su versión exacta; el host Android aún no existe. Si en el futuro se planteara empaquetar un runtime Java, requeriría revisión legal específica.
- **Licencia.** Para **OpenJDK**, la página legal oficial publica el texto **GPLv2 + Classpath Exception** (`GPL-2.0-only WITH Classpath-exception-2.0`): `GPL-2.0-only` con una excepción para enlazar módulos independientes. La propia página advierte de que el paquete incluye componentes con licencias propias (cita, por ejemplo, Apache-2.0 y FreeType), que no se han inventariado. Otras distribuciones del JDK pueden tener términos distintos; no se han verificado ni elegido.
- **Evaluación.** El JDK es una **herramienta de compilación**; en un build Android normal no se empaqueta en el APK. La Classpath Exception no es lo mismo que «GPL-2.0-only a secas»; está pensada para permitir enlazar módulos independientes, pero el encaje exacto de la distribución y de cualquier runtime Java que se empaquetara debe confirmarse. **No se afirma compatibilidad automática.**
- **Revisión legal.** **Requiere confirmación/revisión legal** al fijar la distribución y si en algún momento se plantea empaquetar algún componente del JDK; `DEC-04`/`GOV-04` planifica la revisión legal profesional antes de la primera release pública y antes de redistribuir componentes del SDK. No se ha realizado esa revisión. **No verificado:** distribución o versión instalada, versión exacta del build y contenido del paquete.

#### 4.2.4 Gradle

- **Hecho.** Gradle es el build previsto del host Android: `AGENTS.md` §3 dice que «Android/Media3/Gradle aún no tienen comandos oficiales» y la issue #8 lo incluye en el inventario. No hay `build.gradle`, wrapper, versión ni plugins en el repo. **No se ha fijado versión.**
- **Licencia.** `Apache-2.0`: [gradle.org/license](https://gradle.org/license/) redirige al [`LICENSE` de gradle/gradle](https://github.com/gradle/gradle/blob/master/LICENSE), Apache-2.0.
- **Evaluación.** Compatible con GPL-3.0-or-later; es herramienta de build y no debe empaquetarse en el APK. Si en el futuro se versiona el wrapper o se distribuye una distribución de Gradle, habrá que conservar su aviso. Los plugins y dependencias que se añadan al build no están definidos en `docs/` y no se inventarían aquí; se revisarán al fijarse.
- **No verificado:** versión de Gradle, versión y licencia de plugins concretos, wrapper.

#### 4.2.5 Android SDK

- **Hecho.** [`docs/development.md`](../development.md) lo exige para «cuando exista el host Android»; el [product brief](../product-brief.md) apunta a Android TV 9–15 y la [hoja de ruta](../roadmap.md) a un APK por ABI. **No hay versión del SDK ni nivel de API fijados** y no hay proyecto Android.
- **Términos.** La página oficial de términos contiene el **Android Software Development Kit License Agreement** (no es una licencia open source estándar ni una licencia OSI). El texto consultado: concede una licencia limitada para usar el SDK con el fin de desarrollar aplicaciones para implementaciones compatibles de Android (§3.1); restringe copiar, modificar, redistribuir, descompilar o crear obras derivadas del SDK salvo lo permitido (§3.4); dice que el uso, reproducción y distribución de componentes del SDK cubiertos por una licencia OSS se rigen por esa licencia (§3.5); y que Google no adquiere derechos sobre las aplicaciones desarrolladas con el SDK (§4.1). Es un resumen de lectura, no una interpretación jurídica.
- **Evaluación.** Es un **caso aparte**: no se evalúa como «licencia compatible con GPL» porque no es una licencia de software libre. El SDK es una herramienta de build y no forma parte del APK; no se debe redistribuir el SDK. No se debe confundir el SDK (sujeto al acuerdo) con el código AOSP (mayoritariamente Apache-2.0). Los términos realmente aplicables dependen de la versión y de los componentes que se usen.
- **Revisión legal.** **Requiere revisión legal** antes de fijar el SDK/API level y de distribuir una build; no se ha hecho esa revisión. **No verificado:** versión, API level y componentes concretos.

#### 4.2.6 Android NDK

- **Hecho.** El proyecto necesitará NDK para la toolchain nativa Android ([ADR-0001](../adr/0001-rust-first-android-host.md): «dos toolchains (Rust y Android/NDK)»; [architecture](../architecture.md); [development.md](../development.md)). No hay versión fijada ni NDK en el árbol.
- **Licencia: dos capas que no hay que confundir.** El [`NOTICE` del proyecto NDK en AOSP](https://android.googlesource.com/platform/ndk/+/master/NOTICE) dice «Licensed under the Apache License, Version 2.0». Sin embargo, la [página oficial de descargas del NDK](https://developer.android.com/ndk/downloads) exige aceptar el **Android Software Development Kit License Agreement** antes de descargar (el texto mostrado llevaba fecha 28 de abril de 2026). Por tanto, **no se afirma sin matiz que el paquete NDK descargado sea solo Apache-2.0**: el código fuente del proyecto en AOSP lleva `NOTICE` Apache-2.0 y la descarga queda sujeta al acuerdo del SDK. El paquete incluye además toolchain y bibliotecas con licencias propias que no se han inventariado.
- **Evaluación.** El NDK es herramienta de build; no se empaqueta como tal, aunque el código nativo que compile sí forme parte del APK. La parte de licencia Apache-2.0 del código AOSP es compatible con GPLv3 conservando `NOTICE`; los términos de descarga y el contenido del paquete necesitan confirmación.
- **Revisión legal.** **Requiere revisión legal** (términos de descarga frente a `NOTICE`, componentes internos y versión concreta). **No verificado:** versión, términos aplicables al paquete descargado y componentes internos.

#### 4.2.7 FFmpeg (condicional; extensión de Media3)

- **Hecho y disparador.** [ADR-0001](../adr/0001-rust-first-android-host.md) (decisión 3) solo evaluará la extensión FFmpeg «para huecos reales de códecs o encapsulados, con revisión de licencia y patentes». [architecture.md](../architecture.md) repite la condición y [ADR-0003](../adr/0003-license.md) prohíbe `--enable-nonfree`. **No está decidido, no está en el árbol, no hay versión ni configuración de build.** La condición es el resultado del PoC de reproducción (AG-002 / [#2](https://github.com/skttbv/TiviRust/issues/2)).
- **Licencia (según FFmpeg).** La página oficial [FFmpeg License and Legal Considerations](https://ffmpeg.org/legal.html) dice que FFmpeg se licencia bajo **LGPL v2.1 o posterior**, pero incorpora partes y optimizaciones opcionales bajo **GPL v2 o posterior**; si se usan esas partes, la GPL se aplica a todo FFmpeg. La misma página indica que no está disponible bajo otras condiciones (en particular, no propietarias).
- **Build y obligaciones.** Para un build LGPL, la checklist de FFmpeg recomienda compilar **sin** `--enable-gpl` y **sin** `--enable-nonfree`, enlazar dinámicamente, distribuir el código fuente exacto de FFmpeg y su configuración, y cumplir los avisos. Un build con partes GPL pasa a ser GPL-2.0-or-later y exige revisar todo el build y las librerías externas. No se puede asumir que un build concreto cumpla ese checklist sin revisarlo.
- **Evaluación de compatibilidad.** La FSF considera `LGPL-2.1-or-later` compatible con GPLv2 y GPLv3, y `GPL-2.0-or-later` compatible con GPLv3 (eligiendo GPLv3 para el conjunto). En principio, ambos modos son compatibles con GPL-3.0-or-later **si** el build exacto y sus obligaciones se cumplen. `--enable-nonfree` no es una opción: queda prohibido por ADR-0003 y no es compatible con la distribución bajo GPL.
- **Patentes.** La licencia de FFmpeg no resuelve patentes de códecs (H.264/AVC, HEVC, AAC, etc.). La propia página de FFmpeg dice que no puede responder a si ciertos algoritmos están patentados y que la situación depende de la jurisdicción; cita las advertencias de patentes de ITU para H.264 y MPEG-4. **Requiere revisión legal profesional**, con independencia de que el build sea LGPL o GPL.
- **Extensión de Media3.** El [`README` del módulo `decoder_ffmpeg`](https://github.com/androidx/media/blob/release/libraries/decoder_ffmpeg/README.md) de la rama `release` consultada dice: el código del módulo es Apache-2.0, pero usarlo exige **compilar e incluir FFmpeg y librerías externas con licencias separadas**; el módulo no se publica en Google Maven y se construye a mano. El README describe `FfmpegAudioRenderer` (audio) y recomienda FFmpeg 6.0 en esa rama; eso es contexto de Media3, **no** una versión fijada por TiviRust. Debe verificarse si la extensión cubre el hueco real detectado (audio frente a vídeo/encapsulados) antes de asumir que es la solución.
- **Revisión legal.** **Requiere revisión legal profesional** del build, la licencia y las patentes antes de adoptarlo; **no decidido** y sin ADR que lo apruebe. **No verificado:** versión de FFmpeg, flags de configuración, librerías externas y si cubre el hueco detectado.

### 4.3 Datos no fijados o no verificados

| Dato | Estado |
|---|---|
| Versiones de Media3, Kotlin, Gradle, JDK, Android SDK, NDK y FFmpeg | **no fijadas** en `docs/`; no hay build Android. |
| Distribución y build exactos del JDK 21 | **Decisión `DI-4`/`GOV-07` (ola 2):** OpenJDK 21 solo como toolchain de build, sin empaquetar el JDK; no se afirma versión ni distribución instalada; el host Android no existe todavía. |
| Nivel de API, `minSdk`/`targetSdk` y componentes concretos del SDK | **no fijados**; el brief solo indica Android TV 9–15 como objetivo del MVP. |
| Dependencias transitivas de Media3/Kotlin/Gradle y sus plugins | **no verificadas**; no existen artefactos que inspeccionar. |
| Términos aplicables al paquete NDK descargado y sus componentes internos | **no verificado**; ver §4.2.6. |
| Configuración final de FFmpeg (`--enable-gpl`, librerías externas, enlazado) | **no decidida**; condicional. |
| Versión/de set de Phosphor, versión/pesos de Roboto, variantes Noto y Material Symbols | **no fijados**; assets no incorporados. |
| Versión de Python usada en CI | **no fijada** en el repo (solo «Python 3»). |
| Avisos y `NOTICE` de artefactos concretos | **no verificados**; no hay artefactos. |

## 5. Inventario C — assets aprobados y todavía no incorporados

[ADR-0004](../adr/0004-visual-parity-and-open-assets.md) aprueba una **lista cerrada** de librerías abiertas para iconografía y tipografía. Ninguna está incorporada: no hay archivos en el repo ni en un APK. La elección de set, archivos, versiones y tokens corresponde a **AG-008 / [#10](https://github.com/skttbv/TiviRust/issues/10)**; este inventario no la decide.

| Asset / familia | Uso previsto | Licencia | Estado | Fuente oficial | Evidencia de aprobación | Notas y obligaciones |
|---|---|---|---|---|---|---|
| **Phosphor Icons** | Iconografía de producto | `MIT` (Copyright © 2023 Phosphor Icons) | **aprobado, no incorporado** | [phosphor-icons/core](https://github.com/phosphor-icons/core) · [LICENSE](https://github.com/phosphor-icons/core/blob/main/LICENSE) | [ADR-0004](../adr/0004-visual-parity-and-open-assets.md); [visual-spec](../visual-spec.md) §3.4; [AGENTS.md](../../AGENTS.md) | Conservar el copyright y el permiso MIT en copias o porciones sustanciales; sin garantía. **No hay set, versión ni SVG en el repo.** |
| **Roboto** | Tipografía principal | `OFL-1.1` | **aprobado, no incorporado** | [Google Fonts Roboto](https://fonts.google.com/specimen/Roboto) · [OFL.txt](https://raw.githubusercontent.com/google/fonts/main/ofl/roboto/OFL.txt) | [ADR-0004](../adr/0004-visual-parity-and-open-assets.md); [visual-spec](../visual-spec.md) §3.2 | Conservar el aviso de copyright y el texto OFL; no vender la fuente por sí sola; las versiones modificadas siguen bajo OFL y no pueden usar nombres reservados sin permiso. La cabecera consultada (`Copyright 2011 The Roboto Project Authors`) no declara un nombre reservado; hay que comprobarlo en la versión que se incorpore. **No hay TTF en el repo.** |
| **Noto Sans** y variantes **Noto Sans Arabic, Hebrew, Georgian y SC** | Fallbacks para scripts no cubiertos por Roboto | `OFL-1.1` | **aprobado, no incorporado** | [Google Fonts Noto](https://fonts.google.com/noto) · [Notofonts](https://notofonts.github.io/) · OFL: [Noto Sans](https://raw.githubusercontent.com/google/fonts/main/ofl/notosans/OFL.txt), [Arabic](https://raw.githubusercontent.com/google/fonts/main/ofl/notosansarabic/OFL.txt), [Hebrew](https://raw.githubusercontent.com/google/fonts/main/ofl/notosanshebrew/OFL.txt), [Georgian](https://raw.githubusercontent.com/google/fonts/main/ofl/notosansgeorgian/OFL.txt), [SC](https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/OFL.txt) | [ADR-0004](../adr/0004-visual-parity-and-open-assets.md); [visual-spec](../visual-spec.md) §3.2; [AGENTS.md](../../AGENTS.md) | Mismas obligaciones OFL. Las cabeceras consultadas: Noto Sans y variantes, `Copyright 2022 The Noto Project Authors`; **Noto Sans SC: `Copyright 2014-2021 Adobe`, con nombre reservado «Source»**. Comprobar el OFL de cada archivo antes de subsetear o modificar. ADR-0004 permite también usar la fuente del sistema: eso no incorpora un asset, pero queda sujeto a los términos del dispositivo. **No hay TTF en el repo.** |
| **Material Symbols** | Alternativa abierta de iconografía si el spike visual lo justifica | `Apache-2.0` | **aprobado como alternativa, no incorporado** | [Google Fonts Icons](https://fonts.google.com/icons) · [material-design-icons](https://github.com/google/material-design-icons) (README: Apache 2.0) · [LICENSE](https://github.com/google/material-design-icons/blob/master/LICENSE) | [ADR-0004](../adr/0004-visual-parity-and-open-assets.md); [visual-spec](../visual-spec.md) §3.4 | Incluir licencia y avisos; conservar `NOTICE` si el paquete lo trae; señalar cambios. No es la opción elegida: solo aprobada como alternativa. **No hay iconos en el repo.** |
| **Assets de marca propios** (logo, icono, banner, splash, ilustraciones) | Identidad del producto | Licencia del proyecto (propios); no son de terceros | **no existen todavía** | — | [ADR-0004](../adr/0004-visual-parity-and-open-assets.md); [visual-spec](../visual-spec.md) §3.4 | Deben ser originales; no se usan logo, icono, paquete ni recursos de TiviMate. Se documentarán igual que cualquier asset cuando se creen. |

- **Evidencia de ausencia.** `git ls-files` (2026-12-24) no devuelve ningún archivo de fuente, icono o imagen versionado; no hay directorio `assets/` ni recursos Android; no hay APK. Por tanto **no se afirma que estos assets estén ya en el repo ni en el APK**: no lo están.
- **Aviso y atribución.** Al incorporar cualquier asset habrá que añadir a [third-party-notices.md](third-party-notices.md) el copyright, la licencia, la versión, la fuente, el hash y la atribución; y, al [registro de assets](asset-register.md), adoptado como registro oficial y gate de release por `DEC-02`/`GOV-02` y `DEC-03`/`GOV-03` (ola 2, 2026-12-25); además de la entrada correspondiente en este inventario y en el SBOM. La licencia OFL y sus particularidades se explican en la [sección 6](#6-evaluación-de-compatibilidad-con-gpl-30-or-later).
- **Lista cerrada.** Cualquier icono, fuente o asset distinto de esta lista (o de «fuentes propias o de OFL para texto de marca» que menciona ADR-0004) requiere decisión del owner y revisión de licencia y, si procede, ADR (`DEC-03`/`GOV-03`, aceptada en la ola 2); no se considera aprobado por aparecer en una tabla.
- **Sin marca de terceros.** La iconografía o tipografía abierta no sustituye a la marca propia; no se usan Google Sans, SF Pro, fuentes propietarias ni recursos de TiviMate. La referencia TiviMate se consulta, no se incorpora.

## 6. Evaluación de compatibilidad con GPL-3.0-or-later

### 6.1 Marco de la evaluación

El proyecto se distribuye bajo **GPL-3.0-or-later**. Una obra combinada que incorpore código de terceros solo puede distribuirse bajo GPL-3.0-or-later si las licencias de esos componentes lo permiten y se cumplen sus obligaciones. En resumen, y según las fuentes de la [sección 10](#10-fuentes-oficiales-y-verificación):

- Las licencias **permisivas** (MIT, BSD-like, Apache-2.0) son compatibles con GPLv3 conservando avisos; **Apache-2.0 es compatible con GPLv3 pero no con GPLv2**.
- **GPL-2.0-only es incompatible con GPLv3**: la FSF explica que no se pueden combinar y que la única salida sería relicenciar con permiso del titular. En cambio, **GPL-2.0-or-later sí es compatible con GPLv3**, porque GPLv3 es una de las opciones que permite.
- **LGPL-2.1-or-later es compatible con GPLv2 y GPLv3** (FSF), con sus propias obligaciones de enlazado, fuente y avisos.
- La **OFL-1.1** es una licencia de fuentes, no de software; permite empaquetar la fuente con software y exige aviso, licencia y condiciones (ver abajo).
- Los **términos del Android SDK** son un contrato distinto de una licencia OSS; se evalúan como «caso aparte» que requiere revisión legal.
- Las herramientas de build/CI **no se enlazan** con el producto; su licencia se revisa por cadena de suministro, no como compatibilidad de obra combinada.

Esta es una evaluación de ingeniería con fuentes públicas, **no asesoría legal**. «Compatible en principio» no significa que el cumplimiento de avisos, la disponibilidad de fuentes o las patentes estén resueltos.

**Actualización ola 2 (2026-12-25).** `DEC-04`/`GOV-04` acepta que la revisión legal profesional se planifique **antes de la primera release pública** (marca/*trade dress*, licencias/avisos y patentes si procede) y **antes de adoptar FFmpeg o redistribuir componentes del SDK**; no se ha realizado ninguna revisión legal profesional. `DI-4`/`GOV-07` acepta usar OpenJDK 21 solo como toolchain de build, sin empaquetar el JDK. La matriz de esta sección se mantiene como evaluación de ingeniería; las celdas «¿Revisión legal?» indican disparadores que `DEC-04` confirma, no revisiones ya hechas.

### 6.2 Matriz por licencia

| Licencia o términos | Dónde aparece en esta foto | Compatibilidad con GPL-3.0-or-later | Razonamiento y obligaciones principales | ¿Revisión legal? |
|---|---|---|---|---|
| `GPL-3.0-or-later` | Proyecto (crates propias) | Es la licencia del proyecto | Distribuir fuente correspondiente, `LICENSE` y avisos; no añadir restricciones. No es una dependencia de terceros. | No por compatibilidad; sí para cumplimiento de release |
| `MIT` | Phosphor Icons (asset aprobado, no incorporado); `actions/checkout` (CI) | Compatible | Permisiva; conservar aviso de copyright y permiso en copias o porciones sustanciales; sin garantía. | No por compatibilidad; avisos obligatorios |
| `Apache-2.0` | Media3, Material Symbols, Kotlin, Gradle (planificados o aprobados); también toolchain Rust (dev) | **Compatible con GPLv3** (no con GPLv2) | Concesión de patentes con terminación; incluir copia de la licencia, conservar avisos y `NOTICE` si existe, señalar cambios y atribuir. FSF y ASF coinciden en la compatibilidad con GPLv3. | **Sí** en avisos del APK y en Media3 + FFmpeg |
| `OFL-1.1` | Roboto; Noto Sans y variantes (assets aprobados, no incorporados) | Compatible para distribuir la fuente junto al software; **no es una licencia de software y la fuente no se relicencia a GPL** | Conservar copyright y texto OFL; no vender la fuente por sí sola; el conjunto de fuentes modificadas o no se distribuye bajo OFL; si se modifica, no usar nombres reservados sin permiso (Noto Sans SC declara «Source»). La FSF la describe como licencia libre copyleft para fuentes y no la recomienda para software. | **Sí** (avisos, incrustación y nombres reservados) |
| `PSF-2.0` | Python 3 (dev/CI) | Compatible | La FSF incluye la licencia de Python 2.0.1, 2.1.1 y posteriores como libre y compatible con GNU GPL; la página de Python 3 indica PSF License Version 2. Al ser herramienta no distribuida, no hay aviso en el producto. | No (no se distribuye) |
| BSD-like (2/3 cláusulas) | **Ningún componente identificado** en esta foto | Compatible en general | Permisiva; conservar aviso y disclaimer. Si se propone un componente BSD, se añade a la tabla y a los avisos. | No aplica hoy |
| `LGPL-2.1-or-later` | FFmpeg condicional (build por defecto) | **Compatible con GPLv2 y GPLv3** (FSF) | Cumplir la LGPL: avisos, acceso al código fuente, enlazado y posibilidad de relink; el checklist de FFmpeg recomienda build sin `--enable-gpl`/`--enable-nonfree` y enlazado dinámico. Revisar el build completo. | **Sí** (FFmpeg, build y patentes) |
| `GPL-2.0-or-later` | FFmpeg condicional si se habilitan partes GPL | **Compatible con GPLv3** eligiendo GPLv3 para el conjunto (FSF FAQ) | Todo el build de FFmpeg pasa a GPL; revisar partes, librerías externas, fuentes y avisos. | **Sí** (FFmpeg, build y patentes) |
| `GPL-2.0-only` | **Ningún componente identificado** en esta foto | **Incompatible con GPLv3** | La FSF indica que GPLv2-only no se puede combinar con GPLv3; exigiría relicencia con permiso del titular. No incorporar. | No aplica: no adoptar |
| Android SDK License Agreement | Android SDK (planificado) | **Caso aparte**: no es una licencia OSS; no se evalúa como compatibilidad GPL | Contrato de uso para desarrollar apps; restricciones de copia, modificación y redistribución (§3.4); componentes OSS por su licencia (§3.5); Google no adquiere derechos sobre las apps (§4.1). No redistribuir el SDK. | **Sí** |
| `Apache-2.0` (NOTICE AOSP) + términos de descarga del SDK | Android NDK (planificado) | Apache-2.0 para el código AOSP; los términos de descarga del paquete están por confirmar | Conservar `NOTICE`; revisar los componentes internos del paquete; no asumir que el `NOTICE` Apache-2.0 agota los términos de la descarga. | **Sí** (términos y versión) |
| `GPL-2.0-only WITH Classpath-exception-2.0` | JDK 21 si es OpenJDK; `DI-4`/`GOV-07`: solo toolchain de build, sin empaquetar el JDK; distribución/versión instalada no afirmadas | Excepción Classpath para enlazar módulos independientes; el JDK es herramienta de build y no se empaqueta. Si se empaqueta runtime, revisar. | Conservar licencia y avisos; el JDK incluye componentes con licencias propias; confirmar la distribución si se plantease empaquetar. | **Sí** si se empaqueta o redistribuye; `DEC-04` planifica la revisión legal antes de la release |
| `Apache-2.0` (Media3) + `LGPL-2.1-or-later`/`GPL-2.0-or-later` (FFmpeg) | Combinación condicional Media3 + extensión FFmpeg | Compatible en principio si se cumplen ambas licencias y el build; el código del módulo de Media3 es Apache-2.0 y FFmpeg se licencia aparte | Revisar el módulo `decoder_ffmpeg`, el build de FFmpeg, las librerías externas, los avisos y las patentes. | **Sí** (Media3 + FFmpeg) |

### 6.3 Excepciones y riesgos explícitos

1. **FFmpeg y patentes (condicional, abierto).** Aunque el modo LGPL o GPL sea compatible con GPL-3.0-or-later, las **patentes de códecs** son independientes de la licencia de copyright. La propia página de FFmpeg declara que no puede responder si ciertos algoritmos están patentados y que la situación depende de la jurisdicción. **Requiere revisión legal profesional** del build completo, las librerías externas y las patentes antes de adoptarlo. `--enable-nonfree` está prohibido por ADR-0003. No hay decisión de adoptarlo.
2. **Media3 + FFmpeg.** La extensión FFmpeg de Media3 es un módulo separado, Apache-2.0, que hay que compilar con FFmpeg y librerías externas con licencias propias; el README consultado no lo ofrece por Google Maven, describe `FfmpegAudioRenderer` (audio) y recomienda FFmpeg 6.0 en la rama `release`. **Requiere revisión legal** y verificar que cubre el hueco real; no se asume que un hueco de vídeo/encapsulados quede resuelto por esta extensión.
3. **Android SDK: no es open source estándar.** El SDK se rige por un acuerdo de licencia con restricciones (p. ej. §3.4 sobre copiar, modificar o redistribuir). No se debe redistribuir el SDK; el uso como herramienta de build no convierte los términos en una licencia GPL-compatible. **Requiere revisión legal** antes de fijar versión/API level y antes de distribuir una build.
4. **NDK: dos capas de términos.** `NOTICE` Apache-2.0 del código AOSP frente al Android SDK License Agreement que muestra la descarga oficial. **Requiere revisión legal** para confirmar qué términos rigen el paquete y sus componentes internos; no se afirma sin matiz que «el NDK sea solo Apache-2.0».
5. **JDK 21: solo toolchain de build (`DI-4`/`GOV-07`, aceptada el 2026-12-25).** Se usa OpenJDK 21 como herramienta de build, **sin empaquetar el JDK** en la app; OpenJDK usa GPL-2.0-only con Classpath Exception y otras distribuciones tienen términos propios. No se afirma qué distribución o versión esté instalada en ningún entorno y no hay host Android todavía. Si se planteara empaquetar algún runtime, **requiere revisión legal**; `DEC-04` planifica la revisión profesional antes de la primera release y antes de redistribuir componentes del SDK.
6. **OFL y fuentes.** La OFL no es una licencia de software: las fuentes no se relicencian a GPL, se distribuyen bajo OFL junto al software. Exige conservar copyright y licencia, no vender la fuente por sí sola, mantener las versiones modificadas bajo OFL y respetar los nombres reservados (Noto Sans SC declara «Source»). **Requiere revisión legal** de avisos, incrustación y nombres reservados si se usan fuentes concretas; las versiones y archivos no están fijados.
7. **Avisos en el APK y disponibilidad de fuente.** No hay APK ni binario de producto; por tanto, **no se ha verificado** el cumplimiento de avisos. Cuando exista, habrá que incluir `LICENSE`, avisos y `NOTICE` aplicables, textos OFL, avisos de `std` y de Media3/Kotlin/etc., y cumplir las obligaciones de fuente de GPL/LGPL. **Requiere revisión legal** antes de la primera release. El registro de [third-party-notices.md](third-party-notices.md) y el SBOM son la base, pero hoy son semilla.
8. **GPL-2.0-only es incompatible.** No se ha identificado ningún componente GPL-2.0-only en el inventario (Git es una herramienta local separada y no se distribuye ni enlaza). Si se propone uno, no entra sin relicencia/permiso del titular; la compatibilidad no se resuelve con una nota de este documento.
9. **Dependencias transitivas.** Solo se ha verificado el grafo actual de Cargo (dos paquetes). Media3, Kotlin, Gradle y sus plugins traerán dependencias transitivas cuando se fijen; habrá que incorporarlas al inventario, al SBOM y a los avisos. No se asume que baste con la licencia del componente directo.
10. **`std` de Rust.** Se enlaza en los binarios Rust; cuando se distribuya un APK habrá que incluir los avisos MIT/Apache-2.0 de `std`. Hoy no hay binario de producto, así que no hay aviso que distribuir.
11. **Más allá de la licencia.** La compatibilidad de licencias no agota el riesgo legal: marca, *trade dress*, patentes y otros derechos quedan fuera de esta evaluación. [ADR-0004](../adr/0004-visual-parity-and-open-assets.md) exige revisión legal específica de la comparación visual antes de una release pública; este inventario no la sustituye.
12. **Dependabot y cambios de licencia.** Dependabot propone actualizaciones, pero no evalúa licencias por el proyecto; cualquier PR de dependencias debe revisarse también por licencia, avisos y SBOM.

### 6.4 Disparadores de revisión legal

`DEC-04`/`GOV-04` (aceptada el 2026-12-25) planifica la revisión legal profesional antes de la primera release pública (marca/*trade dress*, licencias/avisos y patentes si procede) y antes de adoptar FFmpeg o redistribuir componentes del SDK; FFmpeg no se adopta sin ADR. La revisión **no se ha realizado**. Esta tabla es la lista de disparadores de ingeniería, no una opinión legal.

| Disparador | Cuándo | Estado en esta foto |
|---|---|---|
| FFmpeg (cualquier build) y patentes | Antes de aprobar o incorporar FFmpeg | Condicional; **no decidido**; `DEC-04`: revisión legal y ADR antes de adoptarlo |
| Media3 + extensión FFmpeg | Antes de elegir la extensión | Condicional; **no decidido**; `DEC-04` |
| Términos del Android SDK y del NDK; versión/API level | Al fijar versiones y antes de distribuir una build | Planificado; versiones **no fijadas**; `DEC-04`: revisión legal antes de redistribuir SDK |
| Distribución del JDK 21 y posible runtime empaquetado | Al crear el host Android | Decidido `DI-4`/`GOV-07`: OpenJDK 21 solo como toolchain de build, sin empaquetar; distribución/versión instalada no afirmada; si se empaqueta runtime, revisión legal |
| OFL, nombres reservados y avisos de fuentes | Antes de incorporar fuentes | Aprobado; **no incorporado** |
| Avisos/licencias en el APK y disponibilidad de fuentes GPL/LGPL | Antes de la primera release | **No hay APK**; pendiente |
| Cualquier dependencia o asset fuera de esta foto o de ADR-0004 | Antes de incorporarlo | No aprobado |
| Marca, *trade dress* y comparación visual | Antes de la primera release pública | Fuera de este documento; ADR-0004; `DEC-04` la incluye en la revisión legal planificada |

## 7. Fuera de esta foto / sin decisión

**Esta sección no inventaría ni evalúa licencias.** Solo delimita temas abiertos que la documentación menciona y que no se han decidido. **No se elige ni se recomienda ningún candidato**; los candidatos que se citan son los que aparecen en `docs/` y no implican aprobación, planificación ni compatibilidad de licencia. **Actualización ola 2:** la persistencia y el cifrado ya no están abiertos —AG-007/[ADR-0006](../adr/0006-persistence-and-credentials.md) quedó aceptado el 2026-12-25—, pero sus dependencias de Fase 1 **no están en el producto** y no se inventarían como presentes; el resto de temas sigue abierto.

| Tema | Estado y candidatos mencionados en docs (no elegidos) | Dónde se decide | Tratamiento aquí |
|---|---|---|---|
| Persistencia y cifrado de credenciales | **Aceptado en AG-007/[ADR-0006](../adr/0006-persistence-and-credentials.md) (2026-12-25):** SQLite embebido con `rusqlite` (`bundled`, síncrono) y cifrado de campo AES-256-GCM con claves envueltas por KEK no exportable de Android Keystore; sin SQLCipher en el MVP. La implementación (`tivirust-storage`, migraciones, cifrado, pruebas) es de Fase 1 y **no se ha hecho**. `rusqlite`, criptografía, `unicode-normalization` y demás dependencias que introduzca **no están en `Cargo.toml`/`Cargo.lock` ni en el SBOM actual**; se inventariarán, licenciarán y añadirán a avisos/SBOM al implementarlas. El spike de escritorio (`spikes/persistence/`) es aislado y no es producto. | **AG-007 / [#18](https://github.com/skttbv/TiviRust/issues/18)** (decisión aceptada); implementación en **Fase 1** | Fuera de esta foto: no se declara ninguna dependencia como presente ni se evalúa su licencia aquí; se hará al fijar el lockfile en Fase 1. |
| Frontera Rust↔Kotlin | JNI y UniFFI son candidatos sin decisión; [backlog](../agents/backlog.md) lo asigna a AG-003. | **AG-003 / [#17](https://github.com/skttbv/TiviRust/issues/17)**; ADR futuro | Fuera: no se inventaría ni se elige. |
| Shell de UI | NSH (Rust) frente a Jetpack Compose for TV (Kotlin); [ADR-0002](../adr/0002-ui-shell-spike.md) sigue pendiente del spike. | **ADR-0002 / AG-001 / [#1](https://github.com/skttbv/TiviRust/issues/1)** | Fuera: no se elige ni se evalúa licencia. |
| Red / HTTP | [architecture.md](../architecture.md) cita `reqwest` + `rustls` como «candidato»; no hay decisión. | Fase 0 / ADR futuro | Fuera: no se inventaría. |
| PoC de reproducción y huecos de códecs | Media3 es planificado; el resultado del PoC y los huecos condicionan FFmpeg. | **AG-002 / [#2](https://github.com/skttbv/TiviRust/issues/2)** | Solo se registra el disparador de FFmpeg; no se decide herramienta. |
| Empaquetado, firma y SBOM del APK | No hay APK; el SBOM inicial cubre solo el workspace. | **AG-006 / [#4](https://github.com/skttbv/TiviRust/issues/4)** | Fuera de este inventario; se enlaza el [SBOM inicial](sbom/README.md). |
| Fixtures y matriz de dispositivos | Sin decisión; todos los fixtures deben ser sintéticos. | **AG-009 / [#19](https://github.com/skttbv/TiviRust/issues/19)** | Fuera; no se inventarían datos ni assets. |
| Iconos, fuentes y tokens concretos | ADR-0004 aprueba familias; AG-008 decide set, archivos, versiones y tokens. | **AG-008 / [#10](https://github.com/skttbv/TiviRust/issues/10)** | Solo se listan las familias aprobadas; no hay archivos ni versiones. |
| Integraciones futuras (Trakt, OpenSubtitles, SMB, cast, voz, etc.) | Aparecen en fases posteriores de la [hoja de ruta](../roadmap.md); no están comprometidas para esta foto. | Roadmap / issues futuras | Fuera; no inventariadas. |
| Cualquier otro componente no listado | No aprobado por este documento. | [AGENTS.md](../../AGENTS.md) §5; revisión de licencia | No se añade hasta revisión y actualización de este inventario, SBOM y avisos. |

## 8. Riesgos y límites

### 8.1 Riesgos

| Riesgo | Impacto | Estado / mitigación propuesta |
|---|---|---|
| Fijar versiones de Android/Gradle/Media3/Kotlin/JDK/SDK/NDK sin revisar licencias, avisos y dependencias transitivas | Medio–alto | Revisar al fijar cada versión; actualizar este inventario, el SBOM y los avisos; gate antes de release. Hoy las versiones no están fijadas. |
| FFmpeg y patentes de códecs | **Alto** | Condicional; no adoptar sin ADR y revisión legal profesional de build y patentes; `--enable-nonfree` prohibido. |
| Términos del Android SDK y del NDK | Medio–alto | Revisión legal antes de fijar versión/API level; no redistribuir el SDK; confirmar términos del paquete NDK. |
| JDK 21 (`DI-4`/`GOV-07`, aceptada) | Bajo–medio | OpenJDK 21 solo como toolchain de build, sin empaquetar el JDK; no se afirma versión ni distribución instalada; confirmar términos si se plantease empaquetar runtime. |
| Dependencias nuevas de AG-007 (Fase 1) | Medio | `rusqlite` (`bundled`, MIT según ADR-0006), crates de criptografía/HMAC y normalización **no están hoy en el workspace**; al implementar `tivirust-storage` se fijarán versiones, se verificarán licencias compatibles, avisos y SBOM. El ADR-0006 las cita como candidatas, no como presentes. |
| Avisos/licencias incompletos en un futuro APK | Medio | [third-party-notices.md](third-party-notices.md) + SBOM + revisión legal; incluir `LICENSE`, `NOTICE`, OFL y avisos de `std`/Media3/etc. No hay APK que verificar todavía. |
| OFL, nombres reservados y modificación de fuentes | Medio | Registrar copyright/licencia/RFN por archivo; conservar avisos; no vender fuentes por separado; revisar antes de subsetear o modificar. |
| Dependencias transitivas desconocidas | Medio | Solo el grafo Cargo actual está verificado. Al incorporar Media3/Kotlin/Gradle, enumerar transitivas y añadirlas a inventario, SBOM y avisos. |
| Herramientas de CI no fijadas (Python, imagen `ubuntu-latest`) | Bajo–medio | No afecta al binario; sí a reproducibilidad y superficie de CI. Fijar imagen/versiones cuando el build madure. |
| Fuentes oficiales que cambian o no fueron accesibles | Bajo | Fecha de consulta registrada; gnu.org se consultó en copia archivada; datos no confirmados marcados «no verificado»; revalidar antes de release. |
| Entorno legal no evaluado (marca, *trade dress*, patentes, otros derechos) | Medio–alto | Requiere revisión legal profesional; ADR-0004 ya la exige antes de una release pública y `DEC-04`/`GOV-04` (aceptada) la planifica antes de la primera release y antes de adoptar FFmpeg o redistribuir SDK. No realizada; este documento no la sustituye. |
| Entrada de una licencia incompatible (p. ej. GPL-2.0-only) | **Alto** si entra | Política de [AGENTS.md](../../AGENTS.md) §7 y ADR-0003; no incorporar; revisar cada dependencia nueva. |

### 8.2 Límites de esta revisión

- **Foto de Fase 0, no de release.** El inventario describe el commit base `1c04776`: no hay app Android, APK, host Kotlin ni dependencias Rust de terceros. No es el inventario de una release futura ni describe un binario que no existe.
- **Versiones Android sin fijar.** Media3, Kotlin, JDK, Gradle, SDK, NDK y FFmpeg no tienen versión decidida en `docs/`; sus licencias y obligaciones deben revalidarse al fijarlas. Las dependencias transitivas tampoco se conocen.
- **Sin escáner ni auditoría.** No se ejecutó un escáner de licencias, no se hizo auditoría de vulnerabilidades/CVE, no se validó el SBOM contra el esquema oficial de CycloneDX y no se generó un SBOM en este documento. Tampoco se ejecutó un build Android.
- **Fuentes externas.** Se consultaron el 2026-12-24; pueden cambiar. Las páginas de gnu.org devolvieron 403 desde esta red y se consultaron copias archivadas, indicadas en la [sección 10](#10-fuentes-oficiales-y-verificación); los datos no confirmados se marcan «no verificado».
- **No es asesoría legal.** No hay dictamen legal ni revisión profesional de patentes, marca o *trade dress*; no se afirma cumplimiento legal absoluto. La calificación final de compatibilidad y obligaciones corresponde a revisión legal profesional.
- **Exclusiones.** No se ha usado ni inventariado `local/reference/tivimate/` ni informes internos; no se incluyen datos reales, credenciales, listas, capturas ni fixtures de proveedores.
- **Verificación independiente pendiente.** Este documento es una revisión de ingeniería; la revisión independiente del PR y la revisión legal profesional quedan pendientes.

## 9. Decisiones que necesita el owner

Ninguna de estas decisiones se ha aplicado por iniciativa de esta sesión. No se propone cambiar la licencia GPL-3.0-or-later, el alcance ni ADR-0004; las familias de assets ya aprobadas no necesitan una nueva decisión. Las versiones concretas de Media3/Kotlin/Gradle/SDK/NDK no se piden al owner ahora: corresponden al PoC y a AG-006 y quedan «no fijadas» en este inventario.

| ID local | Decisión que necesita el owner | Recomendación de ingeniería | Momento | Estado tras la ola 2 (2026-12-25) |
|---|---|---|---|---|
| **DI-1** (enlaza con DEC-04 del [README](README.md) y de [governance-review.md](governance-review.md)) | ¿Se condiciona la adopción de **FFmpeg** y el uso/redistribución de componentes del **Android SDK/NDK** a revisión legal profesional y, en el caso de FFmpeg, a un ADR? | Sí: no adoptar FFmpeg sin ADR y revisión de build, licencia y patentes; mantener `--enable-nonfree` prohibido (ya en ADR-0003); revisar los términos del SDK/NDK al fijar versiones; no redistribuir el SDK. | Antes de incorporar FFmpeg o fijar el stack Android. | **Aceptada** vía `DEC-04`/`GOV-04`: no adoptar FFmpeg sin ADR y revisión legal profesional; mantener `--enable-nonfree` prohibido; revisión legal antes de FFmpeg o de redistribuir SDK. **FFmpeg no adoptado ni revisado; revisión legal pendiente.** |
| **DI-2** (DEC-04 del [README](README.md) y de [governance-review.md](governance-review.md)) | ¿Se aprueba el alcance de la revisión legal de licencias y avisos antes de la primera release: avisos en el APK, Media3 + FFmpeg, OFL/nombres reservados y disponibilidad de fuentes GPL/LGPL? | Sí; incluirla como gate de release; este documento es entrada, no sustituto. | Antes de la primera release pública y de incorporar Media3/contenido de terceros. | **Aceptada** vía `DEC-04`/`GOV-04`: revisión legal profesional antes de la primera release (marca/*trade dress*, licencias/avisos y patentes si procede). **No realizada**; el owner decide alcance y profesional. |
| **DI-3** (D7 del [README](README.md) y DEC-02 de [governance-review.md](governance-review.md); D7 del [registro de privacidad](privacy-risk-register.md)) | ¿Se adopta [third-party-notices.md](third-party-notices.md) como registro y gate de avisos y dónde se publican (p. ej. `NOTICE` raíz o pantalla de licencias en la app)? | Sí al registro y al gate; decidir el formato/ubicación antes de que exista APK; incluir `std`, Media3, Kotlin y los assets cuando se incorporen. | Antes de la primera release / del primer APK. | **Aceptada** vía `DEC-02`/`GOV-02`: `third-party-notices.md` y `asset-register.md` adoptados como registros oficiales y gate de release; `NOTICE` raíz a valorar cuando exista APK. **Sin APK ni release todavía.** |
| **DI-4** (decisión técnica con efecto de licencia; enlaza con DI-4 del [README](README.md)) | ¿Qué distribución de **JDK 21** se usará y se confirma que será solo herramienta de build? | Usar una distribución OpenJDK verificable (`GPL-2.0-only WITH Classpath-exception-2.0`) y no empaquetar el JDK; confirmar términos si se plantease empaquetar runtime. | Al crear el host Android. | **Aceptada** como `GOV-07`: OpenJDK 21 **solo como toolchain de build, sin empaquetar el JDK**. No se afirma versión ni distribución instalada; el host Android no existe; sin revisión legal de la distribución concreta. |

No se identifican más decisiones de owner para esta foto. Las decisiones sobre persistencia/cifrado (AG-007) quedaron aceptadas en [ADR-0006](../adr/0006-persistence-and-credentials.md) el 2026-12-25 y no se implementan en esta rama; las dependencias que introducirá en Fase 1 no se declaran presentes. Siguen siendo de sus tareas y ADR correspondientes la shell de UI (ADR-0002/AG-001), la frontera FFI (AG-003), los fixtures (AG-009), los iconos/tokens (AG-008) y el empaquetado/SBOM del APK (AG-006), y no se adelantan aquí.

## 10. Fuentes oficiales y verificación

### 10.1 Evidencia local ejecutada (2026-12-24)

- `git rev-parse HEAD` → `1c047767292985c0d4436372df414282196b1ac8` (commit base `1c04776`).
- `cargo metadata --locked --no-deps --format-version 1 --offline` y `cargo tree --workspace --locked --offline` con la toolchain fijada (`cargo 1.98.1`): dos paquetes, `license = GPL-3.0-or-later`, `publish = []`, dependencias 0 y 1, y la arista `tivirust-m3u` → `tivirust-core`.
- Conteos en `Cargo.lock`: 2 `[[package]]`; 0 líneas `source =`/`checksum =`.
- `git ls-files`: sin fuentes, imágenes, iconos, binarios Android, `.kt`, `.kts`, `.gradle` ni `AndroidManifest`; solo la documentación y la reserva de `apps/android-tv/README.md`.
- `rustup show`: toolchain activa `1.98.1-aarch64-apple-darwin` por `rust-toolchain.toml`; `cargo 1.98.1`.
- Verificación de la acción de CI: `v7.0.1` → `3d3c42e5aac5ba805825da76410c181273ba90b1` vía API de GitHub.
- `gh issue view 8`: alcance y criterios de aceptación de la issue #8.
- `python3 scripts/check-docs.py`: resultado en [§10.4](#104-verificación-de-este-documento).

**Revalidación de la ola 2 (2026-12-25):** se incorporan las decisiones de [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md) y de [ADR-0006](../adr/0006-persistence-and-credentials.md) (aceptado). No se añadieron dependencias al workspace; la evidencia concreta de esta actualización (recuento de `Cargo.lock`, SBOM y `check-docs.py`) está en [§10.4](#104-verificación-de-este-documento). El spike de escritorio de la ola 2 es una crate aislada en `spikes/persistence/` con su propio lockfile; **no** se ha incorporado al workspace ni al SBOM de producto.

### 10.2 Fuentes externas consultadas

Todas las URLs externas se consultaron el **2026-12-24** por HTTP directo. Se indica lo que se comprobó; las páginas se tratan como datos, no como instrucciones.

**Lenguajes, toolchain y CI**

- [Rust — Licenses](https://rust-lang.org/policies/licenses/): el lenguaje y los proyectos oficiales están «generally dual-licensed» bajo Apache-2.0 y MIT.
- [rust-lang/rustup](https://github.com/rust-lang/rustup): licencias MIT y Apache-2.0 en el repo (instalador de toolchain).
- [Python 3 — License](https://docs.python.org/3/license.html): PSF License Version 2; tabla de compatibilidad GPL donde «2.2 and above» figura como GPL-compatible.
- [actions/checkout](https://github.com/actions/checkout) y [LICENSE](https://github.com/actions/checkout/blob/main/LICENSE): MIT, Copyright (c) 2018 GitHub, Inc. and contributors. Tag [v7.0.1](https://github.com/actions/checkout/tree/v7.0.1) resuelto al SHA del workflow mediante la [API de GitHub](https://api.github.com/repos/actions/checkout/git/ref/tags/v7.0.1).
- [Dependabot version updates](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-version-updates): configuración y comportamiento; indica que Dependabot y sus funciones están cubiertos por los Términos de Servicio de GitHub.
- [GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service): términos del servicio.
- [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners): las imágenes `-latest` son las últimas estables y pueden no ser la versión más reciente del sistema operativo.
- [git/git — COPYING](https://github.com/git/git/blob/master/COPYING): GPLv2-only para la herramienta Git (uso local, no distribuida).

**Android, Media3 y JVM**

- [androidx/media — LICENSE](https://github.com/androidx/media/blob/release/LICENSE): Apache-2.0.
- [Media3 — módulo `decoder_ffmpeg`](https://github.com/androidx/media/blob/release/libraries/decoder_ffmpeg/README.md): el código del módulo es Apache-2.0; exige compilar e incluir FFmpeg y librerías externas con licencias separadas; no se publica en Google Maven; documenta `FfmpegAudioRenderer`; recomienda FFmpeg 6.0 en la rama consultada.
- [Kotlin FAQ](https://kotlinlang.org/docs/faq.html): Kotlin se desarrolla bajo Apache 2.0. [JetBrains/kotlin — LICENSE](https://github.com/JetBrains/kotlin/blob/master/license/LICENSE.txt): Apache-2.0.
- [Gradle — License](https://gradle.org/license/): redirige al [`LICENSE` de gradle/gradle](https://github.com/gradle/gradle/blob/master/LICENSE), Apache-2.0.
- [Android Studio / SDK — Terms and conditions](https://developer.android.com/studio/terms): texto del Android Software Development Kit License Agreement (incluye §3.1, §3.4, §3.5 y §4.1 citados en §4.2.5).
- [Android Open Source Project — Licenses](https://source.android.com/docs/setup/about/licenses): Apache-2.0 es la licencia preferida para AOSP; contexto para distinguir AOSP del acuerdo del SDK.
- [Android NDK — Downloads](https://developer.android.com/ndk/downloads): exige aceptar el Android Software Development Kit License Agreement antes de descargar (texto mostrado con fecha 28 de abril de 2026).
- [Android NDK — NOTICE](https://android.googlesource.com/platform/ndk/+/master/NOTICE): «Licensed under the Apache License, Version 2.0».
- [OpenJDK — Legal](https://openjdk.org/legal/) y [GPLv2 + Classpath Exception](https://openjdk.org/legal/gplv2+ce.html): texto de la licencia y excepción; notas sobre componentes con otras licencias (p. ej. Apache-2.0, FreeType).
- [FFmpeg — License and Legal Considerations](https://ffmpeg.org/legal.html): LGPL-2.1-or-later; partes opcionales GPL-2.0-or-later; checklist de cumplimiento LGPL; advertencias sobre patentes.

**Assets**

- [phosphor-icons/core](https://github.com/phosphor-icons/core) y [LICENSE](https://github.com/phosphor-icons/core/blob/main/LICENSE): MIT, Copyright (c) 2023 Phosphor Icons.
- [Google Fonts — Roboto](https://fonts.google.com/specimen/Roboto) y [OFL.txt de Roboto](https://raw.githubusercontent.com/google/fonts/main/ofl/roboto/OFL.txt): OFL-1.1; Copyright 2011 The Roboto Project Authors; sin nombre reservado en la cabecera consultada.
- [Google Fonts — Noto](https://fonts.google.com/noto), [notofonts](https://notofonts.github.io/) y los OFL de [Noto Sans](https://raw.githubusercontent.com/google/fonts/main/ofl/notosans/OFL.txt), [Arabic](https://raw.githubusercontent.com/google/fonts/main/ofl/notosansarabic/OFL.txt), [Hebrew](https://raw.githubusercontent.com/google/fonts/main/ofl/notosanshebrew/OFL.txt), [Georgian](https://raw.githubusercontent.com/google/fonts/main/ofl/notosansgeorgian/OFL.txt) y [SC](https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/OFL.txt): OFL-1.1; Noto Sans SC con Copyright 2014-2021 Adobe y nombre reservado «Source».
- [Google Fonts Icons](https://fonts.google.com/icons) y [google/material-design-icons](https://github.com/google/material-design-icons): Material Symbols; el README declara Apache License 2.0; [LICENSE](https://github.com/google/material-design-icons/blob/master/LICENSE).
- [SIL Open Font License 1.1 — texto oficial](https://openfontlicense.org/open-font-license-official-text/): condiciones citadas (aviso y licencia, no venta aislada, versiones modificadas bajo OFL, nombres reservados). [OFL FAQ](https://openfontlicense.org/ofl-faq/).

**Licencias y compatibilidad**

- [FSF — Various Licenses and Comments about Them](https://www.gnu.org/licenses/license-list.html): Apache-2.0 compatible con GPLv3 y no con GPLv2; GPLv2-only no compatible con GPLv3; LGPL-2.1 compatible con GPLv2 y GPLv3; licencia de Python compatible con GPL; descripción de la OFL. **www.gnu.org devolvió 403 desde esta red**; el contenido se consultó en la copia archivada: [lista de licencias (Internet Archive)](https://web.archive.org/web/2025id_/https://www.gnu.org/licenses/license-list.html).
- [FSF — GPL FAQ](https://www.gnu.org/licenses/gpl-faq.html): secciones `#v2v3Compatibility` y `#AllCompatibility` (no se pueden combinar GPLv2-only y GPLv3; GPLv2-or-later sí; matriz). **Consultada en la copia archivada**: [GPL FAQ (Internet Archive)](https://web.archive.org/web/2025id_/https://www.gnu.org/licenses/gpl-faq.html).
- [Apache Software Foundation — Apache License v2.0 and GPL Compatibility](https://www.apache.org/licenses/GPL-compatibility.html): la FSF considera Apache-2.0 compatible con GPLv3; no con GPLv2.
- [SPDX License List](https://spdx.org/licenses/): identificadores SPDX usados en las tablas.
- [Issue #8 de TiviRust](https://github.com/skttbv/TiviRust/issues/8): alcance y criterios de aceptación.
- [Decisiones del owner — ola 2 (2026-12-25)](../decisions/2026-12-25-wave-2.md): AG-007/ADR-0006, `DI-4`/`GOV-07` y resto de decisiones aplicadas en esta actualización (fuente interna).
- [ADR-0006: persistencia local y credenciales](../adr/0006-persistence-and-credentials.md) (aceptado el 2026-12-25) y su [anexo de evidencia](../spikes/persistence.md): `rusqlite` (`bundled`), AES-256-GCM de campo, Keystore y límites; no implementado en producto.
- Fuentes primarias del repo: [`Cargo.toml`](../../Cargo.toml), [`Cargo.lock`](../../Cargo.lock), [`Cargo.toml` de core](../../crates/tivirust-core/Cargo.toml), [`Cargo.toml` de m3u](../../crates/tivirust-m3u/Cargo.toml), [`rust-toolchain.toml`](../../rust-toolchain.toml), [`ci.yml`](../../.github/workflows/ci.yml), [`dependabot.yml`](../../.github/dependabot.yml), [`check-docs.py`](../../scripts/check-docs.py), [`LICENSE`](../../LICENSE), [ADR-0003](../adr/0003-license.md), [ADR-0004](../adr/0004-visual-parity-and-open-assets.md).

### 10.3 Fuentes no verificadas o parcialmente verificadas

- **gnu.org en vivo.** La lista de licencias y la FAQ de la FSF devolvieron HTTP 403 desde esta red; se consultaron copias archivadas (2025) de esas mismas páginas, enlazadas arriba. No se ha verificado la versión en vivo a la fecha de consulta.
- **NDK.** Se verificaron el `NOTICE` Apache-2.0 del código AOSP y el Android SDK License Agreement que muestra la página de descarga; no se ha verificado qué términos rigen el paquete descargado ni el inventario de sus componentes internos. Marcado «no verificado» / requiere revisión legal.
- **JDK 21.** Se verificó la licencia de OpenJDK; no se ha elegido distribución ni verificado sus términos concretos.
- **FFmpeg.** Se verificó su página legal; no hay versión, build, flags ni librerías externas decididos. No se ha verificado ninguna configuración concreta.
- **Versiones y artefactos futuros.** No se han verificado versiones, dependencias transitivas ni avisos de Media3/Kotlin/Gradle/SDK/NDK porque no están fijados; no hay build ni APK que inspeccionar.
- **Assets.** No hay versiones, archivos ni avisos concretos incorporados; las cabeceras OFL consultadas corresponden a los ficheros actuales de `google/fonts` y habrá que revalidarlas al fijar la versión.
- **Dependencias de AG-007 (Fase 1).** No están en el workspace ni en `Cargo.lock`; sus versiones, licencias y avisos se revalidarán al fijar el lockfile de `tivirust-storage`. El ADR-0006 y el spike de escritorio citan `rusqlite` `bundled` y otras candidatas; este inventario no las declara presentes ni verifica sus licencias de forma independiente.
- **OpenJDK 21 (`DI-4`/`GOV-07`).** La decisión de usarlo solo como toolchain de build está aceptada; no se ha verificado que OpenJDK 21 esté instalado en el entorno, ni una versión o distribución concreta, ni sus términos de paquete.

### 10.4 Verificación de este documento

- **Revisión inicial (2026-12-24):** `python3 scripts/check-docs.py` (workdir del worktree, tras integrar los hermanos de `docs/compliance/`): **OK** — `41 ficheros Markdown, 696 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios`. Verificado por el Lead tras integrar la rama: `./scripts/check.sh` → OK (formato, Clippy, tests, doctests, rustdoc); SBOM y 36 pruebas del tooling → OK.
- **Actualización ola 2 (2026-12-25):** comprobaciones ejecutadas y su salida constan en la sección de verificación de [`README.md`](README.md) y en la nota de la ola 2. Incluyen `python3 scripts/check-docs.py` y las comprobaciones de frescura del SBOM (`python3 tools/sbom/validate_sbom.py --check` y `python3 tools/sbom/generate_sbom.py --check` → OK, sin cambios: 2 componentes, 1 arista, SHA-256 `c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6`). El recuento de `Cargo.lock` se mantiene en 2 paquetes y 0 líneas `source =`/`checksum =`.
- **No verificado en esa tarea documental:** build Android/APK, ruleset/branch protection configurado, instalación/versión de OpenJDK 21, dependencias de AG-007 en producto, revisión legal profesional, revisión independiente del PR ni pruebas de dispositivo (la primera ejecución del CI en GitHub consta en la verificación de integración).
- **Verificación de integración (Lead, 2026-12-25):** `Cargo.toml`/`Cargo.lock` raíz sin cambios (2 paquetes propios, 0 `source =`/`checksum =`); `python3 tools/sbom/validate_sbom.py --check` → OK; `python3 scripts/check-docs.py` → `OK: 56 ficheros Markdown, 995 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.`; `./scripts/check.sh` → OK; `python3 scripts/check-secrets.py` → 187 ficheros, sin secretos aparentes. El spike de escritorio tiene su propio lockfile fuera del workspace y no altera el SBOM. Al abrir el PR #24, el job `SBOM` del workflow se ejecutó en GitHub Actions (run `51762577936`) y pasó en verde; el ruleset que haría obligatorio el check sigue pendiente del owner.

## 11. Mantenimiento

1. **Actualizar este documento** al añadir o quitar una dependencia, un asset, una herramienta de build o un componente del host Android; al fijar versiones hoy «no fijadas»; al implementar AG-007 en Fase 1 (incluidas las dependencias de `tivirust-storage`); al cerrarse AG-002, AG-003, AG-008 o AG-009; y antes de cada release. AG-007/[ADR-0006](../adr/0006-persistence-and-credentials.md) ya está aceptado (2026-12-25), sin que sus dependencias estén todavía en el producto.
2. **SBOM y avisos en el mismo PR:** si cambian `Cargo.toml`, `Cargo.lock` o los componentes, regenerar el [SBOM](sbom/README.md) y actualizar [third-party-notices.md](third-party-notices.md) con fuente, versión, licencia, copyright, hash y atribución.
3. **Revalidar las fuentes oficiales** de las licencias de las versiones que se fijen (incluidas las de `rusqlite`/criptografía/normalización al implementar `tivirust-storage`) y los disparadores de revisión legal de la [sección 6.4](#64-disparadores-de-revisión-legal); `DEC-04`/`GOV-04` exige planificar la revisión legal profesional antes de la primera release y antes de FFmpeg o de redistribuir SDK. Las URLs pueden cambiar y las licencias también.
4. **No convertirlo en una certificación:** si se realiza una revisión legal externa, enlazarla y fecharla como documento aparte; este inventario sigue siendo revisión de ingeniería.
5. **No añadir datos reales:** sin credenciales, URLs completas de proveedores, listas, capturas con datos personales ni material de referencia TiviMate en este documento.
6. **No inventar:** si un dato no consta o no se puede verificar, escribir «no verificado» o «no fijado» y no rellenarlo por suposición.
