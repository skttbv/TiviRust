# Auditoría de referencia visual — TiviMate 6.0.0

**Anexo de trazabilidad de [docs/visual-spec.md](../visual-spec.md)** · **Estado:** evidencia para la propuesta de AG-008 (no normativo) · **Fecha:** 2026-12-24

> **Nota de integración (2026-12-25).** Esta auditoría es la foto del 2026-12-24. La ola 2 añadió observación de TiviMate 6.0.0 en marcha en `emulator-5554` (lista M3U sintética de 16 canales, sin EPG; layout compacto) y un prototipo Compose; ver [docs/spikes/ui-shell.md](../spikes/ui-shell.md) §4 y [guide-scale.md](../spikes/guide-scale.md). Sigue sin haber TV real ni observación de los flujos de reproductor/HUD, búsqueda, detalle, menús, errores u offline; la evidencia de emulador no demuestra paridad.

> **Qué es este documento.** Resume los hechos que se han **observado** en la referencia autorizada TiviMate 6.0.0 y las **inferencias** que se derivan de ellos. Los tokens, medidas, pantallas y decisiones normativas están en [docs/visual-spec.md](../visual-spec.md); aquí solo se documenta de dónde salen, con qué confianza y qué no se ha podido comprobar. Las etiquetas **OBSERVADO**, **INFERIDO**, **PROPUESTO** y **NO VERIFICADO** tienen el significado de §0.1 de la spec.

## 1. Fuentes y método

| Aspecto | Detalle |
|---|---|
| Referencia vigente | TiviMate 6.0.0, ruta local autorizada `local/reference/tivimate/` (ignorada por Git), con manifiesto en su `README.md` (APK mod 6.0.0, hash, 23 capturas, 119 recursos XML descifrados, `strings.tsv`, smali original). |
| Capturas | 23 PNG en `screenshots/ui/` (8) y `screenshots/verify/` (15); **9 imágenes únicas** (el lote `verify/` repite byte a byte las mismas tomas; solo `c1_settings` es nueva). 2340×1080 (emuladores 5554/5556) y 1920×1080 (ADT-3). Son emuladores, no TV real. |
| Recursos | 119 XML binarios Android descifrados en `decompiled/resources/`: 33 layouts y 86 pantallas/estructuras de preferencias y vistas. No incluyen `values/` con colores o estilos con nombre; los hex de superficies se miden en píxeles. |
| Comportamiento y timings | `decompiled/smali_orig/` (utilidades de animación, timeouts del reproductor), `decompiled/strings.tsv` y claves de preferencias de los XML. |
| Herramientas | Medición de píxeles con Pillow (color, bandas de tinta, ajustes de esquina), lectura de XML binario con una sonda local desechable (solo agregados y valores), lectura estática de smali. Nada de esto se versiona ni forma parte del producto. |
| No consultado | Informes internos ni análisis de costes; no se ha accedido a directorios fuera de la referencia; no se usan datos reales, cuentas ni credenciales. |
| No disponible en esta auditoría (2026-12-24) | App en marcha, emulador conectado, TV real, `wm density`, grabación de pantalla, estados de carga/error/offline, foco en la guía, controles del reproductor, búsqueda, overlay de canales, diálogos, RTL, textos largos ni 4K. |

**Calibración px ↔ dp (`INFERIDO`, alta confianza, pendiente de confirmar con `wm density`):** se asume **2 px = 1 dp (320 dpi)**. La hoja lateral mide exactamente 720×1016 px en 1920 y en 2340, con 32 px de margen; los layouts declaran 16 dp de margen, y las filas de 80 px coinciden con 40 dp y los títulos de 20–24 sp. Con ello: 1920×1080 = 960×540 dp; 2340×1080 = 1170×540 dp. Incertidumbre ±5 %; si la densidad real fuera otra, los dp cambian proporcionalmente.

**Límite de la evidencia:** las capturas son mayoritariamente de estados vacíos o con EPG sin datos; la guía solo aparece **atenuada** por una hoja lateral; no hay ninguna captura de foco dentro de la guía. La spec marca como `PROPUESTO` todo lo que la referencia no demuestra.

## 2. Índice de capturas

### 2.1 `screenshots/ui/` (8 ficheros)

| Fichero | Dispositivo / formato | Pantalla y estado | Qué aporta | Limitaciones |
|---|---|---|---|---|
| `01_5554_fresh_main_no_terms.png` | emulador 5554 · 2340×1080 | Principal vacía sin fuentes: icono, titular, subtítulo y dos botones (primario claro, secundario oscuro). | Estado vacío; jerarquía; foco/énfasis del primario; colores base sin velo. | Barra negra a la izquierda de 136 px (letterbox desigual). |
| `02_5554_about.png` | emulador 5554 · 2340×1080 | Hoja «Acerca de» sobre la principal atenuada. | Geometría de hoja, velo, tipografía, ausencia de tarjetas. | Contenido mínimo; conserva la barra negra. |
| `03_5556_fresh_main_no_terms.png` | emulador 5556 · 2340×1080 | Principal vacía a ancho completo. | Medición limpia de vacío y botones. | Solo estado vacío. |
| `04_5556_about.png` | emulador 5556 · 2340×1080 | Hoja «Acerca de» sobre vacío a ancho completo. | Confirma hoja anclada a la derecha. | — |
| `05_5556_playlist_settings_update_on_app_start.png` | emulador 5556 · 2340×1080 | Guía con EPG vacío + hoja de opciones de lista; preview en negro. | Composición de guía, rail/grupos, timeline, preview 16:9, hoja con tarjetas y cabecera de sección azul. | Guía bajo velo; sin foco; preview sin señal; panel de info tapado en parte; nombres reales. |
| `06_adt3_about.png` | ADT-3 · 1920×1080 | Guía con preview en reproducción + hoja «Acerca de»; toast inferior de long-Back. | Composición de guía a 960 dp; preview; hoja; toast. | EPG vacío; sin foco; panel de info tapado. |
| `07_adt3_playlist_settings.png` | ADT-3 · 1920×1080 | Guía + hoja de opciones de lista, **con una fila enfocada** (relleno claro, texto oscuro). | Única captura de foco real en fila; estilos de fila normal/foco/cabecera/toggle; recorte de guía a 584 dp por la hoja. | EPG vacío; panel de info tapado; sin foco en la guía; nombres reales. |
| `08_adt3_start_playback.png` | ADT-3 · 1920×1080 | Reproductor a pantalla completa con overlay de información al arrancar. | Composición y medidas del reproductor: logo, título, meta, píldoras, siguiente programa, reloj, barra superior. | Sin controles, timebar ni OSD de zapping; sin menús; contenido real. |

