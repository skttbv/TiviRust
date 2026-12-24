# Changelog

Todos los cambios notables de TiviRust se documentan aquí. El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto tiene previsto usar [Versionado Semántico](https://semver.org/lang/es/) a partir de la primera release.

## [Unreleased]

### Added

- Base del repositorio: licencia GPL-3.0-or-later, DCO, código de conducta, política de seguridad y CODEOWNERS.
- Workspace Rust con `tivirust-core` (modelo de dominio) y `tivirust-m3u` (parser M3U/M3U8 con pruebas y fixtures sintéticos).
- Documentación inicial: brief de producto, arquitectura, hoja de ruta, clean-room, guía de desarrollo y ADRs.
- CI para formato, Clippy, tests y rustdoc; plantillas de issues y PR; configuración de Dependabot.
- Backlog inicial y milestones de Fase 0 y MVP en GitHub.
- Operación con agentes de IA: `AGENTS.md`, workflow, roles, cola de arranque, estado, plantillas de tarea/handoff y punteros para herramientas.
- Spec visual inicial y ADR-0004: alta fidelidad visual casi 1:1 con identidad propia, Phosphor Icons (MIT), Roboto (OFL-1.1) y Noto Sans (OFL-1.1).
- TiviMate como referencia y clean-room de expresión: app, APK mod y decompilados consultables para obtener información, sin copiar expresión ni leer informes internos; guía `docs/tivimate-reference.md` y ADR-0005.
- Plantillas de tarea, PR y handoff con referencia TiviMate, paridad y desviaciones intencionadas; `check-docs.py` valida la guía de referencia.
- Comprobación automática de documentación (`scripts/check-docs.py`), integrada en `./scripts/check.sh` y en CI; plantilla de tarea para agentes.

[Unreleased]: https://github.com/skttbv/TiviRust/commits/main
