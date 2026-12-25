# Arquitectura

**Estado:** diseño de partida · Fase 0

**Última revisión:** 2026-12-25

Como código de producto, hoy solo existen las crates [`tivirust-core`](../crates/tivirust-core) y [`tivirust-m3u`](../crates/tivirust-m3u). El resto de este documento describe los límites que guiarán el trabajo; las piezas marcadas como previstas **no están implementadas**. Los spikes y prototipos aislados de Fase 0 están en [`spikes/`](../spikes/README.md) y no son producto.

## Objetivos y restricciones

- Producto Android TV con mando como entrada principal, rendimiento medible y experiencia 10-foot.
- La mayor parte de la lógica de producto debe poder probarse en escritorio con `cargo test`, sin emulador ni dispositivo.
- Android exige APIs de sistema y un motor de vídeo probado: no se reimplementan en Rust.
- Local-first: sin backend propio, sin cuentas y sin telemetría. Los datos sensibles se quedan en el dispositivo.
- La shell de UI está decidida para Fase 1 en [ADR-0002](adr/0002-ui-shell-spike.md) (revisión ola 2, 2026-12-25): Compose for TV (Kotlin), «Aceptada para Fase 1 con validación en TV real pendiente»; NSH (Native Shell) se evaluó con demo y no se seleccionó. El núcleo no depende de la shell.
- La referencia de producto, UX y visual es TiviMate; su app y material de trabajo se consultan para obtener información ([`tivimate-reference.md`](tivimate-reference.md)). El objetivo visual y los assets propios están en [`visual-spec.md`](visual-spec.md), [ADR-0004](adr/0004-visual-parity-and-open-assets.md) y [ADR-0005](adr/0005-tivimate-as-primary-reference.md); no condicionan el núcleo.
- Licencia GPL-3.0-or-later y procedencia limpia en todas las dependencias ([clean-room](clean-room.md)).

## Vista general

```text
┌──────────────────────────── App Android TV ────────────────────────────┐
│  Shell de UI · Compose for TV (Kotlin) — ADR-0002 (TV real pendiente)   │
│                               │                                        │
│  Núcleo Rust · casos de uso, guía, biblioteca, búsqueda, DVR           │
│       │                                                               │
│       ├── tivirust-core          dominio puro                          │
│       ├── adaptadores           M3U, Xtream, XMLTV, SQLite, HTTP      │
│       └── puertos               Storage, Network, Clock, ...           │
│                               │                                        │
│   FFI Rust↔Kotlin · ADR-0007 Aceptado 2026-12-25 (UniFFI + JNI)        │
│                               │                                        │
│  Host Android Kotlin · Media3, lifecycle, FGS, AlarmManager,           │
│  WorkManager, Keystore, PiP, audio focus, storage, cast, updates       │
└────────────────────────────────────────────────────────────────────────┘
```

La decisión de fondo está en [ADR-0001](adr/0001-rust-first-android-host.md): **Rust-first, no Rust-only**. Rust concentra el valor de producto; Kotlin y Media3 resuelven la plataforma y la reproducción.

> **Alcance del MVP.** DVR y PiP/multiview quedan **fuera del MVP** y no son criterio de Fase 0 (decisión del owner del 2026-12-25, [decisiones ola 2](decisions/2026-12-25-wave-2.md) §5): PiP/multiview se pospone a Fase 2 y el DVR programado a Fase 3. Las menciones del diagrama y de los flujos son diseño futuro, no alcance de Fase 1.

## Reglas de dependencia

1. **`tivirust-core` no conoce Android, red, disco, UI ni runtime asíncrono.** Contiene tipos y reglas de dominio, con invariantes y errores explícitos.
2. **Los adaptadores dependen del dominio, nunca al contrario.** Un parser recibe datos y devuelve dominio o un error; no abre conexiones ni escribe en la base de datos.
3. **La lógica de aplicación orquesta casos de uso y puertos.** No contiene detalles de Media3, vistas ni SQL concreto.
4. **El host Android no se filtra en las crates Rust.** Las APIs de Android se encapsulan detrás de puertos o de la frontera FFI.
5. **La UI no habla directamente con parsers, SQLite ni HTTP.** Consume una fachada de aplicación; así NSH y Compose son intercambiables.
6. **Las dependencias apuntan hacia dentro:** UI/host → aplicación → dominio; los adaptadores implementan puertos del núcleo.

