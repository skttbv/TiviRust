# Flujo de trabajo para agentes

**Estado:** activo · **Última revisión:** 2026-12-24

Este documento desarrolla cómo trabaja un agente en TiviRust. Las reglas que no se negocian están en [`AGENTS.md`](../../AGENTS.md); este archivo explica el día a día. Si algo aquí choca con `AGENTS.md`, manda `AGENTS.md`.

## 1. Principios de trabajo

1. **Una tarea = un cambio pequeño = un PR revisable.** Si no cabe en una sesión razonable o mezcla áreas, divídela.
2. **Evidencia por encima de afirmaciones.** Un test que no se ejecutó no existe. Un dispositivo que no se probó no está verificado.
3. **Contexto limpio.** Un agente no lee código, recursos ni análisis de TiviMate, de `TivimateMod`, de Patina ni de otros clientes. Solo usa este repositorio, estándares y documentación públicas, librerías con licencia compatible y datos sintéticos.
4. **La decisión se documenta.** Si algo es caro de revertir (dependencia, límite entre capas, modelo de datos, build, licencia, seguridad, UI), necesita ADR o decisión del owner.
5. **No se trabaja a ciegas.** Si falta una decisión, un dispositivo o un dato, se para y se pregunta; no se rellena con invenciones.
6. **Un solo escritor por archivo.** Antes de editar, comprueba que nadie más está escribiendo esa ruta. Si hay conflicto, coordina por la issue/Lead; no sobrescribas.

## 2. Antes de empezar una tarea

1. Lee [`AGENTS.md`](../../AGENTS.md), [`docs/agents/status.md`](status.md), la tarea/issue y los documentos que enlaza. Como mínimo: [`product-brief.md`](../product-brief.md), [`architecture.md`](../architecture.md), [`clean-room.md`](../clean-room.md) y [`development.md`](../development.md).
2. Comprueba el estado del repo: `git status`, `git log -3`, ramas activas. No trabajes sobre cambios sin commit de otro agente.
3. Verifica que la tarea está en la fase correcta del [`roadmap.md`](../roadmap.md) y que sus dependencias están resueltas.
4. Identifica el **write scope** concreto (rutas o crates que vas a tocar) y publícalo en la issue o en el mensaje de coordinación. Si el write scope se solapa con otra tarea activa, para y coordina.
5. Comprueba si la tarea requiere hardware, emulador, acceso a un proveedor o permisos especiales. Si no los tienes, no la reclames como «completada»: pide acceso o limita el entregable.
6. Ejecuta `./scripts/check.sh` antes de tocar nada para conocer la línea base.

No empieces por escribir código. Escribe primero un plan breve en la issue/PR:

- problema y resultado esperado;
- enfoque y alternativas descartadas;
- archivos/crates afectados y write scope;
- pruebas que demostrarán que funciona;
- riesgos, dependencias y lo que queda fuera.

Para tareas de más de un día de trabajo, el plan debe estar aprobado por el Lead/owner antes de implementar.

## 3. Ciclo de vida de una tarea

| Paso | Qué haces | Evidencia |
|---|---|---|
| 1. Intake | La tarea existe en GitHub Issues o en la cola local [`backlog.md`](backlog.md). Si no existe y es necesario, crea la issue con la plantilla. | Issue enlazada; alcance claro |
| 2. Claim | Reclama la tarea (asignación/etiqueta o mensaje al Lead). Declara tu rol y write scope. | Tarea asignada; sin duplicados |
| 3. Plan | Plan breve; ADR si es decisión arquitectónica. | Comentario/PR; ADR si aplica |
| 4. Rama | Crea `feat/...`, `fix/...`, `docs/...` o `spike/...` desde `main`. | Rama publicada o local |
| 5. Implementación | Cambios pequeños y enfocados; tests al mismo tiempo que la conducta. | Diff revisable; tests |
| 6. Verificación | Ejecuta los gates; prueba en dispositivo si es aplicable. | Comandos, salida, modelo/Android/ABI |
| 7. Auto-revisión | Revisa tu propio diff como si fueras otro: alcance, capas, clean-room, seguridad, docs. Corrige antes de pedir revisión. | Checklist del PR |
| 8. PR | Abre PR con la plantilla; enlaza issue; declara qué no verificaste. | PR con CI |
| 9. Revisión independiente | Otro agente u owner revisa. Tú corriges; no te autoapruebas. | Aprobación y cambios resueltos |
| 10. Merge | Owner o Lead autorizado hace merge tras CI verde. | Merge en `main` |
| 11. Handoff | Actualiza `status.md`; deja siguiente paso claro; cierra issue. | Handoff enlazado |

