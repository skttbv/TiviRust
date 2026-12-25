# Cola de arranque para agentes

**Estado:** Fase 0 en curso, gate NO cerrado · **Última revisión:** 2026-12-25

Esta es la cola local de tareas de arranque. La fuente de verdad cuando haya acceso a GitHub son las **Issues y Milestones**; este documento sirve para que un agente sepa qué se puede hacer ya, con qué dependencias y con qué write scope. Si una issue existe, enlázala y prevalece su alcance; si no existe, créala con `.github/ISSUE_TEMPLATE/agent_task.yml` y referencia el ID. Este documento no crea ni modifica Issues.

> **Estado tras las olas 1 y 2 (2026-12-25).** Las 8 sesiones están integradas en `integration/wave-1`: ola 1 — AG-008 (spec visual), AG-007 (ADR-0006), AG-009 (fixtures) y #8 (compliance); ola 2 — S5 (datos y gobernanza), S6 (shell de UI y guía a escala), S7 (playback Media3) y S8 (FFI, packaging y SBOM del APK); más la normalización documental de la integración. **Revisión independiente emitida sin bloqueantes; merge a `main` pendiente del owner** (PR de integración [#28](https://github.com/skttbv/TiviRust/pull/28) listo para revisión/merge; los PRs #24–#27 de la ola 2 quedaron fusionados en `integration/wave-1` y #20–#23 se cerrarán al fusionarlo en `main`). **No hay tareas «Ready»:** el siguiente paso es **AG-010 (cierre de Fase 0)**, y no se inventan tareas nuevas. Ver [`status.md`](status.md) y [`roadmap.md`](../roadmap.md).

> **Errata QA-02/QA-03 aplicada (2026-12-25).** 26 escenarios = **20 jugables** (S01–S14 + S21–S26) + **4 de error** (S15–S17, S20) + **2 de recuperación** (S18, S19). El criterio **18/20 se mide solo sobre los 20 jugables**; S15–S20 no cuentan como éxitos y **no se declara 1 h sin ejecuciones identificadas** (build, dispositivo, duración real, `manifest_sha256`, fecha). Ver [decisions §3](../decisions/2026-12-25-wave-2.md) y [testing.md](../testing.md).
>
> Antes de reclamar una tarea: lee `AGENTS.md`, `docs/agents/status.md`, `docs/agents/workflow.md`, `docs/tivimate-reference.md` y la fase correspondiente de `docs/roadmap.md`. No empieces una tarea de Fase 1 si Fase 0 no ha pasado su gate.

## Convenciones

- **Ready:** se puede empezar cuando el Lead asigne y estén los recursos; el write scope está libre.
- **Blocked:** espera a que la dependencia esté completada y enlazada.
- **Needs device:** requiere emulador o TV real; decláralo y pide acceso. Un emulador no sustituye a una TV.
- **Entregado (pendiente de revisión/merge):** hay rama/PR con evidencia; no cuenta como cerrado hasta revisión independiente y merge.
- **Pospuesto:** fuera del alcance del MVP o de la fase por decisión del owner; no se reclama.
- **Write scope:** rutas que el agente puede tocar. Si necesitas algo fuera, amplía el scope con el Lead antes de editar.
- **Referencia:** en producto, UX, visual, datos o comportamiento, TiviMate es la referencia. Toma como referencia la app y su material de trabajo, y registra referencia, paridad y desviaciones en la tarea/PR. No copies expresión ajena; los informes internos y análisis de costes siguen fuera y no se leen.
- **Evidencia:** todo entregable debe dejar comandos, resultados, limitaciones y `status.md` actualizado. Un spike no es una feature: no se mergea como código de producto sin revisión y sin ADR si decide algo estructural.

## Fase 0 — cola de arranque