## Frontera Rust↔Kotlin (FFI)

La frontera tipada entre el núcleo Rust y el host Kotlin está en [ADR-0007](adr/0007-ffi-boundary.md), **Aceptado** el 2026-12-25 ([decisiones de continuación](decisions/2026-12-25-continuacion-fase-0.md), CONT-01): adopta **UniFFI como mecanismo principal** (bindings Kotlin generados) y **JNI manual solo como escape acotado y justificado**, con una futura crate `tivirust-ffi` como único punto de la frontera. La evidencia es un spike en emulador Android 15 con perfil TV (no TV real): [anexo AG-003](spikes/ffi-boundary.md), [`spikes/ffi/jni/`](../spikes/ffi/jni/README.md) y [`spikes/ffi/uniffi/`](../spikes/ffi/uniffi/README.md). **No implementado en producto**: `tivirust-ffi` y sus dependencias se crearán en Fase 1; la shell de UI ([ADR-0002](adr/0002-ui-shell-spike.md)) y la persistencia ([ADR-0006](adr/0006-persistence-and-credentials.md)) siguen sus propios cauces.

## Piezas actuales

| Pieza | Responsabilidad | No hace |
|---|---|---|
| `tivirust-core` | Modelo de dominio (`Channel`, `Playlist`), validación y errores. Sin dependencias externas. | Red, ficheros, persistencia, UI, Android. |
| `tivirust-m3u` | Parsear listas M3U/M3U8 extendidas a `Playlist`; errores con línea; sin pánicos. | Descargar la lista, persistirla, mostrar UI o resolver credenciales. |

El primer corte vertical es deliberadamente pequeño: sirve para fijar estilo, límites, pruebas y CI antes de añadir superficie.

## Piezas previstas

Los nombres son orientativos y se crearán cuando exista una necesidad real y pruebas que las justifiquen.

| Pieza | Responsabilidad prevista |
|---|---|
| `tivirust-epg` | Parser XMLTV en streaming (gzip/xz), normalización a UTC y utilidades de emparejamiento. |
| `tivirust-xtream` | Cliente y modelos de la API Xtream; adaptador aislado con fixtures sintéticos. |
| `tivirust-storage` | SQLite embebido (`rusqlite` `bundled`), migraciones versionadas, identidad estable de canales, repositorios y cifrado de campo; según [ADR-0006](adr/0006-persistence-and-credentials.md) (aceptado, **no implementado**). |
| `tivirust-app` | Casos de uso: fuentes, guía, biblioteca, búsqueda y ajustes; reglas de DVR (Fase 3). |
| `tivirust-ffi` | Frontera tipada y generación de bindings para el host Android; según [ADR-0007](adr/0007-ffi-boundary.md) (**Aceptado** el 2026-12-25, no implementado): UniFFI principal y JNI manual como escape acotado. |
| `apps/android-tv` | Host Kotlin, Media3, servicios Android y shell de UI de Fase 1: Compose for TV (ADR-0002, condicionada a validación en TV real). |

## Flujos principales

### Importar y refrescar una fuente

1. El host obtiene los bytes de la lista local o remota y los entrega al adaptador; el núcleo no imprime la URL si contiene credenciales.
2. El adaptador M3U (o Xtream) valida y devuelve un `Playlist` de dominio.
3. La capa de aplicación normaliza, asigna identidad estable y persiste canales, grupos y preferencias.
4. Un refresco no debe perder favoritos, historial ni ajustes asociados a un canal.

La **identidad estable de canales** entre refrescos se decide en [ADR-0006](adr/0006-persistence-and-credentials.md) (aceptado el 2026-12-25): `channels.id` es un id sustituto estable por fuente y las señales (`stream_key`, `tvg-id`, `name_key`, `group_key`, `url_fingerprint` HMAC y alias) se usan con unicidad mutua y reglas conservadoras. Ante ambigüedad se crea una fila nueva antes que mover un favorito; un canal ausente queda como tombstone. La implementación es de Fase 1.

### Guía y EPG

1. El adaptador XMLTV lee en streaming; los horarios se normalizan a UTC y se conservan las reglas de zona horaria/DST necesarias para mostrar la hora local.
2. Los programas se emparejan con canales y se almacenan en caché; el emparejamiento automático y manual será explícito.
3. La UI consulta una ventana temporal concreta, no carga días completos de todos los canales en memoria.
4. El escenario de referencia —3.000 canales y 50.000 programas— guía el diseño de índices y virtualización desde el PoC.

