# Hoja de ruta

**Estado:** Fase 0 en curso · **Última revisión:** 2026-12-24

La hoja de ruta ordena el trabajo por **fases con criterios de salida**, no por fechas prometidas. Las duraciones son estimaciones de orden de magnitud y dependen del equipo, de los dispositivos de prueba y de los proveedores con los que se valide.

| Fase | Objetivo | Estimación indicativa | Estado |
|---|---|---|---|
| **0 · Fundaciones y PoC** | Base reproducible y stack validado antes de construir el producto | 2–4 semanas | **En curso** |
| **1 · MVP publicable** | Núcleo diario: importar, encontrar y ver | 4–6 meses | Planificado |
| **2 · v1 recortada** | Producto público con personalidad propia | 5–8 meses más | Planificado |
| **3 · v1 núcleo** | DVR fiable, timeshift e integraciones principales | 4–6 meses más | Planificado |
| **4 · Casi 1:1 funcional** | Cobertura amplia sin cuenta, billing ni nube | 3–7 meses más | Exploratorio |
| **5 · Casi 1:1 visual** | Alta fidelidad visual con identidad propia, foco, movimiento y QA | 3–6 meses más | Exploratorio |

Estas cifras no son un compromiso ni una oferta. Cada fase empieza solo si se cumplen los criterios de salida de la anterior.

**TiviMate es la referencia en todas las fases**: su app y material de trabajo se consultan para obtener información y contrastar comportamiento y acabado. El objetivo es una reescritura casi 1:1 en Rust con expresión propia; el método está en [`tivimate-reference.md`](tivimate-reference.md).

## Fase 0 · Fundaciones y PoC

**Objetivo:** validar el stack y el alcance antes de invertir en la app completa. Si el núcleo falla —reproducción estable, EPG, D-pad—, se cambia de enfoque antes de abrir la v1.

### Trabajo de base

- [x] Repositorio, licencia GPL-3.0-or-later, DCO, código de conducta y política de seguridad.
- [x] Arquitectura inicial, brief de producto, clean-room y guía de desarrollo.
- [x] Workspace Rust, `tivirust-core` y primer adaptador `tivirust-m3u` con tests y fixtures sintéticos.
- [x] CI de formato, Clippy, tests y rustdoc; plantillas de issues/PR y Dependabot.
- [x] Operación con agentes: `AGENTS.md`, workflow, roles, backlog, estado y comprobación de documentación.
- [x] TiviMate como referencia: APK mod y decompilados consultables, clean-room de expresión y guía operativa ([ADR-0005](adr/0005-tivimate-as-primary-reference.md)).
- [ ] Completar el backlog de Fase 0 en Issues y cerrar las decisiones abiertas.

### PoC que hay que completar

1. **Shell de UI.** Evaluar NSH (Rust) frente a Jetpack Compose for TV (Kotlin) con D-pad, foco, listas grandes, accesibilidad y una TV real. La decisión se registra en [ADR-0002](adr/0002-ui-shell-spike.md); no se elige por intuición.
2. **Reproducción.** Probar 20 streams representativos —HLS, TS progresivo, VOD y catch-up; 1080p/4K; audio y subtítulos— con Media3. Medir tiempo hasta el primer frame, frames perdidos, memoria, CPU y estabilidad durante una hora.
3. **Guía y EPG.** Renderizar una guía con 3.000 canales y 50.000 programas de prueba con navegación D-pad fluida, foco estable y zapping desde la guía.
4. **Grabación y PiP, si siguen siendo Must.** Validar grabar ahora y una grabación programada que sobreviva a Doze y reinicio; medir el porcentaje de grabaciones que arrancan y terminan. Probar PiP con Home en una TV real; si no es viable, aceptar multiview como alternativa o declararlo no-go.
5. **Empaquetado.** Conseguir una build reproducible y un APK por ABI, con la integración Rust↔Kotlin y el host Android mínimos.
6. **Cumplimiento y alcance.** Revisar licencias y generar SBOM; fijar Must/Should/Won't del MVP y el presupuesto cerrado de la siguiente fase.
7. **Spec visual.** Completar [`visual-spec.md`](visual-spec.md) con tokens, layouts, foco, movimiento e inventario de pantallas, contrastados con TiviMate (app y material de trabajo); validar con el owner y con una TV real. La alta fidelidad visual es objetivo de Fase 5, pero el sistema de diseño empieza aquí.

