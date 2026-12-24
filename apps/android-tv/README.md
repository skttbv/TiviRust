# Host Android TV

Este directorio está reservado para el host Android de TiviRust. **Todavía no contiene una app ni un APK propios.**

El host será una capa fina en Kotlin con Media3/ExoPlayer para reproducción, ciclo de vida, audio, PiP, servicios en primer plano, alarmas, notificaciones, Keystore y almacenamiento. El núcleo de producto vivirá en Rust; la frontera Rust↔Kotlin se decidirá durante el PoC.

La shell de UI —NSH (Rust) o Jetpack Compose for TV (Kotlin)— aún no está elegida. No se crea aquí un esqueleto de UI hasta cerrar el spike descrito en [ADR-0002](../../docs/adr/0002-ui-shell-spike.md) y los PoC de la [Fase 0](../../docs/roadmap.md), para no consolidar una decisión cara de revertir.

Cuando se cree, este README documentará requisitos (JDK, SDK, NDK), comandos de build y una prueba de humo en emulador/TV.
