# Operación con agentes de IA

TiviRust está pensado para ser desarrollado por agentes de IA, con el owner en las decisiones irreversibles. Este directorio es el manual de operación; el punto de entrada obligatorio es [`AGENTS.md`](../../AGENTS.md).

| Documento | Para qué |
|---|---|
| [`AGENTS.md`](../../AGENTS.md) | Reglas no negociables, mapa del repo, comandos y Definition of Done |
| [`../tivimate-reference.md`](../tivimate-reference.md) | TiviMate como referencia: fuentes permitidas, límites, método y evidencia de paridad |
| [`workflow.md`](workflow.md) | Ciclo de tarea, ramas, commits, evidencia, revisión y handoff |
| [`roles.md`](roles.md) | Roles, autoridad y límites de autonomía |
| [`backlog.md`](backlog.md) | Cola local de arranque para Fase 0 |
| [`status.md`](status.md) | Estado vivo de la fase y tareas en curso |
| [`task-template.md`](task-template.md) | Plantilla para definir una tarea |
| [`handoff-template.md`](handoff-template.md) | Plantilla para cerrar o pausar una tarea |

## Arranque en 60 segundos

```bash
git status
./scripts/check.sh
python3 scripts/check-docs.py
```

Después lee, por este orden:

1. [`AGENTS.md`](../../AGENTS.md) — reglas.
2. [`status.md`](status.md) — estado real.
3. La tarea/issue asignada y su fase en [`../roadmap.md`](../roadmap.md).
4. [`../tivimate-reference.md`](../tivimate-reference.md) — cómo usar la referencia TiviMate y qué evidencia dejar.
5. [`../product-brief.md`](../product-brief.md), [`../architecture.md`](../architecture.md), [`../clean-room.md`](../clean-room.md), [`../visual-spec.md`](../visual-spec.md) y [`../development.md`](../development.md) según el área.
6. [`workflow.md`](workflow.md) antes de escribir código.

## La regla que resume todo

**TiviMate es la referencia; su expresión no se copia.** La app y su material de trabajo están disponibles para obtener información y reproducir comportamiento y acabado. No copies código, assets, iconos, fuentes, textos, animaciones ni marca; la implementación, el copy y los assets son propios. Los informes internos y análisis de costes siguen fuera del clean-room y no se leen. El origen de cada línea y cada asset debe poder explicarse.

## Nota para herramientas

`CLAUDE.md`, `GEMINI.md`, `.cursor/rules/00-agents.mdc` y `.github/copilot-instructions.md` son punteros para que cada herramienta encuentre `AGENTS.md`. No dupliques reglas en ellos: si cambia algo, cambia `AGENTS.md`/`docs/agents/`.

## Relación con el resto de la documentación

- Producto: [`../product-brief.md`](../product-brief.md), [`../roadmap.md`](../roadmap.md).
- Arquitectura: [`../architecture.md`](../architecture.md), [`../adr/`](../adr/).
- Procedencia: [`../clean-room.md`](../clean-room.md).
- Referencia: [`../tivimate-reference.md`](../tivimate-reference.md), [ADR-0005](../adr/0005-tivimate-as-primary-reference.md).
- Desarrollo: [`../development.md`](../development.md).
- Visual: [`../visual-spec.md`](../visual-spec.md).
- Contribución general: [`../../CONTRIBUTING.md`](../../CONTRIBUTING.md).
