# Scripts de calidad y gobernanza

Utilidades de desarrollo y CI de TiviRust. Son herramientas del repositorio, no producto: usan solo la biblioteca estándar de Python 3 y `git`, no acceden a la red y no instalan dependencias.

| Script | Qué hace | Dónde se ejecuta en CI |
|---|---|---|
| [`check.sh`](check.sh) | Calidad Rust local: formato, Clippy, tests, doctests, rustdoc y `check-docs.py` | job `rust` («Calidad y documentación») |
| [`check-docs.py`](check-docs.py) | Comprobaciones de documentación: ficheros obligatorios, enlaces, rutas locales y política de referencia | job `rust` |
| [`check-dco.py`](check-dco.py) | Verifica el trailer `Signed-off-by` (DCO 1.1) en un rango de commits | job `dco` («DCO») |
| [`check-secrets.py`](check-secrets.py) | Escaneo básico y determinista de secretos sobre ficheros versionados o no ignorados | job `secrets` («Secret scanning») |
| [`tests/`](tests/) | Tests `unittest` de `check-dco.py` y `check-secrets.py` | job `secrets` |

El SBOM se valida en el job `sbom` («SBOM») con `tools/sbom/validate_sbom.py --check` (workspace) y `tools/sbom/generate_apk_sbom.py --check` + `tools/sbom/validate_apk_sbom.py --check` (SBOM del APK del spike, perfil propio), además de los tests de `tools/sbom`; no hay script nuevo en este directorio para eso.

## Requisitos y comandos

Python 3.10 o posterior (probado con 3.10.2), `git` y, para Rust, la toolchain fijada en `rust-toolchain.toml`. No se instala ningún paquete Python.

```bash
# Todo el flujo local de scripts
python3 -m unittest discover -s scripts/tests -p 'test_*.py' -v
python3 scripts/check-secrets.py
python3 scripts/check-dco.py --base origin/main --head HEAD

# Ayuda de cada script
python3 scripts/check-dco.py --help
python3 scripts/check-secrets.py --help
```

## `check-dco.py`: DCO 1.1 en commits

```bash
python3 scripts/check-dco.py --help
python3 scripts/check-dco.py --base origin/main --head HEAD
python3 scripts/check-dco.py --head HEAD                      # todo el historial alcanzable
python3 scripts/check-dco.py --base 0000000000000000000000000000000000000000 --head <sha>
python3 scripts/check-dco.py --base origin/main --head HEAD --include-merges --verbose
python3 scripts/check-dco.py --base <base> --head <head> --root <ruta-al-repo>
```

**Qué comprueba.** Recorre los commits de `base..head` (la base es exclusiva; la cabeza, inclusiva) y exige a cada commit al menos un trailer `Signed-off-by: Nombre <correo>` en el **bloque de trailers final**: el último párrafo del mensaje, separado del cuerpo por una línea en blanco y formado solo por líneas `Token: valor` (y continuaciones indentadas). El formato es el que añade `git commit -s`. El token se reconoce sin distinguir mayúsculas/minúsculas, como en Git; el valor debe tener nombre no vacío y correo con `@`, sin espacios ni `<>`. **En CI se llama con `--include-merges`**, de modo que los merge commits del rango también deben llevar `Signed-off-by`; sin esa bandera, el script excluye los merge commits.

- Un `Signed-off-by` solo en prosa, mezclado con prosa en el último párrafo o en un párrafo anterior no cuenta.
- Un trailer `Signed-off-by` mal formado (sin correo, sin nombre, sin espacio tras los dos puntos, vacío, etc.) hace fallar el commit aunque exista otro válido; el diagnóstico indica cuál falla.
- Varios trailers (`Assisted-by`, `Co-authored-by`, `Refs`, etc.) están permitidos; `Signed-off-by` puede ir en cualquier posición del bloque.
- Un **merge commit** se excluye por defecto si se invoca el script a mano sin banderas; `--include-merges` lo exige también. **El job `dco` pasa `--include-merges`**, así que en CI un merge commit sin `Signed-off-by` hace fallar el check (alineado con «todos los commits» de `CONTRIBUTING.md`). A 2026-12-25 el historial lineal alcanzable desde `HEAD` tiene 6 commits y ningún merge commit (`--head HEAD --include-merges` → 6/6 OK) tras el squash del PR #28; la opción se mantiene porque el ruleset exige historia lineal y un PR no debería introducir merge commits.
- Un rango vacío (`base == head`, o sin commits nuevos) es válido y sale con 0.
- Si `--base` se omite o es todo ceros, se revisa **todo el historial alcanzable desde `--head`** (comportamiento fail-closed para ramas nuevas o `before` todo ceros en un push).
- `--verbose` lista también los commits que pasan. `--root` permite apuntar a otro repositorio Git (tests y simulación); por defecto usa la raíz del repositorio inferida de la ruta del script.