### Reproducción en directo

1. La UI pide al núcleo el canal seleccionado y su stream; el host recibe la información necesaria para Media3.
2. **El host Kotlin es dueño del reproductor y de su estado efímero**: preparación, pistas, audio focus, superficie, PiP y ciclo de vida.
3. El núcleo guarda preferencias, favoritos e historial y recibe eventos de reproducción; no controla `Surface` ni `MediaCodec`.
4. Media3 es la base (HLS, MPEG-TS, DASH y progresivo). La extensión FFmpeg solo se considerará para huecos reales de códecs/encapsulados, con revisión de licencia y patentes.

### DVR y segundo plano (fases posteriores; fuera del MVP)

El DVR programado (Fase 3) y PiP/multiview (Fase 2) quedan fuera del MVP (ver [decisiones ola 2](decisions/2026-12-25-wave-2.md) §5). Esta sección describe el diseño futuro: el host es dueño de `AlarmManager`, `WorkManager`, servicios en primer plano, `WakeLock`, notificaciones y escritura en almacenamiento. El núcleo decide reglas, conflictos y programación. Android 12+ limita las alarmas exactas y Android 15 restringe servicios en segundo plano: los límites se documentan y se validan en el PoC antes de prometer DVR fiable.

## Datos y seguridad

La persistencia y las credenciales están decididas en [ADR-0006](adr/0006-persistence-and-credentials.md), **aceptado el 2026-12-25** en respuesta a la instrucción del owner del 2026-12-25 delegada en el Lead de la ola 2; las respuestas 1–8 y el detalle están en el ADR, en el [anexo de evidencia](spikes/persistence.md) y en las [decisiones de la ola 2](decisions/2026-12-25-wave-2.md). **Nada de esto está implementado en producto**: `tivirust-storage` y su cifrado se crearán en Fase 1; el spike de escritorio de la ola 2 (`spikes/persistence/`) solo valida supuestos y no es código de producto ni prueba Android/TV.

- **Motor:** SQLite embebido con `rusqlite` síncrono (`bundled`, versión fijada), sin SQLCipher en el MVP, en la futura crate `tivirust-storage`; migraciones versionadas e inmutables con `schema_migrations` + `PRAGMA user_version`, una transacción por migración y copia previa verificada.
- **Cifrado de campo:** AES-256-GCM por campo con nonce de 96 bits y AAD que liga versión, propósito y propietario para URL de fuente/EPG/stream/logo, usuario y contraseña Xtream. Claves aleatorias envueltas por una KEK no exportable de Android Keystore (el host es dueño de Keystore; `tivirust-core` no lo conoce).
- **En claro por decisión (Q2):** catálogo, EPG, favoritos, historial y ajustes no secretos; el fichero no debe contener URLs ni credenciales en claro. La KEK no se ata a autenticación de usuario por uso (Q3), para no romper refrescos ni reproducción desatendidos.
- **Identidad de canal:** id sustituto estable por fuente, señales jerárquicas y alias, unicidad mutua y reglas conservadoras; se acepta el nivel 5 (`name_key` + `group_key` únicos) con su riesgo documentado (Q7). Ante renombrado completo o duplicado ambiguo se crea fila nueva; nunca se fusionan filas ni se mueve un favorito a otro canal.
- **Tombstones y borrado (Q4):** los canales ausentes se conservan; se mantienen vivos los que tienen favorito o historial y solo se purgan tombstones sin favorito ni historial pasados 90 días. Favoritos e historial solo se borran al eliminar la fuente con confirmación. Un snapshot <50 % se aborta como `suspicious_snapshot` salvo confirmación (Q6).
- **Backups y logs (D1–D5):** el MVP excluye Auto Backup; el auto backup/transferencia excluye credenciales y datos sensibles o se deshabilita; el backup manual de Fase 2 va sin credenciales por defecto (si se admite, cifrado con passphrase, aviso y fuera de almacenamiento compartido). Sin logs persistentes ni diagnóstico en release por defecto; prohibición de telemetría y crash reporting de terceros sin excepciones; backups de terceros (`.tmb`) fuera de alcance. Ver [registro de privacidad](compliance/privacy-risk-register.md).
- **Red:** clientes HTTPS verificados (`reqwest` + `rustls` como candidato, sin decisión cerrada), timeouts, límites de tamaño y control de redirecciones; sin desactivar la validación de certificados. URLs de proveedores tratadas como secretas: la UI y los errores muestran una versión saneada.
- **Datos de usuario:** exportables/borrables en local; sin nube del proyecto. Los fixtures son sintéticos y las pruebas no acceden a Internet.
- **Estado:** diseño aceptado, no funcionalidad implementada ni verificada. Keystore real, Auto Backup, rendimiento y corrección en Android/TV quedan pendientes de Fase 1 (ver [anexo de evidencia](spikes/persistence.md)).

