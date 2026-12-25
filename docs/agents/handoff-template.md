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
- DCO: todos los commits de la rama llevan `Signed-off-by` (sí/no); `Assisted-by:` si aplica

### Referencia TiviMate y paridad
- Referencia consultada (pantalla/flujo y fuente): ...
- Paridad reproducida y desviaciones intencionadas: ...
- Evidencia de comparación / QA visual: ...

### Licencias, SBOM y privacidad
- Dependencias/assets de terceros añadidos: licencia, fuente, atribución y compatibilidad con GPL-3.0-or-later (o «no aplica»).
- SBOM regenerado y validado: comando y resultado (o «no aplica»); ver `docs/compliance/sbom/README.md`.
- Avisos actualizados en `docs/compliance/third-party-notices.md` (o «no aplica»).
- Riesgos nuevos o cambios en `docs/compliance/privacy-risk-register.md` (o «no aplica»).
- Revisión legal o decisión del owner pendiente: ...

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
- No pegues smali/Java, ficheros de recursos ni cadenas de TiviMate; describe la referencia y adjunta capturas de comparación si aportan.
- Si la tarea no toca producto, UX, visual, datos ni comportamiento, indica «No aplica» en referencia y paridad; si consultaste TiviMate igualmente, deja constancia de qué y para qué.
- Si el cambio toca dependencias, assets, privacidad o gobernanza, indica licencias, SBOM, avisos y riesgos; si no aplica, dilo.
- No digas «listo» si no lo está: `partial` y `blocked` son estados válidos.
- Si hay un fallo de seguridad o procedencia, no lo detailles en público: usa el canal privado de `SECURITY.md`/`clean-room.md`.
