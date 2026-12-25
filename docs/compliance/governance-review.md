# Revisión de gobernanza: clean-room, DCO, plantillas y avisos de terceros

**Estado:** revisión de ingeniería documentada (semilla), actualizada con las decisiones aceptadas de la ola 2, reconciliada con los spikes integrados y puesta al día con la continuación de Fase 0 · **Fecha:** 2026-12-24 · **Actualización ola 2:** 2026-12-25 · **Reconciliación de integración:** 2026-12-25 · **Continuación de Fase 0:** 2026-12-25 · **Base:** `1c04776` · **Rama:** `docs/issue-008-licensing-sbom` (revisión inicial); actualización en `docs/wave2-data-governance`; reconciliación en `integration/wave-1`; continuación en `docs/cierre-fase-0` · **Issue:** [#8](https://github.com/skttbv/TiviRust/issues/8) (cerrada como entregada en la continuación)

**Naturaleza:** auditoría documental de ingeniería. **No es asesoramiento legal** ni un dictamen de cumplimiento. Las conclusiones son provisionales, limitadas a la fecha y al commit base indicados, y no sustituyen la revisión de un profesional (ver [§6](#6-revisión-legal)).

> **Nota de integración (2026-12-24).** El análisis se hizo sobre el commit base `1c04776`; los números de línea de §2–§4.1 son de ese commit salvo indicación. Durante la integración del PR, el Lead aplicó las correcciones en los seis ficheros editables permitidos (con variaciones de redacción; ver el diff del PR) y creó [`asset-register.md`](asset-register.md) como semilla sin filas. El anexo [§8.1](#81-parches-para-los-ficheros-editables-permitidos) conserva la propuesta original con su nota de estado; la tabla [§7](#7-tabla-de-hallazgos-y-seguimiento) refleja el estado actual: **corregido en este PR** = ya presente en la rama (no implica que esté en `main`), **propuesto sin aplicar** = sigue pendiente (incluido todo lo congelado de [§8.2](#82-parches-para-ficheros-congelados-propuesta-no-aplicar-sin-decisión-del-leadowner)).
>
> **Actualización de integración (ola 2, 2026-12-25).** Los deltas de §8.2.3 y §8.2.4 **ya están aplicados** en esta rama por el Lead: `docs/development.md`, `docs/agents/workflow.md` y `docs/clean-room.md` incorporan la política de DCO/merge, el formato `Assisted-by: <Agente/Modelo>` y los enlaces a los registros de avisos/assets/ADR-0004/inventario/SBOM. La auditoría de §1–§7 y sus cifras (64 ficheros, 6 commits) siguen siendo del commit base y no se reescriben; la foto del árbol integrado está en §5.1 y §9.1. En la ola 2 el ruleset de GitHub seguía **sin configurar**; **la continuación (2026-12-25) lo configura** y actualiza ADR-0007 (ver bloque siguiente). La revisión legal sigue **sin realizar**.

> **Actualización — ola 2 (2026-12-25).** La instrucción del owner del 2026-12-25, registrada en [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md), acepta las decisiones de gobernanza `GOV-01`…`GOV-07` (`DEC-01`…`DEC-05`, `SBOM-D1` y `DI-4`). Esta actualización **no reescribe la auditoría**: añade el estado tras la ola 2 sin borrar la historia. En concreto:
>
> | Estado a 2026-12-25 | Qué incluye |
> |---|---|
> | **Aceptado (decisión del owner)** | `GOV-01`/`DEC-01`: automatizar en CI la verificación DCO (`Signed-off-by`), un secret scanning básico y la comprobación del SBOM, y exigir checks/PR/revisión mediante el ruleset. `GOV-02`/`DEC-02`: adoptar [`third-party-notices.md`](third-party-notices.md) y [`asset-register.md`](asset-register.md) como registros oficiales y gate de release; valorar un `NOTICE` raíz cuando exista APK. `GOV-03`/`DEC-03`: altas de assets fuera de ADR-0004 o con licencia nueva → owner y, si procede, ADR. `GOV-04`/`DEC-04`: revisión legal profesional planificada antes de la primera release (marca/*trade dress*, licencias/avisos, patentes si procede) y antes de adoptar FFmpeg o redistribuir SDK; FFmpeg no se adopta sin ADR. `GOV-05`/`DEC-05`: historia lineal, DCO verificado antes del merge y conservado en squash/rebase. `GOV-06`/`SBOM-D1`: `validate_sbom.py --check` añadido a CI; AG-006 extiende el SBOM al APK. `GOV-07`/`DI-4`: OpenJDK 21 solo como toolchain de build, sin empaquetar el JDK. |
> | **Ejecutado en esta rama** | Documentación de estas decisiones y actualización de estados; en paralelo, la automatización de CI: [`scripts/check-dco.py`](../../scripts/check-dco.py), [`scripts/check-secrets.py`](../../scripts/check-secrets.py), tests en [`scripts/tests/`](../../scripts/tests/) y los jobs `dco` (`DCO`), `secrets` (`Secret scanning`) y `sbom` (`SBOM`) de [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml); ver [`scripts/README.md`](../../scripts/README.md) y §9.1. Primera ejecución real del workflow en GitHub Actions (PR #24, run `51762577936`): los cuatro jobs pasaron en verde. |
> | **Pendiente de ejecutar** | AG-006 de producto (empaquetado, firma y SBOM del APK de producto; el spike ya tiene APK/SBOM de laboratorio); revisión legal profesional (`DEC-04`); implementación de Fase 1 y verificación en dispositivo/TV real. La configuración del ruleset, pendiente en la ola 2, quedó **resuelta** el 2026-12-25 (ver bloque de continuación). |
>
> **Límite:** la aceptación de `GOV-01` no equivalía a que el ruleset estuviera activo en la ola 2. En la **continuación (2026-12-25)** el ruleset `Proteger main` quedó configurado por el owner con PR y los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; esto no implica revisión legal ni release (ver bloque siguiente).

> **Reconciliación de integración — spikes de la ola 2 (2026-12-25).** El árbol integrado contiene prototipos y harnesses **no de producto** en `spikes/ui-shell/`, `spikes/playback/`, `spikes/ffi/`, `spikes/packaging/` y `spikes/persistence/`, con proyectos Gradle/Cargo y lockfiles propios. No son producto, no hay app/APK/release de producto, el workspace Cargo y el SBOM raíz no cambian, y los APKs de laboratorio no se versionan. Sus dependencias de terceros, avisos, recursos y SBOM del APK de packaging se registran en [`dependency-inventory.md` §4A](dependency-inventory.md#4a-spikes-de-la-ola-2-no-producto), [`third-party-notices.md` §1A](third-party-notices.md#1a-spikes-de-la-ola-2-no-producto-componentes-de-terceros-y-obligaciones-2026-12-25), [`asset-register.md` §1.1](asset-register.md#11-auditoría-de-assets-versionados-en-los-spikes-2026-12-25) y [`sbom/APK-SBOM.md`](sbom/APK-SBOM.md). ADR-0002 está **Aceptada para Fase 1 con TV real pendiente** (Compose for TV; NSH no seleccionado) y ADR-0007 está **Aceptado (2026-12-25)** desde la continuación (UniFFI principal/JNI escape; no implementado). Esta auditoría no evalúa en detalle esas dependencias ni sustituye a la revisión legal; las cláusulas del commit base que decían «no hay app/UI/APK ni dependencias externas» se corrigen en §5.1 y §7 con la realidad del árbol integrado.

> **Continuación de Fase 0 (2026-12-25).** La [segunda instrucción del owner](../decisions/2026-12-25-continuacion-fase-0.md) actualiza el estado de las conclusiones de esta auditoría sin reescribir §1–§7, que siguen siendo fotos fechadas del commit base y de la ola 2:
>
> - **ADR-0007 Aceptado (2026-12-25)** (CONT-01): UniFFI como mecanismo principal y JNI manual como escape acotado; `tivirust-ffi` y UniFFI 0.33.0/JNA 5.17.0 **no se implementan ni son dependencias de producto** hasta Fase 1 (#31), cuando se añadirán a inventario, avisos y SBOM de producto con revisión legal antes de release. La evaluación de licencias sigue siendo de ingeniería.
> - **Ruleset `Proteger main` configurado** el 2026-12-25 (CONT-06): exige **pull request** y los checks **`Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`**; mantiene `deletion`, `non_fast_forward` y `required_linear_history`; `required_approving_review_count: 0` porque hay un único maintainer y GitHub no permite autoaprobar (**la revisión independiente sigue siendo requisito de proceso** y se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos); sin actores de bypass; el owner puede modificarlo. No exige aprobación de revisor en GitHub y no implica revisión legal ni release.
> - **Gate de Fase 0 NO cerrado** (CONT-02…CONT-04): TV real D01–D03 pendiente ([#29](https://github.com/skttbv/TiviRust/issues/29), AG-011), 18/20 a 1 h no demostrado, guía en dispositivo real y TalkBack pendientes y AG-010 (#7) abierto. Plan de Fase 1: [docs/plans/phase-1.md](../plans/phase-1.md); runbook: [docs/plans/tv-real-validation.md](../plans/tv-real-validation.md); issues #30–#37 y #9/#11–#14 bloqueadas. CONT-07 cierra como entregadas #1, #4, #8, #10, #17, #18 y #19; #5/#6 quedan pospuestas; siguen abiertas #2, #3, #7 y #29.
> - **Docs owner-only actualizados** en la continuación; no cambia alcance, licencia ni marca. Sigue sin haber release ni revisión legal profesional.

## 1. Propósito, alcance y método

### 1.1 Propósito

Dejar documentada, para la issue [#8](https://github.com/skttbv/TiviRust/issues/8), una primera auditoría de los controles de gobernanza que rodean a licencias, procedencia y cadena de suministro:

- qué cubre ya el clean-room de expresión y qué huecos concretos quedan en la procedencia;
- si el DCO está bien definido, cómo se exige y dónde falla la evidencia;
- qué piden (y qué no piden) las plantillas de issue/PR, la checklist de contribución, la plantilla de tarea y la de handoff;
- qué obligaciones tienen los componentes y assets de terceros aprobados o planificados, y dónde viven sus avisos;
- cuándo hace falta revisión legal profesional y qué no cubre esta revisión.

El resultado es una semilla de trabajo y un conjunto de **parches propuestos** (anexo [§8](#8-anexo-parches-propuestos)); los de los ficheros editables ya están aplicados en esta rama por el Lead (con variaciones). **Actualización ola 2:** los automatismos de DCO, secret scanning básico y comprobación del SBOM ya están implementados en la rama (scripts y workflow), y las decisiones `GOV-01`…`GOV-07` están aceptadas. **Continuación (2026-12-25):** el ruleset `Proteger main` quedó configurado (PR + 4 checks; 0 aprobaciones obligatorias por maintainer único; la revisión independiente sigue siendo requisito de proceso) y ADR-0007 quedó aceptado; siguen pendientes la revisión legal profesional, AG-006 de producto y la verificación en dispositivo/TV real; el gate de Fase 0 no está cerrado. No es una certificación. No se afirma cumplimiento futuro.

### 1.2 Alcance

**Dentro del alcance:**

- clean-room, procedencia y evidencia de referencia/paridad;
- DCO (texto, requisitos, verificación y conservación de trailers);
- plantillas de issue/PR, checklist de contribución, plantilla de tarea y handoff;
- avisos de terceros, obligaciones por licencia y política operativa de assets;
- disparadores de revisión legal.

**Fuera del alcance:**

- inventario detallado de licencias y compatibilidad: ver [dependency-inventory.md](dependency-inventory.md);
- generación y límites del SBOM: ver [sbom/README.md](sbom/README.md);
- riesgos de privacidad, credenciales, backups y logs: ver [privacy-risk-register.md](privacy-risk-register.md);
- decisión de producto sobre persistencia/cifrado (AG-007), shell de UI (ADR-0002), empaquetado/firma (AG-006) o presupuesto legal; el estado de esas decisiones y de los spikes se indica en §5.1 y §7.1;
- auditoría de código fuente, de seguridad o de CVE; verificación de la configuración completa de GitHub más allá de la foto indicada en [§3](#3-dco);
- **asesoría legal**. No se ha consultado a un abogado ni se emite opinión jurídica.

**Alcance de escritura:** esta auditoría solo ha escrito [`governance-review.md`](governance-review.md) y [`third-party-notices.md`](third-party-notices.md). Las correcciones de `README.md`, `CONTRIBUTING.md` y las cuatro plantillas editables las ha aplicado el Lead en esta rama (con variaciones de redacción; ver el diff del PR). Los parches de [§8.2](#82-parches-para-ficheros-congelados-propuesta-no-aplicar-sin-decisión-del-leadowner) (workflow, scripts, `docs/development.md`, `docs/agents/workflow.md`, `docs/clean-room.md`) quedaron **sin aplicar** en la revisión inicial. **Actualización ola 2:** la automatización de CI (scripts, tests y workflow con los jobs `dco`, `secrets` y `sbom`) se ha implementado en esta rama; el estado de los documentos congelados se indica en §8.2 y §9.1. **Integración (2026-12-25):** el Lead aplicó en esta rama los deltas de §8.2.3/§8.2.4 (`docs/development.md`, `docs/agents/workflow.md`, `docs/clean-room.md`); los spikes de la ola 2 se integraron y su foto de licencias/avisos/assets está en §5.1 y en los documentos enlazados. No se ha hecho commit ni push desde esta revisión documental.

### 1.3 Método

- **Revisión documental** del árbol en el commit base `1c04776` (rama `docs/issue-008-licensing-sbom`): lectura de los documentos de gobierno, plantillas, automatización y metadatos.
- **Evidencia estática:** rutas y líneas de los ficheros citados; `git log` y `git ls-files` para historial y árbol versionado; `Cargo.toml`/`Cargo.lock` para dependencias; `git ls-files` para comprobar que no hay assets binarios ni material de referencia versionados **en el commit base** (el árbol integrado se audita en §5.1 y `asset-register.md` §1.1: hay un `gradle-wrapper.jar` de build y ningún asset de TiviMate/fuente/imagen).
- **Comprobaciones puntuales de GitHub el 2026-12-24** (foto que puede cambiar): API de rulesets/branch protection de `main` y checks del PR #16. Se indica cuando un dato viene de esta fuente y no del repositorio.
- **Fuentes externas:** texto canónico del DCO 1.1 en <https://developercertificate.org/> y páginas oficiales de licencia de los assets aprobados (MIT de Phosphor, Apache-2.0 de Material Design Icons, OFL-1.1 de Roboto y Noto Sans).
- **No se han leído** informes internos ni análisis de costes; no se usan datos reales, credenciales ni listas. No se ha instalado ninguna herramienta ni añadido dependencia.
- **No se ha ejecutado** el CI ni los parches congelados propuestos; las correcciones editables están aplicadas por el Lead y se verifican con `check-docs.py`. Ver [§9](#9-verificación-límites-y-documentos-relacionados).
- **Actualización ola 2 (2026-12-25):** se añadió la lectura de [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md), [ADR-0006](../adr/0006-persistence-and-credentials.md) (aceptado), los scripts y el workflow de CI de la rama, y se ejecutaron `python3 scripts/check-docs.py` y las comprobaciones que constan en §9.1. En esa tarea documental, antes de abrir el PR, no se ejecutó el workflow en GitHub ni se consultó la configuración real del ruleset; no se ha hecho revisión legal. La primera ejecución real del workflow se registra en la nota de cierre de §9.1.

### 1.4 Fuentes revisadas

- **Gobernanza y contribución:** [`AGENTS.md`](../../AGENTS.md), [`README.md`](../../README.md), [`CONTRIBUTING.md`](../../CONTRIBUTING.md), [`DCO`](../../DCO), [`SECURITY.md`](../../SECURITY.md), [`CODE_OF_CONDUCT.md`](../../CODE_OF_CONDUCT.md), [`.github/CODEOWNERS`](../../.github/CODEOWNERS), [`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md), [`.github/ISSUE_TEMPLATE/agent_task.yml`](../../.github/ISSUE_TEMPLATE/agent_task.yml), [bug_report](../../.github/ISSUE_TEMPLATE/bug_report.yml), [feature_request](../../.github/ISSUE_TEMPLATE/feature_request.yml), [spike](../../.github/ISSUE_TEMPLATE/spike.yml), [config](../../.github/ISSUE_TEMPLATE/config.yml), [`docs/agents/workflow.md`](../agents/workflow.md), [`roles.md`](../agents/roles.md), [`backlog.md`](../agents/backlog.md), [`status.md`](../agents/status.md), [`task-template.md`](../agents/task-template.md), [`handoff-template.md`](../agents/handoff-template.md).
- **Referencia, clean-room y assets:** [`docs/clean-room.md`](../clean-room.md), [`docs/tivimate-reference.md`](../tivimate-reference.md), [`docs/visual-spec.md`](../visual-spec.md), [ADR-0003](../adr/0003-license.md), [ADR-0004](../adr/0004-visual-parity-and-open-assets.md), [ADR-0005](../adr/0005-tivimate-as-primary-reference.md), [ADR-0001](../adr/0001-rust-first-android-host.md).
- **Contexto técnico y de release:** [`docs/development.md`](../development.md), [`docs/roadmap.md`](../roadmap.md), [`docs/architecture.md`](../architecture.md).
- **Automatización y build:** [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), [`.github/dependabot.yml`](../../.github/dependabot.yml), [`scripts/check-docs.py`](../../scripts/check-docs.py), [`scripts/check.sh`](../../scripts/check.sh), [`Cargo.toml`](../../Cargo.toml), [`Cargo.lock`](../../Cargo.lock), `.gitignore`.
- **Cumplimiento y assets (estado del PR):** [README de cumplimiento](README.md), [`asset-register.md`](asset-register.md), [`third-party-notices.md`](third-party-notices.md), [`privacy-risk-register.md`](privacy-risk-register.md), [SBOM inicial](sbom/README.md), [`dependency-inventory.md`](dependency-inventory.md).
- **Spikes de la ola 2 (integración 2026-12-25):** [`dependency-inventory.md` §4A](dependency-inventory.md#4a-spikes-de-la-ola-2-no-producto), [`third-party-notices.md` §1A](third-party-notices.md#1a-spikes-de-la-ola-2-no-producto-componentes-de-terceros-y-obligaciones-2026-12-25), [`asset-register.md` §1.1](asset-register.md#11-auditoría-de-assets-versionados-en-los-spikes-2026-12-25), [`sbom/APK-SBOM.md`](sbom/APK-SBOM.md), [ADR-0002](../adr/0002-ui-shell-spike.md), [ADR-0007](../adr/0007-ffi-boundary.md) y los anexos [UI](../spikes/ui-shell.md), [playback](../spikes/playback.md), [FFI](../spikes/ffi-boundary.md), [packaging](../spikes/packaging.md) y [persistencia](../spikes/persistence.md).
- **Issue:** [#8](https://github.com/skttbv/TiviRust/issues/8) (objetivo, trabajo y criterios de aceptación) y su comentario de plan de la sesión.
- **Historial:** 6 commits en `HEAD`; ver [§3](#3-dco).

### 1.5 Criterios de severidad y estado

| Severidad | Significado operativo |
|---|---|
| **Crítico** | Permite incorporar material incompatible o incumplir una obligación inmediata; bloquearía merge/release. **No se ha identificado ninguno abierto en el estado actual.** |
| **Alto** | Control ausente o frágil que puede producir incumplimiento o pérdida de trazabilidad en el siguiente hito; requiere acción o decisión antes de release. |
| **Medio** | Hueco de proceso o documentación que degrada la verificabilidad; se corrige con plantillas, checklist o un procedimiento acordado. |
| **Bajo** | Mejora de claridad, consistencia o trazabilidad; no bloquea. |
| **Observación** | Constancia de algo ya cubierto, de un límite conocido o de seguimiento opcional; no requiere acción inmediata. |

| Estado | Significado |
|---|---|
| **Corregido en este PR** | Ya está en esta rama: documentos de `docs/compliance/` o correcciones aplicadas por el Lead en los ficheros editables permitidos. No implica que esté en `main` ni que se hayan aplicado parches congelados. |
| **Propuesto sin aplicar** | Hay texto exacto en el anexo [§8](#8-anexo-parches-propuestos); sigue pendiente de decisión/aplicación del Lead u owner. |
| **Aceptado** | Control ya existente y suficiente, o límite/decisión aceptada expresamente (con responsable indicado). |
| **Aceptado en la ola 2 (2026-12-25)** | Decisión del owner registrada en [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md). No implica que el control esté implementado ni verificado. |
| **Ejecutado en esta rama (ola 2)** | Documentación o automatismo presente en la rama; no implica que se haya ejecutado en CI de GitHub, que el ruleset estuviera configurado entonces ni que esté en `main`. |
| **Pendiente de ejecutar (ola 2)** | Decisión aceptada pero aún no implementada o no verificada **en la foto de la ola 2**: ruleset en GitHub, AG-006/APK/SBOM del APK, revisión legal, Fase 1 y verificación en dispositivo. **Superado en parte por la continuación:** el ruleset quedó configurado (2026-12-25); el resto sigue pendiente. |

**Dos avisos de interpretación:** (1) «mitigado» en una tabla significa que otro control reduce el riesgo hoy, no que el hueco desaparezca; (2) las líneas de evidencia son del commit base y pueden desplazarse tras las correcciones aplicadas; donde hay cambio aplicado se cita también el estado actual.

## 2. Clean-room y procedencia

### 2.1 Lo que ya está bien cubierto

1. **El método está definido sin ambigüedad y no se presenta como acceso ciego.** [`docs/clean-room.md`](../clean-room.md) dice que el clean-room de TiviRust «es **de expresión**, no de acceso ciego»: la referencia se puede leer y analizar; no se copia su expresión (líneas 5, 48). [ADR-0005](../adr/0005-tivimate-as-primary-reference.md) lo desarrolla (decisión 3 y consecuencias, líneas 18 y 33). [README](../../README.md) y [CONTRIBUTING](../../CONTRIBUTING.md) explican que la app y su material de trabajo son consultables, pero que implementación, assets, copy y marca son propios. No se ha encontrado una formulación que prometa un clean-room de acceso ciego ni que afirme que la referencia no se consulta.
2. **La referencia permitida está acotada.** TiviMate es la referencia principal; Patina u otros clientes no se usan como base. La guía [`docs/tivimate-reference.md`](../tivimate-reference.md) fija fuentes permitidas, límites, versión de referencia (6.0.0), ruta local autorizada e informes internos fuera del clean-room. El material de referencia no está versionado: `git ls-files` da 64 ficheros y ninguno es imagen, fuente, icono, APK, decompilado o recurso; `local/` está ignorado (`.gitignore`).
3. **Las prohibiciones son concretas y están alineadas entre documentos.** Código copiado o portado, recursos ajenos, textos, marca/trade dress, claves/secretos, datos reales, informes internos y material de procedencia dudosa están enumerados en [clean-room.md](../clean-room.md) (líneas 23–34) y repetidos en la guía y las plantillas. La regla «la herramienta no cambia la procedencia» está explícita (clean-room, línea 34).
4. **La evidencia de referencia/paridad está definida para tareas de producto.** La guía exige referencia consultada, comportamiento reproducido, desviaciones y verificación (sección 6, líneas 92–102); el PR template tiene un bloque específico de «Referencia TiviMate y paridad» (líneas 7–14); task-template y handoff tienen secciones equivalentes; la revisión independiente comprueba paridad y procedencia ([workflow](../agents/workflow.md), líneas 109–113; [roles](../agents/roles.md), líneas 60–66).
5. **El canal privado `[PROCEDENCIA]` existe y es coherente.** [clean-room.md](../clean-room.md) (línea 80), [SECURITY.md](../../SECURITY.md) (líneas 64–66) y [CONTRIBUTING.md](../../CONTRIBUTING.md) (línea 96) indican el aviso privado con `[PROCEDENCIA]` en el título; [AGENTS.md](../../AGENTS.md) (línea 107) lo enlaza al detectar una sospecha. No se pide publicar detalles sensibles.
6. **La revisión independiente es obligatoria y sabe qué mirar.** Nadie aprueba su propio PR; el revisor comprueba clean-room, licencias, procedencia, evidencia y documentación (AGENTS, línea 44; workflow, líneas 107–113; roles, líneas 60–66). El PR template pide revisión independiente y declara no autoaprobación (líneas 43–49).
7. **Los informes internos y el análisis de costes están fuera del clean-room** y no se enlazan (AGENTS, línea 23; clean-room, línea 31; guía, línea 49; PR template, línea 46).

**Conclusión de cobertura:** el marco de clean-room de expresión es sólido y coherente para el trabajo de producto. Los huecos están en la **operacionalización de la procedencia de materiales de terceros** (registro, evidencia por asset y campos de plantilla), no en la política de expresión.

### 2.2 Huecos concretos

- **CR-01 — No existía registro ni plantilla de assets de terceros (Alto; corregido parcialmente en este PR).** En el commit base, ADR-0004 autorizaba una lista de librerías (Phosphor, Roboto, Noto, Material Symbols), el visual-spec decía cuáles usar y clean-room exigía «procedencia documentada», pero no había un expediente por asset con **origen, versión, licencia, autor/copyright, hash, atribución, ruta y aprobación**, ni una puerta que lo exigiera antes de incorporarlo. *Mitigación:* no hay ningún asset de terceros incorporado todavía; la lista es cerrada; el revisor independiente puede bloquear por procedencia no demostrable. *Corrección en este PR:* se creó [`asset-register.md`](asset-register.md) como semilla sin filas (campos, reglas propuestas y procedimiento), y el PR template pide declarar fuente, versión, licencia, atribución y hash; la adopción del gate y las altas fuera de ADR-0004 quedan sujetas a DEC-03 del owner (pendiente). No hay assets que registrar todavía. **Ola 2 (2026-12-25):** `DEC-02`/`GOV-02` y `DEC-03`/`GOV-03` adoptan el registro y su gate como oficiales; las altas fuera de ADR-0004 o con licencia nueva exigen owner y, si procede, ADR. Sigue sin filas ni assets.
- **CR-02 — La evidencia de referencia/paridad en tareas que no son de producto podía perderse (Bajo; corregido en este PR).** En el commit base las plantillas permitían escribir «No aplica» sin distinguir «no hay paridad que evaluar» de «no se consultó TiviMate», y no pedían versión/ruta de referencia. *Corrección aplicada:* PR template (comentario línea 9 y campo de referencia con versión, línea 11), task-template (pregunta en la sección de licencias/procedencia, línea 60), handoff (regla, línea 55) y `agent_task.yml` (nota línea 9 y campo `referencia_tivimate`, línea 61) piden registrar la consulta de TiviMate aunque la tarea no sea de producto.
- **Reutilización de material compatible (cubierta por las reglas y la nueva sección de licencias).** El checkbox «El cambio es original…» cubre la copia de expresión ajena; la nueva sección de licencias del PR pide declarar dependencias, assets y «material de terceros», y CONTRIBUTING exige fuente, versión, licencia, atribución y aviso. No hay material de terceros en runtime; el registro de assets y su procedimiento cubren las altas.

## 3. DCO

### 3.1 Lo que ya está bien

- **Texto DCO 1.1 correcto.** [`DCO`](../../DCO) reproduce el Developer Certificate of Origin 1.1 canónico, incluida la versión, el copyright de The Linux Foundation y los apartados (a)–(d); se comparó con <https://developercertificate.org/> y coincide. No debe modificarse.
- **No hay CLA.** Lo confirman [AGENTS.md](../../AGENTS.md) (línea 15), [CONTRIBUTING.md](../../CONTRIBUTING.md) (línea 53) y [ADR-0003](../adr/0003-license.md) (línea 21): contribuciones bajo GPL-3.0-or-later con DCO.
- **Los requisitos están alineados en toda la documentación.** `git commit -s`, `Signed-off-by` con identidad autorizada por el owner, prohibición de inventar identidad humana o firmar como modelo, `Assisted-by` para transparencia y «sin firma DCO no se integra» aparecen en AGENTS (líneas 15, 30, 91), CONTRIBUTING (líneas 44, 50–54, 69, 80), [docs/development.md](../development.md) (línea 82) y [workflow](../agents/workflow.md) (líneas 64–67). El PR template lo recuerda en la checklist (línea 48).
- **Evidencia del historial actual:** de los 6 commits de `HEAD` en `1c04776`, **6/6** llevan `Signed-off-by:` y **5/6** llevan `Assisted-by:` (el commit inicial no lo lleva; es opcional). No se ha detectado un commit sin firma en el historial auditado. No se ha comprobado el contenido de ramas/PRs ajenos al commit base.
- **El fichero DCO está protegido por `check-docs.py`**, que lo exige entre los ficheros obligatorios (`REQUIRED`); su ausencia rompe el gate de documentación.
- **La política de no reescribir historia ajena y de ramas cortas** está en AGENTS (línea 30) y workflow (líneas 61–68); encaja con el DCO.

### 3.2 Huecos concretos

- **DCO-01 — No hay comprobación automática de `Signed-off-by` ni está configurada como gate (Alto).** El workflow [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) solo tiene el job `rust` («Calidad y documentación»), que ejecuta `check-docs.py` y `check.sh` (líneas 16–37). `check-docs.py` solo comprueba que exista el fichero `DCO` (línea 36), no los trailers de los commits. No hay workflow, script ni configuración en el repo que valide `Signed-off-by`. La foto de GitHub del 2026-12-24 muestra: ruleset activo `Proteger main` con únicamente `deletion`, `non_fast_forward` y `required_linear_history`; la API de branch protection clásica responde «Branch not protected»; y el PR #16 solo tenía el check «Calidad y documentación». Es decir: **ni el CI ni el ruleset impiden hoy integrar un PR sin DCO**; la colección de firmas depende de la checklist y de la revisión humana. *Mitigación actual:* requisito en AGENTS/CONTRIBUTING, checklist de PR, revisión independiente y el propio historial firmado. *Acción propuesta:* `scripts/check-dco.py` + job `dco` en CI (parche congelado en [§8.2.1](#821-workflow-de-ci-con-job-dco-y-script-nuevo)); alternativa: DCO GitHub App. El owner debe fijar el check como requerido en el ruleset ([§8.3](#83-configuración-de-github-propuesta-para-el-owner)).
  **Actualización ola 2 (2026-12-25) — automatización aplicada en la rama; ruleset configurado en la continuación:** `DEC-01`/`GOV-01` aceptada. En esta rama se añaden [`scripts/check-dco.py`](../../scripts/check-dco.py), sus tests en [`scripts/tests/`](../../scripts/tests/) y el job `dco` (check `DCO`) del workflow, con checkout `fetch-depth: 0` y permisos `contents: read`. El rango se resuelve antes de llamar al script: PR `base.sha..head.sha`; push `before..after` (si `before` es todo ceros, el script revisa todo el historial alcanzable desde `after`); `workflow_dispatch` con inputs opcionales `base`/`head` o merge-base con la rama por defecto. El script verifica al menos un trailer `Signed-off-by: Nombre <correo>` en el bloque de trailers final de cada commit de `base..head` (`--base` exclusivo, `--head` inclusivo); **el job de CI pasa `--include-merges`, por lo que también se exige a los merge commits** (el script sin esa bandera los excluye por defecto); un rango vacío es válido; si `--base` se omite o es todo ceros revisa todo el historial alcanzable desde `--head`; un trailer mal formado hace fallar el commit; devuelve 0/1/2. **Límites:** no valida identidad legal, autoría ni firma criptográfica. **Continuación (2026-12-25, CONT-06):** el ruleset `Proteger main` quedó **configurado** y exige pull request más los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`, manteniendo `deletion`, `non_fast_forward` y `required_linear_history`; `required_approving_review_count: 0` porque hay un único maintainer y GitHub no permite autoaprobar (la revisión independiente sigue siendo requisito de proceso y se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos); sin actores de bypass; el owner puede modificarlo. No se refrescó la API en esta tarea: el estado procede de la decisión del owner y del Lead.
- **DCO-02 — No se documentaba cómo verificar el DCO en el merge ni cómo conservar el trailer al hacer squash/rebase (Medio; corregido en este PR, con parches congelados pendientes).** En el commit base, [docs/development.md](../development.md) (línea 84) prefería «squash o rebase con historia lineal» y [workflow](../agents/workflow.md) (línea 68) dejaba el squash/rebase a criterio del Lead, sin decir que el commit resultante debía conservar `Signed-off-by` ni quién lo comprueba antes del merge; el ruleset observado exige historia lineal, por lo que el riesgo de perder el trailer en `main` era real. *Corrección aplicada:* CONTRIBUTING (línea 56) exige comprobar **todos** los commits antes del merge y conservar el `Signed-off-by` en squash/rebase; el PR template pide comprobar todos los commits (línea 62). *Pendiente:* reflejarlo también en `docs/development.md` y `docs/agents/workflow.md` (parches congelados, [§8.2.3](#823-docsdevelopmentmd-y-docsagentsworkflowmd)); el CI aún no lo verifica (DCO-01). **Ola 2:** `DEC-05`/`GOV-05` acepta la política (historia lineal; DCO verificado antes del merge y conservado en squash/rebase); en la integración se aplicaron los deltas de §8.2.3 y el job `DCO` verifica los trailers del rango. **Continuación (2026-12-25):** el ruleset configurado exige el check `DCO` (PR + 4 checks; 0 aprobaciones obligatorias por maintainer único; revisión independiente como requisito de proceso).
- **DCO-03 — `Assisted-by` no tenía formato canónico ni alcance claro (Bajo; corregido en CONTRIBUTING y PR template; queda el workflow congelado).** En el commit base se mencionaba como opcional sin sintaxis (`<agente/modelo>` en workflow, línea 67), sin definir dónde va ni que no sustituye al DCO. *Corrección aplicada:* CONTRIBUTING (línea 52) y PR template (líneas 22 y 62) fijan `Assisted-by: <Agente/Modelo>` (en commit o campo del PR), opcional y no sustituto del `Signed-off-by`. *Pendiente:* unificar `docs/agents/workflow.md` (parche congelado en §8.2.3). **Ola 2:** `DEC-05`/`GOV-05` acepta la política de DCO/merge; el estado de la sincronización de `docs/agents/workflow.md` se concreta en §8.2.3.
- **DCO-04 — DCO no es lo mismo que firma criptográfica, y la firma de commits/tags no se verifica en el repo (Observación).** El ruleset observado no incluye `required_signatures`; [development](../development.md) (línea 168) promete etiquetas firmadas para releases, pero no hay comprobación en CI ni procedimiento documentado. No es un incumplimiento DCO, es un control distinto (integridad de procedencia). *Acción:* decidir antes de la primera release si se exige firma criptográfica de commits/tags; documentarlo aparte del DCO. No se propone bloqueo ahora.
- **DCO-05 — El texto y los requisitos DCO no necesitan cambios (Observación).** `DCO`, AGENTS, CONTRIBUTING, desarrollo, workflow y PR template son coherentes; no se propone tocar `DCO` ni `AGENTS.md`. El riesgo está en la **verificación**, no en la definición.

## 4. Plantillas de issue/PR y checklist de contribución

### 4.1 Revisión campo por campo

La tabla resume lo detectado en el commit base `1c04776`; los números de línea son de ese commit. El Lead aplicó después las correcciones en los seis ficheros editables (con variaciones); el estado actual está en [§4.2](#42-estado-de-los-huecos-y-propuestas) y [§7](#7-tabla-de-hallazgos-y-seguimiento).

| Archivo | Campos revisados | Lo que cubre | Huecos |
|---|---|---|---|
| [`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md) | Resumen/`Closes`; Referencia TiviMate y paridad; Agente/trazabilidad; Tipo; Cómo se probó; Checklist; Notas | Bloque de referencia/paridad completo (líneas 7–14); `Assisted-by` y write scope (17–21); DCO (48); clean-room e informes internos (45–46); revisión independiente (49); documentación/CHANGELOG (50) | **TPL-01** (sin licencias/procedencia de terceros ni SBOM/avisos); **TPL-02** (`Closes #` sin `Refs`; sin campo de revisor); **CR-02** («No aplica» sin registrar consulta); la línea 48 no dice «todos los commits» (`§8.1.1`). |
| [`.github/ISSUE_TEMPLATE/agent_task.yml`](../../.github/ISSUE_TEMPLATE/agent_task.yml) | ID, fase, rol, contexto, referencia TiviMate y paridad, alcance, write scope, dependencias, aceptación, riesgos, comprobaciones | Referencia/paridad obligatoria (57–64); write scope y alcance (66–80); riesgos obligatorios (97–103); checkboxes de clean-room/datos (105–115) | **TPL-03**: no hay campo dedicado ni checkbox de licencias/procedencia de dependencias o assets, ni de SBOM/avisos. El textarea «Riesgos, clean-room y notas» menciona «licencia» pero mezclada con riesgos y sin pedir fuente/versión/hash/atribución. |
| [`.github/ISSUE_TEMPLATE/bug_report.yml`](../../.github/ISSUE_TEMPLATE/bug_report.yml) | Resumen, pasos, esperado/obtenido, versión, entorno, evidencia, comprobaciones | Aviso de no incluir contenido de terceros sin licencia (línea 9); datos sintéticos; evidencia saneada | Sin hueco urgente; no es editable en esta sesión (ver TPL-07). |
| [`.github/ISSUE_TEMPLATE/feature_request.yml`](../../.github/ISSUE_TEMPLATE/feature_request.yml) | Problema, propuesta, alternativas, fase, contexto, comprobaciones | Checkbox de originalidad/clean-room (línea 62); datos sintéticos (64) | Sin hueco urgente; no es editable en esta sesión. |
| [`.github/ISSUE_TEMPLATE/spike.yml`](../../.github/ISSUE_TEMPLATE/spike.yml) | Pregunta, por qué, timebox, criterios, entregable, notas, comprobaciones | Notas de licencias/riesgos (55); checkbox de referencia como consulta (64) | Sin hueco urgente; no es editable en esta sesión. |
| [`.github/ISSUE_TEMPLATE/config.yml`](../../.github/ISSUE_TEMPLATE/config.yml) | Enlaces de contacto | Enlace a CONTRIBUTING que menciona DCO y clean-room (11) | Sin cambios. |
| [`docs/agents/task-template.md`](../agents/task-template.md) | ID, fase, rol, contexto, referencia/paridad, alcance, dependencias, write scope, criterios, verificación, clean-room, riesgos, handoff | Referencia/paridad (19–20); clean-room y datos (46–51); material de origen permitido | **TPL-04**: sin sección de licencias/avisos/SBOM; «librerías con licencia» sin «compatible»; sin campo de consulta de referencia en tarea no de producto; handoff no menciona `docs/compliance/`. |
| [`docs/agents/handoff-template.md`](../agents/handoff-template.md) | Qué cambió, evidencia, referencia/paridad, no verificado, decisiones/riesgos, siguiente paso, handoff de datos, reglas | Evidencia de comandos y dispositivo; referencia/paridad; no verificado; decisiones; datos | **TPL-05**: no hay sección de licencias/SBOM/avisos ni registro de DCO; la regla de «no aplica» no recoge consulta de TiviMate en tareas no de producto (línea 47). |
| [`CONTRIBUTING.md`](../../CONTRIBUTING.md) | Antes de empezar; formas; entorno; flujo de PR; DCO y licencia; commits; agentes; qué no se acepta; revisión; seguridad; idioma | DCO 1.1 y licencia (48–54); material de terceros con licencia/aviso (54); clean-room y canal privado (96); flujo de PR y revisión | **TPL-06**: sin enlaces a `docs/compliance/`; sin procedimiento de actualización de avisos/SBOM; sin verificación DCO en merge; `Closes #N` sin `Refs`; sin regla de assets fuera de la lista aprobada. |
| [`README.md`](../../README.md) | Enfoque, agentes, estado, inicio, estructura, roadmap, contribuir, licencia/aviso legal | Licencia GPL, DCO, clean-room y aviso legal (120–127); enlace a CONTRIBUTING/clean-room (116) | **TPL-06**: no hay enlace a `docs/compliance/` ni a los avisos/SBOM/inventario; el lector no encuentra el estado de licencias de terceros. |

**Coherencia de palabras clave:** `scripts/check-docs.py` exige que el PR template, `agent_task.yml`, task-template y handoff contengan «tivimate» y «paridad» (casefold) y prohíbe frases obsoletas (patrones de las líneas 92–146). Los cambios aplicados **conservan** las secciones y palabras clave y no introducen frases obsoletas; hay que volver a ejecutar `python3 scripts/check-docs.py` al cerrar el PR.

### 4.2 Estado de los huecos y propuestas

> **Aplicado por el Lead con variaciones de redacción** (ver el diff del PR). Los parches originales sobre el commit base se conservan en [§8.1](#81-parches-para-los-ficheros-editables-permitidos) como registro de la propuesta; **no volver a aplicarlos**.

- **TPL-01 (Alto; corregido en este PR):** el PR template ya tiene el tipo de cambio «Licencias, procedencia, avisos o SBOM» (línea 32), la sección «Licencias, procedencia, privacidad y avisos» (43–53) con campos de dependencias/assets y de actualización de inventario/SBOM/avisos, checkboxes de dependencias, assets, SBOM y privacidad (50–53), y la checklist de DCO ampliada (62). La sección cubre también la reutilización de material de terceros y remite a `docs/compliance/`.
- **TPL-02 (Bajo; corregido en este PR):** el PR template admite `Closes #N` o `Refs #N` (líneas 3 y 5, en línea con AGENTS:43) y añade el campo «Revisor independiente» (21) y la referencia con versión (11).
- **TPL-03 (Medio; corregido en este PR):** `agent_task.yml` añade `licencias_procedencia` obligatorio después de `riesgos` (105–111), nota en el markdown de cabecera (9), checkbox propio (122) y ampliación del checkbox de privacidad/informes internos (120). El delta §8.1.7 también se aplicó: el textarea `riesgos` (101) ya no menciona «licencia» y remite al canal privado `[PROCEDENCIA]`; licencias queda solo en `licencias_procedencia`.
- **TPL-04 (Bajo; corregido en este PR):** task-template incorpora verificación de SBOM/compliance (43–44), clean-room ampliado (48–55), sección propia «Licencias, procedencia y avisos» (57–61), «librerías con licencia compatible» (49) y handoff con compliance (67).
- **TPL-05 (Bajo; corregido en este PR):** handoff-template añade la línea de DCO (22), la sección «Licencias, SBOM y privacidad» (29–33) y la regla de «No aplica» con matiz de consulta de TiviMate (55).
- **TPL-06 (Medio; corregido en este PR):** CONTRIBUTING enlaza `docs/compliance/` (14), añade `Closes/Refs` (46), `Assisted-by` canónico (52), verificación DCO en merge y conservación en squash/rebase (56) y la sección «Licencias, assets y SBOM» (58–73) con escalado al owner, SBOM y privacidad; README añade la sección «Cumplimiento, licencias y cadena de suministro» y enlaces. El detalle de líneas actuales puede variar si el Lead sigue ajustando redacción.
- **TPL-07 (Observación, aceptado):** las demás plantillas de issue (`bug_report`, `feature_request`, `spike`, `config`) están razonablemente cubiertas para su público (avisos de datos/clean-room, originalidad y notas de licencia). No se proponen ediciones en esta sesión porque no están en el conjunto editable permitido; si se quiere homogeneizar, se haría en otra tarea.
- **TPL-08 (Observación, aceptado):** la base del PR template era buena (referencia/paridad, DCO, clean-room, informes internos, revisión independiente, documentación, tamaño). Los cambios aplicados son **aditivos** y no debilitan ninguna regla existente.
- **Deltas menores pendientes:** solo la unificación de `Assisted-by`/squash en los documentos congelados (§8.2.3), que no se aplica en esta sesión. El delta del campo `riesgos` de `agent_task.yml` (§8.1.7) ya está aplicado.

## 5. Avisos de terceros y política de assets

### 5.1 Estado actual (verificado)

**Nota de lectura:** las dos primeras viñetas y la cifra de 64 ficheros son la foto del commit base `1c04776`. La integración de la ola 2 (2026-12-25) añadió los spikes de §1.4; la foto del árbol integrado se añade al final de esta sección.

- **Sin componentes de terceros en el runtime de producto.** `Cargo.toml` solo declara los dos crates propios; `Cargo.lock` raíz contiene únicamente `tivirust-core` y `tivirust-m3u` (versión `0.1.0`), ambos con `license = "GPL-3.0-or-later"` heredada. No hay dependencias externas de build, desarrollo ni runtime **en el workspace raíz**.
- **Sin assets de terceros incorporados** en el commit base. El árbol versionado (64 ficheros) no contenía iconos, fuentes, imágenes, sonidos ni layouts de terceros; no había app/UI/APK.
- **SBOM inicial:** lista solo los dos componentes propios ([sbom/README.md](sbom/README.md)).
- **Conclusión:** **hoy no hay avisos de terceros de runtime de producto que distribuir**; lo que aplica es `LICENSE` (GPL-3.0-or-later) del proyecto. Esta afirmación es una foto del commit base y no una garantía futura. **Actualización ola 2:** AG-007/[ADR-0006](../adr/0006-persistence-and-credentials.md) quedó aceptado el 2026-12-25; sus dependencias de Fase 1 (`rusqlite` `bundled`, criptografía, normalización, etc.) **no están en el producto ni en el `Cargo.lock` raíz**; el lockfile aislado de `spikes/persistence` ya las fija como no-producto (§4A.2 del inventario). `DEC-02`/`GOV-02` adopta este registro y [`asset-register.md`](asset-register.md) como registros oficiales y gate de release. No hay APK de producto ni avisos de release que distribuir.
- **Integración de la ola 2 (2026-12-25) — árbol integrado:** 316 ficheros versionados en la integración; **319 con los tres documentos nuevos de la continuación** (decisión y dos planes; `git ls-files` dará 316 hasta que el Lead los añada/commitee). Existen prototipos y harnesses no de producto en `spikes/` con dependencias de terceros propias: Compose/AndroidX (spike UI), NSH 0.11.0 (demo), Media3 1.6.1 (playback), `jni` 0.21.1 y UniFFI 0.33.0/JNA 5.17.0 (FFI), `rusqlite` 0.44.0 y 75 paquetes de terceros (persistencia de escritorio), `kotlin-stdlib` 2.1.20/`annotations` 13.0 y `rust-std` 1.98.1 (APK de packaging). Sus APKs de laboratorio **no se versionan**; solo el de packaging tiene SBOM propio ([APK-SBOM](sbom/APK-SBOM.md)). Sus obligaciones están en [`third-party-notices.md` §1A](third-party-notices.md#1a-spikes-de-la-ola-2-no-producto-componentes-de-terceros-y-obligaciones-2026-12-25) y el inventario en [`dependency-inventory.md` §4A](dependency-inventory.md#4a-spikes-de-la-ola-2-no-producto). No hay assets de terceros de diseño ni de TiviMate: los recursos de los spikes son propios y se auditan en [`asset-register.md` §1.1](asset-register.md#11-auditoría-de-assets-versionados-en-los-spikes-2026-12-25) (sin filas en el registro). El `gradle-wrapper.jar` de Compose (build-only) y `LICENSE-APACHE` de NSH son los únicos ficheros de terceros no visuales añadidos. **Sigue sin haber app, APK ni release de producto, ni `NOTICE` raíz.** **Continuación (2026-12-25):** ADR-0007 aceptado (no implementado) y ruleset configurado; el gate no está cerrado (#29/AG-011, 18/20 no demostrado, AG-010 abierto).

El detalle operativo está en [`third-party-notices.md`](third-party-notices.md), creado en este PR como registro semilla (estado, lista aprobada, planificados, obligaciones, proceso y límites). Para assets existe [`asset-register.md`](asset-register.md), semilla sin filas; no sustituye la obligación de actualizar avisos y registro antes de la release.

### 5.2 Aprobados en ADR-0004, aún no incorporados

[ADR-0004](../adr/0004-visual-parity-and-open-assets.md) (líneas 17–22) aprueba: **Phosphor Icons (MIT)**, **Roboto (OFL-1.1)**, **Noto Sans / variantes de script (OFL-1.1)** como fallback y **Material Symbols (Apache-2.0)** como alternativa. Obligaciones que habrá que verificar al incorporarlos (resumen; ver [third-party-notices.md](third-party-notices.md)):

- **MIT:** aviso de copyright + texto de permiso en copias o porciones sustanciales; atribución; sin garantía.
- **OFL-1.1:** aviso de copyright + texto OFL; no venta aislada de la fuente; respetar los nombres reservados que declare cada fuente; las modificadas siguen bajo OFL.
- **Apache-2.0:** copia de la licencia; avisos de copyright/atribución; `NOTICE` si el paquete lo incluye; marcar archivos modificados.
- **Marca y recursos:** no se usan la marca, el logo, el icono, el paquete ni recursos del APK de TiviMate o de otro cliente; la referencia se consulta, no se incorpora.

No se han generado avisos concretos de estos componentes porque no están incorporados; versiones, hashes y copyrights se fijarán al darlos de alta.

### 5.3 Huecos

- **LIC-01 — No existía un registro central de avisos/obligaciones de terceros (Medio; corregido parcialmente en este PR).** La política estaba repartida entre AGENTS (línea 28), ADR-0003 (líneas 22, 34–36), ADR-0004, clean-room (líneas 49, 65) y development (líneas 141, 169), sin un documento que dijera qué hay hoy, qué obligaciones se derivan y qué falta antes de release. `third-party-notices.md` lo crea como semilla; no está completo para una release futura. **Integración (2026-12-25):** el registro añade §1A con los componentes de terceros de los spikes (no producto) y sus obligaciones; el inventario de detalle está en `dependency-inventory.md` §4A.
- **LIC-02 — No hay artefacto de release, ubicación ni gate de revisión de avisos (Medio, propuesto sin aplicar).** [development](../development.md) (línea 169) dice que cada release incluirá «avisos de licencias, SBOM», pero no dónde se publican, quién los revisa ni qué comprobación bloquea el release. [roles](../agents/roles.md) (línea 70) asigna «avisos de licencias, SBOM y notas de release» a Documentación/Release, sin checklist. *Mitigación:* criterios de salida de roadmap (líneas 82, 135), rol existente y la checklist propuesta en [third-party-notices.md §6.2](third-party-notices.md#62-antes-de-una-release-propuesta-no-existe-todavía-un-paquete-ni-un-release). *Propuesta:* ubicación y responsable (DEC-02, [§7.1](#71-decisiones-planteadas-y-estado-tras-la-ola-2-2026-12-25)); README/CONTRIBUTING ya enlazan el registro (aplicado). **Ola 2:** **aceptada** (`DEC-02`/`GOV-02`): `third-party-notices.md` y `asset-register.md` son registros oficiales y gate de release; `NOTICE` raíz a valorar cuando exista APK. **Pendiente de ejecutar:** AG-006 de producto (artefacto de avisos/empaquetado), materializar la checklist de release y el `NOTICE` cuando exista APK de producto; no hay release todavía. **Integración (2026-12-25):** AG-006 produjo un APK de spike no versionado con SBOM propio y avisos preliminares ([APK-SBOM](sbom/APK-SBOM.md)); no es release ni aviso de producto.
- **LIC-03 — No había puerta explícita para assets fuera de ADR-0004 o licencias nuevas (Medio; corregido parcialmente en este PR).** AGENTS (línea 27) y clean-room (línea 65) permiten material compatible, pero en el commit base no se decía que un asset no listado o una licencia nueva requiriera decisión del owner y actualización de ADR/registro antes de incorporarlo. *Corrección aplicada:* CONTRIBUTING exige parar y escalar al owner ante un asset fuera de la lista de ADR-0004 o una licencia nueva; [`asset-register.md`](asset-register.md) recoge la regla y el procedimiento. *Pendiente:* adoptar formalmente el registro/gate (DEC-03). **Ola 2:** **aceptada** (`DEC-03`/`GOV-03`): registro y gate adoptados; altas fuera de ADR-0004 o con licencia nueva → owner y, si procede, ADR. No hay assets que registrar.
- **LIC-04 — No había trazabilidad por asset (hash, versión, copyright) (Alto; corregido parcialmente en este PR).** Es el mismo hueco que CR-01 desde el punto de vista de avisos: sin ficha de asset no se podía reconstruir la atribución ni demostrar que el aviso corresponde a la versión distribuida. *Corrección aplicada:* [`asset-register.md`](asset-register.md) (semilla sin filas) y los campos del PR template; la adopción/gate queda sujeta a DEC-03. No hay assets todavía. **Ola 2:** **aceptada** (`DEC-02`/`GOV-02` y `DEC-03`/`GOV-03`): el registro y su gate quedan adoptados; sigue **sin filas de producto** y sin assets de terceros incorporados, por lo que no hay todavía atribución que verificar. **Integración (2026-12-25):** se auditó el árbol integrado y se documentó en [`asset-register.md` §1.1](asset-register.md#11-auditoría-de-assets-versionados-en-los-spikes-2026-12-25): recursos propios de spikes, `gradle-wrapper.jar` (build-only) y `LICENSE-APACHE` de NSH; ninguno abre fila de asset.
- **LIC-05 — Estado actual verificado y sin avisos pendientes hoy (Observación; aceptado).** No hay componentes de terceros en el SBOM raíz ni assets incorporados **a producto**. *Acción:* volver a comprobar en cada alta y antes de cada release; no afirmar «cumplimiento» futuro. **Ola 2:** se mantiene la foto del producto; las dependencias de AG-007 (Fase 1) no están en producto. **Integración (2026-12-25):** el árbol sí tiene dependencias de terceros en los spikes (`dependency-inventory.md` §4A), con avisos preliminares en `third-party-notices.md` §1A; no son producto, no hay APK de producto ni release.
- **LIC-06 — Qué revisa quién (propuesta).** Autor (declaración), revisor independiente (licencia/procedencia/avisos), rol Documentación/Release (mantenimiento), owner (aprobación de release y de licencias nuevas), asesoría legal según [§6](#6-revisión-legal). Está detallado en [third-party-notices.md §6.3](third-party-notices.md#63-quién-revisa).

## 6. Revisión legal

### 6.1 Naturaleza y límites

Esta sección es una **lista de disparadores de ingeniería**, no una opinión legal. No se ha realizado revisión legal profesional; no hay abogado ni asesor implicado; nada de este documento crea una relación asesor-cliente ni garantiza cumplimiento. La decisión de cuándo, con quién y con qué alcance se contrata una revisión legal es del **owner** (ADR-0004, línea 26; AGENTS, línea 96). Antes de la primera release pública es necesario planificarla; el coste y el alcance se acuerdan aparte. **Ola 2 (2026-12-25):** `DEC-04`/`GOV-04` acepta que la revisión legal profesional se planifique **antes de la primera release pública** (marca/*trade dress*, licencias/avisos y patentes si procede) y **antes de adoptar FFmpeg o redistribuir componentes del SDK**; FFmpeg no se adopta sin ADR. La revisión **no se ha realizado**; el owner fija profesional y presupuesto.

### 6.2 Disparadores

| Situación | ¿Revisión legal profesional? | Por qué / base documental |
|---|---|---|
| Primera release pública; cambio de nombre, icono, paquete, identidad o fidelidad visual; comparación con TiviMate | **Sí**, antes de publicar | Trade dress, marca y similitud; ADR-0004 (línea 26), [visual-spec](../visual-spec.md) (línea 157), [roadmap](../roadmap.md) (líneas 149, 156). El owner debe aprobar la matriz de desviaciones. |
| Nueva dependencia o asset fuera de la lista de ADR-0004, o licencia poco conocida (MPL, LGPL, SSPL, términos propietarios, SDK de terceros) | **Sí** si hay duda o el owner lo requiere | Compatibilidad con GPL-3.0-or-later y obligaciones de aviso; AGENTS (línea 27), clean-room (línea 65), ADR-0003 (líneas 22, 34). |
| FFmpeg, extensión nativa de códecs o cualquier librería con condiciones LGPL/GPL | **Sí**, antes de adoptarla | Licencia del build, enlazado, código/avisos, `--enable-nonfree` y **patentes de códecs** (AVC, HEVC, AAC, según build y territorio). ADR-0001 (líneas 18, 34), ADR-0003 (línea 34), [architecture](../architecture.md) (línea 94). Solo se considerará si el PoC encuentra huecos reales; no está decidido. |
| Android SDK/NDK, JDK, Gradle, Android TV/Play/F-Droid y términos de distribución | **Sí**, antes de distribuir | No son licencias OSI en todos los casos; los términos del SDK/NDK y de tienda imponen condiciones de uso y redistribución. Ver [third-party-notices.md §4](third-party-notices.md#4-herramientas-de-build-y-ci-no-distribuidas). |
| Integración con servicios o SDKs de terceros (Trakt, OpenSubtitles, SMB, Stalker, voz, cast) | **Sí**, por integración, antes de implementar | Términos de servicio/API, marca, privacidad y datos. La mayoría son fases posteriores; no MVP. [roadmap](../roadmap.md) (líneas 120–129), [product-brief](../product-brief.md). |
| Cumplimiento de atribución: OFL (nombres reservados), Apache `NOTICE`, avisos MIT | Revisión de cumplimiento en release; **legal si hay duda** o se modifica la fuente | Obligaciones de aviso descritas en [third-party-notices.md §5](third-party-notices.md#5-obligaciones-por-licencia-resumen-operativo); no requieren abogado si se sigue la lista y se conservan textos. |
| Auditoría de licencias de release (SBOM ↔ inventario ↔ avisos ↔ textos ↔ fuente) | Gate interno obligatorio; **legal** si aparece un hueco o una excepción | Criterios de salida de [roadmap](../roadmap.md) (líneas 82, 135, 155), [development](../development.md) (líneas 167–171). |
| Duda de procedencia, copia de expresión ajena o reclamación de trade dress/marca | **Sí**, de inmediato; preservar evidencia y pausar la distribución | clean-room (líneas 78–82); canal privado `[PROCEDENCIA]` (SECURITY, líneas 64–66). |
| Búsqueda de nombre/marca y dominio antes de release pública (`TiviRust` es nombre de trabajo) | **Sí**, búsqueda de marca por profesional | clean-room (línea 76); roadmap (línea 41 de status/decisiones). |
| Documentación, código propio, tareas internas sin material de terceros | No; siguen aplicando clean-room, DCO y plantillas | [AGENTS](../../AGENTS.md), [workflow](../agents/workflow.md), [tivimate-reference](../tivimate-reference.md). |

### 6.3 Recomendación

1. **Antes de la primera release pública:** planificar revisión legal de (a) similitud visual/trade dress y marca, (b) licencias/avisos y (c) patentes si el build incorpora códecs nativos. El owner decide alcance, presupuesto y profesional (ADR-0004, línea 26). **Aceptado por `DEC-04`/`GOV-04` (ola 2); pendiente de ejecutar.**
2. **Al adoptar FFmpeg o cualquier dependencia fuera de la lista:** parar, documentar la propuesta, consultar al owner y no incorporar sin revisión específica y, si procede, ADR. **Aceptado por `DEC-04`/`GOV-04`; FFmpeg no adoptado.**
3. **Registrar el resultado** de cualquier revisión legal (fecha, alcance, conclusiones y condiciones) en la issue/PR o en `docs/compliance/` antes de la release. **Pendiente:** no hay resultado que registrar porque la revisión no se ha realizado.
4. **Esta auditoría no sustituye asesoría legal** ni debe citarse como aprobación de cumplimiento. Se mantiene tras la ola 2.

## 7. Tabla de hallazgos y seguimiento

> Ningún hallazgo **crítico** abierto en el estado actual: no hay componentes/assets de terceros incorporados y el historial auditado tiene DCO. Las severidades miden el riesgo del hueco, no una infracción consumada. «Mitigación» indica el control existente que reduce el riesgo hoy. **Estado:** refleja la rama tras las correcciones aplicadas por el Lead; la evidencia de la columna 5 es del commit base salvo las líneas actuales indicadas.

| ID | Sev. | Estado | Hallazgo | Evidencia (base `1c04776`) | Mitigación y acción |
|---|---|---|---|---|---|
| CR-01 | Alto | Corregido parcialmente en este PR (semilla) · **Ola 2:** registro y gate adoptados (`DEC-02`/`GOV-02`, `DEC-03`/`GOV-03`); sin filas de producto · **Integración:** auditoría de recursos de spikes en `asset-register.md` §1.1 | No existía registro/plantilla de assets de terceros (origen, versión, licencia, autor, hash, atribución, ruta, aprobación) ni puerta previa; ahora hay registro semilla sin filas y campos en el PR; la ola 2 adopta el registro y su gate | ADR-0004:17–22; clean-room:47–49,65; visual-spec:58,83; `docs/compliance/asset-register.md`; PR template:43–53 | Mitigado por: lista cerrada ADR-0004, review y ausencia de assets de terceros. Acción: registro y gate adoptados (`GOV-02`/`GOV-03`); sigue sin filas de producto hasta que exista un asset aprobado; los recursos propios de los spikes se auditan sin abrir filas. |
| CR-02 | Bajo | Corregido en este PR | «No aplica» en tareas no de producto no distinguía falta de paridad de falta de consulta; no se pedía versión/ruta de referencia | PR template:9,11; task-template:60; handoff:55; agent_task:9,61; base: PR template:9; task-template:19–20; handoff:47 | Mitigado por: guía §6 y revisión. Acción: aplicado en PR, task, handoff y `agent_task.yml` |
| CR-03 | Observación | Aceptado | Clean-room de expresión (no de acceso ciego), prohibiciones, referencia acotada, canal `[PROCEDENCIA]`, revisión independiente y «la herramienta no cambia la procedencia» están bien cubiertos | clean-room:5,22–34,48,80; ADR-0005:16–21,33; SECURITY:64–66; workflow:109–113; roles:60–66; `git ls-files` sin material de referencia | Sin acción; mantener |
| DCO-01 | Alto | **Ola 2:** automatización aplicada en la rama (`scripts/check-dco.py` + job `DCO` con `--include-merges`). **Continuación (2026-12-25):** ruleset `Proteger main` configurado: PR + checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; 0 aprobaciones obligatorias por maintainer único (revisión independiente como requisito de proceso); sin bypass; el owner puede modificarlo | Sin comprobación automática de `Signed-off-by` ni gate forzado: CI solo docs+Rust; ruleset observado sin checks/PR/revisión requeridos; PR #16 solo con check de CI | ci.yml:16–37 (base); check-docs.py:36; `gh api` ruleset/branch protection y PR #16 (2026-12-24); check-docs no valida trailers | Mitigado por: checklist, revisión, commits firmados y job `DCO` de la rama. Acción: aplicado en la rama (`§8.2.1`/`§8.2.2`) y exigido por el ruleset configurado el 2026-12-25 (`§8.3`, DEC-01); la revisión independiente sigue siendo requisito de proceso. |
| DCO-02 | Medio | Corregido en este PR (parcial) · **Ola 2:** `DEC-05`/`GOV-05` aceptada · **Integración:** aplicado en `docs/development.md` y `docs/agents/workflow.md` (§8.2.3) · **Continuación:** ruleset configurado exige `DCO` | No se documentaba verificación DCO en merge ni conservación de `Signed-off-by` en squash/rebase; ruleset exige historia lineal | development:84; workflow:68; ruleset `required_linear_history`; actual: CONTRIBUTING:56; PR template:62 | Mitigado por: review y checklist. Acción: aplicado en CONTRIBUTING, PR template, `docs/development.md` y workflow; `DEC-05`/`GOV-05` acepta la política; ver §8.2.3 y §9.1. El ruleset configurado el 2026-12-25 exige `DCO` (0 aprobaciones obligatorias por maintainer único; revisión independiente como requisito de proceso). |
| DCO-03 | Bajo | Corregido en este PR (parcial) · **Ola 2:** `DEC-05`/`GOV-05` aceptada · **Integración:** aplicado en `docs/agents/workflow.md` (§8.2.3) | `Assisted-by` sin formato canónico, alcance ni aclaración de que no sustituye al DCO | AGENTS:30; workflow:67; roles:81; actual: CONTRIBUTING:52; PR template:22,62 | Mitigado por: es opcional. Acción: aplicado en CONTRIBUTING, PR y workflow (`Assisted-by: <Agente/Modelo>`, no sustituye al DCO); ver §8.2.3. |
| DCO-04 | Observación | Aceptado | Firma criptográfica ≠ DCO; no hay `required_signatures` en el ruleset observado; tags firmadas prometidas sin verificación en repo | development:168; ruleset observado (2026-12-24) | Acción: decidir antes de release; no bloquea DCO actual |
| DCO-05 | Observación | Aceptado | Texto DCO 1.1 canónico y coherente; sin CLA; requisitos alineados; 6/6 commits con `Signed-off-by`, 5/6 con `Assisted-by` | DCO:1–34; AGENTS:15,30; CONTRIBUTING:48–54; development:82; workflow:64–67; `git log` | Sin acción; no tocar `DCO` ni `AGENTS.md` |
| TPL-01 | Alto | Corregido en este PR | En el commit base el PR no pedía licencia/procedencia de dependencias/assets ni actualización de SBOM/avisos; checkbox «original» no cubría reutilización compatible | Base: PR template:23–30,41–51; actual: PR template:32,43–53,62; CONTRIBUTING:58–73 | Aplicado por el Lead con variaciones; reutilización cubierta por la nueva sección; no hay terceros |
| TPL-02 | Bajo | Corregido en este PR | PR solo `Closes #` (contradecía AGENTS:43, que acepta `Refs`) y no registraba revisor independiente | Base: PR template:3–5,16–21; actual: PR template:3,5,11,21; AGENTS:43 | Aplicado: `Closes #N`/`Refs #N`, referencia con versión y campo de revisor |
| TPL-03 | Medio | Corregido en este PR | `agent_task.yml` sin campo ni checkbox dedicados de licencias/procedencia/assets/SBOM; «Riesgos…» lo mencionaba de pasada | Base: agent_task:97–103,105–115; actual: agent_task:9,105–111,120–122 | Aplicado: campo `licencias_procedencia` (tras `riesgos`), nota y checkbox; `riesgos` ya no menciona licencia (§8.1.7 aplicado) |
| TPL-04 | Bajo | Corregido en este PR | task-template sin licencias/avisos/SBOM; «librerías con licencia» no decía compatible; sin consulta de referencia en tarea no de producto | Base: task-template:19–20,46–56; actual: task-template:43–44,49,57–61,67 | Aplicado: verificación, clean-room ampliado, sección propia y handoff |
| TPL-05 | Bajo | Corregido en este PR | handoff-template sin licencias/SBOM/avisos ni registro DCO; regla «no aplica» no recogía consulta de TiviMate | Base: handoff-template:17–22,47; actual: handoff-template:22,29–33,55 | Aplicado: línea DCO, sección «Licencias, SBOM y privacidad» y regla |
| TPL-06 | Medio | Corregido en este PR | CONTRIBUTING/README sin enlaces a `docs/compliance/`, sin alta/actualización de avisos y assets, sin verificación DCO en merge; `Closes #N` sin `Refs` | Base: CONTRIBUTING:11–13,45,48–54; README:114–127; actual: CONTRIBUTING:14,46,52,56,58–73; README sección «Cumplimiento…» | Aplicado por el Lead; enlaces, secciones, DCO en merge y escalado al owner |
| TPL-07 | Observación | Aceptado | `bug_report`, `feature_request`, `spike` y `config` tienen cobertura razonable para su público; no son editables en esta sesión | bug_report:9; feature_request:60–64; spike:54–64; config:9–11 | Sin acción; homogeneizar en otra tarea si se quiere |
| TPL-08 | Observación | Aceptado | La base del PR template es sólida (referencia/paridad, DCO, clean-room, informes internos, revisión, docs); los cambios son aditivos | PR template:7–14,41–51 | Sin acción; no debilitar |
| LIC-01 | Medio | Corregido en este PR (semilla) · **Ola 2:** adoptado como registro oficial y gate de release (`DEC-02`/`GOV-02`) · **Integración:** §1A con componentes de spikes | No existía registro central de avisos/obligaciones de terceros; ahora `third-party-notices.md` cubre estado, aprobados, planificados, obligaciones, proceso y límites | `Cargo.lock`:5–14; Cargo.toml:5–14; `third-party-notices.md`; sbom/README.md | Acción: mantener actualizado; no está completo hasta release. Adoptado como oficial y gate (`GOV-02`); sin terceros en producto; los de los spikes, en §1A. |
| LIC-02 | Medio | Propuesto sin aplicar · **Ola 2:** aceptado (`DEC-02`/`GOV-02`); ejecución pendiente (AG-006 de producto/release) · **Integración:** AG-006 del spike aportó APK y SBOM de laboratorio | Sin artefacto de release, ubicación, responsable de gate ni checklist de avisos; development:169 no concreta | development:167–171; roles:70; roadmap:82,135; checklist propuesta en `third-party-notices.md` §6.2 | Mitigado por: roadmap, rol y checklist propuesta. Acción: `DEC-02`/`GOV-02` adoptó registros y gate; `NOTICE` raíz a valorar cuando exista APK de producto; AG-006 de producto y release pendientes. El APK del spike de packaging no es release. |
| LIC-03 | Medio | Corregido parcialmente en este PR (DEC-03) · **Ola 2:** aceptado (`DEC-03`/`GOV-03`) | Había puerta implícita pero no explícita para assets fuera de ADR-0004 o licencias nuevas; ahora CONTRIBUTING exige escalar al owner y el registro lo recoge | ADR-0004:17–22; AGENTS:27,32; clean-room:65; actual: CONTRIBUTING:61; `asset-register.md` | Aplicado: escalado al owner documentado y regla adoptada (`GOV-03`): altas fuera de ADR-0004 o con licencia nueva → owner y, si procede, ADR; sin assets de producto todavía; auditoría de recursos de spikes en `asset-register.md` §1.1. |
| LIC-04 | Alto | Corregido parcialmente en este PR (semilla) · **Ola 2:** registro y gate adoptados (`DEC-02`/`GOV-02`, `DEC-03`/`GOV-03`); sin filas · **Integración:** auditoría de spikes documentada | Sin trazabilidad por asset (hash, versión, copyright) para reconstruir la atribución distribuida; ahora hay esquema/registro semilla y campos en el PR, sin filas | Igual que CR-01; visual-spec:58,83; `asset-register.md`; PR template:47–51 | Mitigado por: no hay assets de producto aún. Acción: registro y gate adoptados (`GOV-02`/`GOV-03`); cada alta exigirá fila y declaración previas. La auditoría de recursos propios/spikes no abre filas (asset-register §1.1). |
| LIC-05 | Observación | Aceptado | Estado actual verificado del producto: 0 dependencias externas en el workspace raíz, 0 assets de terceros de producto, SBOM raíz solo con crates propias; no hay avisos de release que distribuir | Cargo.lock:5–14; Cargo.toml; git ls-files; sbom/README.md | Sin acción para producto; re-comprobar en cada alta y release; no afirmar cumplimiento futuro. **Integración:** el árbol tiene dependencias de terceros en los spikes (dependency-inventory §4A) y avisos en third-party-notices §1A; no son producto ni release. |
| LIC-06 | Observación | Aceptado | Responsables propuestos: autor, revisor, Documentación/Release, owner y legal según disparadores | roles:68–72; third-party-notices.md §6.3 | Acción: `DEC-02`/`GOV-02` confirma responsables (Documentación/Release mantiene; revisor comprueba; owner aprueba release); confirmar en release. |
| LEG-01 | Medio | Corregido en este PR · **Ola 2:** `DEC-04`/`GOV-04` aceptada | Disparadores de revisión legal dispersos; faltaban FFmpeg/patentes, términos de SDK/NDK, integraciones de terceros y casos OFL/atribución | ADR-0004:26; ADR-0001:18,34; ADR-0003:34; architecture:94; roadmap:149; actual: [§6](#6-revisión-legal) y CONTRIBUTING:71 | Mitigado por: menciones parciales. Acción: documentado en §6 y enlazado desde CONTRIBUTING; `DEC-04`/`GOV-04` acepta planificar la revisión legal profesional antes de la primera release y antes de FFmpeg/SDK; no realizada. |
| LEG-02 | Medio | Aceptado (pendiente del owner) · **Ola 2:** planificado por `DEC-04`/`GOV-04`; **no realizado** | No se ha realizado revisión legal profesional; es requisito antes de la primera release pública (trade dress + licencias; patentes si aplica) y antes de adoptar FFmpeg o redistribuir SDK | ADR-0004:26; visual-spec:157; roadmap:149,156; este documento | Acción: `DEC-04`/`GOV-04` acepta el momento y los disparadores; el owner agenda alcance/profesional antes de release y se registrará el resultado. No se afirma realizada. |
| LEG-03 | Observación | Aceptado | Esta auditoría es de ingeniería, no asesoría legal; no garantiza cumplimiento ni sustituye a un abogado | Este documento; ADR-0003:36 | Sin acción; mantener el límite explícito |

### 7.1 Decisiones planteadas y estado tras la ola 2 (2026-12-25)

Las decisiones `DEC-01`…`DEC-05` de esta tabla se aceptaron el 2026-12-25 en la instrucción del owner registrada en [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md) como `GOV-01`…`GOV-05`. Se conserva la recomendación original; la última columna refleja qué está aceptado, qué se ejecutó en esta rama y qué queda pendiente.

| ID | Decisión | Opciones / recomendación | Coste y momento | Estado tras la ola 2 (2026-12-25) |
|---|---|---|---|---|
| DEC-01 (`GOV-01`) | ¿Se automatiza el DCO y se hace obligatorio en `main`? | Recomendado: aplicar `§8.2.1` y `§8.2.2` (script + job `DCO`), y configurar el ruleset para exigir PR, aprobación y checks `DCO` y `Calidad y documentación`. Alternativa: DCO GitHub App. | Bajo; antes de abrir contribuciones. Toca ficheros congelados → decisión/Lead. | **Aceptada** (`GOV-01`): automatizar DCO + secret scanning básico + comprobación del SBOM en CI y exigir checks/PR/revisión. **Ejecutado en la rama:** `scripts/check-dco.py`, `scripts/check-secrets.py`, tests y jobs `dco` (`DCO`), `secrets` (`Secret scanning`) y `sbom` (`SBOM`) del workflow. **Integración:** el Lead amplió el job `sbom` para ejecutar los tests de `tools/sbom` (70), `validate_sbom.py --check`, `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check`; cobertura añadida en la rama, ejecutada en verde en el PR #28 (run `51840478446`, commit `d7b8373`). **Continuación (2026-12-25, CONT-06):** el ruleset `Proteger main` quedó **configurado** y exige pull request y los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; mantiene `deletion`, `non_fast_forward` y `required_linear_history`; `required_approving_review_count: 0` porque hay un único maintainer y GitHub no permite autoaprobar (la revisión independiente sigue siendo requisito de proceso y se elevará a aprobación obligatoria cuando exista un segundo revisor); sin actores de bypass; el owner puede modificarlo. |
| DEC-02 (`GOV-02`) | ¿Dónde se publican los avisos y qué gate de release se exige? | Recomendado: adoptar `third-party-notices.md` como registro fuente y, antes de la primera release, un artefacto `THIRD_PARTY_NOTICES` en el paquete, enlazado desde README/notas; checklist §6.2; rol Documentación/Release + revisor + owner. | Bajo; antes de la primera release. | **Aceptada** (`GOV-02`): [`third-party-notices.md`](third-party-notices.md) y [`asset-register.md`](asset-register.md) adoptados como registros oficiales y gate de release; `NOTICE` raíz a valorar cuando exista APK. **Pendiente:** AG-006 de producto/release y materializar el artefacto; sin APK de producto ni terceros en producto. **Integración:** §1A registra los componentes de los spikes; el APK del spike de packaging tiene SBOM propio y avisos preliminares, no es release. |
| DEC-03 (`GOV-03`) | ¿Se adopta [`asset-register.md`](asset-register.md) como registro oficial y gate, y quién aprueba altas fuera de ADR-0004? | La semilla ya existe (sin filas). Recomendado: sí; cada asset con origen, versión, licencia, copyright, hash, ruta y aprobación; altas fuera de la lista de ADR-0004 o licencias nuevas → owner + ADR/actualización. | Bajo; antes del primer asset (Fase 0/5). | **Aceptada** (`GOV-03`): registro oficial y gate adoptados; altas fuera de ADR-0004 o con licencia nueva → owner y, si procede, ADR. **Sin altas ni filas de producto todavía.** **Integración:** auditoría de recursos de los spikes en `asset-register.md` §1.1, sin abrir filas. |
| DEC-04 (`GOV-04`) | ¿Cuándo y con qué alcance se hace la revisión legal? | Recomendado: antes de la primera release pública: trade dress/marca + licencias/avisos + patentes si hay códecs nativos; FFmpeg solo si se propone. Owner fija profesional y presupuesto. | Medio; antes de release. No es un gasto de esta sesión. | **Aceptada** (`GOV-04`): revisión legal profesional planificada antes de la primera release (marca/*trade dress*, licencias/avisos y patentes si procede) y antes de adoptar FFmpeg o redistribuir componentes del SDK; FFmpeg no se adopta sin ADR. **No realizada**; el owner decide profesional y presupuesto. |
| DEC-05 (`GOV-05`) | Política de merge y DCO | Recomendado: mantener historia lineal; documentar que squash/rebase conserva `Signed-off-by`; verificación antes del merge y check `DCO` en CI; quién firma el commit de merge. | Bajo; al aplicar parches de `§8.2.3`. | **Aceptada** (`GOV-05`): historia lineal, DCO verificado antes del merge y conservado en squash/rebase. **Continuación (2026-12-25, CONT-06):** el ruleset configurado exige el check `DCO`; 0 aprobaciones obligatorias por maintainer único y revisión independiente como requisito de proceso. **Aplicado en la integración:** `docs/development.md` y `docs/agents/workflow.md` sincronizados (y `docs/clean-room.md` para §8.2.4); ver §8.2.3 y §9.1. |

> **Numeración unificada (2026-12-24; ampliada el 2026-12-25):** el [README de cumplimiento](README.md), [privacy-risk-register.md](privacy-risk-register.md) y este documento comparten la correspondencia: privacidad D1–D5 = `PRIV-01`…`PRIV-05` del registro del owner; privacidad D6 = gobernanza DEC-01/`GOV-01`; privacidad D7 = gobernanza DEC-02/`GOV-02`; gobernanza DEC-03/`GOV-03`, DEC-04/`GOV-04` y DEC-05/`GOV-05`; licencias DI-4 = `GOV-07` y SBOM-D1 = `GOV-06`. DEC-04 recoge DI-1/DI-2 y DEC-02 recoge DI-3; H-03/H-12 apuntan a DEC-04/DI-1/DI-2 y H-04 a D7/DEC-02 + DEC-03. AG-007/ADR-0006 y las decisiones DAT-01…DAT-08 están aceptados en el mismo registro del owner (2026-12-25).

### 7.2 Seguimiento mínimo

- **Lead (revisión inicial, 2026-12-24):** ya aplicó los parches de `§8.1` (con variaciones) y creó `asset-register.md`; queda elevar los de `§8.2` (congelados) al handoff.
- **Ola 2 (2026-12-25):** los automatismos de `§8.2.1`/`§8.2.2` (scripts, tests y jobs `DCO`/`Secret scanning`/`SBOM`) están implementados en la rama; entonces el ruleset de GitHub seguía pendiente del owner. AG-006 debe convertir la checklist de avisos y el SBOM en artefactos del **APK de producto**; el spike de empaquetado ya produjo APK de laboratorio y SBOM propio. Los deltas de §8.2.3/§8.2.4 están aplicados en la integración. La revisión legal (`DEC-04`) y la implementación de Fase 1 quedan pendientes. Ver §9.1. **Continuación (2026-12-25):** el ruleset `Proteger main` quedó **configurado** (PR + 4 checks; 0 aprobaciones obligatorias por maintainer único; la revisión independiente sigue siendo requisito de proceso; sin bypass; el owner puede modificarlo).
- **Integración de spikes (2026-12-25):** `dependency-inventory.md` §4A, `third-party-notices.md` §1A y `asset-register.md` §1.1 registran los spikes; ADR-0002 queda condicionada a TV real y **ADR-0007 está Aceptado (2026-12-25; no implementado)**. La cobertura ampliada del job `SBOM` (tests de `tools/sbom`, `validate_sbom.py --check`, `generate_apk_sbom.py --check`, `validate_apk_sbom.py --check`) fue añadida por el Lead en la integración y se ejecutó en verde en el PR #28 (run `51840478446`, commit `d7b8373`); no se atribuye a S5/S8.
- **Continuación de Fase 0 (2026-12-25):** ADR-0007 aceptado (CONT-01) y ruleset configurado (CONT-06), ambos sin implementar productos nuevos; **gate de Fase 0 no cerrado**: TV real D01–D03 pendiente (#29/AG-011), 18/20 a 1 h no demostrado, AG-010 (#7) abierto; plan de Fase 1 en [docs/plans/phase-1.md](../plans/phase-1.md) y runbook en [docs/plans/tv-real-validation.md](../plans/tv-real-validation.md), issues #30–#37 y #9/#11–#14 bloqueadas; #5/#6 pospuestas; siguen abiertas #2, #3, #7 y #29.
- **Owner:** revisión legal antes de release (LEG-02), acceso a TV real (#29/AG-011), cierre de AG-010 y aprobación de release; el ruleset ya está configurado, sin aprobación obligatoria en GitHub (0 aprobaciones; revisión independiente como requisito de proceso).
- **AG-006 (#4):** convertir la checklist de [third-party-notices.md §6.2](third-party-notices.md#62-antes-de-una-release-propuesta-no-existe-todavía-un-paquete-ni-un-release) en artefacto de empaquetado y verificar avisos/SBOM en el APK real de producto (Fase 1, #36). #4 se cierra como entregada en el alcance de Fase 0 (CONT-07).
- **Antes de cada alta de dependencia/asset:** repetir el procedimiento de [third-party-notices.md §6.1](third-party-notices.md#61-al-añadir-una-dependencia-asset-texto-o-código-de-terceros); actualizar registro, inventario y SBOM.
- **Al cambiar la política de referencia o de assets:** actualizar `docs/clean-room.md`/ADR y este documento; volver a ejecutar `check-docs.py`.

## 8. Anexo: parches propuestos

> **Estado a 2026-12-24:** los parches de [§8.1](#81-parches-para-los-ficheros-editables-permitidos) **ya fueron aplicados por el Lead** en esta rama, con variaciones de redacción (ver el diff del PR); se conservan como registro de la propuesta original sobre el commit base y **no deben volver a aplicarse**. Los parches de [§8.2](#82-parches-para-ficheros-congelados-propuesta-no-aplicar-sin-decisión-del-leadowner) (workflow, script, docs congelados) **no están aplicados** y siguen pendientes de decisión del Lead/owner. [`asset-register.md`](asset-register.md) se creó como semilla sin filas; ver [§8.4](#84-esquema-del-registro-de-assets-registro-oficial-y-gate-adoptados-sin-filas).
>
> **Actualización de integración (2026-12-25):** los deltas documentales de §8.2.3 y §8.2.4 **sí están aplicados** por el Lead en `docs/development.md`, `docs/agents/workflow.md` y `docs/clean-room.md` (verificado en el árbol); el resto de §8.2 (§8.2.1/§8.2.2) es histórico ya implementado en la rama. **Continuación (2026-12-25):** el ruleset `Proteger main` de §8.3 quedó **configurado** (PR + 4 checks; 0 aprobaciones obligatorias por maintainer único; la revisión independiente sigue siendo requisito de proceso; sin bypass; el owner puede modificarlo). El anexo se conserva como registro de la propuesta original.
>
> Los parches de `§8.1` preservaban las palabras clave `tivimate`/`paridad` que exige `scripts/check-docs.py` en las plantillas de política de referencia y no introducían frases obsoletas. Las líneas de contexto son del commit base `1c04776`; los parches congelados de §8.2 no se han ejecutado ni probado en CI, salvo los deltas documentales de §8.2.3/§8.2.4 que el Lead aplicó en la integración (el job `SBOM` ampliado se ejecutó en verde en el PR #28, run `51840478446`).

> **Actualización ola 2 (2026-12-25).** El anexo §8 se conserva como **registro histórico de las propuestas**: no es el código ni la configuración vigentes. La automatización de `§8.2.1`/`§8.2.2` ya está implementada en la rama con las variaciones que describen [`scripts/README.md`](../../scripts/README.md), los propios scripts y [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml); `§8.2.3`/`§8.2.4` (documentos congelados) se aplicaron en la integración (ver abajo y §9.1). El ruleset de GitHub (§8.3) quedó **configurado** en la continuación (2026-12-25): pull request + checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; 0 aprobaciones obligatorias por maintainer único (la revisión independiente sigue siendo requisito de proceso); sin bypass; el owner puede modificarlo. [`asset-register.md`](asset-register.md) y [`third-party-notices.md`](third-party-notices.md) quedan adoptados como registros oficiales y gate de release (`DEC-02`/`GOV-02`, `DEC-03`/`GOV-03`); el registro de assets sigue sin filas de producto (auditoría de recursos de spikes en §1.1 de `asset-register.md`). En la integración el Lead amplió el job `SBOM` para cubrir también los tests de `tools/sbom` (70) y el SBOM del APK del spike (`generate_apk_sbom.py --check` + `validate_apk_sbom.py --check`), además de `validate_sbom.py --check`; esa ampliación se ejecutó en verde en el PR #28 (run `51840478446`, commit `d7b8373`).

### 8.1 Parches para los ficheros editables permitidos

#### 8.1.1 `.github/PULL_REQUEST_TEMPLATE.md`

```diff
@@
-<!-- Qué cambia y por qué. Enlaza la issue con "Closes #N". -->
+<!-- Qué cambia y por qué. Enlaza la issue con "Closes #N" si la cierra o "Refs #N" si es parcial o relacionada. -->
@@
-<!-- Si la tarea no toca producto, UX, visual, datos ni comportamiento, escribe "No aplica". Método: docs/tivimate-reference.md. -->
+<!-- Si la tarea no toca producto, UX, visual, datos ni comportamiento, escribe "No aplica"; si has consultado TiviMate igualmente, indícalo. Método: docs/tivimate-reference.md. -->
@@
-- **Referencia consultada (pantalla/flujo/regla y fuente):**
+- **Referencia consultada (pantalla/flujo/regla, fuente y versión si aplica):**
@@
 - **Write scope:**
-- **`Assisted-by` (si aplica):**
+- **Revisor independiente (si ya está asignado):**
+- **`Assisted-by` (si aplica; no sustituye al DCO):**
@@
 - [ ] Spike o PoC
 - [ ] CI, build o dependencias
+- [ ] Licencias, procedencia, avisos o SBOM
@@
 - [ ] He contrastado con TiviMate la pantalla, el flujo o la regla tocada (o indicado «no aplica» y por qué).

+## Licencias, procedencia y avisos
+
+<!-- Si no añades dependencias, assets, textos ni código de terceros, escribe "No aplica". -->
+
+- **Dependencias y assets de terceros (fuente, versión, licencia, atribución, hash):**
+- **Actualización de inventario, SBOM o avisos de terceros (`docs/compliance/`):**
+
 ## Checklist
@@
 - [ ] No incluyo listas reales, credenciales, URLs con tokens, backups ni datos personales.
-- [ ] Los commits están firmados con DCO (`git commit -s`).
+- [ ] Si añado dependencias, assets, textos o código de terceros, declaro su fuente, versión, licencia compatible con GPL-3.0-or-later, atribución y hash, y actualizo `docs/compliance/third-party-notices.md`, el inventario y el SBOM. Si no aplica, lo he indicado arriba.
+- [ ] Todos los commits están firmados con DCO (`Signed-off-by`, `git commit -s`).
 - [ ] La revisión independiente está solicitada; no me autoapruebo.
```

#### 8.1.2 `.github/ISSUE_TEMPLATE/agent_task.yml`

```diff
@@
   - type: input
     id: dependencias
     attributes:
       label: Dependencias y recursos
       description: Tareas/ADR previas, dispositivo real, emulador, credenciales propias, etc.
       placeholder: "Ninguna / AG-001 / TV real ADT-3..."

+  - type: textarea
+    id: licencias_procedencia
+    attributes:
+      label: Licencias, procedencia y avisos
+      description: "¿La tarea añade dependencias, assets, textos o código de terceros? Indica fuente, versión, licencia, atribución y hash, y si hay que actualizar avisos, inventario o SBOM. La referencia TiviMate se consulta, no se incorpora. Si no aplica, escribe «No aplica»."
+    validations:
+      required: true
+
   - type: textarea
     id: aceptacion
@@
   - type: textarea
     id: riesgos
     attributes:
       label: Riesgos, clean-room y notas
-      description: ¿Hay alguna duda de procedencia, licencia, dato personal o limitación de dispositivo?
+      description: "¿Hay algún riesgo, dato personal o limitación de dispositivo? Las dudas sensibles de procedencia van por el canal privado [PROCEDENCIA], no en un issue público."
     validations:
       required: true
@@
         - label: El write scope no se solapa con otra tarea activa (o lo he indicado arriba).
           required: true
+        - label: He identificado si la tarea añade dependencias, assets o material de terceros y si hay que actualizar licencias, avisos o SBOM (o he indicado que no aplica).
+          required: true
```

#### 8.1.3 `docs/agents/task-template.md`

```diff
@@
 ## Verificación
 - [ ] `./scripts/check.sh`
 - [ ] `python3 scripts/check-docs.py`
 - [ ] Prueba en dispositivo/emulador (modelo, Android, ABI, resultado)
 - [ ] Evidencia/mediciones adjuntas
+- [ ] Si añade dependencias o assets de terceros: licencias, avisos e inventario/SBOM actualizados

 ## Clean-room, datos y seguridad
-- Material de origen permitido: estándares, docs públicas, repo, librerías con licencia y la referencia TiviMate (app, APK mod, decompilados, capturas).
+- Material de origen permitido: estándares, docs públicas, repo, librerías con licencia compatible y la referencia TiviMate (app, APK mod, decompilados, capturas).
 - Referencia TiviMate consultada y paridad esperada: ...
 - ¿Hay algún riesgo de procedencia, datos personales o secretos? No / explicar.
 - ¿Se usan fixtures sintéticos? Sí / explicar.

+## Licencias, procedencia y avisos
+- ¿Se añaden dependencias, assets, textos o código de terceros? No / sí: fuente, versión, licencia, atribución y hash.
+- ¿Se actualizan `docs/compliance/third-party-notices.md`, `docs/compliance/dependency-inventory.md` o el SBOM? No / sí: ...
+- ¿Se consulta TiviMate aunque la tarea no sea de producto? No / sí: pantalla, flujo o regla y fuente.
+- ¿Hay que revisar licencias o avisos antes de release? No / sí: ...
+
 ## Riesgos y preguntas abiertas
@@
 ## Handoff esperado
-Qué debe quedar en la rama/PR, en docs/ADR y en docs/agents/status.md.
+Qué debe quedar en la rama/PR, en docs/ADR, en docs/compliance/ si aplica y en docs/agents/status.md.
```

#### 8.1.4 `docs/agents/handoff-template.md`

```diff
@@
 - Pruebas en dispositivo: modelo, Android, ABI, duración, resultado
 - Mediciones / capturas sintéticas / logs saneados: ruta o enlace
+- DCO: todos los commits de la rama llevan `Signed-off-by` (sí/no); `Assisted-by:` si aplica

 ### Referencia TiviMate y paridad
 - Referencia consultada (pantalla/flujo y fuente): ...
 - Paridad reproducida y desviaciones intencionadas: ...
 - Evidencia de comparación / QA visual: ...

+### Licencias, procedencia y avisos
+- Dependencias, assets o material de terceros incorporados (fuente, versión, licencia, atribución, hash): ...
+- `docs/compliance/third-party-notices.md`, inventario o SBOM actualizados: ...
+- Revisión legal o decisión del owner pendiente: ...
+
 ### No verificado / limitaciones
@@
-- Si la tarea no toca producto, UX, visual, datos ni comportamiento, indica «no aplica» en referencia y paridad.
+- Si la tarea no toca producto, UX, visual, datos ni comportamiento, indica «No aplica» en referencia y paridad; si consultaste TiviMate igualmente, deja constancia de qué y para qué.
```

#### 8.1.5 `CONTRIBUTING.md`

```diff
@@
 1. Lee [`AGENTS.md`](AGENTS.md), [docs/product-brief.md](docs/product-brief.md), [docs/roadmap.md](docs/roadmap.md) y [docs/architecture.md](docs/architecture.md) para entender el alcance y los límites. Si implementas producto o UI, lee también [docs/tivimate-reference.md](docs/tivimate-reference.md) y [docs/visual-spec.md](docs/visual-spec.md).
 2. Busca una issue existente o abre una nueva con la plantilla adecuada. Para funcionalidades y spikes, **acuerda el enfoque antes de escribir código**.
 3. Para cambios pequeños (typos, enlaces, un test que falta) puedes abrir directamente un PR.

+El estado de licencias, procedencia y cadena de suministro se documenta en [docs/compliance/README.md](docs/compliance/README.md): inventario de dependencias, SBOM inicial, avisos de terceros y revisión de gobernanza.
+
 Las etiquetas `status/good-first-issue` y `status/help-wanted` señalan tareas adecuadas para empezar.
@@
-6. Abre el PR con la plantilla y enlaza la issue (`Closes #N`).
+6. Abre el PR con la plantilla y enlaza la issue (`Closes #N` si la cierra o `Refs #N` si es parcial o relacionada).
@@
 ### DCO y licencia

 - Todos los commits deben incluir `Signed-off-by: Nombre <correo>`; `git commit -s` lo añade.
-- El `Signed-off-by` debe usar la identidad autorizada por el owner. Un agente no inventa una identidad humana ni firma como modelo; si no hay identidad configurada, deja los cambios sin commit y avisa. Puedes añadir `Assisted-by:` para transparencia.
+- El `Signed-off-by` debe usar la identidad autorizada por el owner. Un agente no inventa una identidad humana ni firma como modelo; si no hay identidad configurada, deja los cambios sin commit y avisa. Si usas `Assisted-by:` para transparencia, escríbelo como `Assisted-by: <Agente/Modelo>` (en el commit o en el campo del PR); es opcional y no sustituye al `Signed-off-by`.
 - Con esa firma certificas el [Developer Certificate of Origin 1.1](DCO): tienes derecho a aportar el trabajo bajo la licencia del proyecto.
 - No hay CLA. Las contribuciones se licencian bajo **GPL-3.0-or-later**, la misma que el resto del repositorio.
-- Material de terceros que se incorpore: solo con licencia compatible, aviso de atribución y aprobación previa de los maintainers. La referencia TiviMate se consulta, no se incorpora.
+- Antes del merge se comprueba que **todos** los commits del PR llevan un `Signed-off-by` válido. Si se hace squash o rebase, el commit resultante debe conservar el `Signed-off-by` del autor; si el merge crea un commit nuevo, quien lo hace puede añadir el suyo. No se integra ningún commit sin firma DCO.
+- Material de terceros que se incorpore: solo con licencia compatible con GPL-3.0-or-later, aviso de atribución y aprobación previa de los maintainers. Registra en el PR fuente, versión, licencia, atribución y hash, y actualiza [avisos de terceros](docs/compliance/third-party-notices.md), [inventario de dependencias](docs/compliance/dependency-inventory.md) y [SBOM](docs/compliance/sbom/README.md) cuando corresponda. La referencia TiviMate se consulta, no se incorpora.
+- Assets nuevos (iconos, fuentes, ilustraciones): propios o de las librerías abiertas aprobadas en [ADR-0004](docs/adr/0004-visual-parity-and-open-assets.md); registra origen, versión, licencia, atribución y hash en el PR antes de incorporarlos. No se usan recursos del APK de TiviMate ni de otro cliente.
@@
-- declarar en el PR qué agente/rol ha trabajado y qué no se ha podido verificar (`Assisted-by:` en el commit o en el PR).
+- declarar en el PR qué agente/rol ha trabajado, qué no se ha podido verificar (`Assisted-by:` en el commit o en el PR) y, si aplica, licencias, procedencia y avisos de terceros;
```

#### 8.1.6 `README.md`

```diff
@@
 ├── docs/
 │   ├── adr/                Decisiones de arquitectura
 │   ├── agents/             Manual de operación con agentes
+│   ├── compliance/         Licencias, SBOM, avisos y riesgos de privacidad
 │   ├── architecture.md     Límites, puertos, datos y reproducción
@@
 - El código de este repositorio se distribuye bajo **GNU GPL v3.0 o posterior** (`GPL-3.0-or-later`); consulta [LICENSE](LICENSE). Las contribuciones se aceptan bajo la misma licencia y con DCO.
+- El estado de licencias de terceros, procedencia y cadena de suministro está en [docs/compliance/README.md](docs/compliance/README.md): inventario de dependencias, SBOM inicial, avisos de terceros y revisión de gobernanza. Hoy no hay dependencias externas ni assets de terceros incorporados; cualquier incorporación debe registrar licencia y atribución y actualizar avisos y SBOM.
- **TiviRust es un nombre de trabajo** y puede cambiar antes de una release pública. El proyecto no está afiliado ni patrocinado por Armobsoft FZE. «TiviMate» se menciona únicamente de forma descriptiva; no se incorporan como assets su logo, icono, paquete ni recursos.
```

#### 8.1.7 Delta menor aplicado (2026-12-24)

Aplicado por el Lead; se conserva como registro de la propuesta original:

- `agent_task.yml` (campo `riesgos`, línea 101 actual): la descripción ya es `¿Hay algún riesgo, dato personal o limitación de dispositivo? Las dudas sensibles de procedencia van por el canal privado [PROCEDENCIA], no en un issue público.` (el campo `licencias_procedencia` ya cubre licencias).

### 8.2 Parches para ficheros congelados (propuesta; no aplicar sin decisión del Lead/owner)

#### 8.2.1 Workflow de CI con job DCO y script nuevo

**Estado ola 2 (2026-12-25):** implementado en la rama; este bloque es la propuesta histórica. La versión vigente del job `dco` (check `DCO`), junto con `secrets` (`Secret scanning`), `sbom` (`SBOM`) y el job `rust` (`Calidad y documentación`), está en [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml); el job `dco` se ejecuta en PR, push y `workflow_dispatch`, con checkout `fetch-depth: 0` y resolución de rango según [`scripts/README.md`](../../scripts/README.md), y `secrets` ejecuta los tests de `scripts/tests/` y `check-secrets.py`. El script vigente es [`scripts/check-dco.py`](../../scripts/check-dco.py), con CLI `--base`/`--head`/`--include-merges`/`--verbose` y tests en [`scripts/tests/`](../../scripts/tests/); el detalle de uso y límites está en [`scripts/README.md`](../../scripts/README.md). El job propio sustituye a la alternativa de la DCO GitHub App; **Continuación (2026-12-25, CONT-06):** el ruleset `Proteger main` quedó configurado y exige PR + los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning` (0 aprobaciones obligatorias por maintainer único; la revisión independiente sigue siendo requisito de proceso; sin bypass; el owner puede modificarlo).

Añadir el job antes del actual `rust`; el `on:` y los permisos ya existentes (`contents: read`) son suficientes. El job solo se ejecuta en PRs; en `push` a `main` no se repite (el commit ya pasó el check en su PR) y en `workflow_dispatch` se omite.

```diff
@@
 jobs:
+  dco:
+    name: DCO
+    if: github.event_name == 'pull_request'
+    runs-on: ubuntu-latest
+    timeout-minutes: 5
+    steps:
+      - name: Checkout
+        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
+        with:
+          persist-credentials: false
+          fetch-depth: 0
+
+      - name: Comprobar Signed-off-by
+        env:
+          BASE_SHA: ${{ github.event.pull_request.base.sha }}
+          HEAD_SHA: ${{ github.event.pull_request.head.sha }}
+        run: python3 scripts/check-dco.py "$BASE_SHA" "$HEAD_SHA"
+
   rust:
```

Notas: `fetch-depth: 0` es necesario para tener el historial del rango; el checkout del PR ya está fijado por SHA. No se usa `pull_request_target` ni permisos de escritura. Para que el check bloquee el merge, el owner debe marcarlo como requerido en el ruleset ([§8.3](#83-configuración-de-github-propuesta-para-el-owner)).

#### 8.2.2 `scripts/check-dco.py` (fichero nuevo)

Script Python 3 estándar (sin dependencias). Comprueba todos los commits **sin merge** del rango `base..head`; un merge commit no es una aportación nueva. Si se prefiere otra política (p. ej. exigir también merge commits), se ajusta la opción `--no-merges` y se documenta. No modifica el repositorio.

```python
#!/usr/bin/env python3
"""Comprueba el trailer `Signed-off-by` (DCO 1.1) en los commits de un rango.

Uso:
    python3 scripts/check-dco.py <base> <head>

Revisa los commits sin merge del rango `base..head`. Cada uno debe incluir una
línea `Signed-off-by: Nombre <correo>`; es la firma que git añade con
`git commit -s`. Los merge commits se excluyen: no son aportaciones nuevas.
No modifica el repositorio ni instala dependencias.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIGNOFF = re.compile(
    r"^Signed-off-by: [^<>\n]+ <[^<>\s]+@[^<>\s]+>\r?$",
    re.MULTILINE,
)


def git_log(base: str, head: str) -> str:
    result = subprocess.run(
        [
            "git",
            "-C",
            str(ROOT),
            "log",
            "--no-merges",
            "--format=%H%x00%B%x00",
            f"{base}..{head}",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def main() -> int:
    if len(sys.argv) != 3:
        print("Uso: python3 scripts/check-dco.py <base> <head>", file=sys.stderr)
        return 2

    base, head = sys.argv[1], sys.argv[2]
    try:
        output = git_log(base, head)
    except subprocess.CalledProcessError as exc:
        print(f"No se pudo leer el rango {base}..{head}: {exc.stderr.strip()}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"No se pudo ejecutar git: {exc}", file=sys.stderr)
        return 2

    entries = output.split("\0")
    commits = 0
    failures: list[str] = []

    for index in range(0, len(entries) - 1, 2):
        sha = entries[index].strip()
        body = entries[index + 1]
        if not sha:
            continue
        commits += 1
        if not SIGNOFF.search(body):
            failures.append(sha[:12])

    if failures:
        print("Commits sin `Signed-off-by` válido (DCO 1.1):", file=sys.stderr)
        for sha in failures:
            print(f"  - {sha}", file=sys.stderr)
        print("Añade la firma con `git commit -s` (o reescribe la rama) y vuelve a subir.", file=sys.stderr)
        return 1

    print(f"OK: {commits} commits sin merge con `Signed-off-by` válido en {base}..{head}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Alternativa sin script: instalar la **DCO GitHub App** y marcar su check como requerido. No se ha instalado ni se propone como opción única; es una decisión de administración del repo (owner). Si se elige la App, no hace falta el job anterior, pero sí dejar documentada la política de squash/rebase.

#### 8.2.3 `docs/development.md` y `docs/agents/workflow.md`

**Estado ola 2 (2026-12-25):** `DEC-05`/`GOV-05` acepta la política (historia lineal; DCO verificado antes del merge y conservado en squash/rebase). En la integración de la ola 2 el Lead actualizó `docs/development.md` (lista de CI con los jobs `DCO`/`Secret scanning`/`SBOM`, política de DCO/merge, límites y nota de que el ruleset es acción del owner) y lo enlazó con `scripts/README.md`; **en la integración (2026-12-25) aplicó también** el delta de `docs/agents/workflow.md` (`Assisted-by: <Agente/Modelo>`, comprobación de `Signed-off-by` antes del merge y conservación en squash/rebase, verificado en el árbol). El bloque siguiente conserva la propuesta original como registro.

`docs/development.md` (merge y DCO):

```diff
@@
-8. **Revisión y merge.** Se busca una **revisión independiente** (otro agente o el owner; nunca el propio autor). Se prefiere squash o rebase con historia lineal. El merge corresponde al owner o al Lead designado, solo con CI verde y revisión independiente; no se hace merge de PRs con CI rojo.
+8. **Revisión y merge.** Se busca una **revisión independiente** (otro agente o el owner; nunca el propio autor). Se prefiere squash o rebase con historia lineal. Antes del merge se comprueba que todos los commits del PR llevan `Signed-off-by`; si se hace squash o rebase, el commit resultante debe conservar ese trailer (quien haga el merge añade además el suyo si crea un commit nuevo). El merge corresponde al owner o al Lead designado, solo con CI verde y revisión independiente; no se hace merge de PRs con CI rojo.
```

`docs/development.md` (lista de CI, tras el punto 6):

```diff
@@
 5. tests (incluidos doctests);
 6. `cargo doc` con `RUSTDOCFLAGS="-D warnings"`.
+7. comprobación de DCO en PRs: `python3 scripts/check-dco.py <base> <head>` (job `DCO`).
```

`docs/agents/workflow.md` (formato de `Assisted-by` y verificación en merge):

```diff
@@
-  - Añade `Assisted-by: <agente/modelo>` en el commit o en el PR cuando el trabajo lo haya hecho un agente, para trazabilidad.
-- Un PR puede tener varios commits, pero una sola intención. Rebase/squash según lo indique el Lead; no reescribas commits ya revisados sin avisar.
+  - Añade `Assisted-by: <Agente/Modelo>` en el commit o en el PR cuando el trabajo lo haya hecho un agente, para trazabilidad. Es opcional y no sustituye al `Signed-off-by`.
+- Un PR puede tener varios commits, pero una sola intención. Rebase/squash según lo indique el Lead; no reescribas commits ya revisados sin avisar. Antes del merge, el revisor o el Lead comprueba que todos los commits del PR llevan `Signed-off-by`; si el merge es squash o rebase, el commit resultante debe conservar el trailer y, si se crea un commit nuevo, quien lo hace añade también su firma.
```

#### 8.2.4 `docs/clean-room.md`

**Estado ola 2 (2026-12-25):** el contenido de `docs/clean-room.md` no se modificó en la tarea documental de S5; **en la integración (2026-12-25) el Lead aplicó el delta** y `docs/clean-room.md` (línea 66 verificada) enlaza ya [`third-party-notices.md`](third-party-notices.md), [`asset-register.md`](asset-register.md), [`dependency-inventory.md`](dependency-inventory.md), el SBOM, ADR-0004 y `DEC-03`/`GOV-03`. El bloque siguiente conserva la propuesta original como registro.

Añadir, tras la línea 65 (material de terceros en «Issues, PRs y diseño»):

```diff
@@
 - Cualquier material de terceros que se incorpore debe traer su licencia y aviso de atribución; si no es compatible con GPL-3.0-or-later, no se incorpora. La referencia TiviMate se consulta, no se incorpora.
+- El registro de avisos y obligaciones de terceros está en [docs/compliance/third-party-notices.md](compliance/third-party-notices.md). Antes de incorporar un asset o una dependencia, registra origen, versión, licencia, atribución y hash en el PR y actualiza el inventario y el SBOM; la lista aprobada de assets es la de [ADR-0004](adr/0004-visual-parity-and-open-assets.md).
```

#### 8.2.5 Sin cambios propuestos

- `DCO`: texto 1.1 correcto; no tocar.
- `AGENTS.md`: las reglas de licencias, DCO, clean-room y autonomía ya están alineadas; no se propone cambio. Cualquier edición requiere aprobación del owner.
- `LICENSE`, `CODEOWNERS`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, ADRs: sin cambios; se respetan como congelados.
- `scripts/check-docs.py`: no se propone cambio; ya valida ficheros obligatorios, enlaces, rutas locales, palabras clave de referencia y frases obsoletas. Un check de DCO corresponde a `scripts/check-dco.py` + CI, no a `check-docs.py`.
- `docs/agents/status.md`: lo actualiza el Lead en el handoff del PR; no se propone parche desde esta auditoría.

### 8.3 Configuración de GitHub propuesta para el owner

No es un fichero del repositorio. Foto observada el 2026-12-24 (puede cambiar). **Actualización ola 2 (2026-12-25):** en esa foto el ruleset no exigía PR ni checks; lo que sigue es la foto histórica y la recomendación para el owner. **Continuación (2026-12-25, CONT-06):** el ruleset activo **`Proteger main` quedó configurado** y exige **pull request** más los checks **`Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`**; mantiene `deletion`, `non_fast_forward` y `required_linear_history`; se mantiene `required_approving_review_count: 0` porque hay un único maintainer y GitHub no permite autoaprobar (**la revisión independiente sigue siendo requisito de proceso** y se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos); sin actores de bypass; el owner puede modificarlo. Esta configuración no implica revisión legal ni release. La recomendación de la ola 2 (que pedía al menos una aprobación y marcar los checks) se conserva como registro histórico: los cuatro checks ya están exigidos; la aprobación obligatoria no se aplica aún por la razón indicada.

- ruleset activo `Proteger main` sobre `refs/heads/main` con `deletion`, `non_fast_forward` y `required_linear_history`;
- la API de branch protection clásica devuelve «Branch not protected»;
- el PR #16 solo muestra el check «Calidad y documentación»;
- no se observa un check de DCO en ese PR.

Recomendación (decisión del owner, DEC-01):

1. Exigir **pull request** antes de mergear y al menos **una aprobación**; no permitir autoaprobación.
2. Marcar como **checks requeridos** `DCO`, `Secret scanning`, `SBOM` y `Calidad y documentación` (si se aplican los jobs de la ola 2; ver [`scripts/README.md`](../../scripts/README.md)); con ello un PR sin CI verde, sin DCO, sin secret scanning o con el SBOM desactualizado no se puede mergear.
3. Mantener `required_linear_history` y `non_fast_forward`; si se activa, documentar que squash/rebase debe conservar `Signed-off-by` ([§8.2.3](#823-docsdevelopmentmd-y-docsagentsworkflowmd)).
4. Opcional: exigir conversaciones resueltas y/o firmas criptográficas (distintas del DCO; ver DCO-04).
5. Alternativa: instalar la DCO GitHub App y hacer requerido su check (en lugar del job propio). Requiere permisos de administración del repo.

### 8.4 Esquema del registro de assets (registro oficial y gate adoptados; sin filas)

El esquema propuesto se materializó en [`asset-register.md`](asset-register.md), creado por el Lead como **semilla sin filas**. El fichero es la referencia vigente: deja constancia de que no hay assets todavía, describe los campos, las reglas y el procedimiento. **Actualización ola 2 (2026-12-25):** el registro y su gate quedan **adoptados como oficiales** por `DEC-02`/`GOV-02` y `DEC-03`/`GOV-03`; sigue **sin filas de producto** y no hay ningún asset de terceros incorporado. **Integración (2026-12-25):** `asset-register.md` §1.1 audita los recursos de los spikes (XML/Canvas propios, `gradle-wrapper.jar` build-only, `LICENSE-APACHE` de NSH, fixtures sintéticos); ninguno abre fila de asset. La tabla siguiente resume los campos. Una fila por archivo o conjunto coherente; las referencias de TiviMate no entran en el registro porque no se incorporan.

| Campo | Contenido |
|---|---|
| `id` | Identificador corto estable (`ASSET-001`, …) |
| `ruta` | Ruta versionada del asset o del paquete de assets |
| `origen` | Proyecto/fuente oficial y URL; para assets propios, autor/equipo y método |
| `version` | Versión, tag o commit exacto de la fuente |
| `licencia` | SPDX y versión (p. ej. `MIT`, `OFL-1.1`, `Apache-2.0`) |
| `copyright` / `atribucion` | Texto de copyright y atribución exigido, tal como debe aparecer |
| `hash` | SHA-256 del archivo o del paquete de origen |
| `licencia_ruta` | Dónde se guarda el texto de licencia/aviso en el repo o en la release |
| `aprobacion` | PR/issue, revisor independiente y, si aplica, aprobación del owner |
| `fecha_alta` | Fecha de incorporación (`YYYY-MM-DD`) |

Reglas mínimas (recogidas en la semilla):

- Ningún asset se incorpora sin fila en el registro y sin declaración en el PR.
- Un asset fuera de la lista aprobada de ADR-0004 o con una licencia nueva requiere decisión del owner y actualización de ADR/registro antes de incorporarlo.
- El hash y el copyright se verifican contra la versión exacta que se distribuye; si se modifica (subset, rename, conversión), se registra el cambio y se respetan nombres reservados OFL/avisos Apache.
- El registro se revisa junto con el SBOM y los avisos antes de cada release. El registro está adoptado como oficial y gate de release (`DEC-02`/`GOV-02`, `DEC-03`/`GOV-03`) pero **sigue sin filas de producto**: no hay ningún asset de terceros incorporado ni aprobación de alta que registrar; los recursos de los spikes se auditan sin fila en `asset-register.md` §1.1.

## 9. Verificación, límites y documentos relacionados

### 9.1 Comprobaciones realizadas

- **Lectura de fuentes** listadas en §1.4; búsqueda de menciones a DCO, licencias, procedencia, SBOM y avisos en docs, plantillas y automatización.
- **Historial:** 6 commits en `HEAD` (6/6 con `Signed-off-by`, 5/6 con `Assisted-by`); se revisó el asunto y los trailers sin publicar identidades concretas.
- **Árbol versionado (commit base):** 64 ficheros; ningún asset binario (imágenes, fuentes, APK, recursos) y ningún material de referencia versionado; `local/` ignorado en `.gitignore`.
- **Dependencias:** `Cargo.toml`/`Cargo.lock` con solo los dos crates propios; sin dependencias externas.
- **GitHub (foto 2026-12-24):** ruleset `Proteger main`, branch protection y checks del PR #16 mediante la API/CLI; el detalle se cita en [§3](#3-dco). Es una foto puntual y no verificable offline.
- **DCO canónico:** texto del repositorio comparado con <https://developercertificate.org/>.
- **Regex DCO propuesta (prueba ad hoc, sin guardar el script ni ejecutar CI):** sobre el historial actual, 6/6 commits sin merge pasan; un cuerpo sintético sin trailer no pasa.
- **Licencias de assets aprobados:** fuentes oficiales enlazadas en [third-party-notices.md](third-party-notices.md) (MIT de Phosphor, Apache-2.0 de Material Design Icons, OFL-1.1 de Roboto y Noto Sans).
- **`python3 scripts/check-docs.py`:** ejecutado al cierre (2026-12-24), con los documentos hermanos ya presentes: `OK: 41 ficheros Markdown, 696 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.` El recuento puede variar con los últimos ajustes de enlaces; el resultado es verde. No se ha ejecutado `./scripts/check.sh` en esta auditoría: no se ha tocado código Rust.
- **Aplicado por el Lead (revisión inicial, 2026-12-24):** correcciones en los seis ficheros editables y creación de `asset-register.md`. **No ejecutado entonces:** los parches congelados (job `DCO`, `check-dco.py`, docs congelados), el CI ni la configuración de branch protection. No se ha hecho commit ni push.

**Actualización ola 2 (2026-12-25).** Comprobaciones ejecutadas en el worktree `docs/wave2-data-governance` por la tarea de documentación de cumplimiento (en esa tarea, antes de abrir el PR, no se ejecutó el workflow en GitHub ni se consultó la configuración real del ruleset):

- `python3 scripts/check-dco.py --head HEAD` → `OK: 22 commits sin merge con Signed-off-by válido en todo el historial alcanzable desde HEAD (4 merge commit(s) excluido(s)).` (exit 0). `python3 scripts/check-dco.py --base c5d48f2 --head HEAD` → `OK: 0 commits sin merge en c5d48f2..HEAD (rango vacío).` (exit 0): los cambios de la ola están sin commit; el DCO de los commits del PR lo comprobará el job `dco` tras el commit.
- `python3 -m unittest discover -s scripts/tests -p 'test_*.py'` → `Ran 42 tests ... OK` (exit 0). Los tests usan repositorios Git y ficheros temporales con tokens sintéticos construidos en runtime, sin red; cubren DCO correcto/incorrecto, rango vacío, merge commits, redacción, allowlist, exclusiones y el repositorio actual.
- `python3 scripts/check-secrets.py` → `OK: 180 ficheros escaneados, sin secretos aparentes.` (exit 0). El escaneo es básico (patrones) y no sustituye la revisión humana.
- `python3 scripts/check-docs.py` → `OK: 55 ficheros Markdown, 971 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.` (exit 0; recuento a 2026-12-25, puede variar con la integración). Incluye los enlaces de esta actualización y no señala rutas locales absolutas ni frases obsoletas.
- SBOM: `python3 tools/sbom/validate_sbom.py --check` → OK, byte a byte igual al generador (`sha256 c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6`, 2.916 bytes, 2 componentes, 1 arista); `python3 tools/sbom/generate_sbom.py --check` → OK. En S5 el job `sbom` ejecutaba solo `validate_sbom.py --check`, que ya comprueba frescura; en la integración el Lead lo amplió (ver más abajo). `Cargo.lock`: 2 `[[package]]`, 0 `source =`/`checksum =`; `git diff -- Cargo.toml Cargo.lock` vacío.
- Workflow leído: `.github/workflows/ci.yml` define los jobs `rust` (`Calidad y documentación`), `dco` (`DCO`), `secrets` (`Secret scanning`) y `sbom` (`SBOM`), con `permissions: contents: read`, checkout fijado por SHA y sin acciones externas nuevas. En esa tarea, antes del PR, no se había ejecutado en CI de GitHub; la primera ejecución real consta en la nota de cierre.
- El spike de escritorio de la ola 2 se documenta en el [anexo de evidencia](../spikes/persistence.md) y en las notas locales de la tarea de spike (fuera de git); sus resultados no fueron producidos ni verificados por esta tarea documental y no son prueba Android/TV/Keystore.
- **Documentos congelados de §8.2.3/§8.2.4 — aplicados en la integración (2026-12-25):** el Lead actualizó `docs/development.md` (CI con los jobs `DCO`/`Secret scanning`/`SBOM`, política de DCO/merge, límites y nota de que el ruleset es acción del owner; enlace a `scripts/README.md`), `docs/agents/workflow.md` (formato `Assisted-by: <Agente/Modelo>`, comprobación de `Signed-off-by` antes del merge y conservación en squash/rebase) y `docs/clean-room.md` (enlaces a `third-party-notices.md`, `asset-register.md`, inventario/SBOM, ADR-0004 y `DEC-03`/`GOV-03`). Verificado en el árbol el 2026-12-25. `DEC-05`/`GOV-05` deja aceptada la política de merge/DCO; el ruleset que exige el check `DCO` sigue siendo acción del owner.
- **No verificado en esa tarea (histórico):** ruleset/branch protection configurado —**superado: configurado el 2026-12-25** (continuación)—; ejecución del workflow en push a `main`, `workflow_dispatch` y PR desde fork (la primera ejecución en PR desde la misma rama consta en la nota de cierre); build/APK de producto; SBOM del APK de producto (AG-006; el del spike de packaging existe con perfil aparte); validación con el esquema oficial CycloneDX; revisión legal profesional; revisión independiente del PR; OpenJDK 21 instalado; TV real/dispositivo (los spikes tienen evidencia de emulador/escritorio, no TV real).
- **Verificación de integración (Lead, 2026-12-25):** `./scripts/check.sh` → OK; `python3 scripts/check-docs.py` → `OK: 56 ficheros Markdown, 995 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.`; `python3 -m unittest discover -s scripts/tests -p 'test_*.py'` → 43 tests OK; `python3 scripts/check-secrets.py` → 187 ficheros, sin secretos aparentes; `python3 tools/sbom/validate_sbom.py --check` → OK; `python3 scripts/check-dco.py --base c5d48f2 --head HEAD` → OK; `git diff --check` → OK. En `spikes/persistence/`: `cargo test` → 47 tests OK y el benchmark release → `benchmark completed successfully` (resultados en el [anexo §9](../spikes/persistence.md)). La revisión adversarial interna está en el PR; no sustituye la revisión independiente ni la legal.
- **Cierre del PR (2026-12-25):** la primera ejecución real del workflow en GitHub Actions (PR #24, run `51762577936`) pasó los cuatro jobs `Calidad y documentación`, `DCO` (rango `c5d48f2..47bab51`), `Secret scanning` y `SBOM`. El ruleset/branch protection no se configuró entonces; **quedó configurado el 2026-12-25 en la continuación** (ver más abajo).
- **Cobertura ampliada del job `SBOM` en la integración (2026-12-25):** el Lead amplió `.github/workflows/ci.yml` para que el job `sbom` ejecute `python3 -m unittest discover -s tools/sbom -p 'test_*.py' -v` (70 tests), `validate_sbom.py --check`, `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check`; actualizó también `scripts/README.md`, `docs/development.md`, `docs/agents/workflow.md` y `scripts/tests/test_ci_workflow.py`. Esta ampliación pertenece a la integración (no a S5/S8) y **se ejecutó en verde en el PR #28 (run `51840478446`, commit `d7b8373`)**: los cuatro jobs (`Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`) pasaron. La ejecución anterior del PR #24 solo cubría `validate_sbom.py --check` en el job `sbom`. El ruleset seguía sin configurar entonces; quedó configurado el 2026-12-25.
- **Reconciliación de compliance en la integración (2026-12-25, ejecutado en local):** `python3 scripts/check-docs.py` → `OK: 71 ficheros Markdown, 1641 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.` (exit 0); `python3 tools/sbom/validate_sbom.py --check` → OK (`c680c11a…0ae6`, 2.916 B, 2 componentes, 1 arista); `python3 tools/sbom/generate_apk_sbom.py --check` y `validate_apk_sbom.py --check` → OK (`45e964fa…22c4`, 28.805 B, 12 componentes, 13 herramientas, 14 aristas; perfil aparte); `python3 -m unittest discover -s tools/sbom -p 'test_*.py'` → 70 tests OK; `python3 -m unittest discover -s scripts/tests -p 'test_*.py'` → 43 tests OK; `git diff --check` → OK; `git diff -- Cargo.toml Cargo.lock` vacío; `Cargo.lock` raíz con 2 `[[package]]` y 0 `source =`/`checksum =`. Para `spikes/persistence` se ejecutó `cargo metadata --locked --offline` (76 paquetes; resumen en `dependency-inventory.md` §4A.2). No se ejecutaron builds ni tests/emuladores de los spikes ni revisión legal en la reconciliación de compliance; la ejecución posterior del workflow en GitHub (PR #28: runs `51840478446` sobre `d7b8373` y `51840712086` sobre `76df1c8`, 4/4 jobs en verde) consta arriba. El detalle está en [`README.md`](README.md) §10.
- **Continuación de Fase 0 (2026-12-25, verificación de compliance):** se actualizaron ADR-0007 → Aceptado, ruleset → configurado y las referencias del gate abierto, y se añadieron decisiones/plan/runbook al mapa. Comprobaciones locales de esta tarea (detalle en [`README.md`](README.md) §10): `python3 scripts/check-docs.py` → `OK: 74 ficheros Markdown, 1919 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.`; `python3 tools/sbom/validate_sbom.py --check` → OK (`c680c11a…0ae6`, 2.916 B, 2 componentes, 1 arista); `python3 tools/sbom/validate_apk_sbom.py --check` → OK (`45e964fa…22c4`, 28.805 B, 12 componentes, 13 herramientas, 14 aristas); `git diff --check` → OK; `git ls-files` (316 seguidos + 3 documentos nuevos de la continuación = **319 ficheros versionados** tras el commit del Lead) y grep de frases obsoletas. **No se ha refrescado la API del ruleset** ni ejecutado el workflow en GitHub en esta rama: el estado «configurado» procede de la decisión del owner (`CONT-06`) y del Lead. Sigue sin haber revisión legal ni release; el gate de Fase 0 sigue abierto (TV real #29/AG-011; 18/20 a 1 h no demostrado; AG-010 abierto).

### 9.2 Límites

- **No es asesoría legal** y no sustituye revisión profesional; no se ha consultado a un abogado ni se ha revisado la versión concreta de cada licencia futura ni patentes. `DEC-04`/`GOV-04` (ola 2) planifica la revisión legal profesional antes de la primera release y antes de adoptar FFmpeg o redistribuir componentes del SDK; **no se ha realizado**.
- **Revisión documental:** no se ha auditado el código fuente, la historia completa de todas las ramas, PRs, issues o conversaciones, ni la configuración de GitHub salvo la foto indicada.
- **Estado actual mínimo:** no hay app, release ni componentes de terceros **en producto**; muchas obligaciones son anticipatorias y deberán verificarse cuando existan. Los spikes no de producto sí tienen dependencias de terceros y APKs de laboratorio no versionados; su inventario/avisos están en `dependency-inventory.md` §4A y `third-party-notices.md` §1A. Este documento no afirma cumplimiento futuro.
- **Automatización implementada en la rama, ejecutada en verde en el PR #28 y **exigida por el ruleset desde el 2026-12-25**.** En la ola 2 se añadieron `scripts/check-dco.py`, `scripts/check-secrets.py`, tests en `scripts/tests/` y los jobs `dco`, `secrets` y `sbom` del workflow; las comprobaciones locales ejecutadas constan en §9.1 y la primera ejecución real en GitHub Actions (PR #24, run `51762577936`, sobre `47bab51`) pasó los cuatro jobs. En la integración el Lead amplió el job `sbom` (tests de `tools/sbom`, `validate_sbom.py --check`, `generate_apk_sbom.py --check`, `validate_apk_sbom.py --check`) y actualizó `scripts/README.md`, `docs/development.md`, `docs/agents/workflow.md` y `scripts/tests/test_ci_workflow.py`; **esa cobertura ampliada se ejecutó en verde en el PR #28 (run `51840478446`, commit `d7b8373`)**. **Continuación (CONT-06):** el ruleset `Proteger main` configurado el 2026-12-25 exige pull request y los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`, mantiene `deletion`/`non_fast_forward`/`required_linear_history`, no tiene actores de bypass y el owner puede modificarlo; tiene **0 aprobaciones obligatorias** porque hay un único maintainer y GitHub no permite autoaprobar (**la revisión independiente sigue siendo requisito de proceso** y se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos). No se ha refrescado la API en esta tarea: el estado procede de la decisión del owner y del Lead. Siguen sin verificar en ejecución `workflow_dispatch` y PR desde fork; el secret scanning es básico (patrones) y no sustituye revisión humana. **Gate auto-referencial:** los jobs ejecutan scripts y tests del propio checkout del PR, por lo que cualquier cambio en `scripts/**`, `scripts/tests/**` o `.github/workflows/**` requiere revisión específica e independiente. Los parches editables de §8.1 están en la rama, y §8.2.3/§8.2.4 se aplicaron en la integración; el resto del anexo §8.2 se conserva como propuesta histórica.
- **Los documentos hermanos** (`README.md`, `dependency-inventory.md`, `sbom/README.md`, `privacy-risk-register.md`, `asset-register.md`) están actualizados con la ola 2, con la reconciliación de integración y con la continuación (2026-12-25); `check-docs.py` validó sus enlaces en la última ejecución; si el Lead añade o quita enlaces, hay que repetir la comprobación.
- **Dependencias de AG-007 y ADR-0007 no incorporadas a producto.** La aceptación de AG-007/ADR-0006 y de ADR-0007 (2026-12-25) no añade dependencias al workspace ni al SBOM raíz; `rusqlite` y las demás están en el lockfile aislado de `spikes/persistence` (75 de terceros; §4A.2 del inventario) y UniFFI 0.33.0/JNA 5.17.0 son dependencias del spike de FFI, no de producto. Al implementar `tivirust-storage` o `tivirust-ffi` en Fase 1 se inventariarán como dependencias de producto, con avisos y SBOM. Los spikes son crates aisladas con lockfiles propios y no son producto.
- **Fechas y configuración de GitHub** pueden cambiar; la foto de 2026-12-24 debe repetirse antes de release. La configuración vigente conocida es la de la continuación (2026-12-25): ruleset `Proteger main` con PR + 4 checks y 0 aprobaciones obligatorias; el owner puede modificarlo.

### 9.3 Documentos relacionados

- [third-party-notices.md](third-party-notices.md) — registro oficial de avisos y obligaciones de terceros y gate de release (`DEC-02`); sin terceros en producto; §1A con los componentes de los spikes (no producto).
- [asset-register.md](asset-register.md) — registro oficial de assets y su procedencia (sin filas de producto); gate de release y altas fuera de ADR-0004 → owner/ADR (`DEC-03`); §1.1 con la auditoría de recursos de los spikes.
- [`../../scripts/README.md`](../../scripts/README.md) — uso, alcance y límites de `check-dco.py` y `check-secrets.py`, y jobs de CI.
- [`../../.github/workflows/ci.yml`](../../.github/workflows/ci.yml) · [`../../scripts/tests/`](../../scripts/tests/) — workflow con jobs de documentación/calidad, DCO, secret scanning y SBOM; tests de los scripts. En la integración el job `SBOM` se amplió a tests de `tools/sbom`, `validate_sbom.py --check`, `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check` (ejecutada en verde en el PR #28, run `51840478446`).
- [dependency-inventory.md](dependency-inventory.md) — inventario de licencias y compatibilidad; §4A con los spikes de la ola 2 (no producto).
- [sbom/README.md](sbom/README.md) — SBOM inicial, sus límites y la nota de integración.
- [sbom/APK-SBOM.md](sbom/APK-SBOM.md) — SBOM del APK del spike de empaquetado (perfil propio; no release) y avisos preliminares.
- [privacy-risk-register.md](privacy-risk-register.md) — riesgos de privacidad y controles C7/C9, decisiones D6/D7.
- [README.md](README.md) — resumen de cumplimiento y método.
- [clean-room.md](../clean-room.md), [tivimate-reference.md](../tivimate-reference.md), [visual-spec.md](../visual-spec.md).
- [ADR-0003](../adr/0003-license.md), [ADR-0004](../adr/0004-visual-parity-and-open-assets.md), [ADR-0005](../adr/0005-tivimate-as-primary-reference.md).
- [workflow.md](../agents/workflow.md), [roles.md](../agents/roles.md), [CONTRIBUTING.md](../../CONTRIBUTING.md).
- [Decisiones del owner — ola 2 (2026-12-25)](../decisions/2026-12-25-wave-2.md) — `GOV-01`…`GOV-07` (`DEC-01`…`DEC-05`, `SBOM-D1`, `DI-4`) y `DAT-01`…`DAT-08`.
- [Decisiones del owner — continuación de Fase 0 (2026-12-25)](../decisions/2026-12-25-continuacion-fase-0.md) — `CONT-01` (ADR-0007 aceptado), `CONT-02`…`CONT-04` (gate abierto y TV real), `CONT-06` (ruleset configurado), `CONT-07`/`CONT-08` (issues y pendientes).
- [Plan de Fase 1](../plans/phase-1.md) · [Runbook de validación en TV real](../plans/tv-real-validation.md) · [AG-011 / #29](https://github.com/skttbv/TiviRust/issues/29) — gate de Fase 0 abierto; no hay release.
- [ADR-0006: persistencia local y credenciales](../adr/0006-persistence-and-credentials.md) (aceptado el 2026-12-25).
- [Anexo de evidencia de persistencia](../spikes/persistence.md) — resultados y límites del spike de escritorio de la ola 2; no verifica Android/TV/Keystore.
- [ADR-0002](../adr/0002-ui-shell-spike.md) (Compose for TV, aceptada para Fase 1 con TV real pendiente) · [ADR-0007](../adr/0007-ffi-boundary.md) (Aceptado el 2026-12-25: UniFFI principal/JNI escape; no implementado) · [anexo UI](../spikes/ui-shell.md) · [anexo playback](../spikes/playback.md) · [anexo FFI](../spikes/ffi-boundary.md) · [anexo packaging](../spikes/packaging.md) — evidencia de los spikes y límites (emulador/escritorio, sin TV real).
- [Issue #8](https://github.com/skttbv/TiviRust/issues/8) · [Issue #4 / AG-006](https://github.com/skttbv/TiviRust/issues/4) · [Issue #18 / AG-007](https://github.com/skttbv/TiviRust/issues/18).
