# Instrucciones para GitHub Copilot

`AGENTS.md` es el manual canónico del repositorio. Antes de sugerir o cambiar nada:

- Lee `AGENTS.md` y `docs/agents/workflow.md`.
- Sigue las reglas de clean-room y alcance: sin copiar código, assets, textos ni recursos de TiviMate/`TivimateMod`/Patina; sin leer `INFORME_*.md` ni `docs/internal/`; sin cuentas, billing, nube ni telemetría.
- Respeta la arquitectura Rust-first y la shell de UI pendiente de ADR-0002.
- Los cambios necesitan tests, `./scripts/check.sh`, `python3 scripts/check-docs.py`, commits DCO y revisión independiente.

No dupliques reglas aquí; si cambian, se actualiza `AGENTS.md`.
