# Checklist de QA visual y accesibilidad — Fase 1

**Anexo operativo de [docs/visual-spec.md](../visual-spec.md)** (§7 y §9) · **Estado:** propuesta de plan de verificación — **ningún ítem ejecutado sobre TiviRust** (`NO VERIFICADO`) · **Fecha:** 2026-12-24

> **Para qué sirve.** Convierte la spec en comprobaciones verificables con ID estable, método, resultado esperado y evidencia. Sirve para abrir issues, registrar resultados por release y decidir si una implementación cumple la spec. No sustituye la revisión del owner ni la revisión independiente del PR. **Hoy no hay app Android/APK propio ni UI, ni TV/emulador conectado**: esta checklist es el plan, no un resultado. Los ítems marcados **[gate F1]** son criterios de salida de Fase 1; los marcados **[prep]** son preparación que se verifica desde Fase 1; los marcados **[F4]** pertenecen a la matriz completa de 32 idiomas/RTL de Fase 4.

## 1. Criterio de aceptación: perceptual a distancia de sofá

- **Qué se evalúa:** parecido perceptual a 2–3 m y con mando —composición, jerarquía, densidad, foco, movimiento y acabado— frente a TiviMate, con identidad propia. **No** se persigue ni se exige «pixel diff cero»; un diff de píxeles, si se usa, es diagnóstico de regresión, nunca criterio de aceptación.
- **Cómo se compara:** sesión lado a lado con TiviMate (app en marcha o capturas) usando **los mismos datos sintéticos**, misma resolución/dispositivo si es posible, a 2–3 m y a distancia de uso normal. Se revisan las pantallas de §5 de la spec, los estados de §5.3 y los recorridos de §6.
- **Qué se registra:** cada diferencia se clasifica como **desviación intencionada** (marca, iconos Phosphor, Roboto/Noto, copy, alcance, RTL, plataforma, decisión del owner; ver §8.1 de la spec) o **defecto** (foco poco visible, texto ilegible, jerarquía rota, acción inalcanzable, estado confuso). Una diferencia no explicada no es «estética»: es un defecto a revisar.
- **Quién revisa:** autor + revisor independiente (no participó en la implementación); la aceptación final de la spec es del owner. Nadie aprueba su propio PR.
- **Evidencia mínima:** sin captura, medición o registro firmado no se considera verificado; «se ve bien» no es evidencia. Plantilla en §6.

## 2. Alcance de idiomas y RTL: Fase 1 vs Fase 4

| Bloque | Fase 1 **[gate F1]** | Fase 4 **[F4]** |
|---|---|---|
| Idiomas | Español e inglés completos; sin claves crudas ni textos mezclados. | 32 idiomas completos con revisión nativa y glosario. |
| Pseudo-localización | Expansión ~35–40 % en todas las pantallas; sin recortes ni solapes. | Se repite con las longitudes reales de cada idioma. |
| RTL | **Preparación**: espejado de layouts, orden visual, D-pad, iconos direccionales y bidi básico; RTL forzado navegable; cadenas árabes/hebreas de muestra con Noto. | Árabe y hebreo traducidos y revisados por nativos; bidi completo; TTS de TalkBack; teclados nativos. |
| Fuentes | Roboto para es/en; fallbacks Noto declarados. | Noto Sans por script para todos los idiomas; QA de glifos/alturas/diacríticos. |
| Anuncio público | No se anuncia «RTL» ni «32 idiomas»; solo es/en. | Se puede anunciar cobertura tras el sign-off nativo. |
| Fechas/números | Formato del locale es/en; zona horaria de la guía; cifras tabulares. | Numerales, fechas y formatos por locale; revisión nativa. |
| QA | Esta checklist en es/en + pseudo-RTL + sondas árabes/hebreas. | Matriz completa 32 idiomas × estados × 1080p/4K × TalkBack × texto grande. |

La hoja de ruta fija es/en en Fase 1 y 32 idiomas (incluido RTL) en Fase 4. Si el owner decide publicar RTL/32 idiomas ya en Fase 1, cambia el alcance (D-07 de la spec) y los ítems **[F4]** pasan a ser gate.

## 3. Matriz de dispositivos y configuraciones

| Eje | Mínimo exigible | Ampliación recomendada |
|---|---|---|
| Resolución | 1080p (emulador Android TV + TV real) y 4K en TV real. | 720p si hay dispositivo; 4K con 320 dpi y con 640 dpi si aparecen. |
| TV real | **Al menos 2 TV reales de gama distinta**, incluida una de gama media/baja (tipo Amlogic). Un emulador no sustituye a una TV. | Tercera TV con otro panel/modo de imagen; barra de sonido/mando distinto. |
| Android / ABI | Android TV 9–15; `arm64-v8a` y `armeabi-v7a`. | Android 9 con poca RAM; dispositivo con 2 GB o menos. |
| Entrada | Mando físico con D-pad, OK, OK largo, Menú, Back, Back largo, CH+/−; teclado USB/Bluetooth. | Mando sin Menú; teclado con Page Up/Down; ratón (secundario, no objetivo). |
| Overscan / márgenes | Overscan del TV activado y desactivado; recorte simulado del 5 % por lado; márgenes `Normal` (48/27 dp) y `Amplios` (64/36 dp). | Modos «solo escaneo», «16:9», «ajustar pantalla»; 3 % y 5 %. |
| Brillo / imagen | Brillo bajo, medio y alto; modo estándar y vívido. | Modo cine; luz ambiental alta/baja; contraste del sistema. |
| Texto | 1.0, 1.3, 1.5 y 2.0×. | Combinado con RTL y textos largos. |
| Animación | `animator_duration_scale` 0, 0.5 y 1.0; ajuste «Reducir movimiento» on/off. | Valores 1.5/2.0 (se acotan a 2×). |
| Accesibilidad | TalkBack con TTS es/en; D-pad + teclado. | Switch Access; teclado físico en todos los recorridos. |
| Red | Fixtures sintéticos locales/mocks: normal, lenta, offline, credenciales rechazadas, parser roto, XMLTV inválido. | Timeout, 403, stream caído, cambio de red durante reproducción. |
| Fixtures | Semilla de [wireframes.md](wireframes.md): `Canal Demo NN`, `Programa de ejemplo A…J`, `.invalid`, 3.000/50.000 para rendimiento. | Sondas de texto largo alemán/finés/ruso/árabe/hebreo; grupo vacío; EPG ausente. |