### Criterios de salida (*go/no-go*)

- [ ] Build reproducible y APK por ABI (`arm64-v8a`, `armeabi-v7a`) generado desde CI o un script documentado.
- [ ] Al menos **18 de 20** streams representativos abren y aguantan una hora; los fallos están diagnosticados y acotados.
- [ ] Una guía con **3.000 canales y 50.000 programas** es usable con mando en un dispositivo real.
- [ ] Si DVR programado es Must: al menos **90 %** de las grabaciones programadas arrancan y terminan, incluyendo standby y reinicio.
- [ ] PiP con Home es viable en TV real o se acepta explícitamente multiview/no-go.
- [ ] Licencias y procedencia revisadas; SBOM inicial disponible.
- [ ] ADR de UI aceptada, alcance Must/Should/Won't cerrado y siguiente fase planificada.
- [ ] Spec visual inicial revisada por el owner y compatible con el shell de UI elegido (ADR-0004).

**Si falla el núcleo (reproducción estable, EPG o D-pad), no se empieza el MVP:** se cambia de enfoque o de stack.

## Fase 1 · MVP publicable

**Resultado:** una app que una persona instala en su Android TV, importa su fuente legal y usa a diario para ver directo.

### Alcance

- M3U/M3U8 y Xtream; actualización de fuentes.
- XMLTV, emparejamiento de canales, zonas horarias y guía temporal con detalle de programa.
- Directo con Media3, zapping, canal anterior, audio/subtítulos básicos.
- Favoritos, historial/recientes, grupos, filtros y búsqueda.
- UI 10-foot completa con D-pad y estados de carga/vacío/error.
- Español e inglés; Android TV 9–15; dos ABI.
- Persistencia local, credenciales protegidas, sin telemetría ni cuentas.
- Builds reproducibles, SBOM, canal de distribución inicial (GitHub Releases y/o F-Droid).

### Fuera del MVP

VOD/series, catch-up, grabación, timeshift, PiP/multiview, parental, backup, Stalker, integraciones de terceros, Android 7–8 y móvil/tablet.

### Criterios de salida

- Los recorridos principales se completan solo con D-pad en al menos dos TV reales de gama distinta.
- El escenario de guía de referencia y la sesión de reproducción de una hora se mantienen dentro de los umbrales fijados en Fase 0.
- Favoritos, historial, búsqueda y ajustes sobreviven a cierres y reinicios.
- No hay issues P0/P1 abiertos sin mitigación; los errores de red y de fuente tienen mensajes accionables.
- La build es reproducible, está firmada, documentada y acompañada de licencias, avisos y SBOM.
- Privacidad y seguridad revisadas: sin secretos en logs, sin tráfico a servidores propios.

## Fase 2 · v1 recortada

**Resultado:** un producto público con personalidad propia, más allá del núcleo de directo.

### Alcance

- VOD y series con temporadas, episodios y «continuar viendo».
- Catch-up y «grabar ahora».
- PiP/multiview según el resultado del PoC.
- Control parental y backup/restauración local.
- 4–6 idiomas y QA de dispositivos.
- Hardening de seguridad, privacidad y rendimiento; primera beta pública.

### Criterios de salida

- Los nuevos módulos tienen pruebas, documentación de usuario y mediciones en dispositivo.
- El flujo de actualización conserva biblioteca, ajustes y credenciales sin pérdidas.
- El backup/restauración funciona entre versiones y nunca escribe secretos en claro fuera del dispositivo.

## Fase 3 · v1 núcleo

**Resultado:** las funciones que más se echan de menos frente a un cliente maduro.

### Alcance

- DVR programado y recurrente fiable (Doze, alarmas, servicios en primer plano, reinicios, conflictos y almacenamiento).
- Timeshift local y recordatorios de programas.
- Stalker Portal y fuentes locales.
- 6–8 idiomas; integraciones principales acordadas de forma explícita.

### Criterios de salida

- Las grabaciones programadas cumplen el umbral de fiabilidad acordado en varios dispositivos y escenarios de reinicio.
- Los límites de Android están documentados en la app y en la guía de usuario, sin promesas que el sistema no permite.

## Fase 4 · Casi 1:1 funcional (sin cuenta, billing ni nube)

