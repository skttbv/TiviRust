# ADR-0002: Elegir shell de UI tras un spike (NSH frente a Compose for TV)

- **Estado:** Propuesto — pendiente de spike
- **Fecha:** 2026-12-24
- **Ámbito:** UI de Android TV
- **Relacionados:** [ADR-0001](0001-rust-first-android-host.md), [Fase 0](../roadmap.md)

## Contexto

La shell de UI determina cómo se construyen la guía, los ajustes, el foco D-pad, la accesibilidad y el diseño 10-foot. Hay dos candidatos razonables:

- **NSH (Rust, Apache-2.0):** permite UI nativa Android desde Rust, sin WebView, con foco/teclado y accesibilidad nativos. Encaja con la apuesta Rust-first, pero es un framework joven; el comportamiento de D-pad, foco y rendimiento en TV real debe demostrarse, además de fijar una versión/commit y asumir su ritmo de cambios.
- **Jetpack Compose for TV (Kotlin):** alternativa madura, con tooling Android y APIs de TV conocidas. Reduce el riesgo de UI a cambio de que la capa de presentación no sea Rust.

Elegir por intuición antes de probar el foco con mando y una guía grande sería una decisión cara de revertir. Por eso no se crea todavía una app Android ni se elige un framework de UI.

## Decisión

**No se adopta ningún shell de UI hasta completar un spike timeboxed que compare NSH y Compose for TV con los mismos criterios.** El resultado se registrará en un ADR nuevo que sustituya a este o en este mismo, cambiando el estado a Aceptado.

### Criterios de evaluación

1. **D-pad y foco:** navegación completa por una guía, listas, diálogos, ajustes y vuelta atrás; el foco no se pierde ni queda invisible. Debe probarse en emulador y en al menos una TV Android real.
2. **Rendimiento:** carga y scroll de una guía con 3.000 canales/50.000 programas; uso de memoria y fluidez percibida.
3. **Accesibilidad y TV:** TalkBack, escalado de texto, contraste, remote keys, `Back`/`Home`, ciclo de vida y restauración.
4. **Integración:** convivencia con el host Kotlin/Media3 y la frontera FFI; complejidad para lanzar la app, enfocar y recibir eventos.
5. **Coste y riesgo:** build reproducible, fijado de versión/commit, velocidad de desarrollo, recambio de equipo, documentación y actividad de la comunidad.
6. **Licencia y empaquetado:** compatibilidad Apache-2.0/GPL-3.0, impacto en tamaño del APK y en las ABI.

### Entregables del spike

- Una demo mínimo viable por candidato (o un informe razonado si uno se descarta antes).
- Notas de pruebas con dispositivo, emulador y métricas relevantes.
- Recomendación con riesgos y mitigaciones, y un ADR de decisión.
- Issues derivadas para el esqueleto de `apps/android-tv`.

## Alternativas consideradas

- **Adoptar NSH directamente.** Atractivo por la apuesta Rust, pero el riesgo de foco/TV joven podría bloquear el MVP. Se pospone a la evidencia del spike.
- **Adoptar Compose for TV directamente.** Menor riesgo de UI, pero renuncia antes de medir la propuesta Rust-first y no valida NSH. Se pospone al spike.
- **Crear ambos esqueletos desde ya.** Duplica mantenimiento y fija decisiones antes de tener datos. Se descarta.

## Consecuencias

- Hasta que el spike termine, `apps/android-tv` solo contiene documentación y las issues de UI están etiquetadas como Fase 0.
- El núcleo Rust no debe depender del shell elegido: los datos y casos de uso se exponen por una fachada estable.
- Si NSH no supera los criterios de D-pad/estabilidad, se elegirá Compose for TV sin considerarlo un fracaso: el objetivo es el producto, no la pureza de lenguaje.
- El spike tiene un límite de tiempo acordado en la issue; no puede convertirse en una reescritura del producto.