### 2.2 `screenshots/verify/` (15 ficheros; 3 hashes únicos, 1 imagen nueva)

Verificación del 2026-12-23 («quiet net»). No aporta estados nuevos: 13 ficheros repiten tomas de `ui/` y solo `c1/c2/c3_settings` (un único hash) es nuevo:

| Grupo (SHA-256 corto) | Ficheros | Equivale a | Nota |
|---|---|---|---|
| `87eeb928…` | `c1_01_main`, `c1_main`, `c1_main_final`, `c2_01_main`, `c2_main`, `c2_main_final`, `c3_01_main`, `c3_main`, `c3_main_final` | `ui/01…` | 9 ficheros de `verify/` idénticos byte a byte (10 con `ui/01…`); tres ciclos sin cambios. |
| `e8ac2e14…` | `c1_about`, `c2_about`, `c3_about` | `ui/02…` | 3 ficheros de `verify/` idénticos a `ui/02…` (4 con ella). |
| `55c8e7a0…` | `c1_settings`, `c2_settings`, `c3_settings` | — | **Hoja de Ajustes** sobre la principal vacía (inglés), 2340×1080, sin foco visible; índice de 10 secciones. Única captura de Ajustes. |

### 2.3 Estados que NO aparecen en el corpus

- **Carga:** ningún spinner, skeleton o `DelayedProgressBar` visible.
- **Vacío:** solo el vacío sin fuentes. No hay vacío de grupo, búsqueda, favoritos, historial ni EPG ausente (sí EPG con marcadores, que no es lo mismo).
- **Error/offline:** ninguno. En recursos existen overlay de error y de bloqueo/PIN del reproductor; no capturados.
- **Foco:** solo en el botón primario del vacío y en una fila de la hoja de opciones. No hay foco en grupos, filas de canal, celdas de programa, cabecera, rail, Ajustes, «Acerca de», toggles, botones secundarios ni diálogos.
- **Selección vs foco:** ninguna captura muestra ambos a la vez en la guía; la distinción se apoya en `07` (foco claro en hoja) y en la selección oscura de grupo/canal actual bajo velo.
- **Navegación:** sin overlay de canales sobre vídeo, menús contextuales, detalle de programa, búsqueda, teclado, diálogos, PIN ni «menu tiles».
- **Reproductor:** sin controles, timebar, OSD de zapping, selector de audio/subtítulos, PiP ni error.
- **Idioma/formato:** solo inglés y español; sin RTL, textos largos, escalado de fuente, 4K ni overscan.
- **Dispositivo:** solo emuladores; sin TV real ni mando físico. Movimiento: capturas estáticas; ningún timing medido en pantalla.
- **Datos:** 05–08 muestran canales, logos y contenido reales; **no se transcriben** ni se usan como fixtures.

## 3. Composición observada

### 3.1 Guía / pantalla principal (`05`, `06`, `07`; `res_25l19rg8.xml`)

Capas de fondo a frente:

1. **Fondo** `#101316` a pantalla completa (visible en el vacío; en la guía se ve como `(6,8,9)` a través del velo).
2. **Rail de iconos** a la izquierda: 7 iconos apilados, tinta ~15–16 dp, paso ~44 dp. El primero es búsqueda; el último, ajustes; entre ellos, accesos de sección. Sin etiquetas; en la captura ningún icono está claramente resaltado.
3. **Columna de grupos** (x≈64–284 dp; 220 dp): filas de 40 dp con etiqueta y **contador a la derecha**; la fila seleccionada lleva relleno oscuro redondeado de 220×~40 dp, radio 8 dp; incluye favoritos, recientes, todos los canales y los grupos de la fuente; scroll vertical.
4. **Cabecera de tiempo:** fecha y hora actuales a la izquierda en **acento azul claro** (~16 sp, tabular), alineadas con la columna de canal (x≈316 dp), con línea fina debajo; a la derecha, marcas de 30 min en gris secundario (~16 sp); **160 dp / 30 min → 320 dp / hora**. Línea de «ahora» vertical azul de 1–2 px con punto de ~5 dp en la cabecera, a altura completa por defecto.
5. **Preview** 16:9 de **320×180 dp** en (316, 12) dp, radio 12 dp: negro sin señal en `05`, reproduciendo en `06`/`07`.
6. **Panel de información** a la derecha del preview (x≈669 dp en adelante), sin fondo propio: título 20 sp (hasta 2 líneas), fila de horario 12 sp con barra de progreso de 3 dp y duraciones, iconos de 14 dp, siguiente programa 14 sp y descripción 12 sp (3 líneas) según layout; el panel queda tapado por la hoja en las capturas.
7. **Lista de canales** (x≈316–571 dp; ~255 dp): fila de **36 dp de alto y 40 dp de paso** (4 dp de hueco), radio 8 dp; fondo solo en el **canal actual** (relleno oscuro ≈`#25272A` + triángulo azul de reproducción a la derecha). Contenido: número (~14 sp, tabular), logo (~30 dp), nombre (~16 sp), indicadores a la derecha (favorito/estado, 16–20 dp, alpha 0,6; poco visibles sin datos).
8. **Parrilla de programas:** celdas de ~130 dp de ancho (primera ~130 dp), alto 36 dp, radio 8 dp, separación 2 dp; la celda del **programa actual** es más clara que el resto; texto ~16 sp. En `05` los bloques terminan en la línea de «ahora»; el EPG está vacío, así que la granularidad real no se puede deducir.
9. **Hoja lateral** (ver §3.3): **no recompone** la guía; la tapa. En 1920 el preview queda cortado a 584 dp; en 2340 se ve entero con el panel de info parcialmente visible.
10. **Toast inferior** en `06`/`07`: aviso de una línea, centrado abajo, fondo gris claro translúcido y texto oscuro (≈280×33 dp, radio ~8 dp); informa de que una pulsación larga de Atrás devuelve a la pantalla anterior.