**Resultado:** cobertura amplia de funciones con identidad y expresión propias.

### Alcance

- Trakt, OpenSubtitles, SMB, búsqueda por voz, cast y reproductor externo.
- 32 idiomas, incluyendo RTL; Android 7+ si el coste y el stack lo permiten.
- Móvil/tablet pulido, tienda y soporte, si el proyecto decide asumirlos.
- QA extensa de dispositivo, rendimiento y accesibilidad.

### Criterios de salida

- Las funciones acordadas tienen pruebas, documentación de usuario y QA en dispositivo.
- El alcance se ha cerrado con el owner y no quedan P0/P1 sin mitigar.
- La build es reproducible, con licencias, avisos y SBOM actualizados.

## Fase 5 · Casi 1:1 visual (sin cuenta, billing ni nube)

**Resultado:** una experiencia visual de alta fidelidad, casi 1:1 con TiviMate, pero con diseño, iconografía, textos y marca propios. La especificación viva es [`visual-spec.md`](visual-spec.md); el método está en [`tivimate-reference.md`](tivimate-reference.md) y el marco legal en [ADR-0004](adr/0004-visual-parity-and-open-assets.md) y [ADR-0005](adr/0005-tivimate-as-primary-reference.md).

### Alcance

- Sistema de diseño completo: color, tipografía, densidad, espaciado, radios, iconografía y movimiento.
- Estudio y medición de TiviMate (app y material de trabajo) como referencia de paridad; matriz de desviaciones intencionadas.
- Paridad visual de las pantallas principales: guía, lista/overlay de canales, reproductor, panel de información, detalle de programa, búsqueda, fuentes, ajustes, diálogos y estados.
- Foco D-pad, memoria de foco, recorridos y transiciones; movimiento reducido y respuesta inmediata.
- Phosphor Icons (MIT), Roboto (OFL-1.1) y fallbacks Noto Sans (OFL-1.1) u otras librerías abiertas aprobadas; assets de marca propios (logo, icono, banner, splash).
- QA visual en 1080p/4K, overscan, RTL, 32 idiomas, textos largos y TV de gama media; rendimiento de foco y scroll.
- Revisión legal específica de comparación visual/trade dress antes de publicar.

### Criterios de salida

- La comparación lado a lado con TiviMate, a distancia de sofá, se considera de alta fidelidad por el owner y el revisor visual.
- Todas las pantallas del alcance cumplen `visual-spec.md` y la checklist de QA; no quedan defectos visuales P0/P1.
- No se ha incorporado ningún asset, layout, texto, icono, fuente o animación ajena; licencias y avisos están al día.
- La revisión legal de similitud/trade dress está hecha y documentada.
- La app mantiene los umbrales de rendimiento y accesibilidad de Fase 0 en TV real.
- Build reproducible, SBOM, documentación de usuario y notas de release actualizadas.

### Fuera de alcance en todas las fases

Cuenta TiviRust, activación de dispositivos, billing, Google Drive, sincronización en nube, telemetría, publicidad, bypass de licencias/anti-tamper y DRM circumvention.

## Trabajo continuo

- **Calidad:** tests y fixtures sintéticos, análisis estático, fuzzing de parsers, pruebas en dispositivo.
- **Seguridad:** revisión de dependencias, avisos, SBOM y respuesta coordinada a vulnerabilidades.
- **Documentación:** ADRs para decisiones relevantes, guía de desarrollo al día y CHANGELOG para cambios notables.
- **Comunidad:** plantillas, etiquetado de issues, revisión respetuosa, clean-room de expresión y paridad con TiviMate en cada contribución.
- **Mantenimiento:** releases periódicas, dependencias al día y un segundo maintainer para reducir el bus factor.

## Cómo se pasa de fase

1. Todos los criterios de salida están verificados y enlazados desde el milestone correspondiente.
2. Las decisiones abiertas que bloquean la siguiente fase tienen ADR o una nota de decisión.
3. No quedan issues P0/P1 sin mitigación y existe un plan de release.
4. El alcance de la siguiente fase está acordado antes de abrir nuevas líneas de trabajo.

El trabajo accionable se organiza en [Issues](https://github.com/skttbv/TiviRust/issues) y [Milestones](https://github.com/skttbv/TiviRust/milestones). Si no existe una issue para algo que quieres hacer, abre una propuesta antes de escribir código.
