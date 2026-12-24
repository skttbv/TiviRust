# Contribuir a TiviRust

Gracias por querer aportar. TiviRust es un proyecto open source, local-first y con reglas de procedencia estrictas: tan importante es que el código funcione como que sea original y legítimo.

Al participar aceptas el [Código de Conducta](CODE_OF_CONDUCT.md) y las reglas de [clean-room](docs/clean-room.md).

> **Si eres un agente de IA:** [`AGENTS.md`](AGENTS.md) es tu entrada obligatoria y tiene prioridad sobre este documento. Lee también [`docs/agents/workflow.md`](docs/agents/workflow.md), [`docs/agents/status.md`](docs/agents/status.md), [`docs/tivimate-reference.md`](docs/tivimate-reference.md) y la tarea asignada. TiviMate es la referencia: la app y su material de trabajo están disponibles para consulta; no copies su expresión. Los informes internos y análisis de costes siguen fuera.

## Antes de empezar

1. Lee [`AGENTS.md`](AGENTS.md), [docs/product-brief.md](docs/product-brief.md), [docs/roadmap.md](docs/roadmap.md) y [docs/architecture.md](docs/architecture.md) para entender el alcance y los límites. Si implementas producto o UI, lee también [docs/tivimate-reference.md](docs/tivimate-reference.md) y [docs/visual-spec.md](docs/visual-spec.md).
2. Busca una issue existente o abre una nueva con la plantilla adecuada. Para funcionalidades y spikes, **acuerda el enfoque antes de escribir código**.
3. Para cambios pequeños (typos, enlaces, un test que falta) puedes abrir directamente un PR.
4. Si vas a añadir o actualizar dependencias, assets de terceros o documentación de cumplimiento, lee [docs/compliance/README.md](docs/compliance/README.md) y el registro de [avisos de terceros](docs/compliance/third-party-notices.md).

Las etiquetas `status/good-first-issue` y `status/help-wanted` señalan tareas adecuadas para empezar.

## Formas de contribuir

- Reportar errores con pasos reproducibles y datos sintéticos.
- Proponer mejoras de producto con el problema antes que la solución.
- Escribir o ampliar tests y fixtures sintéticos.
- Implementar tareas del backlog o spikes de la hoja de ruta.
- Estudiar TiviMate (app y material de trabajo) y convertir hallazgos en especificaciones, paridad y QA propios.
- Mejorar documentación, accesibilidad, traducciones y plantillas.
- Revisar PRs de otras personas con respeto y detalle.

## Preparar el entorno

Sigue [docs/development.md](docs/development.md). En corto:

```bash
rustup show
./scripts/check.sh
```

El repositorio fija Rust 1.98.1 y la CI ejecuta formato, Clippy, tests y rustdoc. Si el script no es ejecutable por permisos locales, ejecuta `bash scripts/check.sh`.

## Flujo de un PR