### 3.2 Principal vacía / sin fuentes (`01`, `03`)

Composición vertical centrada: icono de añadir lista (tres barras + signo más) en blanco, tinta ~88×65 dp (el layout reserva un drawable de 112 dp); titular de 24 sp (`#F0F1F1`); subtítulo de 16 sp (`#9FA1A2`); dos botones en fila con 16 dp de separación: primario en **píldora clara** `#E0E2E4` (~100×40 dp, radio 20 dp, texto oscuro) y secundario `#25272A` (~80×40 dp, texto claro). Sin tarjeta ni borde; el bloque flota sobre `#101316`. El primario está en estado de foco/énfasis (foco inicial).

### 3.3 Hoja lateral común (Ajustes, «Acerca de», opciones de lista; `02`, `04`, `05`, `06`, `07`, `c1_settings`)

- **Contenedor:** 720×1016 px = **360×508 dp**, anclado a la derecha, márgenes 16 dp arriba/abajo/derecha, **radio 12 dp**, fondo `#1D2023`, sombra difusa de ~8–12 px, sin borde. Velo negro ≈60 % sobre toda la pantalla (el fondo pasa de `#101316` a `#060809`; el relleno seleccionado de `#25272A` a `#0F1011`).
- **Cabecera:** título 20 sp (`#F1F1F1`) a 24 dp del borde de la hoja; sin botón de cerrar visible (se sale con Back).
- **Listas:** tarjetas `#2B2E31` con 8 dp de inset lateral y 8 dp de padding interno; radio ≈8 dp; separación entre tarjetas de 8–48 dp según haya cabecera de sección.
- **Filas:** 40 dp de alto y paso; texto 16 sp a 24 dp del borde (16 dp dentro de la tarjeta); valor a la derecha en gris; toggles azules alineados a la derecha. Fila enfocada: 344×40 dp, relleno `#E1E3E5`, radio 8 dp, texto casi negro; sin borde, sombra ni cambio de tamaño.
- **Cabeceras de sección:** ~14 sp, color acento `#90CAF9`, fuera de las tarjetas, alineadas a 24 dp.
- **Ajustes (`c1_settings`):** una tarjeta con 10 filas (índice de secciones de la app).
- **«Acerca de» (`02`, `04`, `06`):** sin tarjeta; título y dos pares etiqueta/valor (16 sp); versión y etiqueta de producto de pago. Sin logos ni botones.
- **Opciones de lista (`05`, `07`):** título con el nombre de la lista; tarjeta con filas de opciones; cabecera azul de «opciones de actualización»; tarjeta con actualizar, intervalo (valor 24) y actualizar al abrir (toggle); tarjeta con acción destructiva; estado de la última actualización debajo. En `07` la fila enfocada mide 344×40 dp en y≈282–321,5 dp.
- **Toggles:** píldora azul (acento) con pomo claro a la derecha en activo; tamaño exacto no medido (~44×24 dp a ojo; `NO VERIFICADO`).

### 3.4 Reproductor a pantalla completa (`08`; `res_385f3m0V.xml`, `res_1vs1j3h3.xml`)

- **Vídeo a pantalla completa** sin letterbox visible, con degradado oscuro inferior que se intensifica desde ~76 % de la altura; no se puede separar del contenido oscuro del vídeo (alfa no medido).
- **Esquina superior izquierda:** etiqueta de grupo/canal 16 sp a (40,5, 16) dp. **Superior derecha:** fecha + reloj ~24 sp, a 44,5 dp del borde derecho.
- **Bloque inferior:** logo de canal 80×80 dp en (62, 443) dp; columna de texto desde x=181 dp con título 20 sp (`#EEEEEE`), fila de metadatos 12–14 sp con rango horario, barra de progreso de ~3 dp, duración, nombre de canal y tres píldoras de propiedades (27/40/52×14 dp, radio 7 dp, fondo `#999999`, texto `#383838`, ~12 sp, gap 8 dp); siguiente programa 14 sp en gris a y≈508,5 dp. Safe inferior ~17–21 dp.
- **Marca inferior derecha:** logo del canal translúcido con etiqueta de emisión; **no se puede afirmar si es overlay de la app o del propio stream**; no se usa como token.
- **No aparecen** barra de tiempo, play/pausa, ajustes ni buffering. El layout de recursos sí contiene overlay de error, bloqueo/PIN, timebar, controles y paneles; es decir, el reproductor completo existe, pero no está capturado.
- **Superficies de vídeo:** el texto claro se apoya en un degradado oscuro; los ratios de la propuesta se calculan sobre el peor caso (vídeo blanco puro) con capas `#060809` al 80/88/94 % (ver [contrast.md](contrast.md)).

### 3.5 Otras estructuras deducibles de los recursos (no capturadas)

- **Búsqueda:** barra propia arriba, grupos de resultados con cabeceras de 18 sp, rejillas horizontales (56/108/224 dp de alto) y una vertical; estados vacío/carga con `DelayedProgressBar`; variantes de panel lateral de 360 dp con campo de texto y botones circulares.
- **Panel contextual de 272 dp:** cabecera con iconos de 20 dp y varios include apilados (probable menú de opciones de canal/grupo); no capturado.
- **Franja horizontal de 220 dp:** rejilla horizontal + spinner (historial/recientes).
- **Parrilla de programas:** celda de programa y fila con número/logo/nombre + franja; hay una variante de fila de 41 dp con logo 47×31 dp y número 24 sp, y otra de 36 dp + 4; no se puede afirmar cuál está activa en la captura.
- **Panel de información grande:** título 32 sp, logo 60×40 dp, subtítulo 20 sp, reloj 20 sp, descripción 12 sp, píldoras 12 sp; probable cabecera de overlay/lista.
- **Overlay de canales:** se deduce de las preferencias y de los `ViewStub` del `PlayerLayout`; no hay captura.
- **Diálogos:** recursos de programación de grabación (fecha, hora, duración, repetición, nombre; guardar/eliminar) — fuera de Fase 1.
- **Controles del reproductor:** rejilla horizontal de 186/162 dp, textos 32 sp, botones circulares con etiqueta de hasta 160 dp; no capturado.
- **Ajustes:** pantallas de preferencias (`PreferenceScreen`/`PreferenceCategory`/`SwitchPreference`), no layouts a medida; su aspecto no está capturado salvo el índice de Ajustes sin foco.
- **Pantallas fuera de alcance:** hay recursos de Premium/cuenta/facturación, grabación, control parental y remapeo de mando; **no se replican** (ver §8.1 de la spec).