**Registro obligatorio por ejecución:** build/commit, fecha, dispositivo o emulador (modelo, SoC si se conoce, Android, ABI), salida y densidad (`wm size`/`wm density`), overscan/márgenes, brillo/modo de imagen, escala de texto, escala de animación, entrada, TalkBack on/off, locale, fixture y red.

## 4. Checklist verificable

### 4.1 Foco, D-pad y navegación (QA-FOC)

| ID | Criterio verificable | Método | Resultado esperado |
|---|---|---|---|
| QA-FOC-01 **[gate F1]** | Foco único, siempre visible y no dependiente solo del color, sobre fondo oscuro, panel claro y vídeo claro/oscuro. | Recorrer todas las pantallas y capas con mando en 1080p y 4K; capturar foco en guía, hojas, overlay, HUD, diálogo, campos y errores. | `focus.fill` + `text.inverse` o anillo blanco + filo `#060809`; contraste ≥3:1 (objetivo ≥5:1 en el borde); el foco no se pierde sobre vídeo blanco ni se confunde con selección. |
| QA-FOC-02 **[gate F1]** | Foco inicial correcto en cada pantalla y estado. | Navegar a cada pantalla/estado de §6.2 y registrar el elemento enfocado; incluir arranque, carga, vacío, error, offline, overlay, reproductor, búsqueda, fuentes, editor, ajustes, detalle, menú y diálogo. | Coincide con §6.2; en carga no hay foco visible hasta que hay contenido; un refresco en segundo plano no roba el foco. |
| QA-FOC-03 **[gate F1]** | Recorridos principales completos **solo con D-pad y OK**. | (a) Primer uso → Añadir fuente → guardar → Guía → reproducir → overlay → audio/subtítulos → volver a Guía; (b) Guía → Buscar → resultado → reproducir → volver; (c) Guía → detalle → Favorito → volver; (d) Guía → Fuentes → editar → guardar → volver; (e) Guía → Ajustes → Licencias → volver. | Todos los recorridos se completan sin teclado táctil ni ratón; el foco vuelve donde corresponde. |
| QA-FOC-04 **[gate F1]** | Recorrido direccional de la guía: T↔G↔R2↔R1, bordes, sin saltos ni wrap inesperado. | Con 3.000 canales/50.000 programas: recorrer Izq./Der./Arriba/Abajo en todas las zonas; bordes de cada zona; fila sin EPG; primera/última fila y primer/último programa. | Arriba/Abajo conservan la misma hora entre filas de programa; fila sin EPG lleva a su celda de canal; los bordes no escapan a zonas no adyacentes; el scroll mínimo mantiene visible el foco; 6 filas a 1.0×. |
| QA-FOC-05 **[gate F1]** | Rail: iconos, grupos y selección. | Recorrer R1 (Buscar, Guía, Fuentes, Ajustes) y R2 (Favoritos, Recientes, Todos los canales, grupos, grupo vacío); OK en grupo; OK en icono; Izq./Der. entre zonas. | OK en grupo aplica filtro, lleva timeline a «ahora» y foco al primer canal visible (o «Ver todos los canales» si está vacío); OK en icono ejecuta su acción; el grupo seleccionado usa `selection.fill` + indicador; no se pierde el foco. |
| QA-FOC-06 **[gate F1]** | Memoria de foco y scroll al volver. | Abrir/cerrar detalle, búsqueda, ajustes, licencias, menú, diálogo, overlay y reproductor desde posiciones profundas (scroll vertical y horizontal); volver por Back y por acción. | Foco en el disparador por ID; scroll restaurado; el canal actual actualizado tras el reproductor no altera el foco; búsqueda conserva consulta y foco. |
| QA-FOC-07 **[gate F1]** | Elemento recordado desaparecido → vecino más cercano / fallback. | Con datos modificados entre capas (refresco que borra/renombra/reordena el canal, programa o grupo; fuente eliminada; resultado desaparecido): volver y observar. | Mismo canal/programa si existe; si no, vecino más cercano (misma fila/índice); si la fila no existe, primer enfocable; si la pantalla queda vacía, acción del estado vacío/error; TalkBack anuncia el cambio. |
| QA-FOC-08 **[gate F1]** | Refresco de datos sin pérdida de foco. | Refrescar con foco en canal, programa, grupo o fuente; simular canal/programa añadido, eliminado, reordenado y renombrado; red lenta. | El foco no se mueve si el ID existe; si desaparece, aplica QA-FOC-07; no hay saltos de scroll ni pérdida de foco al vacío. |
| QA-FOC-09 **[gate F1]** | Foco atrapado en capas y restauración. | Abrir hoja de Ajustes/Detalle, menú contextual, diálogo, selector de audio/subtítulos, overlay de canales y HUD; intentar salir con D-pad/Tab; cerrar por OK, Back y acción. | El fondo no recibe foco ni TalkBack; el scrim no es enfocable; al cerrar, foco al disparador (o al HUD en «Canales» si el overlay se abrió desde allí). |
| QA-FOC-10 **[gate F1]** | Back por niveles, raíz y long-Back. | Ejecutar la tabla de §6.5: HUD, overlay, menú, diálogo, selector, hojas, búsqueda, editor con/sin cambios, licencias, rail, rejilla, primer arranque, fuentes. Probar long-Back en cada nivel y Home. | Back cierra solo la capa superior; nunca sale antes de tiempo; en la raíz de la guía sale; en el rail vuelve a la rejilla; long-Back = Back (no encadena dos cierres); no hay doble Back; Home lo gestiona el sistema. |
| QA-FOC-11 **[gate F1]** | Menú / long-press OK: acciones contextuales y feedback. | Probar Menú y long-press OK (~500 ms) en canal/programa de guía, overlay, fuente y resultado; mando sin tecla Menú; soltar antes de tiempo; Back; ejecutar cada acción. | Ambos abren C-01; umbral ~500 ms con feedback a ~200 ms; soltar antes cancela; acciones de canal: Ver ahora, Ver detalle, Añadir/Quitar favorito; acciones de fuente: Actualizar ahora, Editar, Eliminar (con confirmación); nunca hay acción destructiva directa; el estado Favorito se refleja en fila y TalkBack. |
| QA-FOC-12 **[gate F1]** | Reproductor: HUD, zapping, canal anterior y CH+/−. | Desde guía (OK), overlay (OK), detalle («Ver canal») y búsqueda; con HUD oculto y visible; D-pad Arriba/Abajo; CH+/−; botón «Anterior»; borde de lista; canal caído. | OK/Menú muestran HUD con foco inicial en «Canales»; Arriba/Abajo solo hacen zapping con HUD oculto; CH+/− siempre; «Anterior» solo si existe; OSD 3 s; HUD se oculta a los 5 s sin pulsaciones; zapping rápido no encola animaciones; Back oculta HUD y luego vuelve. |
| QA-FOC-13 **[gate F1]** | Overlay de canales: foco, filtro y búsqueda apilada. | Abrir desde HUD y desde Menú; mover con Arriba/Abajo; OK en canal; Back; abrir chips de grupo; abrir Buscar desde overlay y volver; reabrir. | Foco inicial en canal actual (o primero); OK sintoniza y cierra; al cerrar vuelve a «Canales» o al vídeo según origen; Back cierra; búsqueda conserva consulta; reabrir enfoca el canal actual. |
| QA-FOC-14 **[gate F1]** | Foco en carga, error, offline y refresco. | Arranque con red lenta, sin red, parser roto, EPG ausente, fuente caída; navegar mientras carga; pulsar Reintentar; volver de error. | Skeleton no enfoca; error sin datos enfoca «Reintentar»; error con caché no roba foco; el rail sigue navegable; al recuperar, foco donde estaba o inicial de la pantalla. |
| QA-FOC-15 **[gate F1]** | Teclado y puntero como entrada secundaria. | Repetir QA-FOC-03 con teclado físico (Tab/Shift+Tab, Enter, Esc, flechas, Inicio/Fin); si hay ratón: clic, rueda, hover. | Teclado equivale a D-pad/OK/Back en el mismo orden; hover no enfoca ni abre menús; clic = OK; no se rompe el foco. |
| QA-FOC-16 **[gate F1]** | Foco no recortado en bordes, overscan, 4K y 200 %. | Con márgenes Normal/Amplios, overscan/recorte 5 %, 4K, texto 200 % y en los cuatro bordes de pantalla. | El foco completo (relleno/anillo/filo) es visible; nunca queda bajo overscan ni fuera del área segura. |

