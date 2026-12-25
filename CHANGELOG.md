# Changelog

Todos los cambios notables de TiviRust se documentan aquí. El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto tiene previsto usar [Versionado Semántico](https://semver.org/lang/es/) a partir de la primera release.

## [Unreleased]

> Las entradas marcadas como **Spike (no producto)** son evidencia de Fase 0 en `spikes/`; no son app, release ni funcionalidad de producto. Los resultados de emulador no equivalen a TV real. No hay app/APK de producto ni release.

### Added

- Base del repositorio: licencia GPL-3.0-or-later, DCO, código de conducta, política de seguridad y CODEOWNERS.
- Workspace Rust con `tivirust-core` (modelo de dominio) y `tivirust-m3u` (parser M3U/M3U8 con pruebas y fixtures sintéticos).
- Documentación inicial: brief de producto, arquitectura, hoja de ruta, clean-room, guía de desarrollo y ADRs.
- CI para formato, Clippy, tests y rustdoc; plantillas de issues y PR; configuración de Dependabot.
- Backlog inicial y milestones de Fase 0 y MVP en GitHub.
- Operación con agentes de IA: `AGENTS.md`, workflow, roles, cola de arranque, estado, plantillas de tarea/handoff y punteros para herramientas.
- Spec visual inicial y ADR-0004: alta fidelidad visual casi 1:1 con identidad propia, Phosphor Icons (MIT), Roboto (OFL-1.1) y Noto Sans (OFL-1.1).
- TiviMate como referencia y clean-room de expresión: app, APK mod y decompilados consultables para obtener información, sin copiar expresión ni leer informes internos; guía `docs/tivimate-reference.md` y ADR-0005.
- Ruta local autorizada de la referencia en `local/reference/tivimate/`: APK mod 6.0.0, decompilados y capturas, con manifiesto de enlaces y orígenes.
- Plantillas de tarea, PR y handoff con referencia TiviMate, paridad y desviaciones intencionadas; `check-docs.py` valida la guía de referencia.
- Comprobación automática de documentación (`scripts/check-docs.py`), integrada en `./scripts/check.sh` y en CI; plantilla de tarea para agentes.
- Decisiones del owner de la ola 2 (2026-12-25) en `docs/decisions/2026-12-25-wave-2.md`: `DAT-01`…`DAT-08` (persistencia, identidad y cifrado), `PRIV-01`…`PRIV-05` (privacidad), `GOV-01`…`GOV-07` (gobernanza y cadena de suministro), `VIS-01`…`VIS-13` (sistema visual) y `QA-01`…`QA-03` (matriz de reproducción y criterio 18/20).
- ADR-0006 aceptado el 2026-12-25: persistencia local con SQLite embebido (`rusqlite` `bundled`), identidad estable de canales y tombstones, y cifrado de campo AES-256-GCM con claves envueltas por Android Keystore. La implementación de producto (`tivirust-storage`, Keystore real, Auto Backup) queda para Fase 1.
- ADR-0007 **Aceptado el 2026-12-25** (CONT-01): frontera Rust↔Kotlin con UniFFI como mecanismo principal y JNI manual como escape acotado, con la evidencia comparada de `docs/spikes/ffi-boundary.md`; no implementado en producto (`tivirust-ffi` y dependencias, Fase 1).
- Especificación visual completa y aprobada para Fase 1 (revisión del owner 2026-12-25; D-01…D-13): tokens con contraste calculado, tipografía, geometría 1080p/4K, foco D-pad, inventario de pantallas, accesibilidad/movimiento y QA; `docs/design/` añade auditoría de referencia, contraste, 15 wireframes propios y checklist de QA de 87 ítems.
- Revisión de licencias, procedencia y cadena de suministro (#8), actualizada con las decisiones de la ola 2: inventario, gobernanza, riesgos de privacidad, avisos de terceros, registro de assets y SBOM inicial reproducible del workspace; con límites declarados (no es dictamen legal ni certificación).
- Gobernanza automatizada en CI: `scripts/check-dco.py` (con `--include-merges` en CI), `scripts/check-secrets.py`, 43 tests offline en `scripts/tests/` y jobs `DCO`, `Secret scanning` y `SBOM`; `tools/sbom/validate_sbom.py --check` en el job `SBOM`. Primera ejecución real en verde (4/4 jobs) en el PR #24 —los PRs #25–#27, con el workflow anterior en su base, pasaron `Calidad y documentación`—; en la integración, el job `SBOM` se amplió a los 70 tests de `tools/sbom`, al SBOM del APK del spike (`generate_apk_sbom.py --check`, `validate_apk_sbom.py --check`) y al SBOM raíz, y el PR #28 lo ejecutó en verde (4/4 jobs, run `51840478446`). El ruleset `Proteger main` se configuró el 2026-12-25 con pull request y estos cuatro checks como requeridos (ver Changed).
- Fixtures sintéticos y datos de prueba: matriz de 26 escenarios de stream = 20 jugables (S01–S14 + S21–S26) + 4 de error (S15–S17, S20) + 2 de recuperación (S18, S19), guía de 3.000 canales y 50.000 programas, fixtures M3U/Xtream, generadores deterministas y `docs/testing.md` con la matriz de dispositivos (D05: emulador Android 15 con perfil TV, no TV real) y el contrato de evidencia.
- **Spike (no producto)** — persistencia en escritorio en `spikes/persistence/`: SQLite con `rusqlite` `bundled`, AES-256-GCM de campo con AAD, identidad de canales/nivel 5, migraciones y benchmark 3.000/50.000 (47 tests). Solo escritorio macOS; no prueba Android, Keystore, Auto Backup ni TV. Evidencia en `docs/spikes/persistence.md` §9.
- **Spike (no producto)** — shell de UI y guía a escala en `spikes/ui-shell/`: prototipo propio Compose for TV con guía 10-foot de 3.000 canales y 50.000 programas y demo mínima NSH 0.11.0; mediciones en emulador Android 15 (arranque, foco D-pad, frames, memoria) en `docs/spikes/ui-shell.md` y `docs/spikes/guide-scale.md`.
- **Spike (no producto)** — reproducción Media3 en `spikes/playback/`: harness Kotlin/Media3 1.6.1 propio con evidencia JSONL por escenario y loop/soak; smoke de los 26 escenarios en emulador D05 con 16/20 jugables con A/V completo, 19/20 renderizan vídeo, 6/6 de error/recuperación y 0 fallos de Media3/harness; soak S21 de 1 h = 1/20. El criterio 18/20 a 1 h **no está demostrado**. Evidencia en `docs/spikes/playback.md`.
- **Spike (no producto)** — FFI en `spikes/ffi/`: apps mínimas con JNI manual y con UniFFI 0.33.0 sobre el parser real, comparadas en emulador (`docs/spikes/ffi-boundary.md`).
- **Spike (no producto)** — empaquetado en `spikes/packaging/`: dos builds limpios reproducibles byte a byte por ABI (`arm64-v8a` 1.160.475 B; `armeabi-v7a` 1.017.117 B) con firma de desarrollo v2-only y ejecución `arm64-v8a` en emulador; SBOM del APK en perfil propio (`tools/sbom/generate_apk_sbom.py`, `validate_apk_sbom.py` y 34 tests nuevos; 70 en `tools/sbom`) en `docs/compliance/sbom/APK-SBOM.md`. No es app ni release; sin firma de release, sin ejecución `armeabi-v7a` y sin validación oficial de CycloneDX.
- Decisiones de continuación de Fase 0 (2026-12-25, CONT-01…CONT-08) en `docs/decisions/2026-12-25-continuacion-fase-0.md`: aceptación de ADR-0007, protocolo de validación en TV real, documentación owner-only, ruleset `Proteger main`, higiene de issues y pendientes antes de release.
- Plan de Fase 1 (`docs/plans/phase-1.md`) y runbook de validación en TV real (`docs/plans/tv-real-validation.md`); AG-011 (#29) para D01–D03 e issues de Fase 1 #9, #11–#14 y #30–#37 creadas/actualizadas y bloqueadas hasta el cierre del gate (CONT-03/CONT-04).

### Changed

- Gobernanza: las decisiones de alcance, licencia, marca, roadmap, presupuesto, ADR aceptadas y `AGENTS.md` quedan reservadas al owner; el Lead designado solo puede mergear con CI verde y revisión independiente.
- Documentación pública: se generalizan las referencias a material interno y se retiran las cifras de presupuesto/PM de ADR-0004.
- `scripts/check.sh` deriva la toolchain que usa en el fallback de `rust-toolchain.toml`; `scripts/check-docs.py` exige `CODEOWNERS` y ya no omite ficheros por la ruta absoluta del checkout.
- ADR-0002 revisada (2026-12-25): Jetpack Compose for TV adoptada para Fase 1; NSH (Native Shell) evaluado y no seleccionado; estado «Aceptada para Fase 1 con validación en TV real pendiente» (no es aceptación plena).
- `docs/visual-spec.md` pasa de propuesta a aprobada para Fase 1 (D-01…D-13); la aprobación no equivale a paridad visual demostrada ni a verificación en TV real.
- `docs/adr/README.md`, `docs/architecture.md`, `docs/development.md`, `docs/compliance/**` y `docs/testing.md` reflejan las decisiones de la ola 2 y la continuación (ADR-0002 condicionada, ADR-0006 aceptado, ADR-0007 aceptado), la matriz de 26 escenarios con D05 y la separación entre spikes y producto.
- `docs/agents/status.md`, `docs/agents/backlog.md`, `docs/roadmap.md`, `README.md`, `docs/development.md`, `docs/agents/workflow.md` y `scripts/README.md` reflejan el estado tras la continuación: PR #28 fusionado en `main`; ruleset `Proteger main` activo; ADR-0007 aceptado (no implementado); gate de Fase 0 **NO cerrado**; 18/20 a 1 h no demostrado; TV real pendiente (#29); DVR y PiP fuera del MVP; AG-010 abierto.
- Los spikes de Fase 0 viven fuera del workspace Cargo raíz (`Cargo.toml` y `Cargo.lock` sin cambios, sin dependencias externas nuevas) y no entran en el SBOM raíz; sus workspaces/lockfiles y proyectos Gradle son aislados y sus binarios no se versionan.
- ADR-0007 pasa de Propuesto a **Aceptado (2026-12-25)** (CONT-01); se mantienen sus disparadores de revisión y no se implementa `tivirust-ffi` ni se añaden dependencias de producto (Fase 1).
- Documentación owner-only actualizada en virtud de la instrucción del owner (CONT-05): `AGENTS.md`, `docs/product-brief.md`, notas de vigencia de ADR-0002/0004/0005/0006 y estado de ADR-0007; sin cambios de alcance, licencia, marca ni decisiones aceptadas.
- Ruleset **`Proteger main`** configurado el 2026-12-25 (CONT-06): exige pull request y los checks requeridos `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; mantiene `deletion`, `non_fast_forward` y `required_linear_history`; 0 aprobaciones obligatorias (único maintainer; GitHub no permite autoaprobar; la revisión independiente sigue siendo requisito de proceso y se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos); sin actores de bypass; el owner puede modificarlo.
- Integración cerrada: PR #28 fusionado en `main` (squash `29ddecc`; runs `51840478446`, `51840712086` y `51842019486` del PR y `51845519963` en el push a `main`, 4/4 en verde); #24–#28 fusionados; #20–#23 cerrados como superseded; #1, #4, #8, #10, #17, #18 y #19 cerradas; #5/#6 cerradas como pospuestas; #2, #3, #7 y #29 abiertas.
- Estado tras la continuación: gate de Fase 0 **NO cerrado**; TV real pendiente (#29 AG-011); 18/20 a 1 h no demostrado; guía 3.000/50.000 en dispositivo real pendiente; AG-010 (#7) abierto; siguen pendientes revisión legal, identidad de marca y aprobación de release; no hay release ni APK de producto.

### Fixed

- El parser M3U rechaza `#EXTINF,Title` (sin dos puntos) como `MalformedExtInf` en la línea correcta, en lugar de ignorarlo como directiva desconocida.
- `check-docs.py` y las plantillas dejan de depender de nombres concretos de informes internos; el `.gitignore` público ya no contiene patrones internos.
- Errata QA-02/QA-03 aplicada en `docs/agents/backlog.md`, `docs/testing.md` y la documentación de reproducción: 26 escenarios = 20 jugables (S01–S14 + S21–S26) + 4 de error (S15–S17, S20) + 2 de recuperación (S18, S19); el 18/20 se mide solo sobre los 20 jugables y no se declara 1 h sin ejecuciones identificadas.
- `tools/fixtures/generate.py clean` reconoce ahora el manifiesto schema 1 de `sources` (sin campo `area`) por su `generator` y `artifacts`, para no fallar ni borrar de más.
- `scripts/check-secrets.py`: corregidos falsos negativos en credenciales de URL y asignaciones genéricas, con test de regresión (43 tests).

[Unreleased]: https://github.com/skttbv/TiviRust/commits/main
