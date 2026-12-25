# Brief de producto

**Estado:** documento vivo · Fase 0

**Última revisión:** 2026-12-25

## En una frase

**TiviRust es un reproductor IPTV para Android TV, local-first y gratuito, con una guía rápida y cómoda con el mando como centro de la experiencia.** Es una reescritura casi 1:1 de TiviMate en Rust, con expresión propia; TiviMate es la referencia principal.

## Problema

Ver IPTV en el salón suele significar lidiar con listas M3U enormes, guías EPG que no cuadran, menús pensados para ratón, zapping lento y apps que mezclan el reproductor con cuentas, anuncios o servicios que no se necesitan. En una TV, cada paso de más se nota: el usuario quiere abrir la guía, encontrar algo y verlo sin pelear con la interfaz.

TiviRust ataca ese problema con un producto **TV-first**, sin backend propio y con la guía como pantalla principal. El usuario aporta sus propias fuentes legales; el proyecto no vende ni distribuye contenido.

## Para quién

- Personas que ya tienen una lista M3U/M3U8 o una fuente Xtream legal y quieren una experiencia de televisión cómoda en Android TV.
- Usuarios que valoran privacidad y control: sin cuenta, sin publicidad y sin telemetría.
- Colaboradores que quieren un cliente IPTV moderno con núcleo Rust y una arquitectura limpia.

**No es para:** quien busque contenido incluido, listas «gratis», DRM circumvention, cuentas compartidas o un clon píxel a píxel de otro producto.

## Principios de producto

1. **La guía manda.** Abrir la app debe llevar a una guía útil: ahora y después, filtros, detalle de programa y acceso inmediato al directo.
2. **El mando es la interfaz principal.** Todo se opera con D-pad. El foco es siempre visible, predecible y no se pierde al cambiar de vista, cargar datos o volver atrás.
3. **Diez pies, no un móvil estirado.** Tipografía, contraste, densidad y objetivos de foco se diseñan para verse a distancia y para una TV de gama media.
4. **Rápido de verdad.** Miles de canales y decenas de miles de programas no pueden convertir la guía en una presentación de diapositivas. El rendimiento se mide en dispositivos reales desde el PoC.
5. **Local-first y privacidad por defecto.** Sin cuenta, activación, billing, nube propia ni telemetría. Las credenciales se protegen en el dispositivo y no se escriben en logs.
6. **Rust-first, no Rust-only.** El valor de producto se concentra en Rust; Android y el motor de vídeo se apoyan en las APIs y Media3 que ya funcionan en TV.
7. **TiviMate como referencia y expresión propia.** Tomamos su app y su material de trabajo como referencia para reproducir comportamiento y acabado; la implementación, los assets, el copy y la marca son propios. Clean-room de expresión: la referencia se consulta, su expresión no se copia (véase [`tivimate-reference.md`](tivimate-reference.md)).
8. **Accesible y predecible.** Navegación clara, foco consistente, textos legibles, estados de carga y error comprensibles y soporte de controles estándar de TV.
9. **Alta fidelidad visual.** El acabado importa: composición, densidad, foco, movimiento y QA visual buscan un parecido perceptual casi 1:1 con TiviMate, medido y contrastado con la referencia, siempre con diseño e identidad propios. Véanse [`visual-spec.md`](visual-spec.md) y [ADR-0004](adr/0004-visual-parity-and-open-assets.md).

## Alcance del MVP

El MVP busca demostrar el núcleo diario: **importar, encontrar y ver**. No intenta cubrir toda la superficie de un cliente maduro.

### Debe incluir

| Bloque | Incluido en el MVP |
|---|---|
| **Fuentes** | Importar listas M3U/M3U8 y fuentes Xtream; refresco manual y programado; gestión básica de fuentes. |
| **EPG** | Importar XMLTV, asignarlo a una fuente, entender zonas horarias y mostrar la guía. |
| **Directo** | Reproducción de directo con Media3 (HLS, MPEG-TS y DASH), zapping, canal anterior y selección básica de audio/subtítulos. |
| **Guía y biblioteca** | Guía temporal con detalle de programa, favoritos, historial/recientes, grupos, filtros y búsqueda de canales. |
| **Experiencia TV** | Interfaz 10-foot con navegación completa por D-pad, estados de carga/vacío/error y ajustes básicos. |
| **Idiomas** | Español e inglés. |
| **Plataforma** | Android TV 9–15; APK por ABI para `arm64-v8a` y `armeabi-v7a`. |
| **Privacidad** | Datos y credenciales en el dispositivo; sin cuentas, telemetría ni publicidad. |

### Fuera del MVP (fases posteriores)