### 4.2 Percepción visual, layout y movimiento (QA-VIS)

| ID | Criterio verificable | Método | Resultado esperado |
|---|---|---|---|
| QA-VIS-01 **[gate F1]** | Parecido perceptual a TiviMate a distancia de sofá. | Sesión lado a lado con los mismos datos sintéticos, 1080p en TV real a 2–3 m; revisar guía, overlay, reproductor, detalle, búsqueda, fuentes, editor, ajustes, estados. | La composición, jerarquía, densidad, foco y acabado se perciben equivalentes con identidad propia; cada diferencia está en §8.1 o es defecto registrado; no se usa pixel diff como criterio. |
| QA-VIS-02 **[gate F1]** | 1080p y 4K. | Capturas del mismo fixture y estado a 1920×1080 y 3840×2160; revisar escalado, filas visibles, tamaños, nitidez de texto/iconos, logos y preview. | Misma geometría relativa y jerarquía; sin estiramientos ni recortes; iconos vectoriales y fuentes nítidos; mapas de bits a resolución adecuada; sin duplicar dp en 4K. |
| QA-VIS-03 **[gate F1]** | Safe area y overscan. | Márgenes Normal (48/27 dp) y Amplios (64/36 dp); overscan del TV on/off y recorte simulado del 5 %; revisar todas las pantallas y el foco en extremos. | Ningún texto, hora, insignia, acción, foco o botón queda cortado; fondos/vídeo pueden sangrar; con Amplios se ven 5 filas y el timeline se adapta; nada se solapa. |
| QA-VIS-04 **[gate F1]** | Geometría de §4 respetada. | Medir en capturas 1080p: rail 236 dp, canal 224 dp, timeline 404 dp, hora 240 dp, preview 256×144 dp, info 360 dp, fila 48 dp (44+4), 6 filas, hoja 360×486 dp, overlay 360×486, menú 272 dp, HUD 48 dp. | Coincide o la desviación está aprobada y registrada; sin solapes ni recortes; la guía no se recompone al abrir hojas. |
| QA-VIS-05 **[gate F1]** | Contraste real en pantalla (no solo calculado). | Medir con sonda/herramienta en TV: texto principal/secundario/terciario/deshabilitado sobre superficies; acento, semánticos, bordes de control; foco y anillo sobre fondos y vídeo claro/oscuro; texto sobre placa/scrim; estados. | Se cumplen AA: texto normal ≥4.5:1; texto grande y componentes/indicadores/foco ≥3:1; el foco sobre vídeo claro se ve (anillo+filo); textos sobre vídeo solo sobre placa ≥88 %. |
| QA-VIS-06 **[gate F1]** | Legibilidad a 2–3 m y jerarquía tipográfica. | Leer en TV 1080p/4K desde 2–3 m: canal, programa, horas, descripción, insignias, botones, avisos y ayuda; comparar con TiviMate; probar brillo bajo/medio/alto. | `title`/`heading`/`body`/`caption` se leen sin esfuerzo; `micro` solo en insignias/contadores; la jerarquía guía la mirada; sin texto esencial por debajo de 16 sp; si no se cumple, se ajusta la escala con el owner. |
| QA-VIS-07 **[gate F1]** | Estados distinguibles sin depender solo del color. | Capturas de foco+actual, foco+favorito, grupo activo, selección, error, aviso, éxito, offline, actualizando; revisar en escala de grises y con TalkBack. | Cada estado tiene forma/icono/texto/posición además de color; foco ≠ selección ≠ énfasis; el canal actual se reconoce con y sin foco. |
| QA-VIS-08 **[gate F1]** | Movimiento y sensación de respuesta. | Medir/percibir con mando: foco (≤120 ms percibidos), paneles 180/140 ms, pantallas 220/180 ms, diálogos 180/140 ms, HUD 150/200 ms, auto-ocultado 5 s, OSD 3 s, toast 4/6 s; zapping rápido; abrir/cerrar repetido. | El foco responde antes que el ojo; sin rebotes, muelles, zoom, marquee ni animaciones que bloqueen; las animaciones se cancelan/acortan con nueva entrada; los tiempos se ajustan si la TV real lo exige. |
| QA-VIS-09 **[gate F1]** | Skeletons, spinners y toasts. | Carga lenta, rápida y fallida; refresco en segundo plano; toast corto/largo/con acción; cambio de estado. | Skeleton aparece tras ~300 ms, respeta la geometría y no enfoca; spinner visible, con texto; toast no tapa el foco ni acciones, dura 4–6 s, se anuncia; sin parpadeos ni saltos de layout. |
| QA-VIS-10 **[gate F1]** | Clean-room visual y de copy. | Revisar build, assets, fuentes, capturas y textos: sin recursos/iconos/fuentes/layouts/logo/textos de TiviMate; sin capturas de TiviMate en `docs/`; licencias y atribución al día; datos sintéticos. | Todo asset es propio o Phosphor/Roboto/Noto (o Material Symbols si se adoptara); copy propio; sin marca ajena; capturas de TiviMate solo locales/PR; sin informes internos. |
| QA-VIS-11 **[gate F1]** | Coherencia de tokens. | Auditar pantallas contra §3: ningún hex, tamaño, radio, espaciado o duración fuera de tokens sin excepción documentada; componentes reutilizados; sin sombras pesadas. | Tokens únicos y coherentes; excepciones de §4.5 documentadas; el mismo patrón se ve igual en todas las pantallas. |

