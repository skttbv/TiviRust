# Especificación visual

**Estado:** borrador de trabajo · Fase 0 · **Última revisión:** 2026-12-24

**Objetivo:** conseguir una experiencia visual de **alta fidelidad, casi 1:1** con la de TiviMate en composición, densidad, foco, movimiento y pulido, con **diseño, marca, textos, iconografía y assets propios**. La referencia visual es TiviMate: se consulta y se mide; no es un port de recursos ajenos ni una copia literal píxel a píxel.

- Decisión y límites legales: [ADR-0004](adr/0004-visual-parity-and-open-assets.md).
- Acceso a la referencia y clean-room de expresión: [ADR-0005](adr/0005-tivimate-as-primary-reference.md) y [tivimate-reference.md](tivimate-reference.md).
- Reglas de procedencia: [clean-room.md](clean-room.md).
- Tarea para completar esta spec: **AG-008** en [docs/agents/backlog.md](agents/backlog.md).
- Este documento es un contrato vivo: si una decisión visual cambia, se actualiza aquí y en el PR que la implementa.

## 1. Norte

La experiencia tiene que sentirse como un producto de TV maduro, no como una app móvil estirada:

- **La referencia es TiviMate.** Antes de diseñar una pantalla, un estado o una interacción, revisa cómo lo resuelve TiviMate y toma como referencia su comportamiento y acabado; las diferencias se justifican sin reinventar por gusto.
- **La guía manda.** La pantalla principal es una guía útil: qué se emite ahora, qué viene después, preview del canal y detalle del programa.
- **El mando es la interfaz principal.** El foco siempre se ve, se mueve con previsibilidad y no se pierde al recargar, cambiar de grupo o volver atrás.
- **Densidad de TV.** Más información que en un móvil, sin apretar: filas compactas, tipografía legible a distancia de sofá, superficies oscuras con contraste suficiente.
- **Rápido se siente mejor.** Transiciones cortas, sin animaciones decorativas que hagan esperar; el foco responde antes que el ojo.
- **Identidad propia.** Misma sensación de calidad, no la misma marca: logo, icono, textos, iconografía, ilustraciones y animaciones son nuestros. La identidad propia es de expresión, no una excusa para reinterpretar la experiencia.

## 2. Referencias permitidas y prohibidas

**La referencia visual es TiviMate.** Se puede consultar en la app, en su material de trabajo (APK mod y decompilados), en capturas de referencia y en documentación pública. El procedimiento completo está en [tivimate-reference.md](tivimate-reference.md).

**Permitido como referencia:** consultar la app, el APK mod y los decompilados para obtener información; medir composición, jerarquía, paleta, dimensiones, radios, tipografía, timing y estados; usar capturas de TiviMate para comparar; apoyarse en comportamiento observable, descripciones del owner, principios de diseño 10-foot, estándares de Android TV/Media3 y capturas de TiviRust del prototipo.

**Prohibido:** copiar o incorporar como assets archivos de layout, iconos, ilustraciones, fuentes, textos, traducciones, animaciones, logo, icono de app, paquete o capturas de TiviMate; usar recursos del APK como assets; leer informes internos o análisis de costes del owner; o versionar capturas de TiviMate en `docs/`. Las capturas de referencia pueden guardarse en `local/reference/tivimate/screenshots/` (ignorado por Git) o adjuntarse al PR; las capturas de TiviRust con datos sintéticos son las que se publican. Si falta acceso a la referencia, pídelo al owner; no la inventes.

## 3. Tokens de arranque

> Los valores de esta sección son **propuestas iniciales para empezar a prototipar**. AG-008 los contrasta con TiviMate y con pruebas en TV, y los ajusta para maximizar la fidelidad visual con tokens propios. No se aceptan como definitivos sin revisión visual.

### 3.1 Color

