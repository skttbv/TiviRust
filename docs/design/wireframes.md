# Wireframes propios — Fase 1

**Anexo de trazabilidad de [docs/visual-spec.md](../visual-spec.md)** · **Estado:** propuesta, pendiente de revisión del owner · **Fecha:** 2026-12-24

> **Qué es este documento.** Bocetos originales en texto (ASCII/Unicode) para fijar composición, jerarquía, foco y estados de las pantallas de Fase 1 descritas en §4–§6 de la spec. **No son capturas ni layouts de TiviMate**: son diseño propio, con copy propio y datos sintéticos. No se ha usado ninguna imagen, icono ni fuente de la referencia; las cajas y símbolos son esquemáticos. Si un wireframe y la spec difieren en una medida, manda la spec.
>
> **Lienzo de referencia:** 960×540 dp (16:9), safe area 5 % (48/27 dp), márgenes `Normal`. La rejilla de caracteres no conserva la escala ni la relación de aspecto: sirve para leer zonas, orden y foco, no para medir píxeles. Convenciones: `⟦…⟧` = elemento enfocado; `▶` = canal actual; `▌` = fila seleccionada/actual; `[ … ]` = botón/chip; `( … )` = botón secundario; `…` = texto que continúa o se elide; `▣` = logo de canal sintético; `⋯` = acciones.
>
> **Datos sintéticos:** canales `Canal Demo 01…06`, grupos `Favoritos`, `Recientes`, `Todos los canales`, `Cine Demo`, `Deportes Demo`; programas `Programa de ejemplo A…J`; fuentes `lista.demo.invalid`, `xtream.demo.invalid`, `epg.demo.invalid`; usuario `usuario-demo`; sin datos reales ni credenciales reales.
>
> **Nota sobre mayúsculas:** los rótulos en mayúsculas de los bocetos (p. ej. «DETALLE DEL PROGRAMA», «CANALES») son recursos esquemáticos del ASCII; la UI usa capitalización normal y `type.micro` en cabeceras de sección, sin `textAllCaps` sostenido (salvo siglas cortas como HD o FPS).
>
> **Cobertura:** W1–W12 cubren composición normal, overlays, estados vacíos/error/offline y RTL; W13 el menú contextual; W14 la carga con skeleton y el toast; W15 textos largos y escalado al 200 %.

## W1 · Guía (home) — estado normal, LTR

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  ┌──────┬───────────────┬──────────────────────────────────────────────────────────────────┐  │
│  │  ⌕   │ Favoritos    4 │  ┌────────────────────────┐  ┌─────────────────────────────────┐  │
│  │  ▣   │ Recientes    8 │  │  VISTA PREVIA  16:9    │  │ Canal Demo 01 · 1               │  │
│  │  ▤   │▌Todos los     │  │  256×144 dp · silencio │  │ Programa de ejemplo A           │  │
│  │  ⚙   │ canales    120 │  │                        │  │ 20:30–21:30 · 60 min · 18 %     │  │
│  │      │ Cine Demo    12 │  │  (vídeo en vivo o      │  │ ██████░░░░░░░░░░░░░░░░          │  │
│  │      │ Deportes Demo 8 │  │   tarjeta estática)    │  │ A continuación · 21:30          │  │
│  │      │ Música Demo   5 │  └────────────────────────┘  │ Programa de ejemplo B           │  │
│  │      │                │                              └─────────────────────────────────┘  │
│  │      │                │  jue, 24 dic · 20:41        21:00          21:30          22:00     │
│  │  ──  │                │  ┌────────────────────┬──────────────────────────────────────────┐  │
│  │  red │                │  │▶01 ▣ Canal Demo 01 │⟦Prog. ejemplo A⟧ │ Prog. ejemplo B    │  │
│  │      │                │  │ 02 ▣ Canal Demo 02 │ Prog. ejemplo C  │ Prog. ejemplo D    │  │
│  │      │                │  │ 03 ▣ Canal Demo 03 │ Sin guía                                │  │
│  │      │                │  │ 04 ▣ Canal Demo 04 │ Prog. ejemplo E  │ Prog. ejemplo F    │  │
│  │      │                │  │ 05 ▣ Canal Demo 05 │ Prog. ejemplo G  │ Prog. ejemplo H    │  │
│  │      │                │  │ 06 ▣ Canal Demo 06 │ Prog. ejemplo I  │ Prog. ejemplo J    │  │
│  │      │                │  └────────────────────┴──────────────────────────────────────────┘  │
│  └──────┴───────────────┴──────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Zonas:** rail de iconos (56 dp: Buscar, Guía, Fuentes, Ajustes) · grupos (180 dp) · preview 256×144 dp en (284, 27) · panel de información 360 dp en (552, 27) · cabecera temporal (y 179–207) · rejilla con columna de canal de 224 dp y timeline de 404 dp (240 dp/hora) · 6 filas de 48 dp (celda de 44 dp + 4 de hueco).
- **Foco inicial:** `⟦Prog. ejemplo A⟧`, el programa actual del canal actual (`▶` en la fila 01). La fila del canal actual lleva `selection.fill` y el triángulo `accent`; el grupo activo también usa `selection.fill`. La celda enfocada pasa a `focus.fill` + texto oscuro. El preview y el panel de información no son enfocables; el panel sigue al foco, el preview muestra el canal actual.
- **D-pad:** Izq./Der. en la rejilla recorren programas y, al llegar a «ahora», pasan a la celda de canal; Arriba/Abajo cambian de fila manteniendo la **misma hora**. `G` ↔ `R2` ↔ `R1` cambian de zona. OK reproduce el canal; Menú/long-press abre el menú contextual.
- **Estados:** si no hay EPG, la zona de timeline muestra «Sin guía» y el foco cae en la celda del canal; si el canal actual no existe, el foco va al primer canal visible; si no hay canales, ver W10/W11.

