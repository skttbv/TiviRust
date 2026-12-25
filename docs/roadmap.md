# Hoja de ruta

**Estado:** Fase 0 en curso, gate NO cerrado · **Última revisión:** 2026-12-25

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

**A 2026-12-25 el gate de Fase 0 NO está cerrado:** las olas 1 y 2 dejan evidencia y decisiones, y la continuación de Fase 0 ([CONT-01…CONT-08](decisions/2026-12-25-continuacion-fase-0.md)) actualiza el estado, prepara el [plan de Fase 1](plans/phase-1.md) y el [runbook de validación en TV real](plans/tv-real-validation.md); nada de eso cierra el gate por sí solo. El estado por criterio está en [«Estado del gate (2026-12-25)»](#estado-del-gate-2026-12-25). El siguiente hito operativo es la sesión de TV real (AG-011, [#29](https://github.com/skttbv/TiviRust/issues/29)); Fase 1 no arranca hasta que AG-010 ([#7](https://github.com/skttbv/TiviRust/issues/7)) cierre el gate. Las estimaciones de fases no cambian.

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
- [x] Gobernanza y cadena de suministro: revisión de licencias, procedencia y SBOM de #8 (con límites), SBOM inicial reproducible, registros de avisos y assets, CI con DCO, secret scanning y SBOM ([docs/compliance/README.md](compliance/README.md)).
- [x] Spec visual aprobada para Fase 1 (2026-12-25; D-01…D-13) y material de diseño y QA ([docs/visual-spec.md](visual-spec.md), [docs/design/](design/)).
- [x] Fixtures sintéticos y matriz de dispositivos: 26 escenarios de stream (20 jugables), guía 3.000/50.000 y M3U/Xtream ([docs/testing.md](testing.md)).
- [x] Spikes de la ola 2 como evidencia (no producto): persistencia en escritorio, shell/guía, playback, FFI, empaquetado y SBOM del APK ([docs/spikes/](spikes/), [spikes/README.md](../spikes/README.md)).
- [x] Continuación de Fase 0 (2026-12-25): ADR-0007 **aceptado** (UniFFI principal, JNI manual como escape acotado; no implementado), ruleset `Proteger main` configurado (PR + 4 checks; 0 aprobaciones obligatorias), higiene de issues, y [plan de Fase 1](plans/phase-1.md) + [runbook de TV real](plans/tv-real-validation.md) preparados; AG-011 ([#29](https://github.com/skttbv/TiviRust/issues/29)) abierta y bloqueada por acceso a TV real ([decisions](decisions/2026-12-25-continuacion-fase-0.md)).
- [ ] Cerrar el gate de Fase 0 y el alcance del MVP (AG-010, [#7](https://github.com/skttbv/TiviRust/issues/7)); ver [«Estado del gate (2026-12-25)»](#estado-del-gate-2026-12-25) y [backlog](agents/backlog.md). El siguiente paso operativo es la sesión de TV real (#29); el cierre formal, después.

### PoC de Fase 0 y estado (2026-12-25)

1. **Shell de UI.** Evaluar NSH (Rust) frente a Jetpack Compose for TV (Kotlin) con D-pad, foco, listas grandes, accesibilidad y una TV real. La decisión se registra en [ADR-0002](adr/0002-ui-shell-spike.md); no se elige por intuición.
   - **Estado:** ADR-0002 queda «Aceptada para Fase 1 con validación en TV real pendiente»: Compose for TV adoptada para Fase 1; NSH evaluado y no seleccionado. Evidencia de emulador (no TV real) en [docs/spikes/ui-shell.md](spikes/ui-shell.md). Faltan TV real (D01–D03, solicitados vía [#29](https://github.com/skttbv/TiviRust/issues/29); protocolo en el [runbook](plans/tv-real-validation.md)), TalkBack y gama media; no se declara paridad visual ni aceptación plena.
2. **Reproducción.** Probar 20 streams representativos —HLS, TS progresivo, VOD y catch-up; 1080p/4K; audio y subtítulos— con Media3. Medir tiempo hasta el primer frame, frames perdidos, memoria, CPU y estabilidad durante una hora.
   - **Estado:** harness Media3 y evidencia en [docs/spikes/playback.md](spikes/playback.md), solo emulador D05 (no TV real). Smoke: 16/20 jugables con reproducción completa vídeo+audio (14 `ENDED` + 2 ventana live finita), 19/20 renderizan vídeo, 3/20 solo vídeo (AC-3/MP2 ausentes en el emulador), 1/20 sin vídeo (HEVC Main 10); 6/6 de error/recuperación; 0 fallos de Media3/harness. Soak S21: **1/20 1 h** (3.600,107 s reales). **El criterio 18/20 a 1 h NO está demostrado**; faltan ejecuciones de 1 h por escenario en TV real (D01/D02) o decisión del owner sobre matriz/criterio. En la matriz estática, 17 jugables (VOD/progresivos) son repetibles en bucle y los 3 live (S01, S02, S23) agotan su ventana finita: el [runbook](plans/tv-real-validation.md) detalla el techo de 17/20 sin fuentes live continuas adicionales y cómo medir 1 h.
3. **Guía y EPG.** Renderizar una guía con 3.000 canales y 50.000 programas de prueba con navegación D-pad fluida, foco estable y zapping desde la guía.
   - **Estado:** prototipo Compose for TV en emulador (`emulator-5554`, no TV real) con 3.000 canales y 50.000 programas: arranque frío 1.755–2.205 ms (incluye 764 ms de generación), foco p50 14 / p95 25 ms y `gfxinfo` con 42–52 % jank en build debug con GPU virtual (no se declara 60 fps ni gama media); detalle en [docs/spikes/guide-scale.md](spikes/guide-scale.md). D-03 no se congela hasta validar en TV real; el parser XMLTV aún no existe.
4. **DVR y PiP (fuera del MVP).** Decisión del owner del 2026-12-25 ([decisions §5](decisions/2026-12-25-wave-2.md)): DVR y PiP están fuera del MVP según el [product-brief](product-brief.md); su validación (AG-005) **no es criterio de salida del MVP** y se pospone a las fases en que entren en alcance: PiP/multiview en Fase 2 y DVR programado en Fase 3. AG-005 queda pospuesto en el [backlog](agents/backlog.md); no se ha ejecutado PoC.
5. **Empaquetado.** Conseguir una build reproducible y un APK por ABI, con la integración Rust↔Kotlin y el host Android mínimos.
   - **Estado:** spike AG-006 entregado y cerrado como evidencia (CONT-07; **no es app ni release**): dos builds limpios reproducibles byte a byte por ABI (`arm64-v8a` 1.160.475 B; `armeabi-v7a` 1.017.117 B), firma de desarrollo v2-only, ejecución `arm64-v8a` en emulador (no TV real) y SBOM del APK en perfil propio ([docs/spikes/packaging.md](spikes/packaging.md), [APK-SBOM.md](compliance/sbom/APK-SBOM.md)). No hay app/APK de producto ni release: faltan build de producto en CI, firma de release, reproducibilidad cross-host/CI, ejecución `armeabi-v7a`, SBOM de producto y validación oficial del perfil CycloneDX. El build/SBOM de producto es Fase 1 ([#36](https://github.com/skttbv/TiviRust/issues/36), bloqueada por el gate).
6. **Cumplimiento y alcance.** Revisar licencias y generar SBOM; fijar Must/Should/Won't del MVP y el presupuesto cerrado de la siguiente fase.
   - **Estado:** revisión de ingeniería de #8 actualizada con las decisiones de la ola 2 y de continuación y con límites declarados (no es dictamen legal; revisión legal profesional pendiente, `GOV-04`): inventario, avisos, registro de assets, riesgos de privacidad, SBOM inicial reproducible y SBOM del APK del spike; CI con DCO, secret scanning y SBOM en verde; **ruleset `Proteger main` configurado el 2026-12-25** (CONT-06): exige PR y los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`, mantiene `deletion`, `non_fast_forward` y `required_linear_history`, con 0 aprobaciones obligatorias (maintainer único; la revisión independiente sigue siendo requisito de proceso), sin actores de bypass y modificable por el owner. Siguen pendientes: revisión legal profesional (`GOV-04`), SBOM de producto, `NOTICE`/avisos de release e identidad de marca (`VIS-05`). La propuesta Must/Should/Won't y el [plan de Fase 1](plans/phase-1.md) quedan para el cierre formal de AG-010; el gate **NO** está cerrado ([compliance](compliance/README.md), [decisiones](decisions/2026-12-25-continuacion-fase-0.md)).
7. **Spec visual.** Completar [`visual-spec.md`](visual-spec.md) con tokens, layouts, foco, movimiento e inventario de pantallas, contrastados con TiviMate (app y material de trabajo); validar con el owner y con una TV real. La alta fidelidad visual es objetivo de Fase 5, pero el sistema de diseño empieza aquí.
   - **Estado:** [docs/visual-spec.md](visual-spec.md) **aprobada para Fase 1** por el owner el 2026-12-25 (D-01…D-13; VIS-01…VIS-13), con [docs/design/](design/) (contraste, auditoría de referencia, 15 wireframes propios y checklist de QA de 87 ítems) y prototipo en emulador. La aprobación no demuestra paridad visual ni verificación en TV real; la identidad de marca (D-05/VIS-05) se diseña antes de la primera release.

### Criterios de salida (*go/no-go*)

- [ ] Build reproducible y APK por ABI (`arm64-v8a`, `armeabi-v7a`) generado desde CI o un script documentado.
- [ ] Al menos **18 de 20** streams representativos abren y aguantan una hora; los fallos están diagnosticados y acotados.
- [ ] Una guía con **3.000 canales y 50.000 programas** es usable con mando en un dispositivo real.
- [ ] Licencias y procedencia revisadas; SBOM inicial disponible.
- [ ] ADR de UI aceptada, alcance Must/Should/Won't cerrado y siguiente fase planificada.
- [x] Spec visual inicial revisada por el owner y compatible con el shell de UI elegido (ADR-0004).

**A 2026-12-25 las casillas sin marcar siguen sin cumplirse**; el detalle por criterio, con lo verificado, lo no verificado y lo pendiente, está en [«Estado del gate (2026-12-25)»](#estado-del-gate-2026-12-25).

> **DVR y PiP no son criterios de salida.** El [product-brief](product-brief.md) los excluye del MVP y la decisión del owner del 2026-12-25 ([decisions §5](decisions/2026-12-25-wave-2.md)) pospone su validación (AG-005) a las fases en que entren en alcance: PiP/multiview en Fase 2 y DVR programado en Fase 3. La hoja de ruta se ajusta a esa decisión en la integración de la ola 2; no se ha cambiado el alcance de fases posteriores ni las estimaciones.

**Si falla el núcleo (reproducción estable, EPG o D-pad), no se empieza el MVP:** se cambia de enfoque o de stack.

### Estado del gate (2026-12-25)

**El gate de Fase 0 NO está cerrado.** La ola 2 y la continuación de Fase 0 no lo cierran por sí solas ([CONT-02…CONT-04](decisions/2026-12-25-continuacion-fase-0.md)); el siguiente hito operativo es la validación en TV real (AG-011, [#29](https://github.com/skttbv/TiviRust/issues/29)) con el [runbook](plans/tv-real-validation.md), y después el cierre formal de AG-010 ([#7](https://github.com/skttbv/TiviRust/issues/7), [backlog](agents/backlog.md)). Estado de cada criterio:

| Criterio | Estado a 2026-12-25 | Evidencia y qué falta |
|---|---|---|
| Build reproducible y APK por ABI | **Parcial — solo spike** | Dos builds reproducibles byte a byte por ABI y firma de desarrollo en [packaging.md](spikes/packaging.md); SBOM del APK en perfil propio ([APK-SBOM.md](compliance/sbom/APK-SBOM.md)). No hay app/APK de producto, build de producto en CI ni firma de release; `armeabi-v7a` no se ejecutó. El build/SBOM de producto corresponde a Fase 1 ([#36](https://github.com/skttbv/TiviRust/issues/36), bloqueada); AG-010 debe revisar el estado de este criterio. |
| 18/20 streams aguantando 1 h | **NO demostrado** | Emulador D05 (no TV real), [playback.md](spikes/playback.md): 16/20 smoke A/V completo (14 `ENDED` + 2 ventana live finita), 19/20 renderizan vídeo, 3/20 vídeo solo, 1/20 sin vídeo; **1/20 1 h** (solo S21), 6/6 error/recuperación, 0 fallos de Media3/harness. Con la matriz estática, 17 jugables (VOD/progresivos) son repetibles en bucle y los 3 live (S01, S02, S23) agotan su ventana finita. Faltan ejecuciones de 1 h identificadas en TV real (D01/D02) y, para los live, fuente continua o decisión del owner sobre matriz/criterio ([runbook](plans/tv-real-validation.md)). |
| Guía 3.000/50.000 usable con mando en dispositivo real | **No cumplido — prototipo en emulador** | Prototipo Compose for TV en `emulator-5554` (no TV real): 1.755–2.205 ms en frío, foco p50 14 / p95 25 ms, jank 42–52 % en debug/GPU software; sin 60 fps, gama media ni 1 h ([guide-scale.md](spikes/guide-scale.md)); D-03 no se congela. La validación con mando físico y 3.000/50.000 en TV real está pendiente de D01/D02 ([#29](https://github.com/skttbv/TiviRust/issues/29), [runbook](plans/tv-real-validation.md)). |
| Licencias y procedencia revisadas; SBOM inicial | **Parcial** | Revisión de ingeniería #8 con límites, SBOM raíz reproducible y SBOM del APK del spike; CI con DCO, secret scanning y SBOM en verde; ruleset `Proteger main` configurado el 2026-12-25 (PR + 4 checks; 0 aprobaciones obligatorias; la revisión independiente sigue siendo requisito de proceso). Faltan revisión legal profesional (`GOV-04`), SBOM de producto, `NOTICE`/avisos de release e identidad de marca (`VIS-05`) ([compliance](compliance/README.md)). |
| ADR de UI aceptada, alcance Must/Should/Won't cerrado y Fase 1 planificada | **Parcial / abierto** | [ADR-0002](adr/0002-ui-shell-spike.md) «Aceptada para Fase 1 con validación en TV real pendiente» (Compose for TV; NSH no seleccionado); [ADR-0007](adr/0007-ffi-boundary.md) **Aceptado** el 2026-12-25 (CONT-01; UniFFI principal, JNI manual como escape acotado; no implementado); [ADR-0006](adr/0006-persistence-and-credentials.md) aceptado. [Plan de Fase 1](plans/phase-1.md) y [runbook de TV real](plans/tv-real-validation.md) preparados; propuesta Must/Should/Won't en el plan §2; issues del MVP [#9](https://github.com/skttbv/TiviRust/issues/9), [#11](https://github.com/skttbv/TiviRust/issues/11)–[#14](https://github.com/skttbv/TiviRust/issues/14), [#30](https://github.com/skttbv/TiviRust/issues/30)–[#37](https://github.com/skttbv/TiviRust/issues/37) creadas y bloqueadas. El cierre formal y el arranque de Fase 1 corresponden a AG-010 (abierto). |
| Spec visual revisada por el owner y compatible con el shell (ADR-0004) | **Cumplido en lo documental** | Aprobada para Fase 1 el 2026-12-25 (D-01…D-13) en [visual-spec.md](visual-spec.md); el prototipo Compose for TV la aplica en emulador. No implica paridad visual ni TV real; identidad de marca (D-05/VIS-05) pendiente. |

**Qué falta para cerrar el gate (AG-010):** validación en al menos una TV real (D01/D02, idealmente dos de gama distinta) de shell, guía, D-pad con mando físico, overscan, legibilidad, TalkBack, escala de texto, RTL y gama media ([#29](https://github.com/skttbv/TiviRust/issues/29) + [runbook](plans/tv-real-validation.md)); ejecuciones de 1 h identificadas para el 18/20 o decisión explícita del owner sobre matriz/criterio; revisión y aceptación del estado de ADR-0002 (la condición 1 de TV real y parte de la 3 pueden cubrirse en la sesión; las condiciones 2, 4 y 5 de producto/release no se cubren con prototipos); revisión del estado de build/SBOM (hoy parcial: solo spike) y del resto de criterios; cierre formal de Must/Should/Won't y del plan en AG-010. **Ya hechos:** ADR-0007 aceptado, spec visual aprobada, ruleset `Proteger main` configurado, PR #28 fusionado en `main` (`29ddecc`) y revisión independiente de la ola 2. Fuera del gate pero antes de una release pública: build de producto en CI, SBOM de producto, revisión legal profesional (`GOV-04`), identidad de marca (`VIS-05`), firma de release y aprobación de avisos/`NOTICE`.

## Fase 1 · MVP publicable

**Resultado:** una app que una persona instala en su Android TV, importa su fuente legal y usa a diario para ver directo.

**Plan operativo:** [docs/plans/phase-1.md](plans/phase-1.md). **No iniciada:** bloqueada hasta que AG-010 cierre el gate de Fase 0 (validación en TV real vía [#29](https://github.com/skttbv/TiviRust/issues/29) y cierre [#7](https://github.com/skttbv/TiviRust/issues/7)). Las issues del MVP están creadas y con `status/blocked`: [#9](https://github.com/skttbv/TiviRust/issues/9), [#11](https://github.com/skttbv/TiviRust/issues/11)–[#14](https://github.com/skttbv/TiviRust/issues/14) y [#30](https://github.com/skttbv/TiviRust/issues/30)–[#37](https://github.com/skttbv/TiviRust/issues/37). No hay tareas «Ready» de Fase 1 ni se abre implementación antes del cierre.

### Alcance

- M3U/M3U8 y Xtream; actualización de fuentes.
- XMLTV, emparejamiento de canales, zonas horarias y guía temporal con detalle de programa.
- Directo con Media3, zapping, canal anterior, audio/subtítulos básicos.
- Favoritos, historial/recientes, grupos, filtros y búsqueda.
- UI 10-foot completa con D-pad y estados de carga/vacío/error.
- Español e inglés; Android TV 9–15; dos ABI.
- Persistencia local, credenciales protegidas, sin telemetría ni cuentas.
- Builds reproducibles, SBOM, canal de distribución inicial (GitHub Releases y/o F-Droid).

El alcance Must/Should/Won't derivado de este bloque y del [product-brief](product-brief.md), con su correspondencia a issues, secuencia, riesgos y criterios de salida mapeados a evidencia, está en el [plan de Fase 1](plans/phase-1.md) §2–§6. No amplía el alcance ni promete fechas; cualquier cambio es del owner.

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
- PiP/multiview: la validación de viabilidad (AG-005) se pospone a esta fase; fuera del MVP.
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

La validación de viabilidad de DVR (AG-005) se pospone a esta fase: queda fuera del MVP y no es criterio de salida de Fase 0.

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
