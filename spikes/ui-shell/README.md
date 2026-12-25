# Spike de shell de UI (AG-001 / AG-004)

Evidencia y prototipos de la **ola 2 (S6, 2026-12-25)** para elegir la shell de UI de TiviRust y probar la guía a escala (3.000 canales / 50.000 programas). **No es producto**: no hay app de producto, Media3 ni datos reales.

- **Decisión:** [docs/adr/0002-ui-shell-spike.md](../../docs/adr/0002-ui-shell-spike.md) — **Aceptada para Fase 1 con validación en TV real pendiente**: Compose for TV (Kotlin) para Fase 1; NSH (Native Shell) evaluado con demo mínima y no seleccionado para Fase 1.
- **Evidencia e informe:** [docs/spikes/ui-shell.md](../../docs/spikes/ui-shell.md) · [docs/spikes/guide-scale.md](../../docs/spikes/guide-scale.md).
- **Límite:** todo se midió en `emulator-5554` (Android 15, `arm64-v8a`, 1920×1080, 320 dpi, AVD de teléfono/tableta con D-pad por ADB), **no en una TV real**. Sin overscan, mando físico, TalkBack, 4K ni 1 h.

## Contenido

| Ruta | Qué es |
|---|---|
| [`compose/`](compose/) | Prototipo propio **Compose for TV**: guía 10-foot con rail, grupos, canal, timeline, panel de información, preview estático, Detalle, Ajustes, Búsqueda, Fuentes y Licencias; foco D-pad propio, Back y memoria; 3.000/50.000 sintéticos. Incluye `README.md` (arquitectura, versiones, licencias, resultados, desviaciones) y `scripts/` reproducibles (`build.sh`, `install.sh`, `measure.sh`, `analyze_perf.py`). |
| [`nsh/`](nsh/) | Demo mínima **NSH (Native Shell) 0.11.0** Rust-only (4 botones con foco D-pad) y `README.md` con build/run y evidencia; `LICENSE-APACHE` de NSH. Se construyó y ejecutó en el emulador; no es una guía ni una app de TV. |
| [`docs/spikes/ui-shell.md`](../../docs/spikes/ui-shell.md) | Informe del spike: NSH, Compose, contraste con TiviMate 6.0.0, criterios ADR-0002, recomendación, licencias y no verificado. |
| [`docs/spikes/guide-scale.md`](../../docs/spikes/guide-scale.md) | Informe de la guía a escala: datos, arquitectura, mediciones reales y límites. |

## Reproducir (resumen)

```sh
# Compose for TV (JDK 21, Android SDK, emulator-5554 encendido)
cd spikes/ui-shell/compose
# local.properties (ignorado): sdk.dir=$HOME/Library/Android/sdk
./scripts/build.sh
./scripts/install.sh
./scripts/measure.sh

# NSH (ver spikes/ui-shell/nsh/README.md para rutas/versiones exactas)
cd local/wave2-ui/nsh/demo/dpad-probe   # proyecto de trabajo local; la fuente versionada está en spikes/ui-shell/nsh/
```

Los scripts de Compose escriben la evidencia en `local/wave2-ui/evidence/` (ignorado) y rechazan cualquier emulador que no sea `emulator-5554`. El APK, las capturas, los logs, el proyecto NSH con `target/` y la caché de Gradle **no se versionan**; el árbol versionado solo contiene código, scripts, README, licencias, wrapper y `.gitignore`.

## Clean-room y licencias

Código, iconos (Canvas propio), textos y datos son propios de esta sesión. No se copiaron ni versionaron código, assets, layouts, textos, iconos, fuentes ni capturas de TiviMate; la referencia se consultó y midió en local (`local/reference/tivimate/` y `local/wave2-ui/reference/`), nunca se incorporó. Dependencias y versiones: `compose/README.md` §5 y `docs/spikes/ui-shell.md` §9 (Compose/AndroidX/Kotlin/AGP/Gradle y NSH: Apache-2.0; Roboto del sistema no empaquetada; sin Phosphor en este spike).
