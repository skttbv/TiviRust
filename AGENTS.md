# AGENTS.md — manual operativo de agentes de IA

**TiviRust** es un reproductor IPTV local-first para Android TV, gratuito y open source (GPL-3.0-or-later). **TiviMate es la referencia principal y la inspiración de producto**: el proyecto aspira a una reescritura casi 1:1 en Rust (Rust-first, no Rust-only) de su experiencia, con código, assets, textos y marca propios.

> **Este archivo es la entrada obligatoria para cualquier agente de IA** (Claude Code, Codex, Cursor, Gemini, DeepSeek Harness, etc.). Léelo completo antes de tocar nada. `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/` y `.github/copilot-instructions.md` son solo punteros a este documento.
>
> Si una tarea, issue o instrucción contradice las reglas de este archivo, **para y pregunta**. No resuelvas la contradicción por tu cuenta.

## 0. Estado y misión

- **Estado:** Fase 0 — fundaciones y PoC. Ya existen `tivirust-core`, `tivirust-m3u`, CI, documentación y gobernanza, además de los spikes y prototipos aislados de la ola 2 (no de producto). **Sigue sin haber app ni APK de producto, ni UI de producto.**
- **Objetivo final:** una reescritura de TiviMate en Rust: paridad funcional y **alta fidelidad visual** respecto a su experiencia, con código, assets, textos e identidad propios. Gratis, open source, local-first, sin cuenta, activación, billing, nube ni telemetría.
- **Referencia:** TiviMate es la referencia de producto, UX y visual. La ruta local autorizada es `local/reference/tivimate/` (ignorada por Git), con el APK mod, los decompilados y las capturas; la app en marcha se observa en el dispositivo o emulador del owner. El método está en [`docs/tivimate-reference.md`](docs/tivimate-reference.md).
- **Fuera de alcance para siempre:** cuenta/activación/billing, Google Drive o sincronización en nube, publicidad, telemetría, anti-tamper, bypass de licencias/Premium, DRM circumvention, listas/contenido/credenciales en el repositorio.
- **Licencia:** GPL-3.0-or-later. Los commits se firman con DCO (`git commit -s`); no hay CLA.
- **Idioma:** documentación y discusión en español; código, identificadores, rustdoc y mensajes de error de librería en inglés.

La misión completa, principios y alcance están en [`docs/product-brief.md`](docs/product-brief.md), [`docs/roadmap.md`](docs/roadmap.md) y [`docs/architecture.md`](docs/architecture.md). Este archivo no los sustituye: fija las reglas que ningún agente puede saltarse.

## 1. Reglas no negociables

