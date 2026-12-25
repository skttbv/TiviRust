# Instrucciones para GitHub Copilot

`AGENTS.md` es el manual canónico del repositorio. Antes de sugerir o cambiar nada:

- Lee `AGENTS.md` y `docs/agents/workflow.md`.
- Sigue las reglas de clean-room de expresión y alcance: TiviMate es la referencia y la app y su material de trabajo están a disposición; no copies código, assets, textos, iconos, fuentes ni marca. No leas informes internos ni análisis de costes. Sin cuentas, billing, nube ni telemetría.
- Respeta la arquitectura Rust-first y la shell de UI decidida para Fase 1 en ADR-0002 (Compose for TV; aceptación condicionada a validación en TV real).
- Los cambios necesitan tests, `./scripts/check.sh`, `python3 scripts/check-docs.py`, commits DCO y revisión independiente.

No dupliques reglas aquí; si cambian, se actualiza `AGENTS.md`.
