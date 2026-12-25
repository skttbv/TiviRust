# Flujo de trabajo para agentes

**Estado:** activo · **Última revisión:** 2026-12-25

Este documento desarrolla cómo trabaja un agente en TiviRust. Las reglas que no se negocian están en [`AGENTS.md`](../../AGENTS.md); este archivo explica el día a día. Si algo aquí choca con `AGENTS.md`, manda `AGENTS.md`.

## 1. Principios de trabajo

1. **Una tarea = un cambio pequeño = un PR revisable.** Si no cabe en una sesión razonable o mezcla áreas, divídela.
2. **Evidencia por encima de afirmaciones.** Un test que no se ejecutó no existe. Un dispositivo que no se probó no está verificado.
3. **TiviMate como referencia; salida propia.** TiviMate es la referencia de producto, UX y visual. Toma como referencia la app y su material de trabajo para obtener información antes de especificar, implementar y revisar; no copies código, assets, textos, iconos, fuentes ni marca. Los informes internos y análisis de costes siguen fuera: no se leen. El método y la evidencia están en [`tivimate-reference.md`](../tivimate-reference.md).
4. **La decisión se documenta.** Si algo es caro de revertir (dependencia, límite entre capas, modelo de datos, build, licencia, seguridad, UI), necesita ADR o decisión del owner.
5. **No se trabaja a ciegas.** Si falta una decisión, un dispositivo o un dato, se para y se pregunta; no se rellena con invenciones.
6. **Un solo escritor por archivo.** Antes de editar, comprueba que nadie más está escribiendo esa ruta. Si hay conflicto, coordina por la issue/Lead; no sobrescribas.

## 2. Antes de empezar una tarea

1. Lee [`AGENTS.md`](../../AGENTS.md), [`docs/agents/status.md`](status.md), la tarea/issue y los documentos que enlaza. Como mínimo: [`product-brief.md`](../product-brief.md), [`architecture.md`](../architecture.md), [`clean-room.md`](../clean-room.md), [`tivimate-reference.md`](../tivimate-reference.md) y [`development.md`](../development.md).
2. Si la tarea toca producto, UX, visual, datos o comportamiento, revisa en TiviMate la pantalla, el flujo o la regla de referencia (app, material de trabajo o capturas) y deja una nota propia de referencia y paridad. Si te falta acceso, pídelo; no lo inventes.
3. Comprueba el estado del repo: `git status`, `git log -3`, ramas activas. No trabajes sobre cambios sin commit de otro agente.
4. Verifica que la tarea está en la fase correcta del [`roadmap.md`](../roadmap.md) y que sus dependencias están resueltas.
5. Identifica el **write scope** concreto (rutas o crates que vas a tocar) y publícalo en la issue o en el mensaje de coordinación. Si el write scope se solapa con otra tarea activa, para y coordina.
6. Comprueba si la tarea requiere hardware, emulador, acceso a un proveedor o permisos especiales. Si no los tienes, no la reclames como «completada»: pide acceso o limita el entregable.
7. Ejecuta `./scripts/check.sh` antes de tocar nada para conocer la línea base.

No empieces por escribir código. Escribe primero un plan breve en la issue/PR:

- problema y resultado esperado;
- referencia TiviMate consultada, paridad esperada y desviaciones previstas (si aplica);
- enfoque y alternativas descartadas;
- archivos/crates afectados y write scope;
- pruebas que demostrarán que funciona;
- riesgos, dependencias y lo que queda fuera.

Para tareas de más de un día de trabajo, el plan debe estar aprobado por el Lead (coordinación) y, si cambia alcance, por el owner.

## 3. Ciclo de vida de una tarea

| Paso | Qué haces | Evidencia |
|---|---|---|
| 1. Intake | La tarea existe en GitHub Issues o en la cola local [`backlog.md`](backlog.md). Si no existe y es necesario, crea la issue con la plantilla. | Issue enlazada; alcance claro |
| 2. Claim | Reclama la tarea (asignación/etiqueta o mensaje al Lead). Declara tu rol y write scope. | Tarea asignada; sin duplicados |
| 3. Plan | Plan breve; referencia y paridad si aplica; ADR si es decisión arquitectónica. | Comentario/PR; ADR si aplica; referencia y desviaciones |
| 4. Rama | Crea `feat/...`, `fix/...`, `docs/...` o `spike/...` desde `main`. | Rama publicada o local |
| 5. Implementación | Cambios pequeños y enfocados; reimplementación propia informada por la referencia; tests al mismo tiempo que la conducta. | Diff revisable; tests; sin copia de expresión ajena |
| 6. Verificación | Ejecuta los gates; compara con TiviMate si aplica; prueba en dispositivo si es aplicable. | Comandos, salida, modelo/Android/ABI; evidencia de paridad |
| 7. Auto-revisión | Revisa tu propio diff como si fueras otro: alcance, capas, paridad, clean-room, seguridad, docs. Corrige antes de pedir revisión. | Checklist del PR |
| 8. PR | Abre PR con la plantilla; enlaza issue; declara qué no verificaste. | PR con CI |
| 9. Revisión independiente | Otro agente u owner revisa, incluida paridad y procedencia. Tú corriges; no te autoapruebas. | Aprobación y cambios resueltos |
| 10. Merge | Owner, o Lead designado, hace merge solo con CI verde y revisión independiente. | Merge en `main` |
| 11. Handoff | Actualiza `status.md`; deja siguiente paso claro; cierra issue. | Handoff enlazado |