**Salida y códigos.** Los fallos se diagnostican por commit en `stderr` con SHA corto, asunto y motivo; el resumen correcto va a `stdout`. Códigos: `0` DCO correcto (incluido rango vacío), `1` hay commits sin firma válida, `2` error de uso, de Git o revisión no resoluble. No modifica el repositorio ni la historia.

**Rangos en CI.** El job `dco` hace checkout con `fetch-depth: 0` y resuelve el rango antes de llamar al script:

| Evento | `--base` | `--head` | Fallback |
|---|---|---|---|
| `pull_request` | `github.event.pull_request.base.sha` | `github.event.pull_request.head.sha` | — |
| `push` | `github.event.before` | `github.event.after` | Si `before` es todo ceros (creación de rama), el script revisa todo el historial alcanzable desde `after` |
| `workflow_dispatch` | input opcional `base` | input opcional `head`, por defecto `github.sha` | Sin `base`: merge-base con `origin/<rama por defecto>`; si esa referencia no existe, todo el historial alcanzable desde `head`; si no hay ancestro común, error con código 2 |

**Límites.** Comprueba presencia y forma del trailer; **no** verifica identidad legal, autoría, derecho a contribuir, que el firmante sea el autor o el committer, ni firma criptográfica (`git commit -S`/tags). La firma criptográfica es un control distinto y no se exige aquí. La responsabilidad legal del DCO es del firmante; el texto está en [`DCO`](../DCO). En squash o rebase hay que conservar el `Signed-off-by` en el commit resultante. La revisión independiente y el owner siguen siendo responsables de la integración. El ruleset activo `Proteger main` exige este check como requerido (ver «Configuración de GitHub»).

## `check-secrets.py`: escaneo básico de secretos

```bash
python3 scripts/check-secrets.py
python3 scripts/check-secrets.py --root <ruta-al-arbol>
```

**Qué revisa.** Si la raíz es la parte superior de un repositorio Git, escanea los ficheros que devuelve `git ls-files --cached --others --exclude-standard` (versionados más nuevos no ignorados, en orden determinista). Si no es un repositorio Git, recorre el árbol con `os.walk`. Excluye `.git`, `target`, `local`, `node_modules`, `build`, `.gradle`, `fixtures-private`, `dist`, `out`, `venv`, `.venv`, `__pycache__`, enlaces simbólicos, binarios (NUL en los primeros 8 KiB) y ficheros de más de 2 MiB. Los binarios y ficheros grandes omitidos se cuentan en el resumen.

**Reglas.** El escáner es determinista y ordena los hallazgos por ruta, línea, columna y regla. Detecta:

- `private-key`: cabeceras de clave privada PEM/OpenSSH/PGP y ficheros PuTTY (`-----BEGIN ... PRIVATE KEY-----`, `PuTTY-User-Key-File-N:`).
- Tokens con prefijo conocido: `github-token` (`ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`), `gitlab-token` (`glpat-`, `glrt-`, `gldt-`, `glptt-`), `aws-access-key-id`, `aws-secret-access-key`, `slack-token` (`xox?-`, `xapp-`), `slack-webhook`, `stripe-live-key`, `google-api-key`, `npm-token`, `pypi-token`, `openai-key` (`sk-`, `sk-proj-`, `sk-ant-`), `telegram-bot-token` y `jwt`.
- Contexto de credenciales: `bearer-token`, `basic-auth` y `url-credentials` (`esquema://usuario:clave@host`; se ignoran hosts reservados `.invalid`/`.test`/`.example` y usuarios/claves que parecen placeholders).
- `generic-secret-assignment`: asignaciones literales sospechosas a nombres como `password`, `passphrase`, `secret`, `token`, `api_key`, `access_key`, `private_key`, `client_secret`, `auth_token`, etc., con valor entre comillas (8+ caracteres) o sin comillas (12+ y con pinta de valor, no de identificador o prosa técnica). Se ignoran valores que parecen placeholders (`example`, `synthetic`, `changeme`, `your-...`, `<...>`, `xxxx`, `redacted`, …), código (`os.environ`, `getenv()`, `...`) y rutas.
- `sensitive-filename`: ficheros `.env` (salvo `.env.example`, `.env.sample`, `.env.template`, `.env.dist`), `id_rsa`/`id_ed25519`/…, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.jks`, `*.keystore`, `*.kdbx`, `*.ppk`, `.npmrc`, `.pypirc`, `.netrc`, `.git-credentials`, `.htpasswd`, `.envrc`, `credentials`/`secrets` (con extensiones de datos) y credenciales de servicio `*service-account*.json`. Los módulos de código como `secrets.rs` no se marcan por nombre.

**Salida y redacción.** Cada hallazgo tiene la forma `ruta:línea:columna: [regla] descripción (valor redactado)`; nunca se imprime el valor completo: solo un prefijo corto y la longitud, o una descripción sin valor. Los hallazgos van a `stderr`; el resumen limpio, a `stdout`. Códigos: `0` limpio, `1` hallazgos, `2` error de uso o de lectura. No modifica ficheros.

**Allowlist razonada.** Para ejemplos sintéticos o documentación revisada, añade `secret-scan: allow -- <motivo>` en la misma línea del hallazgo, o en un comentario de la línea inmediatamente anterior que empiece por `#`, `//`, `<!--` o `--`. El motivo es obligatorio: `secret-scan: allow` a secas no omite nada. La marca solo afecta al análisis de contenido (no a `sensitive-filename`) y no debe usarse para ocultar secretos reales. Los tests construyen sus tokens sintéticos en runtime y no necesitan allowlist.

**Límites.** Es un escáner de patrones básico, no un servicio de detección de secretos: no revisa el historial de Git ni ficheros binarios o mayores de 2 MiB, no detecta secretos sin prefijo o forma reconocible, puede tener falsos positivos en asignaciones genéricas y falsos negativos (por ejemplo, un secreto real que contenga una pista fuerte de placeholder como `example`, `synthetic`, `changeme` o `xxxx`). Los nombres de campo (`password`, `token`, …) y subcadenas como `user`, `pass`, `secret`, `token`, `test` o `demo` dentro del valor **no** ocultan un hallazgo (salvo marcadores sintéticos explícitos como `DEMO_*`); hay un test de regresión para una URL con usuario `admin` y contraseña `SecretPass`, y para una asignación cuyo valor es `SuperSecret123!`. No sustituye la revisión humana, la revisión independiente del PR ni un escaneo dedicado con entropía. Si un secreto real llega a publicarse, hay que eliminarlo y **rotar la credencial**; borrar el fichero no basta.

## Tests

```bash
python3 -m unittest discover -s scripts/tests -p 'test_*.py' -v
```

- [`tests/test_check_dco.py`](tests/test_check_dco.py): repositorios Git temporales y offline; cubre commits correctos, sin firma, firmas mal formadas, firmas solo en el cuerpo o mezcladas con prosa, varios trailers, merge commits excluidos y con `--include-merges`, rango vacío, base todo ceros, revisiones inválidas, repositorio actual y no modificación del repo.
- [`tests/test_check_secrets.py`](tests/test_check_secrets.py): tokens sintéticos construidos en runtime (el código de los tests no contiene tokens completos); cubre positivos de todas las reglas, redacción, placeholders y código que no deben marcarse, allowlist con y sin motivo, nombres sensibles, directorios excluidos, binarios, ficheros grandes, modo Git con ignorados y ficheros nuevos, determinismo, repositorio actual y los propios scripts/tests.

Los tests no usan red ni servicios reales. El job `secrets` ejecuta esta suite completa (con `fetch-depth: 0` para que la comprobación DCO del historial actual no se omita en un clon superficial).

## Integración continua

[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) se dispara en `push` a `main`, en `pull_request` (sin filtro de rama, para que lo dispare también un PR contra una rama de integración) y en `workflow_dispatch`. Permisos mínimos `contents: read`, concurrencia por workflow y ref, y checkout fijado por SHA (`actions/checkout`, `persist-credentials: false`); no se añaden acciones externas ni secretos.

| Job | Nombre del check | Pasos |
|---|---|---|
| `rust` | `Calidad y documentación` | `python3 scripts/check-docs.py` y `./scripts/check.sh` (sin cambios) |
| `dco` | `DCO` | checkout con `fetch-depth: 0`, resolución del rango y `python3 scripts/check-dco.py` |
| `secrets` | `Secret scanning` | tests de `scripts/tests` y `python3 scripts/check-secrets.py` |
| `sbom` | `SBOM` | tests de `tools/sbom`, `python3 tools/sbom/validate_sbom.py --check`, `python3 tools/sbom/generate_apk_sbom.py --check` y `python3 tools/sbom/validate_apk_sbom.py --check` |