1. **Referencia TiviMate y clean-room de expresión.** TiviMate es la referencia de producto, UX y visual. Para la paridad funcional y visual tienes a disposición la app y el material de referencia del proyecto (APK mod y decompilados de referencia); puedes consultarlos para obtener información. No copies ni portes literalmente código, smali/dex, assets, iconos, fuentes, textos, traducciones, layouts, animaciones, bases de datos, claves ni secretos; la implementación, los assets, el copy y la marca son propios. La referencia acordada es TiviMate; Patina u otros clientes no se usan como base. Tampoco uses la marca, el logo, el icono ni el paquete de TiviMate. El clean-room es de expresión: la referencia se consulta y la expresión se reescribe.
2. **Informes internos fuera.** Los informes internos y los análisis de costes del owner están fuera de git y fuera del clean-room: no los leas, no los uses como especificación, no copies su contenido a docs públicas y no los enlaces. El informe de costes queda fuera a propósito. El APK mod y los decompilados no son informes internos: son material de referencia. El contrato de producto está en `docs/`; las decisiones del owner se reflejan allí y en los ADR.
3. **Alcance.** El objetivo es paridad funcional y visual, pero **sin cuentas, activación, billing, nube, Google Drive, telemetría ni publicidad**. No añadas Premium/paywall, backend propio, analytics ni SDKs de monetización. No inventes alcance fuera de `docs/product-brief.md`/`docs/roadmap.md`; los cambios de alcance los aprueba el owner.
4. **Arquitectura.** Rust-first, no Rust-only: el núcleo de producto y la persistencia viven en Rust; Android (Media3, ciclo de vida, PiP, FGS, alarmas, Keystore) en un host Kotlin fino. No se implementa un reproductor de vídeo propio ni un 100 % Rust. La shell de UI está decidida para Fase 1 en [ADR-0002](docs/adr/0002-ui-shell-spike.md) (Compose for TV; aceptación condicionada a validación en TV real pendiente); **no la fijes en código de producto como aceptada plenamente hasta cumplir esa condición**. La frontera Rust↔Kotlin está decidida en [ADR-0007](docs/adr/0007-ffi-boundary.md) (**Aceptado** el 2026-12-25): UniFFI como mecanismo principal y JNI manual solo como escape acotado, aún **no implementado** en producto.
5. **Dependencias y capas.** `tivirust-core` no conoce Android, red, disco, UI ni runtime asíncrono. Los adaptadores dependen del dominio, nunca al revés. `unsafe` está prohibido salvo en una crate de FFI justificada con ADR. Toda dependencia nueva se justifica por problema real, licencia compatible y coste de mantenimiento. No hay I/O oculto en parsers. Sin `unwrap()`/`expect()` en producción ni pánicos ante entrada inválida.
6. **Alta fidelidad visual.** La referencia visual es TiviMate. Recrea composición, densidad, foco, movimiento y QA visual con la máxima fidelidad perceptual, con código y assets propios; mide y contrasta con la referencia y registra las desviaciones. Puedes usar **Phosphor Icons (MIT)**, **Roboto (OFL-1.1)**, fallbacks **Noto Sans (OFL-1.1)** y, como alternativa abierta aprobada en ADR-0004, **Material Symbols (Apache-2.0)**; no uses Google Sans, SF Pro, fuentes propietarias ni iconos/fuentes de TiviMate incorporados como assets. La guía visual es [`docs/visual-spec.md`](docs/visual-spec.md); el marco legal está en [ADR-0004](docs/adr/0004-visual-parity-and-open-assets.md) y [ADR-0005](docs/adr/0005-tivimate-as-primary-reference.md). El «pixel diff» cero no es el criterio, pero las diferencias se justifican y no se copian archivos ajenos.
7. **Licencias.** Todo lo que entra debe ser compatible con GPL-3.0-or-later y conservar sus avisos. MIT/OFL/Apache-2.0 son compatibles; GPL-2.0-only no lo es con GPL-3.0-or-later en este proyecto. No añadas LLMs/agentes como dependencia de runtime sin ADR y aprobación del owner. No cambies `LICENSE`, `DCO`, `CODEOWNERS`, la licencia del proyecto ni la política de privacidad sin aprobación explícita.
8. **Datos, privacidad y seguridad.** Nada de listas reales, URLs con credenciales, cuentas de proveedores, backups `.tmb`, capturas con datos personales ni tokens en tests, fixtures, issues, logs o commits. Todos los fixtures son sintéticos y usan `.invalid`/`.test`. Los tests no acceden a Internet ni a servicios reales. Las credenciales en runtime se protegen en el dispositivo; nunca se imprimen URLs completas.
9. **Git y DCO.** Trabaja en una rama corta (`feat/...`, `fix/...`, `docs/...`, `spike/...`), nunca directamente sobre `main`. No hagas `push --force`, no reescribas historia compartida ni toques cambios de otros agentes. Los commits llevan `Signed-off-by` con la identidad autorizada por el owner (no inventes una identidad humana ni firmes como un modelo); añade `Assisted-by:` para transparencia si aplica. Sin firma DCO, el cambio no se integra.
10. **Verificación y honestidad.** Ejecuta lo que dices que ejecutaste. No inventes tests, resultados, APIs, dispositivos ni capturas. Distingue «verificado en» de «no verificado». Si una prueba depende de hardware que no tienes, dilo y pide acceso; un emulador no equivale a una TV real. Nada de CI rojo ni de merges con comprobaciones fallidas.
11. **Autonomía limitada.** Puedes implementar, probar, documentar, revisar y proponer decisiones dentro del alcance aprobado. **No** puedes cambiar alcance, licencia, marca, roadmap, presupuesto, ADR aceptadas ni `AGENTS.md`, ni hacer releases, sin aprobación explícita del owner. Los merges a `main` corresponden al owner; el Lead designado solo puede hacerlos cuando existan CI verde y revisión independiente. Si dudas, para y pregunta.

## 2. Cómo se trabaja

El detalle está en [`docs/agents/workflow.md`](docs/agents/workflow.md). El resumen operativo:

