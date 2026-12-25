# ADR-0002: Elegir shell de UI tras un spike (NSH frente a Compose for TV)

- **Estado:** **Aceptada para Fase 1 con validación en TV real pendiente** — revisión ola 2, 2026-12-25 (no es «Aceptada» plena; ver «Condición de aceptación»)
- **Fecha:** 2026-12-24 · **Revisión:** 2026-12-25
- **Ámbito:** UI de Android TV
- **Relacionados:** [ADR-0001](0001-rust-first-android-host.md), [visual-spec.md](../visual-spec.md), [spikes/ui-shell.md](../spikes/ui-shell.md), [spikes/guide-scale.md](../spikes/guide-scale.md), [decisiones ola 2](../decisions/2026-12-25-wave-2.md), [#1](https://github.com/skttbv/TiviRust/issues/1) (AG-001), [#10](https://github.com/skttbv/TiviRust/issues/10) (AG-008), [#3](https://github.com/skttbv/TiviRust/issues/3) (AG-004)

## Contexto

La shell de UI determina cómo se construyen la guía, los ajustes, el foco D-pad, la accesibilidad y el diseño 10-foot. Hay dos candidatos razonables:

- **NSH (Rust, Apache-2.0):** permite UI nativa Android desde Rust, sin WebView, con foco/teclado y accesibilidad nativos. Encaja con la apuesta Rust-first, pero es un framework joven; el comportamiento de D-pad, foco y rendimiento en TV real debe demostrarse, además de fijar una versión/commit y asumir su ritmo de cambios.
- **Jetpack Compose for TV (Kotlin):** alternativa madura, con tooling Android y APIs de TV conocidas. Reduce el riesgo de UI a cambio de que la capa de presentación no sea Rust.

Elegir por intuición antes de probar el foco con mando y una guía grande sería una decisión cara de revertir. Por eso no se crea todavía una app Android ni se elige un framework de UI.

En la **ola 2 (2026-12-25)** se ejecutó el spike AG-001: se investigó NSH en fuentes públicas, se construyó y ejecutó una demo mínima Rust-only, se construyó un prototipo propio de guía 10-foot con Compose for TV y se midieron ambos en `emulator-5554` (Android 15, `arm64-v8a`, 1920×1080, 320 dpi, AVD de teléfono/tableta con D-pad por ADB; **no TV real**). La evidencia está en [docs/spikes/ui-shell.md](../spikes/ui-shell.md) y [docs/spikes/guide-scale.md](../spikes/guide-scale.md); el detalle local (capturas, logs, APK) vive en `local/wave2-ui/**`, ignorado por Git.

## Decisión

1. **Se adopta Jetpack Compose for TV (Kotlin) como shell de UI de Fase 1**, con el núcleo Rust detrás de la fachada/FFI de [ADR-0001](0001-rust-first-android-host.md) y un host Kotlin fino para Media3, ciclo de vida y Keystore. La app de producto se creará en `apps/android-tv` en Fase 1 (no se toca en el PR del spike).
2. **NSH no se adopta para Fase 1: evaluado y no seleccionado.** NSH es real, obtenible y compilable —**Native Shell** ([longbridge/nsh](https://github.com/longbridge/nsh), `v0.11.0`, Apache-2.0; demo Rust-only con 4 botones construida en 9m49s y ejecutada en el emulador; D-pad básico funcionando)—, pero **no es un framework de Android TV soportado ni validado**: la petición de soporte TV ([#2103](https://github.com/longbridge/nsh/issues/2103)) se cerró `NOT_PLANNED`, el empaquetado no declara `LEANBACK_LAUNCHER` ni banner, no hay docs/tests/guía de TV, no hay validación en TV real/TalkBack/guía grande y su foco no cubre listas virtualizadas; además es un framework de 10 semanas con rupturas de API y crates acopladas a versión exacta.
3. **Estado condicionado: «Aceptada para Fase 1 con validación en TV real pendiente».** Autoriza el esqueleto de `apps/android-tv` y el comienzo de la implementación de Fase 1 con Compose for TV; **no** es «Aceptada» plena ni congela la shell/geometría ni declara paridad. Los criterios 1 (emulador **y TV real**) y 3 (TalkBack/TV) de este ADR siguen sin cumplirse. La condición para pasar a «Aceptada» sin reservas está en «Condición de aceptación». Si la validación en TV real falla, se reabre esta ADR y se reevalúa (incluida NSH y otras opciones).
4. **NSH se reevalúa sólo si** se cumplen todas: (a) soporte Android TV oficial o capa TV externa mantenida (no un fork privado) con Leanback, banner y teclas de mando; (b) evidencia en TV real de D-pad/Back/long-press/TalkBack/ciclo de vida; (c) rendimiento con guía de 3.000/50.000 y listas virtualizadas; (d) estabilidad y plan de upgrades; (e) integración real con host Kotlin/Media3; (f) auditoría de licencias/SBOM transitivo. Hasta entonces no se fija NSH en código de producto.
5. **Los tokens y la geometría de [visual-spec.md](../visual-spec.md) (D-03, aprobada por el owner el 2026-12-25) siguen siendo la fuente de verdad**; el prototipo es evidencia, no producto, y las desviaciones se registran en [spikes/ui-shell.md](../spikes/ui-shell.md) §4.

### Resultado del spike (evidencia real)

| Pieza | Resultado |
|---|---|
| NSH (Native Shell) | `v0.11.0` / tag `02c8f4fbae450c705340178e1ce34e49a44961c8` (2026-12-23), Apache-2.0, Longbridge; repo creado 2026-10-14, 18 releases en 10 semanas, 5.577 ★, 92 issues abiertas; Rust ≥1.97. Demo Rust-only (`nsh_base::button`, 4 botones) compilada para Android (`arm64-v8a`, 9m49s en frío, APK 7,13 MiB) y ejecutada en `emulator-5554`: `am start -W` 894 ms, foco D-pad básico (`Down→A1`, `Right→A2`, `Center→A2`, `Down→B2`, `Enter→B2`, `Left→B1`). **No** declara `LEANBACK_LAUNCHER`/banner; **no** hay guía, listas, TalkBack ni TV real probados. |
| Compose for TV | Prototipo propio `org.tivirust.spike.guide` (Kotlin, `androidx.tv:tv-material 1.0.1`, Compose BOM 2024.12.01, AGP 8.7.3, Gradle 8.9, Kotlin 2.0.21, JDK 21, `minSdk 23`, `targetSdk 35`); guía 10-foot con rail, grupos, carril de canales, timeline 240 dp/h, 6 filas de 48 dp, preview estático, panel de información, Detalle, Ajustes (7 filas), Búsqueda, Fuentes y Licencias; foco D-pad propio, Back, foco atrapado y memoria por ID. Datos sintéticos deterministas **3.000 canales / 50.000 programas**. |
| Mediciones (emulador) | Arranque frío **2.205 / 2.005 / 1.755 ms** (generación de datos 764 ms incluida); HOT 322 ms. Foco D-pad (n=155): **p50 14 ms, p95 25 ms, máx 48 ms** event→callback. `gfxinfo` scroll stress: 123 frames, **52 janky (42,28 %)** (legacy 15,45 %), p50 18 ms, p95 46 ms; tour: 388 frames, **202 janky (52,06 %)** (legacy 27,06 %), p50 18 ms, p95 53 ms. Memoria: **PSS 113.921 → 136.292 KB** (≈111 → 133 MiB) y RSS 202.552 → 231.804 KB. `top` instantáneo 0,0 % CPU. |
| Límites | Todo en `emulator-5554` (AVD de teléfono/tableta, sin `leanback`/`television`), build debug, GPU virtual software, sin TV real, overscan, mando físico, TalkBack, 4K, RTL, 1 h ni Media3. TiviMate 6.0.0 en ese AVD usa su layout compacto (no el TV de la spec). La comparación NSH↔Compose no es en igualdad de condiciones (probe de 4 botones frente a guía completa). |

El detalle, comandos y salidas están en [spikes/ui-shell.md](../spikes/ui-shell.md) y [spikes/guide-scale.md](../spikes/guide-scale.md).

### Evaluación de criterios

| Criterio | NSH (demo mínima) | Compose for TV (prototipo) | Estado |
|---|---|---|---|
| 1. D-pad y foco (guía, listas, diálogos, ajustes, atrás; emulador + TV real) | 4 botones; foco básico; sin listas, ajustes, atrás, long-press ni TV real | Guía/grupos/celdas/rail, Ajustes, Detalle, Búsqueda, Fuentes; Back/MENÚ/long-press y memoria en emulador; **TV real no** | **Parcial; TV real pendiente** |
| 2. Rendimiento 3.000/50.000 | No medido (sólo arranque de app mínima) | Medido en emulador: arranque, foco p95 25 ms, jank 42 % en scroll; sin TV/gama media ni release | **Parcial; no se declara 60 fps** |
| 3. Accesibilidad y TV (TalkBack, texto grande, contraste, teclas, Back/Home, ciclo de vida) | Docs/fixes recientes; sin probar TalkBack ni TV | Semántica/etiquetas básicas y Back/Menú en emulador; sin TalkBack, escala ni RTL | **No verificado** |
| 4. Integración (host Kotlin/Media3, FFI, eventos) | App Rust-only standalone; `nsh.aar`/`NshView` no probado con host/Media3 | Kotlin nativo; sin Media3 en el spike; FFI no probado (ADR-0001) | **Parcial, favorable a Compose** |
| 5. Coste y riesgo (build, pin, ritmo, comunidad, docs) | 10 semanas, 18 releases, rupturas, versión exacta, 92 issues; build 9m49s en frío | Gradle/AGP/Kotlin maduros; build reproducible; sin deps raras | **Compose favorable; NSH riesgo alto** |
| 6. Licencia y empaquetado (GPL, APK, ABI) | Apache-2.0; APK 7,13 MiB; sin `LEANBACK_LAUNCHER`; SBOM transitivo pendiente | Apache-2.0; APK 7,33 MiB debug con `LEANBACK_LAUNCHER`; deps fijadas; sin release/AAB/SBOM | **Compatible; release pendiente** |

### Condición de aceptación

Para pasar de «Aceptada para Fase 1 con validación en TV real pendiente» a **«Aceptada»** (sin reservas):

1. **TV real (bloqueante):** al menos una TV Android real (idealmente dos gamas, 1080p y, si hay, 4K) con mando físico: mapa D-pad completo, Back, Menú, long-press, foco inicial/memoria, bordes, overscan con recorte del 5 %, legibilidad a 2–3 m y ausencia de P0/P1.
2. **Rendimiento en gama media:** build release, perfilado real, objetivo de fluidez con 3.000/50.000 y presupuesto de memoria; resolver el jank observado en emulador si se confirma en TV.
3. **Accesibilidad:** TalkBack/Switch Access en pantallas y overlays principales, escala de texto 1.3–2.0×, RTL forzado y pseudo-localización; sin P0/P1.
4. **Integración:** Media3 y host Kotlin en su tarea/ADR; **preview en vivo** (VIS-02) sólo si se mide que no daña scroll ni rendimiento en gama media; Fase 0 usa tarjeta estática/fallback.
5. **Embalaje:** actualizar `docs/development.md` con los comandos oficiales y `docs/compliance/**`/SBOM al incorporar las dependencias de producto; fijar versiones y avisos.

Si alguna de estas condiciones falla, esta ADR se reabre y se reevalúa la shell (incluida NSH).

### Documentos pendientes de actualización en la integración (atendidos)

> **Nota de vigencia (2026-12-25).** Esta lista quedó atendida en la integración de la ola 2 y la [continuación de Fase 0](../decisions/2026-12-25-continuacion-fase-0.md): `AGENTS.md`, `README.md`, `docs/product-brief.md`, `docs/roadmap.md`, `docs/agents/status.md`, `docs/agents/backlog.md`, `CHANGELOG.md` y `docs/compliance/**` se actualizaron; ADR-0004, ADR-0005 y ADR-0006 llevan su nota de vigencia (2026-12-25). No quedan pendientes de esta lista. La decisión sigue condicionada a la validación en TV real.

La revisión de la ola 2 actualizó los documentos vivos de arquitectura y referencia afectados (`docs/architecture.md`, `docs/tivimate-reference.md` y `apps/android-tv/README.md`). Quedan otros que siguen describiendo la shell como pendiente y que la integración de la ola 2 debe actualizar; no se tocan en este PR por write scope o por ser ADR aceptadas/fotos fechadas:

- **Fuera de write scope de S6:** `AGENTS.md` (§1.4), `README.md`, `docs/product-brief.md`, `docs/roadmap.md`, `docs/agents/status.md`, `docs/agents/backlog.md` y `CHANGELOG.md`. Aplicar los textos sugeridos en el PR de la ola 2 antes del merge.
- **ADR aceptadas (no se editan sin owner):** `docs/adr/0004-visual-parity-and-open-assets.md` y `docs/adr/0005-tivimate-as-primary-reference.md` mencionan «ADR-0002 pendiente» como contexto de su fecha; se dejan como histórico y esta ADR los supera en ese punto.
- **Fotos fechadas:** `docs/compliance/dependency-inventory.md` (2026-12-24, commit `1c04776`) refleja la foto anterior; se actualizará al incorporar las dependencias de producto.

Si la integración no aplica estas actualizaciones, el repositorio quedaría con afirmaciones contradictorias sobre la shell; el PR de la ola 2 deja la lista y los textos sugeridos.

## Alternativas consideradas

- **Adoptar NSH directamente.** Atractivo por la apuesta Rust y ya hay una demo compilada y ejecutada; pero no es un framework de Android TV soportado, no hay validación TV/TalkBack/guía grande, el empaquetado no es Leanback y el ritmo de cambios es alto. Se descarta para Fase 1; se reevalúa con las condiciones de la Decisión 4.
- **Adoptar Compose for TV directamente, sin spike.** Menor riesgo de UI, pero habría renunciado a medir la propuesta Rust-first y a documentar por qué NSH no se elige. Se descarta: el spike se hizo y deja evidencia reproducible.
- **Crear ambos esqueletos desde ya.** Duplica mantenimiento y fija decisiones antes de tener datos. Se descarta.
- **Elegir un tercer framework o una app WebView.** No se ha evaluado; el alcance del spike era NSH frente a Compose for TV. Cualquier alternativa exigiría un ADR y una evaluación propios.

## Consecuencias

- **Positivas:** decisión informada con evidencia real y reproducible; NSH queda evaluado sin descartarlo por desconocimiento; Compose for TV encaja con el host Kotlin/Media3 y reduce el riesgo de D-pad/TV; el prototipo y sus mediciones sirven de línea base para Fase 1.
- **Costes y riesgos:** la evidencia es de emulador (AVD de teléfono/tableta, build debug, GPU software); el jank observado no permite declarar 60 fps ni rendimiento de gama media; TiviMate no muestra su layout TV en este AVD, así que la comparación de composición es parcial; NSH podría mejorar su soporte TV y merecer reevaluación. La capa de presentación no es Rust (es Kotlin/Compose), a cambio del riesgo menor; el núcleo Rust sigue tras la fachada/FFI.
- **Seguimiento:**
  - Crear `apps/android-tv` con esqueleto Compose for TV + host Kotlin + fachada Rust/FFI en Fase 1 (no en este PR).
  - Validación en TV real (bloqueante, condiciones de arriba); TalkBack, escala de texto, RTL y perfilado en gama media.
  - `docs/development.md` (comandos oficiales) y `docs/compliance/**`/SBOM al incorporar dependencias de producto.
  - Repetir el escenario 3.000/50.000 en TV real con mando físico; revisar D-03 antes de congelar.
  - Reevaluar NSH si se cumplen (a)–(f) de la Decisión 4.
  - Issues derivadas propuestas en [spikes/ui-shell.md](../spikes/ui-shell.md) §11 y en el PR.