### 4.3 Estados y flujos funcionales (QA-STA)

| ID | Criterio verificable | Método | Resultado esperado |
|---|---|---|---|
| QA-STA-01 **[gate F1]** | Primer arranque sin fuentes (P-02). | Instalación limpia; abrir app; volver del editor sin guardar; abrir y cerrar Ajustes; reiniciar. | Se muestra P-02 (nunca una guía vacía ni un error); foco en «Añadir fuente»; «Abrir ajustes» funciona; sin parpadeo de la guía; Back en raíz sale. |
| QA-STA-02 **[gate F1]** | Arranque con fuentes y caché. | Cerrar y abrir con fuente grande; red normal, lenta y cortada; observar orden de pintado y foco. | Skeleton → datos guardados → actualización en segundo plano; nunca se vacía la guía por un fallo; foco inicial correcto; sin esperar a la red para pintar caché. |
| QA-STA-03 **[gate F1]** | Alta de fuente M3U. | P-02 → Añadir fuente → M3U → nombre/URL/EPG `.invalid` → Guardar y actualizar; observar editor, Fuentes y Guía. | Validación correcta; vuelve a Fuentes con foco en la fila guardada; toast «Fuente guardada. Actualizando…»; la fila pasa a «Actualizando…» y luego «Al día»; la guía muestra canales sintéticos. |
| QA-STA-04 **[gate F1]** | Alta de fuente Xtream y credenciales. | Editor Xtream: servidor, usuario, contraseña, EPG; probar campos vacíos, URL inválida, credenciales rechazadas (mock); guardar. | Campos obligatorios validados; contraseña enmascarada; error de credenciales sin URL ni contraseña; no se pierde lo escrito; al corregir y guardar, éxito. |
| QA-STA-05 **[gate F1]** | Validación y descarte en el editor. | Nombre vacío, URL sin esquema, EPG inválida, cambiar de tipo; Back con cambios y sin cambios; «Seguir editando»/«Descartar»; IME abierto. | Primer error enfocado y anunciado; errores inline con icono+texto; Back con cambios abre W9 (foco en «Seguir editando»); «Descartar» vuelve a Fuentes; sin cambios vuelve directo; el IME no tapa el campo enfocado. |
| QA-STA-06 **[gate F1]** | Fuentes: estados, refresco y borrado. | Con fuentes al día, actualizando, nunca actualizada, con error y offline; Menú → Actualizar ahora / Editar / Eliminar; confirmar y cancelar; borrar con éxito y simular fallo. | Cada estado se ve con icono+texto; banner de error con «Reintentar» y foco correcto; eliminar pide confirmación con opción segura; al borrar, foco en fila vecina o «Añadir fuente»; si falla, la fuente permanece y el error se muestra. |
| QA-STA-07 **[gate F1]** | Guía sin EPG. | Fuente M3U sin XMLTV o XMLTV vacío; abrir guía, mover foco, abrir panel/detalle, reproducir. | Filas de canales presentes; celdas «Sin guía»; panel «Sin información de programa»; sin iconos de error; OK reproduce; detalle explica que no hay información. |
| QA-STA-08 **[gate F1]** | Estados vacíos de guía y búsqueda. | Grupo vacío, Favoritos/Recientes vacíos, búsqueda sin resultados; añadir un favorito o un canal y volver. | Mensajes accionables («Este grupo no tiene canales» + «Ver todos los canales»; «No hay resultados para “…”» + «Borrar búsqueda»); foco en la acción; al aparecer datos, estado normal y foco coherente. |
| QA-STA-09 **[gate F1]** | Error sin datos y offline sin caché. | Primera carga con parser roto, fuente caída o sin red; pulsar Reintentar; Ir a Fuentes; recuperar red y reintentar. | W11-A con icono semántico, título, mensaje accionable (sin URL ni traza); foco en «Reintentar»; «Ir a Fuentes» funciona; al recuperar, la guía carga con foco inicial. |
| QA-STA-10 **[gate F1]** | Error de refresco con datos guardados. | Con guía visible, cortar red o simular fallo y lanzar «Actualizar ahora»; navegar durante y después; mirar rail, toast y Fuentes. | La guía no se vacía ni cambia el foco; estado en el rail («No se pudo actualizar» / «Sin conexión») + toast; el detalle está en Fuentes y se puede reintentar; no se muestra URL completa. |
| QA-STA-11 **[gate F1]** | Reproductor: HUD, OSD, audio/subtítulos, detalle y guía. | Sintonizar desde guía/overlay/detalle/búsqueda; OK/Menú; esperar auto-ocultado; cambiar pista de audio/subtítulos; abrir detalle; «Ir a la guía»; volver. | HUD aparece/oculta con foco en «Canales»; OSD 3 s; selectores con pista activa y «Desactivados»; cambio aplicado y anunciado; detalle se abre sobre el vídeo; «Ir a la guía» conserva foco; sin controles muertos. |
| QA-STA-12 **[gate F1]** | Errores del reproductor. | Simular stream caído, sin red, timeout, formato no soportado y pista no disponible; desde guía y overlay; Reintentar, Siguiente canal, Volver a la guía, Back. | W11-D con mensaje saneado; foco en «Reintentar»; «Siguiente canal» sintoniza el siguiente; «Volver a la guía» y Back regresan; sin stack traces, URL ni tokens; estado de pista no disponible con «Cerrar». |
| QA-STA-13 **[gate F1]** | Búsqueda: flujo completo. | Abrir desde rail y desde overlay; sin consulta; teclear; sin resultados; borrar con X; abrir canal y programa; volver; reabrir; revisar historial local. | Campo enfocado al abrir; IME del sistema; resultados agrupados Canales/Programas; OK en canal reproduce; OK en programa abre detalle; Back cierra IME y luego vuelve al origen; consulta y foco se conservan al volver; historial local (máx. 10) sin datos sensibles. |
| QA-STA-14 **[gate F1]** | Detalle de programa. | Desde Menú en guía, OK en programa de búsqueda y botón «Detalle» del HUD; «Ver canal»/«Volver al vídeo»; Favorito; descripción larga; Back. | Hoja con canal, título, horario, progreso y descripción con scroll; «Ver canal» reproduce; «Volver al vídeo» cierra; Favorito actualiza estado y fila; Back devuelve al disparador correcto. |
| QA-STA-15 **[gate F1]** | Ajustes: cambios y persistencia. | Cambiar Márgenes (Normal/Amplios), Reducir movimiento, Formato de hora (24/12 h), Mostrar canales sin guía, Preview; ver efecto inmediato; reiniciar; abrir Licencias y volver. | Cada cambio se aplica al instante, se anuncia y persiste; Márgenes recompone la guía (6→5 filas); formato de hora afecta cabecera/celdas/detalle/HUD; canales sin guía se muestran/ocultan; «Licencias» abre P-10 y vuelve con foco restaurado. |
| QA-STA-16 **[gate F1]** | Licencias y Acerca de. | Abrir P-10, recorrer todo el texto con D-pad/TalkBack, comprobar versión, GPL, OFL/MIT y nota de privacidad. | Texto completo, legible, con scroll; sin enlaces rotos ni dependencias sin atribuir; Back vuelve a Ajustes; la versión coincide con la build. |
| QA-STA-17 **[gate F1]** | Toasts y avisos. | Disparar guardado, actualización completada/fallida, cambio de ajuste, favorito; observar foco, duración, solapamiento y TalkBack. | No roban foco ni tapan el elemento enfocado; duran 4 s (6 s con acción/texto largo); se anuncian una vez; no se apilan sin control; el estado persiste en la UI. |
| QA-STA-18 **[gate F1]** | Carga y refresco a escala. | Importar/refrescar 3.000 canales y 50.000 programas; navegar, cambiar de grupo, abrir overlay y buscar mientras se actualiza; salir y volver. | La UI y el foco siguen fluidos; progreso/estado visible; no se bloquea ni se pierde foco; al terminar, datos actualizados y foco por ID; cancelar/salir no corrompe datos. |