| Token | Valor inicial | Uso |
|---|---|---|
| `bg.base` | `#0B0D10` | Fondo global de la app |
| `bg.surface` | `#14181D` | Tarjetas, paneles y filas |
| `bg.raised` | `#1C222A` | Panel de información, overlays, menús |
| `bg.focus` | `#263244` | Relleno de foco/selección |
| `stroke.subtle` | `#2B333D` | Separadores y bordes |
| `text.primary` | `#F4F6F8` | Títulos, nombres de canal |
| `text.secondary` | `#AAB4BF` | Descripciones, metadatos |
| `text.disabled` | `#6B7480` | Contenido no disponible |
| `accent` | `#3B82F6` | Acento de marca, enlaces, indicadores activos |
| `focus.ring` | `#FFFFFF` | Anillo/indicador de foco; debe ser visible sobre cualquier fondo |
| `danger` | `#F87171` | Errores destructivos, eliminación |
| `success` | `#34D399` | Confirmaciones y estados positivos |
| `warning` | `#FBBF24` | Avisos y advertencias |

Reglas: tema oscuro por defecto; no usar color como único portador de estado; contraste de texto ≥ 4.5:1 y foco visible ≥ 3:1 contra fondos adyacentes; comprobar en paneles de distinto brillo. Evitar negros puros y blancos puros en superficies grandes.

### 3.2 Tipografía

- **Familia:** Roboto (OFL-1.1), con fallbacks Noto Sans Arabic/Hebrew/Georgian/SC (OFL-1.1) o fuente del sistema para scripts no cubiertos.
- **Pesos:** Regular (400), Medium (500), Bold (700). Usar Medium para foco/énfasis cuando corresponda.
- **Escala inicial (sp):**

| Token | Tamaño / interlineado | Uso |
|---|---|---|
| `type.display` | 44 / 52 | Reloj, títulos de pantalla completa |
| `type.title` | 32 / 40 | Títulos de vista, nombre de canal destacado |
| `type.heading` | 24 / 32 | Encabezados de panel, nombre de programa |
| `type.body` | 20 / 28 | Texto general, listas |
| `type.caption` | 16 / 24 | Metadatos, horas, ayudas |
| `type.micro` | 14 / 20 | Etiquetas auxiliares; nunca texto esencial |

Los tamaños son un punto de partida: validar a 2–3 m, con 1080p/4K, overscan y textos largos en los 32 idiomas. Nada de texto crítico por debajo de `type.caption`; evitar mayúsculas sostenidas.

### 3.3 Espaciado, forma y densidad

- Escala de espaciado: 4, 8, 12, 16, 24, 32, 48 dp.
- Safe area inicial: 48 dp horizontales y 24 dp verticales; respetar overscan y permitir ajuste de márgenes de pantalla en ajustes (como cualquier app TV madura).
- Radio: 4 dp para filas/controles pequeños, 8 dp para tarjetas, 12 dp para paneles grandes.
- Fila de guía: **64 dp** de alto como punto de partida; columna de canal ~320 dp; ancho de hora ~360 dp; panel de información ~360 dp; preview 16:9. Validar con 3.000 canales y 50.000 programas.
- Bordes de 1 dp; evitar sombras costosas; usar superficies y separación para jerarquía.

### 3.4 Iconografía

- **Phosphor Icons (MIT)**: elegir un set consistente (Regular/Fill o Bold) y no mezclar familias; tamaños de 24/28/32 dp según contexto. **Material Symbols (Apache-2.0)** es la alternativa abierta aprobada en [ADR-0004](adr/0004-visual-parity-and-open-assets.md) si el spike visual lo justifica. Los iconos deben tener etiqueta o texto accesible cuando no sean obvios.
- **Iconos de acción** (favorito, reproducir, grabar, ajustes, búsqueda, filtros) con estado normal y activo; en RTL, espejar los direccionales (flechas, atrás) y no los que representan objetos.
- **Marca:** logo, icono de app, banner de TV, splash e ilustraciones son propios. Phosphor no sustituye a la marca.
- Nada de iconos de TiviMate incorporados como assets.

### 3.5 Movimiento