### 3.7 Mediciones agregadas de recursos (`OBSERVADO`; sonda local sobre los 119 XML)

Recuento de atributos en los 119 XML descifrados con la sonda local de lectura AXML (no se versiona; solo agregados). Es la base de los histogramas que cita la spec (§3.2, §3.3) y de la afirmación sobre `marquee`:

| Atributo / familia | Recuento |
|---|---|
| `textSize` | 16 sp ×61 · 12 sp ×37 · 14 sp ×35 · 24 sp ×13 · 18 sp ×12 · 13 sp ×9 · 20 sp ×8 · 32 sp ×2 · 28 sp ×2 · 11 sp ×1 (más 4 referencias a estilo sin literal) |
| `*dp` más frecuentes | 0 dp ×229 · 8 dp ×155 · 16 dp ×142 · 12 dp ×98 · 24 dp ×81 · 20 dp ×59 · 1 dp ×47 · 2 dp ×45 · 4 dp ×45 · 6 dp ×39 · 40 dp ×29 · 14 dp ×29 · 3 dp ×16 · 10 dp ×15 · 48 dp ×14 |
| `maxLines` | 1 ×48 · 2 ×5 · 3 ×3 · 4 ×2 |
| `ellipsize` | `END` (3) ×58 · `MARQUEE` (4) ×23 atributos, repartidos en **21 ficheros XML** (la cadena «marquee» aparece en 21 ficheros; 23 es el número de atributos, no de ficheros) |
| `paddingStart` | 16 dp ×19 · 12 dp ×9 · 8 dp ×7 · 24 dp ×4 · 20 dp ×4 (más 3 referencias) |
| `paddingTop` | 8 dp ×15 · 80 dp ×4 · 6 dp ×4 · 12 dp ×3 · 20 dp ×3 |
| `paddingBottom` | 16 dp ×12 · 8 dp ×9 · 24 dp ×5 · 9 dp ×3 · 2 dp ×3 |
| `layout_marginStart` | 12 dp ×51 · 16 dp ×30 · 8 dp ×26 · 24 dp ×14 · 2 dp ×8 · 6 dp ×6 |
| `layout_marginTop` | 8 dp ×34 · 1 dp ×26 · 24 dp ×16 · 4 dp ×16 · 16 dp ×14 · 6 dp ×12 |
| `layout_marginEnd` | 8 dp ×24 · 24 dp ×17 · 16 dp ×14 · 12 dp ×14 · 40 dp ×7 · 6 dp ×5 |
| Duraciones de animación en XML | Ninguna (`duration` no aparece en los 119 recursos); los timings de §8 salen de smali |

**Filas visibles en la referencia (`INFERIDO`):** con preview de 180 dp en y=12, cabecera temporal en y≈216–230 dp y filas de 40 dp de paso, en un lienzo de 960×540 dp caben **7 filas completas y una parcial** (≈232–540 dp). No es un dato medido directamente: se deriva de la geometría observada y de la calibración 2 px/dp.

## 4. Paleta observada

| Uso observado | Hex / RGB | Dónde se midió | Nivel |
|---|---|---|---|
| Fondo base | `#101316` (16,19,22) | Vacío `01`/`03`; guía sin velo por división | OBSERVADO (vacío) / INFERIDO (guía) |
| Panel de hoja | `#1D2023` (29,32,35) | `02`, `04`, `05`, `06`, `07`, `c1_settings` | OBSERVADO |
| Tarjeta dentro de hoja | `#2B2E31` (43,46,49) | Tarjetas de `05`/`07` | OBSERVADO |
| Fondo atenuado tras hoja | `#060809` | Toda la app bajo velo de 60 % | OBSERVADO (compuesto) |
| Selección / botón secundario | `#25272A` (37,39,42) | Botón secundario `01`/`03`; grupo/canal actual bajo velo (INFERIDO) | OBSERVADO / INFERIDO |
| Foco / botón primario | `#E1E3E5` (225,227,229); botón `#E0E2E4` | Fila enfocada `07`; botón primario `01`/`03` | OBSERVADO |
| Texto principal | `#F1F1F1`; titular `#F0F1F1`; reproductor `#EEEEEE` | Filas de hoja, vacío, reproductor | OBSERVADO |
| Texto secundario | `#9FA1A2`; marcas `#A0A0A2`; meta `#999999` | Subtítulo del vacío, marcas, reproductor | OBSERVADO |
| Texto muy atenuado | `#606060` | Textos de la guía bajo velo (`/0,4` → ≈`#F0F0F0`) y algunos textos secundarios de ajustes | OBSERVADO; **no cumple AA** (2.60:1 sobre `#1D2023`) |
| Acento | `#90CAF9` (144,202,249) | Cabecera de sección `05`; fecha/hora, línea de ahora, triángulo y toggle (inferidos) | OBSERVADO / INFERIDO |
| Insignias del reproductor | fondo `#999999`, texto `#383838` | Píldoras de propiedades `08` | OBSERVADO (ratio ~4,1:1, no AA para texto pequeño) |
| Toast | fondo claro translúcido, texto oscuro | `06`/`07` | OBSERVADO (aprox.) |
| Peligro / éxito / aviso / info | — | No observados en capturas ni literales accesibles | NO VERIFICADO |