## Calidad

- `cargo fmt`, `cargo clippy -D warnings`, tests y `cargo doc` con warnings como errores se ejecutan en CI.
- Pruebas unitarias e integración en escritorio; parsers con errores explícitos, sin `unwrap` en producción ni pánicos ante entrada inválida.
- Fuzzing y property tests para parsers cuando el formato lo justifique.
- PoC con streams y guías sintéticas representativas; después, matriz de TV reales de gama distinta.
- En producto, UX, visual, datos o comportamiento, la paridad con TiviMate se contrasta y registra; el clean-room de expresión se revisa como parte del PR.
- Builds reproducibles, SBOM y auditoría de licencias antes de cada release.

## Decisiones abiertas

| Tema | Estado | Dónde se decide |
|---|---|---|
| Shell de UI | Compose for TV (Kotlin) para Fase 1; «Aceptada para Fase 1 con validación en TV real pendiente»; NSH evaluado y no seleccionado (revisión 2026-12-25) | [ADR-0002](adr/0002-ui-shell-spike.md) · [spike](spikes/ui-shell.md) |
| Frontera Rust↔Kotlin | **Aceptado** (2026-12-25); UniFFI como mecanismo principal y JNI manual como escape acotado; no implementado en producto | [ADR-0007](adr/0007-ffi-boundary.md) · [evidencia](spikes/ffi-boundary.md) |
| Persistencia y cifrado | **Aceptado** (2026-12-25); implementación pendiente de Fase 1 | [ADR-0006](adr/0006-persistence-and-credentials.md) |
| Identidad de canales | **Aceptada** (2026-12-25); implementación pendiente de Fase 1 | [ADR-0006](adr/0006-persistence-and-credentials.md) |
| Backups, logs y privacidad de datos | **Aceptado** (2026-12-25); controles pendientes de implementar y verificar | [Decisiones de la ola 2](decisions/2026-12-25-wave-2.md) · [registro de privacidad](compliance/privacy-risk-register.md) |
| Extensión FFmpeg | Solo si el PoC encuentra huecos | PoC / ADR futuro |
| Empaquetado y release | Pendiente | PoC de Fase 0 · [spike de empaquetado](spikes/packaging.md) |

## Documentos relacionados

- [ADR-0001: Rust-first y host Android](adr/0001-rust-first-android-host.md)
- [ADR-0002: spike de shell de UI](adr/0002-ui-shell-spike.md)
- [ADR-0004: alta fidelidad visual y assets abiertos](adr/0004-visual-parity-and-open-assets.md)
- [ADR-0005: TiviMate como referencia principal](adr/0005-tivimate-as-primary-reference.md)
- [ADR-0006: persistencia local, identidad de canales y credenciales](adr/0006-persistence-and-credentials.md)
- [ADR-0007: frontera Rust↔Kotlin](adr/0007-ffi-boundary.md)
- [Anexo de evidencia: persistencia y credenciales](spikes/persistence.md)
- [Anexo de evidencia: frontera FFI JNI/UniFFI](spikes/ffi-boundary.md)
- [Índice de spikes y prototipos de Fase 0](../spikes/README.md)
- [Decisiones del owner — ola 2 (2026-12-25)](decisions/2026-12-25-wave-2.md)
- [Decisiones del owner — continuación de Fase 0 (2026-12-25)](decisions/2026-12-25-continuacion-fase-0.md)
- [Hoja de ruta](roadmap.md)
- [Guía de desarrollo](development.md)
- [Clean-room](clean-room.md)
- [TiviMate como referencia](tivimate-reference.md)
- [Especificación visual](visual-spec.md)