### 4.4 Textos largos, escalado y formato (QA-TXT)

| ID | Criterio verificable | Método | Resultado esperado |
|---|---|---|---|
| QA-TXT-01 **[gate F1]** | Nombres de canal largos. | Sondas sintéticas es/en/de/fi/ru de 30–60 caracteres en guía, overlay, panel, HUD, detalle, búsqueda y TalkBack. | Elipsis en 1–2 líneas según componente; nombre completo en panel/detalle/TalkBack; no se solapa con número, logo, icono `Play` ni recuento; el foco no cambia el layout. |
| QA-TXT-02 **[gate F1]** | Títulos de programa largos y cortos. | Títulos de 60+ caracteres en celdas de 5/15/30/60/120 min, panel, detalle, overlay, búsqueda y HUD. | Celda: 1 línea + elipsis (el título completo va en panel/detalle/TalkBack); panel: 2 líneas; detalle: completo con scroll; horas y rangos nunca se elipsan; sin desbordes ni solapes. |
| QA-TXT-03 **[gate F1]** | Grupos, fuentes, ajustes, errores y acciones largos. | Nombres de grupo/fuente/ajuste y mensajes de error largos; botones del HUD y diálogos. | Grupos a 2 líneas con contador visible; etiquetas/valores envuelven; las acciones **nunca** se elipsan (crecen o pasan a 2 líneas/columna); mensajes completos. |
| QA-TXT-04 **[gate F1]** | Escalado de texto 1.0, 1.3, 1.5 y 2.0×. | Ajuste de fuente del sistema en todas las pantallas/estados, 1080p y 4K, es/en + textos largos; comprobar scroll, foco y acciones. | Sin recortes, solapes ni acciones inalcanzables; filas crecen y bajan las filas visibles; panel/hojas/editor hacen scroll; diálogo apila botones; HUD se reorganiza sin elidir acciones; el foco sigue visible y completo. |
| QA-TXT-05 **[gate F1]** | Combinación 200 % + RTL + overscan. | Repetir QA-TXT-04 en pseudo-RTL con márgenes Amplios y recorte del 5 %. | Sin recortes nuevos; el foco y las acciones siguen dentro del área segura; no se rompe el espejo. |
| QA-TXT-06 **[gate F1]** | Fechas, horas, números y zona horaria. | Cambiar zona horaria y formato 12/24 h; revisar cabecera, celdas, panel, detalle, búsqueda y HUD; cambio de hora/DST; canales con números de 1–5 dígitos. | Horas y fechas coherentes con la zona y el formato; cifras tabulares sin saltos; números de canal completos sin elipsis; sin desfases entre guía, panel y reproductor. |

### 4.5 Idiomas, pseudo-localización y RTL (QA-I18N)

