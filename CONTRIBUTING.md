# Contribuir a TiviRust

Gracias por querer aportar. TiviRust es un proyecto open source, local-first y con reglas de procedencia estrictas: tan importante es que el código funcione como que sea original y legítimo.

Al participar aceptas el [Código de Conducta](CODE_OF_CONDUCT.md) y las reglas de [clean-room](docs/clean-room.md).

## Antes de empezar

1. Lee [docs/product-brief.md](docs/product-brief.md), [docs/roadmap.md](docs/roadmap.md) y [docs/architecture.md](docs/architecture.md) para entender el alcance y los límites.
2. Busca una issue existente o abre una nueva con la plantilla adecuada. Para funcionalidades y spikes, **acuerda el enfoque antes de escribir código**.
3. Para cambios pequeños (typos, enlaces, un test que falta) puedes abrir directamente un PR.

Las etiquetas `status/good-first-issue` y `status/help-wanted` señalan tareas adecuadas para empezar.

## Formas de contribuir

- Reportar errores con pasos reproducibles y datos sintéticos.
- Proponer mejoras de producto con el problema antes que la solución.
- Escribir o ampliar tests y fixtures sintéticos.
- Implementar tareas del backlog o spikes de la hoja de ruta.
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
3. Añade o ajusta tests y documentación. Actualiza [CHANGELOG.md](CHANGELOG.md) en `Unreleased` si cambia el comportamiento visible.
4. Ejecuta `./scripts/check.sh` y corrige todo lo que falle.
5. Firma los commits con `git commit -s` (DCO). El PR debe explicar qué problema resuelve, cómo se ha probado y cualquier decisión relevante.
6. Abre el PR con la plantilla y enlaza la issue (`Closes #N`).
7. Atiende la revisión. Los cambios de código requieren revisión humana; los maintainers pueden pedir pruebas, un ADR o dividir el cambio.

### DCO y licencia

- Todos los commits deben incluir `Signed-off-by: Nombre <correo>`; `git commit -s` lo añade.
- Con esa firma certificas el [Developer Certificate of Origin 1.1](DCO): tienes derecho a aportar el trabajo bajo la licencia del proyecto.
- No hay CLA. Las contribuciones se licencian bajo **GPL-3.0-or-later**, la misma que el resto del repositorio.
- Material de terceros: solo con licencia compatible, aviso de atribución y aprobación previa de los maintainers.

### Commits

Usamos Conventional Commits de forma orientativa (`feat(m3u): ...`, `fix(epg): ...`, `docs(adr): ...`, `chore(ci): ...`). Explica el **por qué** en el cuerpo cuando no sea evidente. No importa el idioma mientras el mensaje sea claro; el código y el rustdoc van en inglés.

### Uso de asistentes de IA

Se permiten si puedes explicar y defender todo el cambio y su procedencia. Quien firma el DCO sigue siendo responsable de que el contenido sea original y compatible con la licencia. No uses IA para reescribir código, recursos o textos propietarios, ni pegues material confidencial en herramientas externas. Si la IA ha tenido un peso sustancial, indícalo brevemente en el PR.

## Qué no se acepta

- Código, recursos, textos, iconos, traducciones, layouts o claves provenientes de TiviMate u otro cliente propietario, incluido material «reescrito» o generado a partir de código descompilado.
- Listas reales, credenciales, URLs de suscripción, EPG de proveedores, backups `.tmb`, capturas con datos personales o contenido de usuarios.
- Bypass de licencias, anti-tamper, DRM circumvention o ingeniería social.
- Cambios que rompan la arquitectura de capas sin ADR, tests que llamen a servicios reales o pánicos ante entrada inválida.
- PRs con CI rojo o sin firmas DCO.

Ante una duda de procedencia, pregunta antes de enviar.

## Revisión

- El feedback busca mejorar el cambio, no atacar a la persona. Sé concreto y propón alternativas.
- Un maintainer puede pedir cambios, cerrar un PR fuera de alcance o Posponerlo. No hay obligación de aceptar una contribución.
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
