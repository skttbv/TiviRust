# Plantilla de tarea para agente

Copia esta plantilla en la issue (o en un fichero de tarea si el Lead lo pide). Sé concreto: una tarea debe poder resolverse en un PR pequeño y verificable.

```markdown
## ID y título
AG-XXX · Título breve, en imperativo

## Fase y prioridad
Fase 0 · Prioridad: P0/P1/P2

## Rol propuesto
Implementador Rust / Android-Media3 / UI-Visual / QA / Docs

## Contexto
Qué problema resuelve, por qué importa ahora y qué decisión desbloquea.
Enlaces a docs, ADR, estándares públicos y, si aplica, la pantalla/flujo de referencia TiviMate. No enlaces informes internos.

## Referencia TiviMate y paridad
Aplica a tareas de producto, UX, visual, datos o comportamiento. Pantalla, flujo o regla de referencia; fuente (app, APK mod, decompilado, captura); paridad esperada y desviaciones intencionadas. Si no aplica, dilo.

## Alcance
- ...
- ...

## Fuera de alcance
- ...

## Dependencias
- Tarea/issue/ADR: ...
- Dispositivo o acceso necesario: ...

## Write scope
Rutas/crates que se van a tocar. Si se amplía, actualizar antes de editar.

## Criterios de aceptación
- [ ] ...
- [ ] ...

## Verificación
- [ ] `./scripts/check.sh`
- [ ] `python3 scripts/check-docs.py`
- [ ] Prueba en dispositivo/emulador (modelo, Android, ABI, resultado)
- [ ] Evidencia/mediciones adjuntas

## Clean-room, datos y seguridad
- Material de origen permitido: estándares, docs públicas, repo, librerías con licencia y la referencia TiviMate (app, APK mod, decompilados, capturas).
- Referencia TiviMate consultada y paridad esperada: ...
- ¿Hay algún riesgo de procedencia, datos personales o secretos? No / explicar.
- ¿Se usan fixtures sintéticos? Sí / explicar.

## Riesgos y preguntas abiertas
- ...

## Handoff esperado
Qué debe quedar en la rama/PR, en docs/ADR y en docs/agents/status.md.
```

## Reglas para una tarea aceptable

- Un resultado observable y comprobable; no «investigar» sin pregunta ni timebox.
- Sin solapamiento de write scope con otra tarea activa.
- Sin decisiones de alcance/licencia/arquitectura escondidas: si las hay, ADR o aprobación del owner.
- Sin copiar expresión propietaria (código, assets, textos, iconos, fuentes ni marca), sin listas reales ni credenciales. Consultar la referencia TiviMate no es copiarla.
- Si requiere hardware, se dice **antes** de reclamarla.
