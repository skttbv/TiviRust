# Cola de arranque para agentes

**Estado:** Fase 0 · **Última revisión:** 2026-12-24

Esta es la cola local de tareas de arranque. La fuente de verdad cuando haya acceso a GitHub son las **Issues y Milestones**; este documento sirve para que un agente sepa qué se puede hacer ya, con qué dependencias y con qué write scope. Si una issue existe, enlázala y prevalece su alcance; si no existe, créala con `.github/ISSUE_TEMPLATE/agent_task.yml` y referencia el ID.

> Antes de reclamar una tarea: lee `AGENTS.md`, `docs/agents/status.md`, `docs/agents/workflow.md`, `docs/tivimate-reference.md` y la fase correspondiente de `docs/roadmap.md`. No empieces una tarea de Fase 1 si Fase 0 no ha pasado su gate.

## Convenciones

- **Ready:** se puede empezar cuando el Lead asigne y estén los recursos; el write scope está libre.
- **Blocked:** espera a que la dependencia esté completada y enlazada.
- **Needs device:** requiere emulador o TV real; decláralo y pide acceso. Un emulador no sustituye a una TV.
- **Write scope:** rutas que el agente puede tocar. Si necesitas algo fuera, amplía el scope con el Lead antes de editar.
- **Referencia:** en producto, UX, visual, datos o comportamiento, TiviMate es la referencia. Toma como referencia la app y su material de trabajo, y registra referencia, paridad y desviaciones en la tarea/PR. No copies expresión ajena; los informes internos y análisis de costes siguen fuera y no se leen.
- **Evidencia:** todo entregable debe dejar comandos, resultados, limitaciones y `status.md` actualizado. Un spike no es una feature: no se mergea como código de producto sin revisión y sin ADR si decide algo estructural.

## Fase 0 — cola de arranque

