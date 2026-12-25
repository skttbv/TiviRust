# Registro de assets y su procedencia

**Estado:** registro oficial y gate de release (adoptado por las decisiones de la ola 2, 2026-12-25); **sin filas todavía** · **Fecha:** 2026-12-24 · **Actualización ola 2:** 2026-12-25 · **Base:** `1c04776` · **Issue:** [#8](https://github.com/skttbv/TiviRust/issues/8) · **Rama:** `docs/issue-008-licensing-sbom` (revisión inicial); actualización en `docs/wave2-data-governance`

> **No es una política nueva ni una declaración de cumplimiento.** Es un registro documental de ingeniería para dejar trazabilidad de la procedencia de los assets (iconos, fuentes, ilustraciones, imágenes, sonidos, layouts y cualquier otro recurso) que se incorporen a TiviRust. La ola 2 (2026-12-25) lo **adopta como registro oficial y como puerta previa a la incorporación y gate de release** (`DEC-02`/`GOV-02` y `DEC-03`/`GOV-03`; ver [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md) y [`governance-review.md`](governance-review.md)); cualquier asset fuera de la lista de [ADR-0004](../adr/0004-visual-parity-and-open-assets.md) o con una licencia nueva exige decisión del owner y, si procede, ADR. La adopción **no crea assets ni filas**: el registro sigue **sin filas**, no hay ningún asset de terceros incorporado y no se ha verificado ningún cumplimiento.

## 1. Estado actual

- **No hay ningún asset registrado.** No hay iconos, fuentes, ilustraciones, imágenes, sonidos ni layouts de terceros incorporados al repositorio; TiviRust todavía no tiene UI, app Android ni identidad visual implementada. Tampoco hay assets propios de marca versionados. Que el registro esté adoptado como oficial y gate de release (ola 2) no cambia esta ausencia.
- Las librerías abiertas aprobadas en [ADR-0004](../adr/0004-visual-parity-and-open-assets.md) (Phosphor Icons, Roboto, Noto Sans, Material Symbols como alternativa) **están aprobadas pero no incorporadas**. Sus obligaciones y fuentes están en [`third-party-notices.md`](third-party-notices.md).
- El material de referencia TiviMate (`local/reference/tivimate/`) **no es un asset de TiviRust**: no se versiona, no se distribuye y no se registra aquí. Se consulta bajo el clean-room de expresión de [`docs/clean-room.md`](../clean-room.md).
- Los componentes de software (crates, Media3, herramientas) se inventarían en [`dependency-inventory.md`](dependency-inventory.md) y en el [SBOM](sbom/README.md); este registro es para **assets**.

La tabla de registro está vacía a fecha de esta revisión:

| ID | Ruta | Origen | Versión | Licencia | Copyright / atribución | SHA-256 | Ruta de licencia/aviso | Aprobación | Fecha de alta |
|---|---|---|---|---|---|---|---|---|---|
| _sin entradas_ | | | | | | | | | |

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

- Registro adoptado como oficial y gate de release (ola 2), pero **sin filas y sin ningún asset que auditar todavía**. La adopción no es una declaración de cumplimiento ni sustituye a la revisión legal de licencias, marcas o patentes; `DEC-04`/`GOV-04` planifica la revisión legal profesional antes de la primera release pública y antes de adoptar FFmpeg o redistribuir componentes del SDK, y no se ha realizado.
- No se han copiado avisos concretos ni textos de licencia de componentes no incorporados.
- La adopción del registro y del gate, y el criterio de altas fuera de ADR-0004 o con licencia nueva, quedaron decididos por el owner (`DEC-02`/`GOV-02` y `DEC-03`/`GOV-03`; ver [`governance-review.md`](governance-review.md)); el owner sigue aprobando las altas y la release. Este documento no sustituye a la revisión legal ni a la revisión independiente.
- Las obligaciones por licencia de los assets aprobados o planificados están resumidas en [`third-party-notices.md`](third-party-notices.md); prevalece siempre el texto oficial de la versión concreta.

## 6. Documentos relacionados

- [`README.md`](README.md) — resumen de la revisión de cumplimiento.
- [`third-party-notices.md`](third-party-notices.md) — avisos y obligaciones de terceros.
- [`dependency-inventory.md`](dependency-inventory.md) — inventario de dependencias y licencias.
- [`governance-review.md`](governance-review.md) — auditoría, hallazgos CR-01/LIC-04 y DEC-03.
- [`../decisions/2026-12-25-wave-2.md`](../decisions/2026-12-25-wave-2.md) — decisiones del owner de la ola 2 (`GOV-02`, `GOV-03`, `GOV-04`).
- [`sbom/README.md`](sbom/README.md) — SBOM inicial de los componentes del workspace.
- [ADR-0004: alta fidelidad visual y assets abiertos](../adr/0004-visual-parity-and-open-assets.md) · [ADR-0005: TiviMate como referencia](../adr/0005-tivimate-as-primary-reference.md).
- [`docs/clean-room.md`](../clean-room.md) · [`docs/visual-spec.md`](../visual-spec.md).
- [Issue #8](https://github.com/skttbv/TiviRust/issues/8) · [Issue #10 / AG-008](https://github.com/skttbv/TiviRust/issues/10).