## W2 · Overlay de canales sobre vídeo (P-03)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                              │
│  ┌────────────────────────────────────────────┐      VÍDEO EN REPRODUCCIÓN (atenuado)        │
│  │ CANALES                      [ ⌕ ]  [Grupo…]│      sigue sonando; el foco no sale         │
│  │ [ Todos los canales ▾ ]                    │      del panel mientras está abierto         │
│  │ ────────────────────────────────────────── │                                              │
│  │ ▌⟦▶ 01  ▣  Canal Demo 01         EN DIRECTO⟧│      El foco no sintoniza:                   │
│  │       Ahora: Programa de ejemplo A · 20:30 │      solo mueve la selección.               │
│  │   02  ▣  Canal Demo 02                     │                                              │
│  │       Ahora: Informativo Demo · 20:30      │      OK sintoniza y cierra.                 │
│  │   03  ▣  Canal Demo 03                     │      Menú / long-press: opciones del canal. │
│  │       Ahora: Programa de ejemplo E · 20:30 │      Back: cierra sin cambiar.              │
│  │   04  ▣  Canal Demo 04                     │                                              │
│  │       Ahora: Sin información de programa   │      Arriba/Abajo: mover foco.              │
│  │   05  ▣  Canal Demo 05                     │      Izquierda: chips de grupo / cabecera.  │
│  │       Ahora: Programa de ejemplo G · 20:30 │                                              │
│  │   06  ▣  Canal Demo 06                     │                                              │
│  │       Ahora: Programa de ejemplo I · 21:30 │                                              │
│  │                                            │                                              │
│  │  5 filas visibles de 64 dp · rueda por      │                                              │
│  │  scroll en esta lista                       │                                              │
│  └────────────────────────────────────────────┘                                              │
│                                                                                              │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Geometría:** panel izquierdo de 360×486 dp dentro del safe area (x 48–408, y 27–513), radio 12 dp, `bg.surface`; cabecera 56 dp con título `type.heading` 24/32 y acciones Buscar/Grupos; chips de grupo de 40 dp; filas de 64 dp (nombre 20/28 w500 + «Ahora: …» 16/24 `text.secondary`); vídeo atenuado con `overlay.media.dim` (80 %) y panel opaco encima.
- **Foco inicial:** el canal actual (`▌` + `⟦⟧`); si no está en la lista, el primer canal visible. OK sintoniza y cierra; al cerrarse el foco vuelve al HUD en «Canales» (si se abrió desde el HUD) o al vídeo (si se abrió con Menú).
- **Estados:** lista cargando (skeleton de 5 filas), grupo vacío («Este grupo no tiene canales» + «Ver todos los canales»), error («No se pudieron cargar los canales» + «Reintentar»), offline, textos largos (nombre a 2 líneas, fila crece a 72–80 dp), RTL (panel a la derecha y espejado; el vídeo sigue igual).

## W3 · Reproductor a pantalla completa con HUD (P-04)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ Canal Demo 01                                                          jue, 24 dic · 20:41   │
│                                                                                              │
│                                                                                              │
│                         VÍDEO EN DIRECTO · 16:9 A PANTALLA COMPLETA                          │
│            (sin controles hasta pulsar OK → HUD; Menú abre canales; el OSD dura 3 s)          │
│                                                                                              │
│                                                                                              │
│                                                                                              │
│                                                                                              │
│                                                                                              │
│  ░░░░░░░░░░░░░░░░░░░░░░ placa inferior: overlay.media.plate 88 % → strong 94 % ░░░░░░░░░░░░  │
│  ┌──────┐  Programa de ejemplo A                                 20:30–21:30 · 60 min · 18 % │
│  │  ▣   │  ████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  (barra informativa, sin seek)       │
│  │ 72dp │  Canal Demo 01 · [ FHD ] [ 25 FPS ] [ Estéreo ]                                    │
│  └──────┘  A continuación · 21:30 · Programa de ejemplo B                                  │
│                                                                                              │
│  ⟦Canales⟧  (Anterior)  (Audio)  (Subtítulos)  (Detalle)  (Ir a la guía)                    │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Sin HUD:** solo vídeo; barra superior (canal a la izquierda 16/24, reloj 24/32 a la derecha) sobre gradiente `overlay.media.strong`; el OSD de información aparece 3 s al sintonizar o cambiar de canal. D-pad Arriba/Abajo y CH+/− hacen zapping; OK muestra el HUD; Menú abre el overlay de canales (W2); Back vuelve a la pantalla anterior.
- **Con HUD:** placa inferior con `overlay.media.plate` (88 %) y `overlay.media.strong` (94 %) en la banda de metadatos; logo 72×72 dp en (48, 417–489); columna de texto desde x=136; título 20/28 w500; meta 16/24; insignias en píldoras claras (`action.primary.fill` + `text.inverse`, 24 dp de alto); barra de progreso 4 dp (`player.progress.track` / `player.progress.fill`), informativa.
- **Controles:** píldoras de 48 dp, `action.secondary.fill` + `action.secondary.fg`, foco invertido + `focus.edge`; orden `Canales → Anterior (si existe) → Audio → Subtítulos → Detalle → Ir a la guía`; foco inicial en **Canales**; Izq./Der. mueven; OK activa; Arriba/Abajo no hacen zapping con el HUD visible; Back oculta el HUD; auto-ocultado a los 5 s sin pulsaciones (se pausa con TalkBack o foco dentro).
- **OSD de zapping:** al cambiar con el HUD oculto se muestra 3 s el bloque de información inferior (sin controles); el zapping rápido actualiza el contenido y reinicia el temporizador, sin encolar animaciones.
- **Estados:** carga (`bg.inset` + spinner 24 dp + «Cargando canal…»; a los 5 s, «El canal tarda en responder…»), error de reproducción (W11), sin conexión (W11), sin EPG (se oculta la barra y se muestra «Sin información de programa»), pista no disponible («No hay pistas disponibles» + «Cerrar»).

## W4 · Detalle de programa — hoja lateral (P-05)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  GUÍA ATENUADA · se conservan foco y scroll                     ┌──────────────────────────┐ │
│                                                                 │ DETALLE DEL PROGRAMA     │ │
│   01  ▣  Canal Demo 01   Prog. ejemplo A                         │                          │ │
│   02  ▣  Canal Demo 02   Sin guía                               │ Canal Demo 01 · 1        │ │
│   03  ▣  Canal Demo 03   Prog. ejemplo C                         │ Programa de ejemplo A    │ │
│   04  ▣  Canal Demo 04   Prog. ejemplo E                         │ 20:30–21:30 · quedan 49  │ │
│   05  ▣  Canal Demo 05   Prog. ejemplo G                         │ min · 18 %               │ │
│   06  ▣  Canal Demo 06   Prog. ejemplo I                         │ ██████░░░░░░░░░░░░░░     │ │
│                                                                 │                          │ │
│  (la hoja tapa el panel de info y parte del timeline;           │ Descripción de ejemplo   │ │
│   la guía no se recompone)                                      │ para el programa. Texto  │ │
│                                                                 │ sintético y propio para  │ │
│                                                                 │ comprobar el corte de    │ │
│                                                                 │ líneas y el scroll…      │ │
│                                                                 │                          │ │
│                                                                 │ ⟦ Ver canal ⟧  (Favorito)│ │
│                                                                 │                          │ │
│                                                                 │ Back: cerrar y volver    │ │
│                                                                 └──────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Geometría:** hoja derecha de 360×486 dp (x 552–912, y 27–513), `bg.surface`, radio 12 dp, scrim `bg.scrim`; título `type.heading` 24/32 a 24 dp; canal/estado en `type.caption` w500 `accent`; título del programa `type.heading`; horario y progreso en `type.caption`; descripción `type.body` 20/28 con scroll; acciones fijas abajo: primaria `action.primary.fill` («Ver canal» desde la guía; «Volver al vídeo» si ya se está reproduciendo ese canal) y secundaria «Añadir a favoritos»/«Quitar de favoritos» (icono `Star`/`StarFill` + texto).
- **Foco inicial:** la acción primaria. Arriba/Abajo: scroll de la descripción y paso a acciones; Izq./Der.: entre acciones; OK activa; Back cierra y devuelve el foco al disparador (celda de programa, resultado de búsqueda o botón «Detalle» del HUD).
- **Estados:** descripción ausente («Sin descripción disponible»), sin EPG (se muestra el canal y «Sin información de programa»; la acción primaria sigue siendo «Ver canal»), descripción muy larga (scroll con indicador), texto grande (la hoja hace scroll; acciones siempre visibles o alcanzables al final).