| ID | Criterio verificable | Método | Resultado esperado |
|---|---|---|---|
| QA-I18N-01 **[gate F1]** | Español e inglés completos. | Cambiar idioma en Ajustes; recorrer todas las pantallas/estados; revisar claves, plurales, fechas y literales hardcodeados. | 100 % de cadenas visibles traducidas; sin claves crudas, textos de otro idioma ni cadenas concatenadas; plurales y formatos correctos. |
| QA-I18N-02 **[gate F1]** | Pseudo-localización (~35–40 % de expansión). | Build de depuración con locale pseudo; recorrer todas las pantallas/estados. | Sin recortes, solapes ni saltos de layout; los textos largos se eliden o envuelven según las reglas; las acciones no se truncan; no aparecen claves. |
| QA-I18N-03 **[gate F1]** | RTL forzado: geometría, foco e iconos. | Forzar RTL (`ar-XB` o ajuste de desarrollador); comparar W1 vs W12; recorrer todas las pantallas; revisar D-pad, orden de TalkBack, iconos direccionales y de objeto, barras y scroll. | Rail/grupos a la derecha; timeline avanza hacia la izquierda; hojas a la izquierda; overlay a la derecha; orden de botones invertido; solo se espejan direccionales; el orden físico del D-pad es coherente con la pantalla; TalkBack lee `start`→`end`. |
| QA-I18N-04 **[gate F1]** | RTL: bidi y cadenas de muestra árabe/hebreas. | Sondas `Canal Demo 01 · HD · 20:30–21:30`, nombre latino dentro de texto árabe y nombre árabe dentro de UI latina; Noto Sans Arabic/Hebrew; TTS mínimo. | Horas, números, siglas y nombres se muestran en el orden correcto; sin «tofu»; shaping y alineación correctos; truncado y alturas de línea sin cortes de diacríticos. |
| QA-I18N-05 **[F4]** | 32 idiomas completos. | Matriz completa: 32 idiomas × pantallas/estados × 1080p/4K × TalkBack × texto grande; revisión nativa; fuentes Noto por script; numerales/fechas/teclados. | Cobertura completa y sign-off nativo; sin recortes ni textos sin traducir; fuentes con glifos y métricas correctas; TTS de TalkBack en árabe/hebreo. |

### 4.6 Accesibilidad (QA-A11Y)

| ID | Criterio verificable | Método | Resultado esperado |
|---|---|---|---|
| QA-A11Y-01 **[gate F1]** | TalkBack: roles, nombres y estados. | Activar TalkBack; recorrer todas las pantallas con D-pad; escuchar cada elemento; revisar agrupación de filas de canal/programa y agrupación de iconos decorativos. | Cada elemento enfocable tiene rol, etiqueta y estado; fila de canal se lee como una unidad («Canal 1, Canal Demo 01, Programa de ejemplo A, 20:30–21:30, en emisión, favorito»); sin doble lectura; iconos decorativos ocultos. |
| QA-A11Y-02 **[gate F1]** | TalkBack: orden, anuncios y cambios. | Mover foco; abrir/cambiar grupo; sintonizar y hacer zapping rápido; lanzar refresco; provocar errores/toasts; cambiar de programa; activar Favorito. | Orden lógico y visual coincidente; anuncios una sola vez; zapping anuncia solo el canal estable; errores assertive con acción; actualización/toast polite; cambios de estado en el nodo; sin ruido por minuto. |
| QA-A11Y-03 **[gate F1]** | TalkBack: modales, hojas, selectores, overlay, IME. | Abrir cada capa; intentar salir con TalkBack; cerrar por OK/Back; abrir/cerrar teclado; abrir diálogo desde menú. | Semántica modal; foco de accesibilidad atrapado y restaurado; el fondo no es navegable; el teclado es operable; al cerrar, foco al disparador. |
| QA-A11Y-04 **[gate F1]** | Credenciales y URLs con TalkBack. | Navegar el editor (contraseña, URL, EPG), listas de fuentes, errores, toasts y capturas; pulsar «Mostrar»/«Ocultar»; revisar Logcat. | Se anuncia «Campo de contraseña, oculto» sin leer el valor; «Mostrar» anuncia su estado y se desactiva al salir del campo; nunca se lee URL completa con credenciales salvo edición activa; logs sin secretos. |
| QA-A11Y-05 **[gate F1]** | Recorridos completos con TalkBack + D-pad/teclado. | Repetir QA-FOC-03 con TalkBack activo y teclado físico; recorrer también el rail, ajustes y licencias. | Todos los recorridos se completan; no hay controles inalcanzables ni dependencia de doble toque/hover; el foco visible coincide con el de accesibilidad. |
| QA-A11Y-06 **[gate F1]** | Contraste y no dependencia del color. | Medición en TV (§QA-VIS-05) + revisión en escala de grises + TalkBack sobre estados. | AA en texto/componentes/foco; todos los estados tienen señal no cromática; el foco se distingue del canal actual y de la selección. |
| QA-A11Y-07 **[gate F1]** | Escalado 200 % con TalkBack. | Repetir QA-TXT-04 con TalkBack activo. | Sin clipping ni pérdida de información; acciones primarias alcanzables; el foco no queda fuera de pantalla; el orden de lectura sigue siendo correcto. |
| QA-A11Y-08 **[gate F1]** | Movimiento reducido. | `animator_duration_scale` 0, 0.5 y 1.0; ajuste «Reducir movimiento» on/off; con y sin TalkBack; recorrer paneles, diálogos, HUD, skeleton, spinners, toasts y cambios de pantalla. | Con 0: corte directo, sin shimmer/spinner animado/deslizamiento; con in-app on: modo reducido aunque el sistema esté a 1.0; el foco se mueve inmediato; con TalkBack no se auto-ocultan controles en uso. |
| QA-A11Y-09 **[gate F1]** | Selector de audio y subtítulos accesible. | Abrir selector con pistas y sin pistas; mover foco; seleccionar; cerrar; revisar subtítulos sobre vídeo claro/oscuro con el render del sistema. | Etiquetas de pista, estado de selección anunciado, «Desactivados» para subtítulos; sin pistas → «No hay pistas disponibles» + «Cerrar»; los subtítulos no quedan tapados por el HUD y son legibles con el estilo del sistema. |
| QA-A11Y-10 **[gate F1]** | Mando físico y teclas. | Probar D-pad, OK, OK largo, Menú, Back, Back largo, CH+/−, Play/Pausa, Stop, Home, teclas numéricas y de color; key repeat en listas y timeline; mando sin Menú. | Todo el mapa de §6 responde; teclas no asignadas no hacen nada; key repeat fluido sin adelantar/atrasar el foco; Home no se intercepta; long-press con feedback; sin doble Back. |
| QA-A11Y-11 **[gate F1]** | Switch Access (si está disponible). | Activar Switch Access; recorrer y activar elementos en todas las pantallas; anotar si no se dispone de servicio. | Recorrido secuencial con foco visible y etiquetas; activación fiable; grupos lógicos; si no se dispone, registrar «no verificado» y planificar. |

### 4.7 Rendimiento en TV de gama media (QA-PERF)

