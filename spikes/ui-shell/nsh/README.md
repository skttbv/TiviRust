# NSH D-pad probe — demo mínima para AG-001 / ADR-0002

Demo mínima y reproducible de **Native Shell (NSH)** `v0.11.0` para el spike de shell de UI de
TiviRust. Es una app **Rust-only** (sin TSX, sin QuickJS, sin WebView): el motor, el layout y los
controles son Rust; en Android se dibuja con vistas Android nativas (`Button`, `ViewGroup`,
`StaticLayout`) a través de `nsh-platform-android`.

> **Estado:** construida y ejecutada el 2026-12-25 en `emulator-5554` (Android 15 / API 35,
> `arm64-v8a`, 1920×1080, 320 dpi, AVD de teléfono/tableta **no Android TV**). **No** se ha probado
> en una TV Android real, ni TalkBack, ni con 3.000 canales / 50.000 programas.
> Informe completo y evidencia cruda: `local/wave2-ui/nsh/report.md` (ignorado por Git; incluye
> ruta de capturas y logs).

## Qué hace

- Pinta un título, una línea de estado y 4 botones enfocables (`A1`, `A2`, `B1`, `B2`).
- `A1/A2/B1/B2` son `button()` de `nsh_base`: controles nativos enfocables con rol de botón.
- Al pulsar (Enter, D-pad centro o toque) actualiza `Presses` y `Last`.
- Al recibir foco de teclado/D-pad, el botón cambia de relleno (`focus_visible`), para que el foco
  sea visible en una captura.

## Resultado verificado (emulator-5554, 2026-12-25)

| Paso | Entrada | Resultado observado |
|---|---|---|
| Arranque | `am start` | 4 botones `focusable=true`; ninguno enfocado; el root `FrameLayout` tiene el foco |
| 1.ª flecha | `KEYCODE_DPAD_DOWN` | foco entra en la app y pasa a **A1** (`focused=true`; relleno gris visible) |
| Derecha | `KEYCODE_DPAD_RIGHT` | foco pasa a **A2** |
| Centro | `KEYCODE_DPAD_CENTER` | pulsación: `Presses: 1 · Last: A2` |
| Abajo | `KEYCODE_DPAD_DOWN` | foco pasa a **B2** |
| Enter | `KEYCODE_ENTER` | pulsación: `Presses: 2 · Last: B2` |
| Izquierda | `KEYCODE_DPAD_LEFT` | foco pasa a **B1** |

- Sin `FATAL EXCEPTION` ni crashes en `logcat` durante la prueba; la app permaneció en primer plano.
- `am start -W`: `LaunchState: COLD`, `TotalTime: 894 ms` (incluye arranque de app y sistema; no es
  una medida de rendimiento de UI ni de TV).
- Artefacto construido: `.nsh/out/DPad Probe.apk`, **7.475.737 bytes** (7,13 MiB), solo
  `arm64-v8a`, `minSdkVersion 26`, `targetSdkVersion 36`, firmado con la clave debug.
- **No verificado:** TV real, Android TV/Leanback (el APK no declara `LEANBACK_LAUNCHER` ni banner
  TV), TalkBack, teclas de canal/volumen, long-press, guía virtualizada, rendimiento, lifecycle.

La línea de estado arranca en `Presses: 0 · Last: A1` porque el índice inicial es 0; es un detalle
cosmético de la demo (no implica que A1 se haya pulsado).

## Estructura

```
spikes/ui-shell/nsh/
├── README.md            este archivo
├── LICENSE-APACHE       licencia de NSH (el esqueleto parte de su plantilla `nsh init --template rust`)
└── demo/
    ├── Cargo.toml       dependencias nsh-core / nsh-base 0.11.0 (+ backends de escritorio de la plantilla)
    ├── Cargo.lock       resoluciones fijadas (nsh-* 0.11.0; 389 paquetes, 388 de registro)
    ├── nsh.json         app "DPad Probe", id de ejemplo com.example.dpadprobe, root "App"
    ├── src/lib.rs       componente raíz y UI (código propio de la demo)
    ├── src/main.rs      arranque de escritorio de la plantilla (no interviene en el APK Android)
    ├── App.test.tsx     test de plantilla adaptado al texto de la demo; NO ejecutado en este spike
    └── tsconfig.json    configuración de la plantilla para el test/TSX
```

`target/`, `.nsh/` y el APK están ignorados por Git (`.gitignore` del proyecto y raíz); **no se
versionan binarios ni artefactos**.

## Build reproducible (probado)

Entorno exacto de la prueba (macOS 27.2.1, Apple silicon):

| Pieza | Versión / ruta usada |
|---|---|
| NSH CLI | `nsh 0.11.0 (02c8f4f)` — release `v0.11.0`, tag `02c8f4fbae450c705340178e1ce34e49a44961c8` |
| CLI asset | `nsh-macos-arm64.tar.gz`, 108 MiB, SHA-256 `0a226c02f5fed9f2259394f8aabd0ffb5bbdbdf226711ea4be429639ca91761c` (verificado con `shasum -a 256 -c`) |
| Rust | `rustc 1.98.1 (48a229cea 2026-09-01)` / `cargo 1.98.1` (NSH exige ≥1.97) + target `aarch64-linux-android` |
| Android SDK | `platforms;android-36`, `build-tools;36.1.0`, `platform-tools`; NDK `28.0.13004108` |
| JDK | OpenJDK 27 (Zulu 27.28+101-CA) |
| Crate NSH | `nsh-core`, `nsh-base` 0.11.0 desde crates.io (fijadas en `Cargo.lock`) |