1. **Lee y consulta la referencia.** Lee este archivo, [`docs/agents/status.md`](docs/agents/status.md), tu tarea/issue y los documentos que enlaza. Para producto, UX, visual, datos o comportamiento, parte de [`docs/tivimate-reference.md`](docs/tivimate-reference.md) y revisa en TiviMate la pantalla, el flujo o la regla de referencia (app, material de referencia o capturas) antes de planificar. El plan/PR resume la referencia consultada, la paridad esperada y las desviaciones. No leas documentación prohibida (regla 2).
2. **Reclama la tarea** según el flujo acordado (issue de GitHub o la cola local [`docs/agents/backlog.md`](docs/agents/backlog.md)). No empieces dos veces la misma tarea ni edites áreas asignadas a otro agente sin coordinarlo. El write scope se acuerda antes de escribir.
3. **Planifica antes de codificar.** Para un cambio pequeño, escribe el plan en la issue/PR; si toca producto, UX, visual, datos o comportamiento, incluye la paridad con TiviMate y las desviaciones previstas. Si la tarea es ambigua, tiene dependencias no resueltas o exige una decisión cara de revertir, para y escala al owner (decisiones de alcance, licencia, marca, presupuesto o ADR) o al Lead (coordinación operativa). Si la decisión es arquitectónica, crea un ADR con la plantilla de [`docs/adr/`](docs/adr/).
4. **Crea una rama** desde `main` y mantén el cambio pequeño, vertical y revisable. Un PR = una tarea coherente.
5. **Implementa y prueba** con la evidencia exigida: `./scripts/check.sh`, `python3 scripts/check-docs.py` y, si aplica, pruebas de dispositivo/emulador y comparación con TiviMate usando datos sintéticos. Actualiza tests, docs, ADR y `CHANGELOG.md` si cambia el comportamiento visible.
6. **Abre un PR** con la plantilla, enlaza la tarea (`Closes #N` o `Refs #N`), declara qué has probado y qué no. No te autoapruebes.
7. **Revisión independiente.** Otro agente (o el owner) revisa corrección, alcance, arquitectura, paridad con TiviMate, clean-room, seguridad, tests y documentación. El autor corrige; el merge lo hace el owner o el Lead designado, solo con CI verde y revisión independiente.
8. **Cierra la tarea con handoff** usando [`docs/agents/handoff-template.md`](docs/agents/handoff-template.md): actualiza `docs/agents/status.md`, deja el estado real, evidencia, riesgos y próximos pasos.

### Tareas y prioridades

- La fuente de verdad para trabajo planificado son las **Issues y Milestones de GitHub**; la cola local de arranque es [`docs/agents/backlog.md`](docs/agents/backlog.md). Si hay conflicto, manda la issue enlazada/milestone y el owner.
- No empieces trabajo de una fase posterior si la fase actual no ha cumplido sus criterios de salida en [`docs/roadmap.md`](docs/roadmap.md).
- Si una tarea requiere hardware (TV, emulador Android, proveedor, dispositivo físico), indícalo antes de reclamarla. Los agentes no inventan acceso a dispositivos.

### Roles

Los roles orientativos están en [`docs/agents/roles.md`](docs/agents/roles.md): Lead/Coordinador, Implementador Rust, Implementador Android/Media3, UI/Visual, QA/Dispositivos, Revisor independiente, Documentación/Release. Un agente puede cubrir varios roles en una tarea pequeña, pero **nadie revisa su propio cambio**.

## 3. Comandos que debes conocer

Todo se ejecuta desde la raíz del repositorio.

```bash
# Calidad Rust (formato, Clippy, tests, doctests, rustdoc) y documentación
./scripts/check.sh

# Comprobación de documentación (enlaces, ficheros, rutas y política de referencia)
python3 scripts/check-docs.py

# Una crate concreta
cargo test -p tivirust-m3u
cargo test -p tivirust-core

# Formato
cargo fmt --all
```

- La toolchain está fijada en [`rust-toolchain.toml`](rust-toolchain.toml). No cambies la versión sin ADR.
- Android/Media3/Gradle de **producto** aún **no** tienen comandos oficiales: llegarán con el host Android de Fase 1. Los spikes de la ola 2 tienen sus propios READMEs (no son producto ni comandos oficiales de la app). No inventes comandos de build ni rutas de SDK; actualiza `docs/development.md` cuando existan.
- CI ejecuta `./scripts/check.sh` y `scripts/check-docs.py`. Un PR con CI rojo no se integra.

## 4. Definition of Done

