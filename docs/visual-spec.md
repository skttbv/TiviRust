# Especificación visual

**Estado:** Aprobada para Fase 1 (revisión del owner 2026-12-25) · **Fase:** 0, preparación de Fase 1 · **Última revisión:** 2026-12-25 · **Tarea:** AG-008 ([issue #10](https://github.com/skttbv/TiviRust/issues/10)) · **Rama:** `feat/wave2-ui-shell` (revisión ola 2)

**Registro de decisiones:** [§8.2](#82-decisiones-del-owner-sobre-el-sistema-visual-2026-12-25) · **Decisiones del owner:** [docs/decisions/2026-12-25-wave-2.md](decisions/2026-12-25-wave-2.md) · **Evidencia de la ola 2:** [docs/spikes/ui-shell.md](spikes/ui-shell.md) y [docs/spikes/guide-scale.md](spikes/guide-scale.md)

**Objetivo:** conseguir una experiencia visual de **alta fidelidad perceptual** a TiviMate en composición, densidad, foco, movimiento y pulido, con **diseño, marca, textos, iconografía y assets propios**. La referencia visual es TiviMate: se consulta y se mide; no es un port de recursos ajenos ni una copia literal píxel a píxel.

- Decisión y límites legales: [ADR-0004](adr/0004-visual-parity-and-open-assets.md) y [ADR-0005](adr/0005-tivimate-as-primary-reference.md).
- Acceso a la referencia y clean-room: [tivimate-reference.md](tivimate-reference.md) y [clean-room.md](clean-room.md).
- Alcance de Fase 1 y fases posteriores: [roadmap.md](roadmap.md) y [product-brief.md](product-brief.md).
- Este documento es un contrato vivo: si una decisión visual cambia, se actualiza aquí y en el PR que la implementa.

> **Qué es y qué no es esta entrega.** Es una **especificación completa y trazable** de tokens, geometría, inventario de pantallas y estados de Fase 1, foco D-pad, accesibilidad, movimiento y QA, contrastada con la referencia disponible. El owner la **aprobó para Fase 1 el 2026-12-25** con las decisiones D-01…D-13 ([registro](#82-decisiones-del-owner-sobre-el-sistema-visual-2026-12-25)); esa aprobación no equivale a paridad visual demostrada ni a verificación en TV real. **No** declara paridad visual completa, **no** elige shell de UI ([ADR-0002](adr/0002-ui-shell-spike.md) sigue siendo la decisión separada del spike AG-001) y **no** se ha verificado en TV real ni con TalkBack. En la ola 2 se construyó y midió un **prototipo de spike** en emulador (no producto) con datos sintéticos; su evidencia y límites están en [spikes/ui-shell.md](spikes/ui-shell.md) y [spikes/guide-scale.md](spikes/guide-scale.md).

## 0. Cómo leer esta especificación

### 0.1 Niveles de evidencia

Cada afirmación relevante se etiqueta con uno de estos niveles. En las tablas se usa la columna o marca correspondiente; en el texto, la etiqueta entre paréntesis.

| Etiqueta | Significado | Ejemplo |
|---|---|---|
| **OBSERVADO** | Leído o medido directamente en la referencia autorizada: captura, recurso descifrado, smali o manifiesto. Incluye cálculos deterministas sobre esos valores. | «La hoja lateral mide 720 px de ancho en capturas de 1920 y 2340» → 360 dp con 2 px/dp. |
| **INFERIDO** | Deducción razonada a partir de hechos observados, con la base indicada. | «La guía sin velo usaría `#101316` de fondo»: se obtiene al deshacer la atenuación. |
| **PROPUESTO** | Decisión de diseño propia de TiviRust, no atribuida a TiviMate. El conjunto se aprobó para Fase 1 en la revisión del owner del 2026-12-25; cada punto sigue sujeto a la validación en TV real. | La escala tipográfica de 10-foot, los tokens semánticos, la geometría de Fase 1. |
| **NO VERIFICADO** | Requiere app en marcha, TV real, TalkBack, medición de rendimiento o decisión del owner. No se ha podido comprobar. | Legibilidad a 2–3 m, latencia real de foco, overscan, RTL real, jank en gama media. |

Reglas de honestidad: lo **OBSERVADO** no se convierte en **PROPUESTO** sin decirlo; una preferencia estética no se presenta como medición; y ningún apartado declara paridad completa sin comparación real. El detalle de fuentes, capturas y mediciones está en [docs/design/reference-audit.md](design/reference-audit.md).

### 0.2 Fuente única de verdad y anexos

Los **tokens normativos** de color, tipografía, espaciado, forma, foco y movimiento viven en la [§3](#3-sistema-de-diseño-tokens); la geometría de componentes y overlays, en §4.2–§4.4. Este documento es su fuente única de verdad; los anexos son trazabilidad y se derivan de ellos:

| Anexo | Contenido | Relación con esta spec |
|---|---|---|
| [design/reference-audit.md](design/reference-audit.md) | Auditoría de la referencia: índice de capturas, paleta medida, geometría, tipografía, foco, timings de smali, huecos y límites. | Evidencia **OBSERVADO/INFERIDO**; no es normativo. |
| [design/contrast.md](design/contrast.md) | Cálculo WCAG 2.x de la paleta del borrador anterior y de la propuesta; tablas de texto, UI, foco, bordes y medios. | Tabla derivada de §3.1; la spec manda. |
| [design/wireframes.md](design/wireframes.md) | Wireframes propios de Fase 1, matriz de estados y notas de composición. | Ilustra §4–§6; si hay conflicto, manda el texto de la spec. |
| [design/qa-checklist.md](design/qa-checklist.md) | Checklist verificable de QA visual, accesibilidad, 1080p/4K, overscan, gama media, TalkBack, texto grande y 32 idiomas/RTL. | Operacionaliza §9. |

### 0.3 Resumen de cambios frente al borrador anterior

El borrador de partida tenía una dirección correcta (oscuro, guía protagonista, foco visible, densidad TV), pero sus tokens y medidas eran «valores iniciales para prototipar». Esta propuesta:

1. **Sustituye la paleta de arranque por una calibrada con la referencia y con contraste calculado.** La paleta anterior fallaba AA en `accent` sobre `bg.raised` (4.35:1) y `bg.focus` (3.52:1), texto blanco sobre `accent` (3.68:1) y `text.disabled` (3.38–4.11:1); además, el foco azul oscuro `#263244` apenas se distinguía del fondo (1.24–1.50:1) y `stroke.subtle` no servía como borde de control (1.25–1.52:1). La propuesta usa superficies y foco medidos en la referencia (`#101316` → `#1D2023` → `#2B2E31`; foco invertido `#E1E3E5`), con **0 parejas exigibles por debajo del umbral** ([cálculo completo](design/contrast.md)).
2. **Define un modelo de foco de dos señales** (inversión clara + texto oscuro; anillo blanco con filo oscuro donde no se puede invertir) en lugar de un solo relleno de bajo contraste.
3. **Fija geometría concreta para 960×540 dp** (1080p xhdpi; 4K equivalente), con safe area del 5 %, fila de guía de 48 dp, columna de canal de 224 dp, preview 16:9 de 256×144 dp, panel de información de 360 dp y hoja lateral de 360×486 dp, contrastada con las medidas observadas y con desviaciones razonadas.
4. **Completa tipografía, espaciado, radios, iconografía y movimiento** con licencias verificadas y atribución propuesta.
5. **Inventaría Fase 1** (guía, primer arranque, overlay de canales, reproductor, detalle, búsqueda, fuentes, editor, ajustes, acerca de/licencias, diálogos y estados) con wireframes propios, matriz de estados y mapa D-pad completo.
6. **Añade accesibilidad y QA operativos**: TalkBack, escalado de texto 1.0–2.0×, movimiento reducido, 32 idiomas/RTL (preparación desde Fase 1, QA completa en Fase 4), checklist perceptual para 1080p/4K, overscan y TV de gama media.

### 0.4 Lo que no se declara

- **No hay paridad visual completa declarada.** Existe una comparación estática contra 9 imágenes únicas de referencia y, desde la ola 2, observación de TiviMate 6.0.0 en emulador y un prototipo propio medido en emulador (ver [spikes/ui-shell.md](spikes/ui-shell.md)); no hay comparación lado a lado en TV real ni producto.
- **Aprobación del owner para Fase 1 (2026-12-25) sí; paridad y cierre no.** La aprobación de la spec no es aceptación de paridad visual: la revisión independiente del PR y la validación en TV real siguen pendientes.
- **No hay verificación en dispositivo real:** TV real, TalkBack, Switch Access, mando físico, overscan, 4K real, 32 idiomas y RTL real quedan como `NO VERIFICADO` y se listan en §8.3 y §9.4. El prototipo de la ola 2 se midió solo en emulador Android 15 (AVD de teléfono/tableta, 1920×1080, 320 dpi, `arm64-v8a`), que no sustituye a una TV real.
- **La spec no incorpora assets ni dependencias de producto:** sin fuentes, iconos, capturas ni binarios versionados; las licencias de §3.8 son la base para cuando se incorporen. El prototipo de spike de la ola 2 usa Compose for TV y datos sintéticos propios, con sus licencias y versiones en [spikes/ui-shell.md](spikes/ui-shell.md).

## 1. Norte y principios de diseño

La experiencia tiene que sentirse como un producto de TV maduro, no como una app móvil estirada:

1. **La guía manda.** La pantalla principal es una guía útil: qué se emite ahora, qué viene después, preview del canal y detalle del programa. Abrir la app lleva a la guía; el resto de pantallas son apoyo.
2. **El mando es la interfaz principal.** Todo se opera con D-pad. El foco siempre se ve, se mueve con previsibilidad y no se pierde al recargar, cambiar de grupo, cerrar un overlay o volver atrás.
3. **Densidad de TV, no móvil estirado.** Más información que en un móvil sin apretar: filas compactas, jerarquía clara, superficies oscuras, tipografía legible a 2–3 m.
4. **Rápido se siente mejor.** Respuesta de foco en el primer frame; transiciones cortas y sin rebotes; nada de animaciones decorativas que hagan esperar. La entrada del usuario nunca espera a una animación.
5. **Oscuro por defecto y por ahora único.** La referencia observada es oscura; los tokens parten de superficies casi negras y texto claro. Un tema claro no está en alcance y exigiría un set completo, no una inversión.
6. **El foco es una señal, no un color.** Se distingue por contraste de superficie, forma y texto oscuro/claro; nunca solo por un matiz de azul.
7. **Accesible y predecible por defecto.** Contraste AA, foco visible sobre fondos y vídeo, texto escalable hasta 200 %, movimiento reducido, TalkBack con etiquetas útiles, estados que no dependen solo del color.
8. **Identidad propia.** Misma sensación de calidad, no la misma marca: logo, icono, copy, iconografía, ilustraciones y animaciones son propios. La identidad propia es de expresión, no una excusa para reinterpretar la experiencia.
9. **Presupuesto de movimiento y rendimiento.** Si una animación o una sombra compite con la respuesta del mando o con el scroll de 3.000 canales, cae ella, no la respuesta.
10. **Propuesta antes que invención.** Cuando falta un dato, se escribe la pregunta y se marca `NO VERIFICADO`; no se rellena con una afirmación de dispositivo.

## 2. Método, referencia y clean-room

### 2.1 Referencia consultada

- **Referencia vigente:** TiviMate 6.0.0, ruta local autorizada `local/reference/tivimate/` (ignorada por Git), con manifiesto en su `README.md`. En esta sesión se han consultado:
  - 23 capturas en `screenshots/ui/` (8) y `screenshots/verify/` (15), que equivalen a **9 imágenes únicas**: el lote `verify/` repite byte a byte las mismas tomas (solo `c1_settings` es nueva). Resoluciones: 2340×1080 (emulador 5554/5556) y 1920×1080 (ADT-3). Son emuladores, no TV real.
  - 119 recursos XML descifrados en `decompiled/resources/` (layouts y pantallas de preferencias en XML binario Android), `decompiled/dec_res_manifest.tsv`, `decompiled/strings.tsv` y `decompiled/smali_orig/` para hechos de comportamiento y timings.
- **No consultado:** informes internos ni análisis de costes; no se ha accedido a otros directorios del workspace fuera de la referencia. No se usan datos reales, cuentas ni credenciales.
- **No disponible:** app en marcha, emulador conectado, TV real, capturas de RTL, textos largos, 4K, estados de carga/error/offline, foco en la guía, controles del reproductor o diálogos. La referencia estática cubre solo una parte del producto.

### 2.2 Cómo se midió y qué incertidumbre tiene

- **Capturas:** muestreo de píxeles con Pillow (color, bounding boxes de tinta, bandas de esquinas) y calibración **2 px = 1 dp (320 dpi)**, inferida porque la hoja lateral mide exactamente 720 px de ancho en 1920 y 2340 y los layouts declaran 16 dp de margen. En la ola 2 se confirmó en `emulator-5554` `wm size` 1920×1080 y `wm density` 320 (2 px/dp); para las capturas de 2340×1080 la calibración sigue siendo inferida (±5 %, `INFERIDO`).
- **Recursos:** lectura de XML binario Android con una sonda local desechable para extraer `textSize`, `dp`, `sp`, `maxLines`, `ellipsize`, colores literales y referencias; los valores de `values/` (colores y estilos con nombre) no están entre los 119 recursos, así que la paleta de superficies viene de píxeles y los hex de componentes se contrastan con ambos.
- **Smali:** lectura estática de utilidades de animación y del reproductor para duraciones y timeouts; no se ha grabado la pantalla ni medido tiempos reales. Las curvas de easing de foco están tras una fábrica ofuscada y quedan `NO VERIFICADO`.
- **Límite de la evidencia:** las capturas están mayoritariamente vacías o con EPG sin datos; la guía solo aparece atenuada por una hoja; no hay ninguna captura del foco dentro de la guía. Por eso el inventario, la matriz de estados, el mapa D-pad y gran parte de la geometría son **propuesta informada**, no calco.
- **Revisión ola 2 (2026-12-25, emulador `emulator-5554`):** la observación en marcha de TiviMate 6.0.0 en la imagen de teléfono Android 15 (1920×1080, 320 dpi, sin features `leanback`/`television`) muestra un **layout compacto de tarjetas** —preview 320×180 en (16,12), tarjeta de información ~592×180 en (352,12), lista plana sin rail/grupos visibles, filas de 39 dp y 320 dp/hora— y no el layout con rail+grupos del corpus estático `05`–`07` (ADT-3/5556). El APK instalado tiene el mismo SHA-256 que la referencia 6.0.0; la causa exacta (modo de UI/detección de TV) queda `NO VERIFICADO`. La spec mantiene la geometría TV aprobada (D-03) para 960×540 dp y el prototipo de la ola 2 la implementa; la diferencia se registra como límite de la comparación en emulador y se validará en TV real (NV-03/NV-10). Evidencia y medidas en [spikes/ui-shell.md](spikes/ui-shell.md).

### 2.3 Clean-room de expresión

- **Se puede:** consultar, medir y describir la referencia; usar valores medidos (hex, dp, ms) para construir un sistema propio equivalente; citar rutas y pantallas para trazabilidad; adjuntar capturas de referencia al PR si aportan comparación.
- **No se puede ni se ha hecho:** copiar o versionar layouts, XML, smali, cadenas, iconos, fuentes, animaciones, logo, icono de app, paquete ni capturas de TiviMate; usar recursos del APK como assets; transcribir nombres reales de canales o grupos de las capturas; incluir informes internos.
- **Capturas:** las de referencia solo pueden estar en `local/reference/tivimate/screenshots/` (ignorado) o adjuntarse al PR; **ninguna** se versiona en `docs/`. Los wireframes de [docs/design/wireframes.md](design/wireframes.md) son propios, en texto, con datos sintéticos (`Canal Demo NN`, dominios `.invalid`).
- **Dato sintético:** todos los ejemplos de copy, canales, programas, fuentes y URLs de esta spec son inventados. Los canales reales que aparecen en las capturas de referencia no se transcriben ni se reutilizan.
- **Assets:** este PR no añade fuentes, iconos, imágenes, dependencias ni binarios. Las licencias de §3.8 son la base para incorporarlos en tareas de implementación posteriores.

### 2.4 Referencia consultada por área

| Área | Fuente principal | Alcance de la observación |
|---|---|---|
| Paleta y superficies | `screenshots/ui/01`, `03`, `07`, `08`; `screenshots/verify/c1_settings.png`; `05`/`06` | Fondo, hoja, tarjeta, foco, acento, insignias, texto sobre vídeo. Semánticos no observados. |
| Geometría de hoja y guía | `05`, `06`, `07`; `res_25l19rg8.xml`, `res_1vs1j3h3.xml`, `res_21dd42iQ.xml`, `res_385f3m0V.xml` | Hoja 360×508 dp; fila 36+4 dp; preview 16:9; rail/grupos; reproductor. Guía siempre atenuada. |
| Tipografía | Recursos (tamaños `sp`, `tnum`) y bandas de tinta de capturas | Uso dominante 12–16 sp; familia/peso/interlineado no verificables; propuesta 10-foot. |
| Foco y selección | `07` (foco en fila), `01`/`03` (botón primario), `05`–`07` (selección oscura atenuada) | Foco = relleno claro + texto oscuro; selección = relleno oscuro + acento. Sin captura de foco en guía. |
| Movimiento | `decompiled/smali_orig/` (utilidades de animación y timeouts) | Duraciones base 150/250 ms, fades 450/150 ms, popup 0,95→1, timeouts 60 s/10 s (atribución inferida). Sin medición en pantalla. |
| Pantallas y estados | Capturas + recursos de preferencias y layouts | Solo vacío inicial, about, ajustes, opciones de lista, guía con EPG vacío y overlay de reproducción. **No** hay carga/error/offline/búsqueda/diálogos/RTL. |
| Comportamiento D-pad | Recursos de ajustes, smali y `strings.tsv` | Existe remapeo de botones y ajustes de comportamiento; los defaults y recorridos reales quedan `NO VERIFICADO`. |

## 3. Sistema de diseño: tokens

> **Fuente única de verdad.** Esta sección define los tokens. Los anexos y wireframes los referencian por nombre; cualquier cambio se hace aquí primero. Los valores de color se justifican con el [cálculo de contraste](design/contrast.md) y con la [auditoría de referencia](design/reference-audit.md). Los tokens son **propuesta propia**; coinciden con valores medidos donde la fidelidad lo aconseja.

### 3.1 Color

#### Principios

- **Tema oscuro, jerarquía por superficie.** `bg.base` → `bg.surface` → `bg.raised` → `bg.pressed`. La separación se hace por tono y scrim, no por sombras ni bordes llamativos. El borde de 1 dp se reserva para separadores (`border.subtle`) y para controles que necesitan límite perceptible (`border.control`, ≥3:1).
- **Foco invertido.** El foco cambia el fondo a `focus.fill` y el contenido a `text.inverse` (modelo A); donde no se puede invertir se usa anillo `focus.ring` + filo `focus.edge` (modelo B). Se elige porque es lo observado en la referencia (fila enfocada y botón primario) y porque supera con holgura el 3:1 de componentes.
- **Acento para significado, no decoración.** `accent` se usa en enlaces, iconos activos, línea de «ahora», barra de progreso, cabeceras de sección, indicador de canal actual y foco que no es inversión. No se usa para texto largo ni para fondos extensos.
- **Semánticos con contenedor.** Cada estado (`danger`, `success`, `warning`, `info`) tiene color de texto/icono, contenedor tenue (`.subtle`) y texto sobre contenedor (`.onSubtle`). Nunca se transmite un estado solo por color: va con icono y texto.
- **Sin negros ni blancos puros en superficies grandes.** Los fondos son `#101316`/`#1D2023`/`#2B2E31`; los textos, `#E8EBEE`/`#B4BEC9`. El blanco puro queda para el anillo de foco y para texto sobre vídeo con scrim.
- **Vídeo y overlays.** Sobre vídeo no se coloca texto sin placa o scrim: `overlay.media.plate` (88 %), `overlay.media.strong` (94 %) o `overlay.media.dim` (80 %). Los ratios de [design/contrast.md](design/contrast.md) están calculados sobre el peor caso (vídeo blanco puro).

#### 3.1.1 Superficies y fondos

| Token | Valor | Uso |
|---|---|---|
| `bg.base` | `#101316` | Fondo global de la app: lienzo de la guía, búsqueda, fuentes, editor, licencias. Medido en el vacío de la referencia. |
| `bg.surface` | `#1D2023` | Hojas laterales (Ajustes, Detalle, menú contextual, overlay de canales), celdas de programa, campos y tarjetas de primer nivel. Medido en la hoja de la referencia. |
| `bg.raised` | `#2B2E31` | Superficie elevada dentro de una hoja: tarjetas de lista, botón secundario, menú, controles neutros. Medido en las tarjetas de la referencia. |
| `bg.inset` | `#060809` | Pozos de entrada, fondo de vista previa sin señal/letterbox y fondo de overlays opacos. |
| `bg.pressed` | `#333B45` | Estado pulsado transitorio en filas/controles que no están en foco (feedback de long-press y pulsación antes de soltar). |
| `bg.scrim` | velo `#000000` al 60 % (compuesto sobre `bg.base`: `#060809`) | Velo modal/atenuación sobre la app: capa negra al 60 %; su compuesto sobre `bg.base` es `#060809`, el valor medido en la referencia. No usar `#060809` al 60 % (daría `#0A0C0E`). |
| `selection.fill` | `#23384F` | Selección persistente sin foco: grupo activo, filtro activo, canal actual. Distinta de `focus.fill`. |
| `focus.fill` | `#E1E3E5` | Relleno de foco invertido (modelo A) y de botón primario. Medido en la fila enfocada y el botón primario de la referencia. |
| `focus.ring` | `#FFFFFF` | Anillo de foco de 3 dp (modelo B). |
| `focus.edge` | `#060809` | Filo oscuro de 2 dp por fuera del anillo o del relleno de foco para garantizar visibilidad sobre vídeo o fondos claros. |
| `skeleton.base` | `#2E3740` | Forma base de skeleton (decorativa, estática con movimiento reducido). |
| `skeleton.highlight` | `#414D59` | Brillo de skeleton (solo si el movimiento está permitido; nunca con movimiento reducido). |

**Capas translúcidas sobre vídeo** (se componen con alfa sRGB; los ratios de texto se calculan sobre el peor caso, vídeo blanco puro):

| Token | Capa | Compuesto sobre blanco | Compuesto sobre negro | Uso |
|---|---|---|---|---|
| `overlay.media.dim` | `#060809` al 80 % | `#38393A` | `#050708` | Atenuar vídeo bajo diálogos/overlays modales que no son placa de controles. |
| `overlay.media.plate` | `#060809` al 88 % | `#242627` | `#050708` | Placa de controles/info del reproductor y bandas con texto sobre vídeo. |
| `overlay.media.strong` | `#060809` al 94 % | `#151718` | `#060808` | Scrim fuerte en la banda de metadatos y en la barra superior; gradiente hasta este valor. |

> **Regla de scrim:** toda banda con texto sobre vídeo alcanza al menos `overlay.media.plate` (88 %) de opacidad efectiva en la zona del texto, y `overlay.media.strong` (94 %) donde haya texto secundario o terciario. Un texto nunca se apoya directamente en vídeo sin placa/scrim. El detalle de gradientes está en §4.3.

#### 3.1.2 Texto e iconos

| Token | Valor | Uso |
|---|---|---|
| `text.primary` | `#E8EBEE` | Títulos, nombres de canal, etiquetas de acción, texto de diálogo. |
| `text.secondary` | `#B4BEC9` | Descripciones, metadatos, horas, ayudas. Sustituye al `#606060` de la referencia, que no cumple AA. |
| `text.tertiary` | `#9CA7B3` | Texto auxiliar de menor énfasis (contadores, notas de apoyo no críticas). |
| `text.disabled` | `#8C97A3` | Contenido no disponible o acción deshabilitada; siempre acompañado de explicación o texto de estado. No usar como única señal de estado. |
| `text.inverse` | `#0B0E12` | Texto e iconos oscuros sobre superficies claras: foco, botón primario, chips activos, insignias. |
| `text.on-accent` | `#06121E` | Texto/icono oscuro sobre relleno `accent`/`info`/`success`/`warning`/`danger` cuando el relleno es claro. |
| `text.on-media` | `#FFFFFF` | Texto principal sobre vídeo o placa de medios (siempre con scrim/placa). |
| `text.on-media.secondary` | `#D5DAE0` | Metadatos sobre vídeo: solo sobre `overlay.media.plate` o `strong`. |
| `text.on-media.tertiary` | `#B9C2CC` | Texto auxiliar sobre vídeo: solo sobre `overlay.media.strong`. |

#### 3.1.3 Acción y foco

| Token | Valor | Uso |
|---|---|---|
| `action.primary.fill` | `#E1E3E5` | Relleno de botón primario (acción recomendada). Medido en el botón primario de la referencia. |
| `action.primary.pressed` | `#C9CED4` | Botón primario pulsado. |
| `action.primary.fg` | `#0B0E12` | Texto/icono del botón primario. |
| `action.secondary.fill` | `#2B2E31` | Relleno de botón/chip/control secundario en estado normal. |
| `action.secondary.fg` | `#E8EBEE` | Texto/icono de botón secundario. |
| `focus.fill` | `#E1E3E5` | Relleno de foco invertido (modelo A) y de botón primario. |
| `focus.ring` | `#FFFFFF` | Anillo de foco de 3 dp (modelo B). |
| `focus.ring.offset` | 2 dp | Hueco entre el borde de la pieza y el anillo (muestra la superficie de fondo). |
| `focus.edge` | `#060809` | Filo oscuro de 2 dp pegado por fuera del anillo o del relleno de foco; separa del vídeo o fondos claros. |
| `text.inverse` | `#0B0E12` | Contenido del elemento enfocado por inversión. |

**Estados de foco, selección y énfasis** (se detallan en §3.5):

- **Foco (efímero):** el elemento con el foco del mando. Modelo A: `focus.fill` + `text.inverse` (y `focus.edge` si está sobre vídeo o superficie no garantizada). Modelo B: anillo `focus.ring` 3 dp + `focus.edge` 2 dp por fuera, para piezas claras o que no se pueden invertir.
- **Selección/actual (persistente):** `selection.fill` + texto `text.primary` + indicador `accent` (barra o icono). Se combina con el foco: si el elemento seleccionado recibe foco, pasa a `focus.fill` y su indicador se vuelve `text.inverse`.
- **Primario:** `action.primary.fill` + `action.primary.fg`. Si un botón primario recibe foco, añade `focus.edge` + `focus.ring` por fuera (modelo B), porque ya es claro.
- **Pulsado:** `bg.pressed`/`action.primary.pressed` mientras se mantiene OK; en long-press, el feedback aparece de inmediato y se confirma con acción contextual.
- **Deshabilitado:** `text.disabled` + `bg.raised`; el control no es enfocable y explica el motivo en texto o en el estado accesible.

#### 3.1.4 Acento y semánticos

| Token | Valor | Uso |
|---|---|---|
| `accent` | `#90CAF9` | Enlaces, iconos activos, indicador de selección, línea de «ahora», barra de progreso, cabeceras de sección. Medido en la referencia. |
| `accent.pressed` | `#6FB3E8` | Relleno de acento pulsado. |
| `accent.fill` | `#90CAF9` | Relleno de acento para toggles activos, chips activos y botones de acento. |
| `accent.subtle` | `#15324A` | Fondo teñido de acento: celda de programa en emisión, chip activo, fila informativa. |
| `accent.onSubtle` | `#CDE9FF` | Texto/icono sobre `accent.subtle`. |
| `danger` | `#FF8A85` | Errores, acciones destructivas y texto de alerta; relleno de botón destructivo con `danger.on`. |
| `danger.on` | `#1B0707` | Texto/icono sobre relleno `danger`. |
| `danger.subtle` | `#3B1C1F` | Fondo de banners/avisos de error. |
| `danger.onSubtle` | `#FFC5C0` | Texto/icono sobre `danger.subtle`. |
| `success` | `#34D399` | Confirmaciones y estado correcto. |
| `success.on` | `#04150F` | Texto/icono sobre relleno `success`. |
| `success.subtle` | `#10342A` | Fondo de banners de éxito/estado correcto. |
| `success.onSubtle` | `#9CF0CE` | Texto/icono sobre `success.subtle`. |
| `warning` | `#FBBF24` | Avisos y advertencias. |
| `warning.on` | `#1A1200` | Texto/icono sobre relleno `warning`. |
| `warning.subtle` | `#3A2B0F` | Fondo de banners de aviso. |
| `warning.onSubtle` | `#FFE2A6` | Texto/icono sobre `warning.subtle`. |
| `info` | `#90CAF9` | Información y estados neutros; alias semántico de `accent`. |
| `info.on` | `#06121E` | Texto/icono sobre relleno `info`. |
| `info.subtle` | `#15324A` | Fondo de banners informativos. |
| `info.onSubtle` | `#CDE9FF` | Texto/icono sobre `info.subtle`. |

Los colores semánticos **no se observaron** en la referencia (van por referencias de recurso no descifradas); son propuesta propia con contraste calculado.

#### 3.1.5 Bordes, foco, medios y reproductor

| Token | Valor | Uso |
|---|---|---|
| `border.subtle` | `#363F49` | Separadores decorativos de 1 dp; **no** basta como borde de control. |
| `border.control` | `#77828E` | Borde de 1 dp de campos, botones contorneados y agrupadores que necesitan límite perceptible (≥3:1). |
| `player.progress.track` | `#77828E` | Pista de la barra de progreso/tiempo sobre scrim. |
| `player.progress.fill` | `#FFFFFF` | Relleno de la barra de progreso/tiempo sobre scrim. |
| `focus.ring` | `#FFFFFF` | Anillo de foco de 3 dp. |
| `focus.edge` | `#060809` | Filo oscuro de 2 dp del foco. |
| `overlay.media.dim` / `.plate` / `.strong` | ver §3.1.1 | Capas translúcidas sobre vídeo. |

#### 3.1.6 Reglas de uso y pares aprobados

- **Texto sobre superficie:** `text.primary`/`text.secondary`/`text.tertiary` sobre `bg.base`, `bg.surface`, `bg.raised`, `bg.pressed` y `selection.fill`; `text.disabled` solo sobre `bg.base`/`bg.surface`/`bg.raised` (≥4.60:1) y nunca como única señal. `accent`, `danger`, `success`, `warning` como texto/icono sobre superficies oscuras y `*.subtle` de su familia.
- **Texto sobre relleno claro:** `text.inverse` sobre `focus.fill`, `action.primary.fill`, `action.primary.pressed`; `text.on-accent` sobre `accent.fill`, `accent.pressed`, `danger` (usar `danger.on`), `success` (`success.on`), `warning` (`warning.on`).
- **Texto sobre vídeo:** solo `text.on-media*` sobre `overlay.media.plate` o `strong`; `accent`/`danger`/`progress` solo sobre esas placas.
- **Estados:** ningún estado se comunica solo por color. Foco = inversión/anillo + forma; selección = relleno + barra/icono; error = icono + texto + contenedor; offline = icono + texto; favorito = estrella rellena + etiqueta accesible; grabando = icono + texto.
- **Contraste mínimo:** WCAG 2.x AA — texto normal 4.5:1; texto grande (≥24 px o ≥18.66 px en negrita; en la práctica nuestros `title`/`heading`/`display`) 3:1; componentes/indicadores/foco 3:1. Los ratios calculados están en [design/contrast.md](design/contrast.md); **0 parejas exigibles por debajo del umbral** en la propuesta.
- **Ojo con el foco sobre vídeo claro:** el blanco puro sobre vídeo blanco da 1:1; por eso el modelo B lleva `focus.edge` `#060809` de 2 dp por fuera (20.07:1 sobre blanco) y el modelo A sobre vídeo lleva filo oscuro alrededor del relleno claro. No se usa el vídeo como fondo directo de un foco sin estas estructuras.
- **No se usan:** `bg.base` como texto, `accent` como fondo de párrafos, ni blanco puro como texto general sobre superficies claras. `#606060` de la referencia (texto secundario atenuado) no se adopta: 2.60:1 sobre `#1D2023`.

### 3.2 Tipografía

**Familia y pesos (`PROPUESTO`):**

- **Principal:** **Roboto** (OFL-1.1), pesos **400 Regular**, **500 Medium** y **700 Bold**. No se usa negrita sintética ni pesos intermedios no incluidos.
- **Fallback por script (OFL-1.1):** Noto Sans Arabic, Hebrew, Georgian y SC (los citados en [ADR-0004](adr/0004-visual-parity-and-open-assets.md)) y, si la matriz de 32 idiomas de Fase 4 lo exige, las variantes Noto Sans de los scripts restantes (p. ej. Devanagari, Bengali, Tamil, Telugu, Thai). Roboto cubre latín, griego y cirílico; **no** se asume cobertura de árabe, hebreo, georgiano, CJK, índicos ni tailandés. El fallback se elige por locale. La ampliación de familias Noto por script se incorpora en Fase 4, cuando se cierre la lista de idiomas (D-08, VIS-08).
- **Cobertura y métricas:** las fuentes no se han descargado ni empaquetado todavía; la atribución y licencias están en §3.8. Noto Sans Arabic/Hebrew tienen ascendentes/descendentes y proporciones distintas: las alturas de línea y los recortes se prueban por idioma; no se fijan alturas de fila que corten diacríticos.
- **Números:** cifras tabulares (`tnum`) para reloj, contadores, números de canal, horas y duraciones. Formato de fecha/hora/número del locale; no se concatena «:» a mano sin aislamiento bidi.

**Escala (`PROPUESTO`; la referencia usa sobre todo 12–16 sp, aquí se sube para 10-foot y se valida en TV real):**

| Token | Tamaño / interlineado | Ratio | Peso | Líneas máx. | Uso principal en Fase 1 | Escalado de texto |
|---|---|---|---|---|---:|---|
| `type.display` | 44 / 52 sp | 1.18 | 500 | 1–2 | Reservado para reloj/hero o cifra grande de estado vacío. **No se usa para texto esencial en Fase 1.** | Visual acotado a 1.3×; es decorativo y tiene alternativa accesible. |
| `type.title` | 32 / 40 sp | 1.25 | 500 | 2 | Títulos de páginas completas (Fuentes, Buscar, Editor, Licencias) y titular del estado vacío principal. | Escala completa hasta 2.0×; 2 líneas y alto variable. |
| `type.heading` | 24 / 32 sp | 1.33 | 500 | 2 | Títulos de hojas, overlays y diálogos; reloj del reproductor; nombre de programa en el detalle. | Escala completa hasta 2.0×. |
| `type.body` | 20 / 28 sp | 1.40 | 400 (500 énfasis) | 2 en tarjeta/guía; libre con scroll en panel | Texto general, descripciones, diálogo, campos de formulario, título de programa en reproductor e info, nombre en overlay de canales. | Escala completa hasta 2.0×; filas y controles crecen. |
| `type.caption` | 16 / 24 sp | 1.50 | 400; **500 para etiquetas** | 1–2 | Metadatos, horas, etiquetas de filas/ajustes, nombres y títulos en la guía, botones, chips, ayudas, estados. **Mínimo para texto esencial.** | Escala completa hasta 2.0×; permitir 2 líneas; nunca truncar horas. |
| `type.micro` | 14 / 20 sp | 1.43 | 500 | 1 | Insignias cortas no esenciales (HD, FPS, audio), contadores, cabeceras de sección en `accent`, overline. **Nunca acciones ni texto crítico.** | Escala hasta 2.0×; si no cabe, se sustituye por `caption` o se oculta (no esencial). |

**Reparto por componente (Fase 1):**

- Título de página (Fuentes, Buscar, Editor, Licencias): `type.title` 32/40 w500.
- Título de hoja/overlay/diálogo: `type.heading` 24/32 w500. Título de estado vacío: `type.title`.
- Canal en guía (columna y celdas): `type.caption` 16/24 w500; hora del programa: `type.micro` 14/20 en `text.secondary` (no esencial si se recorta) o `type.caption` según celda; el panel de información da el título completo.
- Panel de información: nombre de canal `type.caption` w500 en `accent`; título `type.body` 20/28 w500 (2 líneas); meta `type.caption` 16/24; siguiente programa `type.caption` w500; descripción `type.caption` 16/24 (2–3 líneas) con el texto completo en el detalle.
- Reproductor: título `type.body` 20/28 w500 en `text.on-media`; meta `type.caption` 16/24 en `text.on-media.secondary`; siguiente `type.caption`; insignias `type.micro` 14/20 w500 sobre `action.primary.fill`/`text.inverse`; reloj `type.heading` 24/32 w500; barra superior `type.caption` 16/24 w500.
- Ajustes/hojas: título `type.heading`; etiqueta de fila `type.caption` 16/24 w500; valor `type.caption` 16/24 w400 en `text.secondary`; cabecera de sección `type.micro` 14/20 w500 en `accent` (sin mayúsculas forzadas).
- Diálogo: título `type.heading`; mensaje `type.body` 20/28; botones `type.caption` 16/24 w500.
- Vacío: icono 64 dp; título `type.title` 32/40; mensaje `type.body` 20/28 en `text.secondary`; botones `type.caption` w500.
- Toast: `type.caption` 16/24 w500 en `text.inverse` sobre `action.primary.fill`.

**Reglas:**

- **Interlineado como ratio** (1.18–1.50) y no solo como sp fijo: se recalcula con el tamaño efectivo al escalar el texto; evita solapes en árabe, hebreo e índicos. En Android/Compose: `lineHeight = ratio × fontSize`.
- **Pesos:** 400 para cuerpo y descripciones; 500 para títulos, etiquetas, botones, nombres de canal y énfasis; 700 solo para énfasis máximo puntual o cifras hero. El foco no cambia el tamaño de fuente.
- **Sin `textAllCaps` sostenido ni tracking positivo en árabe/hebreo.** Las cabeceras de sección van en `type.micro` con color `accent`, capitalización normal. Las insignias pueden ir en mayúsculas cortas (HD, FPS) con `type.micro`.
- **Sin itálica sintética** ni itálica para UI: el énfasis se hace con peso o color.
- **Sin marquee.** La referencia usa `ellipsize=marquee` en 23 atributos de layout repartidos en 21 ficheros XML; TiviRust no lo usa (movimiento involuntario, mala lectura con TalkBack). Se usa elipsis al final + texto completo en panel/accesible, o scroll de descripción cuando aplica.
- **Nada de texto esencial por debajo de `type.caption` (16 sp).** `type.micro` (14 sp) se reserva a insignias y contadores no esenciales.
- **Legibilidad 10-foot (`PROPUESTO`, `NO VERIFICADO`):** a 2–3 m en TV de 40–65", el cuerpo general es `type.body` 20 sp, el texto esencial mínimo `type.caption` 16 sp, títulos `type.title` 32 sp, reloj 24 sp. Validar en al menos dos TV reales de gama distinta, a 2–3 m, en 1080p y 4K, con brillo bajo/medio/alto. La referencia usa 12–16 sp de forma dominante (recuento de tamaños y atributos de los 119 recursos en la [auditoría de referencia](design/reference-audit.md), §3.7); la subida es una desviación intencionada de accesibilidad, no un descuido.

**Desbordamiento y texto completo:** las acciones nunca se elipsan (crecen en alto o pasan a 2 líneas); horas y rangos no se elipsan (ensanchar o 2 líneas); títulos de canal/programa admiten 2 líneas + elipsis con texto completo en el panel y en la etiqueta accesible; descripciones tienen scroll en el panel de detalle; nombres de canal a 2 líneas en overlay; insignias no esenciales pueden elidirse. Cualquier texto con elipsis expone su cadena completa a TalkBack.

### 3.3 Espaciado

Base de 4 dp; ocho pasos (`PROPUESTO`). No se usan valores arbitrarios fuera de escala salvo medidas de componente justificadas en §4.

| Token | Valor | Uso típico |
|---|---:|---|
| `space.1` | 4 dp | Separación mínima icono-texto en micro-insignias; padding vertical de celdas pequeñas; gap entre barras. |
| `space.2` | 8 dp | Gap entre chips/insignias; padding vertical de filas; margen interior de píldoras; separación icono-texto en listas densas. |
| `space.3` | 12 dp | Gap icono-texto en filas y botones; separación entre botones; gap vertical entre tarjetas. |
| `space.4` | 16 dp | Padding horizontal de filas y celdas; padding interior de tarjetas; gap de cuadrícula; margen de estado vacío. |
| `space.5` | 24 dp | Padding de hojas/paneles; separación entre secciones; margen horizontal de diálogo; padding de detalle. |
| `space.6` | 32 dp | Padding de estado vacío; separación entre bloques de estado vacío; margen vertical de hojas. |
| `space.7` | 48 dp | Safe area horizontal; separación de bloques hero; altura mínima de objetivo. |
| `space.8` | 64 dp | Separación vertical amplia de estado vacío; margen de overscan máximo recomendado. |

Los paddings observados en recursos (16 dp ×19, 12 dp ×9, 8 dp ×7, 24 dp ×4) y márgenes (12 dp ×51, 16 dp ×30, 8 dp ×26, 24 dp ×14) caen dentro de la escala; el recuento y el método están en las [mediciones agregadas](design/reference-audit.md) (§3.7).

### 3.4 Radios, bordes y elevación

| Token | Valor | Uso |
|---|---:|---|
| `radius.xs` | 4 dp | Barras de progreso/track, indicadores finos, miniaturas pequeñas. |
| `radius.sm` | 8 dp | Filas, celdas de guía, tarjetas internas de hoja, campos, botones de icono cuadrados. |
| `radius.md` | 12 dp | Hojas laterales, diálogos, preview, overlays, menú contextual. |
| `radius.pill` | 999 dp (mitad de altura) | Botones, chips, insignias, toggles, píldoras de estado. |
| `border.hairline` | 1 dp | Separadores; borde de `border.subtle` o `border.control` según necesidad. |
| `focus.ring.width` | 3 dp | Anillo de foco (modelo B). |
| `focus.ring.offset` | 2 dp | Hueco entre la pieza y el anillo (modelo B). |
| `focus.edge.width` | 2 dp | Filo oscuro del foco (modelos A sobre vídeo y B), pegado por fuera. |

- **Radios observados:** hoja ≈12 dp; fila enfocada ≈8 dp; botones en píldora; preview ≈12 dp. Se conservan 8/12/píldora y se añade 4 dp para piezas pequeñas. Los diálogos usan 12 dp (no observados; coherente con la hoja).
- **Sin sombras en listas, filas ni tarjetas.** La jerarquía se hace por superficies (`bg.base` → `bg.surface` → `bg.raised`), `border.subtle`/`border.control` y scrim. Las hojas/diálogos pueden usar una elevación discreta (`elevation.panel` 4 dp, `elevation.menu` 8 dp) solo si la shell la necesita para ordenar capas; nunca se anima la elevación ni se usa sombra como único separador. En TV de gama media, las sombras difusas grandes se evitan.
- **Bordes de foco:** nunca un borde de 1 dp como única señal de foco.

### 3.5 Foco, selección y énfasis

La referencia distingue tres estados que no deben confundirse (observado en capturas y reforzado por los ajustes de apariencia de la referencia):

| Estado | Señal visual | Tokens | Dónde |
|---|---|---|---|
| **Foco** (efímero, sigue al mando) | Inversión: fondo claro + texto/icono oscuro. Sobre vídeo/fondo no garantizado, filo oscuro exterior. Si la pieza ya es clara o no se puede invertir: anillo blanco 3 dp + filo oscuro 2 dp. | `focus.fill` + `text.inverse` + `focus.edge`; o `focus.ring` + `focus.edge` | Todo elemento enfocable. |
| **Selección/actual** (persistente) | Fondo oscuro azulado + texto claro + indicador de acento (barra en el borde start, icono de reproducción o icono relleno). | `selection.fill` + `text.primary` + `accent` | Grupo activo, filtro activo, canal actual, pestaña activa. |
| **Énfasis** (jerarquía) | Acento en texto/icono o relleno claro de acción primaria. | `accent`, `accent.subtle`, `action.primary.fill` | Cabeceras de sección, enlaces, botón primario, línea de «ahora», programa en emisión. |

Reglas:

1. **Foco siempre visible**, también con brillo bajo y sobre vídeo claro. No se confía en un cambio sutil de tono. El foco nunca se tapa con la hoja, el teclado o los controles.
2. **Una sola pieza enfocada** en todo momento. Cuando hay una hoja/diálogo abierto, el foco queda atrapado dentro y el fondo no es enfocable.
3. **Foco y selección pueden coexistir:** si el canal actual recibe foco, su fila pasa a `focus.fill` + `text.inverse`; el indicador de reproducción se vuelve `text.inverse` y se mantiene la barra de acento en el borde start (que pasa a `text.inverse` o se conserva como forma). Nunca se pierde la indicación de «canal actual» al enfocarlo.
4. **Foco y modelo B:** se usa anillo cuando la pieza es clara (botón primario, toggle activo, chip activo) o no se puede invertir sin destruir contenido (miniaturas, preview, tarjetas con imagen). Geometría: **hueco de 2 dp** entre el borde de la pieza y el anillo (muestra el fondo), **anillo blanco de 3 dp** y **filo `focus.edge` de 2 dp pegado por fuera del anillo**; huella total **7 dp** fuera del borde (2+3+2). No se usa `scale` ni sombra para indicar foco.
5. **Transición de foco:** intercambio de estado en el primer frame; opcionalmente color/opacidad ≤90 ms, interrumpible, sin mover geometría ni escalar. Un foco nuevo cancela cualquier animación anterior; nunca se encola.
6. **Foco inicial y memoria:** ver §6.

### 3.6 Movimiento

**Evidencia de la referencia (`OBSERVADO` en smali; atribución `INFERIDA`; sin medición en pantalla):** utilidades con **150 ms** por defecto y **250 ms** en una variante (probable mostrar/enfocado); fades genéricos de **450 ms** con atajo de **150 ms**; reaparición de popup con alpha 0→1 y escala **0,95→1,0**; animación de progreso a **150 ms**; timebar `150 ms × factor`; timeouts de `CustomPlayerControlView` de **60 000 ms** y **10 000 ms** (probable auto-ocultado/paneles). Curvas de easing de foco **no verificables**. No hay `duration` en los recursos descifrados.

**Propuesta (`PROPUESTO`; validar en TV real):**

| Token | Duración | Easing | Uso | Con movimiento reducido |
|---|---:|---|---|---|
| `motion.focus` | 0 ms de retardo; intercambio inmediato; opcional 90 ms solo color/opacidad | lineal / estándar | Cambio de foco y estado | 0 ms |
| `motion.press` | 90 ms | estándar | Feedback de pulsación | 0–90 ms solo color |
| `motion.panel.enter` | 180 ms | `cubic-bezier(0.2, 0, 0, 1)` (decelerar) | Apertura de hoja/overlay lateral | 0 ms o crossfade ≤100 ms sin desplazamiento |
| `motion.panel.exit` | 140 ms | `cubic-bezier(0.4, 0, 1, 1)` (acelerar) | Cierre de hoja/overlay | 0 ms |
| `motion.screen.enter` | 220 ms | estándar | Cambio de pantalla (fade + ≤8 dp) | corte directo |
| `motion.screen.exit` | 180 ms | acelerar | Salida de pantalla | 0 ms |
| `motion.dialog.enter` | 180 ms (scrim 150 ms) | estándar | Diálogo y scrim | 0 ms |
| `motion.dialog.exit` | 140 ms (scrim 120 ms) | acelerar | Cierre de diálogo | 0 ms |
| `motion.controls.show` | 150 ms | estándar | Aparición de controles/info del reproductor | 0 ms |
| `motion.controls.hide` | 200 ms | acelerar | Ocultación de controles | 0 ms |
| `motion.toast` | 150 ms entrada / 150 ms salida | estándar | Toast | 0 ms |
| `motion.skeleton` | ciclo ≥1600 ms | lineal | Shimmer de skeleton (solo si está permitido) | Estático, sin shimmer |
| `motion.spinner` | 1000 ms por vuelta | lineal | Carga indeterminada | Estático + texto «Cargando…» o barra determinada |
| `motion.autohide.controls` | 5000 ms visible | — | Auto-ocultado de controles/info del reproductor | Igual; se reinicia con cualquier tecla; no oculta mientras el foco/TalkBack está dentro |
| `motion.autohide.osd` | 3000 ms visible | — | OSD de zapping (canal/programa) | Igual |
| `motion.autohide.toast` | 4000 ms (6000 ms si hay acción o texto largo) | — | Toast | Igual |

- **Estándar:** `cubic-bezier(0.2, 0.0, 0.0, 1.0)`; **acelerar:** `cubic-bezier(0.4, 0.0, 1.0, 1.0)`. Son curvas independientes de la shell; no eligen NSH ni Compose.
- **Respuesta percibida ≤120 ms:** el cambio visual de foco ocurre en el primer frame tras la pulsación. Cualquier animación de color ≤90 ms es cosmética y no retrasa la percepción. Si hay jank, se elimina primero la animación, nunca la respuesta.
- **Sin rebotes, muelles, overshoot ni zoom.** Las transiciones de pantalla no son diapositivas largas ni zooms; como máximo fade + 8 dp. Nada de parallax, blur, sombras animadas, marquee ni animación de `width/height/padding` en listas.
- **No bloquear la entrada:** una pulsación durante una animación se procesa de inmediato y cancela/acorta la animación; el zapping rápido no encola transiciones.
- **Skeleton:** aparece solo tras ~300 ms de espera si no hay datos (evita parpadeo en cargas rápidas); es decorativo y no sustituye al foco ni al contenido accesible. Con shimmer, ciclo lento ≥1,6 s y bajo contraste; con movimiento reducido es estático.
- **Auto-ocultado:** los controles/info del reproductor y el OSD desaparecen tras el tiempo indicado; cualquier tecla reinicia el temporizador; con TalkBack activo o foco dentro de los controles no se oculta. El OSD de zapping no tapa el vídeo más de lo necesario.
- **No se usan** animaciones para transmitir un estado que no esté ya en texto/forma/estado accesible; ni parpadeos/flashes; ni animaciones de más de 300 ms que bloqueen el zapping o la apertura de un panel.

### 3.7 Iconografía

- **Set principal:** **Phosphor Icons (MIT)**, una sola familia. Estilo **Regular** (outline) para el estado normal y **Fill** para el activo/seleccionado (mismo juego; no se mezclan familias ni estilos de otros sets). Si se prefiere un único peso, Regular y el activo se marca con `accent`/fondo + etiqueta; no se usa Fill como único indicador.
- **Tamaños:** `icon.sm` 20 dp (metadatos, insignias, iconos en línea), `icon.md` 24 dp (acciones estándar, navegación, cabeceras), `icon.lg` 32 dp (rail, acciones destacadas, estados vacíos), `icon.xl` 64 dp (ilustración/icono de estado vacío). Todos los iconos de acción viven dentro de un objetivo ≥48×48 dp.
- **Estados:** normal (Regular, `text.primary`/`text.secondary` según jerarquía); activo/seleccionado (Fill + `accent`, o `text.inverse` sobre foco invertido); deshabilitado (Regular + `text.disabled`, con explicación textual); pressed (Regular + `bg.pressed`/`focus.fill`). El icono nunca es la única señal de estado.
- **Regla de etiqueta:** toda acción tiene etiqueta visible o `contentDescription`/etiqueta accesible; los iconos decorativos se ocultan a TalkBack; un icono junto a texto no se lee dos veces.
- **RTL (D-09, VIS-09):** se espejan el timeline y los iconos direccionales (Atrás, chevrones de navegación). **No** se espejan: transporte (Play/Pause/Stop, `SkipBack`/`SkipForward`), reloj, volumen, TV, engranaje, lupa, estrella, marcador, grabación, iconos de objeto, logos ni miniaturas. «Canal anterior/siguiente» usa `SkipBack`/`SkipForward` (transporte) y no se espeja; la semántica anterior/siguiente sigue el orden de la lista y se anuncia en texto. La revisión nativa con hablantes de árabe/hebreo queda para Fase 4.
- **Marca:** logo, icono de app, banner de TV, splash e ilustraciones son propios; Phosphor no sustituye a la marca y no se usan iconos, logo ni nombre de TiviMate. La revisión legal de trade dress sigue pendiente antes de publicar.

**Mapa orientativo de acciones → Phosphor (`PROPUESTO`; nombres a confirmar contra la versión fijada al implementar; no se descargan assets en AG-008):**

| Acción | Normal | Activo/seleccionado | Notas |
|---|---|---|---|
| Reproducir / Pausar | `Play` / `Pause` | — | No espejar; estado accesible. |
| Guía / TV en directo | `Television` | `Television` + `accent`/Fill | Icono del rail. |
| Canales / lista | `ListBullets` | `ListBullets` + `accent` | Botón «Canales» del reproductor/overlay. |
| Canal anterior / siguiente | `SkipBack` / `SkipForward` o `CaretLeft`/`CaretRight` | — | En RTL, decidir si espeja como navegación de lista; documentar. |
| Búsqueda | `MagnifyingGlass` | — | Etiqueta «Buscar». |
| Ajustes | `GearSix` | — | Etiqueta «Ajustes». |
| Fuentes / listas | `ListBullets` o `Playlist` | — | Etiqueta «Fuentes». |
| Favoritos | `Star` | `StarFill` + `accent` | Etiqueta «Añadir a favoritos» / «Quitar de favoritos». |
| Recientes | `ClockCounterClockwise` | — | No espejar el reloj. |
| Grupos / filtros | `Funnel` | `Funnel` + relleno/`accent` | Chip activo con `accent.subtle` + `accent.onSubtle` + check. |
| Opciones / más | `DotsThreeVertical` | — | Etiqueta «Más opciones»; abre menú contextual. |
| Añadir | `Plus` / `ListPlus` | — | «Añadir fuente» / estado vacío. |
| Eliminar | `Trash` | — | `danger`, con confirmación; no solo icono. |
| Editar | `PencilSimple` | — | Etiqueta «Editar». |
| Actualizar / refrescar | `ArrowsClockwise` | — | En carga, spinner + «Actualizando…»; no girar el icono sin texto/estado. |
| Cerrar | `X` | — | Etiqueta «Cerrar». |
| Atrás | `CaretLeft` / `ArrowLeft` | — | Se espeja en RTL. |
| Error / aviso / info / correcto | `WarningCircle`, `Warning`, `Info`, `CheckCircle` | — | Siempre con texto y color semántico; no solo icono. |
| Sin conexión | `WifiSlash` | — | Texto «Sin conexión» + «Reintentar». |
| Audio | `SpeakerHigh` | — | Etiqueta «Audio». |
| Subtítulos | `ClosedCaptioning` | `ClosedCaptioning` + relleno/indicador | Etiqueta «Subtítulos»; estado de pista visible. |
| Detalle / info | `Info` | — | Etiqueta «Detalle». |
| Guía (volver) | `Television` | — | Etiqueta «Ir a la guía». |
| Mando / ayuda | `Keyboard` | — | Ayuda de botones; no imprescindible. |

**Alternativa Material Symbols (Apache-2.0):** aprobada en ADR-0004 solo si el spike visual lo justifica. Se recomienda **Phosphor** como set único; si se adoptara Material Symbols, se sustituye el set completo de forma coherente (no mezclar en la misma pantalla) y se actualiza esta spec y las licencias. Material Symbols no se usa en Fase 1.

### 3.8 Licencias y atribución

Verificado en fuentes públicas oficiales el **2026-12-24**; las URLs pueden cambiar y al incorporar cada artefacto se guarda copia de su licencia y se fija versión/commit/hash:

| Componente | Fuente oficial consultada | Licencia | Obligaciones principales | Uso previsto |
|---|---|---|---|---|
| **Phosphor Icons** | `github.com/phosphor-icons/core` (`LICENSE`) | **MIT** — Copyright (c) 2023 Phosphor Icons | Incluir aviso de copyright y texto de permiso MIT en todas las copias o porciones sustanciales; no usar el nombre para promocionar derivados. | Iconografía de producto (set principal). |
| **Roboto** | Google Fonts `ofl/roboto` (`OFL.txt`); `github.com/googlefonts/roboto-classic` | **OFL-1.1** — Copyright 2011 The Roboto Project Authors | Incluir copyright + texto OFL-1.1; conservar la fuente bajo OFL-1.1; no venderla por separado; respetar nombres reservados si se modifica/subsets. | Tipografía principal. |
| **Noto Sans** (y variantes por script: Arabic, Hebrew, Georgian, SC y las que exija Fase 4) | Google Fonts `ofl/notosans` y familias por script; `github.com/notofonts` | **OFL-1.1** — Copyright 2022 The Noto Project Authors (cada familia tiene su línea de copyright) | Igual que Roboto. | Fallback por script. |
| **Material Symbols** | `github.com/google/material-design-icons` (`LICENSE`) | **Apache-2.0** | Conservar aviso de copyright y licencia; indicar cambios si se modifican ficheros; incluir NOTICE si existe. | **No se usa en Fase 1**; alternativa aprobada en ADR-0004. |
| **Assets de TiviMate** | — | No se usan | Prohibido copiar iconos, fuentes, logos, layouts, textos, animaciones o capturas como assets. | Solo referencia de consulta. |

- **Compatibilidad:** MIT, OFL-1.1 y Apache-2.0 son compatibles con GPL-3.0-or-later. OFL-1.1 es compatible para empaquetar la fuente con el software; la fuente sigue bajo OFL-1.1 y conserva su licencia y copyright (no se relicencia a GPL). Roboto tuvo releases históricos bajo Apache-2.0: al incorporar la fuente hay que fijar la versión OFL-1.1 y conservar el `OFL.txt` del artefacto descargado.
- **Estado en AG-008:** **no se ha descargado ni añadido ningún icono, fuente o asset**; no se ha añadido ninguna dependencia. Esta sección solo verifica y propone. La incorporación, el empaquetado y el SBOM corresponden a la tarea de implementación con aprobación del owner.
- **Atribución sugerida (inglés; se incorporará al `THIRD_PARTY_NOTICES`/pantalla de licencias cuando existan los assets, adaptada al formato real y con las versiones fijadas):**

```text
Third-party notices — TiviRust (partial; update with pinned versions and full license texts)

Phosphor Icons
  Copyright (c) 2023 Phosphor Icons
  Licensed under the MIT License. See third_party/phosphor-icons/LICENSE for the full text.
  Source: https://github.com/phosphor-icons/core

Roboto
  Copyright 2011 The Roboto Project Authors (https://github.com/googlefonts/roboto-classic)
  Licensed under the SIL Open Font License, Version 1.1. See third_party/roboto/OFL.txt.
  Source: https://github.com/googlefonts/roboto-classic (OFL-1.1 release, pinned by version/commit)

Noto Sans (Arabic, Hebrew, Georgian, SC, and script-specific fallbacks as adopted)
  Copyright 2022 The Noto Project Authors (see each family's OFL.txt for its copyright line)
  Licensed under the SIL Open Font License, Version 1.1. See third_party/noto/<family>/OFL.txt.
  Source: https://github.com/google/fonts/tree/main/ofl (and https://github.com/notofonts)

Material Symbols (only if adopted as the icon set; not bundled by default)
  Copyright Google LLC
  Licensed under the Apache License, Version 2.0. See third_party/material-symbols/LICENSE.
  Source: https://github.com/google/material-design-icons
```

- **Obligaciones operativas:** mantener un directorio `third_party/` (o equivalente) con la licencia completa y el copyright de cada componente; incluirlo en el paquete de licencias/SBOM; exponer las licencias en la app (Ajustes → Acerca de → Licencias de código abierto) sin volcar textos interminables en la UI de TV (página con scroll y TalkBack). No declarar afiliación, patrocinio ni aprobación de Google, Armobsoft FZE ni titulares de TiviMate; las referencias a terceros son nominativas. No usar «Roboto», «Noto» ni «Phosphor» como marca del producto. La revisión legal de licencias y trade dress antes de publicar sigue pendiente (ADR-0004/0005); esta sección no sustituye asesoría legal.

## 4. Geometría y layout

### 4.1 Lienzo, densidad, safe area y overscan

**Lienzo lógico de referencia: 960×540 dp (16:9).** Todos los tokens de tamaño están en dp/sp y se escalan con la densidad; **no se duplican a 4K**. La geometría de §4.2 está aprobada (D-03, VIS-03) y se valida con 3.000 canales/50.000 programas antes de congelar; la evidencia de emulador de la ola 2 está en [spikes/guide-scale.md](spikes/guide-scale.md) y la validación en TV real sigue pendiente.

| Pantalla | Densidad esperada | px/dp | Lienzo lógico | Safe H (5 %) | Safe V (5 %) | Contenido útil |
|---|---:|---:|---|---:|---:|---|
| 1080p · 1920×1080 | xhdpi 320 dpi | 2,0 | 960×540 dp | 48 dp = 96 px | 27 dp = 54 px | 864×486 dp |
| 4K · 3840×2160 | xxxhdpi 640 dpi | 4,0 | 960×540 dp | 48 dp = 192 px | 27 dp = 108 px | 864×486 dp |
| 4K que reporte 320 dpi | xhdpi 320 dpi | 2,0 | 1920×1080 dp | 96 dp = 192 px | 54 dp = 108 px | 1728×972 dp |

- **Caso 4K con 320 dpi:** si un dispositivo expone 1920×1080 dp, la UI debe aplicar un **factor de escala ×2** a los tokens de diseño (o una densidad efectiva equivalente de 640 dpi) para conservar proporciones y legibilidad; no se asume que todos los 4K se comporten igual. Verificar con `wm size`, `wm density` y `dumpsys display` y registrar el resultado en QA. Los mapas de bits (logos de canal, preview, ilustraciones) se piden a resolución nativa; iconos vectoriales y fuentes escalan solos.
- **Safe area por defecto:** 5 % por lado → **48 dp horizontales y 27 dp verticales** en el lienzo de 960×540 dp. Todo contenido esencial, texto, foco, botones y acciones vive dentro; fondos, vídeo y superficies decorativas pueden sangrar hasta el borde. El foco nunca se recorta: los elementos en el borde del área segura reservan el espacio del anillo/filo (§4.5).
- **Márgenes ajustables:** Ajustes → Apariencia → **Márgenes de pantalla**: `Normal` (48/27 dp) o `Amplios` (64/36 dp). Con `Amplios`, el ancho útil baja a 832 dp y el alto a 468 dp: las columnas de rail y canal mantienen su ancho, el timeline absorbe la pérdida y se ven 5 filas de guía en vez de 6; el foco y las acciones nunca quedan fuera. El ajuste persiste y se aplica al instante. La referencia tiene un ajuste de márgenes de pantalla equivalente; nuestros valores por defecto son mayores que los 16–24 dp observados en emulador para cubrir overscan real (desviación intencionada, §8.1).
- **Overscan:** la QA debe ejecutarse con el overscan del TV activado y con un recorte simulado del 5 % por lado; comprobar que no se corta ningún texto, foco, botón, hora, insignia ni acción. No se asume que el sistema aplique overscan.
- **Relación con la referencia:** la calibración de las capturas es 2 px/dp (inferida; `wm density` 320 confirmado en `emulator-5554` en la ola 2). Las medidas observadas (hoja 360×508 dp, fila 36+4 dp, preview 320×180 dp, rail 64 dp, grupos 220 dp, columna de canal 255,5 dp, hora 320 dp) se usan como referencia y se ajustan al lienzo de 960×540 dp con safe del 5 %; las diferencias están justificadas en §8.1.

### 4.2 Guía (home)

**Anatomía en el lienzo de 960×540 dp, márgenes `Normal`** (coordenadas desde el borde superior izquierdo; en RTL se espeja, §6.8):

```text
x:  48        104                284             508                      912
    │ rail    │ grupos           │ columna canal │ timeline                  │
y=27┌─────────┬──────────────────┬───────────────┬───────────────────────────┐
    │ iconos  │ Favoritos     0  │  preview 16:9 │  panel de información     │  y=27..171
    │ 48×48   │ Recientes     2  │  256×144 dp   │  360 dp (texto sobre      │
    │         │ Todos los canales│  (284..540)   │  bg.base, sin tarjeta)    │
    │         │ Canal Demo   12  │               │                           │
    │         │ …                ├───────────────┴───────────────────────────┤ y=179..207
    │         │                  │ fecha/hora (accent)  marcas 30 min         │ cabecera
    ├─────────┴──────────────────┼───────────────┬───────────────────────────┤ y=211
    │                            │ nº▣ Canal 01  │ Programa A │ Programa B    │ fila 0 (44 dp + 4)
    │  estado de red/actualización│ nº▣ Canal 02  │ Sin guía                  │ fila 1
    │  (solo si aplica)          │ …             │ …                         │ … hasta fila 5 (y=499)
    └────────────────────────────┴───────────────┴───────────────────────────┘ bottom safe 513
```

| Elemento | Token / medida | Valor | Notas |
|---|---|---|---|
| Rail de iconos | `guide.rail.icons` | 56 dp de ancho (x 48–104) | 4 iconos: Buscar, Guía, Fuentes, Ajustes; objetivos de 48×48 dp; icono 24 dp (`icon.md`). El icono activo lleva Fill + `accent` y barra/indicador; no solo color. |
| Columna de grupos | `guide.rail.groups` | 180 dp (x 104–284) | 4–6 filas visibles + scroll; fila 40 dp; etiqueta `type.caption` 16/24 w500; contador `type.micro` 14/20 a la derecha; seleccionado `selection.fill` + radio 8 dp + indicador `accent`; elipsis a 1 línea. Incluye pseudo-grupos **Favoritos**, **Recientes** y **Todos los canales** al principio, como en la referencia, y después los grupos de la fuente. |
| Columna de canal | `guide.channelColumn` | 224 dp (x 284–508) | Fila de 44 dp de alto + 4 dp de hueco. Número de canal: 14/20 `micro` tabular, ancho reservado 28 dp (hasta 5 dígitos, nunca elipsis). Logo: 28×28 dp, radio 4 dp, sobre `bg.inset`; si no hay logo, inicial del canal. Nombre: `type.caption` 16/24 w500, máximo 2 líneas si el patrón de texto grande lo permite; en 1.0× normalmente 1 línea con elipsis y nombre completo en panel/TalkBack. Indicador de canal actual: triángulo `Play` 18 dp en `accent` (o `text.inverse` si la fila está enfocada); estado favorito: estrella 16 dp. Canal actual: celda con `selection.fill` y radio 8 dp. |
| Timeline | `guide.timeline` | x 508–912 → 404 dp visibles | `guide.timeline.hourWidth` **240 dp**; 30 min = 120 dp; 15 min = 60 dp; 10 min = 40 dp. Cabecera de 28 dp (y 179–207): fecha/hora actual a la izquierda en `accent` (alineada con x=284, `type.caption` w500 tabular); marcas de 30 min en `text.secondary` a partir de x=508; línea fina `border.subtle` debajo; línea de «ahora» vertical de 1–2 dp en `accent` con punto de 4 dp en el borde superior, desde la cabecera hasta el final de la última fila. Se muestran ~1 h 41 min; el timeline hace scroll horizontal para ver más horas/días. |
| Horizonte temporal | — | Desde «ahora» hacia delante | La guía abre anclada en «ahora» (borde izquierdo del timeline en LTR). No hay catch-up ni seek en Fase 1; el scroll horizontal es solo para ver programación futura. |
| Celdas de programa | `guide.cell` | Alto 44 dp; ancho = duración × 4 dp/min, con **mínimo 48 dp**: los programas de menos de 12 min ensanchan su celda hasta 48 dp y desplazan las celdas siguientes de esa fila lo necesario; la cabecera temporal y la línea de «ahora» mantienen su posición real. No se agrupan ni inventan programas; el texto se elide y el título completo va en panel, detalle y TalkBack. | Radio 8 dp; gap horizontal 2 dp; padding horizontal 10 dp; título `type.caption` 16/24 w500 a 1 línea con elipsis (el título completo va en panel, detalle y TalkBack). Fondo normal `bg.surface`; programa en emisión `accent.subtle` + texto `text.primary`; celda enfocada `focus.fill` + `text.inverse`; programa pasado no se muestra (se recorta a «ahora»). Sin EPG: no hay celdas; texto «Sin guía» en `text.tertiary` en la zona de timeline de esa fila. |
| Filas visibles | `guide.row.pitch` | 48 dp (44 + 4) | **6 filas** a 1.0× y márgenes `Normal` (y 211–499); 5 con márgenes `Amplios`; con texto grande bajan a 4–5 y las celdas crecen. Scroll vertical continuo, sin recolocación de columnas. |
| Preview | `guide.preview` | 256×144 dp (16:9), en (284, 27), radio 12 dp | **VIS-02 (D-02):** el prototipo de Fase 0 y la ola 2 usan **tarjeta estática + fallback** (logo + nombre + «Vista previa»), sin vídeo. El vídeo en vivo silenciado solo se adopta si el spike demuestra que no daña el scroll ni el rendimiento en gama media; no se ha demostrado en TV real (`NO VERIFICADO`). Si se adopta: vídeo letterboxed sobre `bg.inset`, ocupa el rectángulo completo con `fit`/letterbox y nunca se deforma; estados reproduciendo (canal actual o último sintonizado, **silenciado** en la guía), sin señal (`WarningCircle` + «Sin señal»), offline (icono `WifiSlash` + «Sin conexión»). Hasta entonces, los estados de error/offline se muestran en la tarjeta estática. |
| Panel de información | `guide.infoPanel` | x 552–912 → **360 dp** de ancho, y 27–171 → 144 dp de alto | Sin tarjeta ni fondo propio: texto sobre `bg.base`, como en la referencia. Contenido: (1) canal en `type.caption` w500 `accent`: «Canal Demo 01 · 1»; (2) título del programa en `type.body` 20/28 w500, máx. 2 líneas; (3) fila de metadatos `type.caption` en `text.secondary`: rango horario, duración, barra de progreso de 4 dp × 80 dp y porcentaje; (4) «A continuación · 21:30» + título del siguiente programa en `type.caption` (`text.secondary`), 1 línea. Si no hay EPG: «Sin información de programa» y el canal sigue siendo reproducible. Sigue al **foco** (canal/programa enfocado), no necesariamente al que se está reproduciendo. |
| Cambio de programa | — | En vivo | El progreso se actualiza cada minuto; al cambiar el programa actual, el panel se actualiza sin mover el foco. |

**Foco inicial de la guía:** celda del **programa actual del canal en emisión** (o del primer canal si no hay canal actual); si el canal no tiene EPG, su celda de canal; si no hay canales, la acción primaria del estado vacío/error. La guía no enfoca el preview ni el panel de información: se abren con OK (reproducir) o Menú/long-press (detalle).

**Estados de la guía** (detalle visual en [design/wireframes.md](design/wireframes.md)):

| Estado | Qué se ve | Foco / acción |
|---|---|---|
| Carga | Skeleton en rail (4 filas), preview (`bg.inset`), panel (3 barras) y 6 filas × 3 celdas; aparece tras ~300 ms si no hay datos. Sin spinner encima del foco. | Sin foco visible hasta que hay contenido; al cargar, foco inicial de guía. No se roba foco si el usuario ya está en el rail. |
| Vacío sin fuentes (primer arranque) | P-02: icono 64 dp, título, mensaje, botón primario «Añadir fuente» y secundario «Ajustes». | Foco en «Añadir fuente». |
| Vacío de grupo | Guía con rail y grupos; zona de filas vacía con icono, «Este grupo no tiene canales» y acción «Ver todos los canales». | Foco en la acción; el rail sigue navegable. |
| Sin EPG | Guía con canales y «Sin guía» en las celdas; panel «Sin información de programa»; el canal se reproduce igual. Si el ajuste «Mostrar canales sin guía» está desactivado, esas filas se ocultan en la guía (siguen en el overlay y en la búsqueda). | Foco en la celda del canal actual; no es un error. |
| Error sin datos | Estado de error en el área principal: `WarningCircle` 64 dp `danger`, título 24 sp, mensaje con causa saneada, acciones «Reintentar» (primaria) y «Ir a Fuentes» (secundaria). | Foco en «Reintentar». |
| Error con datos guardados | La guía sigue utilizable con los datos en caché; el fallo se refleja en el **estado del rail** (parte inferior: icono + «No se pudo actualizar») y en un toast no bloqueante; nunca se tapa el foco ni se muestra una URL completa. | El foco permanece donde esté; el estado se anuncia (live region) y se detalla en Fuentes. |
| Offline | Con datos guardados: indicador «Sin conexión» en el estado del rail + toast; guía navegable. Sin datos: estado de error offline con `WifiSlash`, «Sin conexión», mensaje («No hay conexión y todavía no hay datos guardados.») y acciones «Reintentar» / «Ir a Fuentes». | Foco en «Reintentar». |
| Actualizando | Chip no enfocable en el estado del rail: spinner + «Actualizando guía…»; las filas actuales siguen navegables. Al terminar: toast «Guía actualizada» o error según resultado. | No se roba el foco. |
| Texto largo | Nombres y títulos con elipsis + texto completo en panel/detalle/TalkBack; 2 líneas donde se indica; acciones nunca se elipsan. | Sin cambio. |
| RTL | Espejo completo (§6.8); el tiempo fluye de derecha a izquierda desde el canal hacia el pasado/pasado-futuro. | Foco inicial en la misma celda; dirección física coherente con la pantalla. |

### 4.3 Reproductor a pantalla completa y HUD

- **Vídeo a pantalla completa** (16:9 en pantallas 16:9; letterbox `bg.inset` en otras proporciones; nunca deformar). Sin barras de sistema; la app ocupa toda la pantalla.
- **Sin controles visibles** tras unos segundos: solo vídeo; **OK muestra u oculta el HUD** y **Menú abre directamente el overlay de canales (P-03)**; el OSD de información aparece 3 s al sintonizar o cambiar de canal.
- **Barra superior:** nombre de canal/grupo a la izquierda (x=48, y=27, `type.caption` 16/24 w500 `text.on-media`) y reloj/fecha a la derecha (x=912, y=27, `type.heading` 24/32 w500 tabular `text.on-media`). Fondo: gradiente desde `overlay.media.strong` en el borde superior (94 %) hasta transparente a ~120 dp; el texto se sitúa donde la opacidad efectiva ≥94 %.
- **Bloque de información inferior** (visible con el HUD o en el OSD inicial): degradado inferior que alcanza `overlay.media.plate` (88 %) a partir de ~70 % de la altura y `overlay.media.strong` (94 %) en la banda de metadatos; **ningún texto se apoya en vídeo sin esa placa**.
  - Logo de canal 72×72 dp en (48, 417–489), radio 4 dp, sobre `bg.inset`/`action.primary.fill` según logo.
  - Columna de texto desde x=136: título del programa en `type.body` 20/28 w500 `text.on-media` (máx. 2 líneas); fila de metadatos `type.caption` 16/24 `text.on-media.secondary` con rango horario, barra de progreso 4 dp, duración, nombre de canal y hasta 3 insignias (`HD`/`FHD`, `25 FPS`, `Estéreo`) en píldoras `action.primary.fill` + `text.inverse`, altura 24 dp, `type.micro` 14/20; fila «A continuación · 21:30» + título en `type.caption` `text.on-media.secondary`.
  - La barra de progreso es **informativa**: en directo no hay seek/timeshift en Fase 1. Muestra el progreso del programa actual, no un scrubber.
- **HUD con controles** (OK): sobre la placa inferior, encima del bloque de información o sustituyendo su fila de «siguiente» cuando no cabe. Fila horizontal de botones de 48 dp de alto, radio píldora, fondo `action.secondary.fill`, texto/icono `action.secondary.fg`, gap 8 dp, dentro de x 48–912:
  1. **Canales** (`ListBullets`) — abre el overlay de canales (P-03).
  2. **Anterior** (`SkipBack`) — vuelve al canal anterior; solo se muestra si existe historial de zapping.
  3. **Audio** (`SpeakerHigh`) — abre selector de pista de audio.
  4. **Subtítulos** (`ClosedCaptioning`) — abre selector de subtítulos (incluye «Desactivados»).
  5. **Detalle** (`Info`) — abre el detalle del programa actual (P-05).
  6. **Ir a la guía** (`Television`) — vuelve a la guía conservando el foco (P-01).
  - Si los botones no caben con texto grande, se muestran solo iconos con `contentDescription` o se reparten en dos filas; nunca se elide una etiqueta de acción.
  - Foco inicial del HUD: **Canales**. Foco = inversión (`focus.fill` + `text.inverse`) + `focus.edge`; al ser controles sobre vídeo, el filo oscuro es obligatorio.
- **OSD de zapping:** al pulsar CH+/− o D-pad Arriba/Abajo con el HUD oculto, se sintoniza el canal y se muestra durante 3 s el bloque de información inferior (sin controles); la barra superior permanece. No se encolan OSD al zapping rápido: se actualiza el contenido y se reinicia el temporizador.
- **Selector de audio/subtítulos:** diálogo modal centrado (máx. 420 dp de ancho) con título «Audio»/«Subtítulos», lista de pistas (radio/check + nombre del idioma), opción «Desactivados» para subtítulos, foco inicial en la pista activa; OK selecciona y cierra; Back cierra sin cambiar; devuelve el foco al botón del HUD. Si no hay pistas: mensaje «No hay pistas disponibles» y solo «Cerrar».
- **Estados del reproductor:**
  - *Cargando/buffering:* vídeo en negro (`bg.inset`) o último frame; indicador discreto (spinner 24 dp + «Cargando canal…») centrado o en la esquina superior; tras 5 s sin primer frame, mensaje «El canal tarda en responder…» con acciones. No se muestran controles de reproducción que no funcionan.
  - *Error de reproducción:* overlay opaco sobre `bg.inset` con `WarningCircle` 64 dp `danger`, título 24 sp «No se puede reproducir este canal», texto con causa saneada (sin URL ni credenciales), y acciones «Reintentar» (primaria), «Siguiente canal», «Volver a la guía». Foco inicial en «Reintentar»; Back vuelve a la pantalla anterior.
  - *Sin conexión:* mismo patrón con `WifiSlash` y mensaje «Sin conexión a internet» + «Reintentar» / «Volver a la guía».
  - *Canal sin EPG:* el HUD y el bloque de información muestran el nombre del canal y «Sin información de programa»; la barra de progreso se oculta.
  - *Audio/subtítulos seleccionados:* el HUD muestra un indicador textual/insignia (p. ej. «Subtítulos: Español») en la fila de metadatos mientras están activos; TalkBack anuncia el cambio.
- **Teclas:** **OK** muestra/oculta el HUD; **Menú** abre directamente el overlay de canales (P-03), con HUD visible o no; D-pad Izq./Der. mueven foco en el HUD o (con HUD oculto) no hacen nada; D-pad Arriba/Abajo con HUD oculto cambian de canal (**Arriba = canal anterior, Abajo = canal siguiente**, como subir/bajar en la lista de la guía); CH+/− cambian de canal siempre (**CH+ = siguiente, CH− = anterior**); Back oculta el HUD si está visible y, si no, vuelve a la pantalla anterior; Play/Pausa y Stop del mando se mapean a reproducir/pausar si el stream lo permite y a salir del reproductor (detener) respectivamente; Home queda para el sistema.

### 4.4 Hojas, overlays, diálogos y componentes

| Componente | Geometría (lienzo 960×540 dp, márgenes `Normal`) | Superficie y radio | Comportamiento |
|---|---|---|---|
| **Hoja lateral derecha** (Ajustes, Detalle de programa) | 360×486 dp en x 552–912, y 27–513 | `bg.surface`, radio 12 dp; scrim `bg.scrim` (60 % sobre la app) o `overlay.media.dim` (80 % sobre vídeo) detrás; la guía/vídeo sigue visible atenuado y no se recompone | Foco atrapado; título `type.heading` a 24 dp del borde; contenido con padding 24 dp; Back cierra y devuelve foco; el scrim no es enfocable. |
| **Menú contextual** | 272 dp de ancho, alto según acciones (máx. 486 dp), anclado a la derecha en x 640–912, y 27 | `bg.surface`, radio 12 dp, borde `border.subtle` 1 dp; scrim `bg.scrim` (60 %) sobre la app o `overlay.media.dim` (80 %) sobre vídeo | Se abre con Menú o long-press OK sobre canal/programa/fuente; título de contexto en `type.heading` 24 sp (1–2 líneas); acciones de 48 dp mínimo, icono 24 dp + etiqueta 16/24 w500; foco inicial en la primera acción; Back cierra y devuelve foco al elemento que lo abrió. |
| **Overlay de canales** (P-03) | 360×486 dp en x 48–408, y 27–513 (izquierda), sobre vídeo atenuado con `overlay.media.dim` (80 %) | `bg.surface`, radio 12 dp; cabecera 56 dp con título «Canales» (`type.heading`) y acciones Buscar/Grupos; chips de grupo de 40 dp; filas de 64 dp: nombre `type.body` 20/28 w500 + «Ahora: …» `type.caption` 16/24 `text.secondary`; canal actual `selection.fill` + icono `Play` `accent`; foco `focus.fill` + `text.inverse` | Foco inicial en el canal actual; OK sintoniza y cierra; Arriba/Abajo mueven por la lista; Izquierda pasa a chips de grupo/cabecera; Derecha no sale del panel; Menú/long-press abre opciones del canal; Back cierra y devuelve al reproductor; si se abrió desde el HUD, el foco vuelve a «Canales». |
| **Diálogo / confirmación** | Máx. 480 dp de ancho (360 dp si el texto es corto), centrado, padding 24 dp | `bg.raised`, radio 12 dp, borde `border.subtle`; scrim `bg.scrim` (60 % sobre la app) o `overlay.media.dim` (80 % sobre vídeo) | Título `type.heading`, mensaje `type.body` 20/28, acciones abajo a la derecha (48 dp de alto, gap 12 dp): secundaria «Cancelar» y primaria/destructiva con etiqueta explícita («Eliminar fuente»). Foco inicial en la opción segura (Cancelar en destructivas; primaria en informativas); foco atrapado; Back = cancelar; devuelve foco al disparador. |
| **Toast** | Máx. 480 dp de ancho, min. 40 dp de alto, centrado, a 16 dp por encima del borde inferior seguro (y ≤ 497) | `action.primary.fill`, radio 8 dp, `text.inverse`, padding 16×10 dp, `type.caption` 16/24 w500 | No enfocable, no roba foco; se anuncia (live region polite); 4 s (6 s si hay acción o texto largo); si hay acción, es un botón dentro del toast que se alcanza con un foco temporal (solo si el flujo lo exige) o se ofrece alternativa persistente. |
| **Banner de error/aviso en Fuentes** | Ancho completo útil 864 dp, min. 48 dp de alto, en la parte superior del contenido (y=27), padding 16 dp | `danger.subtle` / `warning.subtle`, radio 8 dp, icono 24 dp + texto 16/24 + acción(es) 48 dp | Aparece al fallar una actualización; foco inicial en «Reintentar» si el fallo siguió a una acción del usuario; si es en segundo plano, se anuncia sin robar foco y se puede alcanzar con Arriba; Back lo descarta (el estado de la fila permanece). |
| **Campo de texto** | Alto 56 dp, radio 8 dp, ancho según formulario (máx. 640 dp), padding horizontal 16 dp | `bg.surface`, borde `border.control` 1 dp; enfocado: borde `accent` 2 dp + `focus.ring`/`focus.edge` por fuera (modelo B); error: borde `danger` + icono + texto | Etiqueta visible arriba (`type.caption` w500) y ayuda/error debajo; el IME del sistema se abre con OK; nunca se tapa el campo enfocado (scroll del formulario); texto de error asociado y anunciado. |
| **Chip / filtro** | Alto 40 dp (objetivo 48 dp con padding), radio píldora, padding 16 dp, icono 20 dp opcional | Normal `action.secondary.fill`; activo `accent.subtle` + `accent.onSubtle` + check; foco `focus.fill` + `text.inverse` + `focus.edge` | Un solo foco; Left/Right mueve entre chips; OK selecciona; estado `selected`/`checked` accesible. |
| **Toggle** | Pista 44×24 dp, pulgar 20 dp, radio píldora | Off: `bg.pressed` + borde `border.control`, pulgar `text.secondary`; On: `accent.fill`, pulgar `text.on-accent`; foco: `focus.ring` + `focus.edge` por fuera | OK/Left/Right alternan; estado «Activado/Desactivado» visible y accesible; no solo color. |
| **Estado vacío** | Contenido centrado en el área útil: icono 64 dp (`icon.xl`), título `type.title` 32/40, mensaje `type.body` 20/28 `text.secondary` (máx. 2–3 líneas), acciones en fila o columna con gap 16 dp | Sobre `bg.base`; sin tarjeta | Icono decorativo; título como encabezado accesible; foco inicial en la acción primaria; si hay dos acciones, la secundaria a la derecha. |
| **Skeleton** | Barras con radio 4–8 dp, alturas de línea (24–44 dp) y bloques de logo 28 dp; sin texto | `skeleton.base` (`skeleton.highlight` solo con shimmer permitido) | Decorativo (no leído por TalkBack), estático con movimiento reducido; no sustituye al foco. |

### 4.5 Espaciado, ritmo y alineación

- **Rejilla de 4 dp:** posiciones y tamaños de componentes son múltiplos de 4 dp; los tokens de `space.*` marcan los ritmos. Excepciones documentadas: horas del timeline (240/120/60/40 dp), preview 256×144 dp, fila 48 dp, hoja 360×486 dp, logo 72 dp.
- **Alineaciones maestras (LTR):** borde de contenido x=48, rail x=48–284, columna de canal x=284–508, timeline x=508–912, panel x=552–912, hoja x=552–912, overlay x=48–408. En RTL se espejan.
- **Padding de filas:** 16 dp horizontal dentro de tarjetas/hojas (fila enfocada con inset 8 dp respecto a la tarjeta; en la referencia en marcha 6.0.0 la fila enfocada ocupa el ancho completo de la tarjeta, 344×40 dp — el inset de 8 dp es desviación propia para dar aire al foco), 8–12 dp vertical; en la guía, celda de canal con 8 dp horizontal, celda de programa con 10 dp.
- **Separación de secciones:** 24 dp dentro de hojas/páginas; 16 dp entre título y contenido; 8 dp entre filas; 32–48 dp en estados vacíos.
- **Aire alrededor del foco:** 7 dp de holgura para el modelo B (2 dp de hueco + 3 dp de anillo + 2 dp de filo) y 4 dp mínimos para piezas que solo invierten el relleno; así el foco no se recorta. En celdas de timeline de 44 dp de alto, el foco de inversión no usa anillo exterior; si se usara, se dibuja hacia dentro.
- **Sin reflujo al enfocar:** el foco nunca cambia el tamaño ni la posición de la pieza; no hay `scale`, ni desplazamiento, ni reordenación.

### 4.6 Comportamiento con texto grande y con RTL

- **Escalado de texto (§7.3):** a 1.3×/1.5×/2.0×, filas de listas/hojas/overlay crecen en alto (`min-height`), las celdas de la guía pasan a 2 líneas de título cuando cabe y la fila crece; a 1.5×+ se muestran 4–5 filas y los metadatos secundarios pueden pasar a otra línea; el panel de información pasa a scroll vertical si lo necesita; los botones de diálogo se apilan a ancho completo; la hoja mantiene su ancho y su contenido hace scroll. **Nunca** se recorta una acción, hora o error; `type.display` se acota a 1.3× por ser decorativo. La barra de acciones del reproductor puede pasar a dos filas o a iconos con etiqueta accesible; nunca se eliden acciones.
- **RTL:** espejo completo de la geometría descrita (rail a la derecha, grupos a su izquierda, columna de canal, timeline hacia la izquierda, preview/info espejados, hojas a la izquierda, overlay de canales a la derecha); el tiempo avanza de derecha a izquierda desde el canal; ver §6.8. Las medidas en dp no cambian.

### 4.7 Fuera de Fase 1

No se especifica layout detallado para VOD/series, catch-up, grabación/DVR, timeshift, PiP/multiview, parental/PIN, backup/restauración, Stalker, Trakt/OpenSubtitles/SMB, búsqueda por voz, cast, reproductor externo, móvil/tablet ni Android 7–8: están fuera del MVP ([roadmap.md](roadmap.md)). Las pantallas futuras deben reutilizar este sistema de tokens, foco y QA. Las opciones de cuenta/Premium, facturación, catch-up, mando a distancia y control parental que existen en la referencia **no se replican** (§8.1).

## 5. Inventario de pantallas y estados de Fase 1

### 5.1 Alcance

Según [roadmap.md](roadmap.md) y [product-brief.md](product-brief.md), Fase 1 cubre: importar M3U/M3U8 y Xtream, refresco manual y programado, gestión básica de fuentes; XMLTV asignado a una fuente y guía; directo con Media3, zapping, canal anterior y selección básica de audio/subtítulos; favoritos, historial/recientes, grupos, filtros y búsqueda; UI 10-foot con D-pad y estados de carga/vacío/error; español e inglés; Android TV 9–15; `arm64-v8a`/`armeabi-v7a`. La búsqueda de Fase 1 cubre **canales y programas del EPG** en la misma pantalla (D-04, VIS-04).

### 5.2 Inventario

| ID | Pantalla / capa | Propósito | Entrada → salida | Elementos clave | Wireframe |
|---|---|---|---|---|---|
| **P-01** | **Guía (home)** | Centro del producto: ahora/después, canales, grupos, preview y detalle. | Inicio de la app / «Ir a la guía» → reproductor, búsqueda, fuentes, ajustes, detalle. | Rail de iconos y grupos; preview; panel de información; timeline; filas; estado de red/actualización. | W1, W12 (RTL) |
| **P-02** | **Primer arranque / vacío sin fuentes** | Explicar qué es TiviRust y llevar a añadir una fuente. | Sin fuentes → editor de fuente o ajustes. | Icono propio 64 dp; título; mensaje (sin contenido incluido, sin cuentas); «Añadir fuente» primaria; «Ajustes» secundaria. | W10 |
| **P-03** | **Overlay de canales** | Cambiar de canal sin salir del vídeo. | Reproductor → OK en canal (cierra) o Back (cierra). | Cabecera con grupo/buscar; chips de grupo; lista de 64 dp con canal + programa actual; canal actual marcado. | W2 |
| **P-04** | **Reproductor a pantalla completa** | Ver el directo con controles mínimos y fiables. | Guía/overlay/búsqueda/detalle → OK/Back. | Vídeo; barra superior; bloque de info; HUD de controles; OSD de zapping; selectores de audio/subtítulos; error/offline; carga. | W3 |
| **P-05** | **Detalle de programa** (hoja) | Contexto del programa sin secuestrar la reproducción. | Menú/long-press en guía; OK en resultado de programa; botón «Detalle» del HUD → vuelve al origen. | Canal y estado; título; horario y duración; progreso; descripción con scroll; acciones «Ver canal»/«Volver al vídeo» y «Favorito». | W4 |
| **P-06** | **Búsqueda** | Encontrar canal o programa en pocos pasos. | Rail «Buscar» / overlay «Buscar» → reproductor, detalle, o Back. | Campo de búsqueda 56 dp + IME; historial local (chips); resultados agrupados Canales/Programas sobre datos guardados (funciona offline); vacío, carga, error, sin resultados. | W5 |
| **P-07** | **Fuentes** | Estado y gestión de las listas/EPG. | Rail «Fuentes» / acciones de error → editor, refresco, borrado; Back → guía. | Título; «Añadir fuente»; filas 72 dp con nombre, tipo, estado y última actualización; errores accionables; banner; diálogo de borrado. | W6 |
| **P-08** | **Editor de fuente** | Añadir/editar M3U o Xtream y su EPG sin errores de red. | Fuentes → «Añadir fuente»/fila → guardar y actualizar o Back (origen: P-02 o P-07). | Tipo (M3U/Xtream); nombre; URL o servidor/usuario/contraseña; URL EPG; **actualización programada** (frecuencia: manual/6/12/24 h y «actualizar al abrir»); validación; credenciales enmascaradas; guardar; descarte. | W7 |
| **P-09** | **Ajustes** (hoja) | Control y transparencia. | Rail «Ajustes» → subpágina Licencias o cierre. | **7 filas aprobadas (VIS-11):** Márgenes de pantalla, Reducir movimiento (Apariencia); Formato de hora, Mostrar canales sin guía, Preview en la guía (Guía); Licencias de código abierto (enfocable) y Versión/build (informativa, no enfocable) (Acerca de). La nota de privacidad es texto informativo de la hoja. | W8 |
| **P-10** | **Acerca de y licencias** (página) | Cumplir atribución y transparencia. | Ajustes → «Licencias de código abierto» → Back. | Versión/build; licencia GPL-3.0-or-later del proyecto; textos de terceros (Roboto/Noto OFL-1.1, Phosphor MIT, Material Symbols si se adoptara); scroll con D-pad; **contenido local, sin enlaces externos en TV (VIS-12, D-12)**. | W8 (nota) |
| **C-01** | **Menú contextual** | Acciones secundarias sobre el elemento enfocado. | Menú / long-press OK en canal, programa, resultado o fuente → acción o Back. | Título de contexto; acciones: canal/programa (Ver ahora, Ver detalle, Favorito); fuente (Actualizar, Editar, Eliminar). | W13 |
| **C-02** | **Diálogo / confirmación** | Decisiones sin ambigüedad. | Borrar fuente, descartar cambios, salir con cambios, errores que requieren decisión. | Título, mensaje, Cancelar + acción explícita; destructiva en `danger`; foco inicial seguro. | W9 |
| **C-03** | **Toast** | Confirmación breve no bloqueante. | Guardados, refrescos, cambios de ajuste. | Texto 1–2 líneas; opcional acción; 4–6 s; live region. | W14 |
| **E-01** | **Estados de carga / vacío / error / offline** | Explicar qué pasa y qué hacer. | Transversal a P-01, P-03…P-08. | Skeleton, spinner, iconos, copy accionable, reintento, sin stack traces ni URLs con credenciales. | W10, W11, W14, W15 |

**Fuera de Fase 1** (no se detallan; se reutilizarán tokens): VOD/series, catch-up, grabación/DVR, timeshift, PiP, parental/PIN, backup, Stalker, integraciones, móvil/tablet. La referencia contiene pantallas de Premium/cuenta/facturación y de grabación; **no forman parte del alcance** y no se replican ni se enlazan como diseño.

### 5.3 Matriz de estados (resumen)

Leyenda: ✓ = estado definido en esta spec; — = no aplica en esa pantalla; NV = definido pero no verificable hoy. El detalle de copy y composición está en [design/wireframes.md](design/wireframes.md) y la verificación en [design/qa-checklist.md](design/qa-checklist.md).

| Pantalla | Normal | Carga | Vacío | Error | Offline | Texto largo | RTL | Foco / selección |
|---|---|---|---|---|---|---|---|---|
| P-01 Guía | ✓ | ✓ skeleton | ✓ sin fuentes; ✓ grupo vacío; ✓ sin EPG | ✓ sin datos; ✓ con caché (rail + toast) | ✓ con caché; ✓ sin datos | ✓ | ✓ | ✓ |
| P-02 Primer arranque | ✓ | — | ✓ | — | — | ✓ | ✓ | ✓ |
| P-03 Overlay de canales | ✓ | ✓ lista cargando | ✓ grupo sin canales | ✓ error al cargar canales | ✓ sin conexión | ✓ 2 líneas | ✓ | ✓ |
| P-04 Reproductor | ✓ | ✓ buffering | ✓ sin EPG (info) | ✓ fallo de stream; ✓ pista no disponible | ✓ | ✓ | ✓ | ✓ |
| P-05 Detalle | ✓ | ✓ descripción cargando | ✓ sin descripción/sin EPG | — | — | ✓ scroll | ✓ | ✓ |
| P-06 Búsqueda | ✓ | ✓ búsqueda en curso | ✓ sin consulta; ✓ sin resultados | ✓ error de búsqueda | ✓ | ✓ | ✓ | ✓ |
| P-07 Fuentes | ✓ | ✓ actualizando | ✓ sin fuentes | ✓ error por fuente; ✓ banner | ✓ | ✓ | ✓ | ✓ |
| P-08 Editor | ✓ | ✓ guardando/validando | — | ✓ validación; ✓ error de guardado | ✓ sin red | ✓ campos/errores | ✓ | ✓ |
| P-09 Ajustes | ✓ | — | — | — | — | ✓ | ✓ | ✓ |
| P-10 Licencias | ✓ | — | — | — | — | ✓ scroll | ✓ | ✓ |
| C-01 Menú contextual | ✓ | — | — | — | — | ✓ 2 líneas | ✓ | ✓ |
| C-02 Diálogo | ✓ | ✓ acción en curso | — | ✓ | ✓ | ✓ | ✓ | ✓ |
| E-01 Estados | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### 5.4 Copy y contenido

- **Idioma y tono:** español e inglés en Fase 1; frases cortas, directas, sin tecnicismos innecesarios; tuteo en español («Añade», «Elige», «Reintenta»); inglés neutro. El copy es **propio**; no se copian cadenas de la referencia. Términos funcionales genéricos («Guía», «Canales», «Buscar», «Ajustes», «Fuentes») son inevitables y aceptables.
- **Errores:** explican qué pasó y qué hacer, sin códigos internos ni stack traces; nunca muestran URLs completas con credenciales ni rutas locales. Patrón: «No se pudo actualizar “Fuente Demo”. Comprueba tu conexión o la dirección de la lista.» + «Reintentar».
- **Estados vacíos:** dicen qué falta y ofrecen la siguiente acción. Ejemplos propios: «Todavía no hay fuentes» / «Añade una lista M3U o una cuenta Xtream para empezar a ver la guía.»; «No hay resultados para “canal”» / «Prueba con otro nombre o revisa los canales disponibles.»; «Este grupo no tiene canales» / «Prueba con otro grupo o vuelve a todos los canales.».
- **Privacidad en pantalla:** las URLs se muestran saneadas (solo host o «URL oculta»); contraseñas y tokens nunca aparecen en listas, errores, toasts, logs ni TalkBack fuera del campo en edición; no se muestran cuentas, correos ni datos de proveedor. Aviso en Ajustes: «TiviRust no tiene cuentas, anuncios ni telemetría. Tus datos se quedan en el dispositivo.»
- **Datos sintéticos para QA:** canales «Canal Demo 01…», grupos «Favoritos», «Recientes», «Todos los canales», «Cine Demo», «Deportes Demo», programas «Programa de ejemplo A/B/…», fuentes `https://lista.demo.invalid/…` y `https://epg.demo.invalid/…`, nunca dominios ni listas reales. Los nombres reales que aparecen en las capturas de referencia no se transcriben.
- **Plurales y formato:** usar plurales por locale y formateadores de fecha/hora/número; cifras tabulares; horas y rangos con aislamiento bidi en RTL. Evitar concatenar fragmentos traducidos.

### 5.5 Wireframes

Los wireframes propios están en [docs/design/wireframes.md](design/wireframes.md): W1 guía, W2 overlay de canales, W3 reproductor/HUD, W4 detalle, W5 búsqueda, W6 fuentes, W7 editor, W8 ajustes, W9 diálogo, W10 vacío/primer arranque, W11 error/offline/sin guía, W12 variante RTL, W13 menú contextual, W14 carga/skeleton, W15 textos largos y 200 %. Son bocetos esquemáticos en texto, no a escala, sin imágenes ni assets, con copy y datos sintéticos. Cualquier diferencia entre un wireframe y las medidas de esta sección se resuelve a favor de la spec.

## 6. Foco D-pad y entrada

### 6.1 Modelo

- **Una pieza enfocada a la vez**, siempre visible; el foco no se pierde al recargar, cambiar de grupo, cerrar un overlay ni volver atrás.
- **Anillos y modelos:** §3.5. En la guía, las filas y celdas usan inversión (`focus.fill` + `text.inverse`); los controles sobre vídeo añaden `focus.edge`; los botones primarios y toggles activos usan anillo + filo.
- **Foco lógico:** el orden de foco sigue el orden visual y de lectura. En RTL, el orden visual espejado manda (de derecha a izquierda).
- **Foco y scroll:** al mover el foco a una celda/fila parcialmente visible, se hace el mínimo scroll para mostrarla completa con margen de una celda/fila de contexto cuando sea posible. El scroll no anima si el movimiento reducido está activo; con movimiento normal es un desplazamiento corto y cancelable (≤180 ms), nunca bloqueante.
- **Foco y carga:** si la pantalla está cargando, no hay foco visible hasta que hay un elemento; si el usuario ya interactuó con el rail, la carga no le roba el foco. Al terminar una carga sin interacción, el foco va al inicial de la pantalla.
- **Foco y TalkBack:** el foco de accesibilidad sigue al de D-pad; los cambios de foco no se anuncian dos veces; los overlays no roban foco a TalkBack fuera de su ámbito.

### 6.2 Foco inicial por pantalla

| Pantalla / capa | Foco inicial | Si el elemento no existe |
|---|---|---|
| P-01 Guía | Celda del programa actual del canal en emisión; si no hay EPG, celda de ese canal; si no hay canal actual, primer canal visible. | Primer canal visible; si no hay canales, acción primaria del estado vacío/error. |
| P-02 Primer arranque | «Añadir fuente». | — |
| P-03 Overlay de canales | Canal actual si está en la lista; si no, primer canal visible. | Acción del estado vacío/error del overlay. |
| P-04 Reproductor | Sin foco visible (vídeo). Al mostrar HUD con OK: «Canales». | Si «Canales» no existe, primera acción disponible. |
| P-05 Detalle | Acción primaria («Ver canal» o «Volver al vídeo»). | «Favorito» o «Cerrar». |
| P-06 Búsqueda | Campo de búsqueda. | — |
| P-07 Fuentes | Primera fila de fuente; si no hay fuentes, «Añadir fuente». | Acción del estado vacío/error. |
| P-08 Editor | Nuevo: selector de tipo. Edición: campo Nombre. | Primer campo editable. |
| P-09 Ajustes | Primera fila («Márgenes de pantalla»). | Primera fila disponible. |
| P-10 Licencias | Texto desplazable (sin foco visible de control); al abrir, foco en el contenedor desplazable para poder hacer scroll. | — |
| C-01 Menú contextual | Primera acción. | — |
| C-02 Diálogo | Opción segura: «Cancelar» en destructivas; acción primaria en informativas. | — |
| Selector de audio/subtítulos | Pista activa o «Desactivados» si no hay subtítulos. | «Cerrar». |
| P-04 Error de reproducción | «Reintentar». | «Volver a la guía». |

### 6.3 Mapa direccional

**Guía (P-01) — zonas:** `R1` rail de iconos (Buscar, Guía, Fuentes, Ajustes), `R2` lista de grupos, `G` celdas de canal, `T` celdas de programa.

| Desde | Izquierda (LTR) | Derecha (LTR) | Arriba | Abajo | OK | Menú / long-press OK |
|---|---|---|---|---|---|---|
| `T` celda de programa | Celda anterior en la misma fila; si es la primera/«ahora», pasa a `G` de la misma fila. | Celda siguiente en la misma fila; en la última, no-op. Scroll horizontal mínimo. | Fila anterior **a la misma hora** (se elige el programa activo en esa hora); si la fila destino no tiene EPG, foco a su celda de canal `G`; en la primera fila, no-op. | Fila siguiente a la misma hora; si no tiene EPG, su celda `G`; en la última, no-op. | Reproduce el canal de la fila (directo) y abre P-04 conservando la posición. | Abre C-01 con el contexto del programa/canal. |
| `G` celda de canal | `R2` (fila del grupo activo). | Primera celda de programa de la fila (si hay EPG); si no, no-op. | Fila anterior, misma columna. | Fila siguiente, misma columna. | Reproduce el canal y abre P-04. | Abre C-01 del canal. |
| `R2` grupo | `R1` (icono activo o primero). | `G` de la fila actual (o primera celda de programa). | Grupo anterior (scroll). | Grupo siguiente (scroll). | Selecciona el grupo, aplica filtro, resetea timeline a «ahora» y mueve foco a la celda del primer canal visible (su programa actual si hay EPG). | Abre C-01 del grupo si aplica (p. ej. «Ver todos los canales»); no se inventan acciones de gestión de grupos en Fase 1. |
| `R1` icono | No-op. | `R2` (grupo activo). | Icono anterior. | Icono siguiente. | Ejecuta: Buscar → P-06; Guía → enfoca `T`/`G` actual; Fuentes → P-07; Ajustes → P-09. | — |

- La guía no enfoca preview ni panel de información. No hay saltos desde el borde superior a la cabecera de tiempo.
- **Selección de grupo:** cambiar de grupo **no** mueve el foco fuera de `R2`; al pulsar OK se aplica y el foco pasa al primer canal visible del grupo, como fija la spec base. Si el grupo está vacío, foco en «Ver todos los canales».
- **Scroll:** vertical por filas (G/T comparten scroll); horizontal por tiempo. Al cambiar de fila con Arriba/Abajo se mantiene la hora; al cambiar de grupo se vuelve a «ahora».

**Overlay de canales (P-03):** Arriba/Abajo mueven por la lista (scroll); Izquierda en la lista → chips de grupo/cabecera; Derecha no sale del panel; OK sintoniza y cierra; Menú/long-press OK abre C-01 del canal; Back cierra. En la cabecera, Izquierda/Derecha mueven entre «Buscar» y selector de grupo; OK en Buscar abre P-06 sobre el reproductor (al cerrar la búsqueda se vuelve al overlay o al vídeo según de dónde se abrió; se conserva el foco).

**Reproductor (P-04):**

| Estado / foco | Izquierda / Derecha | Arriba / Abajo | OK | Menú | Back | CH+/− |
|---|---|---|---|---|---|---|
| Vídeo, HUD oculto | No-op. | Cambia al canal anterior/siguiente (zapping) y muestra OSD 3 s; **Arriba = canal anterior** (fila superior, como en la guía), **Abajo = canal siguiente**. | Muestra HUD, foco en «Canales». | Abre P-03 (overlay de canales) con foco en el canal actual; no muestra antes el HUD. | Vuelve a la pantalla anterior (guía/búsqueda/overlay) conservando su foco. | **CH+ = siguiente, CH− = anterior**; muestra OSD. |
| HUD visible, foco en controles | Mueve foco entre controles; en los extremos, no-op. | No-op (no cambia de canal mientras el HUD está visible; evita zapping accidental). | Activa el control enfocado. | Igual que OK en «Canales»: abre P-03. | Oculta el HUD y devuelve foco al vídeo (sin salir). | Cambia de canal y actualiza el HUD/OSD si procede. |
| Selector audio/subtítulos | — | Arriba/Abajo en la lista. | Selecciona pista y cierra; vuelve al HUD en el mismo control. | — | Cierra sin cambiar; vuelve al HUD en el mismo control. | No-op con diálogo abierto. |
| Error de reproducción | Izq./Der. entre acciones. | — | Activa acción. | — | Vuelve a la pantalla anterior. | No-op. |

**Hojas y páginas:**

- **Ajustes (P-09):** Arriba/Abajo por filas (scroll si no caben); OK o Izq./Der. cambian toggles y ciclan valores (Márgenes: Normal ↔ Amplios; Formato de hora: 24 h ↔ 12 h), con anuncio y toast si el cambio tiene efecto visible; OK en «Licencias de código abierto» abre P-10; Versión y la nota de privacidad **no son enfocables** (se leen con TalkBack al recorrer la hoja); Back cierra y devuelve foco al disparador (icono «Ajustes» del rail si se abrió desde la guía; botón «Abrir ajustes» si se abrió desde P-02).
- **Detalle (P-05):** Arriba/Abajo recorre descripción (scroll) y acciones cuando el foco está en el cuerpo; el foco inicial está en la acción primaria; Izq./Der. entre acciones; OK activa; Back cierra y devuelve foco al elemento que lo abrió (celda de programa, resultado de búsqueda o botón «Detalle» del HUD).
- **Fuentes (P-07):** orden de foco: banner de error (si está visible) → «Añadir fuente» → filas de fuentes; el foco inicial es la primera fuente (o «Añadir fuente» si no hay fuentes). Arriba/Abajo recorren ese orden; Arriba desde «Añadir fuente» lleva al banner si existe. OK en fila abre P-08; Menú/long-press OK abre C-01 de la fuente; Back vuelve a la guía; OK en «Reintentar» del banner reintenta.
- **Editor (P-08):** Arriba/Abajo entre campos, sección «Actualización» (frecuencia y «actualizar al abrir») y acciones; Izq./Der. en el selector de tipo y dentro de campos de texto (cursor); OK abre IME; Back con IME abierto lo cierra (sistema); Back sin IME: si hay cambios, C-02 «¿Descartar cambios?» (foco en «Seguir editando»); si no hay cambios, vuelve a su **origen** (P-02 si se abrió desde «Añadir fuente» en el primer arranque; P-07 si se abrió desde Fuentes). Guardar: valida, enfoca el primer campo con error y lo anuncia; si es válido, guarda, **vuelve a Fuentes con foco en la fila guardada** y lanza la actualización, también en el primer alta.
- **Búsqueda (P-06):** foco inicial en el campo (IME); Arriba/Abajo mueven entre campo, historial y resultados; OK en resultado de canal reproduce; OK en resultado de programa abre P-05; Menú/long-press OK abre C-01 del resultado (canal o programa); Back cierra IME y luego sale de búsqueda devolviendo foco al disparador (icono Buscar del rail o botón Buscar del overlay).
- **Diálogo (C-02):** foco atrapado entre sus acciones; Izq./Der. o Arriba/Abajo según disposición; OK activa; Back = cancelar; al cerrar devuelve foco al disparador.
- **Menú contextual (C-01):** Arriba/Abajo por acciones; OK activa y cierra; Back cierra; foco inicial en la primera acción; si una acción abre diálogo, al volver se restaura el foco en la acción o en el disparador según el resultado.

### 6.4 Memoria de foco

- **Por pantalla:** cada pantalla recuerda grupo activo, posición de scroll (vertical y temporal) y foco por **ID estable** (no por índice): `channelId` + `programId` (o `startTime`), `sourceId`, `settingKey`, `resultKey`. Si el elemento recordado ya no existe: mismo canal y programa actual; si no, misma fila/posición con el vecino más cercano; si la fila ya no existe, primer elemento enfocable de la pantalla; si la pantalla quedó vacía, la acción de su estado vacío/error.
- **Al volver de una capa:** desde P-05/P-06/P-07/P-08/P-09/P-10/C-01/C-02 se restaura el foco en el elemento que abrió la capa. Si el disparador desapareció (p. ej. canal eliminado tras refrescar), se aplica la regla del vecino más cercano y se anuncia el cambio con TalkBack.
- **Al volver del reproductor:** la guía conserva el grupo, scroll y foco; el canal actual se actualiza al último sintonizado. Si el foco estaba en un canal que ya no existe, vecino más cercano.
- **Al cambiar de grupo:** el foco pasa al primer canal visible del grupo y el timeline vuelve a «ahora»; el grupo anterior no guarda foco propio (evita saltos impredecibles). Si el grupo está vacío, foco en «Ver todos los canales».
- **Al refrescar datos** (fuente, EPG): el foco se mantiene por ID; si el canal/programa desaparece, vecino más cercano; nunca se pierde el foco en el vacío. El scroll se ajusta mínimamente para mantener visible el foco.
- **Overlays:** al abrirse, se guarda el foco del disparador; al cerrarse, se restaura. El overlay de canales abierto desde el HUD devuelve el foco a «Canales»; abierto con Menú (HUD oculto), al vídeo. La búsqueda abierta desde el overlay devuelve el foco al overlay o al vídeo según el origen.
- **Sin memoria entre sesiones** para el foco; sí para ajustes, último canal y datos de fuentes/EPG. El estado de la última pantalla no es requisito de Fase 1 (la app abre en la guía).

### 6.5 Back y salida

| Contexto | Back |
|---|---|
| Reproductor con HUD visible | Oculta el HUD; el foco vuelve al vídeo; no sale. |
| Reproductor con HUD oculto | Vuelve a la pantalla anterior (guía, overlay, búsqueda o detalle) conservando su foco. |
| Overlay de canales | Cierra el overlay; vuelve al reproductor o a la pantalla de origen. |
| Menú contextual | Cierra el menú; foco al disparador. |
| Diálogo | Cancela (equivale a «Cancelar»/«Seguir editando»); foco al disparador. |
| Selector de audio/subtítulos | Cierra sin cambios; foco al control del HUD. |
| Hoja de Ajustes | Cierra la hoja; foco al disparador: icono «Ajustes» del rail si se abrió desde la guía, o botón «Abrir ajustes» si se abrió desde P-02. |
| Hoja de Detalle | Cierra la hoja; foco al disparador. |
| Búsqueda | Con IME abierto: lo cierra el sistema. Después: cierra la búsqueda y devuelve foco al disparador. |
| Editor con cambios | C-02 «¿Descartar cambios?»; «Seguir editando» vuelve al formulario; «Descartar» vuelve a su origen (P-02 o P-07). |
| Editor sin cambios | Vuelve a su origen (P-02 si se abrió desde el primer arranque; P-07 si se abrió desde Fuentes). |
| Licencias | Vuelve a Ajustes con foco en «Licencias de código abierto». |
| Guía con foco en el rail (`R1`/`R2`) | Mueve el foco a la celda actual de la guía; no sale. |
| Guía con foco en la rejilla (`G`/`T`) | Sale de la app (raíz). No hay doble Back ni diálogo de confirmación en Fase 1. |
| Primer arranque (vacío sin fuentes) | Sale de la app (raíz). |
| Fuentes (raíz de la pantalla) | Vuelve a la guía. |

- **Long-press Back:** no se usa para acciones destructivas ni para salir con doble pulsación. Si el mando emite una pulsación larga (la referencia muestra un aviso de long-Back), se trata como Back y se aplica la misma tabla; al cerrar una hoja o un overlay se consume, no encadena dos cierres. No se exige long-press Back para ninguna función de Fase 1.
- **Home:** siempre lo gestiona el sistema; la app no lo intercepta. Si hay reproducción, se comporta según el ciclo de vida de Android/Media3 (no hay PiP en Fase 1; la reproducción se detiene o queda en segundo plano según el host, fuera del alcance de esta spec visual).

### 6.6 Menú, long-press y acciones contextuales

- **Disparadores:** botón `Menú` del mando o **long-press OK** (pulsación larga de ~500 ms con feedback muy pronto, ≤200 ms: `bg.pressed`/`focus.fill` y vibración háptica si el dispositivo la ofrece). Los dos abren el mismo menú contextual; si el mando no tiene Menú, long-press OK es la vía.
- **Dónde:** en `T`/`G` de la guía (contexto de canal/programa), en filas de P-03 (canal), en filas de P-07 (fuente), en resultados de búsqueda (canal/programa). En Ajustes, Detalle, diálogos y editor no se abre menú contextual: sus acciones ya son visibles.
- **Acciones de canal/programa (C-01):** «Ver ahora» (reproduce el canal; equivale a OK), «Ver detalle» (abre P-05), «Añadir a favoritos» / «Quitar de favoritos» (con `Star`/`StarFill` + texto; se actualiza la fila y se anuncia). En Fase 1 no hay «Grabar», «Recordar», «Bloquear», «Ocultar», «Renombrar» ni «Asignar logo/EPG» (fuera de alcance o fase posterior).
- **Acciones de fuente (C-01):** «Actualizar ahora» (refresca la fuente y su EPG; toast + estado en fila), «Editar» (abre P-08), «Eliminar» (abre C-02; destructiva en `danger`; foco inicial en «Cancelar»; al confirmar, elimina y devuelve foco a la fila vecina o a «Añadir fuente»). No hay acciones de duplicar/exportar en Fase 1.
- **Long-press en teclas de canal (CH+/−):** no-op; no se usa.
- **Feedback:** al abrir C-01, la acción enfocada se ve con foco invertido; la acción ejecutada se anuncia y se cierra el menú; si requiere confirmación, se abre C-02 encima manteniendo el contexto.

### 6.7 Overlays y focus trap

- Al abrir una hoja, menú o diálogo, el foco del fondo deja de ser enfocable; el primer foco es el definido en §6.2. El foco no puede salir con D-pad del overlay (los bordes no escapan al fondo) ni con Tab.
- El scrim no es enfocable ni anunciable.
- Al cerrar, se restaura el foco del disparador según §6.4; si un diálogo se abrió desde un menú contextual, al cerrarlo se vuelve al menú (si sigue teniendo sentido) o al disparador original si la acción cerró el menú.
- El overlay de canales no es un diálogo modal: el vídeo sigue sonando y el fondo no es manipulable mientras está abierto; el foco queda atrapado en el panel.
- Con TalkBack, el foco de accesibilidad entra en el overlay y vuelve al disparador al salir; los cambios de estado se anuncian una sola vez.

### 6.8 RTL

- **Espejo completo (D-09, VIS-09):** el layout usa propiedades `start/end` (nunca `left/right` fijas). En RTL, el rail y los grupos pasan a la derecha; la columna de canal, a su izquierda; el timeline crece hacia la izquierda desde el borde del canal; el preview se alinea sobre la columna de canal; el panel de información queda a la izquierda del preview; las hojas laterales se anclan a la izquierda; el overlay de canales se ancla a la derecha; los botones y acciones invierten su orden; las barras de progreso llenan desde la derecha (`start`).
- **Tiempo:** el eje temporal se espeja: «ahora» nace junto a la columna de canal y el futuro avanza hacia la izquierda. La cabecera de fecha/hora y las marcas de 30 min se colocan en espejo. La línea de «ahora» y el progreso siguen siendo visualmente coherentes.
- **D-pad en RTL:** la dirección física manda en la pantalla: Izquierda mueve el foco hacia la izquierda visual (hacia el futuro en el timeline y hacia la columna de canal/grupos), Derecha hacia la derecha visual (hacia «ahora» y el rail). Arriba/Abajo no cambian. El orden de TalkBack es `start`→`end` (derecha→izquierda) y coincide con el orden lógico.
- **Iconos (D-09, VIS-09):** se espejan los direccionales (Atrás, chevrones); no se espejan Play/Pause/Stop, `SkipBack`/`SkipForward` ni otro transporte, reloj, volumen, TV, ajustes, lupa, estrella, marcador, logos ni miniaturas. «Canal anterior/siguiente» usa `SkipBack`/`SkipForward` (transporte) y no se espeja; la semántica anterior/siguiente sigue el orden de la lista y se anuncia en texto.
- **Bidi:** horas, rangos, números de canal, siglas (`HD`, `FHD`, `4K`), nombres latinos dentro de texto árabe/hebreo y nombres árabes dentro de UI latina se aíslan (FSI/PDI o formateadores por unidad) para que no se reordenen. No se concatenan cadenas con «:» o «–» sin aislamiento; se usan formateadores de fecha/hora/número del locale. Los números usan el formato del locale (no se fuerza ASCII si el locale usa dígitos árabe-índicos).
- **Fase 1 (D-07, VIS-07):** la UI se construye mirror-aware y se prueba con RTL forzado y pseudo-localización; los textos en árabe/hebreo completos y la QA de 32 idiomas corresponden a Fase 4 según [roadmap.md](roadmap.md). No se publican 32 idiomas ni RTL nativo completo en Fase 1.

### 6.9 Teclado, ratón y otras entradas

- **Teclado USB/Bluetooth:** Tab/Shift+Tab recorre el mismo orden que el D-pad; Enter/Espacio activan; Esc equivale a Back; flechas equivalen al D-pad; Inicio/Fin en listas si el foco está en una lista.
- **Teclas multimedia:** Play/Pausa alterna la reproducción si el stream lo permite (en directo puede no estar soportado; en ese caso no se muestra como disponible); Stop detiene y vuelve a la pantalla anterior; Rewind/FastForward no tienen función en directo en Fase 1 (no se anuncian como disponibles).
- **Teclas numéricas:** no se implementa zapping por número en Fase 1 (fuera del MVP); si el mando las emite, no hacen nada. No se muestra teclado numérico en pantalla.
- **Ratón/táctil:** no es objetivo de Fase 1 en TV. Si la shell permite puntero, no debe romper el foco: hover no enfoca ni abre menús; clic equivale a OK; los objetivos mantienen ≥48 dp.
- **Mando físico:** se prueban D-pad, OK, OK largo, Menú, Back, Back largo, CH+/−, Play/Pausa, Home, teclas de colores (no asignadas en Fase 1) y teclado numérico (no asignado). El mapa se documenta en la ayuda/Guía de botones y en TalkBack.

### 6.10 Feedback de entrada

- **Pulsación:** feedback en el primer frame (`bg.pressed`/`focus.fill`); en acciones lentas (guardar, actualizar, sintonizar) aparece estado de progreso y se bloquea la acción repetida (no se encolan peticiones).
- **Long-press:** feedback muy pronto (≤200 ms; relleno pulsado + háptica si existe); se activa a ~500 ms; soltar antes cancela. No se exige long-press para funciones básicas: todo lo que se hace con long-press tiene alternativa en menú o botón visible.
- **Key repeat:** mantener Arriba/Abajo/Izq./Der. mueve el foco de forma continua y fluida, sin encolar animaciones; el foco nunca va por detrás de la pulsación; al llegar al borde no se sale de la pantalla por accidente.
- **Errores de entrada:** si una acción no está disponible, el control no es enfocable (no se enfoca un botón muerto) o se explica el motivo; nunca se ignora en silencio una pulsación en una acción visible.

## 7. Accesibilidad y movimiento reducido

> **Estado:** requisitos y plan `PROPUESTO`; nada probado en dispositivo (`NO VERIFICADO`). La Fase 1 cubre español e inglés; la preparación RTL/32 idiomas empieza ya y su QA completa es Fase 4.

### 7.1 Color y contraste

- Todas las parejas de texto usadas cumplen **AA**: 4.5:1 para texto normal; 3:1 para texto grande (`title`, `heading`, `display`) y para componentes/indicadores/foco. La propuesta tiene **0 parejas exigibles por debajo del umbral**; peor caso de texto: `text.disabled` sobre `bg.raised` 4.60:1 (y no es texto esencial); peor caso de UI: `border.control` sobre `selection.fill` 3.07:1.
- El texto secundario `#606060` de la referencia (2.60:1 sobre `#1D2023`) **no se adopta**; se usa `text.secondary` `#B4BEC9` (7.25:1 sobre `bg.raised`).
- Foco: relleno `focus.fill` ≥9.33:1 frente a superficies; anillo blanco ≥12.0:1 frente a superficies oscuras; sobre vídeo, anillo + filo `#060809`: 20.07:1 sobre blanco, 17.99:1 sobre scrim 94 %, 5.08:1 sobre gris medio. El relleno claro sobre vídeo lleva filo oscuro (nunca se usa solo).
- Texto sobre vídeo: solo sobre `overlay.media.plate` (88 %) o `strong` (94 %); en el peor caso (vídeo blanco puro) `text.on-media` 15.20:1/17.99:1, secundario 10.81:1/12.79:1, terciario 8.43:1/9.98:1, `accent` 8.69:1, `danger` 6.68:1, `player.progress.track` 3.89:1/4.60:1. Los ratios completos y la composición alfa están en [design/contrast.md](design/contrast.md).
- **Estados no dependientes solo del color:** foco (inversión/forma), selección (relleno + barra/icono), enlace (subrayado en foco o icono), error/aviso/info (icono + texto), favorito (`StarFill` + etiqueta), canal actual (icono `Play` + barra), toggle (posición del pulgar + estado textual accesible).
- **Alto contraste / tema claro (D-06, VIS-06):** tema oscuro único en Fase 1 y sin set de alto contraste separado; se prueba el ajuste de alto contraste del sistema en TV real. Tema claro no está en alcance.
- Los ratios WCAG son condición necesaria, no suficiente: el contraste percibido depende del panel, brillo, modo de imagen, reflejos, ángulo de visión y compresión del vídeo; se valida en TV real (brillo bajo/medio/alto).

### 7.2 TalkBack

| Elemento | Rol, etiqueta y estado | Reglas y anuncios |
|---|---|---|
| Pantalla (guía, ajustes, búsqueda, fuentes…) | Título como encabezado; TalkBack lo lee al abrir. | No duplicar el título como decoración + encabezado; el foco inicial va a un elemento útil, no al título. |
| Fila/celda de canal | Botón o elemento de lista: «Canal {n}, {nombre}, {etiquetas}»; si la celda incluye programa: «{título}, {hora inicio}–{hora fin}, {estado}». | `selected` para canal actual; `stateDescription` «Canal actual» si aplica; acciones «Ver», «Opciones». Nombre y título completos aunque estén elipsados. |
| Celda de programa | Botón: «{título}, {hora inicio}–{hora fin}, {estado}» (p. ej. «En emisión», «Pendiente»). | `selected` si es el programa actual; progreso como valor/estado si está en emisión; no anunciar cada minuto si es ruidoso. |
| Logo, preview, ilustración | Imagen: `contentDescription` = nombre del canal si no está ya en el texto adyacente; si el nombre está al lado, decorativo. | Evitar doble lectura «logo de X, X»; preview de la guía: «Vista previa de {canal}» o decorativo si es redundante. |
| Cabecera de sección / panel | Encabezado (`heading`). | Navegación por encabezados útil en hojas largas. |
| Overlay de canales | Botón por canal; filtro con rol de pestaña/checkbox. | `selected`/`checked`; «Canal actual»; anunciar «{n} canales» al abrir/filtrar; no leer la lista entera; conservar foco al abrir/cerrar. |
| Chip de filtro | Botón/checkbox: «{nombre del grupo}». | `selected`/`checked`; chip activo con `accent.subtle` + `accent.onSubtle` + check; no solo color. |
| Campo de búsqueda | Cuadro de texto con etiqueta «Buscar canales o programas»; sugerencia como hint; botón «Borrar» etiquetado. | Anunciar «{n} resultados» tras pausa, no por tecla; no anunciar cada carácter; el teclado TV se maneja con D-pad. |
| Resultado de búsqueda | Elemento de lista: «{nombre}, {tipo}, {hora}». | `selected` si aplica; OK abre; elipsis con texto completo; no leer URLs ni rutas. |
| Panel de información | Encabezado con el título; descripción como texto (no enfocable si no hay scroll); acciones como botones. | Orden: título → metadatos (hora, canal, duración) → descripción → acciones; si hay scroll, permitir desplazarse; no esconder acciones tras el scroll. |
| Botón de acción | Botón con etiqueta completa: «Ver canal», «Añadir a favoritos»/«Quitar de favoritos», «Reintentar», «Ir a Fuentes». | Estado `checked` o texto cambiante; iconos sin texto con `contentDescription` de la acción; no solo icono. |
| Reproductor | Cada control: «Canales», «Canal anterior», «Audio», «Subtítulos», «Detalle», «Ir a la guía». | `stateDescription` de reproducción; barra de progreso con valor y estado «En directo»; foco claro; no ocultar controles con TalkBack activo; no robar foco al aparecer/desaparecer. |
| Barra de progreso | Rol de barra con valor (tiempo actual/duración); en directo, texto «En directo». | No anunciar cada segundo; en Fase 1 no es interactiva (no seek); indicar que no se puede retroceder. |
| Diálogo / confirmación | `AlertDialog` con título como encabezado, mensaje legible; botones con etiqueta de acción («Eliminar fuente», «Cancelar»), no solo «Sí/No». | Foco inicial en la opción segura; foco atrapado; Back/Esc = cancelar; al cerrar, foco al disparador; errores anunciados. |
| Estados vacíos / error / offline | Contenedor con título (encabezado), mensaje y acciones enfocables. | Live region: `assertive` para error que requiere atención; `polite` para estado/confirmación; no leer stack traces ni URLs completas; foco inicial en la acción. |
| Toast / snackbar | Texto legible; acción como botón; live region polite/assertive. | No depender de que el usuario lo vea: el estado persiste en la UI o se anuncia; duración extendida si hay acción; no robar foco. |
| Ajustes / toggles | Interruptor con etiqueta y `stateDescription` «Activado»/«Desactivado»; filas de elección con valor actual. | Rol Switch/Checkbox; el pulgar/color no es la única señal; el cambio se anuncia. |
| Fuentes | Nombre, tipo y última actualización como metadatos; acciones «Actualizar», «Editar», «Eliminar». | Estado de actualización («Actualizando…», «Error») anunciado; **nunca** leer URLs con credenciales; mostrar solo dominio o URL enmascarada. |
| Campos (URL, usuario, contraseña) | Etiqueta visible asociada; ayuda; errores asociados al campo. | `error` accesible; validación al perder foco o al enviar; no solo borde rojo; TalkBack no lee contraseña ni URL completa (anuncia «Campo de contraseña, oculto»); no anunciar errores de red con URL. |
| Icono decorativo / ilustración | `importantForAccessibility=no` / sin descripción. | Todo icono sin acción se oculta; los de acción tienen etiqueta. |
| Cabeceras de fecha/hora | Encabezado o texto no enfocable. | Formato del locale; bidi aislado en RTL; no leer cada celda horaria si es redundante. |

**Reglas transversales:**

- **Etiquetas útiles, no «Botón» ni «Imagen»:** la etiqueta describe la acción o el contenido; el rol lo aporta el componente. Iconos sin texto: `contentDescription` = acción («Buscar», «Ajustes», «Favoritos»).
- **No duplicar:** si hay texto visible, el icono adyacente es decorativo; el contenedor no repite la etiqueta del hijo; un botón con icono + texto no añade descripción de icono.
- **Estados en el nodo:** `selected`, `checked`, `enabled`, `stateDescription` («Canal actual», «En directo», «Pausado», «25 %», «Activado») no pueden vivir solo en el color o en un icono.
- **Anuncios de cambio:** canal sintonizado → polite «Canal {n}, {nombre}. {programa actual}» una vez, tras estabilizar el zapping (no anunciar canales intermedios si se pulsa rápido); cambio de programa en el canal actual → polite si no interrumpe; errores de red/fuente → assertive una vez, con acción; actualización completada → polite.
- **Datos sensibles:** nunca leer URLs completas con usuario/contraseña/tokens, `User-Agent`, cabeceras, rutas locales ni nombres de ficheros de backup; tampoco en logs. Si el usuario edita una URL, el campo activo puede ser legible para él, pero fuera de edición se enmascara y la descripción accesible no incluye credenciales.
- **Orden:** coincide con el visual y el D-pad; en RTL, `start`→`end`; paneles y diálogos con foco atrapado y orden interno coherente; no hay enfocables fuera del orden visual.
- **Foco de accesibilidad y de entrada:** nodos enfocables reales (no overlays sin semántica); TalkBack sigue al D-pad; al abrir overlay/diálogo, el foco de accesibilidad entra en él; al cerrar, vuelve al disparador.
- **Contenido decorativo:** logos duplicados, fondos, ilustraciones, separadores, skeleton, iconos redundantes y previews redundantes se marcan como decorativos; nunca son la única fuente de información.

### 7.3 Escalado de texto (1.0–2.0×)

- **Unidades:** todo el texto informativo en `sp`; nunca px ni dp para texto. Se respeta `fontScale` del sistema: 1.0, 1.3, 1.5 y 2.0 (hasta 200 %).
- **Alturas flexibles:** filas, celdas, botones, chips, encabezados y diálogos usan `min-height` (48 dp o 64 dp según componente), nunca alto fijo; crecen con el contenido. En la guía, a partir de 1.3× las filas crecen y las celdas pasan a 2 líneas de título cuando cabe; el timeline conserva su escala temporal y el número de filas visibles baja a 4–5. En hojas/overlays las filas crecen y hay scroll; el panel de información pasa a scroll vertical si lo necesita.
- **Recomposición por umbral:** a `fontScale ≥ 1.5`, los botones de diálogo pasan a columna (ancho completo, ≥48 dp), los metadatos de segundo nivel pasan a una línea inferior o a la ficha completa, y las acciones del HUD pueden pasar a dos filas o a iconos con etiqueta accesible. **No se oculta información esencial:** solo se repliega la secundaria (insignias no esenciales, contadores) cuando no cabe.
- **`type.display`:** se acota a 1.3× por ser decorativo y de gran tamaño; el resto escala completo. Si se acota, se documenta como excepción y el dato tiene alternativa textual.
- **No permitido:** `maxLines=1` en textos esenciales a 2.0×; `autoSizeText` para encoger texto en vez de dejar crecer; reducir `fontScale` desde la app; recortar acciones; teclados que tapen el campo enfocado sin scroll; solapes de texto con iconos.
- **Prueba:** 1.0, 1.3, 1.5 y 2.0 en 1080p y 4K, en español, inglés, alemán, finés, ruso, árabe y hebreo (con datos sintéticos largos), en todas las pantallas de §5, con D-pad y TalkBack; comprobar que no hay recortes, scroll inalcanzable, botones fuera de pantalla ni texto fuera de celdas.

### 7.4 Movimiento reducido

1. **Escala de animación del sistema:** leer `Settings.Global.ANIMATOR_DURATION_SCALE` (y `TRANSITION_ANIMATION_SCALE`/`WINDOW_ANIMATION_SCALE` si la shell los expone) y multiplicar las duraciones:
   - `1.0`: duraciones de §3.6.
   - `0.5`: mitad de duración; mismas curvas; el foco sigue siendo inmediato.
   - `0`: **0 ms en todo**: transiciones, paneles, diálogos, spinner (estático + texto o barra determinada), skeleton (estático), shimmer off, auto-ocultado instantáneo; el foco y los cambios de estado se aplican en el frame.
   - Valores distintos (p. ej. 1.5, 2.0): multiplicar y acotar a un máximo razonable (2×) para no bloquear; el foco siempre inmediato.
2. **Opción in-app «Reducir movimiento»** (Ajustes → Apariencia; por defecto sigue al sistema): si se activa, fuerza el modo reducido aunque el sistema esté a 1.0; si el sistema está a 0, siempre gana 0. Se muestra el estado (si el sistema ya lo reduce, el ajuste aparece como activado/bloqueado y explicado). Persiste localmente. Incluido en Fase 1 (D-10, VIS-10).
3. **Alternativa sin movimiento:** corte directo y, como máximo, crossfade de opacidad ≤100 ms sin desplazamiento; paneles y diálogos aparecen en su sitio; el foco aparece ya colocado; los controles del reproductor aparecen sin deslizar; el spinner se sustituye por texto «Cargando…» o barra determinada; el skeleton es estático.
4. **Nunca bloqueado por animación:** una tecla durante una animación se procesa de inmediato y la animación se cancela o acorta; el foco no espera al cierre de un panel; los temporizadores de auto-ocultado no se comen pulsaciones; el zapping rápido no encola animaciones.
5. **Con TalkBack activo:** no se ocultan automáticamente los controles mientras el foco de accesibilidad esté dentro; no se mueve el foco por animaciones; ningún estado depende de una animación (el estado ya está en texto/forma/estado accesible).
6. **Prueba:** `animator_duration_scale` a 0, 0.5 y 1.0 en TV/emulador; con 0 no debe haber shimmer, spinner animado ni deslizamientos; el foco se ve y se mueve igual de rápido; comparar la sensación con el ajuste in-app.

### 7.5 32 idiomas y RTL

| Área | Fase 1 (es/en) | Preparación desde Fase 1 | Fase 4 (32 idiomas, incluidos RTL) |
|---|---|---|---|
| Cadenas | Recursos es/en completos; sin concatenación; plurales; formatos de fecha/hora/número por locale. | Recursos por locale; placeholders con nombre; sin textos incrustados en código; sin mayúsculas forzadas. | Traducción de 32 idiomas; revisión de longitud y terminología; QA por locale. |
| Márgenes y wrap | Diseñar con holgura para +30–40 % de longitud; es/en ya difieren. | Pseudo-localización en debug (cadenas 30–50 % más largas y con acentos); sin anchos fijos de texto; botones/acciones que crecen. | QA con alemán, finés, ruso, árabe, hebreo, etc.; sin truncar acciones; textos largos en guía/info. |
| RTL/bidi | No hay traducción árabe/hebrea en Fase 1, pero el layout usa start/end y auto-mirror. | Forzar RTL (`ar-XB` o ajuste de desarrollador) y probar todas las pantallas con cadenas de ejemplo; bidi con horas/números/nombres latinos; iconos direccionales. | QA completa de árabe y hebreo con TalkBack/TTS del locale, orden de foco, bidi y espejado. |
| Fuentes | Roboto para es/en. | Fallbacks Noto declarados; no depender solo de la fuente del sistema. | Noto Sans por script para todos los idiomas; glifos, alturas, diacríticos; sin tracking en árabe/hebreo; QA de recortes. |
| TalkBack | Etiquetas/roles/estados/orden en es/en; sin leer credenciales; anuncios de estado. | Nodos semánticos desde el inicio; textos accesibles en recursos; descripciones de iconos reutilizables. | TalkBack en árabe/hebreo (TTS), orden RTL, anuncios bidi, nombres con números. |
| Pruebas | TalkBack + D-pad + teclado + 2.0× + movimiento reducido en es/en. | Checklist de pseudo-localización y RTL forzado por pantalla; capturas 1080p/4K. | Matriz completa 32 idiomas × estados × 1080p/4K × TalkBack × texto grande. |

- **Reconciliación con la hoja de ruta (D-07, VIS-07):** [roadmap.md](roadmap.md) fija español e inglés en Fase 1 y 32 idiomas (incluido RTL) en Fase 4, y el owner lo confirmó el 2026-12-25. La checklist de QA incluye la matriz completa de 32 idiomas/RTL como **criterio de preparación y de Fase 4**, y como **gate de Fase 1** exige es/en + pseudo-localización + RTL forzado sin roturas estructurales.
- **Pseudo-localización:** en builds de depuración, variante de recursos con cadenas 30–50 % más largas, caracteres acentuados y marcadores de inicio/fin; no se publica en release.
- **RTL forzado:** activar «Forzar dirección RTL» en Ajustes de desarrollador o locale `ar-XB`; revisar todas las pantallas: espejado, iconos direccionales, orden de foco, alineación, bidi de horas/números, scroll y TalkBack en orden `start`→`end`.
- **Ampliación de fuentes (D-08, VIS-08):** las variantes Noto adicionales por script a las cuatro citadas en ADR-0004 se incorporan en Fase 4, cuando se cierre la lista de los 32 idiomas; todas son OFL-1.1 y compatibles.

### 7.6 Audio, subtítulos y contenido multimedia

- **Selector de audio y subtítulos:** accesible con etiquetas («Español», «Inglés», «Español (CC)», «Desactivados»), estado de selección anunciado, foco inicial en la pista activa; no se tapa con los controles; el renderizado de subtítulos en Fase 1 es el de Media3/Android TV (no se implementa renderizador propio). El estilo de subtítulos (tamaño, color, fondo) sigue la configuración del sistema; se prueba su legibilidad sobre vídeo claro/oscuro y que los controles no los tapen.
- **Pista no disponible:** mensaje «No hay pistas disponibles» y solo «Cerrar»; no se muestran opciones inventadas.
- **Idioma automático:** si el usuario no elige pista, se usa la preferencia del sistema/Media3 y el idioma de la UI cuando esté disponible; la selección manual se recuerda por canal durante la sesión (o según decida el host; no es requisito visual de Fase 1).
- **Sin telemetría:** la UI no envía datos; no hay anuncios, cuentas ni recomendaciones.

### 7.7 Criterios de aceptación de accesibilidad para Fase 1

- [ ] Todos los elementos interactivos son alcanzables y activables solo con D-pad; el foco es siempre visible; el orden es predecible; memoria y restauración funcionan; Back no atrapa; no hay elementos enfocables sin acción.
- [ ] TalkBack: todo control tiene etiqueta, rol y estado; los iconos decorativos se ocultan; los estados seleccionados se anuncian; los cambios de estado y errores se anuncian; no se leen URLs con credenciales, tokens ni contraseñas; el orden de lectura es correcto; los overlays atrapan y restauran el foco.
- [ ] Contraste: toda pareja usada cumple AA (≥4.5:1 texto normal; ≥3:1 texto grande, componentes, indicadores y foco), comprobado con [design/contrast.md](design/contrast.md) y con revisión visual en TV; ningún estado depende solo del color.
- [ ] Texto 1.0–2.0× sin recortes, solapes ni acciones inalcanzables; filas y controles crecen; las acciones no se elipsan; el campo enfocado no queda tapado por el IME.
- [ ] Movimiento reducido: `animator_duration_scale` 0/0.5/1.0 respetado; ajuste in-app si se aprueba; sin parpadeo/rebote/marquee; el foco no se bloquea; con TalkBack no se auto-ocultan controles en uso.
- [ ] RTL forzado y pseudo-localización revisados en todas las pantallas; sin anchos fijos que rompan textos largos; base para 32 idiomas lista; iconos direccionales espejados y transporte no espejado; bidi de horas/números/nombres resuelto.
- [ ] Audio/subtítulos: pistas seleccionables con etiqueta y estado; no tapadas por los controles; subtítulos del sistema legibles sobre vídeo claro.
- [ ] Evidencia registrada: dispositivo/TV, build, pasos, resultado y lo no verificado declarado; capturas con datos sintéticos; sin capturas de TiviMate en `docs/`.

## 8. Desviaciones intencionadas y decisiones abiertas

### 8.1 Matriz de desviaciones respecto a TiviMate

Cada desviación tiene una razón y un estado. Las que dependen de una decisión del owner están enlazadas a §8.2. Las que solo necesitan medición en TV están en §8.3.

| # | Área | TiviMate (observado o inferido) | TiviRust (propuesto) | Motivo | Estado |
|---|---|---|---|---|---|
| 1 | Marca, nombre, icono y copy | Marca, logo, icono, paquete y textos propios de TiviMate; capturas con copy en inglés/español de la app. | Marca y nombre TiviRust (de trabajo), logo/icono/splash propios, copy original en es/en (tuteo, frases cortas). Sin copiar cadenas ni iconos. | Clean-room de expresión, ADR-0004/0005, marca y licencias. | Aprobada (VIS-05): TiviRust sigue siendo nombre de trabajo; identidad definitiva antes de la primera release; sin assets de marca en la ola 2. |
| 2 | Iconografía | Drawables internos de la app; 16–24 dp en filas/rail. | Phosphor Icons (MIT), Regular + Fill, 20/24/32/64 dp; marca e ilustraciones propias. | Licencia abierta y coherencia; no usar iconos ajenos. | Aprobada (spec Fase 1); Phosphor como set previsto; assets sin empaquetar todavía. |
| 3 | Tipografía | Grotesca neutra del sistema/recurso propio; 12–16 sp dominante; `tnum`; `ellipsize=marquee` en 23 atributos de layout (21 ficheros XML). | Roboto (OFL-1.1) + Noto por script; 400/500/700; escala 44/32/24/20/16/14; sin marquee; elipsis + texto completo. | ADR-0004; legibilidad 10-foot; accesibilidad y movimiento reducido. | Aprobada (VIS-01, VIS-03); validar legibilidad en TV (NV-01); Noto adicional por script en Fase 4 (VIS-08). |
| 4 | Paleta | Fondo `#101316`, hoja `#1D2023`, tarjeta `#2B2E31`, foco `#E1E3E5`, acento `#90CAF9`, selección ≈`#25272A`, secundario atenuado `#606060`. | Se adoptan los valores medidos de fondo/hoja/tarjeta/foco/acento; `text.primary` `#E8EBEE` (vs `#F1F1F1`), `text.secondary` `#B4BEC9` (no `#606060`, que da 2.60:1), `selection.fill` `#23384F` (tinte azul en vez de neutro), semánticos propios no observados. | AA real, identidad propia y estados no dependientes solo del color; el `#606060` de la referencia no cumple AA. | Aprobada (VIS-01). |
| 5 | Foco | En hoja: relleno claro `#E1E3E5` + texto oscuro, radio 8 dp, sin borde; en botón primario: píldora clara. Foco en la guía no capturado. | Inversión clara universal en filas/celdas/botones; anillo blanco 3 dp + filo `#060809` 2 dp en piezas claras/no invertibles; `focus.edge` en controles sobre vídeo. | Visibilidad sobre vídeo claro y fondos variables; homogeneidad; la referencia no muestra foco en guía ni sobre vídeo. | Aprobada (VIS-01). |
| 6 | Selección / actual | Relleno oscuro neutro ≈`#25272A` + icono de reproducción azul; programa actual más claro. | `selection.fill` `#23384F` + barra/icono `accent` + estado accesible; programa actual `accent.subtle`. | Distinguir selección de fondo y de foco, con señal no cromática; mantener contraste. | Aprobada (VIS-01). |
| 7 | Safe area y márgenes | Márgenes observados: hoja a 16 dp del borde, rail a 24 dp; ajuste de márgenes de pantalla en la app. | Safe area 5 % = 48/27 dp; paneles/hojas anclados dentro del safe; ajuste `Normal`/`Amplios` (48/27 o 64/36). | Overscan real, foco no recortado y accesibilidad; la emulación no tiene overscan. | Aprobada (VIS-03); validar en TV real (NV-03). |
| 8 | Geometría de guía | Hoja 360×508 dp con 16 dp de margen; fila 36+4 dp; columna de canal 255,5 dp; grupos 220 dp; rail 64 dp; preview 320×180 dp; hora 320 dp; info ≈291 dp; 7 filas completas + 1 parcial. | Viewport 960×540 dp con safe 5 %; hoja 360×486 dp; fila 48 dp (44+4); columna 224 dp; grupos 180 dp; rail 56 dp; preview 256×144 dp; hora 240 dp; info 360 dp; 6 filas. | Caber con safe real, objetivos de 48 dp, 6 filas legibles y panel de información usable; el viewport de la referencia (1170×540 dp en 2340) no es el de 1080p estándar. | Aprobada (VIS-03); validada a escala en emulador (ver guide-scale); pendiente TV real (NV-04). |
| 9 | Densidad y objetivos | Filas/botones de 40 dp; iconos 15–24 dp. | Objetivos ≥48×48 dp en controles, filas de hoja y botones; en guía, celda de 44 dp de alto con paso 48 dp y ancho mínimo 48 dp; iconos 24 dp. | Accesibilidad y precisión con mando; +8 dp en filas de hoja/botones. | Aprobada (VIS-03); validar en TV real (NV-01). |
| 10 | Preview de la guía | Preview 16:9 en vivo (observado en 06/07) con ajustes de autoplay; puede estar en negro sin señal. | Preview 16:9 más pequeño; **tarjeta estática + fallback en Fase 0** (VIS-02); vídeo en vivo silenciado solo si se mide que no daña scroll ni rendimiento en gama media; estados sin señal/offline. | Coste/rendimiento en gama media, consumo y complejidad de superficie; mantener la composición. | Decidida (VIS-02): tarjeta estática + fallback en Fase 0; vídeo en vivo condicionado a medir en gama media (no demostrado, NV-04). |
| 11 | Reproductor y HUD | Captura 08: overlay inicial con logo 80 dp, título 20 sp, meta 12–14 sp, píldoras 10–12 sp, siguiente 14 sp; sin controles capturados. Recursos con timebar, botones circulares, error y PIN. | Vídeo full-bleed; logo 72 dp; título 20 sp; meta 16 sp; insignias 14 sp; HUD de 6 botones píldora de 48 dp; OSD 3 s; auto-ocultado 5 s; error/offline; sin seek/timeshift/PiP/PIN/grabación. | Alcance Fase 1, accesibilidad y simplicidad; los controles de la referencia no están capturados. | Aprobada (VIS-13); validar en TV (NV-09). |
| 12 | Ajustes y «Acerca de» | Índice de 10 secciones (paráfrasis en español de los rótulos de la referencia: general, listas, EPG, apariencia, reproducción, grabación, mando a distancia, control parental, otros, acerca de) con muchas opciones y 7 accesos en el rail; «Acerca de» con actualizaciones, cuenta y facturación. | Rail de 4 iconos (Buscar, Guía, Fuentes, Ajustes); hoja de Ajustes con 3 secciones y 7 filas (Apariencia, Guía, Acerca de); «Acerca de» mínimo con versión, licencias y nota de privacidad; sin cuenta/Premium/telemetría. | Alcance Fase 1 y exclusiones de producto; privacidad; no replicar paywall/cuenta. | Aprobada (VIS-11, VIS-12). |
| 13 | Estados vacío/error | Vacío sin listas con icono 88×65 dp, titular 24 sp, subtítulo 16 sp, botones 40 dp. Sin capturas de error/offline/carga. | Vacío con icono 64 dp, título 32 sp, cuerpo 20 sp, botones 48 dp; estados de carga/error/offline definidos; banners y reintentos; sin stack traces ni URLs. | Copy y assets propios; accesibilidad; estados no observados que el MVP necesita. | Aprobada (spec Fase 1); validar en TV y QA (NV-01/02/05). |
| 14 | Movimiento | Smali: 150 ms base, variante 250 ms, fades 450/150 ms, popup 0,95→1, timebar 150 ms×factor, timeouts 60 s/10 s; easing no verificable; marquee en 23 atributos de layout (21 ficheros). | Foco inmediato (≤120 ms percibidos); paneles 180/140 ms; pantallas 220/180 ms; diálogos 180/140 ms; controles 150/200 ms; auto-ocultado 5 s/3 s/4–6 s; sin rebotes, zoom ni marquee; movimiento reducido 0/0.5/1.0 + ajuste in-app. | Respuesta, accesibilidad y coste en gama media; los timings de la referencia son estáticos/inferidos. | Aprobada (VIS-10); medir en TV real (NV-07). |
| 15 | Texto largo y desbordamiento | `ellipsize=marquee` en 23 atributos de layout (21 ficheros); títulos a 1/2 líneas configurables; descripciones con límites. | Sin marquee; elipsis + texto completo en panel/detalle/TalkBack; 2 líneas en canales/programas donde cabe; acciones nunca se elipsan; escalado hasta 2.0×. | Lectura accesible, movimiento reducido y estabilidad de layout. | Aprobada (spec Fase 1); validar con 32 idiomas en Fase 4 (NV-06/08). |
| 16 | RTL | Sin capturas RTL; la app tiene traducciones a 32 idiomas en fases posteriores. | Layout mirror-aware desde Fase 1 (rail a la derecha, timeline hacia la izquierda), RTL forzado en QA; QA nativa completa en Fase 4. | Preparar 32 idiomas sin romper Fase 1; la hoja de ruta fija es/en en Fase 1 y 32 idiomas en Fase 4. | Aprobada (VIS-07, VIS-09); QA nativa en Fase 4. |
| 17 | Mando | Remapeo completo de botones, teclas numéricas, colores, voz y atajos configurables; long-Back avisado en pantalla. | Mapa fijo y documentado; sin remapeo, voz, teclas numéricas ni colores en Fase 1; long-Back se comporta como Back; sin doble Back para salir. | Alcance Fase 1 y previsibilidad; el remapeo añade superficie de ajustes y QA. | Aprobada (VIS-13). |
| 18 | Temas y personalización | Color de fondo/acento/selección, transparencia, 4 tamaños de fuente, márgenes de pantalla configurables. | Tema oscuro fijo; sin color de fondo/acento/selección configurable en Fase 1; márgenes y movimiento reducido configurables; escala de texto del sistema. | Identidad y QA de contraste; personalización de color multiplica combinaciones y riesgo de AA. | Aprobada (VIS-06, VIS-11). |
| 19 | Alcance funcional | Cuenta/Premium, facturación, grabación, mando a distancia, control parental, catch-up, copias de seguridad, integraciones. | Excluidos por producto y roadmap; no se replican ni siquiera como placeholder. | AGENTS.md, product-brief y roadmap: fuera de alcance para siempre o para Fase 1. | Fuera de alcance; sin decisión pendiente. |
| 20 | Evidencia y aceptación | Capturas de emulador, datos reales, sin estados de error. | Comparación lado a lado con datos sintéticos y TV real; criterio perceptual, no pixel diff; capturas TiviRust sintéticas; nada de TiviMate en `docs/`. | QA honesto y clean-room. | Aprobada como criterio; ejecución pendiente (NV-10). |
| 21 | Rail de navegación | 7 accesos apilados (búsqueda, directo, grabaciones, etc.), sin etiquetas; icono activo poco distinguible bajo el velo. | 4 accesos con etiqueta accesible: Buscar, Guía, Fuentes, Ajustes; Favoritos y Recientes pasan a pseudo-grupos de la lista. | Fase 1 no tiene grabaciones, VOD ni las secciones intermedias; simplifica el foco y reduce iconos ambiguos. | Aprobada (VIS-11). |
| 22 | Búsqueda | Recursos con barra propia, rejillas horizontales/verticales y paneles laterales de 360 dp; no capturada. | Pantalla completa con campo, historial local, resultados agrupados Canales/Programas e IME del sistema; búsqueda local sobre datos guardados. | 10-foot, legibilidad, foco lineal y teclado TV del sistema; evita rejillas de pósters fuera de Fase 1. | Aprobada (VIS-04). |
| 23 | Fuentes y EPG | Gestión de listas dentro de una hoja de opciones con tarjetas y opciones avanzadas; no capturada la lista de fuentes. | Pantalla propia «Fuentes» con filas de estado y editor a pantalla completa con actualización programada. | Formularios, credenciales, validación y errores necesitan espacio y foco propio. | Aprobada (spec Fase 1); pantallas mínimas de Buscar y Fuentes incluidas en el prototipo de spike. |
| 24 | Panel de información de la guía | Layout con título (2 líneas), horario, descripción (12 sp, 3 líneas), propiedades, reloj y siguiente; en capturas queda tapado por la hoja. | Panel de 360×144 dp con canal, título (2 líneas), meta + progreso y «A continuación»; la descripción completa pasa al detalle. | Mantener 6 filas de guía y 10-foot en 144 dp de alto; la descripción no se pierde, se mueve al detalle. | Aprobada (VIS-03). |
| 25 | Guía en emulador de teléfono | En `emulator-5554` (imagen de teléfono sin features de TV) TiviMate 6.0.0 usa layout compacto: preview 320×180, tarjeta de info ~592×180, lista plana sin rail/grupos, filas 39 dp, 320 dp/hora. El corpus `05`–`07` (ADT-3/5556) sí muestra rail+grupos. | TiviRust mantiene la geometría TV de §4.2 (D-03, VIS-03) para 960×540 dp. | El layout compacto observado no es el objetivo de TV de la spec; el emulador de teléfono no permite validar TiviMate en su layout TV. | Aprobada (VIS-03); validar en TV real (NV-03/NV-10). |

### 8.2 Decisiones del owner sobre el sistema visual (2026-12-25)

El owner aprobó esta especificación para Fase 1 el **2026-12-25** y resolvió las trece decisiones abiertas que planteaba la versión del 2026-12-24. El registro literal está en [docs/decisions/2026-12-25-wave-2.md](decisions/2026-12-25-wave-2.md) (§2, `VIS-01`…`VIS-13`); esta sección lo aplica a la spec. **La aprobación no equivale a paridad visual demostrada ni a verificación en TV real**: esas comprobaciones siguen abiertas (§8.3).

| ID | Decisión | Resolución del owner (2026-12-25) | Efecto en esta spec |
|---|---|---|---|
| **D-01** | Modelo de foco y paleta base. | **VIS-01:** se acepta la paleta propuesta y el modelo de foco de dos señales (inversión clara + anillo con filo donde no se puede invertir). | §3.1 y §3.5 quedan aprobados sin cambios de valores. |
| **D-02** | Preview en la guía. | **VIS-02:** el preview en vivo de la guía solo se adopta si el spike demuestra que no daña el scroll ni el rendimiento en gama media; el prototipo de Fase 0 usa tarjeta estática y fallback. | §4.2 usa tarjeta estática + fallback en Fase 0/ola 2; el vídeo en vivo queda condicionado y `NO VERIFICADO` (NV-04). |
| **D-03** | Geometría y densidad de la guía. | **VIS-03:** se acepta la geometría de 960×540 dp (fila de 48 dp con celda de 44, columna de canal 224, grupos 180, rail 56, preview 256×144, info 360, 240 dp/hora y 6 filas visibles); se valida con 3.000/50.000 antes de congelar. | §4 queda aprobada; validación a escala en emulador en [spikes/guide-scale.md](spikes/guide-scale.md); la validación en TV real sigue pendiente (NV-04). |
| **D-04** | Alcance de la búsqueda. | **VIS-04:** la búsqueda de Fase 1 cubre canales y programas del EPG. | §5.1 y P-06 mantienen las secciones «Canales» y «Programas». |
| **D-05** | Marca e identidad. | **VIS-05:** TiviRust sigue siendo nombre de trabajo; la identidad definitiva (logo, icono, splash, ilustraciones) se diseña antes de la primera release; no se incorporan assets de marca en la ola 2. | §3.7/§3.8 sin assets de marca; NV-11 sigue abierto. |
| **D-06** | Temas. | **VIS-06:** tema oscuro único en Fase 1; sin set de alto contraste separado. | §7.1 se mantiene; se prueba el ajuste de alto contraste del sistema en TV real. |
| **D-07** | Alcance RTL/32 idiomas en Fase 1. | **VIS-07:** español e inglés + pseudo-localización + RTL forzado en QA en Fase 1; los 32 idiomas se completan en Fase 4. | §7.5 y §6.8 se mantienen como preparación; QA nativa en Fase 4. |
| **D-08** | Familias Noto adicionales. | **VIS-08:** las familias Noto adicionales por script se incorporan en Fase 4, cuando se cierre la lista de idiomas. | §3.2/§7.5: Noto Arabic/Hebrew/Georgian/SC en el alcance previsto; ampliación por script en Fase 4. |
| **D-09** | RTL: dirección del timeline y espejado de iconos. | **VIS-09:** en RTL se espejan el timeline y los iconos direccionales; no se espejan transporte, reloj, volumen, TV, ajustes ni objetos. | §3.7 y §6.8: cierre de la spec — «canal anterior/siguiente» usa `SkipBack`/`SkipForward` (transporte) y no se espeja; los chevrones de navegación sí. Validación nativa en Fase 4. |
| **D-10** | Movimiento reducido in-app y auto-ocultado. | **VIS-10:** se incluye «Reducir movimiento» in-app en Fase 1, siguiendo el sistema por defecto. | §7.4 y la fila de Ajustes quedan aprobados; tiempos 5 s/3 s/4–6 s se validan en TV (NV-07). |
| **D-11** | Alcance de Ajustes en Fase 1. | **VIS-11:** se aprueban las 7 filas de Ajustes de Fase 1 (6 enfocables + versión informativa). | §5.2 P-09: Márgenes de pantalla, Reducir movimiento, Formato de hora, Mostrar canales sin guía, Preview en la guía y Licencias de código abierto (enfocables) + Versión/build (informativa). |
| **D-12** | Contenido de «Acerca de» y licencias. | **VIS-12:** «Acerca de» y licencias se muestran localmente, sin enlaces externos en TV. | §5.2 P-10 y §4.4: página local con scroll; sin navegador en TV. |
| **D-13** | Mapa de botones y Back. | **VIS-13:** se aprueba el mapa de botones y Back propuesto. | §6.3, §6.5 y §6.6 quedan aprobados; validación con mandos físicos y TalkBack en TV real (NV-05/NV-09). |

**Trazabilidad:** las filas `VIS-xx` y el texto literal de cada resolución viven en [docs/decisions/2026-12-25-wave-2.md](decisions/2026-12-25-wave-2.md). Si una decisión cambia, se actualiza primero ese registro y después esta tabla; no se edita en silencio. Las opciones y recomendaciones que se plantearon el 2026-12-24 quedan en el historial de Git de este documento.

### 8.3 Lo que requiere TV real o QA (`NO VERIFICADO`)

Tras la ola 2 (2026-12-25) solo se actualizan las filas con evidencia nueva de emulador: el prototipo y sus mediciones están en [spikes/ui-shell.md](spikes/ui-shell.md) y [spikes/guide-scale.md](spikes/guide-scale.md). Todo lo medido en emulador sigue siendo `NO VERIFICADO` para TV real; las filas sin evidencia nueva se mantienen.

| ID | Qué | Cómo se valida | Por qué no se ha verificado |
|---|---|---|---|
| **NV-01** | Legibilidad a 2–3 m de la escala (título 32, cuerpo 20, caption 16, micro 14) y del filo de foco de 2 dp. | Dos TV reales de gama distinta a 2–3 m, 1080p y 4K, brillo bajo/medio/alto, modos de imagen; comparación con TiviMate y ajuste de tokens si procede. | Sin TV real ni app de producto; el prototipo de la ola 2 solo se midió en emulador. |
| **NV-02** | Contraste y foco percibidos sobre vídeo real (escenas blancas, deportes, subtítulos claros, animación rápida). | Capturas y grabación con escenas adversas; foco en cada control; medición con sonda si es posible. | Solo capturas estáticas de referencia; ratios calculados sobre blanco puro. |
| **NV-03** | Densidad real, overscan y 4K: `wm size`/`wm density`, márgenes Normal/Amplios, recorte 5 %, 4K nativo o escalado. | Emulador 1080p + TV 4K con overscan activado; registrar densidad y comportamiento del sistema. | Parcial en la ola 2: emulador 1920×1080 y 320 dpi confirmados (`wm size`/`wm density`); sin overscan real, 4K ni TV. Calibración 2 px/dp confirmada solo en emulador. |
| **NV-04** | Rendimiento y jank: guía 3.000 canales/50.000 programas, scroll, cambio de grupo, apertura de hoja, búsqueda, zapping; latencia de foco ≤120 ms; memoria; preview en vivo. | AG-004/AG-002; `dumpsys gfxinfo framestats`, Perfetto/Macrobenchmark si la shell lo permite; TV de gama media/baja. | Medido en emulador con el prototipo de la ola 2 (ver [spikes/guide-scale.md](spikes/guide-scale.md)); sin TV real/gama media, sin app de producto y sin preview en vivo medido. |
| **NV-05** | TalkBack y Switch Access reales: etiquetas, roles, estados, orden, anuncios, no leer credenciales, foco en overlays, auto-ocultado con TalkBack. | TV/emulador con TalkBack y Switch Access; recorrido completo de P-01…P-10, C-01/C-02, E-01; registro de hallazgos. | Sin app de producto ni TalkBack ejecutándose; el prototipo de spike no se probó con TalkBack. |
| **NV-06** | Escalado de texto 1.0–2.0× en todas las pantallas, 1080p/4K, es/en + textos largos. | Ajustes de fuente del sistema; capturas y recorrido D-pad/TalkBack; comprobar recortes, scroll y acciones. | Prototipo de spike no probado con escala de texto; solo propuesta de reglas. |
| **NV-07** | Movimiento real: duraciones, easing, auto-ocultado, `animator_duration_scale` 0/0.5/1.0, sensación de respuesta, jank de animaciones. | Grabación de pantalla a cámara lenta o frame timing; comparar con la tabla; ajustar sin superar 300 ms en transiciones bloqueantes. | Prototipo con hoja 180/140 ms; sin medir movimiento real en TV ni escala del sistema; timings de la referencia solo desde smali estático. |
| **NV-08** | RTL y pseudo-localización: espejado, bidi, orden de foco, iconos, textos 30–50 % más largos, árabe/hebreo de muestra. | Forzar RTL y pseudo-locale en debug; recorrer todas las pantallas; revisión nativa en Fase 4. | Prototipo sin RTL/pseudo-localización; sin traducciones ni capturas RTL de la referencia. |
| **NV-09** | Audio, subtítulos y Media3: selectores, pistas reales, subtítulos del sistema sobre vídeo claro, HUD sin tapar subtítulos, error de stream real. | Streams sintéticos/locales y TV real; Media3; comprobar estados y foco. | Sin Media3 en el prototipo ni app de producto. |
| **NV-10** | Comparación lado a lado con TiviMate en app real con datos sintéticos; paridad perceptual. | Sesión con el owner en TV real o emulador; capturas de ambos con datos sintéticos; registrar diferencias. | Sin producto ni TV real; las capturas de referencia son mayoritariamente de estados vacíos. La ola 2 añade observación de TiviMate y prototipo en emulador, no una comparación perceptual en TV real. |
| **NV-11** | Revisión legal de trade dress, licencias y atribución antes de publicar. | Revisión específica con el owner/asesoría; confirmar versiones/commits de fuentes e iconos. | Fuera del alcance de AG-008; ADR-0004/0005 la exigen antes de release. |

### 8.4 Riesgos y mitigaciones

- **Riesgo de trade dress por alta fidelidad.** La composición se acerca a la referencia; la expresión (marca, iconos, copy, ilustraciones, código) debe ser propia y la revisión legal es obligatoria antes de publicar (ADR-0004/0005). Mitigación: este sistema usa tokens propios, Phosphor, Roboto/Noto y copy original; nada se copia; la revisión legal está en NV-11.
- **Evidencia parcial de la referencia.** La ola 2 añadió observación de TiviMate 6.0.0 en emulador y un prototipo propio medido, pero sigue sin haber TV real, RTL ni comparación perceptual en sofá. Algunas decisiones (foco en celdas, HUD, errores) pueden cambiar cuando el owner aporte capturas/grabaciones adicionales o se pruebe en TV real. Mitigación: lo no verificado está marcado `NO VERIFICADO`; el diseño es modular.
- **Densidad frente a accesibilidad.** La fila de 48 dp (44 de celda) es más compacta que el borrador de 64 dp y más holgada que los 40 dp observados. Si la TV real pide más aire o el texto grande rompe la rejilla, ajustar D-03 y recalcular filas visibles. No bajar de 48 dp de objetivo en controles.
- **Preview en vivo.** Puede costar rendimiento/energía en gama media. Mitigación: decisión VIS-02 (tarjeta estática + fallback en Fase 0; vídeo en vivo solo si se mide que no daña scroll ni rendimiento en gama media).
- **Contraste percibido.** Los ratios AA no garantizan percepción en paneles con brillo bajo, reflejos o modo vívido; el filo de 2 dp del foco puede verse fino a 3 m. Mitigación: validación NV-01/NV-02 y ajuste de grosores si hace falta.
- **32 idiomas y fuentes.** Las variantes Noto adicionales, el tamaño del APK y los scripts con métricas distintas pueden exigir ajustes de altura de fila y empaquetado. Mitigación: D-07/D-08 y QA por script en Fase 4.
- **Alcance creciente desde la referencia.** La app de referencia tiene grabación, remapeo de mando, parental, catch-up, backups, integraciones y Premium. Nada de eso entra en Fase 1; si el owner quiere adelantar alguna, debe abrir tarea/ADR y actualizar esta spec.
- **Licencias al incorporar assets.** Las URLs/licencias se verificaron el 2026-12-24; al descargar fuentes/iconos hay que fijar versión/commit, conservar licencias y actualizar el SBOM. Mitigación: §3.8 y revisión legal NV-11.
- **La aprobación del owner no es paridad demostrada.** La spec está aprobada para Fase 1 (2026-12-25), pero la evidencia de la ola 2 es de emulador con un prototipo y no de producto en TV real. Mitigación: mantener `NO VERIFICADO` en §8.3, validar en TV real y no declarar paridad visual completa (NV-01…NV-11).

## 9. QA visual y de accesibilidad

### 9.1 Criterio perceptual, no «pixel diff cero»

La aceptación visual es **perceptual a distancia de sofá (2–3 m) y con mando**: se compara la experiencia lado a lado con TiviMate usando datos sintéticos y se evalúan jerarquía, composición, densidad, legibilidad, visibilidad y recorrido del foco, ritmo, movimiento y claridad de estados. Un «pixel diff» no es criterio de aceptación; si se usa como diagnóstico de regresión, nunca sustituye a la revisión perceptual. Las diferencias intencionadas de §8.1 se admiten; una diferencia no explicada que afecte a foco, legibilidad, comprensión o accesibilidad es un defecto.

La checklist completa, con IDs verificables, método y evidencia, está en [docs/design/qa-checklist.md](design/qa-checklist.md). Resumen de la matriz:

| Dimensión | Matriz mínima | Evidencia esperada |
|---|---|---|
| Resolución y dispositivo | 1080p en emulador + al menos **2 TV reales** de gama distinta (incluida una de gama media/baja tipo Amlogic); 4K en TV real; Android TV 9–15; ABI `arm64-v8a` y `armeabi-v7a`. | Modelo, Android, ABI, build, resoluciones y `wm density`; capturas con datos sintéticos; notas de la sesión. |
| Overscan y márgenes | Overscan del TV activado y desactivado; recorte simulado del 5 %; márgenes `Normal` y `Amplios`. | Capturas con overlay de guías de overscan; comprobación de que ningún texto/foco/acción se corta. |
| Estados | Normal, carga, vacío, error, offline, sin EPG, refresco, error de stream, textos largos, RTL. | Recorrido por pantalla de §5; capturas de cada estado; sin stack traces ni URLs con credenciales. |
| Foco D-pad | Todos los recorridos de §6 con mando físico: inicial, memoria, bordes, overlays, diagonales, key repeat, zapping, Back/Menú/long-press. | Tabla de recorridos firmada; grabación o capturas de foco en cada zona; incidencias. |
| TalkBack / Switch Access | Todas las pantallas y overlays; etiquetas, roles, estados, orden, anuncios, credenciales, auto-ocultado. | Notas de recorrido con TalkBack/Switch Access; incidencias y correcciones. |
| Texto grande | Escala 1.0, 1.3, 1.5 y 2.0 en 1080p/4K, es/en + textos largos. | Capturas por escala; comprobación de recortes, scroll y acciones. |
| 32 idiomas y RTL | Fase 1: es/en + pseudo-localización + RTL forzado. Fase 4: matriz completa de 32 idiomas, incluidos árabe/hebreo con TalkBack. | Checklist de pseudo/RTL y matriz de locales firmada; revisión nativa en Fase 4. |
| Movimiento reducido | `animator_duration_scale` 0, 0.5 y 1.0; ajuste in-app; TalkBack activo. | Notas de comportamiento; ausencia de shimmer/spinner animado/deslizamientos con 0. |
| Rendimiento gama media | Guía 3.000 canales/50.000 programas: scroll, foco, cambio de grupo, overlay, búsqueda, zapping; latencia de foco ≤120 ms percibidos; 60 fps percibidos; memoria. | `dumpsys gfxinfo framestats`, Perfetto/Macrobenchmark si aplica, grabación; dispositivo/build/medición; umbrales de AG-004. |
| Privacidad y clean-room | Capturas TiviRust con datos sintéticos; sin capturas de TiviMate en `docs/`; sin URLs/credenciales; licencias al día. | Revisión del PR/diff; inventario de assets con licencia; confirmación de no copia. |
| Comparación con TiviMate | Sesión lado a lado en TV real o emulador con datos sintéticos; registrar diferencias y desviaciones. | Capturas de ambos (referencia solo local/PR), notas de paridad y desviaciones. |

### 9.2 Severidad y criterios de aceptación

- **P0/P1 (bloqueantes):** foco invisible o perdido; acción inalcanzable o atrapada con D-pad; texto esencial recortado o ilegible; fallo AA en texto/estado esencial; error sin salida/reintento; contenido sensible expuesto (URL con credenciales, contraseña, token); crash; captura con datos reales o asset de TiviMate versionado.
- **P2 (no bloqueante, se registra):** diferencia estética menor justificada o no perceptible a distancia de sofá; mejora de pulido.
- **Aceptación de Fase 1:** no quedan P0/P1 abiertos; todos los ítems de la checklist están verificados o justificados como «no aplica»; las desviaciones están registradas; el owner revisa y acepta la spec; el revisor independiente valida el PR.
- **Aceptación de alta fidelidad (Fase 5):** comparación lado a lado con TiviMate en TV real aceptada por owner y revisor visual; checklist completa en verde; análisis legal de trade dress hecho. **No se declara hoy.**
- **Qué no es un defecto:** que el hex no coincida con el de la referencia si el rol y la percepción son equivalentes y cumple AA; que el icono sea Phosphor en vez del glifo de la referencia; que el copy difiera; que la animación dure algo distinto si se percibe igual de rápida. **Sí es defecto:** que el foco no se vea sobre vídeo claro, que un texto no se lea a 3 m, que una acción quede inalcanzable con el mando o que un estado dependa solo del color.

### 9.3 Evidencia y registro

- Cada ejecución de QA registra: build/commit, dispositivo o emulador (modelo, Android, ABI, resolución/densidad), configuración (overscan, brillo, escala de animación, tamaño de texto, idioma), pasos, resultado esperado/obtenido, capturas (TiviRust, datos sintéticos) y defectos con severidad.
- Las capturas de TiviMate son solo referencia local o adjunta al PR; **nunca** se versionan en `docs/`.
- Los comandos de gate de este PR son `./scripts/check.sh` y `python3 scripts/check-docs.py` (documentación); no sustituyen a la QA de producto. En la ola 2 se ejecutó QA de emulador sobre el **prototipo de spike** (no producto): ver [spikes/ui-shell.md](spikes/ui-shell.md) y [spikes/guide-scale.md](spikes/guide-scale.md). La QA de producto en TV real sigue pendiente; el resultado se registra en el PR y en el handoff.

### 9.4 No verificado hoy

A 2026-12-25 no hay app TiviRust de producto, ni TV real, ni TalkBack, ni Media3 integrado. En la ola 2 sí se construyó un **prototipo de spike** en Compose for TV y se midió en emulador (Android 15, AVD de teléfono/tableta, 1920×1080, 320 dpi): arranque, D-pad/foco, scroll, `gfxinfo`, memoria/CPU y capturas propias con 3.000 canales/50.000 programas ([spikes/ui-shell.md](spikes/ui-shell.md), [spikes/guide-scale.md](spikes/guide-scale.md)). Eso es evidencia de emulador de un prototipo, no de producto. Por tanto **sigue sin verificarse**: legibilidad a 2–3 m, contraste percibido, foco real en la guía sobre TV, overscan, 4K, TalkBack/Switch Access, escalado de texto 2.0×, RTL/pseudo-localización, subtítulos/audio/Media3, tiempos de animación, preview en vivo y comparación lado a lado en TV real (la comparación de la ola 2 es en emulador). Todo ello está en §8.3 y en la checklist; esta especificación es el contrato para verificarlo, no la evidencia de haberlo hecho.

## 10. Handoff, revisión y siguientes pasos

### 10.1 Decisiones del owner y qué sigue abierto

El owner revisó esta spec y respondió el **2026-12-25** con las decisiones VIS-01…VIS-13 ([registro](decisions/2026-12-25-wave-2.md), aplicadas en §8.2): aprobó la spec para Fase 1, la paleta y el foco de dos señales, la geometría de 960×540 dp, la búsqueda de canales + EPG, el tema oscuro único, es/en con preparación RTL, el ajuste in-app de movimiento reducido, las 7 filas de Ajustes, «Acerca de» local y el mapa de botones/Back. Queda abierto:

1. **Validación en TV real** de legibilidad, foco, contraste, overscan y rendimiento (§8.3, NV-01…NV-10); el prototipo de la ola 2 solo cubre emulador.
2. **Preview en vivo** (VIS-02): no se adopta hasta que un spike demuestre que no daña scroll ni rendimiento en gama media; Fase 0 usa tarjeta estática/fallback.
3. **Identidad definitiva** (VIS-05): logo, icono, splash e ilustraciones propias antes de la primera release; no se incorporan en la ola 2.
4. **Revisión legal** de trade dress, licencias y atribución antes de publicar (NV-11).
5. **Revisión independiente** del PR y cierre de la evidencia de Fase 0 por el owner (AG-010).

### 10.2 Siguientes pasos concretos

- **AG-001 (shell de UI):** evidencia de la ola 2 en [spikes/ui-shell.md](spikes/ui-shell.md) y [ADR-0002](adr/0002-ui-shell-spike.md); la decisión de shell no se toma en esta spec.
- **AG-004 (guía a escala):** el spike de la ola 2 midió el prototipo con 3.000 canales/50.000 programas en emulador ([spikes/guide-scale.md](spikes/guide-scale.md)); validar D-03 y NV-04 en TV real antes de congelar.
- **AG-009 (fixtures):** los fixtures sintéticos de `tools/fixtures/guide` siguen siendo la base de datos de referencia; el prototipo generó datos propios deterministas sin modificarlos.
- **Tareas de implementación (tras el shell):** tokens como fuente única; componentes base (foco, hoja, diálogo, campo, chip, toggle, skeleton, toast, HUD); pruebas de contraste/estado; incorporación de fuentes e iconos con licencias y NOTICE; página de licencias.
- **Diseño de marca:** logo, icono de app, splash e ilustraciones propias (D-05); revisión legal de trade dress antes de publicar (ADR-0004/0005, NV-11).
- **QA de continuidad:** convertir [design/qa-checklist.md](design/qa-checklist.md) en issues/evidencia por release; no cerrar paridad visual sin TV real y revisión independiente.

### 10.3 Cómo mantener esta spec

- Los tokens se cambian primero en §3; después se recalcula [design/contrast.md](design/contrast.md) y se actualizan wireframes/checklist si cambia la geometría o el foco.
- Una decisión del owner que cambie alcance, marca, tema o foco se registra en §8 y, si es estructural, en un ADR; no se cambia por intuición en una implementación.
- Las diferencias que aparezcan en revisión visual o QA se añaden a la matriz de §8.1 con su motivo; un defecto no se convierte en «desviación intencionada» sin decisión del owner.

### 10.4 Proceso de esta entrega (trazabilidad)

- **Subagentes de investigación (DeepSeek 4.1 Flash, mismo proveedor/modelo):** `reference-scout` (auditoría y medición de la referencia), `tokens-a11y` (paleta, contraste, tipografía, geometría, foco/movimiento, accesibilidad, licencias) y `screens-qa` (inventario Fase 1, estados, mapa D-pad, wireframes y checklist), en paralelo y con notas solo en `local/ag-008/**` (ignorado por Git).
- **Integración:** el Lead (único escritor de archivos versionados) contrastó las tres investigaciones, reconcilió las diferencias de geometría/timings y redactó esta spec, sus anexos y el PR. Las notas de investigación se conservan en local para trazabilidad, no se versionan.
- **Revisión adversarial interna:** un cuarto subagente con contexto fresco revisó el borrador completo (huecos, afirmaciones sin evidencia, clean-room, enlaces) antes de abrir el PR; sus hallazgos se corrigieron. **No sustituye la revisión independiente del PR.**
- **Revisión independiente y aprobación:** pendientes; las realiza el owner u otro revisor que no haya participado en la autoría.
- **Revisión ola 2 (2026-12-25):** el Lead S6 aplicó D-01…D-13 a esta spec; `reference-scout` observó TiviMate 6.0.0 en emulador, `nsh-scout` investigó NSH y `compose-builder` construyó y midió el prototipo Compose for TV; un revisor adversarial con contexto fresco revisó el diff antes del PR. La evidencia está en [spikes/ui-shell.md](spikes/ui-shell.md) y [spikes/guide-scale.md](spikes/guide-scale.md).

## 11. Anexos, fuentes y procedencia

### 11.1 Anexos

| Documento | Para qué |
|---|---|
| [design/reference-audit.md](design/reference-audit.md) | Auditoría de la referencia TiviMate 6.0.0: índice y hashes de capturas, composición observada, paleta y geometría medidas, tipografía, foco, timings de smali, comportamiento y estados deducibles, huecos, lugares de consulta. |
| [design/contrast.md](design/contrast.md) | Cálculo WCAG 2.x de la paleta del borrador (fallos) y de la propuesta (tablas de texto, contenedores, foco, bordes, medios y scrims); método y verificación. |
| [design/wireframes.md](design/wireframes.md) | Wireframes propios W1–W15, matriz de estados detallada y notas de composición/foco por pantalla. |
| [design/qa-checklist.md](design/qa-checklist.md) | Checklist verificable de QA visual, foco, estados, 1080p/4K, overscan, gama media, TalkBack, escalado de texto, movimiento reducido y 32 idiomas/RTL. |

### 11.2 Fuentes de referencia y estándares

- **Referencia autorizada:** TiviMate 6.0.0 en `local/reference/tivimate/` (manifest local ignorado por Git, 23 capturas, 119 recursos XML descifrados, `strings.tsv`, smali original). Ruta y límites en [tivimate-reference.md](tivimate-reference.md); solo se ha consultado a través de esa ruta.
- **Documentación del proyecto:** [AGENTS.md](../AGENTS.md), [clean-room.md](clean-room.md), [tivimate-reference.md](tivimate-reference.md), [roadmap.md](roadmap.md), [product-brief.md](product-brief.md), [architecture.md](architecture.md), [ADR-0002](adr/0002-ui-shell-spike.md), [ADR-0004](adr/0004-visual-parity-and-open-assets.md), [ADR-0005](adr/0005-tivimate-as-primary-reference.md).
- **Estándares y documentación pública:** WCAG 2.2 (contraste y accesibilidad), guías de diseño para Android TV / 10-foot, documentación de Android TV (overscan, densidad, animación, TalkBack), Material Design (movimiento/estados), licencias oficiales de Phosphor, Roboto, Noto y Material Symbols (URLs en §3.8).
- **Procedencia:** no se han leído informes internos ni análisis de costes; no se han usado datos reales; no se han copiado recursos, textos, iconos, fuentes ni capturas como assets; no se han versionado capturas de TiviMate. Las notas de investigación y los scripts de medición locales están en `local/ag-008/**`, ignorados por Git.

### 11.3 Estado de verificación de esta entrega

- **Hecho (AG-008, 2026-12-24):** análisis estático de la referencia; cálculo de contraste de la paleta del borrador y de la propuesta; redacción de la spec, anexos, wireframes y checklist; verificación de licencias en fuentes públicas; revisión adversarial interna; gates ejecutados antes del PR.
- **Hecho (revisión ola 2, 2026-12-25):** aplicación de las decisiones del owner D-01…D-13; observación de TiviMate 6.0.0 en emulador; prototipo Compose for TV con 3.000 canales/50.000 programas en emulador; mediciones de arranque, D-pad, `gfxinfo`, memoria/CPU y capturas sintéticas; revisión adversarial interna del diff; gates ejecutados antes del PR. Ver [spikes/ui-shell.md](spikes/ui-shell.md) y [spikes/guide-scale.md](spikes/guide-scale.md).
- **No hecho:** implementación de producto, pruebas en TV real, TalkBack/Switch Access, mediciones en gama media/TV real, contraste con sonda, preview en vivo, revisión legal, revisión independiente del PR y aceptación de paridad visual.
- **Conclusión honesta:** esta spec está **aprobada para Fase 1 por el owner (2026-12-25)**; no declara paridad visual completa ni verificación en TV real. El prototipo de la ola 2 es evidencia de emulador, no producto ni TV real.