**Contraste:** cálculo propio orientativo con WCAG 2.x: `#F1F1F1` sobre `#101316` ≈ 17:1; `#9FA1A2` sobre `#101316` ≈ 7,6:1; `#90CAF9` sobre `#101316` ≈ 10:1; texto oscuro sobre `#E1E3E5` ≈ 16:1; `#9FA1A2` sobre `#2B2E31` ≈ 5,8:1; `#606060` sobre `#1D2023` = 2,60:1 (falla). La propuesta propia no copia `#606060` ni el texto `#383838` sobre `#999999`: usa `text.secondary`/`text.tertiary` y texto oscuro sobre `action.primary.fill` (ver [contrast.md](contrast.md)).

## 5. Geometría observada

Medidas en px y su equivalente en dp con 2 px/dp (las coordenadas son del lienzo de la captura; en 1920 = 960×540 dp):

| Elemento | Medida observada | Equivalente | Fuente | Nivel |
|---|---|---|---|---|
| Hoja lateral | 720×1016 px; x=1588/1168…2307/1887; y=32…1047 | 360×508 dp; margen 16 dp arriba/abajo/derecha | `05`–`07`, `c1_settings` | OBSERVADO |
| Radio de hoja | ~24 px | 12 dp | `04`–`06` | INFERIDO (ajuste) |
| Inset lateral de tarjeta en hoja | 16 px | 8 dp | `05`, `07` | OBSERVADO |
| Ancho de tarjeta | 688 px | 344 dp | `05` | OBSERVADO |
| Radio de fila enfocada / grupo / canal | ~16 px | 8 dp | `05`, `07` | OBSERVADO (fila) / INFERIDO |
| Alto y paso de fila de hoja/grupo | 80 px | 40 dp | `05`, `07` | OBSERVADO |
| Texto en hoja: x | 1636 px | 24 dp del borde de hoja; 16 dp dentro de tarjeta | `05`, `c1_settings` | OBSERVADO |
| Título de hoja | banda y=83…119 | 20 sp; y≈42…56 dp | `02`, `04`, `c1_settings` | INFERIDO |
| Cabecera azul de sección | banda 22 px | ~14 sp | `05` | OBSERVADO |
| Vacío: icono | tinta 176×130 px; drawable 112 dp | 88×65 dp de tinta | `03`; layout | OBSERVADO / layout |
| Vacío: titular / subtítulo | bandas 44 / 28 px | 24 sp / 16 sp | `01`, `03` | OBSERVADO / layout |
| Vacío: botones | alto 80 px; primario ~200 px, secundario ~161 px; gap ~35 px | 40 dp; 100 / 80,5 dp; gap 17,5 dp (layout 16) | `01`, `03` | OBSERVADO |
| Rail de iconos | iconos x≈48…80 px; centros y paso 88 px | rail ~64 dp de ancho; paso 44 dp | `05` | OBSERVADO |
| Columna de grupos | x=128…567 px | 220 dp; x=64…283,5 dp | `05` | OBSERVADO |
| Columna de canal | x=632…1142 px | 255,5 dp; empieza en x=316 dp | `05`, `07` | OBSERVADO |
| Fila de canal | alto 72 px, paso 80 px, hueco 8 px | 36 dp de alto, paso 40 dp, hueco 4 dp | `05`, `07` | OBSERVADO |
| Logo de canal en fila | ~60×60 px | ~30×30 dp (variante de layout 47×31 dp) | `06` | OBSERVADO (aprox.) |
| Número / nombre de canal | bandas ~20 / 24 px | ~14 sp / ~16 sp | `06` | INFERIDO |
| Columna de programas | x=1159…1419 px (1.ª celda), 1423… (2.ª) | inicio 579,5 dp; celda 130 dp; hueco 2 dp | `05` | OBSERVADO |
| Cabecera de tiempo | fecha/hora en x=632; marcas x=1157 y 1477 px | 316 dp; 160 dp/30 min → 320 dp/h | `05` | OBSERVADO |
| Línea de «ahora» | x≈1416…1426 px; 1–2 px + punto ~5 dp | centro ≈710,5 dp | `05` | OBSERVADO |
| Preview | 640×360 px; x=632…1271; y=24…383; radio ~24 px | 320×180 dp (16:9) en (316, 12) dp; radio 12 dp | `05`–`07` | OBSERVADO |
| Panel de información | texto en x≈1338 px; título y=63…91; meta y=125…144 | x≈669 dp; título 20 sp; meta 12 sp | `05` | OBSERVADO |
| Panel de información (layout) | logo 80 dp; título 20 sp (2 líneas); meta 12 sp; desc. 12 sp (3 líneas); siguiente 14 sp; píldoras 12 sp | — | `res_1vs1j3h3.xml` | OBSERVADO (layout) |
| Reproductor: logo | 160×160 px en (124, 886) | 80×80 dp en (62, 443) | `08` | OBSERVADO |
| Reproductor: título | x=362 px; banda 32 px | x=181 dp; 20 sp | `08` | OBSERVADO / layout |
| Reproductor: meta / siguiente | y≈963…991 / 1017…1038 px | 12–14 sp / 14 sp; y≈481,5 / 508,5 dp | `08` | OBSERVADO / layout |
| Reproductor: píldoras | 54/80/103×28 px; gap 17 px | 27/40/52×14 dp; radio 7 dp; gap 8 dp | `08` | OBSERVADO |
| Reproductor: barra superior | grupo x=81…136; reloj x=1556…1831 | (40,5, 16) dp; reloj 24 sp a 44,5 dp del borde | `08` | OBSERVADO / INFERIDO |
| Toast inferior | ~558×66 px; y≈968…1034 px | ~279×33 dp; radio ~8 dp | `06`/`07` | OBSERVADO (aprox.) |

**Bordes y sombras:** no se observa borde de 1 dp en hojas, tarjetas ni filas; la separación es por superficies (`#101316`/`#1D2023`/`#2B2E31`) y velo. La hoja tiene sombra difusa de ~8–12 px y los layouts declaran `elevation` 8 dp para la rejilla de grupos y 1 dp para fondos de panel. No hay radios de 4 dp identificados; 8/12/20 dp (píldora) son los observados.

## 6. Tipografía observada