1. Parte de `main` y crea una rama corta: `feat/...`, `fix/...`, `docs/...` o `spike/...`.
2. Haz un cambio enfocado. No mezcles un refactor grande con una feature.
3. Añade o ajusta tests y documentación. Actualiza [CHANGELOG.md](CHANGELOG.md) en `Unreleased` si cambia el comportamiento visible. Si el cambio añade o actualiza dependencias, assets de terceros o `Cargo.toml`/`Cargo.lock`, actualiza el inventario, los avisos y el SBOM según la sección [Licencias, assets y SBOM](#licencias-assets-y-sbom).
4. Ejecuta `./scripts/check.sh` y corrige todo lo que falle.
5. Firma los commits con `git commit -s` (DCO). El PR debe explicar qué problema resuelve, cómo se ha probado y cualquier decisión relevante.
6. Abre el PR con la plantilla y enlaza la issue: `Closes #N` si el PR la cierra o `Refs #N` si solo la referencia.
7. Atiende la revisión. Los cambios de código requieren **revisión independiente** (otro agente o el owner; nunca el propio autor). El merge corresponde al owner o al Lead designado, solo con CI verde y revisión independiente. Los maintainers pueden pedir pruebas, un ADR o dividir el cambio.

### DCO y licencia

- Todos los commits deben incluir `Signed-off-by: Nombre <correo>`; `git commit -s` lo añade.
- El `Signed-off-by` debe usar la identidad autorizada por el owner. Un agente no inventa una identidad humana ni firma como modelo; si no hay identidad configurada, deja los cambios sin commit y avisa. Si usas `Assisted-by:` para transparencia, escríbelo como `Assisted-by: <Agente/Modelo>` (en el commit o en el campo del PR); es opcional y no sustituye al `Signed-off-by`.
- Con esa firma certificas el [Developer Certificate of Origin 1.1](DCO): tienes derecho a aportar el trabajo bajo la licencia del proyecto.
- No hay CLA. Las contribuciones se licencian bajo **GPL-3.0-or-later**, la misma que el resto del repositorio.
- Material de terceros que se incorpore: solo con licencia compatible con GPL-3.0-or-later, aviso de atribución y aprobación previa de los maintainers. Registra en el PR fuente, versión, licencia, atribución y hash, y actualiza [avisos de terceros](docs/compliance/third-party-notices.md), [inventario de dependencias](docs/compliance/dependency-inventory.md) y [SBOM](docs/compliance/sbom/README.md) cuando corresponda. La referencia TiviMate se consulta, no se incorpora.
- Antes del merge se comprueba que **todos** los commits del PR llevan un `Signed-off-by` válido. Si se hace squash o rebase, el commit resultante debe conservar el `Signed-off-by` del autor; si el merge crea un commit nuevo, quien lo hace puede añadir el suyo. No se integra ningún commit sin firma DCO. La automatización de esa comprobación en CI está propuesta en [docs/compliance/governance-review.md](docs/compliance/governance-review.md).

### Licencias, assets y SBOM

- **Dependencias:** toda dependencia nueva se justifica por un problema real y se revisa por licencia compatible con GPL-3.0-or-later, mantenimiento, avisos y superficie de privacidad. El inventario y las fuentes están en [docs/compliance/dependency-inventory.md](docs/compliance/dependency-inventory.md); una licencia incompatible (por ejemplo, GPL-2.0-only) no se incorpora. No se añaden SDKs de telemetría, analytics, publicidad ni crash reporting.
- **Assets y material de terceros:** iconos, fuentes, ilustraciones, textos, código o datos de terceros requieren fuente, versión, licencia compatible, atribución, aviso y, cuando aplique, hash. Regístralos en [docs/compliance/third-party-notices.md](docs/compliance/third-party-notices.md) antes de incorporarlos y, cuando el owner adopte el registro de assets (DEC-03), anótalos también en la semilla de [registro de assets](docs/compliance/asset-register.md). Un asset fuera de la lista abierta aprobada en [ADR-0004](docs/adr/0004-visual-parity-and-open-assets.md) o una licencia nueva requieren parar y escalar al owner antes de incorporarlo. No se usan el logo, los iconos, las fuentes, los textos, los layouts ni los recursos del APK de TiviMate ni de otro cliente; la referencia TiviMate se consulta, no se incorpora.
- **SBOM:** el SBOM inicial es reproducible y cubre solo los componentes actuales del workspace. Si cambian `Cargo.toml`, `Cargo.lock` o los miembros del workspace, regenera y valida el artefacto desde la raíz:

  ```bash
  python3 tools/sbom/generate_sbom.py
  python3 tools/sbom/validate_sbom.py --check
  ```

  No edites `docs/compliance/sbom/tivirust-sbom.cdx.json` a mano. Formato, alcance y límites en [docs/compliance/sbom/README.md](docs/compliance/sbom/README.md). El SBOM del APK corresponde a AG-006 (#4).
- **Privacidad:** no incluyas listas reales, URLs con credenciales, tokens, backups `.tmb` ni capturas con datos personales. Revisa [docs/compliance/privacy-risk-register.md](docs/compliance/privacy-risk-register.md) si tocas credenciales, backups o logs.
- **Límite y revisión legal:** esta revisión de ingeniería no sustituye asesoría legal ni afirma cumplimiento legal absoluto; ver [docs/compliance/README.md](docs/compliance/README.md) y los disparadores de revisión legal de [docs/compliance/governance-review.md](docs/compliance/governance-review.md#6-revisión-legal).

### Commits

Usamos Conventional Commits de forma orientativa (`feat(m3u): ...`, `fix(epg): ...`, `docs(adr): ...`, `chore(ci): ...`). Explica el **por qué** en el cuerpo cuando no sea evidente. No importa el idioma mientras el mensaje sea claro; el código y el rustdoc van en inglés.

### Proyecto operado por agentes

TiviRust está diseñado para que el desarrollo diario lo hagan agentes de IA, con el owner en las decisiones irreversibles. Los agentes deben:

- leer [`AGENTS.md`](AGENTS.md), [`docs/agents/workflow.md`](docs/agents/workflow.md) y [`docs/agents/status.md`](docs/agents/status.md) antes de actuar;
- tomar TiviMate como referencia —app, material de trabajo y capturas— y registrar referencia, paridad y desviaciones intencionadas en tareas de producto, UX, visual, datos o comportamiento;
- trabajar con write scopes acordados, ramas cortas y PR pequeños; no autoproveerse ni autoaprobarse;
- ejecutar y reportar la verificación real; no inventar tests, dispositivos ni resultados;
- respetar el clean-room de expresión: la app y su material de trabajo son consultables, pero no se copia código, assets, textos, iconos, fuentes, layouts, animaciones ni marca de TiviMate, Patina u otro cliente; no leer informes internos ni análisis de costes;
- usar la identidad DCO autorizada por el owner; si no está disponible, no commitear y avisar;
- declarar en el PR qué agente/rol ha trabajado y qué no se ha podido verificar (`Assisted-by:` en el commit o en el PR).

Quien firma el DCO sigue siendo responsable de que el contenido sea original y compatible con la licencia. La revisión independiente puede ser hecha por otro agente o por el owner; el merge final y las decisiones de alcance, licencia, marca o release son del owner (o del Lead con delegación explícita).

## Qué no se acepta

- Copia literal de código, recursos, textos, iconos, traducciones, layouts, animaciones o claves provenientes de TiviMate u otro cliente propietario, aunque se presente como «reescrita». Sí se acepta una reimplementación propia en Rust informada por la referencia.
- Listas reales, credenciales, URLs de suscripción, EPG de proveedores, backups `.tmb`, capturas con datos personales o contenido de usuarios.
- Bypass de licencias, anti-tamper, DRM circumvention o ingeniería social.
- Cambios que rompan la arquitectura de capas sin ADR, tests que llamen a servicios reales o pánicos ante entrada inválida.
- Dependencias o assets de terceros sin licencia compatible, fuente, atribución y aviso, o cambios en `Cargo.toml`/`Cargo.lock` sin actualizar el inventario, los avisos y el SBOM cuando corresponda.
- PRs con CI rojo o sin firmas DCO.

Ante una duda de procedencia, pregunta antes de enviar.

## Revisión

- El feedback busca mejorar el cambio, no atacar a la persona. Sé concreto y propón alternativas.
- Un maintainer puede pedir cambios, cerrar un PR fuera de alcance o Posponerlo. No hay obligación de aceptar una contribución.
- En producto, UX, visual, datos o comportamiento el revisor comprueba la referencia TiviMate consultada, la paridad prometida, las desviaciones justificadas y que no se haya copiado expresión ajena.
- En cambios de dependencias, assets, privacidad o build, el revisor comprueba licencia, procedencia, avisos, riesgos de privacidad y que el SBOM esté actualizado cuando corresponda.
- La revisión es best-effort; no hay SLA. Si un PR queda parado, un recordatorio respetuoso pasada una semana es bienvenido.
- Las decisiones de arquitectura relevantes se documentan en [`docs/adr/`](docs/adr/), no solo en el hilo del PR.

## Seguridad y conducta

- Vulnerabilidades: sigue [SECURITY.md](SECURITY.md). No abras issues públicos con detalles explotables.
- Incidentes de conducta: usa el canal privado descrito en [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- Dudas de procedencia: aviso privado con `[PROCEDENCIA]` en el título, como explica [docs/clean-room.md](docs/clean-room.md).

## Idioma

- Issues, PRs y discusión: español o inglés.
- Documentación de producto y gobierno: español; las traducciones son bienvenidas.
- Código, nombres de API, rustdoc y mensajes de error de librería: inglés.

¡Gracias por hacer que TiviRust sea mejor!
