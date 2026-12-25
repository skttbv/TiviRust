# Decisiones de arquitectura (ADR)

Un ADR registra una decisión técnica relevante, el contexto que la justifica y sus consecuencias. Las decisiones vivas se pueden revisar con otro ADR; no se reescribe la historia.

| ADR | Título | Estado |
|---|---|---|
| [0001](0001-rust-first-android-host.md) | Núcleo Rust-first con host Android fino y Media3 | Aceptado |
| [0002](0002-ui-shell-spike.md) | Elegir shell de UI tras un spike: NSH frente a Compose for TV | Aceptada para Fase 1 con validación en TV real pendiente (revisión 2026-12-25; Compose for TV) |
| [0003](0003-license.md) | Licencia GPL-3.0-or-later | Aceptado |
| [0004](0004-visual-parity-and-open-assets.md) | Alta fidelidad visual con identidad propia y assets abiertos | Aceptado; complementado por 0005 |
| [0005](0005-tivimate-as-primary-reference.md) | TiviMate como referencia principal y clean-room de expresión | Aceptado |
| [0006](0006-persistence-and-credentials.md) | Persistencia local con SQLite, identidad estable de canales y credenciales protegidas | Aceptado (2026-12-25) |
| [0007](0007-ffi-boundary.md) | Frontera Rust↔Kotlin: UniFFI como mecanismo principal y JNI manual como escape acotado | Aceptado (2026-12-25) |

ADR-0002 queda «Aceptada para Fase 1 con validación en TV real pendiente» (revisión ola 2, 2026-12-25): adopta Compose for TV y evalúa NSH sin seleccionarlo; no es aceptación plena mientras falten TV real, TalkBack y rendimiento de gama media.

ADR-0006 se aceptó el 2026-12-25 en respuesta a la instrucción del owner del 2026-12-25, delegada en el Lead de la ola 2; las respuestas 1–8 y el alcance de la aceptación están en el propio ADR y en las [decisiones de la ola 2](../decisions/2026-12-25-wave-2.md). La aceptación no implementa la persistencia de producto: corresponde a Fase 1.

ADR-0007 se aceptó el 2026-12-25 en virtud de la instrucción del owner del 2026-12-25 delegada en el Lead ([decisiones de continuación](../decisions/2026-12-25-continuacion-fase-0.md), CONT-01): adopta UniFFI como mecanismo principal y JNI manual como escape acotado, con la evidencia de [docs/spikes/ffi-boundary.md](../spikes/ffi-boundary.md). La aceptación no implementa `tivirust-ffi` ni añade dependencias de producto: corresponde a Fase 1, después del gate de Fase 0.

## Cuándo crear uno

Crea un ADR si el cambio afecta a límites entre módulos, elección de dependencia o tecnología, modelo de datos, seguridad/privacidad, empaquetado, licencias o una decisión cara de revertir. Para cambios locales y reversibles, basta con la issue y el PR.

## Proceso

1. Copia [`template.md`](template.md) a `NNNN-titulo-corto.md` con el siguiente número libre.
2. Empieza en estado **Propuesto** y ábrelo como PR para discutirlo.
3. Al aceptarse, actualiza el estado y el índice de este directorio; enlaza la issue o PR relacionado.
4. Si una decisión se sustituye, añade un ADR nuevo y marca el anterior como **Sustituido por ADR-NNNN**.

Los números no se reutilizan. Los ADR se escriben en español; los identificadores de código, en inglés.