- VOD y series por temporadas y episodios.
- Catch-up, grabación (grabar ahora y DVR programado/recurrente), timeshift y recordatorios.
- PiP, multiview, control parental y backup/restauración.
- Stalker Portal, fuentes locales avanzadas e importación de backups de terceros.
- Trakt, OpenSubtitles, SMB, voz, cast y reproductor externo.
- Android 7–8, móvil/tablet, 32 idiomas y el resto de pulido de paridad.
- Alta fidelidad visual (Fase 5): sistema de diseño, layouts, foco, movimiento y QA visual.

### Nunca por diseño

- Cuenta de TiviRust, activación de dispositivos, billing o paywall.
- Google Drive, sincronización en nube o backend operado por el proyecto.
- Telemetría, analítica o publicidad no consentida.
- Contenido, listas o credenciales incluidas en el repositorio.
- Bypass de licencias, anti-tamper, DRM circumvention o reutilización de marcas y recursos ajenos.
- Un port literal de código o un clon visual píxel a píxel. La reescritura con expresión propia sí es el objetivo: alta fidelidad visual con diseño y assets propios, no copiando archivos ajenos.

## Criterios de éxito del MVP

- Una persona puede instalar la app, importar su lista y su EPG, encontrar un canal, verlo y volver a la guía **sin tocar un teclado**.
- La guía sigue siendo utilizable con D-pad con el escenario de referencia de **3.000 canales y 50.000 programas**.
- La reproducción en directo aguanta una sesión de una hora en la matriz de referencia del PoC y se recupera de cortes razonables sin cerrar la app.
- Favoritos, historial, búsqueda y ajustes sobreviven a un reinicio.
- La app no envía datos a servidores del proyecto y no registra URLs con credenciales.
- Existe una build reproducible para las dos ABI objetivo, con licencias revisadas y SBOM.

Los umbrales concretos de rendimiento y reproducción, junto con los criterios de *go/no-go* de Fase 0, se detallan en la [hoja de ruta](roadmap.md).

## Decisiones y estado

| Decisión | Estado | Dónde se documenta |
|---|---|---|
| Shell de UI: NSH (Rust) o Compose for TV (Kotlin) | **Decidida para Fase 1**: Compose for TV; aceptación condicionada a validación en TV real pendiente | [ADR-0002](adr/0002-ui-shell-spike.md) |
| Frontera Rust↔Kotlin: JNI o UniFFI | **ADR-0007 aceptado** (2026-12-25): UniFFI como mecanismo principal y JNI manual como escape acotado; no implementado en producto | [ADR-0007](adr/0007-ffi-boundary.md) |
| Motor SQLite y cifrado de credenciales | **ADR-0006 aceptado** (2026-12-25); implementación en Fase 1 | [ADR-0006](adr/0006-persistence-and-credentials.md) |
| Identidad estable de canales entre refrescos | **ADR-0006 aceptado** (2026-12-25); implementación en Fase 1 | [ADR-0006](adr/0006-persistence-and-credentials.md) |
| SDK mínimo/máximo y estrategia de release | **Parcial**: Android 9–15 en el MVP; versiones de producto por fijar | [Hoja de ruta](roadmap.md) · Fase 1 |
| Marca definitiva y nombre de paquete | **Pendiente** (VIS-05); antes de la primera release | [Decisiones de la ola 2](decisions/2026-12-25-wave-2.md) |
| Tokens visuales y medidas definitivas | **Spec aprobada para Fase 1** (D-01…D-13); validación en TV real pendiente | [Especificación visual](visual-spec.md) · [Decisiones de la ola 2](decisions/2026-12-25-wave-2.md) |

## Documentos relacionados

- [Arquitectura](architecture.md)
- [Hoja de ruta](roadmap.md)
- [Clean-room](clean-room.md)
- [TiviMate como referencia](tivimate-reference.md)
- [Especificación visual](visual-spec.md)
- [ADR-0004: alta fidelidad visual y assets abiertos](adr/0004-visual-parity-and-open-assets.md)
- [ADR-0005: TiviMate como referencia](adr/0005-tivimate-as-primary-reference.md)
- [ADR-0001: Rust-first y host Android](adr/0001-rust-first-android-host.md)
- [ADR-0003: licencia](adr/0003-license.md)
- [Plan de Fase 1](plans/phase-1.md)
- [Protocolo de validación en TV real](plans/tv-real-validation.md)
- [Decisiones del owner — continuación de Fase 0 (2026-12-25)](decisions/2026-12-25-continuacion-fase-0.md)
- [Decisiones del owner — ola 2 (2026-12-25)](decisions/2026-12-25-wave-2.md)