| ID | Issue | Tarea | Rol | Depende de | Write scope | Criterio de salida |
|---|---|---|---|---|---|---|
| **AG-001** | [#1](https://github.com/skttbv/TiviRust/issues/1) | **Spike de shell de UI** (NSH vs Compose for TV) | UI/Visual + Android | — (necesita TV real/emulador) | `spikes/ui-shell/**`, `docs/spikes/ui-shell.md`, `docs/adr/0002-*` | Demo o informe de ambos candidatos; D-pad, foco, guía 3.000/50.000, accesibilidad y rendimiento medidos; recomendación + ADR actualizado |
| **AG-002** | [#2](https://github.com/skttbv/TiviRust/issues/2) | **PoC de reproducción con Media3** | Android/Media3 + QA | — (necesita emulador/TV) | `spikes/playback/**`, `docs/spikes/playback.md` | 20 streams sintéticos representativos; 18/20 estables 1 h; métricas de primer frame, frames perdidos, memoria/CPU; huecos y riesgos documentados |
| **AG-003** | [#17](https://github.com/skttbv/TiviRust/issues/17) | **Spike de frontera Rust↔Kotlin** (JNI vs UniFFI) | Rust + Android | — (necesita Android SDK/NDK) | `spikes/ffi/**`, `docs/spikes/ffi.md`, ADR nuevo | App mínima que llama a una función Rust; comparación de complejidad, build, rendimiento y ergonomía; ADR con decisión |
| **AG-004** | [#3](https://github.com/skttbv/TiviRust/issues/3) | **PoC de guía y EPG a escala** | UI/Visual + Rust | AG-001 (shell elegida) | `spikes/guide-scale/**`, `docs/spikes/guide-scale.md` | Guía con 3.000 canales y 50.000 programas; scroll/foco fluidos con D-pad; tiempos y memoria medidos; riesgos de virtualización |
| **AG-005** | [#5](https://github.com/skttbv/TiviRust/issues/5), [#6](https://github.com/skttbv/TiviRust/issues/6) | **Viabilidad de DVR y PiP** | Android/Media3 + QA | AG-002, AG-003, AG-004 | `spikes/dvr-pip/**`, `docs/spikes/dvr-pip.md` | Grabar ahora + una programación que sobreviva a standby/reinicio; ≥90 % si se mantiene Must; PiP con Home en TV real; límites de Android documentados |
| **AG-006** | [#4](https://github.com/skttbv/TiviRust/issues/4) | **Empaquetado, firma y SBOM** | Android + Release | AG-002, AG-003 | `spikes/packaging/**`, `docs/spikes/packaging.md`, scripts de build | APK reproducible por ABI; firma de desarrollo; SBOM; avisos de licencias; procedimiento reproduccible |
| **AG-007** | [#18](https://github.com/skttbv/TiviRust/issues/18) | **ADR de persistencia y credenciales** | Rust + seguridad | — | `docs/adr/`, `docs/spikes/persistence.md` (si hace falta) | ADR con motor SQLite, migraciones, cifrado/Keystore, modelo de amenaza y pruebas propuestas; sin código de producto sin ADR |
| **AG-008** | [#10](https://github.com/skttbv/TiviRust/issues/10) | **Completar la spec visual y tokens** | UI/Visual + owner | — | `docs/visual-spec.md`, `docs/design/**` | Tokens, layouts, foco, movimiento, inventario y QA definidos y contrastados con TiviMate; desviaciones documentadas; revisión del owner; sin assets de TiviMate |
| **AG-009** | [#19](https://github.com/skttbv/TiviRust/issues/19) | **Fixtures sintéticos y matriz de dispositivos** | QA + Rust | — (parcial con AG-002/004) | `fixtures/` o `tools/fixtures/**`, `docs/testing.md` | Generadores/escenarios para 20 streams, EPG 3.000/50.000 y M3U/Xtream; matriz de TVs/emuladores; todo sintético |
| **AG-010** | [#7](https://github.com/skttbv/TiviRust/issues/7) | **Cierre de Fase 0 y alcance del MVP** | Lead + owner | AG-001…AG-009 | `docs/product-brief.md`, `docs/roadmap.md`, `docs/agents/status.md` | Criterios de salida verificados y enlazados; decisiones abiertas cerradas; plan de Fase 1 acordado |

## Ready ahora (sin esperar a otras tareas)

Si no hay asignación explícita, estas son las tareas cuya primera parte no depende de hardware:

1. **AG-008 — Spec visual** ([#10](https://github.com/skttbv/TiviRust/issues/10)). Ya existe una base en [`docs/visual-spec.md`](../visual-spec.md). Completa tokens, medidas, estados, timing de animaciones, inventario de pantallas y checklist de QA; contrasta con TiviMate (app y material de trabajo) y registra desviaciones. Requiere observación directa y decisión del owner. Puedes usar capturas de referencia en local o adjuntas al PR; no incorpores assets ni capturas de TiviMate a `docs/` ni al producto.
2. **AG-007 — Persistencia y credenciales** ([#18](https://github.com/skttbv/TiviRust/issues/18)). Produce un ADR con opciones (rusqlite/SQLCipher, Keystore, cifrado a nivel de campo), modelo de amenaza, migraciones y plan de pruebas. Sin código de producto todavía.
3. **AG-001 — Spike de shell** ([#1](https://github.com/skttbv/TiviRust/issues/1)). Prepara el plan, las métricas y un prototipo desechable por candidato. Necesita emulador y, para el go/no-go, una TV real; decláralo antes de reclamarlo.
4. **AG-002 — PoC Media3** ([#2](https://github.com/skttbv/TiviRust/issues/2)). Prepara el set de 20 streams sintéticos, el harness de medición y la plantilla de resultados; coordina con AG-009. Necesita emulador/TV para las mediciones reales.
5. **AG-003 — Spike FFI** ([#17](https://github.com/skttbv/TiviRust/issues/17)). Prepara la app mínima y la comparación; necesita SDK/NDK.

## Después de Fase 0 (no reclamar todavía)

La planificación de Fase 1 se hará al cerrar AG-010. Los primeros candidatos previsibles son: parser XMLTV, almacenamiento SQLite/migraciones, cliente Xtream, fachada de aplicación, esqueleto Android/Media3, guía virtualizada, sistema de diseño y ajustes. No son tareas «Ready» hasta que el gate de Fase 0 lo indique.

## Cómo reclamar una tarea

1. Comprueba en `docs/agents/status.md` y en las issues si ya está tomada. Si dos agentes quieren la misma, gana la asignación del Lead; no dupliques.
2. Abre o actualiza la issue con la plantilla de agente. Indica: ID, rol, write scope, dependencias, dispositivo necesario y criterio de salida.
3. Publica un plan breve y espera la confirmación del Lead para coordinar. Cualquier cambio de alcance requiere aprobación del owner.
4. Crea la rama y empieza. Si el scope se amplía, actualiza la issue antes de tocar fuera de él.

## Criterios globales de Fase 0

Están en [`docs/roadmap.md`](../roadmap.md). En resumen: build reproducible, 18/20 streams estables, guía 3.000/50.000 usable con mando, DVR ≥90 % si es Must, PiP viable o no-go explícito, licencias/SBOM revisados, ADR de UI aceptada y alcance del MVP cerrado.
