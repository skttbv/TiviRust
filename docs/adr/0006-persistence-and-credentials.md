# ADR-0006: Persistencia local con SQLite, identidad estable de canales y credenciales protegidas

- **Estado:** Propuesto — pendiente de aceptación del owner
- **Fecha:** 2026-12-24
- **Ámbito:** datos, seguridad, arquitectura
- **Relacionados:** issue [#18](https://github.com/skttbv/TiviRust/issues/18), [ADR-0001](0001-rust-first-android-host.md), [ADR-0002](0002-ui-shell-spike.md), [ADR-0003](0003-license.md), [Arquitectura](../architecture.md), [Anexo de evidencia](../spikes/persistence.md), AG-001, AG-003, AG-009

## Contexto

TiviRust guarda en el dispositivo fuentes, canales, grupos, EPG, favoritos, historial y ajustes sin backend, cuenta ni telemetría. La [arquitectura](../architecture.md) ya fija las restricciones: local-first; SQLite con migraciones versionadas y pruebas de actualización; credenciales y URLs con credenciales protegidas en reposo; datos de usuario borrables; `tivirust-core` sin I/O ni runtime asíncrono; host Android fino y Rust-first. La shell de UI ([ADR-0002](0002-ui-shell-spike.md), AG-001) y la frontera FFI (AG-003) siguen abiertas: esta decisión no las prejuzga. El escenario de referencia es **3.000 canales y 50.000 programas**.

Hechos que condicionan la decisión:

- Android no ofrece una versión de SQLite uniforme entre versiones y fabricantes; la persistencia debe comportarse igual en todos los dispositivos y poder probarse en escritorio.
- Las URLs de fuentes, EPG, streams y logos suelen llevar usuario, contraseña o token en `userinfo`, ruta o query. Tratarlas como metadatos normales las filtraría a logs, backups y copias del fichero.
- El host Android es dueño de las APIs de plataforma (Keystore, backup, almacenamiento) y el núcleo de dominio no puede depender de ellas.
- No hay runtime asíncrono ni ORM decididos; cada dependencia debe justificarse por problema real, licencia compatible y coste de mantenimiento.
- La base es de un solo usuario y un solo proceso; no hay servidor ni acceso concurrente de red.

### Requisitos

| ID | Requisito |
|---|---|
| R1 | Todo dato de usuario vive en almacenamiento privado de la app; sin red para leerlo, sin cuenta y sin telemetría. |
| R2 | SQLite con migraciones versionadas, transaccionales y probadas; una actualización no pierde datos ni deja la base a medias. |
| R3 | Credenciales y URLs con credenciales protegidas en reposo; nunca en logs, errores, fixtures ni copias no controladas. |
| R4 | La identidad de un canal sobrevive a refrescos, renombrados y colisiones sin perder favoritos, historial ni ajustes; preferimos no asociar a asociar mal. |
| R5 | 3.000 canales y 50.000 programas se consultan y actualizan con holgura en una TV de gama media; la guía no carga días completos en memoria. |
| R6 | `tivirust-core` sigue sin I/O, Android, red ni runtime asíncrono; la persistencia es un adaptador; Keystore pertenece al host. |
| R7 | Android TV 9–15, `arm64-v8a` y `armeabi-v7a`; build reproducible y dependencias compatibles con GPL-3.0-or-later. |
| R8 | Los datos son borrables y, cuando exista backup, exportables de forma controlada; nada sensible sale del dispositivo por defecto. |
| R9 | Fallos de clave, fichero corrupto o versión futura producen errores explícitos y recuperables, nunca un `panic` ni un borrado silencioso. |
| R10 | Sin `unsafe` en crates propias; las dependencias con FFI se justifican, fijan y revisan (licencia, mantenimiento, avisos). |

La comparación con fuentes, versiones y fechas, el DDL completo, las reglas de identidad, las matrices de pruebas/rendimiento y el registro de riesgos están en el [anexo de evidencia](../spikes/persistence.md). Aquí queda la decisión y su justificación.

## Decisión

Se propone, pendiente de aceptación del owner:

1. **SQLite embebido con `rusqlite` síncrono** (feature `bundled`, versión fijada), sin SQLCipher en el MVP, en una futura crate `tivirust-storage`.
2. **Cifrado a nivel de campo con AES-256-GCM** para todo lo que sea secreto, con claves aleatorias envueltas por una **clave no exportable de Android Keystore**; la base no se cifra entera.
3. **Identidad de canal por `id` sustituto estable** más señales jerárquicas y alias, con reglas conservadoras ante colisiones, renombrados y desapariciones.
4. **Migraciones versionadas e inmutables** con `schema_migrations` + `PRAGMA user_version`, una transacción por migración, copia previa verificada y pruebas de actualización.

### 1. Motor: `rusqlite` con SQLite embebido

- `tivirust-storage` usa `rusqlite` con la feature `bundled` (`libsqlite3-sys` compila SQLite 3.55.0; versión fijada en `Cargo.lock`). No se usa el SQLite del sistema ni un ORM. `rusqlite` 0.44.0 es MIT, con MSRV 1.89 (la toolchain del repo es 1.98.1) y mantenimiento activo; la evidencia de versiones es del 2026-12-24 y se revalida al fijar el lockfile.
- **API síncrona.** Las llamadas se ejecutan fuera del hilo de UI (hilo de E/S del host o pool de bloqueo si la capa de aplicación adoptara async más adelante). `tivirust-core` no conoce el runtime ni la base de datos.
- **Una conexión de escritura** propiedad del adaptador, serializada; `PRAGMA journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000`, `trusted_schema=OFF`. `synchronous=NORMAL` en operación y `FULL` durante migraciones (el compromiso de durabilidad se revisa con medición). Lecturas con WAL sin un pool sobredimensionado.
- **Migrador propio** con `PRAGMA user_version` y `schema_migrations`: `rusqlite_migration` 2.9.0 no es compatible con rusqlite 0.44 (pide `^0.43.0`) y además se necesitan comprobaciones de checksum, backup, downgrade y timeout que un runner genérico no cubre. `sqlx` se descarta para el MVP (ver alternativas).
- Los nombres de crate y módulo son orientativos; la creación de `tivirust-storage` y sus dependencias exactas se hará en Fase 1 con sus pruebas.

### 2. Credenciales: cifrado de campo + Android Keystore, sin SQLCipher en el MVP

- **Qué se cifra:** la URL completa de la fuente (M3U o base Xtream), usuario y contraseña Xtream, la URL de EPG, la URL de cada stream y las URLs de logo e icono EPG. Es decir, todo lo que pueda otorgar acceso o contener credenciales. Los secretos se guardan como **sobres cifrados centralizados** (`secret_envelopes`) referenciados por `*_secret_id`; ninguna tabla de dominio tiene columnas de URL, usuario o contraseña, y los textos libres de EPG no se usan como almacén de URLs.
- **Qué queda en claro:** nombre de fuente, host saneado (`host[:port]`, sin esquema, ruta, query ni userinfo), nombre de canal, `tvg-id`, `stream_key`, grupo, título/descripción de EPG, favoritos, historial y ajustes no secretos. Es una decisión explícita: el fichero revela catálogo y hábitos, no credenciales.
- **Cifrado:** AES-256-GCM por campo, nonce de 96 bits aleatorio por cifrado y tag de 128 bits; AAD que liga versión de formato, propósito y propietario (tabla, id y campo), de modo que un sobre no se puede trasplantar a otra fila. La huella de URL usa HMAC-SHA-256 con una clave de dispositivo, no un hash desnudo de una URL que puede ser secreta.
- **Claves:** una KEK AES-256-GCM no exportable en Android Keystore (alias versionado) envuelve dos claves aleatorias de 32 B: la de cifrado de campos y la de huella. Solo se guarda el material envuelto (`crypto_keys`); la KEK nunca sale de Keystore. La KEK no exige autenticación de usuario por uso, para no romper refrescos ni reproducción desatendidos. StrongBox se intenta si el dispositivo lo ofrece y, si no, se usa TEE o software; se consulta `KeyInfo.getSecurityLevel()`/`isInsideSecureHardware()` y **no se afirma hardware-backed** sin medirlo. No se usa `setUnlockedDeviceRequired`: la referencia oficial documenta bugs en Android 12–14 y recomienda solo Android 15+.
- **Rotación:** el sobre lleva `key_id`. Rotar la clave de campos es crear la nueva, recifrar los sobres y retirar la vieja; rotar la de huella recalcula `url_fingerprint` desde las URLs actuales descifradas y descarta los alias `url_fp` históricos (no se guardan las URLs viejas; se conservan los alias `tvg_id` y `name_group`). Rotar la KEK es reenvolver las claves con un alias nuevo. Los costes son proporcionales a los campos secretos, no a los 50.000 programas.
- **Pérdida o invalidación de clave:** se conserva la base y se devuelve un error tipado; los datos no secretos siguen legibles y la UI pide reintroducir credenciales. No hay fallback a texto claro ni borrado automático. Un backup restaurado en otra TV cae previsiblemente en este flujo porque la Keystore no viaja (inferido de la documentación; pendiente de probar en dispositivo).
- **Backups y logs:** se excluye la base y cualquier fichero con secretos de Android Auto Backup y de la transferencia entre dispositivos con `android:allowBackup="false"` **más** `dataExtractionRules` y `fullBackupContent` (en Android 12+ algunos OEM permiten D2D aunque `allowBackup=false`). El MVP no ofrece backup. El cifrado no sanea logs: nunca se registra una URL completa, un token o una contraseña; se usan tipos con `Debug`/`Display` redactados, un origen saneado para UI/logs, errores con código propio y ninguna telemetría ni crash reporting de terceros.
- **SQLCipher se descarta en el MVP.** Protege toda la base (incluido historial), pero exige compilar SQLCipher y OpenSSL para Android en el camino Rust —rusqlite 0.44 embebe SQLCipher 4.21.0, un minor por detrás de la última estable— o mover la persistencia a Kotlin con `sqlcipher-android`, lo que choca con Rust-first. Además `PRAGMA rekey` reescribe toda la base, la pérdida de la clave dejaría inservible todo el catálogo y tampoco protege logs, memoria ni red. Se reconsiderará en un ADR nuevo si el owner exige confidencialidad de metadatos/historial o backup local cifrado; el anexo detalla la comparación.

### 3. Modelo de datos e identidad de canales

- **Esquema inicial** (DDL completo en el [anexo](../spikes/persistence.md)): `sources` y `epg_sources` (con sus `*_secret_id`), `secret_envelopes`, `groups`, `channels`, `channel_aliases`, `source_epg_sources`, `epg_channels`, `epg_programs`, `channel_epg_links`, `favorites`, `watch_history`, `settings`, `refresh_runs`, `crypto_keys`, `secret_purposes`, `schema_migrations` y `meta`. Tablas `STRICT`, PK enteras sustitutas, FKs activas con `ON DELETE` explícito, fechas epoch UTC en segundos y CHECK de invariantes.
- **Identidad por fuente.** El mismo canal en dos fuentes son dos filas; no hay fusión entre fuentes en el MVP. `channels.id` es opaco y estable; favoritos, historial y EPG lo referencian con FK. Un refresco no reutiliza ni renombra ids, y `sources`/`channels` toman sus ids de un contador monótono en `meta` para no reciclarlos tras borrar o purgar.
- **Señales y normalización:** `stream_key` (Xtream `stream_id`), `tvg-id` (trim exacto), `name_key`/`group_key` (NFKC, minúsculas y colapso de espacios; depende de aprobar `unicode-normalization`) y `url_fingerprint` (HMAC-SHA-256 de la URL exacta). El `ordinal` solo desempata duplicados indistinguibles; nunca es identidad.
- **URL de stream:** se guarda cifrada para todos los canales, también los de Xtream; el adaptador la compone al refrescar a partir de la URL base y las credenciales. Así `url_fingerprint` existe siempre y la reproducción no recompone credenciales; la URL nunca se guarda en claro.
- **Emparejamiento por capas con unicidad mutua:** `stream_key` → `tvg_id` → `(tvg_id, name_key)` → `(tvg_id, url_fp)` → `(name_key, group_key)` → `(name_key, url_fp)` → `url_fp` → alias históricos → ocurrencia solo para tuplas idénticas. Un ancla solo se usa si es única en ambos lados; una colisión no se resuelve por puntuación difusa. Los canales desaparecidos pasan a tombstone y solo se reviven con señales fuertes.
- **Renombrados y colisiones:** si cambia el nombre o el `tvg-id` pero la URL es la misma, la huella conserva la identidad; si la URL rota y el nombre no cambia, la conserva nombre+grupo; si cambia todo a la vez se crea una fila nueva y la antigua queda como tombstone. Un `tvg-id` duplicado no se usa como ancla; se prueban las combinaciones con nombre y URL. Nunca se fusionan dos filas existentes ni se mueve un favorito a otro canal; lo que no se puede asociar con seguridad se queda en el canal antiguo (no disponible) y la entrada nueva nace con otro id.
- **Desaparición y conservación:** un canal ausente no se borra; conserva favoritos e historial. La propuesta es purgar tombstones **sin favorito ni historial** pasados 90 días, y mantener vivos los que tengan favorito o historial (la UI decide cómo mostrarlos como no disponibles). Es una pregunta abierta de producto.
- **Protección de refresco:** todo el refresco es una transacción; un fallo de red o de parseo no toca canales. Un snapshot anómalamente pequeño (<50 % de activos) se aborta como `suspicious_snapshot` salvo confirmación explícita.
- **EPG:** los programas se reemplazan por fuente EPG y se enlazan por `tvg_id` exacto con prioridad entre fuentes; el enlace `manual` no se pisa. El horizonte de retención y el auto-mapeo por nombre quedan abiertos.

### 4. Migraciones

- **Versionado:** `schema_migrations` (versión, nombre, checksum SHA-256, fecha, versión de app) y espejo `PRAGMA user_version`; `PRAGMA application_id = 0x54565253`. Instalación nueva y upgrade recorren la **misma lista** de migraciones ordenadas e inmutables; una migración publicada no se edita (el checksum lo detecta) y los cambios de esquema son migraciones nuevas.
- **Ejecución:** fuera del hilo de UI; una transacción `BEGIN IMMEDIATE` por migración; si falla, rollback y la base queda en la versión anterior. Antes de migrar se hace una copia consistente con `VACUUM INTO`, se verifica (`quick_check` y `user_version`) y se conserva la última copia verificada (las anteriores se borran tras el éxito); tras migrar se ejecuta `quick_check`. Los ficheros de migración no contienen `BEGIN`/`COMMIT` ni PRAGMAs de conexión.
- **Recuperación:** si una migración falla se reintenta en el siguiente arranque; si se detecta corrupción se ofrece restaurar la última copia verificada. Una base más nueva que la app (`user_version` futuro) se rechaza sin tocarla; un `application_id` ajeno o un checksum cambiado también. Una clave ausente no es un fallo de migración: las migraciones que necesiten descifrar abortan limpiamente. Timeout cooperativo y mutex de proceso.
- **Pruebas:** instalación nueva; upgrade desde cada versión publicada con base congelada; fallo inyectado y rollback; backup corrupto; downgrade, `application_id` y checksum; corrupción y restauración; timeout; migración con 3.000/50.000. Matriz en el anexo (`DM-M`).

### 5. Pruebas y rendimiento

- **Datos 100 % sintéticos** (`.invalid`/`.test`), generador determinista con semilla fija: 3.000 canales, ~60 grupos, ~120 pares con `tvg-id` compartido, 3.000 canales EPG y 50.000 programas, más un corpus pequeño de colisiones y renombrados. Sin red ni credenciales reales.
- **Pruebas de unidad y propiedad** para normalización, huella, reglas de identidad e invariantes (punto fijo, inyectividad, conservación de favoritos, nunca fusionar en ambigüedad); **integración** para esquema, CHECK/FK, sobres, refrescos atómicos, EPG, migraciones, claves ausentes, escaneo de secretos en BD/WAL/backup y `EXPLAIN QUERY PLAN`; **cripto** con un puerto de claves falso en escritorio (nonce único, AAD, manipulación, rotación, redacción de `Debug`/logs). Keystore real, Auto Backup y rendimiento en TV requieren instrumentación Android y dispositivo: **pendientes**.
- **Rendimiento:** operaciones de arranque, lista, ventana de guía (50 y 3.000 canales), búsqueda, favoritos/historial, toggle, descifrado de stream, refresco de 3.000 canales y de 50.000 programas, migración y purga; medir p50/p95 en caliente y frío, `EXPLAIN QUERY PLAN`, tamaño de BD/WAL y memoria. Los presupuestos del anexo (**p. ej. ventana de guía 4 h × 50 canales ≤ 30 ms p95; lista de 3.000 canales ≤ 50 ms; refresco EPG ≤ 2,5 s; BD ≤ 40 MiB**) son **objetivos a validar, no mediciones**: esta tarea no ejecuta código de producto ni tiene dispositivo. Se validarán en Fase 1 con el host y AG-009.

### 6. Límites de capas

- `tivirust-core`: dominio puro, sin SQLite, I/O, reloj, Android ni async; no conoce claves ni formatos de sobre.
- `tivirust-storage` (futura): SQLite, migraciones, repositorios, identidad de canales y cifrado de campo con claves inyectadas. Sin Android ni Keystore.
- Capa de aplicación (`tivirust-app`, futura): casos de uso y puerto de claves; orquesta el descifrado solo cuando la operación lo requiere.
- Host Android: Keystore (generar, envolver y desenvolver claves), ruta de la base, Auto Backup, ciclo de vida y llamadas bloqueantes fuera del hilo de UI. La frontera concreta se decide en AG-003 (JNI/UniFFI); la shell de UI, en AG-001/[ADR-0002](0002-ui-shell-spike.md). Este ADR solo fija responsabilidades: la operación de Keystore vive en el host y el núcleo nunca ve la KEK.
- Esta tarea **no** crea crates, dependencias ni código de producto.

## Alternativas consideradas

- **`sqlx` como motor.** Su ventaja (SQL verificado en compilación, pool y migraciones integradas) no resuelve ningún requisito: una conexión de escritura, un proceso, sin servidor. Arrastra un runtime async (Tokio u otro) y macros con `DATABASE_URL` o caché offline; la sonda con `runtime-tokio + sqlite + migrate` resolvió 150 paquetes frente a 23 de `rusqlite`; además no soporta SQLCipher y **no puede convivir** con rusqlite 0.44 por el conflicto de `links = "sqlite3"` de `libsqlite3-sys`. Se descarta.
- **SQLite del sistema Android o `android.database.sqlite`/Room.** La versión varía por fabricante y versión de Android; el acceso quedaría en Kotlin y fuera de Rust. Se descarta.
- **`redb`, `sled` u otro almacén clave-valor embebido.** Obligarían a construir a mano consultas relacionales, índices de ventana EPG y restricciones; SQLite ya cubre el caso con herramientas maduras. Se descartan.
- **SQLCipher para toda la base.** Ventaja real: confidencialidad de historial y metadatos. Coste: compilar SQLCipher + OpenSSL en la ruta Rust o cambiar a Kotlin, una versión por detrás, rotación que reescribe toda la base, pérdida total si falta la clave y la misma exposición a logs/memoria/red. Se descarta en el MVP y queda como endurecimiento futuro con ADR propio.
- **Cifrado de campos sin Keystore (clave derivada de PIN/contraseña o embebida).** Un PIN corto se ataca por fuerza bruta y una clave embebida se extrae del APK; además obligaría a pedir el PIN en cada arranque. Se descarta.
- **Llamar a Keystore directamente por cada campo (sin DEK/envoltura).** Evita una clave en memoria, pero añade una llamada a Keystore por descifrado, complica el AAD y la rotación y hace depender las pruebas de escritorio de una API Android. Se prefiere el sobre de clave estándar (KEK → DEK → AEAD).
- **Cifrar la base con una passphrase del usuario.** Cambia la UX y la recuperación; el producto no tiene cuenta ni bóveda de contraseñas. Descartado para el MVP; solo cabría como exportación opcional en Fase 2.
- **Identidad por posición, solo `tvg-id`, solo URL o PK textual determinista.** La posición cambia con el proveedor; `tvg-id` falta o se duplica; la URL rota con tokens y puede repetirse; una PK textual obliga a reescribir favoritos al renombrar. Se descartan; se usa `id` sustituto + varias señales.
- **Recrear la base o resetear ante un fallo de migración.** Pierde datos de usuario y contradice R2/R8. Se descarta: rollback, copia y error explícito.
- **Usar `rusqlite_migration`.** Última versión (2.9.0) depende de `rusqlite ^0.43.0`, incompatible con 0.44.0; además no cubre backup/checksum/downgrade. Se descarta el migrador propio.
- **Android Auto Backup como backup.** Incluye la base por defecto y no viaja la Keystore; además `allowBackup=false` no basta frente a D2D en algunos OEM. Se excluye; backup local con passphrase queda para Fase 2.

## Consecuencias

### Positivas

- Dependencia Rust pequeña y madura, sin runtime async ni ORM; la misma base y las mismas migraciones se prueban en escritorio y en Android.
- Las credenciales y URLs secretas no se entregan a quien copie el fichero; la rotación es barata y no toca los 50.000 programas.
- Favoritos e historial sobreviven a refrescos, renombrados, colisiones y canales ausentes; las reglas son deterministas y comprobables. La excepción deliberada es un renombrado completo o una colisión ambigua: se prefiere crear fila nueva antes que asociar mal.
- Migraciones explícitas, reversibles ante fallo, con copia y guard de downgrade; un fallo de clave no inutiliza el catálogo.
- El build Android no suma OpenSSL ni SQLCipher; solo el compilador C de SQLite embebido y crates Rust de cripto.

### Costes y riesgos

- **Historial y metadatos en claro:** el fichero revela catálogo, favoritos y hábitos (no credenciales). Propuesto para el MVP, pendiente de aceptación del owner (pregunta 2); si no lo acepta, la alternativa es SQLCipher con su coste.
- **Keystore no siempre hardware-backed y no protege ante root/OS comprometido:** el cifrado en reposo protege extracción offline, no el uso de la clave a través de la app ni memoria/UI/logs.
- **Los logs son el eslabón más probable:** el cifrado no arregla una URL en `tracing`, `Exception.message` o Media3; exige disciplina y pruebas.
- **Identidad heurística:** un renombrado completo (todo cambia a la vez) o un duplicado ambiguo crea fila nueva; un nombre+grupo reutilizado puede fusionar dos canales distintos. Se prioriza no asociar mal.
- **Pérdida de Keystore/DEK:** obliga a reintroducir credenciales y, previsiblemente, no se recupera un backup en otra TV (inferido de la documentación; pendiente de probar en dispositivo); la app debe manejar ese estado sin borrar ni bloquear.
- **Superficie propia sensible:** migraciones, cifrado y emparejamiento son código crítico; exigen revisión independiente y pruebas propias. `tivirust-storage` concentra ese coste.
- **`unicode-normalization` y crates de criptografía** añaden dependencias que se justifican por corrección; quedan sujetas a licencia compatible, lockfile y auditoría.

### Seguimiento

- Aceptación del owner en este ADR; si se acepta, actualizar `docs/architecture.md` y `docs/agents/status.md` en el mismo PR o en uno inmediato (propuesta de texto en el handoff).
- Implementación en Fase 1: crate `tivirust-storage`, migración 1, repositorios, cifrado y pruebas de este ADR.
- AG-003 define la FFI del puerto de claves (envolver/desenvolver en el host); AG-001/ADR-0002 no condicionan el esquema.
- AG-009 aporta generador y fixtures sintéticos 3.000/50.000 y el corpus de identidad; medir en TV real y revisar presupuestos.
- Revisar SQLCipher y el cifrado de historial/metadatos si cambia el modelo de amenaza (backup local, sincronización), o si el coste de Keystore/cripto resulta inaceptable.
- `cargo audit`/`cargo deny`, SBOM y revisión de avisos antes de release (AG-006/Fase 1).

## Preguntas abiertas para el owner

1. **¿Acepta la recomendación** (`rusqlite` `bundled` + cifrado de campo AES-256-GCM con claves envueltas por Android Keystore, sin SQLCipher en el MVP)?
2. **¿Acepta que canales, EPG, favoritos, historial y ajustes no secretos queden en claro** en la base (el fichero revela catálogo y hábitos, no credenciales)? Si no, la alternativa es SQLCipher y cambia el coste de build, rotación y recuperación.
3. **¿Confirma que los refrescos y la reproducción no deben exigir autenticación de usuario** por uso (la KEK no se ata a biometría/PIN ni a `setUnlockedDeviceRequired`), aceptando que en una TV sin bloqueo seguro la protección es la de extracción offline?
4. **¿Acepta la política de canales ausentes:** conservarlos como tombstone sin borrarlos; mantener vivos los que tengan favorito o historial; purgar solo tombstones sin favorito ni historial pasados 90 días (¿o prefiere no purgar nunca)?; borrar favoritos/historial solo al eliminar la fuente con confirmación.
5. **¿Acepta que el MVP excluya Auto Backup** y que un backup local de Fase 2 no pueda llevarse credenciales a otra TV sin passphrase o reintroducción?
6. **¿Acepta que un renombrado completo o un duplicado ambiguo puedan crear una fila nueva** (perdiendo la asociación de favorito) antes que mover el favorito a un canal equivocado? ¿Y el umbral de snapshot sospechoso (<50 %)?
7. **¿Acepta el nivel 5 (`name_key` + `group_key` únicos) tal cual?** Puede emparejar dos canales distintos con el mismo nombre y grupo si cambian a la vez URL y `tvg-id`; la alternativa es endurecerlo exigiendo además URL o `tvg-id`, a costa de perder algún renombrado legítimo.
8. **Parámetros de implementación a validar en Fase 1** (valores por defecto propuestos, sin cambiar el fondo del ADR): `tvg-id` exacto vs casefold, `synchronous`, `quick_check`, auto-mapeo EPG por nombre, retención de alias y `refresh_runs`, y presupuestos concretos.
