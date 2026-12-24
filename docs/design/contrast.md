# Cálculos de contraste — TiviRust (AG-008)

**Anexo de trazabilidad de [docs/visual-spec.md](../visual-spec.md)** · **Estado:** tabla derivada, no normativa · **Fecha:** 2026-12-24

> **Fuente de verdad.** Los tokens normativos, sus valores y su uso están en [docs/visual-spec.md §3.1](../visual-spec.md#31-color). Este anexo es una **tabla derivada** para auditar el cumplimiento WCAG 2.x de la propuesta y documentar los fallos de la paleta del borrador anterior; si hay discrepancia, manda la spec. Cualquier cambio de token en la spec obliga a recalcular estas tablas.

**Método.** Contraste WCAG 2.x: luminancia relativa sRGB con umbral 0.04045 y exponente 2.4; ratio `(L_mayor + 0.05) / (L_menor + 0.05)`; se informan dos decimales. Umbrales: **AA texto normal 4.5:1**; **AA texto grande** (≥24 px o ≥18,66 px en negrita; en la práctica `title`, `heading`, `display`) y **componentes/indicadores no textuales y foco 3.0:1**; **AAA texto normal 7.0:1**. Las superficies translúcidas se componen en sRGB (como Android/Compose): `canal = alfa·fg + (1 − alfa)·fondo`; se reporta el **peor caso sobre vídeo blanco puro** (`#FFFFFF`) y como control sobre negro. Los ratios son aritméticos: no sustituyen la percepción en TV (panel, brillo, modo de imagen, reflejos, compresión). Cálculo reproducible con la fórmula indicada; los valores se han obtenido con una calculadora local de AG-008 (solo biblioteca estándar de Python, no versionada) y se han comprobado sin parejas exigibles por debajo del umbral.

Tipos: `text` = texto normal (AA ≥4.5; AAA ≥7.0); `large` = texto grande (AA ≥3.0); `ui` = componente/indicador no textual o foco (AA ≥3.0); `nota` = informativo, sin umbral exigible; `decor` = decorativo. Las columnas de veredicto se calculan siempre; aplica la del tipo. En `nota` y `decor` no se exige umbral.

## 1. Auditoría de la paleta del borrador anterior (referencia histórica)

> Esta sección evalúa los tokens que había en `docs/visual-spec.md` antes de AG-008 (`bg.base` `#0B0D10`, `bg.focus` `#263244`, `accent` `#3B82F6`, etc.). Se conserva para justificar los cambios de §0.3 de la spec; **no es la paleta vigente**.

| Token | Hex | Luminancia relativa | Uso |
|---|---|---:|---|
| `bg.base` | `#0B0D10` | 0.0040 |  |
| `bg.surface` | `#14181D` | 0.0089 |  |
| `bg.raised` | `#1C222A` | 0.0156 |  |
| `bg.focus` | `#263244` | 0.0311 |  |
| `stroke.subtle` | `#2B333D` | 0.0322 |  |
| `text.primary` | `#F4F6F8` | 0.9192 |  |
| `text.secondary` | `#AAB4BF` | 0.4495 |  |
| `text.disabled` | `#6B7480` | 0.1718 |  |
| `accent` | `#3B82F6` | 0.2355 |  |
| `focus.ring` | `#FFFFFF` | 1.0000 |  |
| `danger` | `#F87171` | 0.3296 |  |
| `success` | `#34D399` | 0.4962 |  |
| `warning` | `#FBBF24` | 0.5790 |  |

### A. Texto y colores semánticos sobre los fondos del borrador

| Uso | Tipo | fg | bg | L(fg) | L(bg) | Ratio | AA normal ≥4.5 | AA grande/UI ≥3.0 | AAA normal ≥7.0 |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| text.primary sobre bg.base | text | `#F4F6F8` | `#0B0D10` | 0.9192 | 0.0040 | **17.96:1** | ✓ | ✓ | ✓ |
| text.primary sobre bg.surface | text | `#F4F6F8` | `#14181D` | 0.9192 | 0.0089 | **16.45:1** | ✓ | ✓ | ✓ |
| text.primary sobre bg.raised | text | `#F4F6F8` | `#1C222A` | 0.9192 | 0.0156 | **14.78:1** | ✓ | ✓ | ✓ |
| text.primary sobre bg.focus | text | `#F4F6F8` | `#263244` | 0.9192 | 0.0311 | **11.95:1** | ✓ | ✓ | ✓ |
| text.secondary sobre bg.base | text | `#AAB4BF` | `#0B0D10` | 0.4495 | 0.0040 | **9.26:1** | ✓ | ✓ | ✓ |
| text.secondary sobre bg.surface | text | `#AAB4BF` | `#14181D` | 0.4495 | 0.0089 | **8.48:1** | ✓ | ✓ | ✓ |
| text.secondary sobre bg.raised | text | `#AAB4BF` | `#1C222A` | 0.4495 | 0.0156 | **7.62:1** | ✓ | ✓ | ✓ |
| text.secondary sobre bg.focus | text | `#AAB4BF` | `#263244` | 0.4495 | 0.0311 | **6.16:1** | ✓ | ✓ | ✗ |
| text.disabled sobre bg.base | text | `#6B7480` | `#0B0D10` | 0.1718 | 0.0040 | **4.11:1** | ✗ | ✓ | ✗ |
| text.disabled sobre bg.surface | text | `#6B7480` | `#14181D` | 0.1718 | 0.0089 | **3.76:1** | ✗ | ✓ | ✗ |
| text.disabled sobre bg.raised | text | `#6B7480` | `#1C222A` | 0.1718 | 0.0156 | **3.38:1** | ✗ | ✓ | ✗ |
| text.disabled sobre bg.focus | text | `#6B7480` | `#263244` | 0.1718 | 0.0311 | **2.73:1** | ✗ | ✗ | ✗ |
| accent sobre bg.base | text | `#3B82F6` | `#0B0D10` | 0.2355 | 0.0040 | **5.29:1** | ✓ | ✓ | ✗ |
| accent sobre bg.surface | text | `#3B82F6` | `#14181D` | 0.2355 | 0.0089 | **4.85:1** | ✓ | ✓ | ✗ |
| accent sobre bg.raised | text | `#3B82F6` | `#1C222A` | 0.2355 | 0.0156 | **4.35:1** | ✗ | ✓ | ✗ |
| accent sobre bg.focus | text | `#3B82F6` | `#263244` | 0.2355 | 0.0311 | **3.52:1** | ✗ | ✓ | ✗ |
| danger sobre bg.base | text | `#F87171` | `#0B0D10` | 0.3296 | 0.0040 | **7.03:1** | ✓ | ✓ | ✓ |
| danger sobre bg.surface | text | `#F87171` | `#14181D` | 0.3296 | 0.0089 | **6.44:1** | ✓ | ✓ | ✗ |
| danger sobre bg.raised | text | `#F87171` | `#1C222A` | 0.3296 | 0.0156 | **5.79:1** | ✓ | ✓ | ✗ |
| danger sobre bg.focus | text | `#F87171` | `#263244` | 0.3296 | 0.0311 | **4.68:1** | ✓ | ✓ | ✗ |
| success sobre bg.base | text | `#34D399` | `#0B0D10` | 0.4962 | 0.0040 | **10.12:1** | ✓ | ✓ | ✓ |
| success sobre bg.surface | text | `#34D399` | `#14181D` | 0.4962 | 0.0089 | **9.27:1** | ✓ | ✓ | ✓ |
| success sobre bg.raised | text | `#34D399` | `#1C222A` | 0.4962 | 0.0156 | **8.33:1** | ✓ | ✓ | ✓ |
| success sobre bg.focus | text | `#34D399` | `#263244` | 0.4962 | 0.0311 | **6.73:1** | ✓ | ✓ | ✗ |
| warning sobre bg.base | text | `#FBBF24` | `#0B0D10` | 0.5790 | 0.0040 | **11.66:1** | ✓ | ✓ | ✓ |
| warning sobre bg.surface | text | `#FBBF24` | `#14181D` | 0.5790 | 0.0089 | **10.68:1** | ✓ | ✓ | ✓ |
| warning sobre bg.raised | text | `#FBBF24` | `#1C222A` | 0.5790 | 0.0156 | **9.59:1** | ✓ | ✓ | ✓ |
| warning sobre bg.focus | text | `#FBBF24` | `#263244` | 0.5790 | 0.0311 | **7.76:1** | ✓ | ✓ | ✓ |

### B. Componentes, foco, bordes y medios del borrador

| Uso | Tipo | fg | bg | L(fg) | L(bg) | Ratio | AA normal ≥4.5 | AA grande/UI ≥3.0 | AAA normal ≥7.0 |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| texto blanco (#FFFFFF) sobre accent (botón primario típico) | text | `#FFFFFF` | `#3B82F6` | 1.0000 | 0.2355 | **3.68:1** | ✗ | ✓ | ✗ |
| texto oscuro (#0B0D10) sobre accent | text | `#0B0D10` | `#3B82F6` | 0.0040 | 0.2355 | **5.29:1** | ✓ | ✓ | ✗ |
| focus.ring sobre bg.base | ui | `#FFFFFF` | `#0B0D10` | 1.0000 | 0.0040 | **19.46:1** | ✓ | ✓ | ✓ |
| focus.ring sobre bg.surface | ui | `#FFFFFF` | `#14181D` | 1.0000 | 0.0089 | **17.82:1** | ✓ | ✓ | ✓ |
| focus.ring sobre bg.raised | ui | `#FFFFFF` | `#1C222A` | 1.0000 | 0.0156 | **16.01:1** | ✓ | ✓ | ✓ |
| focus.ring sobre bg.focus | ui | `#FFFFFF` | `#263244` | 1.0000 | 0.0311 | **12.95:1** | ✓ | ✓ | ✓ |
| bg.focus sobre bg.base (¿se distingue el relleno de foco?) | ui | `#263244` | `#0B0D10` | 0.0311 | 0.0040 | **1.50:1** | ✗ | ✗ | ✗ |
| bg.focus sobre bg.surface | ui | `#263244` | `#14181D` | 0.0311 | 0.0089 | **1.38:1** | ✗ | ✗ | ✗ |
| bg.focus sobre bg.raised | ui | `#263244` | `#1C222A` | 0.0311 | 0.0156 | **1.24:1** | ✗ | ✗ | ✗ |
| stroke.subtle sobre bg.base (borde de control) | ui | `#2B333D` | `#0B0D10` | 0.0322 | 0.0040 | **1.52:1** | ✗ | ✗ | ✗ |
| stroke.subtle sobre bg.surface (borde de control) | ui | `#2B333D` | `#14181D` | 0.0322 | 0.0089 | **1.40:1** | ✗ | ✗ | ✗ |
| stroke.subtle sobre bg.raised (borde de control) | ui | `#2B333D` | `#1C222A` | 0.0322 | 0.0156 | **1.25:1** | ✗ | ✗ | ✗ |
| focus.ring sobre vídeo blanco puro (#FFFFFF) | nota | `#FFFFFF` | `#FFFFFF` | 1.0000 | 1.0000 | **1.00:1** | ✗ | ✗ | ✗ |
| focus.ring sobre vídeo gris medio (#808080) | nota | `#FFFFFF` | `#808080` | 1.0000 | 0.2159 | **3.95:1** | ✗ | ✓ | ✗ |

### Fallos/riesgos detectados en el borrador

- text.disabled sobre bg.base — 4.11:1
- text.disabled sobre bg.surface — 3.76:1
- text.disabled sobre bg.raised — 3.38:1
- text.disabled sobre bg.focus — 2.73:1
- accent sobre bg.raised — 4.35:1
- accent sobre bg.focus — 3.52:1
- texto blanco (#FFFFFF) sobre accent (botón primario típico) — 3.68:1
- bg.focus sobre bg.base (¿se distingue el relleno de foco?) — 1.50:1
- bg.focus sobre bg.surface — 1.38:1
- bg.focus sobre bg.raised — 1.24:1
- stroke.subtle sobre bg.base (borde de control) — 1.52:1
- stroke.subtle sobre bg.surface (borde de control) — 1.40:1
- stroke.subtle sobre bg.raised (borde de control) — 1.25:1
- focus.ring sobre vídeo blanco puro (#FFFFFF) — 1.00:1

## 2. Paleta propuesta (normativa en la spec §3.1)

> Los valores y nombres de esta sección son los de [docs/visual-spec.md §3.1](../visual-spec.md#31-color). En las tablas, «placa de medios» = `overlay.media.plate` (`#060809` al 88 %), «scrim fuerte» = `overlay.media.strong` (`#060809` al 94 %), «atenuación de fondo tras diálogo» = `overlay.media.dim` (`#060809` al 80 %). `bg.scrim` es una **capa negra (`#000000`) al 60 %**: su compuesto sobre `bg.base` (`#101316`) es `#060809`, que es el fondo que usan las filas de `bg.scrim` (texto que se apoye en el velo; en la spec el texto va sobre paneles opacos o sobre `overlay.media.*`). No confundir con `#060809` al 60 %, que daría `#0A0C0E`.


| Token | Hex | Luminancia relativa | Uso |
|---|---|---:|---|
| `bg.base` | `#101316` | 0.0063 | Fondo global de la app; lienzo de la guía y de ajustes. |
| `bg.surface` | `#1D2023` | 0.0142 | Tarjetas, paneles laterales, filas de guía (superficie base). |
| `bg.raised` | `#2B2E31` | 0.0269 | Superficie elevada: listas anidadas, menús, campos, botón secundario. |
| `bg.inset` | `#060809` | 0.0023 | Pozos de entrada y fondo de pantallas de medios/overlays opacos. |
| `bg.pressed` | `#333B45` | 0.0426 | Fondo de estado pulsado en filas/controles secundarios (transitorio). |
| `bg.scrim` | `#060809` | 0.0023 | Scrim opaco de overlays y fondo de diálogo; base de las placas de medios. |
| `selection.fill` | `#23384F` | 0.0375 | Selección persistente (canal actual, filtro activo) sin foco. |
| `focus.fill` | `#E1E3E5` | 0.7660 | Relleno invertido de foco en filas, ajustes y botones; sustituye al azul oscuro del borrador. |
| `focus.ring` | `#FFFFFF` | 1.0000 | Anillo de foco (3 dp) en tarjetas, miniaturas y controles sobre medios que no admiten inversión. |
| `focus.edge` | `#060809` | 0.0023 | Filo oscuro de 2 dp por fuera del anillo o del relleno de foco; garantiza visibilidad sobre vídeo claro. |
| `text.primary` | `#E8EBEE` | 0.8275 | Títulos, nombres de canal, etiquetas de acción, texto de diálogo. |
| `text.secondary` | `#B4BEC9` | 0.5075 | Descripciones, metadatos, horas, ayudas. |
| `text.tertiary` | `#9CA7B3` | 0.3796 | Texto auxiliar de menor énfasis (contadores, textos de apoyo no críticos). |
| `text.disabled` | `#8C97A3` | 0.3035 | Contenido no disponible; informativo: cumple AA sobre base/surface/raised. No usar en selection.fill, bg.scrim ni como única señal de estado. |
| `text.inverse` | `#0B0E12` | 0.0043 | Texto oscuro sobre superficies claras (foco, botón primario, chips). |
| `text.on-accent` | `#06121E` | 0.0057 | Texto/icono oscuro sobre relleno accent. |
| `text.on-media` | `#FFFFFF` | 1.0000 | Texto principal sobre vídeo o placa de medios (siempre con scrim/placa). |
| `text.on-media.secondary` | `#D5DAE0` | 0.6967 | Metadatos sobre vídeo: solo sobre scrim fuerte (>=94 %) o placa (>=88 %). |
| `text.on-media.tertiary` | `#B9C2CC` | 0.5326 | Texto auxiliar sobre vídeo: solo sobre scrim fuerte (>=94 %). |
| `accent` | `#90CAF9` | 0.5501 | Enlaces, iconos activos, indicador de selección, barra de progreso, etiquetas de sección. |
| `accent.pressed` | `#6FB3E8` | 0.4145 | Relleno accent pulsado (botón/toggle). |
| `accent.fill` | `#90CAF9` | 0.5501 | Relleno de acento (toggle ON, chip activo, botón de acento). |
| `accent.subtle` | `#15324A` | 0.0294 | Fondo teñido de acento (chip activo, fila informativa, selección de filtro). |
| `accent.onSubtle` | `#CDE9FF` | 0.7848 | Texto/icono sobre accent.subtle. |
| `action.primary.fill` | `#E1E3E5` | 0.7660 | Botón primario (la acción recomendada): relleno claro, como la referencia observada. |
| `action.primary.pressed` | `#C9CED4` | 0.6131 | Botón primario pulsado. |
| `action.primary.fg` | `#0B0E12` | 0.0043 | Texto/icono del botón primario. |
| `action.secondary.fill` | `#2B2E31` | 0.0269 | Botón secundario y controles neutros. |
| `action.secondary.fg` | `#E8EBEE` | 0.8275 | Texto/icono del botón secundario. |
| `danger` | `#FF8A85` | 0.4113 | Errores, acciones destructivas y texto de alerta; también relleno de botón destructivo con danger.on. |
| `danger.on` | `#1B0707` | 0.0040 | Texto/icono sobre relleno danger. |
| `danger.subtle` | `#3B1C1F` | 0.0186 | Fondo de banners/avisos de error. |
| `danger.onSubtle` | `#FFC5C0` | 0.6500 | Texto/icono sobre danger.subtle. |
| `success` | `#34D399` | 0.4962 | Confirmaciones, estado correcto, icono/relleno positivo. |
| `success.on` | `#04150F` | 0.0060 | Texto/icono sobre relleno success. |
| `success.subtle` | `#10342A` | 0.0273 | Fondo de banners de éxito/estado correcto. |
| `success.onSubtle` | `#9CF0CE` | 0.7384 | Texto/icono sobre success.subtle. |
| `warning` | `#FBBF24` | 0.5790 | Avisos, advertencias, relleno de aviso. |
| `warning.on` | `#1A1200` | 0.0065 | Texto/icono sobre relleno warning. |
| `warning.subtle` | `#3A2B0F` | 0.0266 | Fondo de banners de aviso. |
| `warning.onSubtle` | `#FFE2A6` | 0.7841 | Texto/icono sobre warning.subtle. |
| `info` | `#90CAF9` | 0.5501 | Información y estados neutros; mismo valor que accent (alias semántico). |
| `info.on` | `#06121E` | 0.0057 | Texto/icono sobre relleno info. |
| `info.subtle` | `#15324A` | 0.0294 | Fondo de banners informativos. |
| `info.onSubtle` | `#CDE9FF` | 0.7848 | Texto/icono sobre info.subtle. |
| `border.subtle` | `#363F49` | 0.0482 | Separadores decorativos de 1 dp; NO basta como borde de control. |
| `border.control` | `#77828E` | 0.2184 | Borde de 1 dp de campos, botones contorneados y agrupadores que necesitan límite perceptible (>=3:1). |
| `skeleton.base` | `#2E3740` | 0.0368 | Forma base de skeleton (estática); decorativa, sin texto. |
| `skeleton.highlight` | `#414D59` | 0.0715 | Brillo de skeleton (solo si el movimiento está permitido; estático con movimiento reducido). |
| `player.progress.track` | `#77828E` | 0.2184 | Pista de la barra de progreso/tiempo sobre scrim. |
| `player.progress.fill` | `#FFFFFF` | 1.0000 | Relleno de la barra de progreso/tiempo sobre scrim. |

### Capas translúcidas sobre vídeo (composición alfa en sRGB)

| Capa | Componente | Sobre | Color compuesto | L |
|---|---|---|---|---:|
| placa de medios (peor caso vídeo blanco) | `#060809 @ 88 %` | `#FFFFFF` | `#242627` | 0.0191 |
| placa de medios (vídeo negro) | `#060809 @ 88 %` | `#000000` | `#050708` | 0.0020 |
| scrim fuerte (peor caso vídeo blanco) | `#060809 @ 94 %` | `#FFFFFF` | `#151718` | 0.0084 |
| scrim fuerte (vídeo negro) | `#060809 @ 94 %` | `#000000` | `#060808` | 0.0023 |
| atenuación de fondo tras diálogo (vídeo blanco) | `#060809 @ 80 %` | `#FFFFFF` | `#38393A` | 0.0407 |

## 3. Tablas de contraste de la propuesta

### A. Texto y semántica sobre superficies oscuras (AA texto normal)

| Uso | Tipo | fg | bg | L(fg) | L(bg) | Ratio | AA normal ≥4.5 | AA grande/UI ≥3.0 | AAA normal ≥7.0 |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| text.primary sobre bg.base | text | `#E8EBEE` | `#101316` | 0.8275 | 0.0063 | **15.57:1** | ✓ | ✓ | ✓ |
| text.primary sobre bg.surface | text | `#E8EBEE` | `#1D2023` | 0.8275 | 0.0142 | **13.68:1** | ✓ | ✓ | ✓ |
| text.primary sobre bg.raised | text | `#E8EBEE` | `#2B2E31` | 0.8275 | 0.0269 | **11.41:1** | ✓ | ✓ | ✓ |
| text.primary sobre bg.pressed | text | `#E8EBEE` | `#333B45` | 0.8275 | 0.0426 | **9.47:1** | ✓ | ✓ | ✓ |
| text.primary sobre selection.fill | text | `#E8EBEE` | `#23384F` | 0.8275 | 0.0375 | **10.03:1** | ✓ | ✓ | ✓ |
| text.secondary sobre bg.base | text | `#B4BEC9` | `#101316` | 0.5075 | 0.0063 | **9.90:1** | ✓ | ✓ | ✓ |
| text.secondary sobre bg.surface | text | `#B4BEC9` | `#1D2023` | 0.5075 | 0.0142 | **8.69:1** | ✓ | ✓ | ✓ |
| text.secondary sobre bg.raised | text | `#B4BEC9` | `#2B2E31` | 0.5075 | 0.0269 | **7.25:1** | ✓ | ✓ | ✓ |
| text.secondary sobre bg.pressed | text | `#B4BEC9` | `#333B45` | 0.5075 | 0.0426 | **6.02:1** | ✓ | ✓ | ✗ |
| text.secondary sobre selection.fill | text | `#B4BEC9` | `#23384F` | 0.5075 | 0.0375 | **6.37:1** | ✓ | ✓ | ✗ |
| text.tertiary sobre bg.base | text | `#9CA7B3` | `#101316` | 0.3796 | 0.0063 | **7.63:1** | ✓ | ✓ | ✓ |
| text.tertiary sobre bg.surface | text | `#9CA7B3` | `#1D2023` | 0.3796 | 0.0142 | **6.70:1** | ✓ | ✓ | ✗ |
| text.tertiary sobre bg.raised | text | `#9CA7B3` | `#2B2E31` | 0.3796 | 0.0269 | **5.59:1** | ✓ | ✓ | ✗ |
| text.tertiary sobre bg.pressed | text | `#9CA7B3` | `#333B45` | 0.3796 | 0.0426 | **4.64:1** | ✓ | ✓ | ✗ |
| text.tertiary sobre selection.fill | text | `#9CA7B3` | `#23384F` | 0.3796 | 0.0375 | **4.91:1** | ✓ | ✓ | ✗ |
| accent sobre bg.base | text | `#90CAF9` | `#101316` | 0.5501 | 0.0063 | **10.65:1** | ✓ | ✓ | ✓ |
| accent sobre bg.surface | text | `#90CAF9` | `#1D2023` | 0.5501 | 0.0142 | **9.35:1** | ✓ | ✓ | ✓ |
| accent sobre bg.raised | text | `#90CAF9` | `#2B2E31` | 0.5501 | 0.0269 | **7.80:1** | ✓ | ✓ | ✓ |
| accent sobre bg.pressed | text | `#90CAF9` | `#333B45` | 0.5501 | 0.0426 | **6.48:1** | ✓ | ✓ | ✗ |
| accent sobre selection.fill | text | `#90CAF9` | `#23384F` | 0.5501 | 0.0375 | **6.86:1** | ✓ | ✓ | ✗ |
| danger sobre bg.base | text | `#FF8A85` | `#101316` | 0.4113 | 0.0063 | **8.19:1** | ✓ | ✓ | ✓ |
| danger sobre bg.surface | text | `#FF8A85` | `#1D2023` | 0.4113 | 0.0142 | **7.19:1** | ✓ | ✓ | ✓ |
| danger sobre bg.raised | text | `#FF8A85` | `#2B2E31` | 0.4113 | 0.0269 | **6.00:1** | ✓ | ✓ | ✗ |
| danger sobre bg.pressed | text | `#FF8A85` | `#333B45` | 0.4113 | 0.0426 | **4.98:1** | ✓ | ✓ | ✗ |
| danger sobre selection.fill | text | `#FF8A85` | `#23384F` | 0.4113 | 0.0375 | **5.27:1** | ✓ | ✓ | ✗ |
| success sobre bg.base | text | `#34D399` | `#101316` | 0.4962 | 0.0063 | **9.69:1** | ✓ | ✓ | ✓ |
| success sobre bg.surface | text | `#34D399` | `#1D2023` | 0.4962 | 0.0142 | **8.51:1** | ✓ | ✓ | ✓ |
| success sobre bg.raised | text | `#34D399` | `#2B2E31` | 0.4962 | 0.0269 | **7.10:1** | ✓ | ✓ | ✓ |
| success sobre bg.pressed | text | `#34D399` | `#333B45` | 0.4962 | 0.0426 | **5.90:1** | ✓ | ✓ | ✗ |
| success sobre selection.fill | text | `#34D399` | `#23384F` | 0.4962 | 0.0375 | **6.24:1** | ✓ | ✓ | ✗ |
| warning sobre bg.base | text | `#FBBF24` | `#101316` | 0.5790 | 0.0063 | **11.16:1** | ✓ | ✓ | ✓ |
| warning sobre bg.surface | text | `#FBBF24` | `#1D2023` | 0.5790 | 0.0142 | **9.80:1** | ✓ | ✓ | ✓ |
| warning sobre bg.raised | text | `#FBBF24` | `#2B2E31` | 0.5790 | 0.0269 | **8.18:1** | ✓ | ✓ | ✓ |
| warning sobre bg.pressed | text | `#FBBF24` | `#333B45` | 0.5790 | 0.0426 | **6.79:1** | ✓ | ✓ | ✗ |
| warning sobre selection.fill | text | `#FBBF24` | `#23384F` | 0.5790 | 0.0375 | **7.19:1** | ✓ | ✓ | ✓ |
| text.disabled sobre bg.base | text | `#8C97A3` | `#101316` | 0.3035 | 0.0063 | **6.28:1** | ✓ | ✓ | ✗ |
| text.disabled sobre bg.surface | text | `#8C97A3` | `#1D2023` | 0.3035 | 0.0142 | **5.51:1** | ✓ | ✓ | ✗ |
| text.disabled sobre bg.raised | text | `#8C97A3` | `#2B2E31` | 0.3035 | 0.0269 | **4.60:1** | ✓ | ✓ | ✗ |
| text.primary sobre bg.scrim (compuesto #060809 sobre bg.base) | text | `#E8EBEE` | `#060809` | 0.8275 | 0.0023 | **16.77:1** | ✓ | ✓ | ✓ |
| text.secondary sobre bg.scrim (compuesto #060809 sobre bg.base) | text | `#B4BEC9` | `#060809` | 0.5075 | 0.0023 | **10.65:1** | ✓ | ✓ | ✓ |
| text.tertiary sobre bg.scrim (compuesto #060809 sobre bg.base) | text | `#9CA7B3` | `#060809` | 0.3796 | 0.0023 | **8.21:1** | ✓ | ✓ | ✓ |
| accent sobre bg.scrim (compuesto #060809 sobre bg.base) | text | `#90CAF9` | `#060809` | 0.5501 | 0.0023 | **11.47:1** | ✓ | ✓ | ✓ |
| danger sobre bg.scrim (compuesto #060809 sobre bg.base) | text | `#FF8A85` | `#060809` | 0.4113 | 0.0023 | **8.82:1** | ✓ | ✓ | ✓ |

### B. Texto y semántica sobre fondos teñidos (.subtle)

| Uso | Tipo | fg | bg | L(fg) | L(bg) | Ratio | AA normal ≥4.5 | AA grande/UI ≥3.0 | AAA normal ≥7.0 |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| text.primary sobre danger.subtle | text | `#E8EBEE` | `#3B1C1F` | 0.8275 | 0.0186 | **12.79:1** | ✓ | ✓ | ✓ |
| text.secondary sobre danger.subtle | text | `#B4BEC9` | `#3B1C1F` | 0.5075 | 0.0186 | **8.13:1** | ✓ | ✓ | ✓ |
| danger.onSubtle sobre danger.subtle | text | `#FFC5C0` | `#3B1C1F` | 0.6500 | 0.0186 | **10.20:1** | ✓ | ✓ | ✓ |
| danger (icono) sobre danger.subtle | ui | `#FF8A85` | `#3B1C1F` | 0.4113 | 0.0186 | **6.73:1** | ✓ | ✓ | ✗ |
| text.primary sobre success.subtle | text | `#E8EBEE` | `#10342A` | 0.8275 | 0.0273 | **11.35:1** | ✓ | ✓ | ✓ |
| text.secondary sobre success.subtle | text | `#B4BEC9` | `#10342A` | 0.5075 | 0.0273 | **7.21:1** | ✓ | ✓ | ✓ |
| success.onSubtle sobre success.subtle | text | `#9CF0CE` | `#10342A` | 0.7384 | 0.0273 | **10.20:1** | ✓ | ✓ | ✓ |
| success (icono) sobre success.subtle | ui | `#34D399` | `#10342A` | 0.4962 | 0.0273 | **7.06:1** | ✓ | ✓ | ✓ |
| text.primary sobre warning.subtle | text | `#E8EBEE` | `#3A2B0F` | 0.8275 | 0.0266 | **11.45:1** | ✓ | ✓ | ✓ |
| text.secondary sobre warning.subtle | text | `#B4BEC9` | `#3A2B0F` | 0.5075 | 0.0266 | **7.28:1** | ✓ | ✓ | ✓ |
| warning.onSubtle sobre warning.subtle | text | `#FFE2A6` | `#3A2B0F` | 0.7841 | 0.0266 | **10.89:1** | ✓ | ✓ | ✓ |
| warning (icono) sobre warning.subtle | ui | `#FBBF24` | `#3A2B0F` | 0.5790 | 0.0266 | **8.21:1** | ✓ | ✓ | ✓ |
| text.primary sobre accent.subtle | text | `#E8EBEE` | `#15324A` | 0.8275 | 0.0294 | **11.06:1** | ✓ | ✓ | ✓ |
| text.secondary sobre accent.subtle | text | `#B4BEC9` | `#15324A` | 0.5075 | 0.0294 | **7.03:1** | ✓ | ✓ | ✓ |
| accent.onSubtle sobre accent.subtle | text | `#CDE9FF` | `#15324A` | 0.7848 | 0.0294 | **10.52:1** | ✓ | ✓ | ✓ |
| accent (icono) sobre accent.subtle | ui | `#90CAF9` | `#15324A` | 0.5501 | 0.0294 | **7.56:1** | ✓ | ✓ | ✓ |
| text.tertiary sobre accent.subtle | text | `#9CA7B3` | `#15324A` | 0.3796 | 0.0294 | **5.41:1** | ✓ | ✓ | ✗ |

### C. Texto sobre rellenos claros, de acento y semánticos

| Uso | Tipo | fg | bg | L(fg) | L(bg) | Ratio | AA normal ≥4.5 | AA grande/UI ≥3.0 | AAA normal ≥7.0 |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| text.inverse sobre focus.fill | text | `#0B0E12` | `#E1E3E5` | 0.0043 | 0.7660 | **15.03:1** | ✓ | ✓ | ✓ |
| text.inverse sobre action.primary.fill | text | `#0B0E12` | `#E1E3E5` | 0.0043 | 0.7660 | **15.03:1** | ✓ | ✓ | ✓ |
| text.inverse sobre action.primary.pressed | text | `#0B0E12` | `#C9CED4` | 0.0043 | 0.6131 | **12.21:1** | ✓ | ✓ | ✓ |
| text.on-accent sobre accent.fill | text | `#06121E` | `#90CAF9` | 0.0057 | 0.5501 | **10.78:1** | ✓ | ✓ | ✓ |
| text.on-accent sobre accent.pressed | text | `#06121E` | `#6FB3E8` | 0.0057 | 0.4145 | **8.35:1** | ✓ | ✓ | ✓ |
| danger.on sobre relleno danger | text | `#1B0707` | `#FF8A85` | 0.0040 | 0.4113 | **8.54:1** | ✓ | ✓ | ✓ |
| success.on sobre relleno success | text | `#04150F` | `#34D399` | 0.0060 | 0.4962 | **9.76:1** | ✓ | ✓ | ✓ |
| warning.on sobre relleno warning | text | `#1A1200` | `#FBBF24` | 0.0065 | 0.5790 | **11.13:1** | ✓ | ✓ | ✓ |
| info.on sobre relleno info | text | `#06121E` | `#90CAF9` | 0.0057 | 0.5501 | **10.78:1** | ✓ | ✓ | ✓ |
| action.primary.fg sobre action.primary.fill | text | `#0B0E12` | `#E1E3E5` | 0.0043 | 0.7660 | **15.03:1** | ✓ | ✓ | ✓ |
| action.primary.fg sobre action.primary.pressed | text | `#0B0E12` | `#C9CED4` | 0.0043 | 0.6131 | **12.21:1** | ✓ | ✓ | ✓ |
| action.secondary.fg sobre action.secondary.fill | text | `#E8EBEE` | `#2B2E31` | 0.8275 | 0.0269 | **11.41:1** | ✓ | ✓ | ✓ |
| action.secondary.fg sobre bg.pressed | text | `#E8EBEE` | `#333B45` | 0.8275 | 0.0426 | **9.47:1** | ✓ | ✓ | ✓ |

### D. Medios: texto y controles sobre vídeo con scrim/placa (peor caso blanco puro)

| Uso | Tipo | fg | bg | L(fg) | L(bg) | Ratio | AA normal ≥4.5 | AA grande/UI ≥3.0 | AAA normal ≥7.0 |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| text.on-media sobre placa 88 % · peor caso vídeo blanco | text | `#FFFFFF` | `#242627` | 1.0000 | 0.0191 | **15.20:1** | ✓ | ✓ | ✓ |
| text.on-media secundario sobre placa 88 % · peor caso vídeo blanco | text | `#D5DAE0` | `#242627` | 0.6967 | 0.0191 | **10.81:1** | ✓ | ✓ | ✓ |
| text.on-media sobre placa 88 % · vídeo negro | text | `#FFFFFF` | `#050708` | 1.0000 | 0.0020 | **20.19:1** | ✓ | ✓ | ✓ |
| accent sobre placa 88 % · peor caso vídeo blanco | large | `#90CAF9` | `#242627` | 0.5501 | 0.0191 | **8.69:1** | ✓ | ✓ | ✓ |
| danger sobre placa 88 % · peor caso vídeo blanco | large | `#FF8A85` | `#242627` | 0.4113 | 0.0191 | **6.68:1** | ✓ | ✓ | ✗ |
| text.on-media sobre scrim fuerte 94 % · peor caso vídeo blanco | text | `#FFFFFF` | `#151718` | 1.0000 | 0.0084 | **17.99:1** | ✓ | ✓ | ✓ |
| text.on-media secundario sobre scrim fuerte 94 % · peor caso vídeo blanco | text | `#D5DAE0` | `#151718` | 0.6967 | 0.0084 | **12.79:1** | ✓ | ✓ | ✓ |
| text.on-media sobre scrim fuerte 94 % · vídeo negro | text | `#FFFFFF` | `#060808` | 1.0000 | 0.0023 | **20.08:1** | ✓ | ✓ | ✓ |
| accent sobre scrim fuerte 94 % · peor caso vídeo blanco | large | `#90CAF9` | `#151718` | 0.5501 | 0.0084 | **10.28:1** | ✓ | ✓ | ✓ |
| danger sobre scrim fuerte 94 % · peor caso vídeo blanco | large | `#FF8A85` | `#151718` | 0.4113 | 0.0084 | **7.90:1** | ✓ | ✓ | ✓ |
| text.on-media terciario sobre scrim fuerte 94 % · peor caso vídeo blanco | text | `#B9C2CC` | `#151718` | 0.5326 | 0.0084 | **9.98:1** | ✓ | ✓ | ✓ |
| text.on-media terciario sobre placa 88 % · peor caso vídeo blanco | text | `#B9C2CC` | `#242627` | 0.5326 | 0.0191 | **8.43:1** | ✓ | ✓ | ✓ |
| player.live (danger) sobre scrim fuerte 94 % · peor caso vídeo blanco | large | `#FF8A85` | `#151718` | 0.4113 | 0.0084 | **7.90:1** | ✓ | ✓ | ✓ |
| player.progress.track sobre scrim fuerte 94 % · peor caso vídeo blanco | ui | `#77828E` | `#151718` | 0.2184 | 0.0084 | **4.60:1** | ✓ | ✓ | ✗ |
| player.progress.fill sobre scrim fuerte 94 % · peor caso vídeo blanco | ui | `#FFFFFF` | `#151718` | 1.0000 | 0.0084 | **17.99:1** | ✓ | ✓ | ✓ |
| player.progress.track sobre placa 88 % · peor caso vídeo blanco | ui | `#77828E` | `#242627` | 0.2184 | 0.0191 | **3.89:1** | ✗ | ✓ | ✗ |
| player.progress.track sobre bg.scrim (compuesto #060809) | ui | `#77828E` | `#060809` | 0.2184 | 0.0023 | **5.13:1** | ✓ | ✓ | ✗ |
| player.progress.fill sobre bg.scrim (compuesto #060809) | ui | `#FFFFFF` | `#060809` | 1.0000 | 0.0023 | **20.07:1** | ✓ | ✓ | ✓ |

### E. Foco y controles: anillo, relleno invertido y filo sobre fondos y vídeo

| Uso | Tipo | fg | bg | L(fg) | L(bg) | Ratio | AA normal ≥4.5 | AA grande/UI ≥3.0 | AAA normal ≥7.0 |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| focus.ring sobre bg.base | ui | `#FFFFFF` | `#101316` | 1.0000 | 0.0063 | **18.64:1** | ✓ | ✓ | ✓ |
| focus.ring sobre bg.surface | ui | `#FFFFFF` | `#1D2023` | 1.0000 | 0.0142 | **16.37:1** | ✓ | ✓ | ✓ |
| focus.ring sobre bg.raised | ui | `#FFFFFF` | `#2B2E31` | 1.0000 | 0.0269 | **13.66:1** | ✓ | ✓ | ✓ |
| focus.ring sobre selection.fill | ui | `#FFFFFF` | `#23384F` | 1.0000 | 0.0375 | **12.00:1** | ✓ | ✓ | ✓ |
| focus.ring sobre bg.scrim | ui | `#FFFFFF` | `#060809` | 1.0000 | 0.0023 | **20.07:1** | ✓ | ✓ | ✓ |
| focus.ring sobre focus.edge (#060809) | ui | `#FFFFFF` | `#060809` | 1.0000 | 0.0023 | **20.07:1** | ✓ | ✓ | ✓ |
| focus.ring sobre placa 88 % (vídeo blanco) | ui | `#FFFFFF` | `#242627` | 1.0000 | 0.0191 | **15.20:1** | ✓ | ✓ | ✓ |
| focus.ring sobre scrim fuerte 94 % (vídeo blanco) | ui | `#FFFFFF` | `#151718` | 1.0000 | 0.0084 | **17.99:1** | ✓ | ✓ | ✓ |
| focus.edge sobre vídeo blanco puro (#FFFFFF) | ui | `#060809` | `#FFFFFF` | 0.0023 | 1.0000 | **20.07:1** | ✓ | ✓ | ✓ |
| focus.edge sobre vídeo gris medio (#808080) | ui | `#060809` | `#808080` | 0.0023 | 0.2159 | **5.08:1** | ✓ | ✓ | ✗ |
| focus.fill sobre bg.base | ui | `#E1E3E5` | `#101316` | 0.7660 | 0.0063 | **14.48:1** | ✓ | ✓ | ✓ |
| focus.fill sobre bg.surface | ui | `#E1E3E5` | `#1D2023` | 0.7660 | 0.0142 | **12.72:1** | ✓ | ✓ | ✓ |
| focus.fill sobre bg.raised | ui | `#E1E3E5` | `#2B2E31` | 0.7660 | 0.0269 | **10.61:1** | ✓ | ✓ | ✓ |
| focus.fill sobre selection.fill | ui | `#E1E3E5` | `#23384F` | 0.7660 | 0.0375 | **9.33:1** | ✓ | ✓ | ✓ |
| focus.fill sobre bg.scrim | ui | `#E1E3E5` | `#060809` | 0.7660 | 0.0023 | **15.60:1** | ✓ | ✓ | ✓ |
| focus.fill sobre focus.edge (#060809) | ui | `#E1E3E5` | `#060809` | 0.7660 | 0.0023 | **15.60:1** | ✓ | ✓ | ✓ |
| focus.fill sobre vídeo blanco SIN edge (no usar así) | nota | `#E1E3E5` | `#FFFFFF` | 0.7660 | 1.0000 | **1.29:1** | ✗ | ✗ | ✗ |
| focus.fill sobre vídeo gris SIN edge (no usar así) | nota | `#E1E3E5` | `#808080` | 0.7660 | 0.2159 | **3.07:1** | ✗ | ✓ | ✗ |
| action.primary.fill sobre bg.base | ui | `#E1E3E5` | `#101316` | 0.7660 | 0.0063 | **14.48:1** | ✓ | ✓ | ✓ |
| action.primary.fill sobre bg.surface | ui | `#E1E3E5` | `#1D2023` | 0.7660 | 0.0142 | **12.72:1** | ✓ | ✓ | ✓ |
| action.primary.fill sobre bg.raised | ui | `#E1E3E5` | `#2B2E31` | 0.7660 | 0.0269 | **10.61:1** | ✓ | ✓ | ✓ |

### F. Bordes: control (>=3:1) frente a separadores decorativos

| Uso | Tipo | fg | bg | L(fg) | L(bg) | Ratio | AA normal ≥4.5 | AA grande/UI ≥3.0 | AAA normal ≥7.0 |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| border.control sobre bg.base | ui | `#77828E` | `#101316` | 0.2184 | 0.0063 | **4.76:1** | ✓ | ✓ | ✗ |
| border.control sobre bg.surface | ui | `#77828E` | `#1D2023` | 0.2184 | 0.0142 | **4.18:1** | ✗ | ✓ | ✗ |
| border.control sobre bg.raised | ui | `#77828E` | `#2B2E31` | 0.2184 | 0.0269 | **3.49:1** | ✗ | ✓ | ✗ |
| border.control sobre selection.fill | ui | `#77828E` | `#23384F` | 0.2184 | 0.0375 | **3.07:1** | ✗ | ✓ | ✗ |
| border.control sobre placa 88 % (vídeo blanco) | ui | `#77828E` | `#242627` | 0.2184 | 0.0191 | **3.89:1** | ✗ | ✓ | ✗ |
| border.subtle sobre bg.base (decorativo) | decor | `#363F49` | `#101316` | 0.0482 | 0.0063 | **1.74:1** | n/a | n/a | n/a |
| border.subtle sobre bg.surface (decorativo) | decor | `#363F49` | `#1D2023` | 0.0482 | 0.0142 | **1.53:1** | n/a | n/a | n/a |
| border.subtle sobre bg.raised (decorativo) | decor | `#363F49` | `#2B2E31` | 0.0482 | 0.0269 | **1.28:1** | n/a | n/a | n/a |

### G. Skeleton y scrim de atenuación

| Uso | Tipo | fg | bg | L(fg) | L(bg) | Ratio | AA normal ≥4.5 | AA grande/UI ≥3.0 | AAA normal ≥7.0 |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| skeleton.base sobre bg.base (decorativo) | decor | `#2E3740` | `#101316` | 0.0368 | 0.0063 | **1.54:1** | n/a | n/a | n/a |
| skeleton.base sobre bg.surface (decorativo) | decor | `#2E3740` | `#1D2023` | 0.0368 | 0.0142 | **1.35:1** | n/a | n/a | n/a |
| skeleton.highlight sobre bg.base (decorativo) | decor | `#414D59` | `#101316` | 0.0715 | 0.0063 | **2.16:1** | n/a | n/a | n/a |
| skeleton.highlight sobre bg.surface (decorativo) | decor | `#414D59` | `#1D2023` | 0.0715 | 0.0142 | **1.89:1** | n/a | n/a | n/a |
| skeleton.highlight sobre skeleton.base (decorativo) | decor | `#414D59` | `#2E3740` | 0.0715 | 0.0368 | **1.40:1** | n/a | n/a | n/a |

## 4. Comprobación y lectura

**0 parejas exigibles por debajo del umbral.** Todas las parejas de tipo `text` cumplen AA ≥4.5:1; todas las `large`/`ui` cumplen ≥3.0:1. Mínimos de la propuesta: `text.disabled` sobre `bg.raised` 4.60:1 (texto no esencial; el resto de texto ≥4.64:1), `border.control` sobre `selection.fill` 3.07:1 (UI), `focus.fill` sobre `bg.raised` 10.61:1, anillo de foco ≥12.0:1 sobre superficies oscuras, filo `focus.edge` 20.07:1 sobre vídeo blanco, texto principal sobre placa de medios 15.20:1 en el peor caso (secundario 10.81:1, terciario 8.43:1).

**Fallos del borrador que motivaron el cambio:** `accent` `#3B82F6` sobre `bg.raised` 4.35:1 y sobre `bg.focus` 3.52:1; texto blanco sobre `accent` 3.68:1; `text.disabled` 4.11 / 3.76 / 3.38 / 2.73:1; `stroke.subtle` 1.52 / 1.40 / 1.25:1 como borde de control; `bg.focus` frente a base/surface/raised 1.50 / 1.38 / 1.24:1; `focus.ring` blanco sobre vídeo blanco 1.00:1 sin filo. Todos ellos quedan corregidos en la propuesta (sección 2 y 3).

**Límites.** Los ratios no incorporan el contraste percibido real, el modo de imagen de la TV, el ángulo de visión, el reflejo ambiental, la compresión de vídeo ni la respuesta del panel; la validación en TV real está pendiente (`NO VERIFICADO`, §8.3 de la spec). Los semánticos (`danger`, `success`, `warning`) no se observaron en la referencia; son propuesta propia. El texto secundario `#606060` de la referencia (2.60:1 sobre `#1D2023`) no se adopta.
