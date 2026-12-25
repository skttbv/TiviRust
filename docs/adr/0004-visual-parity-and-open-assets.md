# ADR-0004: Alta fidelidad visual con identidad propia y assets abiertos

- **Estado:** Aceptado — complementado por [ADR-0005](0005-tivimate-as-primary-reference.md)
- **Fecha:** 2026-12-24
- **Ámbito:** producto técnico / diseño / licencias
- **Relacionados:** [Visual spec](../visual-spec.md), [ADR-0002](0002-ui-shell-spike.md), [ADR-0005](0005-tivimate-as-primary-reference.md), [Guía de referencia](../tivimate-reference.md), [Clean-room](../clean-room.md), [Roadmap](../roadmap.md)

> **Nota de vigencia (2026-12-25).** Este ADR se redactó el 2026-12-24. La mención a la shell «pendiente de ADR-0002» en Alternativas es contexto histórico de la fecha de redacción: la shell está decidida condicionalmente para Fase 1 en [ADR-0002](0002-ui-shell-spike.md) (Compose for TV, validación en TV real pendiente) y la frontera FFI está aceptada en [ADR-0007](0007-ffi-boundary.md) (no implementada). La decisión de este ADR no cambia.

## Contexto

El objetivo de producto fijado por el owner es una experiencia **casi 1:1 con TiviMate**, no solo en funciones sino también en lo visual: composición, densidad, foco D-pad, transiciones y calidad percibida. **TiviMate es la referencia principal**: la app, el APK mod y sus decompilados pueden consultarse para obtener información conforme a [ADR-0005](0005-tivimate-as-primary-reference.md). A la vez, TiviRust es un proyecto open source y de clean-room de expresión: no puede copiar archivos de layout, iconos, fuentes, textos, animaciones ni la identidad visual de TiviMate; la implementación y los assets son propios.

La documentación anterior hablaba de «casi 1:1 funcional» y dejaba el acabado visual para el final. Eso no refleja la ambición actual ni da a los agentes una guía clara de hasta dónde se puede llegar. También era necesario fijar qué librerías de iconos y tipografía son compatibles con GPL-3.0-or-later y con el objetivo de fidelidad.

## Decisión

1. **El objetivo es alta fidelidad visual casi 1:1**, además de la paridad funcional: misma jerarquía, composición, densidad, estados de foco, movimiento y calidad de acabado, con **diseño, iconografía, tipografía, copy e identidad propios**. Se contrasta con TiviMate como referencia; no es un clon píxel a píxel ni un port de recursos ajenos.
2. **Los assets visuales son propios o de librerías abiertas compatibles.** Se aprueba el uso de:
   - **Phosphor Icons** (MIT) para la iconografía de producto;
   - **Roboto** (OFL-1.1 en Google Fonts) para la tipografía principal;
   - **Noto Sans Arabic/Hebrew/Georgian/SC** (OFL-1.1) o la fuente del sistema para scripts no cubiertos por Roboto;
   - **Material Symbols** (Apache-2.0) como alternativa de iconos si el spike visual lo justifica;
   - fuentes propias o de OFL para texto de marca, siempre con licencia compatible.
3. **Prohibido:** usar Google Sans u otras fuentes propietarias, iconos, fuentes, archivos de layout, animaciones o capturas de TiviMate incorporados como assets; copiar su logo, nombre, icono o paquete; o perseguir una copia literal píxel a píxel. Las capturas de referencia pueden usarse para medir y comparar, no como assets del producto.
4. **La especificación visual vive en [`docs/visual-spec.md`](../visual-spec.md).** Los tokens iniciales son una propuesta de arranque; AG-008 los contrasta con la referencia, los completa y los valida con el owner y con pruebas en TV. Las decisiones de layout/foco/movimiento se documentan allí y se implementan con el shell de UI que elija [ADR-0002](0002-ui-shell-spike.md).
5. **El QA visual forma parte de la definición de hecho:** pruebas en 1080p/4K, overscan, foco con D-pad, RTL, textos largos, estados de carga/error y rendimiento en TV de gama media. La comparación con la referencia se hace por parecido perceptual a distancia de sofá, no por un diff de píxeles.
6. **La alta fidelidad aumenta el riesgo legal y exige revisión específica.** Antes de una release pública se hará una revisión legal de comparación visual/trade dress y se confirmará que no se usan recursos o marcas ajenas. El alcance y el presupuesto de esa revisión se acuerdan aparte con el owner.
7. **No cambia el alcance excluido:** sin cuentas, activación, billing, nube, Google Drive, telemetría, publicidad, anti-tamper ni DRM circumvention.

## Alternativas consideradas

- **Quedarse en paridad funcional con una UI funcional pero no tan pulida.** Menor coste inicial y menor riesgo visual, pero no cumple el objetivo del owner y deja a TiviRust sin su principal diferencial de producto. Se descarta.
- **Copiar la UI de TiviMate píxel a píxel.** Maximiza el parecido y minimiza el esfuerzo de diseño, pero no sería clean-room de expresión y aumentaría el riesgo de obra derivada y de trade dress/marca; incompatible con el compromiso open source del proyecto. Se descarta.
- **Usar iconos/fuentes propietarios o incorporados desde el APK.** Innecesario: Phosphor, Roboto y Noto cubren la práctica totalidad y tienen licencias compatibles. Se descarta.
- **Adoptar un framework de UI desde ya para fijar tokens.** Prematuro: la shell sigue pendiente de ADR-0002; los tokens deben ser independientes de NSH o Compose.

## Consecuencias

- **Positivas:** expectativa de producto clara; los agentes saben qué significa la paridad visual y que TiviMate es la referencia; las licencias de iconos/fuentes quedan resueltas; la spec visual se convierte en un contrato revisable.
- **Costes y riesgos:** la alta fidelidad visual exige más trabajo de diseño, QA y revisión legal; el riesgo de similitud/trade dress sube y requiere revisión legal específica; el QA visual y de rendimiento es trabajo continuo, no una fase final.
- **Seguimiento:** AG-008 (completar spec/tokens), AG-004 (guía a escala), AG-001 (spike de shell), revisión legal antes de la primera release y una tarea de auditoría visual por release. Este ADR no elige el shell de UI ni decide la paleta definitiva; eso queda en ADR-0002 y `docs/visual-spec.md`.