## W5 · Búsqueda (P-06)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ Buscar                                                                                       │
│ ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ ⌕  ⟦canal demo▏                                                                     [X] │ │
│ └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                              │
│ Recientes:  [ canal demo ]  [ deportes ]  [ programa de ejemplo ]                           │
│                                                                                              │
│ CANALES (4)                                                                                  │
│  ⟦01  ▣  Canal Demo 01   ·  Todos los canales · Ahora: Programa de ejemplo A⟧                │
│   02  ▣  Canal Demo 02   ·  Todos los canales                                              │
│   03  ▣  Canal Demo 03   ·  Cine Demo                                                      │
│   04  ▣  Canal Demo 04   ·  Deportes Demo                                                  │
│                                                                                              │
│ PROGRAMAS (2)                                                                                │
│   20:30  Canal Demo 03 · Programa de ejemplo E                                              │
│   21:30  Canal Demo 01 · Programa de ejemplo B                                              │
│                                                                                              │
│  … 6 resultados · el teclado del sistema (IME) se abre al enfocar el campo …               │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Geometría:** pantalla completa `bg.base`; título `type.title` 32/40 en (48, 27); campo de 720×56 dp (x 48–768, y 75–131) con `bg.surface`, borde `border.control` 1 dp y, enfocado, borde `accent` 2 dp + anillo/filo; icono `MagnifyingGlass` 24 dp dentro del campo; botón «Borrar» (`X`) al final; debajo, chips de búsquedas recientes (historial local, máx. 10); resultados en filas de 56 dp con cabeceras de sección `type.micro` en `accent` («CANALES», «PROGRAMAS»); cada fila: icono/logo 28 dp, nombre `type.body` 20/28 w500 + contexto `type.caption` 16/24 `text.secondary`. El IME del sistema ocupa la parte inferior; los resultados se desplazan para seguir visibles.
- **Foco:** inicial en el campo; OK abre el IME; Arriba/Abajo recorren campo → recientes → resultados; OK en resultado de canal reproduce; OK en programa abre W4; Menú/long-press OK abre C-01 del resultado; Back cierra el IME (sistema) y, si ya está cerrado, vuelve al origen conservando el foco en el disparador. La consulta y el foco se conservan al volver del detalle o del reproductor.
- **Estados:** sin consulta (solo recientes + sugerencia «Busca un canal o un programa»), cargando (skeleton de 4 filas), sin resultados («No hay resultados para “xyz”» + «Borrar búsqueda»), error del índice local («No se pudo buscar. Inténtalo de nuevo.» + «Reintentar»), offline (la búsqueda es **local sobre datos guardados**: aviso no bloqueante «Sin conexión: se busca en los datos guardados» y resultados disponibles; no hay pantalla de error de red), texto largo (filas crecen; contexto en 2 líneas), RTL (campo y resultados espejados; el texto se alinea a la derecha).

## W6 · Fuentes (P-07)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ Fuentes                                                                     ⟦+ Añadir fuente⟧ │
│ 2 fuentes · 132 canales · última actualización hace 5 min                                   │
│                                                                                              │
│ ╔══════════════════════════════════════════════════════════════════════════════════════════╗ │
│ ║⟦Lista Demo                          [ M3U ]                    ✓ Al día                ⟧║ │
│ ║  120 canales · Guía: EPG Demo · Actualizada hace 5 min                                   ║ │
│ ╚══════════════════════════════════════════════════════════════════════════════════════════╝ │
│ ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Xtream Demo                       [ Xtream ]              ◌ Actualizando… 60 %          │ │
│ │  40 canales · Sin guía · Última correcta: ayer, 21:40                                    │ │
│ └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                              │
│  Menú / long-press sobre una fuente: Actualizar ahora · Editar · Eliminar                    │
│  OK sobre una fuente: abre el editor (W7).  Back: vuelve a la guía.                         │
│  Sin URLs ni credenciales en la lista: solo nombre, tipo, estado y recuentos.               │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Geometría:** pantalla completa `bg.base`; título `type.title` en (48, 27); botón primario «Añadir fuente» a la derecha; línea de resumen `type.caption` `text.secondary`; filas/tarjetas de 72 dp de alto (crecen con texto grande) con radio 8 dp, `bg.surface`, foco `focus.fill` + `text.inverse`; nombre `type.body` 20/28 w500; tipo como chip `type.micro`; estado con icono + texto (`CheckCircle` success, spinner + «Actualizando… », `WarningCircle` danger, `WifiSlash` warning); recuentos y última actualización en `type.caption`; barra de progreso determinada de 4 dp cuando aplica.
- **Foco inicial:** primera fuente; si no hay fuentes, «Añadir fuente». Orden de foco: banner de error (si está visible) → «Añadir fuente» → filas; Arriba desde «Añadir fuente» lleva al banner. OK en fila abre W7; Menú/long-press abre C-01 (Actualizar ahora / Editar / Eliminar). Back vuelve a la pantalla anterior (guía).
- **Estados:** carga inicial (skeleton de 2 tarjetas), vacío sin fuentes (W10), actualizando (progreso no bloqueante; el foco y la navegación siguen activos), error de una fuente (banner superior `danger.subtle` con «No se pudo actualizar “Xtream Demo”. Comprueba tu conexión o la dirección de la fuente.» + «Reintentar»; la fila muestra «Error al actualizar»), credenciales rechazadas (mensaje que no revela la URL ni la contraseña), offline (banner «Sin conexión. Se muestran los datos guardados.» + «Reintentar»), nunca actualizada («Sin actualizar todavía»), texto largo/RTL (filas crecen; nombre y estado se espejan).

