# Host Android TV

Este directorio está reservado para el host Android de TiviRust. **Todavía no contiene una app ni un APK propios.**

El host será una capa fina en Kotlin con Media3/ExoPlayer para reproducción, ciclo de vida, audio, PiP, servicios en primer plano, alarmas, notificaciones, Keystore y almacenamiento. El núcleo de producto vivirá en Rust; la frontera Rust↔Kotlin se decidirá durante el PoC.

[ADR-0002](../../docs/adr/0002-ui-shell-spike.md) (revisión ola 2, 2026-12-25) elige **Jetpack Compose for TV (Kotlin)** para Fase 1, en estado «Aceptada para Fase 1 con validación en TV real pendiente»; NSH (Native Shell) se evaluó con una demo y no se seleccionó. Este directorio sigue sin app: el esqueleto Compose for TV y la validación en TV real son trabajo de Fase 1 (ver [spikes/ui-shell.md](../../docs/spikes/ui-shell.md) y [guide-scale.md](../../docs/spikes/guide-scale.md)).

Cuando se cree, este README documentará requisitos (JDK, SDK, NDK), comandos de build y una prueba de humo en emulador/TV.