> Los umbrales definitivos se fijan en Fase 0/AG-004 y con la shell elegida; los de abajo son objetivos de trabajo `PROPUESTOS` y se registran con dispositivo/build/medición. Escenario de referencia: **3.000 canales / 50.000 programas**, TV de gama media (tipo Amlogic) o la más baja disponible.

| ID | Criterio verificable | Método | Resultado esperado (a calibrar) |
|---|---|---|---|
| QA-PERF-01 **[gate F1]** | Foco y scroll de guía a escala. | Guía 3.000/50.000 en TV de gama media; recorrer vertical y horizontal ≥2 min con mando; registrar frame timing/CPU/memoria; key repeat. | 60 fps percibidos; sin jank visible ni caídas de foco; latencia percibida de foco ≤120 ms; scroll suave; memoria estable. |
| QA-PERF-02 **[gate F1]** | Timeline y cambio de grupo. | Desplazar timeline 30–60 min; cambiar entre grupos grandes, pequeños y vacíos; abrir/cerrar panel. | Actualización en ≤1–2 frames tras la entrada; sin re-layout completo de la lista; sin congelaciones al cambiar de grupo; vuelve a «ahora» sin salto visible. |
| QA-PERF-03 **[gate F1]** | Apertura de capas. | Medir tiempo hasta foco visible al abrir overlay, HUD, detalle, búsqueda, ajustes, diálogo y selector; cerrar y reabrir rápido. | Foco visible de inmediato (objetivo ≤120 ms percibidos); sin reconstruir la guía de fondo; aperturas repetidas no encolan animaciones. |
| QA-PERF-04 **[gate F1]** | Zapping y primer frame. | 20 sintonizaciones con HLS/TS, 1080p (y 4K si aplica), con canal anterior y CH+/−; medir tiempo a primer frame, sintonización y fallos; sesión de 1 h. | Tiempos y estabilidad dentro de los umbrales de AG-002/AG-004; el HUD/OSD no añaden latencia ni bloquean; fallos diagnosticados y acotados. |
| QA-PERF-05 **[gate F1]** | Memoria, CPU y estabilidad. | Sesión de 1 h con cambios de canal, overlay, guía, búsqueda, detalle y refrescos; registrar memoria/CPU; repetir tras cambio de grupo/ajustes. | Sin crecimiento sostenido de memoria ni OOM; sin cierres ni ANR; CPU razonable en reposo y en scroll; temperatura/throttling registrados. |
| QA-PERF-06 **[gate F1]** | Arranque en frío y caliente. | Medir hasta guía usable con 3.000/50.000, con red y sin red; observar orden de pintado. | Nunca espera a la red para pintar caché; sin pantalla blanca larga; objetivo acordado en Fase 0; foco inicial disponible al terminar la carga. |
| QA-PERF-07 **[gate F1]** | Refresco/importación a escala. | Importar/refrescar 3.000 canales y 50.000 programas; navegar mientras; cancelar/salir; volver a abrir. | Trabajo en segundo plano; la UI y el foco siguen fluidos; progreso/estado visible; sin corrupción ni pérdida de datos al salir; al volver, datos consistentes. |
| QA-PERF-08 **[gate F1]** | 4K y gama baja; preview en vivo (si D-02). | Repetir QA-PERF-01/03/05 en salida 4K y en el dispositivo más débil; si hay preview en vivo, medir con ella activada/desactivada. | Los umbrales se cumplen o la degradación se documenta y se acepta; el preview no degrada el scroll/foco por debajo de los umbrales; fallback estático si es necesario. |

### 4.8 Privacidad, seguridad y clean-room (QA-SEC)

| ID | Criterio verificable | Método | Resultado esperado |
|---|---|---|---|
| QA-SEC-01 **[gate F1]** | Credenciales ocultas por defecto. | Editor, lista de fuentes, guía, detalle, errores, búsqueda y capturas; TalkBack. | Contraseña y URL con credenciales enmascaradas; «Mostrar» desactivado por defecto y al salir del campo; nunca aparecen en listas, toasts ni TalkBack fuera de edición. |
| QA-SEC-02 **[gate F1]** | URLs saneadas en toda la UI. | Fixtures con `?token=`, `user:pass@`, rutas y query; provocar errores; revisar UI, toasts, banner, editor, capturas y Logcat. | La URL completa nunca aparece en UI, errores, toasts, capturas ni logs; solo host o «URL oculta»; el editor solo muestra el valor en edición activa. |
| QA-SEC-03 **[gate F1]** | Errores sin secretos ni trazas. | Parser roto, 401/403, timeout, XML inválido, almacenamiento ilegible; capturar pantalla y logs. | Sin stack traces, HTML del servidor, cabeceras, tokens, usuario/contraseña ni rutas internas; mensajes accionables y saneados. |
| QA-SEC-04 **[gate F1]** | Sin telemetría ni servidores propios. | Capturar tráfico en instalación, arranque, guía, reproducción, búsqueda, ajustes, errores y refresco (proxy). | Solo tráfico a las fuentes/EPG configuradas por el usuario; ningún dominio propio, analytics, ads ni cuentas; sin payloads con datos de uso. |
| QA-SEC-05 **[gate F1]** | Borrado de datos y fuentes. | Eliminar una fuente con favoritos, historial y búsquedas; confirmar; reiniciar; revisar UI y almacenamiento; borrar historial/búsqueda si está en alcance. | Se borran canales, EPG, favoritos, historial y credenciales de esa fuente; sin restos visibles; confirmación con opción segura; persiste tras reinicio. |
| QA-SEC-06 **[gate F1]** | Evidencia sintética, licencias y clean-room. | Revisar capturas, fixtures, assets, licencias y diff; buscar dominios reales, tokens, nombres de canales reales, capturas de TiviMate en `docs/`. | Todo `.invalid`/`.test`; sin datos personales ni listas reales; assets propios o abiertos con licencia/atribución; sin capturas de TiviMate versionadas; sin informes internos. |

### 4.9 Proceso y evidencia (QA-EVID)