## W7 · Editor de fuente (P-08)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ Añadir fuente                                                                                │
│                                                                                              │
│  Tipo        ⟦[ Lista M3U ]⟧   ( Xtream )                                                    │
│                                                                                              │
│  Nombre      ┌──────────────────────────────────────────────────────────────────────────────┐ │
│              │ Lista Demo                                                                  │ │
│              └──────────────────────────────────────────────────────────────────────────────┘ │
│  URL de la   ┌──────────────────────────────────────────────────────────────────────────────┐ │
│  lista       │ https://lista.demo.invalid/…                                         [Mostrar]│ │
│              └──────────────────────────────────────────────────────────────────────────────┘ │
│  Guía (EPG)  ┌──────────────────────────────────────────────────────────────────────────────┐ │
│  (opcional)  │ https://epg.demo.invalid/xmltv.xml                                  [Mostrar]│ │
│              └──────────────────────────────────────────────────────────────────────────────┘ │
│              La URL se enmascara al salir del campo y nunca aparece en avisos ni listas.     │
│                                                                                              │
│  ── ACTUALIZACIÓN ────────────────────────────────────────────────────────────────────────  │
│  Refrescar    ( Manual )   ( 6 h )   ( 12 h )   ( 24 h ✓ )                                   │
│  Al abrir la app   ( No ✓ )   ( Sí )                                                         │
│                                                                                              │
│  ( Cancelar )                                                       ⟦ Guardar y actualizar ⟧ │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Variante Xtream:** el campo URL se sustituye por `Servidor` (host:puerto), `Usuario` y `Contraseña`; la contraseña va siempre enmascarada (`••••`) con botón adyacente «Mostrar»/«Ocultar» que se desactiva al perder el foco; TalkBack anuncia «Campo de contraseña, oculto» y no lee el valor.
- **Geometría:** pantalla completa `bg.base`; título `type.title` 32/40; formulario de una columna con ancho máximo 640 dp (x 48–688); etiquetas `type.caption` w500; campos de 56 dp, `bg.surface`, borde `border.control`; ayuda/error debajo en `type.caption` (`danger` + icono); separación 16 dp entre campos, 24 dp entre bloques; acciones abajo a la derecha: «Cancelar» secundaria y «Guardar y actualizar» primaria. El IME del sistema sube y el formulario hace scroll para no tapar el campo enfocado.
- **Foco:** nuevo → selector de tipo (Izq./Der. cambia M3U/Xtream y sustituye los campos); edición → campo Nombre. Arriba/Abajo entre campos, la sección «Actualización» y acciones; OK en campo abre el IME; en «Guardar y actualizar» valida: si hay error, enfoca el primer campo inválido, muestra el mensaje inline y lo anuncia; si es válido, guarda, **vuelve a Fuentes con foco en la fila guardada** (también en el primer alta), lanza la actualización y muestra toast «Fuente guardada. Actualizando…». Back sin cambios vuelve a su origen: P-02 si se abrió desde «Añadir fuente» en el primer arranque, P-07 si se abrió desde Fuentes; con cambios abre W9.
- **Estados:** guardando (botón ocupado «Guardando…», sin dobles envíos), error de guardado (banner inline sin perder lo escrito), error de red al actualizar (se guarda la fuente y el error se ve en Fuentes; no se pierde la configuración), sin conexión (aviso; se permite guardar si la validación local pasa), descarte con cambios (W9: «¿Descartar cambios?» / «Seguir editando» / «Descartar»; foco en «Seguir editando»), texto grande (campos crecen; etiquetas arriba; acciones se apilan si no caben).
- **Actualización programada (Fase 1):** `Refrescar` ofrece `Manual`, `6 h`, `12 h` y `24 h` (por defecto **24 h**); `Al abrir la app` es un toggle desactivado por defecto. Se persiste por fuente; el refresco corre en segundo plano sin bloquear ni robar foco; el resultado se ve en Fuentes (estado al día / error accionable) y en la guía. La app no se auto-arranca ni usa alarmas exactas en Fase 1: «al abrir» se evalúa al iniciar la app; la periodicidad se comprueba al abrir o al volver a primer plano (sin prometer ejecución en segundo plano que Android no garantiza; el host/AG-002 validará el comportamiento real).

## W8 · Ajustes — hoja lateral y página de licencias (P-09, P-10)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  GUÍA ATENUADA · el foco y el scroll se conservan al cerrar        ┌───────────────────────┐ │
│                                                                    │ AJUSTES               │ │
│   01  ▣  Canal Demo 01   Prog. ejemplo A                           │                       │ │
│   02  ▣  Canal Demo 02   Sin guía                                  │ APARIENCIA            │ │
│   03  ▣  Canal Demo 03   Prog. ejemplo C                           │ ┌───────────────────┐ │ │
│   04  ▣  Canal Demo 04   Prog. ejemplo E                           │ │⟦Márgenes de      │ │ │
│   05  ▣  Canal Demo 05   Prog. ejemplo G                           │ │ pantalla   Normal⟧│ │ │
│   06  ▣  Canal Demo 06   Prog. ejemplo I                           │ │ Reducir movimiento│ │ │
│                                                                    │ │          (Off)    │ │ │
│                                                                    │ └───────────────────┘ │ │
│                                                                    │ GUÍA                  │ │
│                                                                    │ ┌───────────────────┐ │ │
│                                                                    │ │ Formato de hora   │ │ │
│                                                                    │ │              24 h │ │ │
│                                                                    │ │ Mostrar canales   │ │ │
│                                                                    │ │ sin guía    (Sí)  │ │ │
│                                                                    │ │ Preview en la guía│ │ │
│                                                                    │ │              (Sí)  │ │ │
│                                                                    │ └───────────────────┘ │ │
│                                                                    │ ACERCA DE             │ │
│                                                                    │ ┌───────────────────┐ │ │
│                                                                    │ │ Versión   0.1.0   │ │ │
│                                                                    │ │ Licencias de      │ │ │
│                                                                    │ │ código abierto  › │ │ │
│                                                                    │ └───────────────────┘ │ │
│                                                                    │ TiviRust es software  │ │
│                                                                    │ libre (GPL-3.0-or-    │ │
│                                                                    │ later). Sin cuentas,  │ │
│                                                                    │ anuncios ni telemetría│ │
│                                                                    └───────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Geometría:** hoja derecha de 360×486 dp (x 552–912, y 27–513), `bg.surface`, radio 12 dp, scrim `bg.scrim`; título `type.heading` 24/32 a 24 dp; tarjetas `bg.raised` con 8 dp de inset y radio 8 dp; filas de 48 dp mínimo (crecen con texto grande), etiqueta `type.caption` 16/24 w500 y valor/control a la derecha; cabeceras de sección `type.micro` 14/20 w500 en `accent`; fila enfocada = `focus.fill` + `text.inverse`, radio 8 dp. Scroll vertical si no cabe.
- **Filas (Fase 1):** `Márgenes de pantalla` (`Normal`/`Amplios`; OK o Izq./Der. cicla y aplica al instante), `Reducir movimiento` (toggle; si el sistema ya lo reduce, aparece activado/bloqueado y explicado), `Formato de hora` (`24 h`/`12 h`), `Mostrar canales sin guía` (toggle; al desactivarlo, la guía oculta las filas sin EPG, pero el overlay y la búsqueda siguen mostrando todos los canales), `Preview en la guía` (toggle; condicionado a D-02), `Licencias de código abierto` (abre P-10). `Versión` y la nota de privacidad son **informativas y no enfocables** (se leen con TalkBack al recorrer la hoja).
- **Foco:** inicial en la primera fila («Márgenes de pantalla»); Arriba/Abajo por las 6 filas enfocables; OK/Izq./Der. cambian toggles y valores; OK en «Licencias» abre P-10; Back cierra la hoja y devuelve el foco al disparador (icono «Ajustes» del rail si se abrió desde la guía; botón «Abrir ajustes» si se abrió desde P-02). Los cambios se aplican al instante, se persisten y se anuncian («Márgenes: Amplios»).
- **P-10 Licencias (página completa):** `bg.base`, título `type.title` «Licencias de código abierto» en (48, 27), cuerpo con scroll en una columna de máx. 720 dp: GPL-3.0-or-later del proyecto, Roboto y Noto Sans (OFL-1.1, copyright), Phosphor Icons (MIT), Material Symbols solo si se adopta (Apache-2.0), y nota de que TiviRust no está afiliado a terceros. Foco en el contenedor desplazable; Arriba/Abajo hacen scroll; Back vuelve a Ajustes con foco en «Licencias de código abierto». Sin enlaces externos en TV salvo decisión del owner (D-12).

