# Hoja de ruta

**Estado:** Fase 0 en curso, gate NO cerrado · **Última revisión:** 2026-12-26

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

**A 2026-12-26 el gate de Fase 0 NO está cerrado.** La sesión AG-011 ([#29](https://github.com/skttbv/TiviRust/issues/29)) ejecutó una **sesión parcial** del [runbook de TV real](plans/tv-real-validation.md) en D01 (TCL) y D02 (NVIDIA Shield); resultados y límites en [docs/spikes/tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md). D02: **smoke 20/20 A/V** y guía 3.000/50.000 funcional con mando físico en prototipo debug; **18/20 a 1 h NO demostrado** (0 ejecuciones válidas de 1 h: S03/S04 se invalidaron por suspensión del host, S05 se detuvo por decisión del owner y S01 live falló por el borde live, sin reintento). D01 (gama media/32 bits) **falló al arrancar la guía por OOM** y no es apta para el 18/20; TalkBack/escala/RTL no cumplen. El owner ordenó **detener los soaks largos y documentar HOLD/parcial**. Recomendación **HOLD**; [ADR-0002](adr/0002-ui-shell-spike.md) **no cambia de estado** (no se promueve a «Aceptada») y AG-010 ([#7](https://github.com/skttbv/TiviRust/issues/7)) sigue abierto. El estado por criterio está en [«Estado del gate (2026-12-26)»](#estado-del-gate-2026-12-26); Fase 1 no arranca y las estimaciones de fases no cambian.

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
- [ ] Cerrar el gate de Fase 0 y el alcance del MVP (AG-010, [#7](https://github.com/skttbv/TiviRust/issues/7)); ver [«Estado del gate (2026-12-26)»](#estado-del-gate-2026-12-26) y [backlog](agents/backlog.md). La sesión de TV real (#29) se ejecutó el 2026-12-26; el cierre formal y la decisión sobre el HOLD son de AG-010/owner.

### PoC de Fase 0 y estado (2026-12-26)

1. **Shell de UI.** Evaluar NSH (Rust) frente a Jetpack Compose for TV (Kotlin) con D-pad, foco, listas grandes, accesibilidad y una TV real. La decisión se registra en [ADR-0002](adr/0002-ui-shell-spike.md); no se elige por intuición.
   - **Estado:** ADR-0002 sigue «Aceptada para Fase 1 con validación en TV real pendiente»: Compose for TV adoptada para Fase 1; NSH evaluado y no seleccionado. Evidencia de emulador en [docs/spikes/ui-shell.md](spikes/ui-shell.md). La sesión parcial del 2026-12-26 añade TV real: **D02 (Shield)** ejecuta la guía 3.000/50.000 con mando físico en prototipo debug y el owner percibe legibilidad correcta y sin recortes a 1,0×, pero con márgenes demasiado amplios, jank de debug y accesibilidad no cumplida (TalkBack/escala/RTL); **D01 (TCL, gama media/32 bits)** falla al arrancar por `OutOfMemoryError` al generar 3.000/50.000 en memoria. Recomendación: **no promover a «Aceptada»**; mantener condicionada y revisar con el owner si se reabre; detalle en [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md) §2 y §6.
2. **Reproducción.** Probar 20 streams representativos —HLS, TS progresivo, VOD y catch-up; 1080p/4K; audio y subtítulos— con Media3. Medir tiempo hasta el primer frame, frames perdidos, memoria, CPU y estabilidad durante una hora.
   - **Estado:** harness Media3 y evidencia de emulador en [docs/spikes/playback.md](spikes/playback.md) (D05: 16/20 smoke A/V, 1/20 1 h; se conserva etiquetado). **Sesión TV real 2026-12-26** ([tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md) §3): **D02 smoke 20/20 A/V** (17 `PLAYED_TO_END` + S01/S02/S23 live de ventana finita), 0 drops, 4/4 errores y 2/2 recuperaciones; S15–S20 (6/6) aparte. **1 h: 0/20 válidos; 18/20 NO demostrado.** Intentos inválidos: S03 (41m47s, 302 loops) y S04 (44,2 s) terminaron con `ERROR_CODE_IO_NETWORK_CONNECTION_TIMEOUT` durante sendas suspensiones del host (Clamshell Sleep; `pmset` en `local/tv-real/D02/soaks/_invalid/`); S05 se detuvo por decisión del owner; S01 live con la receta 3 arrancó en el borde live y duró 14,6 s; el owner autorizó `EXT-X-START:TIME-OFFSET=0` pero el reintento no se ejecutó. Sin extensión S01, techo estático **17/20**; la extensión aprobada queda **sin resultado**. **D01 (TCL)** smoke: 13 `PLAYED_TO_END` A/V + S01 live; S07 vídeo solo (MP2 no soportado por Media3); S02/S23 sin primer frame de vídeo (S02 intermitente, S23 2/2); S05/S08/S26 `ENDED` sin `first_frame`; no es apta para el 18/20. **El criterio queda pendiente de repetición o decisión de AG-010/owner** y no implica cierre del gate.
3. **Guía y EPG.** Renderizar una guía con 3.000 canales y 50.000 programas de prueba con navegación D-pad fluida, foco estable y zapping desde la guía.
   - **Estado:** emulador D06 (ola 2): arranque frío 1.755–2.205 ms, foco p50 14 / p95 25 ms, `gfxinfo` 42–52 % jank en debug/GPU virtual ([guide-scale.md](spikes/guide-scale.md); se conserva). **TV real 2026-12-26** ([tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md) §2): **D02** ejecuta la guía 3.000/50.000 con **mando físico** (D-pad, Back, MENÚ, long-press, búsqueda con teclado TV, Ajustes, Detalle, Fuentes; sin cierres ni excepciones en logcat de la app (sin logcat completo del sistema)); legibilidad percibida a 1,0× correcta y sin recortes según el owner; **márgenes demasiado amplios**; en debug: frío 5,39–5,54 s (incl. ~2 s de generación), caliente 2,66 s, PSS ~152 MB, `gfxinfo` físico 41,46 % janky, PerfProbe físico p50 30 / p95 107 ms. **D01 (TCL, gama media/32 bits)** no arranca: `OutOfMemoryError` 3/3 al generar 3.000/50.000 en memoria (2 GB, heap 192 MiB); **P1**. D-03 **no se congela**; gama media y accesibilidad pendientes; el parser XMLTV aún no existe. Nota: el host Mac se suspendió durante los intentos de soak (Clamshell Sleep), lo que invalida S03/S04; una repetición exige host sin suspensión (`caffeinate`).
4. **DVR y PiP (fuera del MVP).** Decisión del owner del 2026-12-25 ([decisions §5](decisions/2026-12-25-wave-2.md)): DVR y PiP están fuera del MVP según el [product-brief](product-brief.md); su validación (AG-005) **no es criterio de salida del MVP** y se pospone a las fases en que entren en alcance: PiP/multiview en Fase 2 y DVR programado en Fase 3. AG-005 queda pospuesto en el [backlog](agents/backlog.md); no se ha ejecutado PoC.
5. **Empaquetado.** Conseguir una build reproducible y un APK por ABI, con la integración Rust↔Kotlin y el host Android mínimos.
   - **Estado:** spike AG-006 entregado y cerrado como evidencia (CONT-07; **no es app ni release**): dos builds limpios reproducibles byte a byte por ABI (`arm64-v8a` 1.160.475 B; `armeabi-v7a` 1.017.117 B), firma de desarrollo v2-only, ejecución `arm64-v8a` en emulador (no TV real) y SBOM del APK en perfil propio ([docs/spikes/packaging.md](spikes/packaging.md), [APK-SBOM.md](compliance/sbom/APK-SBOM.md)). No hay app/APK de producto ni release: faltan build de producto en CI, firma de release, reproducibilidad cross-host/CI, ejecución `armeabi-v7a`, SBOM de producto y validación oficial del perfil CycloneDX. El build/SBOM de producto es Fase 1 ([#36](https://github.com/skttbv/TiviRust/issues/36), bloqueada por el gate).
6. **Cumplimiento y alcance.** Revisar licencias y generar SBOM; fijar Must/Should/Won't del MVP y el presupuesto cerrado de la siguiente fase.
   - **Estado:** revisión de ingeniería de #8 actualizada con las decisiones de la ola 2 y de continuación y con límites declarados (no es dictamen legal; revisión legal profesional pendiente, `GOV-04`): inventario, avisos, registro de assets, riesgos de privacidad, SBOM inicial reproducible y SBOM del APK del spike; CI con DCO, secret scanning y SBOM en verde; **ruleset `Proteger main` configurado el 2026-12-25** (CONT-06): exige PR y los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`, mantiene `deletion`, `non_fast_forward` y `required_linear_history`, con 0 aprobaciones obligatorias (maintainer único; la revisión independiente sigue siendo requisito de proceso), sin actores de bypass y modificable por el owner. Siguen pendientes: revisión legal profesional (`GOV-04`), SBOM de producto, `NOTICE`/avisos de release e identidad de marca (`VIS-05`). La propuesta Must/Should/Won't y el [plan de Fase 1](plans/phase-1.md) quedan para el cierre formal de AG-010; el gate **NO** está cerrado ([compliance](compliance/README.md), [decisiones](decisions/2026-12-25-continuacion-fase-0.md)).
7. **Spec visual.** Completar [`visual-spec.md`](visual-spec.md) con tokens, layouts, foco, movimiento e inventario de pantallas, contrastados con TiviMate (app y material de trabajo); validar con el owner y con una TV real. La alta fidelidad visual es objetivo de Fase 5, pero el sistema de diseño empieza aquí.
   - **Estado:** [docs/visual-spec.md](visual-spec.md) **aprobada para Fase 1** por el owner el 2026-12-25 (D-01…D-13; VIS-01…VIS-13), con [docs/design/](design/) (contraste, auditoría de referencia, 15 wireframes propios y checklist de QA de 87 ítems) y prototipo en emulador. La aprobación no demuestra paridad visual ni verificación en TV real; la identidad de marca (D-05/VIS-05) se diseña antes de la primera release.

### Criterios de salida (*go/no-go*)

- [ ] Build reproducible y APK por ABI (`arm64-v8a`, `armeabi-v7a`) generado desde CI o un script documentado.
- [ ] Al menos **18 de 20** streams representativos abren y aguantan una hora; los fallos están diagnosticados y acotados. **(NO demostrado: 0/20 ejecuciones válidas de 1 h; S03/S04 inválidos por suspensión del host, S05 detenido por el owner, S01 live falló por borde live y el reintento con `EXT-X-START` no se ejecutó. D02 smoke 20/20 A/V y 6/6 error/recuperación; D01 no apta; extensión S01 aprobada sin resultado. Repetir con host sin suspensión o decisión del owner.)**
- [ ] Una guía con **3.000 canales y 50.000 programas** es usable con mando en un dispositivo real. **(D02 sí en prototipo debug; D01 no arranca por OOM; gama media pendiente; ver Estado del gate.)**
- [ ] Licencias y procedencia revisadas; SBOM inicial disponible.
- [ ] ADR de UI aceptada, alcance Must/Should/Won't cerrado y siguiente fase planificada.
- [x] Spec visual inicial revisada por el owner y compatible con el shell de UI elegido (ADR-0004).

**A 2026-12-26 el 18/20 NO está demostrado** (0 ejecuciones válidas de 1 h) y **todas las casillas sin marcar siguen sin cumplirse**; el gate NO está cerrado (recomendación **HOLD**). El detalle por criterio, con lo verificado, lo no verificado y lo pendiente, está en [«Estado del gate (2026-12-26)»](#estado-del-gate-2026-12-26).

> **DVR y PiP no son criterios de salida.** El [product-brief](product-brief.md) los excluye del MVP y la decisión del owner del 2026-12-25 ([decisions §5](decisions/2026-12-25-wave-2.md)) pospone su validación (AG-005) a las fases en que entren en alcance: PiP/multiview en Fase 2 y DVR programado en Fase 3. La hoja de ruta se ajusta a esa decisión en la integración de la ola 2; no se ha cambiado el alcance de fases posteriores ni las estimaciones.

**Si falla el núcleo (reproducción estable, EPG o D-pad), no se empieza el MVP:** se cambia de enfoque o de stack.

### Estado del gate (2026-12-26)

**El gate de Fase 0 NO está cerrado.** La sesión AG-011 del 2026-12-26 ejecutó el [runbook](plans/tv-real-validation.md) en D01/D02 ([tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md)); la recomendación es **HOLD** y el cierre formal/decisión corresponde a AG-010 ([#7](https://github.com/skttbv/TiviRust/issues/7)) y al owner. La foto anterior (2026-12-25) queda en el historial de Git. Estado de cada criterio:

| Criterio | Estado a 2026-12-26 | Evidencia y qué falta |
|---|---|---|
| Build reproducible y APK por ABI | **Parcial — solo spike** | La sesión TV real construyó APKs **debug de spike** no versionados (guía `20fd568d…`; harness `7562e9d5…`) desde `043e0ca`; no cambia el estado de producto. Sigue sin haber app/APK de producto, build de producto en CI ni firma de release; `armeabi-v7a` de producto sin ejecutar. El build/SBOM de producto es Fase 1 ([#36](https://github.com/skttbv/TiviRust/issues/36), bloqueada); AG-010 debe revisar este criterio. |
| 18/20 streams aguantando 1 h | **NO demostrado — 0/20 ejecuciones válidas de 1 h** | D02 (NVIDIA Shield, Android 11/API 30, `arm64-v8a`, TV real): **smoke 20/20 A/V** (17 `PLAYED_TO_END` + S01/S02/S23 `PLAYED_LIVE_WINDOW`), 0 drops; S15–S20 6/6 aparte. **Intentos de 1 h inválidos:** S03 (41m47s, 302 loops) y S04 (44,2 s) terminaron con `ERROR_CODE_IO_NETWORK_CONNECTION_TIMEOUT` durante un **Clamshell Sleep del host** (11:20:13–11:24:50Z y 11:28:20–11:34:58Z); S05 se detuvo por decisión del owner; S01 live con receta 3 duró 14,6 s (borde live); el owner autorizó `EXT-X-START` pero no se reintentó. Sin extensión S01, techo estático **17/20**; la extensión aprobada queda sin resultado. D01 no es apta (13 `PLAYED_TO_END` A/V + S01 live; S07/S02/S23/S05/S08/S26 con límites). Evidencia: [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md) §3. **Falta:** repetir los 18 soaks con **host sin suspensión** y TV sin interrupciones (o decisión explícita del owner sobre el criterio/matriz); #2 sigue abierto. |
| Guía 3.000/50.000 usable con mando en dispositivo real | **Parcial — D02 sí (debug); D01 FAIL (P1)** | **D02:** prototipo Compose for TV con mando físico (D-pad/OK/Back/MENÚ/long-press/búsqueda/ajustes/Detalle/Fuentes), 3.000/50.000, sin cierres ni excepciones en logcat de la app (sin logcat completo del sistema); owner: legibilidad percibida a 1,0× correcta y sin recortes, pero **márgenes demasiado amplios**; `gfxinfo` físico 41,46 % janky, frío 5,39–5,54 s (debug, ~2 s de generación), PerfProbe p50 30 / p95 107 ms. **D01 (TCL, 2 GB, `armeabi-v7a`):** `OutOfMemoryError` 3/3 al generar 3.000/50.000 en memoria (heap 192 MiB); no arranca; **no hay validación de gama media**. D-03 **no se congela**. Evidencia: [tv-real-2026-12-26.md](spikes/tv-real-2026-12-26.md) §2. **Falta:** carga de datos apta para gama media y repetición en D01; release/perfilado; decidir márgenes; #3 abierto. |
| Accesibilidad y TV real: TalkBack, escala de texto, RTL, overscan, 4K, gama media | **Parcial / no cumple en accesibilidad** | D02: TalkBack se enlaza pero **no hay nodos enfocables** (`focusable=false`), el foco propio no se anuncia; `font_scale` 1,3× trunca y 2,0× rompe/recorta; RTL forzado no se refleja (`supportsRtl=false`); Switch Access/pseudo-localización no probados; legibilidad percibida a 1,0× correcta y sin recortes según el owner, pero modo de imagen/distancia/overscan no medidos; **4K UI no verificado** (override 1920×1080; sí 4K de vídeo en playback). D01: guía no evaluable (OOM); gama media no validada. D-05/marca (`VIS-05`) pendiente. |
| Licencias y procedencia revisadas; SBOM inicial | **Parcial** | Sin cambios de fondo: revisión de ingeniería #8 con límites, SBOM raíz reproducible y SBOM del APK del spike; CI con DCO, secret scanning y SBOM en verde; ruleset `Proteger main` configurado el 2026-12-25 (PR + 4 checks; 0 aprobaciones obligatorias; la revisión independiente sigue siendo requisito de proceso). La sesión TV real no añade dependencias de producto. Faltan revisión legal profesional (`GOV-04`), SBOM de producto, `NOTICE`/avisos de release e identidad de marca (`VIS-05`) ([compliance](compliance/README.md)). |
| ADR de UI aceptada, alcance Must/Should/Won't cerrado y Fase 1 planificada | **Parcial / abierto — HOLD** | [ADR-0002](adr/0002-ui-shell-spike.md) sigue «Aceptada para Fase 1 con validación en TV real pendiente» (Compose for TV; NSH no seleccionado); la sesión recomienda **no promoverla a «Aceptada»** (cond. 1 parcial; cond. 2 gama media/release no; cond. 3 accesibilidad no; 4–5 Fase 1) y revisar con el owner si se reabre; **sin cambio de estado en la ADR**. [ADR-0007](adr/0007-ffi-boundary.md) y [ADR-0006](adr/0006-persistence-and-credentials.md) aceptados (ADR-0007 no implementado). [Plan de Fase 1](plans/phase-1.md) y runbook preparados; Must/Should/Won't propuesto; issues del MVP [#9](https://github.com/skttbv/TiviRust/issues/9), [#11](https://github.com/skttbv/TiviRust/issues/11)–[#14](https://github.com/skttbv/TiviRust/issues/14), [#30](https://github.com/skttbv/TiviRust/issues/30)–[#37](https://github.com/skttbv/TiviRust/issues/37) bloqueadas. **Recomendación HOLD**; AG-010 abierto; Fase 1 no arranca. |
| Spec visual revisada por el owner y compatible con el shell (ADR-0004) | **Cumplido en lo documental** | Aprobada para Fase 1 el 2026-12-25 (D-01…D-13) en [visual-spec.md](visual-spec.md); el prototipo Compose for TV la aplica en emulador y en D02 (funcional, legible; márgenes demasiado amplios según owner). No implica paridad visual ni cierre de D-03; identidad de marca (D-05/VIS-05) pendiente. |

**Qué falta para cerrar el gate (AG-010):** (1) **repetir los 18 soaks de 1 h** (17 VOD/progresivos + S01 live con `EXT-X-START`) con **host sin suspensión** (p. ej. `caffeinate -dimsu`), TV sin interrupciones y sin cambios de entrada; ~18 h, o **decisión explícita del owner** sobre el criterio/matriz; (2) resolver o decidir la **guía en gama media**: D01 falla por OOM al cargar 3.000/50.000 en memoria; hace falta una carga de datos apta para 2 GB/32 bits (producto con SQLite/EPG, no 50.000 objetos en `onCreate`), repetir la sesión de guía en D01 y perfilar release; D-03 no se congela y los márgenes percibidos como demasiado amplios quedan a decisión de diseño; (3) **accesibilidad**: foco de accesibilidad para TalkBack/Switch Access, layouts a 1,3×/2,0×, RTL/pseudo-localización, repetidos en TV real; (4) revisión del estado de **build/SBOM de producto** (sigue parcial: solo spike), revisión legal profesional (`GOV-04`), identidad de marca (`VIS-05`), firma de release/avisos; (5) cierre formal de Must/Should/Won't y del plan en AG-010. **La recomendación de la sesión es HOLD; el gate NO se cierra con este informe.** **Ya hechos:** sesión parcial de TV real (D01/D02); D02 smoke 20/20 A/V y 6/6 error/recuperación; guía funcional con mando físico en D02; D01 P1 documentado; sondas de accesibilidad; ADR-0007 aceptado; spec visual aprobada; ruleset `Proteger main` configurado; PR #28/#38 fusionados. **No se abre Fase 1.**

## Fase 1 · MVP publicable

**Resultado:** una app que una persona instala en su Android TV, importa su fuente legal y usa a diario para ver directo.

**Plan operativo:** [docs/plans/phase-1.md](plans/phase-1.md). **No iniciada:** bloqueada hasta que AG-010 cierre el gate de Fase 0; la sesión de TV real ([#29](https://github.com/skttbv/TiviRust/issues/29)) se ejecutó el 2026-12-26 con recomendación **HOLD** y el gate sigue abierto ([Estado del gate](#estado-del-gate-2026-12-26)). Las issues del MVP están creadas y con `status/blocked`: [#9](https://github.com/skttbv/TiviRust/issues/9), [#11](https://github.com/skttbv/TiviRust/issues/11)–[#14](https://github.com/skttbv/TiviRust/issues/14) y [#30](https://github.com/skttbv/TiviRust/issues/30)–[#37](https://github.com/skttbv/TiviRust/issues/37). No hay tareas «Ready» de Fase 1 ni se abre implementación antes del cierre.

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
