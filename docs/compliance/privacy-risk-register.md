# Registro de riesgos de privacidad: credenciales, backups y logs

**Estado:** revisión preliminar de ingeniería (Fase 0) · **Fecha:** 2026-12-24 · **Base:** `1c04776` · **Issue:** [#8](https://github.com/skttbv/TiviRust/issues/8)

**Ámbito:** riesgos y controles a alto nivel. Este documento **no** es un modelo de amenaza, un diseño de persistencia ni un dictamen legal. El modelo de amenaza y el diseño detallado de persistencia, cifrado y credenciales corresponden a **AG-007** ([#18](https://github.com/skttbv/TiviRust/issues/18)); aquí no se elige motor, esquema, algoritmo, formato de backup ni mecanismo concreto de Keystore.

> **Estado real a la fecha de la revisión.** Todavía no existe app Android/APK, ni almacenamiento, ni backups, ni código de runtime que maneje credenciales. Lo que sigue es un registro anticipatorio basado en los requisitos ya documentados. Ningún control de este registro está implementado ni ha podido verificarse en ejecución. Es una revisión de ingeniería documentada, no una afirmación de cumplimiento ni de seguridad.

## 1. Alcance y método

- **Activos considerados:** URLs de fuentes que pueden llevar usuario, contraseña, tokens o parámetros secretos; configuración de fuentes; listas, EPG, favoritos, historial, grabaciones y ajustes; backups y exportaciones; logs, mensajes de error, capturas e informes de fallo; secretos de firma y de CI.
- **Fuentes revisadas:** [`AGENTS.md`](../../AGENTS.md) (regla 8 y reglas de licencias/procedencia), [`docs/product-brief.md`](../product-brief.md), [`docs/architecture.md`](../architecture.md) (sección «Datos y seguridad»), [`SECURITY.md`](../../SECURITY.md), [`docs/clean-room.md`](../clean-room.md), [`docs/roadmap.md`](../roadmap.md), [`docs/development.md`](../development.md), [`CONTRIBUTING.md`](../../CONTRIBUTING.md), las plantillas de issue/PR y `.gitignore`. Se ha revisado el `Cargo.lock` actual: solo hay dos paquetes propios; no hay dependencias de runtime de terceros que puedan recolectar datos.
- **Método:** revisión documental de activos, superficies de exposición y controles existentes; se proponen controles y responsables. No se han leído informes internos ni análisis de costes, y no se ha usado ningún dato, lista, URL ni credencial real.
- **Criterio de estado:** «cubierto por política» significa que existe una regla documentada, no que esté implementada o probada; «propuesto» significa que el control está recomendado pero no aplicado; «decisión del owner» y «AG-007» indican quién debe resolverlo.
- **Fuera de alcance:** modelo de amenaza y diseño criptográfico (AG-007); detalles de empaquetado, firma y custodia de claves (AG-006, [#4](https://github.com/skttbv/TiviRust/issues/4)); seguridad del sistema operativo, root, malware o dispositivos comprometidos; análisis legal de privacidad; auditoría de dependencias o CVE; implementación y pruebas en dispositivo (no hay app todavía).
- **Criterio de probabilidad/impacto (P/I):** cualitativo y orientativo (Alta/Media/Baja), útil para priorizar; no es una puntuación de riesgo formal.

## 2. Activos y superficies de exposición

| Activo | Ejemplos | Sensibilidad | Dónde puede aparecer |
|---|---|---|---|
| Credenciales de fuente | usuario:contraseña en URL, token Xtream, query string, cabeceras | Alta | ajustes, base local, logs, errores, backups, portapapeles, capturas |
| Configuración de fuentes | host, usuario, ruta, proveedor | Media | ajustes, logs, issues/capturas |
| Datos de uso | listas, EPG, favoritos, historial, grabaciones, ajustes | Media | almacenamiento local, backups, logs de depuración |
| Backups y exportaciones | copia de ajustes/base, `.tmb` u otros formatos de terceros | Alta si incluyen credenciales | almacenamiento compartido, nube, dispositivo de otra persona |
| Logs y diagnósticos | logcat, mensajes de error, stack traces, bug reports, capturas | Alta si incluyen URLs completas | logcat, consola, issues, adjuntos, capturas de pantalla |
| Secretos de build y CI | keystore de firma, tokens de publicación | Alta | repositorio, CI, artefactos, variables de entorno |

TiviRust **no** tiene backend, cuentas, publicidad ni telemetría; por diseño no existe un activo de «perfil de usuario» en servidores del proyecto. Cualquier envío de datos a un servicio propio o de terceros sería un cambio de alcance y requeriría decisión del owner y revisión de privacidad.

## 3. Riesgos y controles

Los controles se etiquetan con `C1`–`C11` y se detallan en la sección 4. La columna «Controles» mezcla lo ya exigido por la documentación con lo propuesto; el estado indica si está cubierto, propuesto o pendiente de otra tarea.

### 3.1 Credenciales

| ID | Riesgo | P/I | Controles | Responsable propuesto | Estado |
|---|---|---|---|---|---|
| PRIV-01 | URL completa con credenciales en logs de red, errores, trazas o logcat; queda expuesta en el dispositivo o en un informe de fallo. | Alta/Alta | C1, C2, C3; regla 8 de `AGENTS.md`; `architecture.md` exige no imprimir URLs completas y mostrar versión saneada | Implementadores Rust/Android; revisor independiente | Propuesto (sin runtime que verificar) |
| PRIV-02 | Credenciales o URLs reales en issues, PRs, fixtures, tests, commits o capturas. | Media/Alta | C3, C9; `.gitignore` para `.env`, `*.m3u`, `*.tmb`, `local/`; fixtures sintéticos `.invalid`/`.test`; casillas de plantillas | Contribuyente, revisor, owner | Cubierto por política y revisión; automatización de secret scanning propuesta (C7) |
| PRIV-03 | Credenciales almacenadas en claro en preferencias, base de datos o exportaciones, accesibles por copia, root o backup. | Media/Alta | C4; `architecture.md` exige protección en reposo (Keystore del host y/o cifrado a nivel de campo/SQLCipher), pero el diseño está sin cerrar | AG-007 (diseño); owner (aceptación); host Android | Abierto; bloqueado por AG-007 |
| PRIV-04 | Fuga por superficies de UI o sistema: portapapeles, Intents, componentes exportados, notificaciones, miniaturas o pantalla de recientes. | Media/Media | C1, C8; no registrar secretos | Implementadores Android/UI; revisor | Propuesto |
| PRIV-05 | Un SDK, herramienta de crash reporting o dependencia envía credenciales o datos de uso a un tercero no previsto. | Baja/Alta | C6, C7, C9; alcance excluye telemetría/publicidad; se revisan dependencias y SBOM | Owner; revisor; implementadores | Cubierto por alcance; verificar en cada dependencia nueva |
| PRIV-06 | La UI muestra la URL completa o la contraseña en claro por defecto, y un usuario la comparte en una captura o issue. | Media/Media | C1, C8 | Implementadores UI/Android | Propuesto |
| PRIV-18 | Credenciales en tránsito: envío por HTTP claro, redirección a otro host, proxy no confiable, validación TLS desactivada o entrega de la URL completa a un reproductor externo/cast. | Media/Alta | C12, C1, C6; `architecture.md` exige clientes HTTPS verificados, control de redirecciones y no desactivar la validación de certificados | AG-007; AG-002; implementadores; revisor | Propuesto; AG-007/AG-002 |

### 3.2 Backups y exportaciones

| ID | Riesgo | P/I | Controles | Responsable propuesto | Estado |
|---|---|---|---|---|---|
| PRIV-07 | El backup automático de Android, la transferencia entre dispositivos o la copia en nube incluye la base o preferencias con credenciales. | Media/Alta | C4, C10; local-first y datos en el dispositivo; reglas de backup de Android aún no definidas | AG-007; host Android; owner | Abierto; decisión del owner (D1) |
| PRIV-08 | Una exportación manual del usuario contiene credenciales en claro o las restaura sin aviso; el fichero se comparte o se sube a la nube. | Media/Alta | C4, C5, C3; el criterio de salida de Fase 2 ya exige no escribir secretos en claro fuera del dispositivo | AG-007; owner; implementador | Abierto; decisión del owner (D2); Fase 2 |
| PRIV-09 | Un backup `.tmb` u otro formato de terceros introduce datos personales, credenciales o material no licenciado; el fichero acaba en el repositorio o en un issue. | Media/Media | C9; `.gitignore` ignora `*.tmb` y `local/`; el clean-room exige revisión específica de licencia, procedencia y privacidad antes de aceptar formatos de backup de terceros | Owner; revisión específica de licencia/procedencia | Política existente; diseño futuro; decisión del owner (D5) |
| PRIV-10 | Backups locales en almacenamiento compartido, accesibles por otras apps o por ADB, o sin cifrar. | Media/Alta | C4, C5, C10 | AG-007; host Android | Abierto; bloqueado por AG-007 |
| PRIV-11 | Copias del sistema operativo, `adb backup`, root o nube del fabricante eluden los controles de la app; se percibe una protección que la app no puede garantizar. | Media/Media | C4, C10; documentar límites; no prometer más de lo que Android permite | AG-007; owner | Abierto; se documentarán límites |

### 3.3 Logs, diagnósticos y capturas

| ID | Riesgo | P/I | Controles | Responsable propuesto | Estado |
|---|---|---|---|---|---|
| PRIV-12 | Logs persistentes o rotados con URLs, tokens o datos de uso; retención indefinida o sin control del usuario. | Media/Media | C1, C2, C8; no hay política de retención todavía | Implementadores; owner | Propuesto; decisión del owner (D3) |
| PRIV-13 | Crash/ANR, logcat del sistema, bug reports o capturas contienen datos sensibles; un informe voluntario los comparte. | Media/Media | C2, C6, C8; sin telemetría; plantillas de issue piden datos sintéticos y evidencia saneada | Implementadores; owner; revisor | Política de no telemetría; controles propuestos |
| PRIV-14 | Logs, artefactos de CI o tests con datos reales, o tests que llaman a servicios reales. | Baja/Media | C3, C9; los tests no acceden a Internet y los fixtures son sintéticos | Contribuyente; CI; revisor | Cubierto por política; revisión por PR |
| PRIV-15 | Capturas o vídeos de demostración con credenciales o nombres de proveedor reales se publican en docs, PR o release. | Media/Media | C3, C8, C9; capturas publicadas solo con datos inventados | Contribuyente; revisor; owner | Cubierto por política; revisión por PR |

### 3.4 Cadena de suministro y secretos de build

| ID | Riesgo | P/I | Controles | Responsable propuesto | Estado |
|---|---|---|---|---|---|
| PRIV-16 | Secretos de firma o tokens de CI en el repositorio, historial o artefactos; o una dependencia de terceros añade red/telemetría o cambia términos de privacidad. | Baja/Alta | C6, C7, C9; `.gitignore` para keystores/`.env`/secretos; custodia de firma pendiente de AG-006; revisión de licencias/SBOM | AG-006; owner; revisor | Política existente; custodia pendiente AG-006; secret scanning propuesto (C7) |

### 3.5 Datos del usuario y ciclo de vida

| ID | Riesgo | P/I | Controles | Responsable propuesto | Estado |
|---|---|---|---|---|---|
| PRIV-17 | Al eliminar una fuente o desinstalar no se borran credenciales/datos asociados; o no hay forma local de exportar/borrar datos. | Media/Media | C11; `architecture.md` exige datos de usuario exportables/borrables en local | AG-007; implementadores; owner | Requisito existente; verificación futura |

## 4. Controles propuestos

> Son recomendaciones de ingeniería para AG-007 y para la implementación. No se ha decidido aquí el motor de persistencia, el cifrado ni el formato de backup; varias dependen de esa decisión. Ninguno se declara implementado.

- **C1 — Saneado en la frontera de credenciales.** Tratar toda URL de fuente como secreta: no imprimirla completa; usar una representación saneada (por ejemplo, esquema y host, o una etiqueta) en logs, errores y UI; nunca incluir usuario, contraseña, query ni token. Los tipos que envuelvan secretos no deben volcarlos en `Debug`/`Display`; el requisito concreto se fijará en AG-007 y en la implementación.
- **C2 — Logging mínimo por allowlist.** Sin logs de depuración en release; no volcar cabeceras, cuerpos, URLs completas ni listas; niveles y campos permitidos explícitos. Si se habilitan logs persistentes, deben ser opt-in, locales, saneados y con retención limitada (decisión D3).
- **C3 — Datos sintéticos y pruebas de redacción.** Fixtures y ejemplos con dominios `.invalid`/`.test` y secretos inventados; tests que comprueben que un secreto sintético no aparece en mensajes de error ni logs; sin llamadas a red en tests; sin listas reales.
- **C4 — Protección en reposo y backups del sistema definidos en AG-007 antes de almacenar credenciales.** Datos sensibles en almacenamiento privado de la app; reglas de auto backup/transferencia (`allowBackup`, `dataExtractionRules` o equivalente) que excluyan credenciales; claves no exportables (Keystore) y/o cifrado; el mecanismo concreto lo decide AG-007 y lo aprueba el owner. Debe probarse que un backup automático no extrae secretos.
- **C5 — Backups y exportaciones explícitos y mínimos.** Por defecto sin credenciales; si el owner aprueba incluirlas, cifradas con contraseña del usuario, con aviso claro y fuera de almacenamiento compartido. Restauración validada; al borrar una fuente se borran o invalidan sus credenciales.
- **C6 — Sin telemetría ni SDKs de analytics/publicidad/crash reporting.** Cualquier envío de datos a un servidor propio o de terceros requiere decisión del owner y revisión de privacidad; la red solo habla con las fuentes configuradas por el usuario. Revisar esta condición al evaluar cada dependencia.
- **C7 — Higiene de cadena de suministro y secretos.** Nada de secretos en repo/CI; custodia de firma en AG-006; revisión de licencias/SBOM/avisos; evaluar secret scanning y una comprobación DCO automatizada (propuesta coordinada con [`governance-review.md`](governance-review.md)); revisar la superficie de privacidad de cada dependencia nueva.
- **C8 — Higiene de UI y superficies del sistema.** No mostrar credenciales en claro por defecto; enmascarar contraseña/token; no pasar secretos en Intents, notificaciones o portapapeles (o limpiar el portapapeles); evaluar `FLAG_SECURE` en pantallas sensibles; capturas y demostraciones solo con datos inventados.
- **C9 — Revisión por PR y registro.** La plantilla de PR pide confirmar procedencia, licencias, assets de terceros, SBOM y ausencia de datos reales; revisión independiente; el issue y el handoff registran riesgos y decisiones. Enlazar este registro cuando el cambio afecte a credenciales, backups o logs.
- **C10 — Límites del sistema y expectativas.** Los backups del sistema operativo, `adb backup`, root, malware o un dispositivo desbloqueado quedan fuera del control de la app. Documentar qué protege la app y qué no; no prometer cifrado ni seguridad no verificados.
- **C11 — Control del usuario sobre sus datos.** Exportar/borrar datos en local; al eliminar una fuente, eliminar o invalidar sus credenciales y datos asociados; documentar el alcance del borrado. Sin nube ni cuentas del proyecto.
- **C12 — Transporte y terceros.** TLS verificado por defecto, sin desactivar la validación de certificados; redirecciones limitadas a esquemas/hosts esperados; timeouts y límites de tamaño; no enviar credenciales a hosts no configurados; no entregar URLs completas a reproductores externos, cast o notificaciones sin sanear; revisar proxies y entrega al reproductor en AG-007/AG-002.

## 5. Decisiones que necesita el owner

| ID | Decisión | Opciones y recomendación | Coste / momento |
|---|---|---|---|
| D1 | ¿Los backups automáticos/transferencia de Android pueden incluir datos de TiviRust? | Recomendación: excluir credenciales y datos sensibles (o deshabilitar el auto backup de la app); nunca subirlos a nube del proyecto. Alternativa: permitir solo datos no sensibles. | Bajo en diseño; probar en dispositivo antes de Fase 1. Insumo para AG-007. |
| D2 | ¿Puede un backup manual incluir credenciales? | Recomendación: no por defecto; si se incluye, exportación cifrada con contraseña, aviso explícito y fuera de almacenamiento compartido. Alternativa: backups solo de ajustes no secretos. | Fase 2; diseño en AG-007. |
| D3 | ¿Se permiten logs persistentes o diagnóstico en release? | Recomendación: no por defecto; si se habilita diagnóstico, opt-in, local, efímero, saneado y con retención limitada. Alternativa: solo logcat de desarrollo. | Bajo; antes de Fase 1. |
| D4 | ¿Se mantiene la prohibición de telemetría/crash reporting de terceros? | Recomendación: sí, sin excepciones; cualquier cambio sería de alcance y requeriría ADR y revisión de privacidad. | Sin coste mientras no se proponga. |
| D5 | ¿Se admitirá importación de backups de terceros (`.tmb` u otros)? | Recomendación: fuera de alcance hasta Fase 2 y sujeta a revisión específica de licencia, procedencia y privacidad; no aceptar sin ella. | Diseño futuro; revisión legal/procedencia. |
| D6 | ¿Se automatiza secret scanning y comprobación DCO en CI? | Recomendación: sí antes de abrir contribuciones; requiere tocar workflow/scripts congelados en esta sesión (ver [`governance-review.md`](governance-review.md)). | Bajo; decisión de gobernanza. |
| D7 | ¿Dónde se publican los avisos/licencias de terceros y qué gate de release se exige? | Recomendación: registro en [`third-party-notices.md`](third-party-notices.md) y verificación antes de cada release; ver propuesta en `governance-review.md`. | Bajo; antes de la primera release. |

## 6. Riesgos residuales y límites

- No hay app ni runtime: **no se ha verificado** ningún control en ejecución, ni en emulador, ni en TV real. Este registro no sustituye a las pruebas de privacidad ni al modelo de amenaza de AG-007.
- No se decide aquí el motor de persistencia, el cifrado, el formato de backup ni el mecanismo de Keystore. Las recomendaciones C4/C5/D1/D2 son insumos para AG-007 y para el owner; hasta que exista ese ADR, el riesgo de almacenamiento y backup sigue abierto.
- La revisión es documental y **no es asesoramiento legal**. No cubre obligaciones legales de privacidad por jurisdicción, protección de datos, ni seguridad del sistema operativo, del firmware de la TV, de root o de un dispositivo comprometido.
- La redacción de secretos es una propiedad que debe probarse con tests y revisión; puede fallar por un log añadido en el futuro. Se recomienda un test de redacción y una revisión específica antes de la primera release.
- Dependencias futuras pueden introducir SDKs, red o recolectores de datos no previstos; la revisión de privacidad debe acompañar a la revisión de licencias/SBOM.
- Los riesgos residuales aceptados tras las decisiones D1–D7 deben quedar reflejados en AG-007 y en las notas de release; este documento no los acepta en nombre del owner.

## 7. Seguimiento y verificación

- **Traspaso a AG-007 (#18):** usar este registro como entrada para el modelo de amenaza y el diseño de persistencia/cifrado; AG-007 debe mapear cada control C4/C5/C11 y las decisiones D1/D2 a su diseño y pruebas.
- **Verificación futura mínima:** test con un secreto sintético que no aparezca en logs/errores; comprobar que el auto backup no incluye credenciales; probar exportación/importación con datos sintéticos; revisar logs de release; revisar que las dependencias nuevas no añaden red no deseada; revisar TLS, redirecciones y entrega a reproductor externo/cast con datos sintéticos y un host `.invalid`.
- **Actualización:** al aceptarse AG-007, al añadirse una fuente, backup, log persistente o dependencia que toque estos activos, y antes de cada release. No incluir nunca datos, URLs ni credenciales reales en este registro.
- **Comandos ejecutados para esta revisión:** revisión documental y `python3 scripts/check-docs.py` (ver la sección de verificación de [`README.md`](README.md)). No aplica `./scripts/check.sh` a este documento salvo como parte del gate global del PR.

## 8. Documentos relacionados

- [`README.md`](README.md) — resumen, método, hallazgos y mapa de la revisión.
- [`dependency-inventory.md`](dependency-inventory.md) — inventario de licencias y fuentes.
- [`governance-review.md`](governance-review.md) — clean-room, DCO, plantillas, avisos y política de assets.
- [`third-party-notices.md`](third-party-notices.md) — registro inicial de avisos de terceros.
- [`sbom/README.md`](sbom/README.md) — SBOM inicial reproducible y sus límites.
- [`../architecture.md`](../architecture.md) — datos y seguridad; decisiones abiertas.
- [`../roadmap.md`](../roadmap.md) — Fase 2 (backup/restauración), criterios de release.
- [`../../SECURITY.md`](../../SECURITY.md) — canal privado para vulnerabilidades y procedencia.
- [`../clean-room.md`](../clean-room.md) — datos, seguridad y contenido.
- [Issue #18](https://github.com/skttbv/TiviRust/issues/18) (AG-007) · [Issue #4](https://github.com/skttbv/TiviRust/issues/4) (AG-006) · [Issue #8](https://github.com/skttbv/TiviRust/issues/8)