## W9 · Diálogo de confirmación — acción destructiva (C-02)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  FUENTES ATENUADA · foco atrapado en el diálogo                                              │
│                                                                                              │
│                    ╔══════════════════════════════════════════════════════╗                  │
│                    ║ ¿Eliminar «Xtream Demo»?                              ║                  │
│                    ║                                                      ║                  │
│                    ║ Se borrarán sus canales, su guía y los favoritos e   ║                  │
│                    ║ historial asociados en este dispositivo. Esta acción ║                  │
│                    ║ no se puede deshacer.                                ║                  │
│                    ║                                                      ║                  │
│                    ║                  ⟦ Cancelar ⟧   [ Eliminar fuente ]   ║                  │
│                    ║                  (segura, foco)  (danger, explícita)  ║                  │
│                    ╚══════════════════════════════════════════════════════╝                  │
│                                                                                              │
│  Atrás = Cancelar.  El foco no sale del diálogo.  Al cerrar vuelve a la fuente.             │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Geometría:** modal centrado, máx. 480 dp de ancho, `bg.raised`, radio 12 dp, borde `border.subtle`, padding 24 dp, scrim `bg.scrim`; título `type.heading` 24/32; mensaje `type.body` 20/28; acciones abajo a la derecha con 12 dp de gap y 48 dp de alto; la destructiva lleva icono `Trash` + `danger` (relleno `danger` con texto `danger.on` cuando se enfoca, o borde/realce `danger` si se prefiere acción contorneada; nunca es la opción por defecto).
- **Foco:** inicial en la opción segura («Cancelar»); Izq./Der. (o Arriba/Abajo con texto grande) entre acciones; OK activa; Back = Cancelar; al cerrar, el foco vuelve al disparador. La acción destructiva nunca se dispara con long-press.
- **Uso:** eliminar fuente, descartar cambios del editor, salir con cambios sin guardar, eliminar búsqueda/historial si el owner lo incluye. No se usa para confirmaciones informativas.

## W10 · Estado vacío — primer arranque, sin fuentes (P-02 / E-01)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                              │
│                                                                                              │
│                                     ┌────────────────┐                                       │
│                                     │   ▤ +  (64dp)  │                                       │
│                                     └────────────────┘                                       │
│                                                                                              │
│                              Empieza con tu propia fuente                                   │
│                                                                                              │
│                   TiviRust no incluye listas ni canales. Añade una                          │
│                   fuente legal que ya tengas y la guía se construirá a                       │
│                   partir de ella.                                                            │
│                                                                                              │
│                          ⟦ Añadir fuente ⟧      ( Abrir ajustes )                            │
│                                                                                              │
│                                                                                              │
│          Tus fuentes, favoritos e historial se guardan solo en este dispositivo.            │
│                        Sin cuentas · Sin anuncios · Sin telemetría                           │
│                                                                                              │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Geometría:** contenido centrado en el área útil; icono propio de 64 dp (`ListPlus` o ilustración propia; nunca el icono de TiviMate); título `type.title` 32/40; mensaje `type.body` 20/28 en `text.secondary` (máx. 2–3 líneas, ancho máx. 560 dp); botones de 48 dp, gap 16 dp, primaria `action.primary.fill` («Añadir fuente») y secundaria `action.secondary.fill` («Abrir ajustes»); nota de privacidad `type.caption` `text.tertiary`; línea «Sin cuentas · Sin anuncios · Sin telemetría» en `type.micro` con separadores.
- **Foco inicial:** «Añadir fuente». Arriba/Abajo o Izq./Der. entre los dos botones; OK navega; Back sale de la app (raíz). Es un estado informativo, no un error: sin iconos ni colores de alarma.
- **Después de guardar la primera fuente:** se vuelve a Fuentes con foco en la fila guardada y se lanza la actualización; si falla, el banner y el estado de la fila lo indican sin perder la fuente. Cuando la primera actualización termina correctamente, la guía ya muestra los canales y la EPG. Si el editor se abrió desde P-02 sin guardar, Back vuelve a P-02 con foco en «Añadir fuente».

## W11 · Error, offline y sin EPG (E-01, P-01/P-04)

**A · Error sin datos (o offline sin caché), en el área principal de la guía:**

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  ┌──────┬───────────────┬──────────────────────────────────────────────────────────────────┐  │
│  │  ⌕   │ Favoritos    0 │                                                                  │  │
│  │  ▣   │ Recientes    0 │                         ⚠  (WarningCircle 64 dp)                  │  │
│  │  ▤   │ Todos los    0 │                                                                  │  │
│  │  ⚙   │ canales        │              No se pudo cargar la guía                          │  │
│  │      │                │                                                                  │  │
│  │      │                │   Comprueba tu conexión o la dirección de la fuente.            │  │
│  │      │                │   No se han modificado tus fuentes guardadas.                    │  │
│  │      │                │                                                                  │  │
│  │      │                │              ⟦ Reintentar ⟧    ( Ir a Fuentes )                  │  │
│  └──────┴───────────────┴──────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

**B · Fallo con datos guardados (guía utilizable):** la guía sigue completa; en el estado del rail (parte inferior) aparece `⚠ No se pudo actualizar` en `warning`/`danger` con icono y texto, y un toast no bloqueante («No se pudo actualizar “Lista Demo”. Revisa Fuentes.»). El foco no se mueve; el estado se anuncia una vez (live region) y se detalla en Fuentes (W6).

**C · Sin conexión con datos guardados:** igual que B, con `WifiSlash` + «Sin conexión» en el estado del rail y toast «Sin conexión. Se muestran los datos guardados.». El vídeo, si falla, pasa a W11-D.