- **Familia:** los layouts referencian una fuente propia (`fontFamily` a recurso) y usan `fontFeatureSettings=tnum` en números/relojes. No hay ficheros de fuente en el material: **la familia y los pesos reales no se pueden verificar**. Visualmente es una grotesca neutra tipo Roboto; la spec propone Roboto (OFL-1.1) por ADR-0004, no como medición.
- **Tamaños (banda de tinta → sp, ±1–2 sp; recursos entre paréntesis):**

| Uso | Tamaño observado |
|---|---|
| Vacío: titular / subtítulo | 24 sp / 16 sp |
| Título de hoja («Acerca de»/Ajustes/lista) | 20 sp |
| Filas de hoja y grupos | 16 sp |
| Cabecera de sección en hoja | ~14 sp |
| «Acerca de»: etiqueta / valor | 16 sp / 16 sp |
| Guía: fecha/hora y marcas | 16 sp |
| Guía: número / nombre de canal | ~14 sp / ~16 sp |
| Programa en celda | ~16 sp; el actual, algo más claro, no más grande |
| Panel de info | título 20 sp (2 líneas), meta 12 sp, desc. 12 sp (3), siguiente 14 sp, píldoras 12 sp |
| Reproductor: título / meta / siguiente / reloj / grupo | 20 sp / 12–14 sp / 14 sp / ~24 sp / 16 sp |
| Píldoras | ~10–12 sp |
| Toast | ~16 sp (no medido fino) |

- **Pesos:** no medibles con fiabilidad; a ojo, titulares y nombres de canal algo más gruesos que Regular (Medium) y metadatos Regular; `INFERIDO`, baja confianza.
- **Interlineado:** los layouts usan `fallbackLineSpacing=false` en textos de info y `maxLines` 2/3; no hay `lineHeight` explícito accesible; **no verificado**. Estimación de partida: 1,2×.
- **Mayúsculas:** títulos con capitalización normal; las píldoras usan mayúsculas (resolución, FPS) con ~12 sp.
- **Cifras tabulares:** `tnum` en número de canal, fecha/hora, rangos y duraciones (accionable).
- **Escalado:** existen 4 opciones de tamaño de fuente y un ajuste en Apariencia; no se ha medido cuánto escala cada una ni cómo afecta a las filas.

## 7. Foco, selección y énfasis observados

| Estado | Aspecto observado | Fuente | Nivel |
|---|---|---|---|
| Foco en fila de hoja | Relleno `#E1E3E5`, texto casi negro, 344×40 dp, radio 8 dp, sin borde, sombra ni escala | `07` | OBSERVADO |
| Foco en botón primario | Píldora clara `#E0E2E4` 100×40 dp, texto oscuro | `01`/`03` | OBSERVADO |
| Botón secundario no enfocado | Relleno `#25272A`, texto `#F0F1F1` | `01`/`03` | OBSERVADO |
| Fila de hoja no enfocada | Sin fondo; texto `#F1F1F1`; valor gris a la derecha | `05`/`07`/`c1_settings` | OBSERVADO |
| Grupo seleccionado | Relleno oscuro ≈`#25272A` (inf.), radio 8 dp, texto claro; no usa el relleno claro de foco | `05`–`07` (bajo velo) | OBSERVADO / INFERIDO |
| Canal actual | Relleno oscuro ≈`#25272A` + triángulo azul acento; resto sin fondo | `05`–`07` | OBSERVADO (forma) / INFERIDO (color) |
| Programa actual | Celda más clara que el resto y texto más claro; sin borde | `05` | OBSERVADO / INFERIDO (color) |
| Línea de «ahora» | Azul acento, 1–2 px, punto arriba, altura completa por defecto | `05`–`07`; prefs | OBSERVADO |
| Foco en la guía (grupo/canal/programa/rail) | **No capturado**; no se sabe si usa el mismo relleno claro, anillo o escala | — | NO VERIFICADO |
| Anillo/borde de foco | No aparece en ninguna captura; el estilo nativo es relleno, no outline | `07`, `01`/`03` | OBSERVADO (en esos casos) |
| Escala de foco | No apreciable en estáticas; hay animaciones de escala 0,95→1 y alpha/translation para popups, no necesariamente para filas | smali | NO VERIFICADO |
| Color de foco configurable | La app permite color de fondo/acento/selección, selección blanca, transparencia, márgenes y 4 tamaños de fuente; los defaults no están en el XML | prefs | OBSERVADO (existencia) |

**Lectura para la propuesta:** la referencia separa *foco* (relleno claro + texto oscuro), *selección/actual* (relleno oscuro + indicador de acento) y *énfasis* (acento). La spec adopta esa separación y añade filo oscuro/anillo para vídeo y fondos claros, donde la referencia no ofrece evidencia.

## 8. Movimiento y timeouts (smali estático; sin grabación)

| Hecho | Valor | Fuente | Nivel |
|---|---|---|---|
| Duración base de animaciones de propiedad (foco/estado) | **150 ms**; variante **250 ms** cuando un flag booleano está activo (probable mostrar/enfocado) | utilidades de animación en smali | OBSERVADO en código / atribución INFERIDA |
| Fades genéricos de alpha | **450 ms** por defecto; **150 ms** con flag «rápido» | utilidades de animación | OBSERVADO en código |
| Reaparición de panel/popup | alpha 0→1 + escala **0,95→1,0**; alpha 250 ms al mostrar / 150 ms al ocultar | smali | OBSERVADO en código / atribución INFERIDA |
| Velo + escala de panel | `DimBackgroundView` alpha **150 ms** + escala del contenido (pivote/valor según 24 dp/16 dp) | smali | OBSERVADO en código |
| Animación de progreso | `ValueAnimator` **150 ms** | smali | OBSERVADO en código |
| Scrub de timebar | `ValueAnimator` de `150 ms × factor` | `CustomTimeBar.smali` | OBSERVADO en código |
| Timeouts del controlador | dos campos a **60 000 ms** y dos a **10 000 ms** (probable auto-ocultar controles/paneles; atribución inferida) | `CustomPlayerControlView.smali` | OBSERVADO en código / INFERIDO |
| Curvas de easing de foco | Fábricas de `PathInterpolator` que delegan en una lambda ofuscada; puntos de control no legibles | smali | NO VERIFICADO |
| Curvas explícitas | Solo en un drawable de progreso (no extrapolable a foco) | smali | OBSERVADO en código |
| Animaciones de lista/guía | Ajustes activables `isAnimatedTvGuidePreview`, `isAnimatedChannelsScrolling`, `isAnimatedChannelsListPreview` | prefs | OBSERVADO (existencia) / NO VERIFICADO (valores) |
| Movimiento reducido / escala del sistema | No se ha encontrado un ajuste explícito en los recursos inspeccionados | — | NO VERIFICADO |

