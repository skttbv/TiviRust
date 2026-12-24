# Plantilla de handoff de agente

Pega esto en la issue/PR al terminar, pausar o bloquear una tarea. Después actualiza [`status.md`](status.md).

```markdown
## Handoff — AG-XXX

**Estado:** done / partial / blocked
**Agente y rol:** ...
**Rama / PR:** ...
**Fecha:** YYYY-MM-DD

### Qué cambió
- ...
- Archivos/crates relevantes: ...

### Evidencia ejecutada
- `./scripts/check.sh` → resultado
- `python3 scripts/check-docs.py` → resultado
- Pruebas en dispositivo: modelo, Android, ABI, duración, resultado
- Mediciones / capturas sintéticas / logs saneados: ruta o enlace

### No verificado / limitaciones
- ...

### Decisiones y riesgos
- ADR o issue abierta: ...
- Riesgos conocidos / deuda: ...

### Siguiente paso concreto
- Quién debe hacer qué; tarea o dependencia.

### Handoff de datos
- ¿Hay fixtures, semillas o datos sintéticos que usar? ...
- ¿Algo que el siguiente agente deba saber para no repetir trabajo? ...
```

## Reglas

- No pegues secretos, URLs con credenciales, tokens ni datos personales.
- No digas «listo» si no lo está: `partial` y `blocked` son estados válidos.
- Si hay un fallo de seguridad o procedencia, no lo detailles en público: usa el canal privado de `SECURITY.md`/`clean-room.md`.