**D · Error del reproductor:**

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                              │
│                              ⚠  (WarningCircle 64 dp, danger)                               │
│                                                                                              │
│                         No se puede reproducir este canal                                   │
│                                                                                              │
│              El canal no responde o la señal no es válida.                                   │
│              Comprueba tu conexión y vuelve a intentarlo.                                    │
│                                                                                              │
│              ⟦ Reintentar ⟧    ( Siguiente canal )    ( Volver a la guía )                    │
│                                                                                              │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Reglas comunes:** sin stack traces, sin códigos internos, sin URLs completas con credenciales, sin datos de proveedor; icono + texto + color semántico; la acción principal es «Reintentar» y el foco inicial cae en ella; Back vuelve a la pantalla anterior; el estado se anuncia (assertive si requiere atención, polite si es informativo). En la guía sin datos, el rail sigue siendo navegable (Buscar/Fuentes/Ajustes).
- **Sin EPG (no es error):** filas con «Sin guía» en la zona de timeline; panel con «Sin información de programa»; la celda del canal sigue siendo enfocable y OK reproduce. No se muestran iconos de error ni mensajes de alarma.

## W12 · Variante RTL de la guía (P-01)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  ┌──────────────────────────────────────────────────────────────────┬───────────────┬──────┐  │
│  │  ┌─────────────────────────────────┐  ┌────────────────────────┐ │ Favoritos     4│  ⌕   │  │
│  │  │ Programa de ejemplo B           │  │   VISTA PREVIA 16:9    │ │ Recientes     8│  ▣   │  │
│  │  │ A continuación · 21:30          │  │  256×144 dp · silencio │ │▌Todos los     │  ▤   │  │
│  │  │ ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ │  │                        │ │ canales     120│  ⚙   │  │
│  │  │ 18 % · 60 min · 20:30–21:30     │  │  (vídeo en vivo o      │ │ Cine Demo    12│      │  │
│  │  │ Programa de ejemplo A           │  │   tarjeta estática)    │ │ Deportes Demo 8│      │  │
│  │  │ Canal Demo 01 · 1               │  └────────────────────────┘ │ Música Demo   5│      │  │
│  │  └─────────────────────────────────┘                              │               │      │  │
│  │        22:00          21:30          21:00        20:41 · jue 24 dic               │      │  │
│  │  ┌──────────────────────────────────────────┬────────────────────┐ │               │      │  │
│  │  │ Prog. ejemplo B    │⟦Prog. ejemplo A⟧ │ 01 ▣ Canal Demo 01▶│ │               │      │  │
│  │  │ Prog. ejemplo D    │ Prog. ejemplo C  │ 02 ▣ Canal Demo 02 │ │               │      │  │
│  │  │                                Sin guía │ 03 ▣ Canal Demo 03 │ │               │      │  │
│  │  │ Prog. ejemplo F    │ Prog. ejemplo E  │ 04 ▣ Canal Demo 04 │ │               │      │  │
│  │  │ Prog. ejemplo H    │ Prog. ejemplo G  │ 05 ▣ Canal Demo 05 │ │               │      │  │
│  │  │ Prog. ejemplo J    │ Prog. ejemplo I  │ 06 ▣ Canal Demo 06 │ │               │      │  │
│  │  └──────────────────────────────────────────┴────────────────────┘ │               │      │  │
│  └──────────────────────────────────────────────────────────────────┴───────────────┴──────┘  │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Espejo:** rail y grupos a la **derecha**; columna de canal a la derecha de la rejilla; preview sobre la columna de canal; panel de información a la **izquierda** del preview; timeline a la izquierda de la columna de canal, con «ahora» junto al canal y el futuro avanzando hacia la **izquierda**; cabecera temporal espejada; hojas laterales a la izquierda; overlay de canales a la derecha; orden de botones y barras de progreso invertido (llenan desde `start`, que en RTL es la derecha).
- **D-pad:** Izquierda física mueve el foco hacia la izquierda visual (avanza en el tiempo dentro del timeline, o pasa de la columna de canal hacia el timeline); Derecha física lo mueve hacia la derecha visual (retrocede hacia «ahora», o pasa del timeline a la columna de canal, grupos y rail). Arriba/Abajo no cambian. El orden de TalkBack es `start`→`end` (derecha→izquierda).
- **Bidi:** las horas, rangos, números de canal y nombres latinos se aíslan para no reordenarse; los textos de ejemplo se muestran con caracteres latinos porque la traducción árabe/hebrea completa es Fase 4. Se prueba con RTL forzado y pseudo-localización desde Fase 1 (D-07, D-09).

## W13 · Menú contextual (C-01)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  GUÍA ATENUADA · el foco queda atrapado en el menú                    ┌──────────────────────┐ │
│                                                                       │ Canal Demo 01        │ │
│   01  ▣  Canal Demo 01   ⟦Prog. ejemplo A⟧  Prog. ejemplo B           │                      │ │
│   02  ▣  Canal Demo 02   Prog. ejemplo C    Prog. ejemplo D           │ ⟦Ver ahora⟧          │ │
│   03  ▣  Canal Demo 03   Sin guía                                     │  Ver detalle         │ │
│   04  ▣  Canal Demo 04   Prog. ejemplo E    Prog. ejemplo F           │  Añadir a favoritos  │ │
│   05  ▣  Canal Demo 05   Prog. ejemplo G    Prog. ejemplo H           │                      │ │
│   06  ▣  Canal Demo 06   Prog. ejemplo I    Prog. ejemplo J           │                      │ │
│                                                                       └──────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

Variante sobre una fuente en P-07 (mismo patrón, anclado a la derecha):

```text
┌──────────────────────────────────────┐
│ Xtream Demo                          │
│                                      │
│ ⟦Actualizar ahora⟧                   │
│  Editar                              │
│  Eliminar  (danger; abre W9)         │
└──────────────────────────────────────┘
```

- **Geometría:** menú de 272 dp de ancho (x 640–912, y 27), `bg.surface`, radio 12 dp, borde `border.subtle`, scrim `bg.scrim` (60 % sobre la app) o `overlay.media.dim` (80 % sobre vídeo), sombra discreta si la shell la necesita; título de contexto `type.heading` 24/32 (1–2 líneas); acciones de 48 dp mínimo con icono 24 dp + etiqueta 16/24 w500; «Eliminar» en `danger` y nunca se ejecuta sin confirmación (W9).
- **Foco:** inicial en la primera acción; Arriba/Abajo recorren acciones; OK activa y cierra (salvo «Eliminar», que abre W9); Izq./Der. no salen del menú; Back cierra y devuelve el foco al disparador; el fondo no recibe foco.
- **Disparadores:** Menú o long-press OK sobre canal/programa en la guía, fila del overlay de canales, resultado de búsqueda o fila de Fuentes. En Ajustes, Detalle, diálogos y editor no se abre: sus acciones ya son visibles.

