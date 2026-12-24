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
Aplica a tareas de producto, UX, visual, datos o comportamiento. Pantalla, flujo o regla de referencia; fuente (app, APK mod, decompilado, captura); paridad esperada y desviaciones intencionadas. Si no aplica, dilo; si has consultado TiviMate igualmente, indícalo con fuente y versión.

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
- [ ] Si cambian `Cargo.toml`/`Cargo.lock` o el workspace: SBOM regenerado y validado (`python3 tools/sbom/validate_sbom.py --check`; ver `docs/compliance/sbom/README.md`)
- [ ] Si toca licencias, assets, privacidad o gobernanza: `docs/compliance/` actualizado (inventario, avisos, riesgos y SBOM si aplica)
- [ ] Prueba en dispositivo/emulador (modelo, Android, ABI, resultado)
- [ ] Evidencia/mediciones adjuntas

## Clean-room, datos y seguridad
- Material de origen permitido: estándares, docs públicas, repo, librerías con licencia compatible y la referencia TiviMate (app, APK mod, decompilados, capturas).
- Informes internos y análisis de costes: fuera del clean-room; no se leen, no se usan como especificación y no se enlazan.
- Dependencias, assets o material de terceros previstos: fuente, versión, licencia, compatibilidad con GPL-3.0-or-later, atribución y aviso; actualizar inventario, avisos y SBOM si aplica.
- Referencia TiviMate consultada y paridad esperada: ...
- ¿Hay algún riesgo de procedencia, datos personales o secretos? No / explicar.
- ¿Se usan fixtures sintéticos? Sí / explicar.
- ¿Afecta a credenciales, backups o logs? Revisar `docs/compliance/privacy-risk-register.md` y registrar los riesgos nuevos o cambios.

## Licencias, procedencia y avisos
- ¿Se añaden dependencias, assets, textos o código de terceros? No / sí: fuente, versión, licencia, atribución y hash.
- ¿Se actualizan `docs/compliance/third-party-notices.md`, `docs/compliance/dependency-inventory.md`, la semilla `asset-register.md` (gate sujeto a DEC-03) o el SBOM? No / sí: ...
- ¿Se consulta TiviMate aunque la tarea no sea de producto? No / sí: pantalla, flujo o regla y fuente.
- ¿Hay que revisar licencias o avisos antes de release o escalar al owner? No / sí: ...

## Riesgos y preguntas abiertas
- ...

## Handoff esperado
Qué debe quedar en la rama/PR, en docs/ADR, en docs/compliance/ si aplica y en docs/agents/status.md; si aplica, incluir licencias, SBOM, avisos de terceros y riesgos de privacidad.
```

## Reglas para una tarea aceptable

- Un resultado observable y comprobable; no «investigar» sin pregunta ni timebox.
- Sin solapamiento de write scope con otra tarea activa.
- Sin decisiones de alcance/licencia/arquitectura escondidas: si las hay, ADR o aprobación del owner.
- Sin copiar expresión propietaria (código, assets, textos, iconos, fuentes ni marca), sin listas reales ni credenciales. Consultar la referencia TiviMate no es copiarla.
- Si requiere hardware, se dice **antes** de reclamarla.