**SBOM.** `validate_sbom.py --check` valida el esquema y los valores derivados del workspace y, además, exige que el artefacto sea byte a byte igual a la salida del generador (`tools/sbom/validate_sbom.py`, bloque de frescura). Por eso no se duplica `generate_sbom.py --check` en CI; en local ambos pasan y se comprobó que la frescura ya está cubierta. El SBOM del APK del spike (`docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json`, perfil propio `tivirust-apk-cdx-1.5-subset-v1`, aislado del SBOM raíz) se comprueba con `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check`; los tests de `tools/sbom` (36 del workspace + 34 del APK) cubren ambos generadores/validadores sin red.

### Configuración de GitHub: ruleset `Proteger main`

El ruleset activo **`Proteger main`** se configuró el 2026-12-25 (decisión [CONT-06](../docs/decisions/2026-12-25-continuacion-fase-0.md)). Se aplica a `refs/heads/main`, tiene `enforcement: active` y **no** define actores de bypass. Exige:

- **pull request** para entrar en `main`;
- los checks requeridos **`Calidad y documentación`**, **`DCO`**, **`SBOM`** y **`Secret scanning`**;
- `deletion`, `non_fast_forward` y `required_linear_history` (sin borrado ni force-push; merge por squash o rebase, sin merge commits).

La configuración tiene `required_approving_review_count: 0` porque el repositorio tiene un único maintainer con cuenta y GitHub no permite autoaprobar; **la revisión independiente sigue siendo requisito de proceso** (`AGENTS.md` y [`docs/agents/workflow.md`](../docs/agents/workflow.md)) y se elevará a aprobación obligatoria cuando exista un segundo revisor con permisos. El owner puede modificar el ruleset en cualquier momento. El ruleset no es un fichero del repositorio: se comprueba en la configuración de GitHub. **La primera validación real en un PR nuevo fue el PR #38** (runs `51851471372` y `51851718795`, 4/4 en verde; el merge estuvo BLOCKED con checks pendientes y pasó a CLEAN al completarse); las ejecuciones verificadas anteriores son las del PR #28 (runs `51840478446`, `51840712086` y `51842019486`, 4/4 en verde) y el push a `main` tras el merge (`29ddecc`, run `51845519963`, 4/4 en verde). Ver [`docs/compliance/governance-review.md`](../docs/compliance/governance-review.md), [`docs/compliance/README.md`](../docs/compliance/README.md) y [`docs/development.md`](../docs/development.md).

## Límites y seguridad

- Nada de lo que imprimen los scripts contiene secretos completos; los hallazgos se redactan.
- Los scripts no usan red, no instalan dependencias y no escriben en el repositorio (salvo que tú ejecutes `tools/sbom/generate_sbom.py` para regenerar el SBOM, que no forma parte de estos checks).
- El escaneo de secretos y el DCO son controles automáticos de apoyo; no sustituyen la revisión independiente, la revisión legal ni las decisiones del owner.
- **El gate es auto-referencial:** los jobs `dco`, `secrets`, `rust` y `sbom` ejecutan scripts, tests y tooling del propio checkout del PR; un PR podría modificarlos para obtener verde. Por eso, cualquier cambio en `scripts/check-*.py`, `scripts/tests/**`, `tools/sbom/**` o `.github/workflows/**` requiere revisión específica e independiente (además de la revisión normal del PR); una mejora futura sería ejecutar el gate desde una copia fijada en la rama por defecto.

## Referencias

- [`DCO`](../DCO), [`CONTRIBUTING.md`](../CONTRIBUTING.md), [`AGENTS.md`](../AGENTS.md)
- [`docs/development.md`](../docs/development.md), [`docs/agents/workflow.md`](../docs/agents/workflow.md) y [`docs/compliance/governance-review.md`](../docs/compliance/governance-review.md)
- [`docs/decisions/2026-12-25-continuacion-fase-0.md`](../docs/decisions/2026-12-25-continuacion-fase-0.md) (CONT-06: ruleset `Proteger main`)
- [`tools/sbom/validate_sbom.py`](../tools/sbom/validate_sbom.py) y [`docs/compliance/sbom/README.md`](../docs/compliance/sbom/README.md)