## W14 · Carga (skeleton), spinner y toast (E-01, C-03)

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  ┌──────┬───────────────┬──────────────────────────────────────────────────────────────────┐  │
│  │ ▒▒▒  │ ▒▒▒▒▒▒▒  ▒▒  │  ┌────────────────────────┐  ┌───────────────────────────────┐   │  │
│  │ ▒▒▒  │ ▒▒▒▒▒▒▒  ▒▒  │  │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ │  │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ │   │  │
│  │ ▒▒▒  │ ▒▒▒▒▒▒▒  ▒▒  │  │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ │  │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ │   │  │
│  │ ▒▒▒  │ ▒▒▒▒▒▒▒  ▒▒  │  └────────────────────────┘  │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ │   │  │
│  │      │ ▒▒▒▒▒▒▒  ▒▒  │  ┌────────────────────┬────────────────────────────────────┐ │   │  │
│  │      │ ▒▒▒▒▒▒▒  ▒▒  │  │ ▒▒▒  ▒▒▒▒▒▒▒▒▒▒▒▒ │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ ▒▒▒▒▒▒▒▒▒▒▒▒ │ │   │  │
│  │      │               │  │ ▒▒▒  ▒▒▒▒▒▒▒▒▒▒▒▒ │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ ▒▒▒▒▒▒▒▒▒▒▒▒ │ │   │  │
│  │      │               │  │ ▒▒▒  ▒▒▒▒▒▒▒▒▒▒▒▒ │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ ▒▒▒▒▒▒▒▒▒▒▒▒ │ │   │  │
│  │      │               │  │ ▒▒▒  ▒▒▒▒▒▒▒▒▒▒▒▒ │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ ▒▒▒▒▒▒▒▒▒▒▒▒ │ │   │  │
│  │      │               │  │ ▒▒▒  ▒▒▒▒▒▒▒▒▒▒▒▒ │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ ▒▒▒▒▒▒▒▒▒▒▒▒ │ │   │  │
│  │      │               │  │ ▒▒▒  ▒▒▒▒▒▒▒▒▒▒▒▒ │ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ ▒▒▒▒▒▒▒▒▒▒▒▒ │ │   │  │
│  └──────┴───────────────┴──┴────────────────────┴────────────────────────────────────┘─┘  │  │
│                                                                                              │
│                 ┌──────────────────────────────────────────────────────┐                     │
│                 │ Fuente guardada. Actualizando…                       │  (toast, 4 s)       │
│                 └──────────────────────────────────────────────────────┘                     │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Skeleton:** aparece solo tras ~300 ms si no hay datos (evita parpadeo en cargas rápidas); imita la geometría final: rail (4 filas), preview `bg.inset`, panel (3 barras), 6 filas × 3 celdas. `skeleton.base`/`skeleton.highlight` son decorativos, sin texto, no enfocables y estáticos con movimiento reducido. Con contenido parcial, se muestran los datos disponibles y skeletons solo en las zonas que faltan.
- **Spinner:** para cargas indeterminadas (actualizar una fuente, guardar, sintonizar) se usa un spinner de 24 dp + texto («Actualizando…», «Cargando canal…») — nunca un icono girando sin texto. Con movimiento reducido: spinner estático + texto o barra determinada. Los estados de progreso se anuncian (polite) y no roban el foco.
- **Toast (C-03):** máx. 480 dp, `action.primary.fill` + `text.inverse`, radio 8 dp, 16 dp por encima del safe inferior; no enfocable, no roba foco, 4 s (6 s con acción/texto largo), live region; nunca tapa el foco ni una acción. Si requiere decisión, no es toast: es diálogo o banner.

## W15 · Textos largos y escalado 200 % (QA-TXT)

```text
Guía a 200 % (esquema; las filas crecen y se ven 4–5 en vez de 6; el timeline conserva su escala)

┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  ┌──────┬───────────────┬──────────────────────────────────────────────────────────────────┐  │
│  │  ⌕   │ Favoritos   4 │  ┌────────────────────────┐  ┌───────────────────────────────┐   │  │
│  │  ▣   │ Recientes   8 │  │  VISTA PREVIA  16:9    │  │ Canal Demo 01 · 1             │   │  │
│  │  ▤   │ Todos los     │  │  (sin cambios)         │  │ Programa de ejemplo con un    │   │  │
│  │  ⚙   │ canales    120│  └────────────────────────┘  │ título deliberadamente largo  │   │  │
│  │      │ Cine Demo   12│                              │ 20:30–21:30 · 18 %           │   │  │
│  │      │               │  jue, 24 dic · 20:41      21:00        21:30        22:00        │  │
│  │      │               │  ┌────────────────────┬──────────────────────────────────────────┐  │
│  │      │               │  │ 01 ▣ Canal Demo 01 │⟦Programa de ejemplo con un título…⟧ │  │
│  │      │               │  │                    │ 20:30–21:30 · Programa de ejemplo B  │  │
│  │      │               │  │ 02 ▣ Canal Demo 02 │ Programa de ejemplo C │ Prog. ej. D    │  │
│  │      │               │  │    … (2 líneas)    │                                      │  │
│  │      │               │  └────────────────────┴──────────────────────────────────────────┘  │
│  └──────┴───────────────┴──────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────────────────────────────┘

Diálogo a 200 % (botones apilados, nunca elididos):

        ╔══════════════════════════════════════════════════════════╗
        ║ ¿Eliminar «Xtream Demo»?                                 ║
        ║ Se borrarán sus canales, su guía y los favoritos e       ║
        ║ historial asociados en este dispositivo. Esta acción no  ║
        ║ se puede deshacer.                                       ║
        ║                                                          ║
        ║ ⟦ Cancelar (ancho completo) ⟧                            ║
        ║ ( Eliminar fuente (ancho completo) )                     ║
        ╚══════════════════════════════════════════════════════════╝
```

- **Reglas:** nombres de canal/programa a 2 líneas como máximo con elipsis + texto completo en panel/detalle/TalkBack; horas y rangos nunca se elipsan; acciones nunca se elipsan; `type.display` se acota a 1.3×; el resto escala hasta 2.0×. Las filas, celdas, botones y diálogos usan `min-height` y crecen; la guía baja a 4–5 filas visibles; hojas, panel de información y editor hacen scroll; el HUD puede pasar a dos filas; los botones de diálogo se apilan a `fontScale ≥ 1.5`. Nada esencial se oculta.

## Matriz de estados y copy (resumen operativo)

Copy de ejemplo propio (español; el inglés se redacta con el mismo significado y longitud, sin copiar de la referencia). Las cadenas definitivas viven en recursos; aquí se fija intención y jerarquía.

