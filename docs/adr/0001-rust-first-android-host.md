# ADR-0001: Núcleo Rust-first con host Android fino y Media3

- **Estado:** Aceptado
- **Fecha:** 2026-12-24
- **Ámbito:** arquitectura general
- **Relacionados:** [ADR-0002](0002-ui-shell-spike.md), [Arquitectura](../architecture.md)

## Contexto

TiviRust quiere un reproductor IPTV para Android TV con buena parte de su valor en Rust: dominio, fuentes, EPG, biblioteca, búsqueda, reglas de DVR y datos. A la vez, Android impone un punto de entrada Kotlin/Java y APIs de sistema sin equivalente estable en Rust: ciclo de vida, `MediaCodec`, `Surface`, `MediaSession`, audio focus, servicios en primer plano, `AlarmManager`, `WorkManager`, Keystore, PiP, cast y actualizaciones.

Un reproductor 100 % Rust (FFmpeg/mpv vía JNI contra `Surface`/`MediaCodec`) es I+D caro y con peor cobertura de dispositivos. Un producto 100 % Kotlin desaprovecha la lógica portable y la motivación técnica del proyecto. La UI puede escribirse en NSH (Rust) o en Jetpack Compose for TV (Kotlin); esa elección se aplaza al spike de ADR-0002.

## Decisión

1. **El núcleo de producto se escribe en Rust.** Dominio, adaptadores de fuentes, EPG, biblioteca, búsqueda, datos, red, reglas de DVR y casos de uso viven en crates Rust sin dependencias de Android.
2. **El host Android es una capa fina en Kotlin.** Es dueño de la reproducción con Media3/ExoPlayer, el ciclo de vida, PiP, audio focus, servicios en primer plano, alarmas, notificaciones, Keystore, almacenamiento del sistema, cast y actualizaciones.
3. **La reproducción usa Media3.** La extensión FFmpeg solo se evaluará para huecos reales de códecs o encapsulados, con revisión de licencia y patentes.
4. **La frontera Rust↔Kotlin es tipada y explícita.** No se filtran tipos Android en las crates Rust. La tecnología concreta (UniFFI, JNI u otra) se elegirá durante el PoC y quedará en un ADR. *(Nota de vigencia 2026-12-25: decidida en [ADR-0007](0007-ffi-boundary.md) — UniFFI principal, JNI manual como escape acotado, no implementado; esta ADR no cambia.)*
5. **La shell de UI no se decide aquí.** NSH y Compose for TV se evalúan en ADR-0002. La arquitectura debe admitir ambas sin reescribir el núcleo.
6. **No se busca «100 % Rust».** Se busca maximizar lógica portable y fiable sin pelear con APIs de plataforma que Kotlin ya resuelve.

## Alternativas consideradas

- **100 % Rust, incluido host, reproductor y servicios.** Añade complejidad y fragilidad por JNI, obliga a envolver APIs de sistema y multiplica el riesgo de compatibilidad. Se descarta para el MVP.
- **Kotlin-first con Rust solo en parsers.** Reduce el riesgo de integración, pero deja fuera del núcleo portable demasiada lógica de producto y desdibuja la propuesta técnica del proyecto. Se descarta.
- **WebView/Flutter u otro runtime multiplataforma para la UI.** Aporta otro runtime, empeora el rendimiento/foco de TV y la integración con Media3 y servicios Android. Se descarta.

## Consecuencias

- La mayor parte de la lógica se prueba rápido con `cargo test` en escritorio y en CI.
- El proyecto necesita dos toolchains (Rust y Android/NDK) y una frontera FFI bien probada; el empaquetado se valida en Fase 0, no al final.
- Las decisiones de UI pueden cambiar sin rehacer dominio, parsers ni datos.
- Media3 (Apache-2.0) es compatible con la licencia GPL-3.0-or-later del proyecto. Cualquier extensión nativa futura deberá revisarse por licencia y patentes.
- Hay que vigilar el coste del puente Rust↔Kotlin: las llamadas deben ser de grano grueso y con contratos versionados.