### Tamaño de tarea

- **Ideal:** un cambio vertical que se puede entender en una revisión de 15–30 minutos, con sus tests y docs.
- Si toca más de una capa (por ejemplo, parser + store + UI), divide en tareas dependientes; no mezcles una feature con un refactor masivo.
- Si no sabes cerrar el alcance, escribe una propuesta o spike primero. Un spike no es una feature: su entregable es conocimiento, una recomendación y una decisión (ADR), no código de producto sin revisar.

## 4. Ramas, commits y DCO

- Rama desde `main`: `feat/<tema>`, `fix/<tema>`, `docs/<tema>`, `spike/<tema>`. Nombres cortos, en minúsculas y con guiones.
- No hagas commits directamente a `main` ni `push --force` a ramas compartidas. El ruleset `Proteger main` (activo desde el 2026-12-25) exige pull request y checks requeridos, bloquea el borrado y el force-push (`deletion`, `non_fast_forward`) e impone historia lineal: se entra por PR y se integra por squash o rebase, sin push directo. No reescribas historia ajena.
- Commits pequeños con Conventional Commits orientativo: `feat(m3u): ...`, `fix(epg): ...`, `docs(adr): ...`, `chore(ci): ...`. Explica el **por qué** en el cuerpo cuando no sea obvio.
- Cada commit debe ir firmado con DCO: `git commit -s`.
  - El `Signed-off-by` debe usar la identidad autorizada por el owner. **No inventes nombres humanos ni firmes como modelo.**
  - Si el agente no dispone de una identidad configurada por el owner, deja los cambios sin commit y pide que se configure; no fabriques una firma.
  - Añade `Assisted-by: <Agente/Modelo>` en el commit o en el PR cuando el trabajo lo haya hecho un agente, para trazabilidad. Es opcional y no sustituye al `Signed-off-by`.
- Un PR puede tener varios commits, pero una sola intención. Rebase/squash según lo indique el Lead; no reescribas commits ya revisados sin avisar. Antes del merge, el revisor o el Lead comprueba que todos los commits del PR llevan `Signed-off-by`; si el merge es squash o rebase, el commit resultante debe conservar el trailer y, si se crea un commit nuevo, quien lo hace añade también su firma. El job `DCO` del CI comprueba los trailers del rango (incluidos los merge commits) y el ruleset `Proteger main` lo exige como check requerido junto a `Calidad y documentación`, `SBOM` y `Secret scanning` (ver [decisiones de continuación](../decisions/2026-12-25-continuacion-fase-0.md) CONT-06 y [`scripts/README.md`](../../scripts/README.md)).

## 5. Verificación y evidencia

### Gates obligatorios

Desde la raíz:

```bash
./scripts/check.sh
python3 scripts/check-docs.py
```

`./scripts/check.sh` ejecuta formato, Clippy, tests, doctests y rustdoc; `check-docs.py` valida ficheros obligatorios, enlaces relativos, rutas locales, índice de ADR, la política de referencia TiviMate y los campos de paridad de las plantillas. Ambos deben pasar. CI los ejecuta.

El CI añade los jobs `DCO` (`python3 scripts/check-dco.py … --include-merges`), `Secret scanning` (tests de `scripts/tests` y `python3 scripts/check-secrets.py`) y `SBOM` (tests de `tools/sbom`, `python3 tools/sbom/validate_sbom.py --check` y comprobación del SBOM del APK del spike con `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check`); su alcance y límites están en [`scripts/README.md`](../../scripts/README.md). El ruleset activo **`Proteger main`**, configurado el 2026-12-25 ([decisiones de continuación](../decisions/2026-12-25-continuacion-fase-0.md) CONT-06), exige **pull request** y los cuatro checks requeridos (`Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`); mantiene `deletion`, `non_fast_forward` y `required_linear_history` y no configura actores de bypass. Tiene **0 aprobaciones obligatorias** porque hay un único maintainer y GitHub no permite autoaprobar: la revisión independiente de §6 sigue siendo requisito de proceso y se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos. El owner puede modificar el ruleset; su primera validación real fue el PR #38 (runs `51851471372` y `51851718795`, 4/4 en verde; el merge estuvo BLOCKED mientras faltaban checks y pasó a CLEAN al completarse).

### Reglas de evidencia