### Tamaño de tarea

- **Ideal:** un cambio vertical que se puede entender en una revisión de 15–30 minutos, con sus tests y docs.
- Si toca más de una capa (por ejemplo, parser + store + UI), divide en tareas dependientes; no mezcles una feature con un refactor masivo.
- Si no sabes cerrar el alcance, escribe una propuesta o spike primero. Un spike no es una feature: su entregable es conocimiento, una recomendación y una decisión (ADR), no código de producto sin revisar.

## 4. Ramas, commits y DCO

- Rama desde `main`: `feat/<tema>`, `fix/<tema>`, `docs/<tema>`, `spike/<tema>`. Nombres cortos, en minúsculas y con guiones.
- No hagas commits directamente a `main` ni `push --force` a ramas compartidas. No reescribas historia ajena.
- Commits pequeños con Conventional Commits orientativo: `feat(m3u): ...`, `fix(epg): ...`, `docs(adr): ...`, `chore(ci): ...`. Explica el **por qué** en el cuerpo cuando no sea obvio.
- Cada commit debe ir firmado con DCO: `git commit -s`.
  - El `Signed-off-by` debe usar la identidad autorizada por el owner. **No inventes nombres humanos ni firmes como modelo.**
  - Si el agente no dispone de una identidad configurada por el owner, deja los cambios sin commit y pide que se configure; no fabriques una firma.
  - Añade `Assisted-by: <agente/modelo>` en el commit o en el PR cuando el trabajo lo haya hecho un agente, para trazabilidad.
- Un PR puede tener varios commits, pero una sola intención. Rebase/squash según lo indique el Lead; no reescribas commits ya revisados sin avisar.

## 5. Verificación y evidencia

### Gates obligatorios

Desde la raíz:

```bash
./scripts/check.sh
python3 scripts/check-docs.py
```

`./scripts/check.sh` ejecuta formato, Clippy, tests, doctests y rustdoc; `check-docs.py` valida ficheros obligatorios, enlaces relativos y ausencia de rutas locales en documentación. Ambos deben pasar. CI los ejecuta.

### Reglas de evidencia

- Pega en el PR los comandos exactos y un resumen de su salida (no hace falta el log completo si es largo).
- Indica si una prueba es **emulador** o **TV real**, con modelo, versión de Android, ABI y build. Un emulador no demuestra el comportamiento de una TV real.
- Si no pudiste probar algo, escríbelo en «No verificado» y explica por qué. No lo maquilles como éxito.
- Capturas: solo con datos sintéticos; sin rutas, tokens, nombres de usuario ni datos de proveedores. No subas capturas de TiviMate ni de otros clientes.
- Tests nuevos: deben fallar antes del cambio (cuando sea razonable) y pasar después; cubre camino feliz, errores y límites.
- No añadas tests que llamen a servicios reales, usen la red o dependan del reloj/zona horaria local sin inyección.
- Si un test es flaky, no lo marques como passing: repórtalo con evidencia y abre una tarea.

### Evidencia mínima por tipo de cambio

| Tipo | Evidencia |
|---|---|
| Documentación / gobernanza | `./scripts/check.sh`, `python3 scripts/check-docs.py`; revisión de enlaces y coherencia |
| Parser / dominio | Tests unitarios/integración, casos de error, fixture sintético; `cargo test -p ...`; fuzz/property si aplica |
| Feature de app | Tests de comportamiento + prueba manual en emulador/TV; captura o log saneado |
| UI / visual | Comparación con `visual-spec.md`, foco D-pad, capturas sintéticas, 1080p/4K; resultado de revisión visual |
| DVR / PiP / Media3 | Prueba en dispositivo real, escenario y duración, mediciones; limitaciones conocidas |
| Build / CI / release | Build reproducible, APK por ABI, checksums, SBOM, licencias, CI verde |
| Seguridad / privacidad | Análisis de amenaza, revisión de logs/datos, prueba específica; sin secretos |

