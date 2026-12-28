# Plan de Fase 1 · MVP publicable

**Estado:** planificado, **no iniciado** — bloqueado hasta que AG-010 cierre el gate de Fase 0 · **Fecha:** 2026-12-25 · **Ámbito:** Fase 1 (MVP)

**Issues:** AG-010 ([#7](https://github.com/skttbv/TiviRust/issues/7)), AG-011 ([#29](https://github.com/skttbv/TiviRust/issues/29)), Fase 1: [#9](https://github.com/skttbv/TiviRust/issues/9), [#11](https://github.com/skttbv/TiviRust/issues/11), [#12](https://github.com/skttbv/TiviRust/issues/12), [#13](https://github.com/skttbv/TiviRust/issues/13), [#14](https://github.com/skttbv/TiviRust/issues/14), [#30](https://github.com/skttbv/TiviRust/issues/30), [#31](https://github.com/skttbv/TiviRust/issues/31), [#32](https://github.com/skttbv/TiviRust/issues/32), [#33](https://github.com/skttbv/TiviRust/issues/33), [#34](https://github.com/skttbv/TiviRust/issues/34), [#35](https://github.com/skttbv/TiviRust/issues/35), [#36](https://github.com/skttbv/TiviRust/issues/36), [#37](https://github.com/skttbv/TiviRust/issues/37)

**Base:** [CONT-01…CONT-08](../decisions/2026-12-25-continuacion-fase-0.md), [product-brief](../product-brief.md), [roadmap](../roadmap.md), [architecture](../architecture.md), [visual-spec](../visual-spec.md), [testing](../testing.md), [ADR-0001](../adr/0001-rust-first-android-host.md), [ADR-0002](../adr/0002-ui-shell-spike.md), [ADR-0004](../adr/0004-visual-parity-and-open-assets.md), [ADR-0005](../adr/0005-tivimate-as-primary-reference.md), [ADR-0006](../adr/0006-persistence-and-credentials.md), [ADR-0007](../adr/0007-ffi-boundary.md).

> **Qué es y qué no es este plan.** Es el plan operativo del MVP para que el trabajo pueda arrancar cuando el gate de Fase 0 esté cerrado. **No** inicia la Fase 1, **no** cierra el gate, **no** promete fechas ni presupuesto y **no** amplía el alcance del [product-brief](../product-brief.md). La estimación orientativa de Fase 1 es la de la [hoja de ruta](../roadmap.md) (4–6 meses); no es un compromiso. Cualquier cambio de alcance, licencia, marca o calendario corresponde al owner ([AGENTS.md](../../AGENTS.md) §5).

## 1. Condición de arranque

**La Fase 1 no empieza hasta que AG-010 ([#7](https://github.com/skttbv/TiviRust/issues/7)) cierre el gate de Fase 0.** A 2026-12-26 el gate **NO está cerrado** ([CONT-02](../decisions/2026-12-25-continuacion-fase-0.md), [«Estado del gate (2026-12-26)»](../roadmap.md#estado-del-gate-2026-12-26)): la **sesión de validación en TV real** de AG-011 ([#29](https://github.com/skttbv/TiviRust/issues/29)) ya se ejecutó el 2026-12-26 ([informe](../spikes/tv-real-2026-12-26.md)) con recomendación **HOLD**; el siguiente hito no es implementar, sino la decisión de AG-010/owner.

Condiciones que deben cumplirse antes de abrir cualquier issue o rama de Fase 1:

1. **Gate cerrado por AG-010:** criterios de salida de Fase 0 verificados con evidencia identificada, o decisión explícita del owner documentada en el issue para lo que no se pueda demostrar (por ejemplo, el criterio 18/20 o la matriz/criterio de 1 h).
2. **TV real resuelta:** validación de shell/guía/D-pad/overscan/legibilidad/accesibilidad en TV real y estado de [ADR-0002](../adr/0002-ui-shell-spike.md) decidido por el owner (aceptación o reapertura). Un emulador no sustituye a una TV real.
3. **Alcance y plan revisados:** la propuesta Must/Should/Won't de §2 y este plan se dan por buenos en AG-010; cualquier diferencia se documenta antes de implementar.
4. **Issues desbloqueadas por el Lead:** [#9](https://github.com/skttbv/TiviRust/issues/9), [#11](https://github.com/skttbv/TiviRust/issues/11)–[#14](https://github.com/skttbv/TiviRust/issues/14) y [#30](https://github.com/skttbv/TiviRust/issues/30)–[#37](https://github.com/skttbv/TiviRust/issues/37) están creadas/actualizadas y con `status/blocked`; no son «Ready» hasta que el Lead las asigne con write scope.
5. **Cambios de decisión, si los hay:** aprobación del owner para cualquier cambio de alcance, licencia, marca o presupuesto; ADR nuevo para decisiones arquitectónicas relevantes ([AGENTS.md](../../AGENTS.md) §1 y §5).

Mientras no se cumpla, **no se abre implementación de Fase 1**, no se crea la app ni código de producto en `apps/android-tv` (hoy solo existe su `README.md` de marcador) y no se reclaman tareas. Si el gate no se cierra o la TV real falla, este plan se revisa o se pospone; no se empieza «en paralelo» ni con excepciones.

## 2. Alcance Must/Should/Won't

Derivado literalmente del [product-brief](../product-brief.md) («Debe incluir», «Fuera del MVP» y «Nunca por diseño») y de la Fase 1 de la [hoja de ruta](../roadmap.md). **No se rebaja ningún elemento de «Debe incluir» a Should ni a Won't** y no se añade alcance nuevo.

### 2.1 Must — imprescindible para cerrar Fase 1

| Bloque | Incluido en el MVP | Issues que lo cubren | Evidencia de salida |
|---|---|---|---|
| **Fuentes** | Importar listas M3U/M3U8 y fuentes Xtream; refresco manual y programado; gestión básica de fuentes. | [#14](https://github.com/skttbv/TiviRust/issues/14), [#13](https://github.com/skttbv/TiviRust/issues/13), [#11](https://github.com/skttbv/TiviRust/issues/11), [#9](https://github.com/skttbv/TiviRust/issues/9) | Tests offline de parser y adaptador; flujos E2E de importación/refresco en emulador y TV real; gestión de fuentes operada con D-pad. |
| **EPG** | Importar XMLTV, asignarlo a una fuente, entender zonas horarias y mostrar la guía. | [#12](https://github.com/skttbv/TiviRust/issues/12), [#11](https://github.com/skttbv/TiviRust/issues/11), [#33](https://github.com/skttbv/TiviRust/issues/33), [#9](https://github.com/skttbv/TiviRust/issues/9) | Parser XMLTV con fixtures, DST y 50.000 programas; asignación y guía con datos sintéticos; E2E en TV real. |
| **Directo** | Reproducción de directo con Media3 (HLS, MPEG-TS y DASH), zapping, canal anterior y selección básica de audio/subtítulos. | [#30](https://github.com/skttbv/TiviRust/issues/30), [#34](https://github.com/skttbv/TiviRust/issues/34), [#9](https://github.com/skttbv/TiviRust/issues/9) | Matriz de reproducción con evidencia identificada; zapping y canal anterior con D-pad; pistas y errores; recuperación sin cerrar la app. |
| **Guía y biblioteca** | Guía temporal con detalle de programa, favoritos, historial/recientes, grupos, filtros y búsqueda de canales. | [#33](https://github.com/skttbv/TiviRust/issues/33), [#11](https://github.com/skttbv/TiviRust/issues/11), [#9](https://github.com/skttbv/TiviRust/issues/9) | Guía usable con D-pad sobre 3.000 canales/50.000 programas; persistencia de favoritos, historial y búsqueda; detalle y filtros. |
| **Experiencia TV** | Interfaz 10-foot con navegación completa por D-pad, estados de carga/vacío/error y ajustes básicos. | [#32](https://github.com/skttbv/TiviRust/issues/32), [#33](https://github.com/skttbv/TiviRust/issues/33), [#34](https://github.com/skttbv/TiviRust/issues/34), [#35](https://github.com/skttbv/TiviRust/issues/35), [#9](https://github.com/skttbv/TiviRust/issues/9) | Tokens y componentes de `visual-spec`; foco visible, predecible y reversible; estados y textos propios; E2E en dos TV reales. |
| **Idiomas** | Español e inglés. | [#35](https://github.com/skttbv/TiviRust/issues/35), [#32](https://github.com/skttbv/TiviRust/issues/32) | Recursos es/en completos, sin cadenas de TiviMate; textos largos y RTL sin romper. |
| **Plataforma** | Android TV 9–15; APK por ABI para `arm64-v8a` y `armeabi-v7a`. | [#30](https://github.com/skttbv/TiviRust/issues/30), [#36](https://github.com/skttbv/TiviRust/issues/36) | Build de producto en CI para las dos ABI, instalación y ejecución en TV real/emulador; límites de versión documentados. |
| **Privacidad** | Datos y credenciales en el dispositivo; sin cuentas, telemetría ni publicidad. | [#11](https://github.com/skttbv/TiviRust/issues/11), [#35](https://github.com/skttbv/TiviRust/issues/35), [#37](https://github.com/skttbv/TiviRust/issues/37) | Pruebas de credenciales protegidas y borrado; revisión de logs y de tráfico; sin SDKs de terceros no aprobados. |

Además son Must, por venir así en la Fase 1 de la hoja de ruta: persistencia local con credenciales protegidas, build reproducible con SBOM y licencias, y un canal de distribución inicial (al menos uno; la elección concreta y F-Droid se detallan en Should).

### 2.2 Should — previsto, condicionado a medición o decisión posterior

No son criterios de salida autónomos: si no se cumplen en la forma prevista, se documenta la desviación y decide el owner; no se cambia el alcance en silencio.

- **Preview en vivo en la guía (VIS-02):** solo si en TV real y gama media no daña el scroll ni el rendimiento; el fallback estático/placeholder es Must y es el comportamiento por defecto ([ADR-0002](../adr/0002-ui-shell-spike.md), condición 4; [#33](https://github.com/skttbv/TiviRust/issues/33)).
- **Códecs según hardware:** 4K, HEVC Main 10, AC-3/E-AC-3, MP2 y audio 5.1 se reproducen si la TV/Media3 los decodifica; no se promete software propio ni se adopta FFmpeg sin evidencia en TV real, ADR y revisión legal (`GOV-04`). Si el dispositivo no puede, debe haber mensaje accionable y ningún cierre anómalo.
- **Elección del canal de distribución:** GitHub Releases es la base suficiente para el MVP; F-Droid es una alternativa opcional y no bloquea por sí solo. La publicación pública y la firma de release no se hacen sin revisión legal (`GOV-04`), identidad de marca (`VIS-05`) y decisión del owner.
- **Presupuesto de rendimiento:** los objetivos de `guide-scale` §7 (p. ej. foco p95 &lt; 50 ms, janky &lt; 5 % en scroll stress, PSS estable tras 1 h, arranque en frío &lt; 1,5 s en gama media) son **propuestas a validar y acordar con el owner al arrancar**, no mediciones ni compromisos.
- **Preparación de RTL, pseudo-localización y escala de texto:** se prueban y se documentan límites en Fase 1; el soporte completo de 32 idiomas y RTL es Fase 4 (Won't aquí).

### 2.3 Won't — fuera de Fase 1 (y de este plan)

- **Fuera del MVP** (product-brief): VOD y series por temporadas/episodios; catch-up; grabación (grabar ahora, DVR programado/recurrente); timeshift; recordatorios; PiP/multiview; control parental; backup/restauración; Stalker Portal; fuentes locales avanzadas; importación de backups de terceros; Trakt; OpenSubtitles; SMB; voz; cast; reproductor externo; Android 7–8; móvil/tablet; 32 idiomas; resto del pulido de paridad; alta fidelidad visual de Fase 5.
- **Pospuesto por decisión:** la validación de DVR y PiP (AG-005, [#5](https://github.com/skttbv/TiviRust/issues/5)/[#6](https://github.com/skttbv/TiviRust/issues/6)) no es criterio de salida del MVP y se pospone a Fase 2 (PiP/multiview) y Fase 3 (DVR programado) ([CONT-07](../decisions/2026-12-25-continuacion-fase-0.md)).
- **Nunca por diseño:** cuenta TiviRust, activación de dispositivos, billing o paywall; Google Drive, sincronización en nube o backend propio; telemetría, analítica o publicidad no consentida; contenido, listas o credenciales en el repositorio; bypass de licencias, anti-tamper, DRM circumvention; copia literal de código, assets, textos, iconos, fuentes o marca ajena ([product-brief](../product-brief.md)).

## 3. Punto de partida: qué hay y qué no

**Existe y está verificado como Fase 0 (no como producto):**

- Workspace Rust con `tivirust-core` y `tivirust-m3u`; parser M3U estricto y tests con fixtures sintéticos.
- Gobernanza y cadena de suministro: licencia GPL-3.0-or-later, DCO, CI con `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; ruleset `Proteger main` configurado el 2026-12-25 (PR + 4 checks; 0 aprobaciones obligatorias; la revisión independiente sigue siendo requisito de proceso).
- ADR-0001 (Rust-first y host Android), ADR-0002 (Compose for TV, **condicionada a TV real**), ADR-0004/0005 (paridad visual, assets abiertos, TiviMate como referencia), ADR-0006 (persistencia y credenciales) y ADR-0007 (**aceptado**: UniFFI principal, JNI manual como escape acotado; **no implementado**).
- [Spec visual](../visual-spec.md) aprobada para Fase 1 (D-01…D-13) con [design](../design/) y [checklist de QA](../design/qa-checklist.md).
- [Fixtures sintéticos](../testing.md) y matriz de dispositivos: 26 escenarios de stream (20 jugables + 4 de error + 2 de recuperación), guía 3.000/50.000, M3U/Xtream.
- Spikes y prototipos aislados en [`spikes/`](../../spikes/README.md) con evidencia de **emuladores Android 15 con perfil TV (D05–D07)** y escritorio: shell/guía, playback, FFI, packaging/SBOM, persistencia. **No son producto y no se copian como código de producto.**
- [Revisión de cumplimiento](../compliance/README.md), inventario, avisos, registro de assets y SBOM inicial/SBOM del APK del spike, con límites declarados (no es dictamen legal).

**No existe o no está verificado:**

- App Android/APK de producto, host Kotlin de producto y UI de producto: `apps/android-tv` solo contiene un `README.md` de marcador; no hay app, Gradle ni código de host.
- Crates previstas `tivirust-ffi`, `tivirust-app`, `tivirust-storage`, `tivirust-epg` y `tivirust-xtream` ([architecture](../architecture.md)); persistencia, cifrado con Keystore, Auto Backup ni verificación en dispositivo.
- Reproducción Media3 integrada en producto, guía de producto, zapping, fuentes/EPG de producto ni flujos E2E.
- Validación en TV real (sesión **parcial** AG-011 del 2026-12-26; [tv-real-2026-12-26.md](../spikes/tv-real-2026-12-26.md)): D01 (TCL) y D02 (NVIDIA Shield), en serie sobre el mismo panel. **D02:** smoke 20/20 A/V y 6/6 error/recuperación; **1 h: 0/20 válidos; 18/20 NO demostrado** — S03 (41m47s) y S04 (44,2 s) inválidos por suspensión del host (Clamshell Sleep), S05 detenido por el owner, S01 live 14,6 s por borde live y reintento con `EXT-X-START` (aprobado) no ejecutado; sin extensión, techo 17/20; guía 3.000/50.000 funcional con mando físico en prototipo debug (márgenes demasiado amplios; jank 41,46 % físico; accesibilidad no cumplida: TalkBack sin nodos enfocables, 1,3×/2,0× y RTL). **D01:** la guía falla al arrancar por `OutOfMemoryError` 3/3 (2 GB, 32 bits, heap 192 MiB; P1) y el playback tiene límites (S07/S02/S23/S05/S08/S26); **D03 no confirmado**. **El gate NO está cerrado y la recomendación es HOLD**; gama media, accesibilidad, rendimiento release y 4K de UI siguen pendientes; repetir los soaks exige host sin suspensión.
- Build/SBOM de producto, firma de release, revisión legal profesional (`GOV-04`), identidad de marca (`VIS-05`) ni tráfico/red real de proveedores (todo lo validado usa loopback y `.invalid`/`.test`).

**Consecuencia:** la Fase 1 parte de decisiones, spec y evidencia de spikes como referencia; no hereda como hechos los resultados de emulador ni declara cumplido ningún criterio de Fase 0.

## 4. Workstreams e issues

Tamaños relativos: **S** (acotado), **M** (varias sesiones), **L** (trabajo sostenido, revisable por partes). No son fechas ni compromisos. Un agente puede cubrir varios roles; nadie revisa su propio PR.

| WS | Issue | Qué entrega (resumen del alcance del issue) | Rol orientativo | Depende de | Tamaño |
|---|---|---|---|---|---|
| **W0 · UX y flujos** | [#9](https://github.com/skttbv/TiviRust/issues/9) | `docs/ux/mvp-flows.md` (o ubicación acordada): flujos y estados de primer arranque, fuentes, EPG, guía, zapping, ajustes, privacidad y borrado; mapa D-pad/Back/Media; textos es/en. | UI/UX + producto (con owner) | Gate; base para el resto de UI | M |
| **W1 · Host Android y frontera** | [#30](https://github.com/skttbv/TiviRust/issues/30) | Esqueleto `apps/android-tv`: Gradle, Compose for TV, host Kotlin fino, Media3, `minSdk`/`targetSdk` Android 9–15, dos ABI, integración mínima con `tivirust-ffi`, CI de build. | Android/Media3 | Gate; coordina con #31 y #36 | M |
| | [#31](https://github.com/skttbv/TiviRust/issues/31) | `tivirust-ffi` (UniFFI 0.33.0; JNI manual solo como escape justificado) y fachada `tivirust-app`; contrato, bindings generados en build, errores tipados, tests de contrato; alta en inventario/avisos/SBOM. | Rust + Android | Gate; ADR-0007; coordina con #30 | L |
| **W2 · Núcleo Rust y datos** | [#11](https://github.com/skttbv/TiviRust/issues/11) | `tivirust-storage` según ADR-0006: esquema y migraciones, identidad estable de canales, repositorios, credenciales/cifrado, consultas de guía 3.000/50.000 y apertura en frío. | Rust + seguridad | Gate; ADR-0006 | L |
| | [#12](https://github.com/skttbv/TiviRust/issues/12) | `tivirust-epg`: parser XMLTV en streaming (gzip/xz), normalización UTC/DST, emparejamiento y tests con 50.000 programas y entrada malformada. | Rust | Gate; datos de #11 | M |
| | [#13](https://github.com/skttbv/TiviRust/issues/13) | `tivirust-xtream`: contrato HTTP, autenticación, categorías y canales, errores, fixtures sintéticos/mock; sin credenciales reales ni logs con secretos. | Rust | Gate; identidad de canales (#11) | M |
| | [#14](https://github.com/skttbv/TiviRust/issues/14) | Ampliación del parser M3U a variantes reales acordadas (sin comillas, espacios, etc.), conservando errores con línea y tests. | Rust | Gate; independiente | S–M |
| **W3 · Sistema de diseño** | [#32](https://github.com/skttbv/TiviRust/issues/32) | Tokens y componentes Compose for TV de `visual-spec`; tema oscuro, foco de dos señales, estados, hojas/overlays/HUD, iconografía y fuentes con licencia; tests de foco/Back. | UI/Visual | Gate; #9; spec aprobada | M–L |
| **W4 · Guía y experiencia** | [#33](https://github.com/skttbv/TiviRust/issues/33) | Guía virtualizada 10-foot sobre `tivirust-storage`/`tivirust-epg`: carga por ventana, timeline 240 dp/h, panel, detalle, búsqueda/filtros, foco y memoria, zapping desde la guía, estados; pruebas 3.000/50.000 y TV real. | UI/Visual + Rust/Android | Gate; #11, #12, #32, #9 (y #14 para variantes M3U) | L |
| **W5 · Reproducción** | [#34](https://github.com/skttbv/TiviRust/issues/34) | Host Media3: HLS/MPEG-TS/DASH, zapping, canal anterior, audio/subtítulos, errores accionables y reintentos con backoff, HUD; evidencia y documentación de límites de códecs/DRM/FFmpeg. | Android/Media3 + QA | Gate; #30, #31, #32, #9; evidencia de `spikes/playback` | L |
| **W6 · Ajustes, idiomas y privacidad** | [#35](https://github.com/skttbv/TiviRust/issues/35) | Ajustes (7 filas VIS-11), i18n es/en con recursos propios, «Acerca de»/Licencias/privacidad, borrado de datos locales con confirmación; foco/Back y persistencia; textos largos/RTL. | Android/UI + Rust | Gate; #32, #11, #30, #9 | M |
| **W7 · Empaquetado y SBOM** | [#36](https://github.com/skttbv/TiviRust/issues/36) | Build de producto reproducible por ABI en CI, firma de desarrollo, SBOM de producto, avisos/`NOTICE` cuando exista APK, inventario al día, artefacto para QA en TV real. No es release pública. | Release/Android + Docs | Gate; #30, #31; coordinar pronto con ambos | M–L |
| **W8 · QA E2E y cierre** | [#37](https://github.com/skttbv/TiviRust/issues/37) | Plan E2E por flujo, matriz de dispositivos (D01/D02 + emuladores), rendimiento 3.000/50.000 y soak de 1 h, accesibilidad/overscan, incidencias P0/P1, informe de cierre de Fase 1. | QA/Dispositivos + Lead | Gate; se diseña pronto, se ejecuta sobre #33/#34/#35/#36 | M–L |

**Trabajo transversal (sin issue propia):** Lead/coordinación y write scopes; revisión independiente por PR; documentación de desarrollo/README/CHANGELOG al aparecer comandos oficiales; actualización continua de `docs/compliance/` y del SBOM; y las puertas de release (`GOV-04` revisión legal, `VIS-05` identidad de marca, firma de release) que **no** son implementación de Fase 1 y se resuelven antes de la primera release pública.

### 4.1 Huecos de descomposición a resolver antes de arrancar

Son observaciones de planificación; no autorizan alcance nuevo ni se resuelven aquí:

1. **Pantallas de Fuentes y asignación de EPG:** [#9](https://github.com/skttbv/TiviRust/issues/9) define los flujos y [#12](https://github.com/skttbv/TiviRust/issues/12)/[#13](https://github.com/skttbv/TiviRust/issues/13)/[#14](https://github.com/skttbv/TiviRust/issues/14) los adaptadores, pero no hay una issue de implementación explícita de las pantallas de fuentes/asignación de EPG. Al arrancar, el Lead debe decidir si quedan cubiertas por #32/#33/#35/#30 o si se crea una issue; sin eso, el Must «Fuentes/EPG» quedaría cojo aunque el E2E de #37 lo detecte.
2. **DASH:** el product-brief incluye DASH en el directo, pero la matriz de 26 escenarios de Fase 0 no tiene fixtures DASH. [#34](https://github.com/skttbv/TiviRust/issues/34) debe añadir cobertura sintética DASH o declarar el límite antes de afirmar el Must; no se puede dar por probado con HLS/TS.
3. **Presupuesto de rendimiento de la guía:** está propuesto en [guide-scale](../spikes/guide-scale.md) §7 y pendiente de acordar con el owner; debe fijarse antes de cerrar #33.
4. **Preview en vivo (VIS-02):** condicionada a medición en gama media; si no se demuestra, el fallback estático es el comportamiento de Fase 1 y se documenta la desviación.
5. **Firma de release y canal de distribución:** el artefacto de Fase 1 para QA puede ir firmado con clave de desarrollo; firma de release, publicación y F-Droid quedan fuera hasta `GOV-04`, `VIS-05` y decisión del owner.

## 5. Secuencia y dependencias

Sin calendario: es un orden por dependencias. La estimación de la hoja de ruta (4–6 meses orientativos) solo sirve de orden de magnitud.

| Etapa | Trabajo | Puede empezar cuando | Notas |
|---|---|---|---|
| **0 · Gate** | [#29](https://github.com/skttbv/TiviRust/issues/29) TV real → [AG-010](https://github.com/skttbv/TiviRust/issues/7) cierre | Acceso a D01/D02 confirmado por el owner | **No es trabajo de Fase 1.** Runbook: [tv-real-validation.md](tv-real-validation.md). |
| **1 · Bases** | #9 UX; #30 esqueleto; #31 FFI/fachada; #11 storage; #12 XMLTV; #13 Xtream; #14 M3U; #32 diseño; #36 CI/build base | Gate cerrado; issues desbloqueadas | #14 y #32 (tokens) pueden avanzar en paralelo; #9 debe alimentar #32/#33/#34/#35 antes de cerrar sus flujos. #36 entra pronto para detectar problemas de R8/UniFFI/ABI. |
| **2 · Verticales** | #33 guía; #34 reproducción; #35 ajustes/i18n/privacidad | #33: #11 + #12 + #32 + #9 · #34: #30 + #31 + #32 + #9 · #35: #32 + #11 + #30 + #9 | #33 y #34 son los caminos críticos; se integran sobre el esqueleto y la fachada. |
| **3 · Integración y endurecimiento** | #37 E2E, rendimiento, accesibilidad, soaks; #36 SBOM/firma/artefacto; correcciones | Producto ejecutable en emulador con datos sintéticos | #37 define su plan y matriz al inicio, no al final; la evidencia de TV real se planifica con el runbook y disponibilidad de D01/D02. |
| **4 · Cierre de Fase 1** | Informe de #37, verificación de criterios (§6), P0/P1, revisión independiente | Etapa 3 completada | La decisión de cerrar fase y de release es del owner; no se declara release pública aquí. |

**Camino crítico previsible:** gate → #30/#31 → #11/#12 → #33 → #35 → #37. En paralelo: #30/#31 → #34 → #37, y #36 desde la etapa 1. #9 debe preceder a la implementación de UI; #32 debe preceder a #33/#34/#35. #14 es independiente del camino crítico y apta para contribución externa.

**Hitos internos de control (no son criterios de fase):**

1. La app de producto compila en CI para las dos ABI y ejecuta una llamada real Rust↔Kotlin con datos sintéticos (#30/#31/#36).
2. Importa M3U/EPG sintéticos, los persiste y los recupera tras reinicio (#11/#12/#14).
3. La guía 3.000/50.000 es navegable con D-pad sobre datos persistidos (#33).
4. Directo + zapping + canal anterior + pistas funcionan con Media3 y errores accionables (#34).
5. Ajustes, es/en, licencias/privacidad y borrado funcionan y persisten (#35).
6. E2E en dos TV reales de gama distinta, con rendimiento y 1 h medidos donde aplique (#37).
7. Build/SBOM/licencias/avisos de producto listos y revisados (#36 + compliance).

**Reglas de ejecución:** un PR por tarea coherente; revisión independiente obligatoria (el autor no revisa su PR); DCO y checks del ruleset en verde; sin `push --force` ni reescritura de historia; write scopes acordados con el Lead; cambios de alcance/arquitectura/licencia al owner. El ruleset exige PR y 4 checks pero tiene 0 aprobaciones obligatorias por ser maintainer único: la revisión independiente **sigue siendo requisito de proceso** y se elevará a aprobación obligatoria cuando exista un segundo revisor.

## 6. Criterios de salida de Fase 1 y evidencia

Los criterios son los de la [hoja de ruta](../roadmap.md) (Fase 1) y los criterios de éxito del [product-brief](../product-brief.md). La evidencia sigue el formato de [testing.md](../testing.md) §6 y se enlaza desde los issues/PRs; los crudos se quedan en `local/` (ignorado). **Un criterio que exige TV real no se cumple con emulador; uno que exige 1 h no se cumple con smoke; uno que exige build de producto no se cumple con el APK del spike.**

| Criterio de salida (roadmap Fase 1) | Evidencia que lo demuestra | Issues | Regla de verificación |
|---|---|---|---|
| Los recorridos principales se completan solo con D-pad en al menos dos TV reales de gama distinta. | E2E por flujo (primer arranque, fuentes, EPG, guía, zapping, favoritos/historial/búsqueda, ajustes, errores/offline, reinicio) con mando físico en D01 y D02; registro de dispositivo/Android/ABI/red/build y de cualquier uso de teclado en pantalla. | #37, #9, #33, #34, #35 | Dos TV reales de gama distinta confirmadas; D-pad como entrada principal; emulador solo como apoyo. |
| El escenario de guía de referencia y la sesión de reproducción de una hora se mantienen dentro de los umbrales fijados en Fase 0. | Guía 3.000/50.000 usable con mando en TV real con presupuesto acordado y D-03 validado/ajustado; matriz de 20 jugables con ejecuciones de 1 h identificadas (18/20 o decisión explícita del owner); S15–S20 aparte. | #33, #34, #37 | 18/20 se mide solo sobre S01–S14 + S21–S26 y exige 1 h real por escenario; S15–S20 no cuentan como éxitos; no se extrapola de smoke ni de emulador. |
| Favoritos, historial, búsqueda y ajustes sobreviven a cierres y reinicios. | Tests de persistencia/migraciones; evidencia de `force-stop`/reinicio de app y de TV con datos sintéticos; borrado y recreación. | #11, #33, #35, #37 | Debe verse en dispositivo (emulador como mínimo; TV real para el E2E); no basta memoria de sesión. |
| No hay issues P0/P1 abiertos sin mitigación; los errores de red y de fuente tienen mensajes accionables. | Lista de incidencias con severidad y mitigación; capturas/logs saneados de errores de red, fuente, códec y EPG; textos accionables es/en. | #37, #34, #13, #14, #35 | Revisión de issues abiertas al cierre; todo P0/P1 cerrado o con mitigación aprobada y documentada. |
| La build es reproducible, está firmada, documentada y acompañada de licencias, avisos y SBOM. | CI produce APKs `arm64-v8a`/`armeabi-v7a` con checksums y reproducibilidad comprobada; firma de desarrollo (la de release queda para antes de publicar); SBOM de producto validado; avisos/`NOTICE`/inventario/asset register al día; documentación de build. | #36, #30, #32 | No es release pública: firma de release y publicación requieren `GOV-04` y `VIS-05`; sin APK de producto no se reutiliza el SBOM del spike como si fuera el de producto. |
| Privacidad y seguridad revisadas: sin secretos en logs, sin tráfico a servidores propios. | Revisión de logs/errores/capturas; pruebas de que no hay telemetría ni tráfico a servidores del proyecto; credenciales protegidas y borrado; controles `PRIV-01`/`PRIV-03` aplicados y probados. | #11, #13, #35, #37, compliance | Revisión de ingeniería (no dictamen legal); `GOV-04` antes de la primera release pública. |

**Criterios de éxito del product-brief y su evidencia:**

- Instalar la app, importar lista y EPG, encontrar un canal, verlo y volver a la guía **sin tocar un teclado** → flujo E2E #37 en TV real; si algún paso exige teclado, el criterio no se cumple y se registra.
- Guía usable con D-pad en 3.000/50.000 → #33/#37 con datos sintéticos y `manifest_sha256`.
- El directo aguanta una sesión de 1 h y se recupera de cortes razonables sin cerrar la app → #34/#37 con la matriz de 20 jugables y S15–S20 aparte; 18/20 o decisión del owner.
- Favoritos, historial, búsqueda y ajustes sobreviven a reinicio → #11/#33/#35/#37.
- No se envían datos a servidores del proyecto ni se registran URLs con credenciales → #11/#13/#35/#37 + compliance.
- Build reproducible por ABI, licencias revisadas y SBOM → #36 + compliance.

## 7. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación / disparador |
|---|---|---|
| El gate no se cierra o la TV real no está disponible/falla. | La Fase 1 no arranca; el plan queda en espera. | #29 con runbook y acceso solicitado al owner; no se sustituye por emulador; si la TV real falla, revisar stack (Media3, Compose; ADR-0002/0007) con datos y decidir. |
| Criterio 18/20 difícil de alcanzar: la TV no decodifica AC-3/MP2/Main 10, o los live S01/S02/S23 no aguantan 1 h con fixtures estáticos. | Criterio de Fase 0/1 sin cumplir. | Inventariar decodificadores de la TV antes de la matriz; diagnosticar causa (dispositivo vs reproductor); fuentes live de 1 h (receta 3 para S01; equivalentes para S02/S23) o decisión explícita del owner sobre matriz/criterio en #29/#7. Nunca contar errores/recuperación como éxitos ni extrapolar. |
| Rendimiento de la guía en gama media; jank observado en emulador (debug/GPU virtual); D-03 sin congelar; preview en vivo sin medir. | Mala experiencia, criterio de guía/rendimiento incumplido. | Validación en TV real (#29/#33/#37); build release y perfilado; presupuesto acordado al arrancar; carga por ventana y virtualización desde el inicio; preview estático por defecto hasta medir VIS-02. |
| UniFFI/JNA con R8/minify, tamaño de APK o arranque en TV real; JNA con páginas de 16 KB; callbacks/hilos. | Bloqueo de build o rendimiento; revisión de ADR-0007. | Medir pronto en #30/#31/#36 (CI con R8 y APK minificado); seguir los disparadores de revisión de ADR-0007; JNI manual solo como escape acotado y justificado. |
| Persistencia, cifrado de campo, Keystore y Auto Backup no verificados en Android; migraciones. | Pérdida de datos o fuga de credenciales; incumplimiento de privacidad. | #11 con tests de migración/recuperación; probar Keystore/Auto Backup en dispositivo; controles `PRIV-01`/`PRIV-03`; sin credenciales en claro en BD, logs ni backups; revisión específica antes de release. |
| Licencias y cadena de suministro: UniFFI (MPL-2.0), JNA, Media3/Compose, fuentes/iconos, SBOM de producto; revisión legal pendiente. | Retraso o bloqueo de release; incumplimiento de avisos. | Alta de cada dependencia en inventario/avisos/asset register y SBOM en el mismo PR; CI `SBOM`; `GOV-02`/`GOV-03`; `GOV-04` antes de release, FFmpeg o redistribuir SDK; no adoptar FFmpeg sin ADR. |
| Deriva de alcance (VOD, DVR, PiP, catch-up, backup, móvil, 32 idiomas). | Plan inflado y retraso del MVP. | §2 Won't; cualquier ampliación exige decisión del owner; revisión de PR contra alcance; AG-005 cerrada como pospuesta. |
| Xtream no es un estándar único; variantes M3U; comportamiento real de proveedores. | Adaptadores frágiles o falsas promesas de compatibilidad. | Contrato explícito y fixtures sintéticos; no prometer «todos los proveedores»; documentar variantes y límites; pruebas offline y errores accionables. |
| DASH sin fixtures en Fase 0 y sin prueba previa; su cobertura podría llegar tarde. | Must de directo incompleto. | Añadir fixtures DASH sintéticos y evidencia en #34, o declarar el límite y re-negociar alcance con el owner antes de cerrar; no asumirlo por HLS/TS. |
| Pantallas de fuentes/asignación de EPG sin issue explícita. | Hueco funcional en el Must de Fuentes/EPG. | Resolver la descomposición al arrancar (§4.1); cubrir con issue propia o con alcance explícito de #33/#35 y verificarlo en #37. |
| IME/teclado TV, Back con teclado visible, long-press y teclas del mando no validados en producto. | Flujos D-pad rotos o atrapados. | #9 fija el mapa de teclas; #32/#33/#34 lo implementan y prueban; #37 lo valida con mando físico en TV real; límites documentados. |
| Equipo pequeño, bus factor y ruleset con 0 aprobaciones obligatorias. | Revisión débil o cuello de botella. | Revisión independiente como requisito de proceso; checks del ruleset; rotación de revisor; documentar y buscar segundo maintainer; no autoaprobar. |
| Deriva de calendario: las estimaciones se leen como compromiso. | Expectativas irreales. | El plan no promete fechas; la hoja de ruta ya indica que las cifras no son compromiso; revisiones por hitos y evidencia, no por fecha. |

## 8. Equipo y roles orientativos

Basado en [roles](../agents/roles.md); no es una plantilla obligatoria. Para un equipo pequeño, un agente puede cubrir varios roles, pero **nadie revisa su propio PR**.

| Rol | Responsabilidad en Fase 1 | Orientación |
|---|---|---|
| **Owner** | Alcance, ADR, licencias/legal, marca, presupuesto, release y merge final; resolver lo que el Lead no puede decidir. | Según disposición; hitos clave. |
| **Lead / Coordinador** | Descomposición, write scopes, dependencias, riesgos, coordinación de PRs, estado y handoffs; no aprueba sus propios cambios. | 1 persona/agente. |
| **Implementador Rust** | `tivirust-ffi`/`tivirust-app`, `tivirust-storage`, `tivirust-epg`, `tivirust-xtream`, variantes M3U; sin `unsafe` fuera de `tivirust-ffi`; tests y fixtures. | 1–2. |
| **Implementador Android / Media3** | `apps/android-tv`, host Kotlin, integración FFI, Media3, ciclo de vida, Keystore, audio focus, build. | 1–2. |
| **UI / Visual** | Sistema de diseño y componentes, guía, foco D-pad, HUD/overlays, ajustes, accesibilidad y QA visual; contraste con TiviMate como referencia. | 1–2. |
| **QA / Dispositivos** | Fixtures, matriz, E2E, rendimiento, soaks, accesibilidad, evidencia y triage P0/P1; acceso a D01/D02 (owner). | 1 + acceso a TVs. |
| **Revisor independiente** | Revisión por PR de corrección, alcance, capas, tests, evidencia, clean-room, licencias y seguridad; puede bloquear. | Rotativo; no autor. |
| **Documentación / Release** | README/desarrollo/CHANGELOG, avisos, inventario/assets, SBOM de producto, notas y checklist de release; no publica sin owner. | 0,5–1; puede compartir con Lead. |

**Composición mínima razonable:** 1 Lead, 2–3 implementadores (Rust + Android + UI), 1 QA con acceso a TV real, revisor independiente y owner. La estimación de 4–6 meses de la hoja de ruta asume un equipo de este orden y disponibilidad de dispositivos; con menos equipo o sin TV real, el calendario se alarga y la fase no se cierra. El reparto exacto se decide al arrancar y se refleja en los write scopes de las issues.

## 9. Estrategia de dependencias, licencias y SBOM

**Decisiones que enmarcan las dependencias:**

- **GPL-3.0-or-later** para el proyecto; todas las dependencias deben ser compatibles y conservar avisos ([AGENTS.md](../../AGENTS.md) §1.7; [ADR-0003](../adr/0003-license.md)).
- **ADR-0007 (aceptado):** UniFFI `=0.33.0` (MPL-2.0) como mecanismo principal, JNA `5.17.0` (se elige Apache-2.0) y Kotlin stdlib; JNI manual solo como escape acotado dentro de `tivirust-ffi`; `tivirust-ffi` es el único punto de la frontera y la única crate que puede justificar `unsafe`; `uniffi-bindgen` es herramienta de build y **no entra en el APK**.
- **ADR-0002 (condicionada a TV real):** Compose for TV (`androidx.tv`) sobre Kotlin; no se implementa NSH ni un reproductor propio.
- **ADR-0006 (aceptado):** `rusqlite` `bundled` + AES-256-GCM de campo con claves envueltas por KEK de Android Keystore; sin SQLCipher en el MVP. Las crates que materialicen el cifrado y el cliente HTTP/TLS de Xtream se justificarán y fijarán en sus PRs antes de entrar en el lock/BOM.
- **ADR-0004/0005:** TiviMate como referencia de producto/UX/visual consultada, sin copiar expresión; assets abiertos aprobados: Phosphor Icons (MIT), Roboto y fallback Noto Sans (OFL-1.1), Material Symbols (Apache-2.0) como alternativa. No se usan fuentes/iconos propietarios ni recursos de TiviMate.
- **Media3** (Apache-2.0) y **AndroidX/Compose/Kotlin** (Apache-2.0); **Gradle/AGP** (Apache-2.0) y **JDK 21 solo como toolchain de build** (`GOV-07`/`DI-4`; no se empaqueta). Las versiones de referencia de los spikes (Media3 1.6.1, Compose BOM 2024.12.01, `androidx.tv:tv-material` 1.0.1, Kotlin 2.0.21, AGP 8.7.3, Gradle 8.9) no son automáticamente las de producto: se fijan en #30/#36, se reflejan en el lock y en el SBOM, y cualquier cambio relevante se justifica.

**Reglas de incorporación:**

1. Toda dependencia nueva se justifica por un problema real, licencia compatible y coste de mantenimiento (AGENTS.md §1.5); si es relevante o poco habitual, ADR. Nada de SDKs de analytics, ads, crash reporting, telemetría, billing o nube.
2. En el mismo PR que la incorpora se actualizan `docs/compliance/dependency-inventory.md`, `docs/compliance/third-party-notices.md`, `docs/compliance/asset-register.md` si son assets, el lockfile y el SBOM correspondiente; se ejecuta `python3 tools/sbom/validate_sbom.py --check` y, cuando exista, la validación del SBOM de producto/APK. Las altas fuera de ADR-0004 o con licencia nueva exigen owner y, si procede, ADR (`GOV-03`).
3. **SBOM:** el SBOM raíz actual (workspace Rust) se mantiene y seguirá siendo reproducible; el SBOM de producto debe cubrir el workspace, las dependencias Android/Kotlin/Rust/FFI y los artefactos nativos que viajen en el APK, con un perfil de producto definido y validado en CI (#36). El SBOM del APK del spike ([APK-SBOM](../compliance/sbom/APK-SBOM.md), perfil propio, 12 componentes) es evidencia de laboratorio, **no** el SBOM de producto; no se declara validación oficial CycloneDX. `tools/sbom/` y sus validadores se amplían si hace falta, con tests.
4. **`NOTICE`/avisos y assets:** cuando exista APK de producto se valora `NOTICE` raíz y se incluyen los textos de licencias/atribuciones exigidos (incluidos los de JNA y UniFFI); los assets abiertos se registran con origen, versión, licencia, copyright y hash; no se versionan capturas de TiviMate ni informes internos.
5. **FFmpeg** no se adopta sin ADR, evidencia en TV real y revisión legal/patentes (`GOV-04`); el `ffmpeg`/`ffprobe` 8.0.1 de los fixtures es herramienta de host, no dependencia de producto.
6. **Revisión legal profesional (`GOV-04`)** antes de la primera release pública (similitud/*trade dress*/marca, licencias/avisos, patentes si procede) y antes de adoptar FFmpeg o redistribuir componentes del SDK. La revisión de ingeniería de [compliance](../compliance/README.md) no es dictamen legal ni certificación.
7. **Firma y release:** el artefacto de QA de Fase 1 puede ir firmado con clave de desarrollo; la custodia de claves, la firma de release y la publicación se deciden antes de la primera release (no en este plan). Los secretos nunca entran en Git ni en logs.

## 10. Evidencia, «no verificado» y clean-room

- **Formato:** toda evidencia de reproducción, UI, rendimiento o E2E usa la ficha de [testing.md](../testing.md) §6 (fecha, dispositivo real o emulador, fabricante/modelo/ID, Android/API, ABI, pantalla/red, build/commit/SHA-256, duración, carga/dataset/`manifest_sha256`, resultado, métricas, evidencia saneada, limitaciones).
- **Etiquetas:** «TV real», «emulador Android TV», «emulador Android con perfil TV (no TV real)», «emulador de teléfono (no válido para TV)» o «escritorio»; nunca se presenta un emulador como TV real. Los resultados de emulador se conservan y no se borran.
- **18/20:** solo sobre los 20 jugables (S01–S14 + S21–S26); S15–S20 aparte (4 error + 2 recuperación), nunca como éxitos; no se declara 18/20 sin 18 ejecuciones identificadas de 1 h (build, dispositivo, duración real, `manifest_sha256`, fecha) o decisión explícita del owner.
- **Datos:** solo sintéticos (`.invalid`, `.test`, loopback), generados con semilla y `manifest_sha256`; nada de listas, proveedores, credenciales, backups `.tmb`, tokens ni capturas con datos personales; logs saneados; los crudos y APKs viven en `local/` (ignorado) y no se versionan.
- **No verificado:** si no se ejecutó, se escribe «no verificado» y por qué; no se maquilla ni se rellena con intuición. Los fallos se diagnostican por causa (dispositivo, red, fixture, reproductor, harness) y se separan de los resultados OK.
- **Clean-room:** TiviMate es la referencia de producto/UX/visual y se consulta para reproducir comportamiento y acabado; la implementación, assets, textos, iconos y marca son propios. Se registra la referencia consultada, la paridad esperada y las desviaciones; no se copian archivos ajenos ni se versionan capturas de TiviMate. Los informes internos y análisis de costes quedan fuera y no se leen.
- **Revisión:** la evidencia la revisa alguien distinto de quien la produce; CI verde, DCO y revisión independiente son condiciones de merge. Un emulador o una captura no se convierten en «hecho» por repetirlos en un PR.

## 11. Gobernanza del plan y referencias

- Este plan es una propuesta operativa para AG-010: se revisa y aprueba (o enmienda) junto con el alcance Must/Should/Won't al cerrar el gate. Cambios de alcance, licencia, marca, presupuesto o ADR aceptadas son del owner; cambios de orden, write scopes y descomposición del Lead, con el owner informado si afectan a alcance/calendario.
- Si la evidencia de TV real o de Fase 1 contradice una previsión, se actualiza este plan y se documenta la causa; no se fuerza la realidad para encajar el plan.
- **Referencias:** [product-brief](../product-brief.md) · [roadmap](../roadmap.md) · [architecture](../architecture.md) · [testing](../testing.md) · [visual-spec](../visual-spec.md) · [design/qa-checklist](../design/qa-checklist.md) · [runbook de TV real](tv-real-validation.md) · [decisions/2026-12-25-continuacion-fase-0](../decisions/2026-12-25-continuacion-fase-0.md) · [ADR-0002](../adr/0002-ui-shell-spike.md) · [ADR-0006](../adr/0006-persistence-and-credentials.md) · [ADR-0007](../adr/0007-ffi-boundary.md) · [compliance](../compliance/README.md) · [backlog](../agents/backlog.md) · [status](../agents/status.md).
