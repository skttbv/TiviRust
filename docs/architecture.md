# Arquitectura

**Estado:** diseño de partida · Fase 0

**Última revisión:** 2026-12-24

Hoy solo existen las crates [`tivirust-core`](../crates/tivirust-core) y [`tivirust-m3u`](../crates/tivirust-m3u). El resto de este documento describe los límites que guiarán el trabajo; las piezas marcadas como previstas **no están implementadas**.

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
│                  frontera tipada Rust↔Kotlin (JNI/UniFFI, a decidir)   │
│                               │                                        │
│  Host Android Kotlin · Media3, lifecycle, FGS, AlarmManager,           │
│  WorkManager, Keystore, PiP, audio focus, storage, cast, updates       │
└────────────────────────────────────────────────────────────────────────┘
```

La decisión de fondo está en [ADR-0001](adr/0001-rust-first-android-host.md): **Rust-first, no Rust-only**. Rust concentra el valor de producto; Kotlin y Media3 resuelven la plataforma y la reproducción.

## Reglas de dependencia

1. **`tivirust-core` no conoce Android, red, disco, UI ni runtime asíncrono.** Contiene tipos y reglas de dominio, con invariantes y errores explícitos.
2. **Los adaptadores dependen del dominio, nunca al contrario.** Un parser recibe datos y devuelve dominio o un error; no abre conexiones ni escribe en la base de datos.
3. **La lógica de aplicación orquesta casos de uso y puertos.** No contiene detalles de Media3, vistas ni SQL concreto.
4. **El host Android no se filtra en las crates Rust.** Las APIs de Android se encapsulan detrás de puertos o de la frontera FFI.
5. **La UI no habla directamente con parsers, SQLite ni HTTP.** Consume una fachada de aplicación; así NSH y Compose son intercambiables.
6. **Las dependencias apuntan hacia dentro:** UI/host → aplicación → dominio; los adaptadores implementan puertos del núcleo.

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
| `tivirust-storage` | SQLite, migraciones versionadas y repositorios; cifrado de credenciales. |
| `tivirust-app` | Casos de uso: fuentes, guía, biblioteca, búsqueda, ajustes y reglas de DVR. |
| `tivirust-ffi` | Frontera tipada y generación de bindings para el host Android. |
| `apps/android-tv` | Host Kotlin, Media3, servicios Android y shell de UI elegida en ADR-0002. |

## Flujos principales

### Importar y refrescar una fuente

1. El host obtiene los bytes de la lista local o remota y los entrega al adaptador; el núcleo no imprime la URL si contiene credenciales.
2. El adaptador M3U (o Xtream) valida y devuelve un `Playlist` de dominio.
3. La capa de aplicación normaliza, asigna identidad estable y persiste canales, grupos y preferencias.
4. Un refresco no debe perder favoritos, historial ni ajustes asociados a un canal.

La **identidad estable de canales** entre refrescos es una decisión de diseño abierta: no basta con la posición en la lista. Debe resolverse con `tvg-id`, claves de la fuente y reglas explícitas de renombrado.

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

### DVR y segundo plano (más adelante)

El host es dueño de `AlarmManager`, `WorkManager`, servicios en primer plano, `WakeLock`, notificaciones y escritura en almacenamiento. El núcleo decide reglas, conflictos y programación. Android 12+ limita las alarmas exactas y Android 15 restringe servicios en segundo plano: los límites se documentan y se validan en el PoC antes de prometer DVR fiable.

## Datos y seguridad

Sin decisión cerrada todavía sobre motor o cifrado; estas son las restricciones que deberá cumplir la solución:

- SQLite con migraciones versionadas y pruebas de actualización; `rusqlite`/`sqlx` se valorarán en un ADR.
- Credenciales y tokens protegidos en reposo (Keystore del host y/o cifrado a nivel de campo/SQLCipher), nunca en logs ni fixtures.
- URLs de proveedores tratadas como secretas: la UI y los informes de error deben mostrar una versión saneada.
- Red en Rust con clientes HTTPS verificados (`reqwest` + `rustls` como candidato), timeouts, límites de tamaño y control de redirecciones; sin desactivar la validación de certificados.
- Datos de usuario exportables/borrables en local. No se envía telemetría.
- Los fixtures son sintéticos y las pruebas no acceden a Internet.

Estas reglas se convertirán en ADR y tests cuando se elija la persistencia y el cliente de red.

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
| Frontera Rust↔Kotlin | Candidatos JNI/UniFFI | PoC de Fase 0 |
| Persistencia y cifrado | Requisitos definidos; motor sin elegir | ADR futuro |
| Identidad de canales | Sin diseñar | Antes y durante el MVP |
| Extensión FFmpeg | Solo si el PoC encuentra huecos | PoC / ADR futuro |
| Empaquetado y release | Pendiente | PoC de Fase 0 |

## Documentos relacionados

- [ADR-0001: Rust-first y host Android](adr/0001-rust-first-android-host.md)
- [ADR-0002: spike de shell de UI](adr/0002-ui-shell-spike.md)
- [ADR-0004: alta fidelidad visual y assets abiertos](adr/0004-visual-parity-and-open-assets.md)
- [ADR-0005: TiviMate como referencia principal](adr/0005-tivimate-as-primary-reference.md)
- [Hoja de ruta](roadmap.md)
- [Guía de desarrollo](development.md)
- [Clean-room](clean-room.md)
- [TiviMate como referencia](tivimate-reference.md)
- [Especificación visual](visual-spec.md)
