# Registro de assets y su procedencia

**Estado:** registro oficial y gate de release (adoptado por las decisiones de la ola 2, 2026-12-25); **sin filas de producto**; auditoría de assets versionados en los spikes en §1.1 · **Fecha:** 2026-12-24 · **Actualización ola 2:** 2026-12-25 · **Reconciliación de integración:** 2026-12-25 · **Continuación de Fase 0:** 2026-12-25 · **Base:** `1c04776` · **Issue:** [#8](https://github.com/skttbv/TiviRust/issues/8) (cerrada como entregada en la continuación) · **Rama:** `docs/issue-008-licensing-sbom` (revisión inicial); actualización en `docs/wave2-data-governance`; reconciliación en `integration/wave-1`; continuación en `docs/cierre-fase-0`

> **No es una política nueva ni una declaración de cumplimiento.** Es un registro documental de ingeniería para dejar trazabilidad de la procedencia de los assets (iconos, fuentes, ilustraciones, imágenes, sonidos, layouts y cualquier otro recurso) que se incorporen a TiviRust. La ola 2 (2026-12-25) lo **adopta como registro oficial y como puerta previa a la incorporación y gate de release** (`DEC-02`/`GOV-02` y `DEC-03`/`GOV-03`; ver [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md) y [`governance-review.md`](governance-review.md)); cualquier asset fuera de la lista de [ADR-0004](../adr/0004-visual-parity-and-open-assets.md) o con una licencia nueva exige decisión del owner y, si procede, ADR. La adopción **no crea assets ni filas**: el registro sigue **sin filas de producto**; no hay ningún asset de terceros incorporado y no se ha verificado ningún cumplimiento. La integración de la ola 2 añadió prototipos en `spikes/` con recursos propios y algunos ficheros de terceros (un wrapper jar y un texto de licencia), auditados en [§1.1](#11-auditoría-de-assets-versionados-en-los-spikes-2026-12-25) sin abrir filas.

> **Continuación de Fase 0 (2026-12-25).** La [segunda instrucción del owner](../decisions/2026-12-25-continuacion-fase-0.md) acepta [ADR-0007](../adr/0007-ffi-boundary.md) (UniFFI principal/JNI escape; no implementado) y configura el ruleset `Proteger main` (PR + checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; 0 aprobaciones obligatorias por maintainer único; sin bypass; la revisión independiente sigue siendo requisito de proceso), pero **no crea assets, no añade filas y no cierra el gate de Fase 0** (TV real D01–D03 pendiente, [#29](https://github.com/skttbv/TiviRust/issues/29)/AG-011; 18/20 a 1 h no demostrado; AG-010 abierto). Sigue sin haber release ni identidad de marca implementada; la auditoría de §1.1 no cambia.

## 1. Estado actual

- **No hay ningún asset de producto registrado.** No hay iconos, fuentes, ilustraciones, imágenes, sonidos ni layouts de terceros incorporados para producto; TiviRust todavía no tiene app Android de producto ni identidad visual implementada. Tampoco hay assets propios de marca versionados. Que el registro esté adoptado como oficial y gate de release (ola 2) no cambia esta ausencia.
- **Los spikes de la ola 2 (no producto) tienen recursos propios y ningún asset de terceros de diseño.** `spikes/ui-shell/compose/` dibuja sus iconos con `Canvas` (`Icons.kt`) y usa XML propios de valores; `spikes/playback/` tiene layout/drawable/valores propios; `spikes/ffi/**` y `spikes/packaging/` tienen `strings.xml`/`styles.xml` propios; no hay fuentes, imágenes, SVG ni iconos de terceros en el árbol versionado. Además hay dos ficheros de terceros que **no** son assets visuales: `gradle-wrapper.jar` (build-only) y `LICENSE-APACHE` de NSH (texto de licencia). Auditoría completa en [§1.1](#11-auditoría-de-assets-versionados-en-los-spikes-2026-12-25).
- Las librerías abiertas aprobadas en [ADR-0004](../adr/0004-visual-parity-and-open-assets.md) (Phosphor Icons, Roboto, Noto Sans, Material Symbols como alternativa) **están aprobadas pero no incorporadas**. Sus obligaciones y fuentes están en [`third-party-notices.md`](third-party-notices.md).
- El material de referencia TiviMate (`local/reference/tivimate/`) **no es un asset de TiviRust**: no se versiona, no se distribuye y no se registra aquí. Se consulta bajo el clean-room de expresión de [`docs/clean-room.md`](../clean-room.md).
- Los componentes de software (crates, Media3, herramientas) se inventarían en [`dependency-inventory.md`](dependency-inventory.md) y en el [SBOM](sbom/README.md); este registro es para **assets**.
- **Continuación (2026-12-25):** el plan de Fase 1 ([docs/plans/phase-1.md](../plans/phase-1.md)) y el runbook de TV real ([docs/plans/tv-real-validation.md](../plans/tv-real-validation.md)) no incorporan assets; si una fase futura lo hace, se abrirán las filas correspondientes antes de la incorporación. El gate sigue abierto y no hay release.

La tabla de registro de **producto** está vacía a fecha de esta revisión (la auditoría de los spikes no abre filas; ver §1.1):

| ID | Ruta | Origen | Versión | Licencia | Copyright / atribución | SHA-256 | Ruta de licencia/aviso | Aprobación | Fecha de alta |
|---|---|---|---|---|---|---|---|---|---|
| _sin entradas_ | | | | | | | | | |

### 1.1 Auditoría de assets versionados en los spikes (2026-12-25)

**Método.** `git ls-files` (2026-12-25; 319 ficheros versionados con los tres documentos nuevos de la continuación —decisión y dos planes—, 316 seguidos por `git ls-files` hasta que el Lead los añada/commitee) filtrado por extensiones de imagen/fuente/audio/vídeo, por `.jar/.aar/.so/.apk/.aab` y por `spikes/**/res/**`; lectura de los XML de recursos, de los `AndroidManifest.xml`, de `Icons.kt`, de `LICENSE-APACHE` y de los READMEs de cada spike. No se copió ni se modificó ningún asset; no se inventan hashes. La continuación no añade assets: los tres documentos nuevos son decisiones/planes, no recursos.

| Categoría / ficheros versionados | Qué es y procedencia | Licencia / tratamiento | ¿Fila en el registro? |
|---|---|---|---|
| Iconos propios en `spikes/ui-shell/compose/app/src/main/java/org/tivirust/spike/guide/Icons.kt` (enum `GlyphKind`: SEARCH, GUIDE, SOURCES, SETTINGS, STAR, STAR_FILL, PLAY, CHECK, CLOCK, PLUS, INFO, CLOSE, WARN, CHEVRON_RIGHT, LIST, TV_OFF) | Formas dibujadas a mano con `Canvas`/`Path` propias; **no** son SVG ni archivos de iconos de terceros; no se copiaron de TiviMate | Código propio, GPL-3.0-or-later | **No.** Es código fuente de un prototipo no de producto, no un asset independiente ni de terceros. Si se promociona a producto, se valorará su registro/atribución como recurso propio. |
| XML propios de UI: `spikes/playback/app/src/main/res/{layout/activity_playback.xml,drawable/overlay_background.xml,values/colors.xml,values/strings.xml,values/themes.xml}`; `spikes/ui-shell/compose/app/src/main/res/values/{strings,themes}.xml`; `spikes/ffi/{jni,uniffi}/android/app/src/main/res/values/*.xml`; `spikes/packaging/android/app/src/main/res/values/strings.xml`; los 5 `AndroidManifest.xml` de los spikes | Layouts, formas, colores, temas, cadenas y manifiestos escritos para los spikes; paleta y textos propios; datos/URLs sintéticos | Recursos propios, GPL-3.0-or-later | **No.** Recursos de prototipo no de producto y no de terceros; no hay assets visuales externos. Se registrarán si se promocionan a producto. |
| `spikes/ui-shell/compose/gradle/wrapper/gradle-wrapper.jar` (43.504 B; SHA-256 `498495120a03b9a6ab5d155f5de3c8f0d986a449153702fb80fc80e134484f17`) y `gradle-wrapper.properties` | Wrapper oficial de Gradle 8.9, versionado solo en el spike Compose; es el **único** `.jar/.aar/.so` versionado del árbol | Apache-2.0 (Gradle); herramienta **build-only**, no entra en el APK; no hay texto de licencia junto al jar en el repo | **No** como asset: es herramienta de build. Se registra en [`dependency-inventory.md` §4A](dependency-inventory.md#4a-spikes-de-la-ola-2-no-producto) (§4A.3 y §4A.8) y en [`third-party-notices.md` §4](third-party-notices.md#4-herramientas-de-build-y-ci-no-distribuidas)/§1A. Si se redistribuyera el wrapper, conservar avisos y revisar. |
| `spikes/ui-shell/nsh/LICENSE-APACHE` (SHA-256 `ec75427ad955e3c740f22e7dc3f6db6fc5b2cc1d9135c2af91cece8dd47a2d38`) | Texto de la licencia Apache-2.0 de Native Shell (Copyright 2026 Longbridge), conservado por proceder la plantilla de NSH `v0.11.0` | Texto de licencia de terceros; no es un asset visual | **No** como asset: es aviso/licencia. Su procedencia y obligaciones constan en [`third-party-notices.md` §1A](third-party-notices.md#1a-spikes-de-la-ola-2-no-producto-componentes-de-terceros-y-obligaciones-2026-12-25). |
| Fixtures `.m3u` sintéticos: `spikes/ffi/{jni,uniffi}/fixtures/*.m3u`, `spikes/packaging/fixtures/*.m3u` | Datos de prueba propios con dominios `.invalid`/`.test` y contenido inventado; los dos de packaging se empaquetan como `assets/` en el APK de laboratorio | Datos sintéticos propios, GPL-3.0-or-later; no son assets visuales ni de terceros | **No.** No son assets de diseño; no hay datos reales ni de TiviMate. |
| Recursos estándar de AndroidX/Media3 generados en los APKs de spike | Los APKs de laboratorio (no versionados) incluyen recursos estándar de AndroidX/Media3 (p. ej. PNG de notificaciones/llamadas, vectores, `kotlin_builtins`); proceden de los artefactos de esas librerías, no de ficheros versionados ni de TiviMate | Apache-2.0; se rigen por las obligaciones de aviso de la librería | **No hay fila por archivo**: no se versionan en el repo ni se copian a mano; quedan cubiertos por las obligaciones de las dependencias (§1A del registro de avisos). Al promover a producto, revisar avisos y recursos generados. |
| Fuentes / imágenes / audio / vídeo | `git ls-files` no devuelve `.ttf`, `.otf`, `.woff`, `.woff2`, `.ttc`, `.svg`, `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.ico`, `.mp3`, `.wav`, `.ogg`, `.webm`, `.mp4` | — | **No hay ninguno.** Roboto es la sans del sistema en el emulador y no se empaqueta; no se usan Phosphor, Noto, Material Symbols ni fuentes/iconos de TiviMate. |
| Assets de TiviMate / Patina / de otro cliente | Ninguno versionado ni incorporado; `local/reference/tivimate/` no se versiona y queda fuera del registro | — | **No.** No hay assets de TiviMate ni fuentes/iconos de terceros incorporados. |

**Conclusión de la auditoría.** El registro oficial sigue **sin filas de producto** y no hay ningún asset de terceros de diseño incorporado. Lo que existe en los spikes son recursos propios de prototipos (XML, iconos Canvas, fixtures sintéticos) y dos ficheros de terceros que no son assets (wrapper jar de Gradle y `LICENSE-APACHE` de NSH), ya trazados en inventario/avisos. **No hay release**; los APKs de spike no se versionan y no llevan identidad de marca. Si cualquiera de estos recursos se promociona a producto, se abrirá su fila con ruta, versión, licencia/copyright, hash y aprobación (los propios también, como assets propios).

## 2. Campos de una fila

Una fila por archivo o conjunto coherente de assets. Se añade únicamente cuando el asset exista realmente y su incorporación esté aprobada.

| Campo | Contenido |
|---|---|
| `id` | Identificador corto estable (`ASSET-001`, …) |
| `ruta` | Ruta versionada del asset o del paquete de assets |
| `origen` | Proyecto/fuente oficial y URL; para assets propios, autor/equipo y método de creación |
| `versión` | Versión, tag o commit exacto de la fuente |
| `licencia` | SPDX y versión (por ejemplo `MIT`, `OFL-1.1`, `Apache-2.0`, o licencia propia del proyecto) |
| `copyright` / `atribución` | Texto de copyright y atribución exigido, tal como debe aparecer en la documentación o el paquete |
| `hash` | SHA-256 del archivo o del paquete de origen que se distribuye |
| `ruta de licencia/aviso` | Dónde se guarda el texto de licencia o aviso en el repositorio o en la release |
| `aprobación` | PR/issue, revisor independiente y, si aplica, aprobación del owner |
| `fecha de alta` | Fecha de incorporación (`YYYY-MM-DD`) |

## 3. Reglas de uso propuestas

> Son reglas operativas del registro, coherentes con [ADR-0004](../adr/0004-visual-parity-and-open-assets.md), [clean-room](../clean-room.md) y [`third-party-notices.md`](third-party-notices.md). No modifican las reglas vigentes; el registro y su puerta de aprobación quedan **adoptados como oficiales y gate de release** por `DEC-02`/`GOV-02` y `DEC-03`/`GOV-03` (ola 2, 2026-12-25), sin que ello cree filas ni assets.

1. Ningún asset se incorpora sin fila en este registro y sin declaración en el PR (fuente, versión, licencia, atribución y hash). Si no aplica, se indica en el PR.
2. Un asset fuera de la lista aprobada de ADR-0004 o con una licencia nueva exige **parar y escalar al owner** antes de incorporarlo; si procede, ADR y actualización de la lista (`DEC-03`/`GOV-03`). No se considera aprobado por aparecer en una tabla de ejemplo.
3. El hash y el copyright se verifican contra la versión exacta que se distribuye. Si el asset se modifica (subset, renombrado, conversión, recorte), se registra el cambio y se respetan los nombres reservados OFL y los avisos Apache/MIT que correspondan.
4. Los assets propios (logo, icono de app, banner, splash, ilustraciones) se registran igualmente: autoría/equipo, método, fecha y licencia del proyecto. No se usan recursos del APK de TiviMate ni de otro cliente.
5. El registro se revisa junto con el SBOM, el inventario y los avisos antes de cada release; no se afirma que exista un asset ni un aviso hasta que la fila y el archivo estén realmente incorporados.
6. No se anotan aquí secretos, credenciales, datos personales, capturas con datos reales ni material de referencia TiviMate.

## 4. Procedimiento al incorporar un asset

1. Declarar en la issue/PR origen, versión, licencia, copyright/atribución, hash y ruta; si es una librería nueva, revisar también su licencia y avisos. Si está fuera de ADR-0004 o trae una licencia nueva, obtener antes la decisión del owner y, si procede, ADR (`DEC-03`/`GOV-03`).
2. Añadir la fila en este registro **antes de incorporar el asset** (registro oficial y gate de release desde la ola 2), actualizar [`third-party-notices.md`](third-party-notices.md) y, si cambia el inventario de componentes, [`dependency-inventory.md`](dependency-inventory.md); regenerar el SBOM solo si cambian dependencias del workspace.
3. Revisión independiente de licencia, procedencia, atribución y clean-room; si hay duda sensible de procedencia, usar el canal privado `[PROCEDENCIA]` de [`SECURITY.md`](../../SECURITY.md), no un issue público.
4. Antes de release: comprobar que cada fila tiene su aviso/texto de licencia incluido en el paquete y que no hay assets sin registrar; el registro se revisa junto con el SBOM, el inventario y los avisos como gate de release (`DEC-02`/`GOV-02`).

## 5. Límites

- Registro adoptado como oficial y gate de release (ola 2), pero **sin filas de producto**; la auditoría de recursos de los spikes está en §1.1. La adopción no es una declaración de cumplimiento ni sustituye a la revisión legal de licencias, marcas o patentes; `DEC-04`/`GOV-04` planifica la revisión legal profesional antes de la primera release pública y antes de adoptar FFmpeg o redistribuir componentes del SDK, y no se ha realizado.
- No se han copiado avisos concretos ni textos de licencia de componentes no incorporados a producto; `LICENSE-APACHE` de NSH está en el árbol como licencia de la demo, no como asset.
- Los recursos propios de los spikes son de prototipos no de producto; su existencia no abre filas ni equivale a la identidad visual del producto (VIS-05: la identidad se diseña antes de la primera release).
- La adopción del registro y del gate, y el criterio de altas fuera de ADR-0004 o con licencia nueva, quedaron decididos por el owner (`DEC-02`/`GOV-02` y `DEC-03`/`GOV-03`; ver [`governance-review.md`](governance-review.md)); el owner sigue aprobando las altas y la release. Este documento no sustituye a la revisión legal ni a la revisión independiente.
- Las obligaciones por licencia de los assets aprobados o planificados están resumidas en [`third-party-notices.md`](third-party-notices.md); prevalece siempre el texto oficial de la versión concreta.

## 6. Documentos relacionados

- [`README.md`](README.md) — resumen de la revisión de cumplimiento.
- [`third-party-notices.md`](third-party-notices.md) — avisos y obligaciones de terceros.
- [`dependency-inventory.md`](dependency-inventory.md) — inventario de dependencias y licencias.
- [`dependency-inventory.md` §4A](dependency-inventory.md#4a-spikes-de-la-ola-2-no-producto) — inventario de los spikes de la ola 2 (no producto), versiones y fuentes.
- [`governance-review.md`](governance-review.md) — auditoría, hallazgos CR-01/LIC-04 y DEC-03.
- [`../decisions/2026-12-25-wave-2.md`](../decisions/2026-12-25-wave-2.md) — decisiones del owner de la ola 2 (`GOV-02`, `GOV-03`, `GOV-04`).
- [`../decisions/2026-12-25-continuacion-fase-0.md`](../decisions/2026-12-25-continuacion-fase-0.md) — continuación de Fase 0 (ADR-0007 aceptado, ruleset configurado, gate abierto); no añade assets. [`../plans/phase-1.md`](../plans/phase-1.md) · [`../plans/tv-real-validation.md`](../plans/tv-real-validation.md).
- [`sbom/README.md`](sbom/README.md) — SBOM inicial de los componentes del workspace.
- [`sbom/APK-SBOM.md`](sbom/APK-SBOM.md) — SBOM del APK del spike de empaquetado (perfil aparte; no release).
- [Anexo UI](../spikes/ui-shell.md) · [README Compose](../../spikes/ui-shell/compose/README.md) · [README NSH](../../spikes/ui-shell/nsh/README.md) · [anexo playback](../spikes/playback.md) · [README playback](../../spikes/playback/README.md) · [anexo FFI](../spikes/ffi-boundary.md) · [anexo packaging](../spikes/packaging.md) · [anexo persistencia](../spikes/persistence.md) — procedencia de recursos y datos sintéticos de los spikes.
- [ADR-0004: alta fidelidad visual y assets abiertos](../adr/0004-visual-parity-and-open-assets.md) · [ADR-0005: TiviMate como referencia](../adr/0005-tivimate-as-primary-reference.md).
- [`docs/clean-room.md`](../clean-room.md) · [`docs/visual-spec.md`](../visual-spec.md).
- [Issue #8](https://github.com/skttbv/TiviRust/issues/8) · [Issue #10 / AG-008](https://github.com/skttbv/TiviRust/issues/10).