| Pantalla | Carga | Vacío | Error | Offline |
|---|---|---|---|---|
| Guía (P-01) | Skeleton: rail (4 filas), preview `bg.inset`, panel (3 barras), 6 filas × 3 celdas. Se muestra tras ~300 ms. | Sin fuentes → W10. Grupo vacío: «Este grupo no tiene canales» + «Ver todos los canales». Sin EPG: «Sin guía» / «Sin información de programa». | Sin datos: W11-A («No se pudo cargar la guía» + «Reintentar» / «Ir a Fuentes»). Con caché: estado en rail + toast; detalle en Fuentes. | Con caché: rail «Sin conexión» + toast. Sin datos: W11-A con `WifiSlash` y «Sin conexión». |
| Overlay de canales (P-03) | Skeleton de 5 filas; cabecera visible. | «Este grupo no tiene canales» + «Ver todos los canales». | «No se pudieron cargar los canales» + «Reintentar». | «Sin conexión» + «Reintentar». |
| Reproductor (P-04) | «Cargando canal…»; a los 5 s «El canal tarda en responder…». | Sin EPG: «Sin información de programa» (no vacío de vídeo). | W11-D: «No se puede reproducir este canal» + «Reintentar» / «Siguiente canal» / «Volver a la guía». | «Sin conexión a internet» + «Reintentar» / «Volver a la guía». |
| Detalle (P-05) | «Cargando descripción…» si aplica. | «Sin descripción disponible». | — | — |
| Búsqueda (P-06) | Skeleton de 4 filas + «Buscando…». | Sin consulta: recientes + «Busca un canal o un programa». Sin resultados: «No hay resultados para “…”» + «Borrar búsqueda». | «No se pudo buscar. Inténtalo de nuevo.» + «Reintentar» (solo si falla el índice local). | Aviso no bloqueante «Sin conexión: se busca en los datos guardados»; resultados locales disponibles; sin pantalla de error de red. |
| Fuentes (P-07) | Skeleton de 2 tarjetas. | W10 (sin fuentes). | Banner + «Reintentar»: «No se pudo actualizar “Xtream Demo”. Comprueba tu conexión o la dirección de la fuente.»; fila «Error al actualizar». | Banner: «Sin conexión. Se muestran los datos guardados.» + «Reintentar»; fila «Última correcta: …». |
| Editor (P-08) | «Guardando…» en el botón; sin doble envío. | — | Inline por campo: «Escribe una URL válida que empiece por http:// o https://.»; «El nombre no puede estar vacío.»; «Revisa el usuario y la contraseña.»; error de guardado sin perder lo escrito. | «Sin conexión. Puedes guardar la fuente y actualizarla cuando vuelvas a tener red.» (si la validación local pasa). |
| Ajustes (P-09) / Licencias (P-10) | — | — | — | — |

**Reglas de textos largos y 200 %:** nombres de canal/programa a 2 líneas con elipsis + texto completo en panel/detalle/TalkBack; acciones nunca se elipsan; horas y rangos nunca se elipsan; errores y descripciones hacen wrap; en RTL, todo se espeja; en 2.0×, filas crecen, el panel y las hojas hacen scroll, los botones de diálogo se apilan y las acciones del HUD pasan a dos filas o iconos con etiqueta accesible.

## Foco por pantalla (resumen)

| Pantalla | Foco inicial | Memoria al volver | Back |
|---|---|---|---|
| P-01 Guía | Programa actual del canal actual (o celda del canal; o primer canal). | Grupo, scroll y celda por ID; si desaparece, vecino más cercano. | En rail: vuelve a la rejilla. En rejilla: sale de la app. |
| P-02 Primer arranque | «Añadir fuente». | — | Sale de la app. |
| P-03 Overlay canales | Canal actual (o primero). | Al cerrar, al disparador (HUD «Canales» o vídeo). | Cierra el overlay. |
| P-04 Reproductor | Sin foco; con HUD, «Canales». | HUD oculto tras cerrar; canal actual actualizado en la guía. | Oculta HUD; si ya está oculto, vuelve a la pantalla anterior. |
| P-05 Detalle | Acción primaria. | Al cerrar, al disparador. | Cierra la hoja. |
| P-06 Búsqueda | Campo de búsqueda. | Consulta y foco al volver del detalle/reproductor. | Cierra IME; después vuelve al origen. |
| P-07 Fuentes | Primera fuente (o «Añadir fuente»). | Fila guardada tras editar/crear. | Vuelve a la pantalla anterior. |
| P-08 Editor | Tipo (nuevo) o Nombre (edición). | — | IME → confirmar descarte → Fuentes. |
| P-09 Ajustes | Primera fila. | Al cerrar, al icono «Ajustes» del rail. | Cierra la hoja. |
| P-10 Licencias | Contenedor desplazable. | Al volver, a «Licencias de código abierto». | Vuelve a Ajustes. |
| C-01 Menú contextual | Primera acción. | Al cerrar, al disparador. | Cierra el menú. |
| C-02 Diálogo | Opción segura. | Al cerrar, al disparador. | Cancela. |

## Semilla sintética para QA y capturas

Todos los wireframes y las pruebas de Fase 1 usan datos inventados; nunca la lista real del owner ni los canales que aparecen en las capturas de referencia.

- **Fuentes:** «Lista Demo» (M3U, `https://lista.demo.invalid/index.m3u`, 120 canales, EPG `https://epg.demo.invalid/xmltv.xml`); «Xtream Demo» (Xtream, `https://xtream.demo.invalid:8443`, usuario `usuario-demo`, contraseña ficticia, 40 canales, sin EPG). Todas las URLs usan `.invalid`.
- **Canales:** `Canal Demo 01` … `Canal Demo 06` (y hasta 3.000 canales generados `Canal Demo 0001…3000` para AG-004/AG-009); grupos `Favoritos` (vacío o 4), `Recientes`, `Todos los canales`, `Cine Demo` (12), `Deportes Demo` (8), `Música Demo` (5), y un grupo vacío `Grupo Vacío`.
- **Programas:** títulos `Programa de ejemplo A`…`J`, más variantes largas (`Programa de ejemplo con un título deliberadamente largo para probar el truncado y el texto completo`) y cortas; duraciones de 5/15/30/45/60/90/120 min; descripción larga de 2–3 párrafos; EPG ausente en «Xtream Demo» y en algunos canales de «Lista Demo».
- **Estados inducidos:** fuente inaccesible (`https://caida.demo.invalid/…`), contraseña incorrecta (ficticia), EPG vacío, grupo vacío, búsqueda sin resultados (`zzzz`), texto largo en todos los campos, `fontScale` 1.0/1.3/1.5/2.0, RTL forzado y pseudo-locale.
- **Capturas:** solo de TiviRust con estos datos, sin bandeja de notificaciones con datos personales, sin URLs completas ni credenciales; las de TiviMate para comparar van en local o adjuntas al PR, nunca en `docs/`.