Pasos (desde la raíz del repo; los artefactos van a `demo/.nsh/` y `demo/target/`, ignorados):

```sh
# 1) NSH CLI v0.11.0 (instalación manual verificada; no se usó el instalador)
mkdir -p local/wave2-ui/nsh/toolchain && cd local/wave2-ui/nsh/toolchain
curl -fsSL -O https://github.com/longbridge/nsh/releases/download/v0.11.0/nsh-macos-arm64.tar.gz
curl -fsSL -O https://github.com/longbridge/nsh/releases/download/v0.11.0/nsh-macos-arm64.tar.gz.sha256
shasum -a 256 -c nsh-macos-arm64.tar.gz.sha256 && tar xzf nsh-macos-arm64.tar.gz
./nsh/bin/nsh --version   # nsh 0.11.0 (02c8f4f)
cd - >/dev/null
# Alternativa oficial: NSH_VERSION=v0.11.0 curl -fsSL https://nsh.dev/install.sh | sh  (no usada aquí)

# 2) Rust con target Android (si tu rustup puede escribir en ~/.rustup: rustup target add aarch64-linux-android)
export PATH="$PWD/local/wave2-ui/nsh/toolchain/rustup/toolchains/1.98.1-aarch64-apple-darwin/bin:$PATH"
# (en esta sesión el HOME no era escribible: RUSTUP_HOME/CARGO_HOME locales, ver informe)

# 3) SDK/NDK
export ANDROID_HOME="$HOME/Library/Android/sdk"
export ANDROID_NDK_HOME="$ANDROID_HOME/ndk/28.0.13004108"

# 4) Construir el APK (solo arm64-v8a; sin emulador)
cd spikes/ui-shell/nsh/demo
../../../../local/wave2-ui/nsh/toolchain/nsh/bin/nsh package --target android --abi arm64-v8a
# → .nsh/out/DPad Probe.apk   (en la prueba: 9m49s de pared en frío; libnsh.so 8m11s; APK 7.475.737 B)

# 5) Instalar y lanzar en un emulador/dispositivo Android (en la prueba: emulator-5554, API 35)
adb -s emulator-5554 install -r ".nsh/out/DPad Probe.apk"
adb -s emulator-5554 shell am start -W -n com.example.dpadprobe/com.longbridge.nsh.AppActivity

# 6) Prueba D-pad + capturas
adb -s emulator-5554 shell input keyevent KEYCODE_DPAD_DOWN
adb -s emulator-5554 shell input keyevent KEYCODE_DPAD_RIGHT
adb -s emulator-5554 shell input keyevent KEYCODE_DPAD_CENTER
adb -s emulator-5554 shell input keyevent KEYCODE_DPAD_DOWN
adb -s emulator-5554 shell input keyevent KEYCODE_ENTER
adb -s emulator-5554 exec-out screencap -p > /tmp/dpad.png
adb -s emulator-5554 shell uiautomator dump /sdcard/ui.xml && adb -s emulator-5554 exec-out cat /sdcard/ui.xml
```

Notas de reproducibilidad:

- El primer `nsh package` descarga el componente `android` de la runtime (`v0.11.0`, 1,1 s en la
  prueba) y TypeScript 7.0.2 (0,58 s) para la configuración de la plantilla; el grueso es compilar
  `libnsh.so` en release para Android. No se midió un rebuild en caliente.
- El id `com.example.dpadprobe` es de ejemplo (el propio CLI avisa de que es un placeholder); no
  debe usarse para publicar. El APK va firmado con la debug key.
- No se ejecutó `nsh test` ni `cargo test`; no hay resultados de test que declarar.
- Para macOS el binario es `nsh-macos-arm64.tar.gz`; para otras plataformas, el asset homónimo de
  la release `v0.11.0`. El manifiesto Android generado no incluye `LEANBACK_LAUNCHER`, banner TV ni
  features de TV (verificado con `aapt2 dump badging/xmltree`); en un Android TV solo se lanzaría
  por adb u otro launcher, no desde el launcher estándar.

## Procedencia y licencia

- El esqueleto (`Cargo.toml`, `src/main.rs`, `nsh.json`, `App.test.tsx`, `tsconfig.json`,
  `.gitignore`) procede de la plantilla pública `nsh init --template rust` de Native Shell
  `v0.11.0`; `src/lib.rs` y el test están adaptados a esta demo propia.
- Native Shell es Apache-2.0, Copyright 2026 Longbridge (<https://github.com/longbridge/nsh>); la
  licencia se conserva en `spikes/ui-shell/nsh/LICENSE-APACHE`. Las crates `nsh-*` se consumen como
  dependencias Apache-2.0 (compatibles con GPL-3.0-or-later).
- No se ha usado código, assets ni datos de TiviMate ni de Patina.