| ID | Criterio verificable | Método | Resultado esperado |
|---|---|---|---|
| QA-EVID-01 **[gate F1]** | Evidencia completa por ítem. | Rellenar la plantilla §6 para cada ID ejecutado. | Build/commit, dispositivo, Android/ABI, resolución/densidad, overscan/márgenes, brillo, texto, animación, entrada, TalkBack, locale, fixture, pasos, resultado y captura/medición. |
| QA-EVID-02 **[gate F1]** | Comparación lado a lado y desviaciones. | Sesión con TiviMate en las mismas condiciones; autor + revisor independiente; lista de diferencias intencionadas vs defectos. | Cada diferencia está en §8.1 de la spec o es defecto registrado; aprobación perceptual del owner/revisor; sin autoaprobación. |
| QA-EVID-03 **[gate F1]** | Matriz de dispositivos. | Registrar TVs reales (≥2 de gama distinta), emulador 1080p, 4K real, Android TV 9–15 y ambas ABI. | Cobertura de matriz registrada; los ítems **[gate F1]** pasan en las dos TV reales; los no cubiertos se declaran. |
| QA-EVID-04 **[gate F1]** | Cierre de defectos y riesgos. | Revisar issues P0/P1, defectos conocidos, riesgos y decisiones abiertas al cerrar Fase 1. | Sin P0/P1 abiertos sin mitigación; defectos conocidos priorizados; D-xx y riesgos actualizados; CI verde y revisión independiente. |
| QA-EVID-05 **[gate F1]** | Reproducibilidad de la verificación. | Enlazar build/APK, SBOM/avisos, fixtures y capturas de TiviRust con datos sintéticos; TiviMate solo local/PR. | Cualquier revisor puede reproducir el recorrido y la evidencia; nada depende de datos reales ni de enlaces privados. |

## 5. Severidad y criterios de aceptación

**P0/P1 (bloqueantes):** foco invisible o perdido; acción inalcanzable o trampa de foco fuera de un modal; texto esencial recortado o ilegible a 2–3 m; fallo AA en texto/estado/componente esencial; error sin salida o sin reintento; contenido sensible expuesto (URL con credenciales, contraseña, token, stack trace); crash/ANR; captura con datos reales o asset de TiviMate versionado; paridad que depende de copia de expresión ajena.

**P2 (no bloqueante, se registra):** diferencia estética menor justificada o no perceptible a distancia de sofá; mejora de pulido; deuda de tokens/QA documentada.

- **Gate de Fase 1:** todos los ítems **[gate F1]** verificados o justificados como «no aplica»; sin P0/P1 abiertos; desviaciones registradas; 32 idiomas/RTL solo como preparación **[prep]**; el owner acepta la spec y el revisor independiente valida el PR.
- **Alta fidelidad (Fase 5):** comparación lado a lado con TiviMate en TV real aceptada por owner y revisor visual; checklist completa en verde; revisión legal de trade dress hecha. **No se declara hoy.**
- **No es un defecto:** que un hex no coincida con la referencia si el rol y la percepción son equivalentes y cumple AA; usar Phosphor o Roboto/Noto en lugar de los glifos/fuente de la referencia; copy distinto; duración algo distinta si se siente igual de rápida.
- **Sí es defecto:** foco que no se ve sobre vídeo claro; texto que no se lee a 3 m; acción inalcanzable con mando; estado que depende solo del color; error que expone una URL o un token.

## 6. Plantilla de evidencia

```text
ID: QA-FOC-06
Build/commit: <sha o build reproducible> · Fecha: <YYYY-MM-DD>
Dispositivo: <fabricante/modelo o "emulador Android TV"> · SoC: <…> · Android: <versión> · ABI: <arm64-v8a|armeabi-v7a>
Salida: <1080p|4K> · Densidad: <…> · Overscan/márgenes: <Normal|Amplios + overscan on/off> · Brillo/modo: <…>
Escala de texto: <100 %|130 %|150 %|200 %> · Escala de animación: <0|0.5|1.0> · Reducir movimiento: <on|off>
Entrada: <mando modelo / teclado / ratón> · TalkBack: <sí|no> · Switch Access: <sí|no|no disponible> · Locale: <es|en|pseudo-RTL>
Fixture: <nombre sintético> · <N canales> · <M programas> · EPG: <sí|no> · red: <normal|lenta|offline>
Pasos: 1) … 2) … 3) …
Esperado: <del criterio>
Obtenido: <hecho; captura/vídeo; medición>
Resultado: PASS | FAIL | PARCIAL · Defecto: <enlace> · Desviación intencionada: <enlace o "ninguna">
No verificado / motivo: <si aplica>
```

**Registro resumido por release (en el PR/issue de QA):** tabla con ID, resultado, dispositivo(s), evidencia (enlace), defecto y notas; los FAIL/PARCIAL abren issue con severidad; los «no verificado» se justifican y se arrastran al plan de la siguiente release.

## 7. No verificado hoy (declaración explícita)

Hoy **no existe app Android/APK propio ni UI** y **no hay dispositivo/emulador conectado**. Por tanto:

- Ningún ítem de §4 está ejecutado sobre TiviRust; esta checklist es un plan de verificación, no un resultado.
- No se ha medido foco, latencia, fps, memoria, CPU, arranque, zapping ni importación en TV real ni emulador.
- No se ha probado D-pad con mando físico, long-press, Menú, CH+/−, Play/Pausa ni Home.
- No se ha probado TalkBack, Switch Access, teclado físico ni ratón.
- No se ha comprobado 1080p/4K, overscan, texto 200 %, alemán/finés/ruso/árabe/hebreo, pseudo-RTL ni 32 idiomas en pantalla.
- No se ha probado TiviMate en marcha: los flujos, el foco inicial real, Back/Menú, búsqueda, detalle, editor, errores y offline de la referencia **no se han observado**; las propuestas de esta spec se basan en capturas estáticas y recursos/smali.
- No se ha validado con el owner ni con revisión legal/trade dress; no hay aprobación de tokens ni de la matriz de desviaciones.
- El rendimiento a escala (3.000 canales/50.000 programas) no está medido; los umbrales de QA-PERF son de trabajo y se calibran en AG-004.
- No se ha validado el mecanismo de protección de credenciales (ADR pendiente) ni el almacenamiento; QA-SEC-01/05 no se pueden cerrar sin él.

**Para salir de `NO VERIFICADO`:** app/APK ejecutable, emulador Android TV 1080p/4K, al menos dos TV reales de gama distinta (idealmente una Amlogic de gama media/baja), mando físico, TalkBack, fixtures sintéticos y una sesión de comparación lado a lado con TiviMate con datos sintéticos; más la revisión del owner y la revisión independiente.
