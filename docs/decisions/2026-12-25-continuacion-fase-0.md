# Decisiones del owner — continuación de Fase 0 (segunda instrucción, 2026-12-25)

**Estado:** vigente · **Fecha:** 2026-12-25 · **Origen:** respuesta directa del owner del 2026-12-25 a la lista de decisiones pendientes de la integración: «Haz lo que creas que sea mejor para el proyecto según tu criterio para continuar con el proyecto según nuestro objetivo. Si necesitas probar en una TV real nos dices y si para continuar necesitas una nueva sesión para poder invocar nuevos subagentes pásame el prompt para la nueva sesión.»

Este registro completa las [decisiones de la ola 2](2026-12-25-wave-2.md) y fija lo decidido por el Lead dentro de la delegación expresa del owner. No cambia el alcance del MVP, la licencia, la marca, las reglas de `AGENTS.md` ni ninguna decisión anterior; las actualizaciones documentales de `AGENTS.md` se limitan a las menciones de estado autorizadas en CONT-05 y las decisiones que el owner reservó expresamente en `AGENTS.md` se aplican aquí **en virtud de esta instrucción directa**. Cambiar este registro exige una nueva decisión del owner.

## 1. Frontera Rust↔Kotlin (ADR-0007)

| ID | Decisión |
|---|---|
| CONT-01 | Se **acepta [ADR-0007](../adr/0007-ffi-boundary.md)** (2026-12-25): **UniFFI como mecanismo principal** de la frontera Rust↔Kotlin y **JNI manual solo como escape acotado y justificado**, con `tivirust-ffi` como único punto de la frontera. La aceptación se basa en la evidencia de AG-003 (`docs/spikes/ffi-boundary.md`): contrato tipado generado, menor pegamento manual y menor riesgo de desincronización, a cambio de JNA, `uniffi-bindgen` en build y avisos MPL-2.0/JNA. |

- La aceptación **no implementa** `tivirust-ffi` ni añade dependencias de producto: eso es Fase 1, después del gate de Fase 0.
- Al crear `tivirust-ffi` se añaden UniFFI 0.33.0 (MPL-2.0, versión fijada en el lock), JNA 5.17.0 (se elige Apache-2.0) y las transitivas del `.so` al inventario, avisos y SBOM de producto; se conservan los textos de licencia de JNA y la atribución de UniFFI, y se pide confirmación legal antes de la primera release (`GOV-04`).
- Se mantienen los **disparadores de revisión** de la ADR: si en Fase 1 UniFFI bloquea R8/minify, arranque en TV real o tamaño de release, o si aparece una alternativa mejor medida, se revisa con datos de TV real. La evaluación de licencias es de ingeniería, no asesoría legal.

## 2. Gate de Fase 0, TV real y criterio 18/20

| ID | Decisión |
|---|---|
| CONT-02 | **No se renuncia a ningún criterio dependiente de TV real y el gate de Fase 0 NO se cierra.** El criterio «al menos 18 de 20 streams representativos abren y aguantan una hora» sigue vigente tal como lo fijaron [QA-01…QA-03](2026-12-25-wave-2.md) y la [hoja de ruta](../roadmap.md); con la evidencia actual (16/20 A/V completo en smoke, 19/20 renderizan vídeo, 1/20 a 1 h en el emulador D05) **no está demostrado**. Tampoco se declaran cumplidos la usabilidad de la guía 3.000/50.000 con mando en dispositivo real, overscan, TalkBack ni la validación en TV real de ADR-0002. |
| CONT-03 | Se prepara el [protocolo de validación en TV real](../plans/tv-real-validation.md) y se pide al owner acceso a **D01/D02** (TV Android reales, idealmente de gamas/fabricantes distintos). La sesión de validación ejecutará la matriz con los prototipos y harness **no de producto** de `spikes/`; sus resultados decidirán el cierre de AG-010 y de los criterios del gate. No se abre implementación de Fase 1 antes de ese cierre. |
| CONT-04 | **AG-010 sigue abierto** con el [plan de Fase 1](../plans/phase-1.md) y las issues del MVP preparadas y bloqueadas hasta el cierre del gate. El plan no promete fechas ni amplía alcance; los DVR/PiP siguen fuera del MVP. |

## 3. Documentación owner-only

| ID | Decisión |
|---|---|
| CONT-05 | En virtud de la instrucción del owner se actualizan las menciones obsoletas de [AGENTS.md](../../AGENTS.md) (§0, §1.4 y §3), la tabla de decisiones de [product-brief.md](../product-brief.md), la lista de documentos pendientes de [ADR-0002](../adr/0002-ui-shell-spike.md) y las notas históricas de [ADR-0004](../adr/0004-visual-parity-and-open-assets.md), [ADR-0005](../adr/0005-tivimate-as-primary-reference.md) y [ADR-0006](../adr/0006-persistence-and-credentials.md), y el estado de [ADR-0007](../adr/0007-ffi-boundary.md). **No se cambia el alcance, la licencia, la marca ni las decisiones aceptadas**: solo se pone al día su reflejo documental. |

## 4. Gobernanza de GitHub

| ID | Decisión |
|---|---|
| CONT-06 | Se actualiza el ruleset activo **`Proteger main`** para exigir, además de `deletion`, `non_fast_forward` y `required_linear_history`: (a) **pull request** para entrar en `main`, y (b) los checks requeridos **`Calidad y documentación`**, **`DCO`**, **`SBOM`** y **`Secret scanning`**. Se mantienen `required_approving_review_count: 0` porque el repositorio tiene un único maintainer con cuenta y GitHub no permite autoaprobar; la **revisión independiente sigue siendo un requisito de proceso** (AGENTS.md/workflow) y deberá reflejarse como aprobación obligatoria cuando exista un segundo revisor con permisos. No se configuran actores de bypass. El owner puede modificar el ruleset en cualquier momento. |

## 5. Higiene de issues y siguientes pasos

| ID | Decisión |
|---|---|
| CONT-07 | Se cierran como entregadas las issues de Fase 0 cuyo objetivo está cumplido y revisado (#1 AG-001, #4 AG-006, #8 compliance, #10 AG-008, #17 AG-003, #18 AG-007, #19 AG-009). #5/#6 (AG-005 DVR/PiP) se cierran como **pospuestas/fuera del MVP** y se reabrirán o recrearán en Fase 2/3 cuando entren en alcance. **Siguen abiertas** #2 (AG-002, 18/20 pendiente de TV real), #3 (AG-004, guía en dispositivo real) y #7 (AG-010, cierre del gate). Se crea **AG-011** para la validación en TV real D01–D03 y se abren las issues de Fase 1 que faltan, bloqueadas hasta el cierre del gate. |
| CONT-08 | Siguen **pendientes antes de la primera release pública**: revisión legal profesional (`GOV-04`), identidad de marca (`VIS-05`), aprobación de `NOTICE`/avisos y firma de release, y configuración del SBOM de producto. No se ha hecho ninguna release ni revisión legal. El siguiente hito operativo es la sesión de validación en TV real; después, AG-010 y la ola de implementación de Fase 1. |