- Pega en el PR los comandos exactos y un resumen de su salida (no hace falta el log completo si es largo).
- En tareas de producto, UX, visual, datos o comportamiento, registra la referencia TiviMate consultada (pantalla, flujo, fuente), la paridad prometida y las desviaciones intencionadas. Sin comparación registrada no se declara paridad; si no aplica, dilo.
- Indica si una prueba es **emulador** o **TV real**, con modelo, versión de Android, ABI y build. Un emulador no demuestra el comportamiento de una TV real.
- Si no pudiste probar algo, escríbelo en «No verificado» y explica por qué. No lo maquilles como éxito.
- Capturas: solo con datos sintéticos; sin rutas, tokens, nombres de usuario ni datos de proveedores. Las capturas de TiviRust van enlazadas en el PR/issue; las de TiviMate pueden guardarse en `local/reference/tivimate/screenshots/` o adjuntarse al PR como comparación, pero no se versionan en `docs/` ni se usan como assets. No subas capturas con datos personales.
- Tests nuevos: deben fallar antes del cambio (cuando sea razonable) y pasar después; cubre camino feliz, errores y límites.
- No añadas tests que llamen a servicios reales, usen la red o dependan del reloj/zona horaria local sin inyección.
- Si un test es flaky, no lo marques como passing: repórtalo con evidencia y abre una tarea.

### Evidencia mínima por tipo de cambio

| Tipo | Evidencia |
|---|---|
| Documentación / gobernanza | `./scripts/check.sh`, `python3 scripts/check-docs.py`; revisión de enlaces y coherencia |
| Parser / dominio | Tests unitarios/integración, casos de error, fixture sintético; `cargo test -p ...`; fuzz/property si aplica |
| Feature de app | Tests de comportamiento + prueba manual en emulador/TV; captura o log saneado |
| Producto / UX | Referencia consultada, comportamiento y estados contrastados con TiviMate, paridad y desviaciones; prueba en emulador/TV si aplica |
| UI / visual | Comparación con `visual-spec.md` y TiviMate, foco D-pad, capturas de TiviRust, 1080p/4K; desviaciones registradas y resultado de revisión visual |
| DVR / PiP / Media3 | Prueba en dispositivo real, escenario y duración, mediciones; limitaciones conocidas |
| Build / CI / release | Build reproducible, APK por ABI, checksums, SBOM, licencias, CI verde |
| Seguridad / privacidad | Análisis de amenaza, revisión de logs/datos, prueba específica; sin secretos |

## 6. Revisión independiente

- **Nadie aprueba su propio PR.** Para cambios de código, el revisor debe ser otro agente (u owner) con contexto fresco; para documentación pequeña, el owner o un agente distinto puede revisar.
- El ruleset `Proteger main` tiene **0 aprobaciones obligatorias** porque hay un único maintainer y GitHub no permite autoaprobar; eso no rebaja la revisión independiente: sin ella no se mergea, aunque el ruleset no pueda exigirla formalmente. Se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos.
- El revisor comprueba: que el problema está resuelto, que no hay alcance de más, que las capas y dependencias se respetan, que hay tests/evidencia, que la paridad con TiviMate y las desviaciones están documentadas cuando aplica, que el clean-room de expresión y las licencias están limpios, que no hay secretos/datos reales, que la documentación/ADR/CHANGELOG están al día.
- Un PR se **bloquea** si: CI rojo; sin tests para conducta nueva; copia expresión ajena; no registra referencia/paridad en una tarea de producto, UX, visual, datos o comportamiento; añade una dependencia sin justificar; expone datos; cambia una decisión aceptada sin ADR; o el autor se autoaprueba.
- El autor responde a cada comentario; los cambios se resuelven antes de mergear. Los desacuerdos de arquitectura los decide el owner con un ADR; el Lead coordina la ejecución; no se avalan con votos de agentes.
- El merge final lo hace el owner o el Lead designado, solo con CI verde y revisión independiente. El ruleset exige PR, los cuatro checks requeridos e historia lineal: no hay push directo a `main` y el merge es por squash o rebase. Un agente implementador no hace merge a `main` salvo autorización escrita del owner.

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

Escala al owner para decisiones de alcance, licencia, marca, presupuesto, ADR o gobernanza. Escala al Lead para coordinación operativa (write scopes, solapes, bloqueos). En particular, si:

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
- [ ] Estudié TiviMate como referencia y registré paridad y desviaciones intencionadas si aplica.
- [ ] Rama creada desde `main`; commits con DCO; sin secretos.
- [ ] Tests y docs actualizados; `./scripts/check.sh` y `python3 scripts/check-docs.py` en verde.
- [ ] No toqué `LICENSE`, `DCO`, `CODEOWNERS`, roadmap/ADR aceptada ni `AGENTS.md` sin aprobación del owner.
- [ ] El PR explica qué probé, qué **no** probé y qué riesgo queda.
- [ ] Revisión independiente solicitada; sin autoaprobación.
- [ ] El PR cumple `Proteger main`: los cuatro checks requeridos en verde y revisión independiente (aunque el ruleset no exija aprobaciones formales).
- [ ] `status.md` actualizado o handoff enlazado.