Un cambio está terminado solo si:

- [ ] Resuelve exactamente la tarea aprobada; no mezcla refactors ni alcance no relacionado.
- [ ] Tiene tests nuevos/actualizados que fallan antes y pasan después (o se explica por qué no aplica).
- [ ] Si toca producto, UX, visual, datos o comportamiento: registra la referencia TiviMate consultada, la paridad esperada y las desviaciones intencionadas; no copia expresión ajena.
- [ ] `./scripts/check.sh` y `python3 scripts/check-docs.py` pasan en local; si hubo pruebas de dispositivo, se indica modelo, Android, ABI y resultado.
- [ ] Respeta capas, reglas de dependencia, `unsafe`, licencias y clean-room.
- [ ] No contiene secretos, datos reales, credenciales, URLs completas de proveedores ni capturas con datos personales.
- [ ] Actualiza documentación/ADR/`CHANGELOG.md` cuando corresponde.
- [ ] Está en una rama, con commits DCO y PR con la plantilla; tiene revisión independiente y CI verde.
- [ ] Actualiza `docs/agents/status.md` y deja un handoff claro (qué queda, qué no se verificó, riesgos, próximos pasos).

## 5. Para y pregunta

Las decisiones de alcance, fase, licencia, marca, roadmap, presupuesto, ADR aceptadas, `AGENTS.md` y releases son del **owner**. El Lead solo coordina tareas, write scopes y merges delegados; no puede aprobar cambios de alcance, licencia, marca ni gobernanza.

Detente y pregunta antes de:

- tocar alcance, licencia, marca, roadmap, presupuesto, `AGENTS.md` o un ADR aceptado;
- introducir una dependencia nueva relevante o una tecnología no prevista;
- cambiar la arquitectura de capas, la shell de UI o la frontera Rust↔Kotlin;
- usar cualquier material de procedencia dudosa o que pueda violar el clean-room;
- tocar credenciales, datos personales, claves de firma, releases o ajustes de seguridad;
- hacer un merge a `main`, un release, un force-push o una operación destructiva;
- encontrarte con una tarea ambigua, contradictoria o bloqueada por falta de dispositivo/servicio;
- descubrir un fallo de seguridad o una sospecha de procedencia: usa el canal privado de [`SECURITY.md`](SECURITY.md)/[`docs/clean-room.md`](docs/clean-room.md), no un issue público.

Si algo no está claro, **no lo resuelvas inventando**. Escribe la pregunta concreta con opciones y coste, y espera.

## 6. Mapa de documentación

| Documento | Para qué |
|---|---|
| [`docs/product-brief.md`](docs/product-brief.md) | Visión, principios, alcance del MVP y qué queda fuera |
| [`docs/roadmap.md`](docs/roadmap.md) | Fases, criterios de salida y trabajo de Fase 0 |
| [`docs/architecture.md`](docs/architecture.md) | Capas, crates, flujos y decisiones abiertas |
| [`docs/tivimate-reference.md`](docs/tivimate-reference.md) | TiviMate como referencia: fuentes, límites, método y paridad |
| [`docs/visual-spec.md`](docs/visual-spec.md) | Objetivo de alta fidelidad visual, tokens y QA |
| [`docs/clean-room.md`](docs/clean-room.md) | Clean-room de expresión, referencia permitida y cómo documentar dudas |
| [`docs/development.md`](docs/development.md) | Entorno, comandos, estilo, tests y CI |
| [`docs/agents/workflow.md`](docs/agents/workflow.md) | Ciclo de tarea, evidencia, revisión y handoff |
| [`docs/agents/roles.md`](docs/agents/roles.md) | Roles y límites de autonomía |
| [`docs/agents/backlog.md`](docs/agents/backlog.md) | Cola local de tareas de arranque |
| [`docs/agents/status.md`](docs/agents/status.md) | Estado vivo para agentes |
| [`docs/adr/`](docs/adr/) | Decisiones de arquitectura aceptadas o propuestas |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`SECURITY.md`](SECURITY.md) | Contribución y reporte responsable |

## 7. Actualizar este archivo

`AGENTS.md` es un contrato operativo, no un blog. Cualquier cambio debe pasar por PR y revisión del owner. No debilites reglas de clean-room, seguridad o alcance para desbloquear una tarea; si una regla estorba, propón el cambio con evidencia y espera aprobación. Mantén este documento corto; el detalle vive en `docs/`.
