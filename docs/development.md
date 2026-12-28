# Guía de desarrollo

Esta guía explica cómo preparar el entorno, ejecutar la calidad y contribuir sin romper los límites de la arquitectura. Antes de tu primer PR, lee también [CONTRIBUTING.md](../CONTRIBUTING.md), [clean-room.md](clean-room.md) y [tivimate-reference.md](tivimate-reference.md). **Si eres un agente de IA, empieza por [`AGENTS.md`](../AGENTS.md) y [`docs/agents/workflow.md`](agents/workflow.md); este documento es la referencia técnica de entorno y calidad.**

## Requisitos

### Ahora (núcleo Rust)

- Git.
- [rustup](https://rustup.rs) con la toolchain fijada en [`rust-toolchain.toml`](../rust-toolchain.toml): **Rust 1.98.1**, `rustfmt` y `clippy`.
- Python 3.10 o posterior (para `scripts/check-docs.py`, `scripts/check-dco.py`, `scripts/check-secrets.py` y sus tests; solo biblioteca estándar, no se instalan paquetes).
- Opcional: `cargo doc --open` para navegar la API.

No hace falta Android SDK ni emulador para trabajar en `tivirust-core` o `tivirust-m3u`.

### Cuando exista el host Android

JDK 21, Android SDK/NDK, `adb` y las versiones que fije el proyecto. Se documentarán aquí y en [`apps/android-tv/README.md`](../apps/android-tv/README.md) al crear el esqueleto de Fase 1 ([ADR-0002](adr/0002-ui-shell-spike.md)); las versiones que usan los spikes de Fase 0 están en [Spikes y prototipos de Fase 0 (no producto)](#spikes-y-prototipos-de-fase-0-no-producto). No instales nada por adelantado basándote en supuestos.

## Puesta en marcha

```bash
git clone https://github.com/skttbv/TiviRust.git
cd TiviRust

rustup show
./scripts/check.sh
python3 scripts/check-docs.py

# Gobernanza (también en CI; ver scripts/README.md)
python3 -m unittest discover -s scripts/tests -p 'test_*.py' -v
python3 scripts/check-secrets.py
python3 scripts/check-dco.py --base origin/main --head HEAD
```

`rustup show` instala y activa la toolchain declarada por el repositorio. `./scripts/check.sh` ejecuta formato, Clippy, tests, doctests, rustdoc y la comprobación de documentación. `python3 scripts/check-docs.py` se puede ejecutar por separado: valida ficheros obligatorios, enlaces relativos, índice de ADR, ausencia de rutas locales absolutas y que la guía y las plantillas conserven la política de referencia TiviMate.

`scripts/check-dco.py` verifica el trailer `Signed-off-by` (DCO 1.1) de un rango de commits y `scripts/check-secrets.py` hace un escaneo básico de secretos; su alcance, allowlist y límites están en [`scripts/README.md`](../scripts/README.md). Son controles de apoyo: no validan identidad legal ni sustituyen la revisión humana. El ruleset activo `Proteger main` (configurado el 2026-12-25; ver [decisiones de continuación](decisions/2026-12-25-continuacion-fase-0.md) CONT-06 y [scripts/README.md](../scripts/README.md)) ya exige pull request y los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning` como requeridos; no exige aprobaciones formales (ver «Integración continua»).

Si `cargo` no está en tu `PATH` pero `rustup` sí, el script localiza la toolchain y añade sus binarios al `PATH` automáticamente. Para ejecutar los comandos a mano en ese caso, haz lo mismo o añade el directorio de la toolchain a tu `PATH`:

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --all-features --locked -- -D warnings
cargo test --workspace --all-targets --all-features --locked
cargo test --workspace --doc --all-features --locked
RUSTDOCFLAGS="-D warnings" cargo doc --workspace --no-deps --locked
```

Para desarrollo local, el atajo más habitual:

```bash
cargo fmt --all
cargo test --workspace
```

## Estructura del repositorio

```text
crates/
  tivirust-core/     Dominio puro; sin I/O ni Android
  tivirust-m3u/      Parser M3U/M3U8, tests y fixtures sintéticos
apps/
  android-tv/        Reservado para host + UI de Fase 1 (ADR-0002; aún sin app ni APK)
docs/
  adr/               Decisiones de arquitectura
  agents/            Manual de operación con agentes
  plans/             Plan de Fase 1 y runbook de validación en TV real
  architecture.md    Límites, flujos y decisiones abiertas
  product-brief.md   Visión, principios y alcance del MVP
  roadmap.md         Fases y criterios de salida
  clean-room.md      Clean-room de expresión y procedencia
  tivimate-reference.md  TiviMate como referencia: fuentes, método y paridad
  visual-spec.md     Objetivo visual, tokens, foco, movimiento y QA
  development.md     Esta guía
.github/             CI, plantillas, Dependabot, CODEOWNERS
AGENTS.md            Manual operativo de agentes (entrada obligatoria)
scripts/check.sh     La misma calidad que CI en local
scripts/check-docs.py Comprobación de documentación
scripts/check-dco.py Verificación DCO (Signed-off-by) de un rango de commits
scripts/check-secrets.py Escaneo básico de secretos sobre el árbol
scripts/tests/       Tests offline de los scripts de gobernanza
scripts/README.md    Uso, CLI, límites y allowlist de los scripts
spikes/              Spikes y prototipos aislados de Fase 0 (no producto; ver spikes/README.md)
```

## Flujo de trabajo

0. **Lee y reclama.** Si eres un agente, lee [`AGENTS.md`](../AGENTS.md), [`docs/agents/status.md`](agents/status.md), [`docs/agents/workflow.md`](agents/workflow.md), [`tivimate-reference.md`](tivimate-reference.md) y la tarea/issue. Acuerda el write scope antes de editar.
1. **Elige o abre una issue.** Las funcionalidades y spikes deben estar acordados antes de escribir código; los arreglos pequeños y las mejoras de documentación pueden ir directos a PR. Usa las plantillas.
2. **Crea una rama corta desde `main`:** `feat/<tema>`, `fix/<tema>`, `docs/<tema>` o `spike/<tema>`.
3. **Haz un cambio pequeño y coherente.** Evita mezclar refactors masivos con funcionalidad.
4. **Añade o actualiza pruebas y documentación.** Toda conducta nueva debe quedar cubierta; las decisiones relevantes necesitan un ADR.
5. **Pasa la calidad:** `./scripts/check.sh` y `python3 scripts/check-docs.py`.
6. **Firma tus commits:** `git commit -s` añade `Signed-off-by` según el [DCO](../DCO). Usa la identidad autorizada por el owner; si eres un agente y no está configurada, no inventes una firma: deja los cambios y avisa. Sin firma, el PR no se puede integrar.
7. **Abre el PR** con la plantilla, enlaza la issue y explica qué has probado y qué no has podido verificar.
8. **Revisión y merge.** Se busca una **revisión independiente** (otro agente o el owner; nunca el propio autor). El ruleset `Proteger main` exige pull request, los cuatro checks requeridos e historia lineal (`required_linear_history`): no hay push directo a `main` y el merge es por squash o rebase. No exige aprobaciones formales (0 aprobaciones obligatorias) porque hay un único maintainer y GitHub no permite autoaprobar, pero la **revisión independiente sigue siendo requisito de proceso**. El merge corresponde al owner o al Lead designado, solo con CI verde y revisión independiente; no se hace merge de PRs con CI rojo.

### Commits

Usamos [Conventional Commits](https://www.conventionalcommits.org/) de forma orientativa:

```text
feat(m3u): aceptar atributos sin comillas
fix(m3u): reportar la línea del EXTINF sin URL
docs(adr): registrar la decisión de licencia
chore(ci): actualizar actions/checkout
```

El asunto en imperativo, claro y en inglés o español; el repositorio ya mezcla documentación en español y código/identificadores en inglés. El cuerpo explica el **por qué** cuando no sea obvio.

## Convenciones de código

- **Rust 2024**, formateado con `rustfmt`; sin opciones inestables.
- **Clippy sin warnings** en CI (`-D warnings`).
- **`unsafe` prohibido** en las crates de dominio y parsers mediante `forbid(unsafe_code)`. Cualquier necesidad futura de FFI debe aislarse en una crate específica y justificarse en un ADR; la frontera Rust↔Kotlin está decidida en [ADR-0007](adr/0007-ffi-boundary.md) (UniFFI principal, JNI manual como escape acotado; `tivirust-ffi`, aún no implementada).
- **Rustdoc y API pública en inglés**, con ejemplos cuando ayuden. La documentación de producto y las decisiones se escriben en español.
- **Errores tipados** con `Display` y `std::error::Error`; sin `unwrap()`/`expect()` en código de producción, sin pánicos ante entrada de usuario.
- **Sin I/O oculto:** un parser recibe datos y devuelve dominio o error. La red, disco y reloj se inyectan como puertos en capas superiores.
- **Validación en el dominio:** los tipos expresan invariantes; no se confía en que la UI o el parser las respeten.
- **Dependencias justificadas:** cada crate nueva debe resolver un problema real. Se evitan dependencias en el núcleo salvo que aporten un valor claro.

### Añadir una crate o un adaptador

1. Comprueba en [architecture.md](architecture.md) que el límite tiene sentido y que no invade otra capa.
2. Añádela a `[workspace].members` y reutiliza la configuración de `[workspace.package]` y `[workspace.lints]`.
3. Depende de `tivirust-core` si necesitas dominio; nunca al revés.
4. Define la API mínima, documentada, con errores explícitos y sin acoplar UI/Android.
5. Añade tests de camino feliz y error con **fixtures sintéticos**; incluye entradas límite y malformadas.
6. Actualiza la documentación de arquitectura y el CHANGELOG si el cambio es visible.

## Pruebas y fixtures

- Los tests viven junto a la crate (`#[cfg(test)]`) o en `tests/` para integración.
- Los fixtures van en `crates/<crate>/tests/fixtures/` y se versionan. Deben ser inventados, mínimos y legibles; usa dominios `.invalid` o `.test`.
- **Nunca** uses listas reales, URLs con credenciales, EPG de un proveedor, capturas personales ni datos de usuarios.
- Los tests no acceden a la red ni dependen de la hora local; los casos de zona horaria se harán con datos explícitos.
- Cubre entradas inválidas y límites: BOM, CRLF, líneas vacías, comillas, comas, Unicode, tamaños grandes.
- Los parsers de formatos abiertos son buenos candidatos a property tests/fuzzing cuando el formato lo justifique.

Ejecutar solo una crate:

```bash
cargo test -p tivirust-m3u
cargo test -p tivirust-m3u --test m3u
```

## Documentación y ADRs

- Actualiza `docs/` junto con el código cuando cambie el alcance, la arquitectura, la seguridad o el flujo de desarrollo.
- En producto, UX, visual, datos o comportamiento, documenta la referencia TiviMate consultada, la paridad esperada y las desviaciones intencionadas. Las capturas de TiviMate son referencia local o adjunta al PR; no se versionan en `docs/`.
- Una decisión cara de revertir —tecnología, límite entre módulos, modelo de datos, licencias, empaquetado— requiere un ADR en [`docs/adr/`](adr/). Copia la plantilla y enlázalo desde la issue o PR.
- Las ADR aceptadas no se reescriben: si cambia la decisión, se crea otra y se marca la anterior como sustituida.
- No incorpores documentos, textos legales, traducciones ni capturas de terceros sin licencia compatible; consultar la referencia TiviMate no es incorporarla.

## Seguridad y privacidad

- Nunca escribas credenciales, tokens, URLs completas de proveedores ni datos personales en logs, tests, issues o commits.
- No incluyas `local.properties`, keystores, `.env` ni ficheros de usuario; están en `.gitignore`, pero la responsabilidad final es de quien commitea.
- Para vulnerabilidades, sigue [SECURITY.md](../SECURITY.md); no abras un issue público.
- Si añades una dependencia, revisa su licencia, mantenimiento y superficie de ataque. La cadena de suministro se auditará antes de releases.

## Integración continua

El workflow [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) se ejecuta en cada push a `main`, en cada PR y bajo demanda (`workflow_dispatch` con inputs opcionales `base`/`head` para DCO). Tiene cuatro jobs con permisos `contents: read` y checkout fijado por SHA; el job `rust` (`Calidad y documentación`) ejecuta:

1. instalación de la toolchain declarada en el repositorio;
2. `python3 scripts/check-docs.py` (documentación, enlaces y ficheros obligatorios);
3. `cargo fmt --all -- --check`;
4. `cargo clippy --workspace --all-targets --all-features --locked -- -D warnings`;
5. tests (incluidos doctests);
6. `cargo doc` con `RUSTDOCFLAGS="-D warnings"`.

El resto de jobs añade:

7. `python3 scripts/check-dco.py --include-merges` en el job `dco` (`DCO`): rango `base.sha..head.sha` en PR; `before..after` en push (si `before` es todo ceros, revisa todo el historial alcanzable); `base`/`head` opcionales o merge-base con la rama por defecto en `workflow_dispatch`. En CI se exige también `Signed-off-by` a los merge commits (el script sin la bandera los excluye por defecto);
8. tests de scripts y `python3 scripts/check-secrets.py` en el job `secrets` (`Secret scanning`);
9. tests de `tools/sbom` y `python3 tools/sbom/validate_sbom.py --check` (SBOM del workspace), más `python3 tools/sbom/generate_apk_sbom.py --check` y `python3 tools/sbom/validate_apk_sbom.py --check` (SBOM del APK del spike, perfil propio), en el job `sbom` (`SBOM`), que validan esquema, valores derivados y frescura byte a byte de ambos artefactos.

El ruleset activo **`Proteger main`** (configurado el 2026-12-25; [decisiones de continuación](decisions/2026-12-25-continuacion-fase-0.md) CONT-06) exige **pull request** y los checks requeridos **`Calidad y documentación`**, **`DCO`**, **`SBOM`** y **`Secret scanning`**; mantiene `deletion`, `non_fast_forward` y `required_linear_history` y no configura actores de bypass. `required_approving_review_count` es **0** porque el repositorio tiene un único maintainer con cuenta y GitHub no permite autoaprobar: la **revisión independiente sigue siendo requisito de proceso** (`AGENTS.md` y [`workflow.md`](agents/workflow.md)) y se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos. El owner puede modificar el ruleset. Los límites de cada script, de los rangos DCO y del propio ruleset están en [`scripts/README.md`](../scripts/README.md).

La primera ejecución real del workflow (PR #24, run `51762577936`, 2026-12-25) pasó los cuatro jobs con el workflow de la ola 2; en la integración se añadió al job `SBOM` la validación del SBOM del APK del spike y los tests de `tools/sbom`. El PR #28 pasó 4/4 jobs en verde en sus runs `51840478446`, `51840712086` y `51842019486`, y el push a `main` tras el merge (`29ddecc`) pasó 4/4 en el run `51845519963`. El ruleset `Proteger main` está activo desde el 2026-12-25; su primera validación real fue el PR #38 (runs `51851471372` y `51851718795`, 4/4 en verde; el merge estuvo BLOCKED con checks pendientes y pasó a CLEAN al completarse).

El siguiente hito de Fase 0 es la validación en TV real ([runbook](plans/tv-real-validation.md); AG-011 [#29](https://github.com/skttbv/TiviRust/issues/29)); el [plan de Fase 1](plans/phase-1.md) y sus issues están preparados y bloqueados hasta el cierre del gate (AG-010).

Dependabot abre PRs semanales para Cargo y GitHub Actions. Se revisan como cualquier otro cambio.

## Spikes y prototipos de Fase 0 (no producto)

Los cinco spikes de la ola 2 (2026-12-25) viven en [`spikes/`](../spikes/README.md), con su índice en [`spikes/README.md`](../spikes/README.md) y su evidencia en `docs/spikes/*.md`. Son **workspaces/proyectos aislados**: cada uno tiene su propio `Cargo.toml`/`[workspace]` o proyecto Gradle, lockfile y README, y **no** son miembros del workspace Cargo raíz, **no** entran en su SBOM ni son app de producto. Los binarios, APK, capturas, credenciales de desarrollo y salidas de build no se versionan: viven en `local/` (ignorado por Git). Lo medido en la ola 2 es en escritorio o en emulador Android 15 con perfil TV; la **sesión AG-011 del 2026-12-26** ejecutó el prototipo de guía y el harness Media3 en **TV real D01/D02** (evidencia en [`docs/spikes/tv-real-2026-12-26.md`](spikes/tv-real-2026-12-26.md); crudos en `local/tv-real/**`), sin que eso sea producto, release ni cierre del gate (recomendación HOLD). `./scripts/check.sh` y la CI raíz cubren solo el workspace raíz; los comandos y requisitos de cada spike están en su README y en [`spikes/README.md`](../spikes/README.md).

| Spike | Qué valida | README | Evidencia |
|---|---|---|---|
| Persistencia (escritorio) | SQLite embebido, migraciones, cifrado de campo, identidad de canales y benchmark 3.000/50.000. | [`spikes/persistence/README.md`](../spikes/persistence/README.md) | [`docs/spikes/persistence.md`](spikes/persistence.md) |
| Shell de UI y guía a escala | NSH frente a Compose for TV y prototipo de guía 10-foot con 3.000/50.000. | [`spikes/ui-shell/README.md`](../spikes/ui-shell/README.md) | [`docs/spikes/ui-shell.md`](spikes/ui-shell.md) · [`docs/spikes/guide-scale.md`](spikes/guide-scale.md) |
| Reproducción Media3 | Harness Kotlin/Media3 sobre los fixtures sintéticos: reproducción, errores, recuperación y soak. | [`spikes/playback/README.md`](../spikes/playback/README.md) | [`docs/spikes/playback.md`](spikes/playback.md) |
| Frontera FFI (JNI manual y UniFFI) | Coste y ergonomía de dos variantes de la frontera Rust↔Kotlin sobre `tivirust-m3u`. | [`spikes/ffi/jni/README.md`](../spikes/ffi/jni/README.md) · [`spikes/ffi/uniffi/README.md`](../spikes/ffi/uniffi/README.md) | [`docs/spikes/ffi-boundary.md`](spikes/ffi-boundary.md) |
| Empaquetado por ABI y SBOM | APK reproducibles por ABI con firma de desarrollo, inspección y SBOM del APK. | [`spikes/packaging/README.md`](../spikes/packaging/README.md) | [`docs/spikes/packaging.md`](spikes/packaging.md) |

Las herramientas usadas por los spikes (no son el toolchain oficial del producto) quedan fijadas en cada README: **JDK 21**, Android SDK **35**, NDK **27.1.12297006**, Gradle **8.9**, Rust **1.98.1** y ffmpeg/ffprobe **8.0.1**; el spike de persistencia es solo Rust de escritorio. El toolchain del host Android de producto se documentará en Fase 1.

### Persistencia (aislada)

[`spikes/persistence/`](../spikes/persistence/README.md) es un crate Rust aislado para validar en escritorio los supuestos de [ADR-0006](adr/0006-persistence-and-credentials.md) con datos sintéticos: SQLite con `rusqlite` (`bundled`), migración, consultas representativas, AES-256-GCM de campo con AAD, reglas de identidad y benchmark 3.000/50.000. Tiene su propio `[workspace]` y `Cargo.lock`; **no es miembro del workspace raíz, no es código de producto y no entra en el SBOM del workspace**. Sus comandos y resultados están en el README del spike y en el [anexo de evidencia](spikes/persistence.md) §9; no cubre Android, Keystore real, Auto Backup ni TV.

```bash
cd spikes/persistence
cargo test
cargo run --release --bin bench
```

No requiere red en ejecución (los datos son sintéticos y se generan con semilla fija). La primera compilación descarga las dependencias fijadas en su `Cargo.lock`.

## Releases

Todavía no hay releases ni APK de producto (los APK de los spikes no se versionan ni se distribuyen). Cuando existan:

- Se seguirá SemVer para el código y se mantendrá [CHANGELOG.md](../CHANGELOG.md).
- Las etiquetas irán firmadas y asociadas a un commit de `main` con CI verde.
- Cada release incluirá binarios/APK por ABI, checksums, avisos de licencias, SBOM y notas de cambios.
- La primera distribución será GitHub Releases y/o F-Droid; Play Store u otras tiendas se evaluarán aparte.
- Antes de publicar se revisarán marca, privacidad, procedencia y cumplimiento de licencias.

## Problemas frecuentes

**`cargo: command not found`.** `rustup` puede estar instalado sin los shims de Cargo en `PATH`. Usa `./scripts/check.sh`: detecta la toolchain fijada, añade sus binarios al `PATH` y ejecuta todo. Como alternativa, añade el directorio de binarios de Rust a tu `PATH` o instala Rust con [rustup.rs](https://rustup.rs).

**`error: no such command: fmt` o `clippy` con `rustup run`.** `rustup run` no añade el directorio `bin` de la toolchain al `PATH`, y Cargo busca `rustfmt`/`clippy` como subcomandos externos. Usa `./scripts/check.sh` o ejecuta `PATH="$(rustup run 1.98.1 rustc --print sysroot)/bin:$PATH" cargo ...`.

**Cambió la toolchain y falla un lint.** `rust-toolchain.toml` fija la versión para todo el repositorio. Ejecuta `rustup show` y borra artefactos solo si es imprescindible (`cargo clean`).

**Un fixture `.m3u` no aparece en `git status`.** `.gitignore` bloquea listas reales por defecto; los fixtures versionados bajo `crates/**/fixtures/` están permitidos. Comprueba la ruta antes de forzar nada con `git add -f`.