**Lectura práctica:** la referencia apunta a un patrón «mostrar 250 ms, ocultar 150 ms», con foco animado en 150 ms y fades de 150/450 ms. Son datos estáticos del código, no mediciones en pantalla. La propuesta de la spec (foco inmediato + color ≤90 ms, paneles 180/140 ms, pantallas 220/180 ms, auto-ocultado 5 s/3 s) es propia, más conservadora en movimiento y pendiente de medir en TV (`NO VERIFICADO`). No se usan las curvas del drawable de progreso como easing de foco.

## 9. Comportamiento y estados deducibles de recursos

> Nombres funcionales propios; las claves técnicas solo se citan para trazabilidad. **No** se transcriben cadenas de UI.

- **Arranque sin listas:** principal vacía con dos acciones (añadir lista / ajustes); foco inicial en añadir. No hay evidencia de cómo se llega a términos.
- **Guía con lista:** rail de secciones + grupos + canales + timeline + preview + panel de info; la lista de canales y la parrilla comparten scroll vertical; el tiempo es horizontal; el panel se actualiza con el canal/programa; el preview puede reproducir o estar negro; hay ajustes de auto-reproducción y permanencia.
- **Opciones de lista:** hoja lateral con ajustes de la fuente, actualización (manual, intervalo por horas con valor 24, actualizar al abrir), borrado y estado de la última actualización.
- **Ajustes:** índice de 10 secciones; cada una abre su propia pantalla de preferencias; **no hay capturas** de ninguna sección abierta. La sección «Acerca de» extendida (actualizaciones, cuenta, facturación, términos) está en su mayoría fuera de alcance.
- **Reproductor:** overlay de información al iniciar (08); controles y timebar en recursos, no capturados; overlay de error y bloqueo/PIN en `PlayerLayout`; dos `ViewSwitcher` para paneles de info; `ViewStub` para panel de canales.

### 9.1 Opciones de la referencia relevantes para Fase 1

- **Guía/EPG:** preview activado por defecto, preview animado, auto-reproducción desactivada, permanecer en la guía; rango temporal, días de retención, descripciones; números/logos/nombres de canal, títulos a 1/2 líneas, resaltar programa actual, barra de progreso, línea de ahora a altura completa, scroll animado, atenuar pasados, panel de info (reloj, fecha, descripción, propiedades), historial/recientes, grupos y contadores, orden de grupos, prioridad de logos.
- **Apariencia:** idioma; 4 tamaños de fuente; color de fondo, acento y selección; selección blanca; transparencia de UI; **márgenes de pantalla** (`screenMarginsPerMille`).
- **Lista/overlay de canales:** auto-reproducción desactivada, permanencia, info/descripción junto al canal, retorno de foco al reproductor o a la guía; acciones por canal (renombrar, logo, EPG, desfase horario, prioridad de decodificadores, reproductor externo, favorito, bloquear, ocultar).
- **Reproductor:** prioridades HW/SW, auto frame rate, resolución, tunneled, audio (idioma automático, surround, passthrough), subtítulos (idioma automático, CC), búfer, timeshift (off por defecto), saltos, detener inactivo, reproductor externo.
- **Mando:** remapeo de OK/OK largo, Back/Back largo, Izq./Der., Arriba/Abajo, Page Up/Down, Menú/Menú largo, Play/Pausa, Stop, Rewind, Fast Forward, Record, Backspace, Info, Guía, Subtítulos, Audio, Último canal, Marcador, teclas de color, teclas 0–9 y añadir tecla; entrada de número de canal; usar RW/FF/Pausa en catch-up; Izq./Der./Arriba/Abajo para seek o zapping.
- **Otros:** búsqueda por voz, historial de búsqueda, favoritos primero en búsqueda; recordatorios; auto-arranque; acción de inicio; backup local/auto-backup; PiP al pulsar Home (off por defecto); confirmar salida con segundo Back (off por defecto); User-Agent; proxy UDP.
- **Fuera de Fase 1 o fuera de alcance:** grabación/DVR, parental/PIN, Premium/cuenta/facturación (excluido por producto), catch-up, timeshift, Stalker, Trakt/OpenSubtitles/Drive, móvil/tablet.

### 9.2 Pistas de botones, Back y overlays

- **Atrás:** `06`/`07` muestran un aviso de que mantener pulsado Atrás devuelve a la pantalla anterior. En hojas, Back cierra (estándar, no capturado). El ajuste de «volver rápido con Back» sugiere retorno al programa/guía anterior; `confirmExitBySecondBack` está desactivado por defecto → un Back no saldría inmediatamente de la app. Los defaults reales de cada botón **no están en el XML** (`NO VERIFICADO`).
- **OK / OK largo:** acciones configurables; el OK normal selecciona/reproduce; el largo abre acciones contextuales (inferido del flujo).
- **Menú / Menú largo:** remapeables; el menú del reproductor se llama «player menu»; el «menu tiles» de la guía sugiere un panel de mosaicos que se abre con Menú; no capturado.
- **Teclas numéricas:** la entrada de número de canal está activada por defecto en guía y en general (inferido del ajuste).
- **Colores:** remapeables; no se conoce su acción por defecto.
- **Long-press en canal:** acciones de favorito, bloquear, ocultar, opciones; el botón exacto que abre cada panel `NO VERIFICADO`.
- **Overlays deducibles:** hoja lateral de 360 dp con velo y foco claro; panel contextual de 272 dp; «menu tiles»; overlay de canales sobre vídeo; panel de info en guía y reproductor; toast inferior; overlay de error y PIN en el reproductor; búsqueda lateral de 360 dp. Los estados de carga/empty usan `DelayedProgressBar` y textos centrados de 16–24 sp (no capturados).
- **Memoria de foco:** no observable en capturas; los ajustes de permanencia y retorno indican que es configurable; no hay evidencia directa de restauración al cerrar hoja, cambiar de grupo o volver de detalle (`NO VERIFICADO`).