- Respuesta de foco **inmediata** (objetivo: ≤120 ms percibidos); transiciones de panel ~180 ms; cambios de pantalla ~220 ms. Son puntos de partida: AG-008 los contrasta con la referencia y los ajusta con medición, y se aplican de forma consistente.
- Easing suave, sin rebotes ni overshoot en navegación TV; no animar propiedades que provoquen jank en TV de gama media.
- Respetar la escala de animación del sistema y ofrecer una opción de movimiento reducido si aporta valor. Las animaciones nunca bloquean la entrada del usuario.
- Evitar animaciones largas al cargar datos; usar skeleton/shimmer solo si no compite con el foco.

## 4. Inventario de pantallas

Cada pantalla debe cubrir: estado normal, carga, vacío, error, foco, selección, offline y textos largos. La spec detallada de layout de cada una se completa en AG-008.

| Pantalla | Qué debe transmitir | Notas de layout/foco |
|---|---|---|
| **Guía (home)** | Es el centro del producto; densa pero legible | Preview + info del programa + filas de canal y timeline; foco inicial en el canal/programa actual; scroll horizontal por tiempo y vertical por canales |
| **Lista de canales / overlay** | Cambio rápido sin salir del vídeo | Overlay sobre el reproductor; conserva foco al abrir/cerrar; filtros por grupo; búsqueda accesible con mando |
| **Reproductor a pantalla completa** | Vídeo primero, controles discretos | Controles que aparecen con OK/Menu y se ocultan solos; barra de zapping/estado; audio/subtítulos; PiP si está soportado |
| **Detalle de programa** | Contexto sin secuestrar la reproducción | Título, horario, descripción, acciones (ver, recordar, grabar cuando aplique); volver a la guía conserva foco |
| **Búsqueda** | Encontrar canal/programa en pocos pasos | Teclado TV; historial local; resultados agrupados; foco claro; sin teclado táctil |
| **Fuentes / listas** | Estado y salud de cada fuente | Nombre, tipo, última actualización, errores accionables; acciones de refresco/edición |
| **Editor de fuente / EPG** | Configuración sin errores de red | Campos, validación, credenciales ocultas; confirmaciones claras |
| **Ajustes** | Control y transparencia | Grupos claros; foco estable; salida con Back; no mostrar URLs completas con credenciales |
| **Diálogos y confirmaciones** | Decisión sin ambigüedad | Acción por defecto segura; foco en la opción más segura; botones claros; no usar diálogos para todo |
| **Estados vacíos / error / offline** | Explicar qué pasa y qué hacer | Mensaje accionable; reintento; no bloquear la navegación; no mostrar stack traces |
| **VOD / series** *(fase 2)* | Catálogo rico sin perder la identidad | Pósters, detalle, temporadas/episodios, continuar viendo; mismas reglas de foco/densidad |
| **Grabaciones / DVR** *(fase 3)* | Confianza y control | Estado de la grabación, conflicto, espacio, acciones; no prometer lo que Android no garantiza |
| **Parental / PIN** *(fase 2)* | Seguridad clara sin frustrar | PIN con mando, mensajes de error, recuperación; no mostrar información protegida |

## 5. Foco y entrada

- El foco debe ser **siempre visible**: anillo/indicador + cambio de superficie, no solo color; comprobar sobre fondos oscuros, claros y vídeo.
- **Recorrido D-pad predecible:** izquierda/derecha dentro de una fila o timeline, arriba/abajo entre filas; no saltos inesperados; los controles ocultos se alcanzan con OK/Menu.
- **Foco inicial:** al abrir la guía, el canal actual (o el primero visible) y el programa actual; al volver de un diálogo, al elemento que lo abrió; al cambiar de grupo, el primer canal visible.
- **Memoria de foco:** al volver de detalle/búsqueda/ajustes, restaurar el foco; si el elemento ya no existe, caer al vecino más cercano.
- **Back:** comportarse como en Android TV: cierra overlay/diálogo, vuelve a la pantalla anterior, y solo sale de la app cuando corresponde; no atrapar al usuario.
- **Long-press / Menu:** acciones contextuales (favoritos, opciones de canal, reordenar, etc.) con feedback; documentar el mapa de botones.
- **Accesibilidad:** TalkBack con etiquetas útiles; tamaños de texto configurables; contraste; no depender solo del color; foco visible; compatibilidad con teclados/remotos estándar.

