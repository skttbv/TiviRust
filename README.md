# TiviRust

[![CI](https://github.com/skttbv/TiviRust/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/skttbv/TiviRust/actions/workflows/ci.yml)
[![Licencia: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

**Reproductor IPTV para Android TV, local-first, gratuito y open source.**

TiviRust toma la experiencia de TiviMate como referencia e inspiración para una reescritura casi 1:1 en Rust para Android TV: misma guía, directo, mando y acabado, con código, diseño y marca propios. **TiviMate es la referencia principal**; el proyecto no está afiliado a Armobsoft ni reutiliza su código, recursos o marca.

> **Estado: Fase 0 — fundaciones y PoC; gate abierto; sesión de TV real ejecutada (recomendación HOLD).** Todavía no hay una app instalable ni un APK de producto: sí hay spikes y prototipos de Fase 0 en `spikes/`, no distribuidos. La sesión AG-011 ([#29](https://github.com/skttbv/TiviRust/issues/29)) del 2026-12-26 ejecutó TV real D01/D02 ([informe parcial](docs/spikes/tv-real-2026-12-26.md)): D02 smoke 20/20 A/V, 6/6 error/recuperación y guía funcional con mando físico en prototipo debug; **18/20 a 1 h NO demostrado** (0 ejecuciones válidas; los intentos se invalidaron por suspensión del host y la sesión se detuvo por decisión del owner); D01 falla al arrancar la guía por OOM y la accesibilidad no cumple. Recomendación **HOLD**; el siguiente hito es la decisión de AG-010/owner; el [plan de Fase 1](docs/plans/phase-1.md) y sus issues esperan al cierre del gate. El estado vivo está en [docs/agents/status.md](docs/agents/status.md) y [docs/roadmap.md](docs/roadmap.md).

## Enfoque

- **Rust-first, no Rust-only.** La lógica de producto, los proveedores, el EPG, la biblioteca, las reglas de DVR y la persistencia viven en Rust. Un host Android fino en Kotlin asume lo que Android resuelve mejor: Media3, ciclo de vida, alarmas, Keystore, PiP y servicios en primer plano. Véase [ADR-0001](docs/adr/0001-rust-first-android-host.md).
- **Local-first y sin cuentas.** Sin registro, activación, billing, nube propia ni telemetría. Las credenciales y los datos se quedan en el dispositivo. El usuario aporta sus propias fuentes legales; TiviRust no incluye ni distribuye listas ni contenido.
- **La guía y el mando son el producto.** D-pad, foco, rendimiento en TV y una guía cómoda con miles de canales son requisitos de primera clase, no un pulido posterior.
- **TiviMate como referencia.** La app y su material de trabajo están disponibles para consulta y para contrastar comportamiento y acabado. Sin motivo no se rediseña y no se copia expresión ajena: la implementación, los assets, el copy y la marca son propios. Véanse [docs/tivimate-reference.md](docs/tivimate-reference.md) y [ADR-0005](docs/adr/0005-tivimate-as-primary-reference.md).
- **Alta fidelidad visual con identidad propia.** La composición, densidad, foco, movimiento y QA visual buscan un parecido perceptual con TiviMate, medido y contrastado con la referencia, usando diseño y assets propios. Véanse [docs/visual-spec.md](docs/visual-spec.md) y [ADR-0004](docs/adr/0004-visual-parity-and-open-assets.md).
- **Clean-room de expresión.** La app y su material de trabajo son referencia; no se copia código, assets, textos, iconos, fuentes ni marca. Los informes internos y análisis de costes del owner siguen fuera. Véase [docs/clean-room.md](docs/clean-room.md).

**Estado y evidencia (2026-12-26).** Las olas 1 y 2 y la continuación de Fase 0 quedaron integradas en `main` con los PR [#28](https://github.com/skttbv/TiviRust/pull/28) (squash `29ddecc`) y [#38](https://github.com/skttbv/TiviRust/pull/38) (squash `9a8e755`); las decisiones del owner están en [`docs/decisions/2026-12-25-wave-2.md`](docs/decisions/2026-12-25-wave-2.md) y [`docs/decisions/2026-12-25-continuacion-fase-0.md`](docs/decisions/2026-12-25-continuacion-fase-0.md). La sesión AG-011 del 2026-12-26 ejecutó el [runbook de TV real](docs/plans/tv-real-validation.md) en D01 (TCL) y D02 (NVIDIA Shield); resultados, límites y recomendación en [`docs/spikes/tv-real-2026-12-26.md`](docs/spikes/tv-real-2026-12-26.md). La evidencia técnica de cada spike está en [`docs/spikes/`](docs/spikes/), el plan de Fase 1 en [`docs/plans/phase-1.md`](docs/plans/phase-1.md) y la guía de datos/pruebas en [`docs/testing.md`](docs/testing.md); el detalle de qué está entregado y qué falta, en [`docs/agents/status.md`](docs/agents/status.md), [`docs/agents/backlog.md`](docs/agents/backlog.md) y el «Estado del gate» de [`docs/roadmap.md`](docs/roadmap.md). **El gate de Fase 0 NO está cerrado y la recomendación es HOLD:** D02 smoke 20/20 A/V y guía 3.000/50.000 funcional con mando físico en prototipo debug; **18/20 a 1 h NO demostrado** (0 ejecuciones válidas: S03/S04 inválidos por suspensión del host; S05 detenido por el owner; S01 live falló por el borde live y el reintento con `EXT-X-START` no se ejecutó); D01 (gama media, 32 bits) falla al arrancar la guía por `OutOfMemoryError` (P1); TalkBack/escala/RTL no cumplen; ADR-0002 sigue condicionada y no se promueve. AG-010/owner decide.

La shell de UI está decidida para Fase 1 en [ADR-0002](docs/adr/0002-ui-shell-spike.md): **Jetpack Compose for TV (Kotlin)**, con el núcleo Rust detrás de la frontera FFI. La decisión sigue **condicionada a validación en TV real**: el prototipo de guía y la demo NSH se midieron en emulador, y la sesión del 2026-12-26 aporta TV real (D02 funcional con mando físico en prototipo debug; D01 falla por OOM; TalkBack/escala/RTL no cumplen; gama media pendiente); no se promueve a «Aceptada». NSH (Native Shell) se evaluó y no se seleccionó. La frontera Rust↔Kotlin está decidida en [ADR-0007](docs/adr/0007-ffi-boundary.md), **aceptado el 2026-12-25**: UniFFI como mecanismo principal y JNI manual como escape acotado, aún sin implementar (`tivirust-ffi` es Fase 1); la persistencia está decidida en [ADR-0006](docs/adr/0006-persistence-and-credentials.md) (SQLite con `rusqlite` y cifrado de campo con Keystore, aún sin implementar en producto).

## Trabajo con agentes de IA

El desarrollo diario está pensado para hacerse con agentes de IA, con el owner en las decisiones irreversibles. **Cualquier agente debe empezar por [`AGENTS.md`](AGENTS.md)**: fija las reglas de clean-room, alcance, arquitectura, licencias, Git/DCO, verificación y autonomía. Después:

- [`docs/agents/status.md`](docs/agents/status.md): estado real y tareas en curso;
- [`docs/agents/workflow.md`](docs/agents/workflow.md): ciclo de tarea, ramas, evidencia, revisión y handoff;
- [`docs/agents/roles.md`](docs/agents/roles.md): roles y límites de decisión;
- [`docs/agents/backlog.md`](docs/agents/backlog.md): cola local de arranque de Fase 0.
- [`docs/tivimate-reference.md`](docs/tivimate-reference.md): cómo estudiar TiviMate, qué se puede usar y cómo se registra la paridad.

`CLAUDE.md`, `GEMINI.md`, `.cursor/rules/` y `.github/copilot-instructions.md` son punteros a `AGENTS.md`. No se delega en ellos una copia de las reglas.

## Qué hay ya en el repositorio

| Pieza | Estado |
|---|---|
| [`crates/tivirust-core`](crates/tivirust-core) | Modelo de dominio mínimo, sin I/O ni dependencias de Android |
| [`crates/tivirust-m3u`](crates/tivirust-m3u) | Parser de listas M3U/M3U8 extendidas con pruebas y fixtures sintéticos |
| [Documentación](docs) | Alcance, arquitectura, hoja de ruta, clean-room, spec visual, desarrollo, pruebas, planes y ADRs 0001–0007 |
| [Decisiones del owner](docs/decisions/) | Decisiones de la ola 2 y de continuación (2026-12-25): datos, privacidad, gobernanza, sistema visual, reproducción, ADR-0007, TV real y ruleset |
| [Plan de Fase 1 y runbook TV](docs/plans/) | [Plan de Fase 1](docs/plans/phase-1.md) (sin fechas; issues bloqueadas hasta el gate) y [runbook de validación en TV real](docs/plans/tv-real-validation.md) (D01–D03, AG-011 #29) |
| [Evidencia de spikes](docs/spikes/) | Anexos de persistencia, shell de UI, guía a escala, playback Media3, FFI y empaquetado/SBOM del APK |
| [Spikes y prototipos](spikes/README.md) | Persistencia en escritorio, Compose for TV y demo NSH, harness Media3, apps JNI/UniFFI y APK reproducible; **no son producto ni se distribuyen** |
| [Datos sintéticos](tools/fixtures/README.md) | 26 escenarios de stream, guía de 3.000 canales / 50.000 programas y fixtures M3U/Xtream; guía de pruebas en [docs/testing.md](docs/testing.md) |
| [Operación con agentes](docs/agents) | `AGENTS.md`, workflow, roles, backlog, estado y plantillas |
| [CI y plantillas](.github) | Jobs de formato, Clippy, tests, rustdoc, check-docs, DCO, secret scanning y SBOM; ruleset `Proteger main` activo (PR + 4 checks requeridos, 0 aprobaciones obligatorias); plantillas y Dependabot |
| [Scripts](scripts/README.md) | Calidad, comprobación de documentación, DCO, secret scanning y sus pruebas |
| Gobernanza | Licencia GPL-3.0-or-later, DCO, código de conducta y política de seguridad |
| [Cumplimiento y cadena de suministro](docs/compliance/README.md) | Revisión de licencias, procedencia, gobernanza, privacidad y SBOM (issue #8), con límites y decisiones de la ola 2 y la continuación |

**Todavía no existe producto:** app Android/APK instalable, release, firma de release, reproductor Media3 de producto, UI de producto, parser XMLTV, cliente Xtream, base de datos de producto ni DVR. La especificación visual está aprobada para Fase 1 y hay prototipos, pero no sistema de diseño implementado en producto. Los spikes de `spikes/` son evidencia de Fase 0 **no distribuida** (sin APK, `.so`, capturas, medios ni datasets versionados; el único JAR versionado es el `gradle-wrapper.jar` build-only del prototipo Compose): no son la app ni una release. La app Android se creará en Fase 1, una vez cerrado el gate de Fase 0 (AG-010); la sesión de validación en TV real (#29, AG-011) ya se ejecutó el 2026-12-26 con recomendación **HOLD** ([informe](docs/spikes/tv-real-2026-12-26.md)); el siguiente hito es la decisión AG-010/owner. Hasta entonces [`apps/android-tv`](apps/android-tv/README.md) queda reservado.

## Empezar en local

Requisitos: Git, [Rust](https://rustup.rs) y Python 3 (para `scripts/check-docs.py`). El repositorio fija la toolchain en [`rust-toolchain.toml`](rust-toolchain.toml) (Rust 1.98.1 con `rustfmt` y `clippy`).

```bash
git clone https://github.com/skttbv/TiviRust.git
cd TiviRust

rustup show
./scripts/check.sh
python3 scripts/check-docs.py
```

Si prefieres ejecutar los pasos a mano (o si `cargo` no está en tu `PATH`, caso que el script resuelve):

```bash
python3 scripts/check-docs.py
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --all-features --locked -- -D warnings
cargo test --workspace --all-targets --all-features --locked
cargo test --workspace --doc --all-features --locked
RUSTDOCFLAGS="-D warnings" cargo doc --workspace --no-deps --locked
```

El host Android necesitará además JDK, Android SDK/NDK y la integración Rust↔Kotlin, que se incorporarán en Fase 1. La guía completa está en [docs/development.md](docs/development.md).

Los spikes de Fase 0 tienen toolchain y comandos propios (JDK 21, Android SDK 35/NDK, Gradle 8.9, ffmpeg/ffprobe 8.0.1, etc.): consulta [`spikes/README.md`](spikes/README.md) y el README de cada spike. No forman parte del workspace Cargo raíz, del SBOM raíz ni de `./scripts/check.sh`.

## Estructura

```text
.
├── crates/
│   ├── tivirust-core/      Dominio puro y tipos compartidos (empieza aquí)
│   └── tivirust-m3u/       Adaptador M3U/M3U8 → dominio
├── apps/
│   └── android-tv/         Reservado para el host Compose for TV de Fase 1 (sin app aún)
├── spikes/
│   ├── README.md           Índice de los spikes de Fase 0 (no producto)
│   ├── persistence/        Spike de SQLite/AES-256-GCM en escritorio
│   ├── ui-shell/           Prototipo Compose for TV y demo NSH
│   ├── playback/           Harness Media3 de reproducción
│   ├── ffi/                Apps mínimas JNI manual y UniFFI
│   └── packaging/          APK reproducible por ABI + firma de desarrollo + SBOM
├── tools/
│   ├── fixtures/           Datos sintéticos: streams, guía 3.000/50.000 y fuentes
│   └── sbom/               SBOM del workspace y del APK del spike
├── scripts/                Calidad, documentación, DCO y secret scanning
├── docs/
│   ├── adr/                Decisiones de arquitectura
│   ├── agents/             Manual de operación con agentes
│   ├── architecture.md     Límites, puertos, datos y reproducción
│   ├── clean-room.md       Clean-room de expresión y procedencia
│   ├── compliance/         Licencias, gobernanza, privacidad y SBOM
│   ├── decisions/          Decisiones del owner (ola 2 y continuación, 2026-12-25)
│   ├── design/             Contraste, auditoría de referencia, wireframes y QA visual
│   ├── development.md      Entorno, calidad, pruebas y flujo de trabajo
│   ├── plans/              Plan de Fase 1 y runbook de validación en TV real
│   ├── product-brief.md    Visión, principios y alcance del MVP
│   ├── roadmap.md          Fases, criterios de salida y siguientes pasos
│   ├── spikes/             Evidencia de los spikes de Fase 0
│   ├── testing.md          Datos sintéticos, matriz de dispositivos y evidencia
│   ├── tivimate-reference.md  TiviMate como referencia: fuentes, método y paridad
│   └── visual-spec.md      Objetivo visual, tokens, foco, movimiento y QA
├── .github/                CI, plantillas, Dependabot y CODEOWNERS
├── AGENTS.md               Manual operativo de agentes (entrada obligatoria)
├── CHANGELOG.md            Cambios notables (Keep a Changelog)
├── CONTRIBUTING.md         Cómo proponer y enviar cambios
├── DCO                     Developer Certificate of Origin 1.1
├── SECURITY.md             Cómo reportar una vulnerabilidad
└── LICENSE                 GPL-3.0-or-later
```

## Hoja de ruta en una mirada

| Fase | Resultado | Estado |
|---|---|---|
| **0 · Fundaciones y PoC** | Stack validado, decisiones cerradas y base reproducible | **En curso** |
| **1 · MVP publicable** | M3U/Xtream, EPG, guía, directo, favoritos/historial, búsqueda y UI de TV; es/en; Android 9–15 | Planificado |
| **2 · v1 recortada** | VOD/series, catch-up, grabar ahora, PiP/multiview, parental, backup y 4–6 idiomas | Planificado |
| **3 · v1 núcleo** | DVR programado/recurrente, timeshift, recordatorios, Stalker, integraciones principales | Planificado |
| **4 · Casi 1:1 funcional** | Trakt, OpenSubtitles, SMB, voz, cast, 32 idiomas, Android 7+ y móvil/tablet | Exploratorio |
| **5 · Casi 1:1 visual** | Alta fidelidad visual con identidad propia, foco D-pad, movimiento, Phosphor/Roboto y QA visual | Exploratorio |

Las fases y sus criterios de *go/no-go* están en [docs/roadmap.md](docs/roadmap.md); el trabajo accionable vive en [Issues](https://github.com/skttbv/TiviRust/issues) y [Milestones](https://github.com/skttbv/TiviRust/milestones).

A 2026-12-26 el gate de Fase 0 **no está cerrado** y la recomendación de la sesión de TV real es **HOLD**. D02 (NVIDIA Shield) tiene smoke 20/20 A/V y 6/6 error/recuperación, y la guía 3.000/50.000 es funcional con mando físico en prototipo debug; **el 18/20 a 1 h NO está demostrado** (0 ejecuciones válidas; intentos invalidados por suspensión del host, borde live y parada del owner). D01 (TCL, gama media/32 bits) falla al arrancar la guía por OOM (P1), la accesibilidad (TalkBack/escala/RTL) no cumple y D01 no es apta para el 18/20. El siguiente hito es la decisión de AG-010/owner sobre el informe ([tv-real-2026-12-26.md](docs/spikes/tv-real-2026-12-26.md), AG-011 [#29](https://github.com/skttbv/TiviRust/issues/29)); el [plan de Fase 1](docs/plans/phase-1.md) y las issues #30–#37, #9 y #11–#14 quedan bloqueadas hasta el cierre del gate (AG-010). El detalle por criterio está en el «Estado del gate» de [docs/roadmap.md](docs/roadmap.md). DVR y PiP quedan fuera del MVP y su validación se pospone a Fase 2 (PiP/multiview) y Fase 3 (DVR).

## Cumplimiento, licencias y cadena de suministro

La revisión de Fase 0 (issue #8), actualizada con las decisiones de la ola 2 y la continuación, documenta las licencias, la procedencia y la cadena de suministro. Es una revisión de ingeniería documentada, **no un dictamen legal ni una afirmación de cumplimiento absoluto**; la revisión legal profesional sigue pendiente del owner y la aprobación de avisos/`NOTICE` y la firma de release quedan para antes de la primera release. El ruleset `Proteger main` quedó **configurado el 2026-12-25** (decisión CONT-06): exige pull request y los checks requeridos `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; mantiene `deletion`, `non_fast_forward` y `required_linear_history`; tiene 0 aprobaciones obligatorias porque hay un único maintainer y GitHub no permite autoaprobar, y la revisión independiente sigue siendo requisito de proceso (se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos); no hay actores de bypass y el owner puede modificar el ruleset. La ola 2 añade los jobs de CI `DCO`, `Secret scanning` y `SBOM` y el SBOM del APK del spike en perfil propio; no hay APK ni SBOM de producto ni release.

- [Cumplimiento y cadena de suministro](docs/compliance/README.md) — propósito, alcance, método, hallazgos, decisiones del owner y límites.
- [Inventario de dependencias y licencias](docs/compliance/dependency-inventory.md) — qué hay hoy y qué está planificado, con fuentes y compatibilidad con GPL-3.0-or-later.
- [Revisión de gobernanza y procedencia](docs/compliance/governance-review.md) — clean-room, DCO, plantillas, avisos y política de assets.
- [Registro de riesgos de privacidad](docs/compliance/privacy-risk-register.md) — credenciales, backups y logs a alto nivel.
- [Avisos de terceros](docs/compliance/third-party-notices.md) — registro oficial y obligaciones al incorporar componentes o assets.
- [Registro de assets](docs/compliance/asset-register.md) — registro oficial para la procedencia de iconos, fuentes y recursos propios o de terceros.
- [SBOM inicial](docs/compliance/sbom/README.md) — formato, regeneración reproducible, validación y limitaciones del SBOM del workspace.
- [SBOM del APK del spike](docs/compliance/sbom/APK-SBOM.md) — perfil propio, artefactos y límites; el SBOM raíz no cambia.
- [Decisiones del owner de la ola 2 (2026-12-25)](docs/decisions/2026-12-25-wave-2.md) — datos, privacidad, gobernanza, sistema visual y criterio de reproducción.
- [Decisiones de continuación (2026-12-25)](docs/decisions/2026-12-25-continuacion-fase-0.md) — ADR-0007 aceptado, TV real, documentación owner-only, ruleset `Proteger main` e higiene de issues.
- [Plan de Fase 1](docs/plans/phase-1.md), [runbook de validación en TV real](docs/plans/tv-real-validation.md) y [resultados de la sesión TV real 2026-12-26](docs/spikes/tv-real-2026-12-26.md) — planificación del MVP, protocolo y evidencia de D01/D02 (recomendación HOLD; gate abierto).
- [Scripts de calidad y gobernanza](scripts/README.md) — DCO, secret scanning, SBOM en CI, ruleset y sus límites.

## Contribuir

Antes de abrir un issue o un PR, lee [`AGENTS.md`](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md), [docs/clean-room.md](docs/clean-room.md), [docs/tivimate-reference.md](docs/tivimate-reference.md) y el [código de conducta](CODE_OF_CONDUCT.md). Si trabajas con un agente, este debe seguir [docs/agents/workflow.md](docs/agents/workflow.md). Los commits deben ir firmados con `git commit -s` (DCO). No publiques listas reales, URLs con credenciales, capturas con datos personales ni material de terceros que se incorpore sin licencia.

Si añades dependencias, assets de terceros o cambias `Cargo.toml`/`Cargo.lock`, revisa antes [docs/compliance/README.md](docs/compliance/README.md): el inventario y los avisos deben actualizarse y el SBOM regenerarse.

El ruleset `Proteger main` exige un pull request y los cuatro checks requeridos antes de entrar en `main`; no hay push directo y la historia es lineal (squash o rebase). No exige aprobaciones formales porque hay un único maintainer, pero la revisión independiente sigue siendo un requisito de proceso (ver [docs/agents/workflow.md](docs/agents/workflow.md) y [scripts/README.md](scripts/README.md)).

Los cambios en `scripts/check-*.py`, `scripts/tests/**` o `.github/workflows/**` requieren revisión específica e independiente: el gate es auto-referencial (ver [scripts/README.md](scripts/README.md)).

¿Has encontrado un problema de seguridad? No abras un issue público: sigue [SECURITY.md](SECURITY.md).

## Licencia, marca y aviso legal

- El código de este repositorio se distribuye bajo **GNU GPL v3.0 o posterior** (`GPL-3.0-or-later`); consulta [LICENSE](LICENSE). Las contribuciones se aceptan bajo la misma licencia y con DCO.
- **TiviRust es un nombre de trabajo** y puede cambiar antes de una release pública. El proyecto no está afiliado ni patrocinado por Armobsoft FZE. «TiviMate» se menciona únicamente de forma descriptiva; no se incorporan como assets su logo, icono, paquete ni recursos.
- TiviRust es un reproductor neutral: no incluye, vende ni facilita listas, contenido ni acceso a servicios de terceros. Cada usuario es responsable de usar fuentes legales y de cumplir sus términos.
- Fuera de alcance por diseño: cuentas, activación de dispositivos, billing, sincronización en nube, telemetría, publicidad, bypass de licencias o anti-tamper y DRM circumvention.

La documentación está en español y el código, los identificadores y el rustdoc en inglés. Las traducciones de la documentación son bienvenidas.
