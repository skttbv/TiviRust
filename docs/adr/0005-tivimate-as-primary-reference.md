# ADR-0005: TiviMate como referencia principal y clean-room de expresión

- **Estado:** Aceptado
- **Fecha:** 2026-12-24
- **Ámbito:** producto técnico / UX / licencias / gobernanza
- **Relacionados:** [ADR-0004](0004-visual-parity-and-open-assets.md), [Guía de referencia](../tivimate-reference.md), [Clean-room](../clean-room.md), [Visual spec](../visual-spec.md)

> **Nota de vigencia (2026-12-25).** Este ADR se redactó el 2026-12-24. La frase del punto 6 «ADR-0002 sigue pendiente» es contexto histórico de la fecha de redacción: la shell está decidida condicionalmente para Fase 1 en [ADR-0002](0002-ui-shell-spike.md) (validación en TV real pendiente) y la frontera FFI está aceptada en [ADR-0007](0007-ffi-boundary.md) (no implementada). El resto de la decisión no cambia.

## Contexto

El objetivo de producto es una reescritura casi 1:1 en Rust de TiviMate, funcional y visualmente, dentro del alcance acordado. La documentación inicial de operación por agentes resultó más restrictiva de lo necesario: presentaba TiviMate como material que no se debía leer, con prohibición de acceder al APK, a los decompilados, al material de referencia y a sus capturas, y reducía la referencia legítima al comportamiento observable, estándares y descripciones del owner. Eso protegía la independencia, pero desincentivaba consultar la fuente más rica para reproducir producto y acabado.

El owner ha decidido que TiviMate sea la referencia principal y que los agentes puedan consultar el APK mod y las decompilaciones para obtener información. Se mantiene la disciplina de no copiar expresión y se mantienen fuera los informes internos.

## Decisión

1. **TiviMate es la referencia principal de producto, UX y visual.** El objetivo es una reescritura casi 1:1 en Rust (Rust-first, host Android fino), dentro del alcance acordado. No se reinventan pantallas, flujos, estados ni acabado sin razón; las desviaciones se justifican y registran. La guía operativa es [`docs/tivimate-reference.md`](../tivimate-reference.md).
2. **Acceso permitido para obtener información.** Los agentes pueden estudiar la app en marcha, el APK mod, los decompilados (smali/dex, Java/Kotlin, manifiesto, recursos, valores, layouts, animaciones y datos de referencia), capturas de referencia y documentación pública. El APK mod y los decompilados son material de consulta: no se redistribuyen ni se incluyen en el build.
3. **Clean-room de expresión, no de acceso ciego.** La implementación, los tokens, los assets, el copy y la marca son propios. No se copia ni se porta literalmente código, smali/dex, recursos, iconos, fuentes, textos, traducciones, layouts, animaciones, bases de datos, claves, secretos ni trade dress. La lógica y el comportamiento se reimplementan en Rust idiomático. Medir valores —color, dimensiones, timings— para aproximar el resultado es legítimo; pegar recursos o cadenas, no.
4. **Los informes internos siguen fuera.** Los informes internos y análisis de costes del owner —incluido el informe de costes— no se leen en el clean-room ni se enlazan en docs públicas. La referencia permitida es la app, el APK mod, los decompilados y las capturas; no los informes.
5. **La paridad se planifica, verifica y documenta.** Las tareas de producto, UX, visual, datos o comportamiento registran la referencia consultada, los criterios de paridad y las desviaciones intencionadas. El QA compara con TiviMate (app o capturas) y el revisor independiente comprueba paridad y procedencia.
6. **El resto de decisiones sigue vigente.** [ADR-0004](0004-visual-parity-and-open-assets.md) y [visual-spec.md](../visual-spec.md) definen el objetivo visual; [ADR-0002](0002-ui-shell-spike.md) sigue pendiente. No cambian el alcance excluido —cuenta, activación, billing, nube, Google Drive, publicidad, telemetría, anti-tamper, bypass, DRM circumvention—, ni la arquitectura Rust-first, ni DCO, revisión o verificación.

## Alternativas consideradas

- **Mantener la referencia ciega (solo caja negra y estándares).** Es más fácil de defender como clean-room clásico, pero dificulta la paridad y fue la causa de que los agentes evitaran TiviMate. Se descarta para el objetivo actual.
- **Reutilizar el APK mod o portar smali/Java a Rust.** Maximiza el parecido y acelera, pero introduce expresión ajena, obligaciones de licencia y un mayor riesgo de obra derivada. Se descarta; la referencia solo se usa como información.
- **Copiar la UI píxel a píxel.** Maximiza el parecido, pero no es el objetivo: se busca alta fidelidad perceptual con tokens, assets, copy y marca propios. Se descarta.
- **Abrir también los informes internos y el informe de costes.** Aportaría contexto, pero el owner los mantiene fuera del clean-room a propósito. Se descarta.

## Consecuencias

- **Positivas:** los agentes tienen una fuente rica y accionable; la paridad funcional y visual deja de depender de descripciones; hay menos reinterpretaciones y el método se puede revisar.
- **Costes y riesgos:** al leer decompilados ya no hay clean-room clásico de acceso ciego. La independencia de la expresión y el riesgo de similitud/trade dress exigen disciplina, registro de procedencia y revisión legal antes de publicar. No se debe afirmar «clean-room ciego» sin matiz.
- **Procedencia:** cada PR documenta referencia consultada, desviaciones y confirmación de no copia; [`docs/tivimate-reference.md`](../tivimate-reference.md) es la guía operativa.
- **Seguimiento:** actualizar plantillas y `scripts/check-docs.py`; revisar esta política si cambia la referencia o su versión; mantener fuera los informes internos; comprobar la paridad en cada release.