## 6. Movimiento y rendimiento

- Objetivo de fluidez: 60 fps percibidos en scroll y foco sobre 3.000 canales/50.000 programas en una TV de gama media; medir con el harness de AG-004 y AG-002.
- Las transiciones de foco no deben encolarse ni retrasar la entrada; evitar recomposiciones/repintados innecesarios; usar listas virtualizadas y carga bajo demanda.
- Nada de animaciones de varios cientos de ms que bloqueen el zapping; la respuesta al mando manda.
- QA de rendimiento: tiempo de arranque, tiempo hasta primer frame, cambio de canal, scroll de guía, apertura de overlay, cambio de tema/idioma. Registrar dispositivo, build y medición.

## 7. QA visual

### Matriz mínima

- Android TV 1080p y 4K (emulador y al menos una TV real), con overscan/márgenes activados.
- TV de gama media/baja (Amlogic o similar) y `arm64-v8a` / `armeabi-v7a` cuando aplique.
- 32 idiomas, incluyendo RTL (árabe/hebreo), textos largos y traducciones incompletas.
- Estados: carga, vacío, error de red, fuente expirada, sin EPG, offline, reproduciendo, grabando.
- Accesibilidad: TalkBack, escalado de texto, contraste, foco visible, mando físico.

### Cómo se revisa

1. Revisar contra esta spec, contra TiviMate y contra la lista de criterios de aceptación de la tarea.
2. Comparación lado a lado con TiviMate (app en marcha o capturas de referencia) usando datos sintéticos; el objetivo es parecido perceptual a distancia de sofá, no un píxel diff cero. Las capturas de TiviMate son referencia local o adjunta al PR, no se versionan en `docs/`.
3. Guardar capturas de TiviRust con datos sintéticos, sin rutas, tokens ni usuarios; enlazarlas en el PR/issue.
4. Registrar diferencias intencionadas (marca, iconos, tipografía, copy, restricciones de plataforma o decisiones del owner) y defectos conocidos. Una diferencia no explicada es un defecto; un defecto visual no se cierra como «estética» si rompe foco, legibilidad o accesibilidad.

## 8. Decisiones abiertas (AG-008)

- [ ] Valores definitivos de paleta y contraste, contrastados con TiviMate y revisados en TV real.
- [ ] Medidas definitivas: fila, columnas, preview, panel de información, safe area, tamaños tipográficos.
- [ ] Mapa concreto de iconos Phosphor por acción y estados; juego de iconos propio para marca.
- [ ] Timings/easing definitivos y política de movimiento reducido.
- [ ] Inventario de pantallas y estados de Fase 1–3 recreado a partir de la referencia TiviMate, con wireframes y assets propios.
- [ ] Matriz de desviaciones intencionadas respecto a TiviMate, revisada por el owner.
- [ ] Revisión del owner y del abogado de PI sobre la comparación visual/trade dress antes de la primera release pública.
- [ ] Prueba de legibilidad a 2–3 m y con diferentes tamaños de pantalla.

## 9. Relación con otras decisiones

- [ADR-0004](adr/0004-visual-parity-and-open-assets.md): objetivo de alta fidelidad, assets propios, licencias y límites.
- [ADR-0005](adr/0005-tivimate-as-primary-reference.md): TiviMate como referencia principal, APK/decompilados y clean-room de expresión.
- [tivimate-reference.md](tivimate-reference.md): fuentes permitidas, método de trabajo y evidencia de paridad.
- [ADR-0002](adr/0002-ui-shell-spike.md): la shell de UI aún no está decidida; esta spec no la elige.
- [docs/clean-room.md](clean-room.md): reglas de procedencia y material prohibido.
- [docs/agents/backlog.md](agents/backlog.md): AG-008 (spec/tokens) y AG-004 (guía a escala).