## 10. Huecos, preguntas abiertas y límites

**Datos que faltan y no se pueden obtener sin app/TV:**

1. Captura de la guía **sin velo** (confirmar `bg.base`, selección, celdas y texto atenuado).
2. **Foco real en la guía**: grupo, fila, celda, cabecera, rail y menú; saber si usa el mismo relleno claro que la hoja.
3. **Estados**: carga inicial, actualización, error de red, lista inválida/expirada, EPG vacío, sin canales, offline, error de reproducción, PIN y recuperación.
4. **Diálogos y overlays**: confirmación de borrado, opciones de canal, detalle, menú/menu tiles, búsqueda, overlay de canales, zapping/OSD, audio/subtítulos, controles del reproductor.
5. **Controles del reproductor**: aspecto, auto-ocultado real, timebar, iconos y estado de foco.
6. **Densidad y overscan reales**: `wm density`, márgenes por defecto y comportamiento en 4K con overscan.
7. **Defaults de apariencia**: colores de selección/acento/fondo, transparencia, márgenes y tamaño de fuente (en prefs, no en XML).
8. **Mapa de botones por defecto** y semántica exacta de Back en guía, hoja, detalle y reproductor.
9. **Movimiento real**: duración y easing medidos en pantalla; significado del flag 150/250 ms y de la escala 0,95.
10. **Tipografía real**: familia, pesos, interlineado, 2 líneas y textos largos; escalado de las 4 opciones.
11. **Idiomas**: solo inglés y español; sin RTL, textos largos ni traducciones incompletas.
12. **EPG real**: los programas están vacíos; no se puede medir truncado de títulos, descripción, progreso ni iconos de estado.
13. **«Acerca de»/Ajustes completos** y qué debe mostrar el «Acerca de» de TiviRust (versión, build, licencias, privacidad).
14. **TV real**: 1080p/4K, overscan, legibilidad a 2–3 m, mando físico y rendimiento.

**Preguntas al owner derivadas (la spec las resuelve como propuesta en §8.2):** patrón de foco invertido + selección oscura; calibración 2 px/dp y medidas; qué hacer con las opciones de Premium/cuenta/facturación (excluidas); contenido de «Acerca de»; mapa de botones/Back y easing propios; preview 16:9 en vivo o estático.

**Lo que este anexo no hace:** no fija tokens, geometría, copy ni decisiones de producto; no es una comparación en app real; no declara paridad; no sustituye la revisión del owner ni la revisión independiente.

## 11. Procedencia, clean-room y mapa de recursos

- **Solo se consultó** `local/reference/tivimate/` (capturas, recursos, manifiesto, `strings.tsv`, smali). No se accedió a directorios fuera de la referencia ni se leyeron informes internos o análisis de costes.
- **No se copió** ningún XML, layout, cadena, smali, icono, fuente ni captura como asset ni a `docs/`. Este anexo está redactado en palabras propias y cita rutas y valores medidos; los recortes temporales de medición no se versionan. Las capturas contienen canales reales: no se transcriben ni se usan como fixtures.
- **Datos sintéticos:** cualquier ejemplo de la spec usa nombres inventados y dominios `.invalid`/`.test`.

**Mapa rápido de recursos citados** (rutas relativas a `local/reference/tivimate/`; material de consulta, no versionado):

| Hecho | Ruta |
|---|---|
| Guía + estado vacío (icono, botones, tipografías) | `decompiled/resources/res_25l19rg8.xml` |
| Fila de canal / variante con logo 47×31 dp | `decompiled/resources/res_21dd42iQ.xml` |
| Celda de programa | `decompiled/resources/res_ik0hei7.xml` |
| Panel de información estándar (logo 80 dp, 20/12/14 sp) | `decompiled/resources/res_1vs1j3h3.xml` |
| Variante de panel grande (título 32 sp) | `decompiled/resources/res_2o4j8bfc.xml` |
| `PlayerLayout` (vídeo, error, PIN, info, botones) | `decompiled/resources/res_385f3m0V.xml` |
| Raíz de Ajustes | `decompiled/resources/res_2jov0pn_.xml` |
| Apariencia + guía (prefs) | `decompiled/resources/res_1cmbfnmF.xml` |
| EPG (prefs) | `decompiled/resources/res_20khbaoN.xml` |
| Reproducción (prefs) | `decompiled/resources/res_3ilc2hdN.xml` |
| Mando (remapeo) | `decompiled/resources/res_h475lc5.xml` |
| General / backup / PiP / doble Back | `decompiled/resources/res_29vdlcmk.xml` |
| «Acerca de» extendido | `decompiled/resources/res_2ctphj8n.xml` |
| Listas / grupos (prefs) | `decompiled/resources/res_19ku584s.xml`, `res_rmuq6E.xml` |
| Opciones por canal | `decompiled/resources/res_1lmkbbrg.xml` |
| Grabación / programación; parental | `res_2en4h40F.xml`, `res_24a6rinE.xml`, `res_3lnp48uS.xml`; `res_ujqmj9-.xml` |
| Búsqueda y paneles de 360 dp | `res_9cd387E.xml`, `res_2fsac02u.xml`, `res_3pcsjct8.xml` |
| Panel contextual de 272 dp | `res_3etttvo9.xml` |
| Timebar / controles | `res_2jeehujB.xml`, `res_dlu3suE.xml` |
| Utilidades de animación, duraciones, interpoladores | `decompiled/smali_orig/` (utilidades de animación) y `ar/tvplayer/tv/player/ui/CustomTimeBar.smali`, `CustomPlayerControlView.smali` |
| Capturas | `screenshots/ui/01…08*.png`, `screenshots/verify/c1_*`, `c2_*`, `c3_*` |