## 6. Revisión independiente

- **Nadie aprueba su propio PR.** Para cambios de código, el revisor debe ser otro agente (u owner) con contexto fresco; para documentación pequeña, el owner o un agente distinto puede revisar.
- El revisor comprueba: que el problema está resuelto, que no hay alcance de más, que las capas y dependencias se respetan, que hay tests/evidencia, que el clean-room y las licencias están limpios, que no hay secretos/datos reales, que la documentación/ADR/CHANGELOG están al día.
- Un PR se **bloquea** si: CI rojo; sin tests para conducta nueva; copia material ajeno; añade una dependencia sin justificar; expone datos; cambia una decisión aceptada sin ADR; o el autor se autoaprueba.
- El autor responde a cada comentario; los cambios se resuelven antes de mergear. Los desacuerdos de arquitectura los decide el Lead/owner; no se avalan con votos de agentes.
- El merge final lo hace el owner o el agente Lead con autorización explícita. Un agente implementador no hace merge a `main` salvo que la tarea lo autorice por escrito.

## 7. Handoff y estado

Al terminar (o al pausar por bloqueo), usa [`handoff-template.md`](handoff-template.md) en la issue/PR y actualiza [`status.md`](status.md). Un handoff útil incluye:

- tarea y estado (`done`, `blocked`, `partial`);
- qué cambió y qué archivos son relevantes;
- comandos ejecutados y resultado;
- qué se verificó en dispositivo y qué no;
- riesgos, deuda y decisiones que quedan;
- siguiente paso concreto y quién debe hacerlo.

No dejes el estado solo en tu memoria ni en el chat: si no está en la issue/PR/`status.md`, no existe para el siguiente agente.

## 8. Límites de autonomía y escalado

Escala al owner/Lead si:

- la tarea exige cambiar alcance, fase, licencia, marca, ADR aceptada, `AGENTS.md` o gobernanza;
- aparece una disyuntiva de arquitectura o una dependencia nueva importante;
- hay una duda de clean-room/procedencia, secreto, dato personal o seguridad;
- la tarea se bloquea por hardware, credenciales, red o una decisión de producto;
- dos agentes necesitan editar el mismo archivo o rama;
- CI falla de forma no relacionada con tu cambio y no puedes demostrar que es preexistente;
- el plan inicial cambia de forma sustancial.

Al escalar, no viertes un volcado de contexto: da **hechos, evidencia, opciones, recomendación y coste**. Si no hay respuesta, deja el trabajo en una rama/PR borrador y un handoff claro; no fuerces una decisión.

## 9. Trabajo con dispositivos y datos

- Los dispositivos y credenciales son del owner. No instales APKs en dispositivos ajenos, no cambies ajustes de sistema, no uses root ni mods sin autorización explícita.
- Usa datos sintéticos: dominios `.invalid`/`.test`, canales inventados y streams locales/mocks. Nunca la lista real del usuario.
- Registra la prueba: dispositivo, Android, ABI, tamaño de pantalla, red, build, duración, resultado. Menciona si usaste emulador.
- No publiques logs crudos si contienen URLs con credenciales o tokens; sanea los datos antes.
- Para cualquier prueba que use cuenta/API externa (Trakt, OpenSubtitles, etc.) necesitas credenciales propias del owner y autorización; no uses las de TiviMate ni las de otro proyecto.

## 10. Checklist rápido antes de abrir un PR

- [ ] El cambio cabe en una tarea y en un write scope acordado.
- [ ] Leí y respeté `AGENTS.md`, clean-room y alcance.
- [ ] Rama creada desde `main`; commits con DCO; sin secretos.
- [ ] Tests y docs actualizados; `./scripts/check.sh` y `python3 scripts/check-docs.py` en verde.
- [ ] No toqué `LICENSE`, `DCO`, `CODEOWNERS`, roadmap/ADR aceptada ni `AGENTS.md` sin aprobación.
- [ ] El PR explica qué probé, qué **no** probé y qué riesgo queda.
- [ ] Revisión independiente solicitada; sin autoaprobación.
- [ ] `status.md` actualizado o handoff enlazado.
