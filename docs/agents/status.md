# Estado para agentes

**Última actualización:** 2026-12-24 · **Fase:** 0 — Fundaciones y PoC · **Estado:** en curso

> Este es el estado operativo de una página. Cualquier agente que termine o pause una tarea debe actualizarlo con la fecha, el estado real y el siguiente paso. No es un histórico: el detalle vive en issues/PRs y en `CHANGELOG.md`.

## Resumen

- **Repo:** TiviRust, workspace Rust con `tivirust-core` y `tivirust-m3u`, documentación, CI y gobernanza. **No hay app Android/APK propio ni UI todavía.**
- **Último hito:** manual de agentes, `docs/visual-spec.md` y ADR-0004 + **TiviMate como referencia**: clean-room de expresión, guía `docs/tivimate-reference.md`, ADR-0005 y ruta local autorizada `local/reference/tivimate/` (APK mod, decompilados y capturas).
- **Agentes activos:** ninguno. La cola de arranque está en [`backlog.md`](backlog.md).
- **Siguiente ola recomendada:** AG-008 ([#10](https://github.com/skttbv/TiviRust/issues/10)), AG-007 ([#18](https://github.com/skttbv/TiviRust/issues/18)), AG-001 ([#1](https://github.com/skttbv/TiviRust/issues/1)), AG-002 ([#2](https://github.com/skttbv/TiviRust/issues/2)), AG-003 ([#17](https://github.com/skttbv/TiviRust/issues/17)). Las tareas que requieren TV real deben coordinarse con el owner.

## Hecho en Fase 0

- [x] Licencia GPL-3.0-or-later, DCO, código de conducta, política de seguridad, CODEOWNERS.
- [x] `tivirust-core` (dominio sin I/O) y `tivirust-m3u` (parser M3U/M3U8) con tests y fixtures sintéticos.
- [x] CI de formato, Clippy, tests, doctests, rustdoc, `check-docs.py` y dependencias fijadas (`Cargo.lock`).
- [x] Documentación: producto, arquitectura, roadmap, clean-room, desarrollo y ADRs 0001–0005.
- [x] Operación con agentes: `AGENTS.md`, workflow, roles, backlog, plantillas y este estado.
- [x] TiviMate como referencia: app, APK mod y decompilados permitidos para obtener información; ruta local autorizada en `local/reference/tivimate/` (APK mod 6.0.0, decompilados y capturas); clean-room de expresión y evidencia de paridad en el flujo de agentes.
- [x] Mapeo de la cola AG-001…AG-010 a Issues y Milestones de GitHub; decisiones de owner aplicadas y flecos de la revisión cerrados.
- [ ] Cerrar el resto de la cola de Fase 0 (ver [`roadmap.md`](../roadmap.md)).

## En curso

Nada asignado todavía. Si reclamas una tarea, escribe aquí una línea:

```text
- <ID> · <título> · <agente> · <rama> · <estado> · <siguiente paso>
```

## Bloqueos y decisiones abiertas

| Tema | Estado | Dónde se decide |
|---|---|---|
| Shell de UI: NSH vs Compose for TV | Pendiente de spike (AG-001) | [ADR-0002](../adr/0002-ui-shell-spike.md) |
| Frontera Rust↔Kotlin: JNI/UniFFI | Pendiente de spike (AG-003) | ADR nuevo |
| Persistencia y cifrado de credenciales | Pendiente de ADR (AG-007) | ADR nuevo |
| Identidad visual y tokens concretos | Base en [`visual-spec.md`](../visual-spec.md); completar (AG-008) | `docs/visual-spec.md` + revisión del owner |
| Marca y nombre de paquete | Abierta | Antes de la primera release pública |
| Acceso a TV real y emuladores | Depende del owner | Coordinación con el owner |
| Empaquetado, firma y SBOM | Bloqueado por AG-002/AG-003 | AG-006 / ADR futuro |

## Cómo actualizar este archivo

1. Al **empezar** una tarea: añádela a «En curso» con tu nombre/ID/rama y el siguiente paso.
2. Al **terminar** o pausar: muévela al final de «Hecho» (sin borrar el histórico de la fase) o a «Bloqueos» con el motivo concreto. Actualiza la tabla de bloqueos si cambia una decisión.
3. No pegues secretos, URLs de proveedores, tokens ni datos personales.
4. Cambios de este archivo van en el mismo PR que la tarea o en un PR de documentación; no lo edites por fuera del flujo.