| ID | Issue | Tarea | Rol | Depende de | Write scope | Criterio de salida |
|---|---|---|---|---|---|---|
| **AG-001** | [#1](https://github.com/skttbv/TiviRust/issues/1) | **Spike de shell de UI** (NSH vs Compose for TV) | UI/Visual + Android | — (necesita TV real/emulador) | `spikes/ui-shell/**`, `docs/spikes/ui-shell.md`, `docs/spikes/guide-scale.md`, `docs/adr/0002-*` | **Entregado en la ola 2 (S6) en emulador:** demo NSH y prototipo Compose for TV; ADR-0002 «Aceptada para Fase 1 con validación en TV real pendiente». Falta validación en TV real, TalkBack y gama media. |
| **AG-002** | [#2](https://github.com/skttbv/TiviRust/issues/2) | **PoC de reproducción con Media3** | Android/Media3 + QA | — (necesita emulador/TV) | `spikes/playback/**`, `docs/spikes/playback.md` | Matriz de **26 escenarios = 20 jugables** (S01–S14 + S21–S26) **+ 4 de error + 2 de recuperación** (S15–S20); el **18/20 se mide solo sobre los 20 jugables** y no se declara 1 h sin ejecuciones identificadas; métricas de primer frame, frames perdidos, memoria/CPU; huecos y riesgos documentados. **Entregado como evidencia de emulador (ola 2, S7); 18/20 1 h NO demostrado; pendiente TV real o decisión del owner.** |
| **AG-003** | [#17](https://github.com/skttbv/TiviRust/issues/17) | **Spike de frontera Rust↔Kotlin** (JNI vs UniFFI) | Rust + Android | — (necesita Android SDK/NDK) | `spikes/ffi/**`, `docs/spikes/ffi-boundary.md`, `docs/adr/0007-*` | **Entregado en la ola 2 (S8):** apps mínimas JNI manual y UniFFI 0.33.0 sobre el parser real, comparadas en emulador (no TV real). ADR-0007 **Propuesto** (UniFFI principal, JNI manual como escape acotado), pendiente del owner; no se aplica en producto. |
| **AG-004** | [#3](https://github.com/skttbv/TiviRust/issues/3) | **PoC de guía y EPG a escala** | UI/Visual + Rust | AG-001 (shell elegida) | `spikes/ui-shell/**`, `docs/spikes/guide-scale.md` | **Entregado como prototipo en emulador (ola 2, S6):** guía con 3.000 canales y 50.000 programas, foco D-pad, scroll, tiempos y memoria medidos; ver `docs/spikes/guide-scale.md`. Solo emulador (no TV real); no se declara 60 fps ni gama media y D-03 no se congela. |
| **AG-005** | [#5](https://github.com/skttbv/TiviRust/issues/5), [#6](https://github.com/skttbv/TiviRust/issues/6) | **Viabilidad de DVR y PiP** | Android/Media3 + QA | AG-002, AG-003, AG-004 | — (pospuesto) | **Pospuesto: fuera del MVP** ([product-brief](../product-brief.md); [decisiones §5](../decisions/2026-12-25-wave-2.md), 2026-12-25). Su validación **no es criterio de salida del MVP ni de Fase 0**; se pospone a las fases en que entren en alcance: PiP/multiview en Fase 2 y DVR programado en Fase 3 ([roadmap](../roadmap.md)). No se reclama. |
| **AG-006** | [#4](https://github.com/skttbv/TiviRust/issues/4) | **Empaquetado, firma y SBOM** | Android + Release | AG-002, AG-003 | `spikes/packaging/**`, `docs/spikes/packaging.md`, `tools/sbom/**`, `docs/compliance/sbom/**` | **Entregado como spike (ola 2, S8):** APK reproducible byte a byte por ABI en dos builds limpios e inspeccionados (arm64-v8a 1.160.475 B; armeabi-v7a 1.017.117 B), firma de desarrollo v2-only, ejecución arm64 en emulador y SBOM del APK en perfil propio. **No es app ni release:** pendientes firma de release, ejecución armeabi-v7a, reproducibilidad cross-host/CI y SBOM de producto. |
| **AG-007** | [#18](https://github.com/skttbv/TiviRust/issues/18) | **ADR de persistencia y credenciales** | Rust + seguridad | — | `docs/adr/0006-*`, `docs/spikes/persistence.md`, `spikes/persistence/**` | **Entregado:** ADR-0006 aceptado el 2026-12-25 (`rusqlite` bundled, AES-256-GCM de campo con Keystore, identidad y tombstones; DAT-01…DAT-08) y spike de escritorio (47 tests, benchmark 3.000/50.000). La implementación (`tivirust-storage`) y la verificación Android/Keystore/Auto Backup quedan para Fase 1. |
| **AG-008** | [#10](https://github.com/skttbv/TiviRust/issues/10) | **Completar la spec visual y tokens** | UI/Visual + owner | — | `docs/visual-spec.md`, `docs/design/**` | **Entregado:** spec completa (tokens con contraste, geometría, foco, inventario, accesibilidad, movimiento y QA) aprobada para Fase 1 por el owner el 2026-12-25 (D-01…D-13), con `docs/design/`. No demuestra paridad visual ni TV real; identidad de marca (D-05) pendiente. |
| **AG-009** | [#19](https://github.com/skttbv/TiviRust/issues/19) | **Fixtures sintéticos y matriz de dispositivos** | QA + Rust | — (parcial con AG-002/004) | `tools/fixtures/**`, `docs/testing.md` | **Entregado (olas 1–2):** 26 escenarios = 20 jugables (S01–S14 + S21–S26) + 4 de error (S15–S17, S20) + 2 de recuperación (S18, S19); guía 3.000/50.000; M3U/Xtream; generación determinista y validadores; matriz de dispositivos (D05 playback, D06 shell/guía y D07 FFI/packaging: emuladores Android 15 con perfil TV, no TV real; D01–D03 sin confirmar). El 18/20 se mide solo sobre los 20 jugables y no se declara 1 h sin ejecuciones identificadas. |
| **AG-010** | [#7](https://github.com/skttbv/TiviRust/issues/7) | **Cierre de Fase 0 y alcance del MVP** | Lead + owner | AG-001…AG-009 | `docs/product-brief.md`, `docs/roadmap.md`, `docs/agents/status.md` | **Abierto: siguiente paso de cierre.** Revisar evidencia y criterios ([Estado del gate](../roadmap.md#estado-del-gate-2026-12-25)), aceptar ADR-0007, cerrar decisiones abiertas y acordar el plan de Fase 1. El gate **NO está cerrado**. |

## Estado y siguiente paso (2026-12-25)

- **Entregado con evidencia y pendiente de revisión/merge:** AG-001, AG-002 (evidencia de emulador; criterio 18/20 1 h **NO demostrado**), AG-003 (ADR-0007 Propuesto), AG-004 (prototipo en emulador), AG-006 (spike), AG-007 (ADR-0006 aceptado + spike de escritorio), AG-008 (spec aprobada para Fase 1), AG-009 (matriz de 26 + guía + fuentes) y #8 (compliance con límites). Evidencia: [docs/spikes/](../spikes/), [docs/testing.md](../testing.md), [docs/compliance/README.md](../compliance/README.md), [docs/visual-spec.md](../visual-spec.md) y [docs/decisions/2026-12-25-wave-2.md](../decisions/2026-12-25-wave-2.md).
- **Pospuesto:** AG-005 (DVR y PiP) — fuera del MVP; no es criterio de salida.
- **Abierto — siguiente paso:** **AG-010**, cierre de Fase 0. No hay ninguna tarea de la cola en estado «Ready».
- **Pendiente del owner:** acceso a TV real D01–D03; aceptación de ADR-0007; ruleset/checks requeridos en GitHub; revisión legal profesional; identidad de marca (D-05); cómo cerrar la evidencia del 18/20 a 1 h (repetir en TV real o revisar matriz/criterio). **Pendiente de merge (owner):** PR de integración [#28](https://github.com/skttbv/TiviRust/pull/28) (listo; revisión independiente emitida sin bloqueantes, CI 4/4 en verde) y PRs de sesión #20–#23 (abiertos hasta el merge a `main`); #24–#27 ya quedaron fusionados en `integration/wave-1`.

No hay tareas «Ready» que reclamar. El siguiente paso es **AG-010** (Lead + owner), sin abrir tareas nuevas:

1. Revisar la evidencia enlazada y comprobar cada criterio en [roadmap.md](../roadmap.md) («Estado del gate (2026-12-25)»): el 18/20 a 1 h sigue sin demostrar y no hay validación en TV real.
2. Cerrar las decisiones abiertas: aceptación de ADR-0007 (Propuesto), acceso a TV real D01–D03, ruleset de GitHub, revisión legal e identidad de marca.
3. Acordar el alcance Must/Should/Won't y el plan de Fase 1. Solo entonces se podrán crear/reclamar tareas de Fase 1.

## Después de Fase 0 (no reclamar todavía)

La planificación de Fase 1 se hará al cerrar AG-010. Los primeros candidatos previsibles son: parser XMLTV, almacenamiento SQLite/migraciones, cliente Xtream, fachada de aplicación, esqueleto Android/Media3 con Compose for TV, guía virtualizada, tokens/componentes de diseño y ajustes. No son tareas «Ready» hasta que el gate de Fase 0 lo indique.

## Cómo reclamar una tarea

1. Comprueba en `docs/agents/status.md` y en las issues si ya está tomada. Si dos agentes quieren la misma, gana la asignación del Lead; no dupliques.
2. Abre o actualiza la issue con la plantilla de agente. Indica: ID, rol, write scope, dependencias, dispositivo necesario y criterio de salida.
3. Publica un plan breve y espera la confirmación del Lead para coordinar. Cualquier cambio de alcance requiere aprobación del owner.
4. Crea la rama y empieza. Si el scope se amplía, actualiza la issue antes de tocar fuera de él.

## Criterios globales de Fase 0

Están en [`docs/roadmap.md`](../roadmap.md) y su estado a 2026-12-25 en «Estado del gate». En resumen: build reproducible y APK por ABI; al menos **18 de 20** streams representativos estables 1 h, medido **solo sobre los 20 jugables** y con ejecuciones identificadas; guía de 3.000 canales y 50.000 programas usable con mando en TV real; licencias y procedencia revisadas con SBOM; ADR de UI aceptada (con validación en TV real) y spec visual aprobada; alcance Must/Should/Won't cerrado y Fase 1 planificada. **DVR y PiP no son criterio de salida del MVP:** quedan fuera del MVP según [product-brief](../product-brief.md) y la decisión del owner del 2026-12-25; su validación (AG-005) se pospone a Fase 2 (PiP/multiview) y Fase 3 (DVR). El gate **NO está cerrado**; el siguiente paso es AG-010.
