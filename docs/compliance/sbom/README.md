# SBOM inicial reproducible del workspace

**Estado:** Fase 0 — fundaciones y PoC (gate **no cerrado**) · **Perfil propio:** `tivirust-cdx-1.5-subset-v1` · **Issue:** [#8](https://github.com/skttbv/TiviRust/issues/8) (revisión preliminar de ingeniería; no es dictamen legal; cerrada como entregada en la continuación) · **Reconciliación de integración:** 2026-12-25 · **Continuación de Fase 0:** 2026-12-25

Este directorio contiene el SBOM inicial del workspace Rust actual de TiviRust y el tooling para regenerarlo y comprobarlo:

- [`tivirust-sbom.cdx.json`](tivirust-sbom.cdx.json): artefacto versionado (JSON UTF-8 con salto de línea final).
- [`generate_sbom.py`](../../../tools/sbom/generate_sbom.py): generador determinista y modo `--check`.
- [`validate_sbom.py`](../../../tools/sbom/validate_sbom.py): validador estructural, de valores esperados y de frescura.
- [`sbom_lib.py`](../../../tools/sbom/sbom_lib.py), [`mini_toml.py`](../../../tools/sbom/mini_toml.py): modelo, serialización canónica y lectura estricta de `Cargo.toml`/`Cargo.lock`.
- [`test_sbom.py`](../../../tools/sbom/test_sbom.py): pruebas del tooling con la biblioteca estándar de Python.

> **Límite de confianza.** Es un **subconjunto documentado de CycloneDX 1.5 JSON con perfil propio**, **no** validado contra el esquema JSON oficial de CycloneDX ni con `cyclonedx-cli` u otra herramienta de referencia. No se declara conformidad plena con CycloneDX ni certificación de ningún tipo. Cubre **solo los dos componentes actuales del workspace raíz** (`tivirust-core` y `tivirust-m3u`); no es el SBOM de un APK de producto ni incluye Android, Media3, Gradle, NDK, FFmpeg, assets, herramientas de build ni dependencias externas del producto (no hay en el workspace raíz). No sustituye la revisión legal ni el registro de avisos de [`third-party-notices.md`](../third-party-notices.md). Véase [Limitaciones](#limitaciones-y-afirmaciones-que-no-se-hacen).
>
> **SBOM del APK del spike (perfil distinto; este SBOM raíz no cambia).** El spike de empaquetado AG-006 tiene su propio SBOM en [`APK-SBOM.md`](APK-SBOM.md) y [`tivirust-apk-spike-sbom.cdx.json`](tivirust-apk-spike-sbom.cdx.json), con perfil `tivirust-apk-cdx-1.5-subset-v1`, evidencia versionada en [`apk-artifacts.json`](apk-artifacts.json) y [`apk-spike-inventory.json`](apk-spike-inventory.json), y tooling separado (`tools/sbom/generate_apk_sbom.py`, `validate_apk_sbom.py`, `apk_sbom_lib.py`, `test_apk_sbom.py`). El **SBOM raíz no cambia**: `tivirust-sbom.cdx.json`, `generate_sbom.py`, `validate_sbom.py`, `sbom_lib.py`, `mini_toml.py` y `test_sbom.py` siguen describiendo solo el workspace Cargo; hash del artefacto raíz: `c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6`. Los SBOM de spikes son de **perfil aparte** y no se mezclan con este.
>
> **Spikes de la ola 2 (integración 2026-12-25).** El árbol integrado contiene prototipos y harnesses no de producto en `spikes/**` con dependencias de terceros propias (Compose/AndroidX, Media3 1.6.1, NSH 0.11.0, `rusqlite` 0.44.0, `jni` 0.21.1, UniFFI 0.33.0/JNA 5.17.0, Kotlin stdlib 2.1.20/2.0.21…). **No entran en este SBOM raíz ni lo modifican.** Solo el spike de empaquetado tiene SBOM propio (el del APK, perfil `tivirust-apk-cdx-1.5-subset-v1`); los demás no tienen SBOM y su inventario/obligaciones están en [`dependency-inventory.md` §4A](../dependency-inventory.md#4a-spikes-de-la-ola-2-no-producto) y [`third-party-notices.md` §1A](../third-party-notices.md#1a-spikes-de-la-ola-2-no-producto-componentes-de-terceros-y-obligaciones-2026-12-25). No hay app, APK ni release de producto; los APKs de spike no se versionan.
>
> **Continuación de Fase 0 (2026-12-25).** La [segunda instrucción del owner](../../decisions/2026-12-25-continuacion-fase-0.md) deja **ADR-0007 Aceptado (2026-12-25)** (UniFFI principal; JNI manual como escape acotado; `tivirust-ffi` en Fase 1, no implementado; UniFFI 0.33.0/JNA 5.17.0 **no son dependencias de producto**) y **`Proteger main` configurado** (pull request + checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; 0 aprobaciones obligatorias por maintainer único; sin bypass; la revisión independiente sigue siendo requisito de proceso), pero **el gate de Fase 0 no está cerrado**: TV real D01–D03 pendiente ([#29](https://github.com/skttbv/TiviRust/issues/29), AG-011), 18/20 a 1 h no demostrado y AG-010 abierto; [plan de Fase 1](../../plans/phase-1.md) y [runbook de TV real](../../plans/tv-real-validation.md). **Este SBOM raíz no cambia** (`c680c11a…0ae6`, 2.916 B, 2 componentes, 1 arista) y no hay SBOM de producto ni release; el ruleset configurado no implica revisión legal ni release.

## Formato y perfil

El documento es JSON con la forma general de CycloneDX 1.5 (`"bomFormat": "CycloneDX"`, `"specVersion": "1.5"`), restringido al perfil `tivirust-cdx-1.5-subset-v1`. Se incluyen solo estas claves y formas:

| Campo | Contenido en este perfil |
|---|---|
| `bomFormat` | `"CycloneDX"` |
| `specVersion` | `"1.5"` |
| `serialNumber` | `urn:uuid:...` de un UUIDv5 (RFC 4122) determinista. Se deriva con `uuid.uuid5(uuid.NAMESPACE_URL, seed)` donde `seed` concatena perfil, versión del generador, SHA-256 de `Cargo.lock`, SHA-256 del `Cargo.toml` raíz, nombre/versión/licencia/ruta/hash de cada manifiesto de crate y las aristas de dependencia. No es aleatorio ni depende del reloj; cambia si cambian las entradas. |
| `version` | `1` (entero fijo para este artefacto; no es la versión del producto). |
| `metadata.tools.components` | Un componente de herramienta: `type: "application"`, `name: "tivirust-sbom-generator"`, `version: "0.1.0"`, `description`. Usa la forma objeto de `tools` de CycloneDX 1.5, no el array heredado. |
| `metadata.component` | Componente raíz que representa el **workspace Cargo**, no una app: `type: "application"`, `bom-ref: "workspace:tivirust"`, `name: "tivirust-workspace"`, `version` común de los miembros (hoy `0.1.0`; se omite si los miembros no comparten versión), `description` y `licenses: [{"expression": "GPL-3.0-or-later"}]`. No lleva `purl` porque el workspace no es un paquete publicable. |
| `metadata.properties` | `tivirust:sbom:profile` = `tivirust-cdx-1.5-subset-v1`; `tivirust:sbom:input:cargo-lock:sha256` = SHA-256 de los bytes de `Cargo.lock`; `tivirust:sbom:input:cargo-toml:sha256` = SHA-256 de los bytes del `Cargo.toml` raíz. |
| `components` | Un objeto por crate miembro, ordenado por nombre. `type: "library"`, `bom-ref` estable igual al `purl`, `name`, `version`, `description` (si el manifiesto la define), `licenses: [{"expression": "GPL-3.0-or-later"}]` y `purl` con forma `pkg:cargo/<nombre>@<versión>` (hoy `pkg:cargo/tivirust-core@0.1.0` y `pkg:cargo/tivirust-m3u@0.1.0`). |
| `components[].properties` | Evidencia de fuente por crate: `tivirust:sbom:input:crate-cargo-toml:path` (ruta relativa POSIX, p. ej. `crates/tivirust-core/Cargo.toml`) y `tivirust:sbom:input:crate-cargo-toml:sha256` (SHA-256 de los bytes de ese manifiesto). |
| `dependencies` | Una entrada por componente, ordenada por `purl`: `{"ref": <purl>, "dependsOn": [<purls>...]}` con `dependsOn` en orden lexicográfico. Hoy: `tivirust-core` → `[]`; `tivirust-m3u` → `["pkg:cargo/tivirust-core@0.1.0"]`. |

**Evidencia de integridad:** los SHA-256 son hashes reales, calculados sobre los bytes de los ficheros de entrada del repositorio (`Cargo.lock`, `Cargo.toml` raíz y cada `Cargo.toml` de crate). No son hashes de binarios, APK ni artefactos de release, y no se ha inventado ninguno.

**Campos deliberadamente excluidos** (no aparecen en el JSON): `timestamp` y cualquier fecha/hora; `commit`, `gitHead`, rama, `revision` u otra metadata VCS; `lifecycles`, `authors`, `supplier`, `manufacture`, `externalReferences`, `hashes`, `evidence`, `vulnerabilities`, `services`, `compositions`, `annotations`, `signature` y `metadata.licenses`. La ausencia de `timestamp` es intencionada para que el artefacto siga siendo válido y reproducible después de hacer commit. Al no haberse validado con el esquema oficial, no se afirma que el subconjunto sea aceptado como documento CycloneDX completo por herramientas de terceros.

## Alcance

**Dentro del alcance**

- Los miembros actuales del workspace Cargo: `tivirust-core` `0.1.0` y `tivirust-m3u` `0.1.0`.
- Su licencia declarada en `Cargo.toml` (`GPL-3.0-or-later`, heredada de `[workspace.package]`), sus `purl` Cargo, su relación de dependencia (`tivirust-m3u` → `tivirust-core`) y la evidencia SHA-256 de `Cargo.lock` y los `Cargo.toml` implicados.
- El componente raíz que representa el workspace, para dar contexto de BOM.

**Fuera del alcance**

- El APK de producto y el futuro host Android: Kotlin/JDK, Gradle, Android SDK/NDK, Media3 y FFmpeg (condicional). Ninguno está incorporado ni fijado para producto; no aparecen en el JSON. Los spikes no de producto que ya usan algunos de esos componentes tienen proyectos y locks propios, y su inventario está en [`dependency-inventory.md` §4A](../dependency-inventory.md#4a-spikes-de-la-ola-2-no-producto); el APK del spike de packaging tiene su SBOM aparte.
- Assets aprobados o planificados (Phosphor Icons, Roboto, Noto Sans, Material Symbols) y cualquier asset o dato de usuario.
- Dependencias Rust externas: el `Cargo.lock` **raíz** solo contiene los dos paquetes del workspace. Si aparecieran en el workspace raíz, el generador **falla en cerrado** en lugar de omitirlas en silencio (véase [Cómo actualizar](#cuándo-y-cómo-actualizar-el-sbom)). Los `Cargo.lock` aislados de los spikes (`persistence`, `nsh/demo`, `ffi/*`, `packaging`) no son entradas de este SBOM.
- La toolchain de build, el sistema operativo, la CI, la cadena de firma y los binarios.
- Material de referencia TiviMate (`local/reference/tivimate/`), que no forma parte del producto, del inventario ni del SBOM.
- Vulnerabilidades/CVE, VEX, firmas, atestaciones o cumplimiento legal. Este SBOM no es una evaluación de seguridad ni un dictamen legal.

El componente raíz se marca como `application` porque es el sujeto del BOM en este subconjunto; **no** implica que exista una app Android o un APK de producto. Que existan prototipos de spike no cambia el alcance de este BOM. Para el inventario y la compatibilidad de licencias de componentes actuales, planificados y de los spikes, véase [`dependency-inventory.md`](../dependency-inventory.md); para avisos y obligaciones de terceros, [`third-party-notices.md`](../third-party-notices.md).

## Requisitos y método

- **Solo Python estándar.** Verificado con `python3 --version` → `Python 3.10.2`. No se instala nada, no se usa `pip`, no hay dependencias de terceros, no se usa red y no se invoca `cargo` ni `rustup`: el generador y el validador son Python puro y solo leen ficheros del repositorio.
- **Python 3.10 no trae `tomllib`** (llegó en 3.11). Por eso [`mini_toml.py`](../../../tools/sbom/mini_toml.py) implementa un parser **estricto de un subconjunto de TOML** suficiente para los `Cargo.toml` de Cargo (tablas, cabeceras `[[...]]`, claves con puntos, cadenas básicas/literales, arrays multilínea, tablas en línea, booleanos y enteros). Cualquier construcción fuera del subconjunto (cadenas multilínea, flotantes, fechas, sintaxis inválida, claves duplicadas…) produce error y detiene la generación; no hay extracción «best-effort» por expresiones regulares.
- [`parse_cargo_lock`](../../../tools/sbom/sbom_lib.py) parsea `Cargo.lock` (formatos 3 y 4) de forma estricta: paquetes, versiones, `source`/`checksum` y listas `dependencies`; falla ante formato inesperado.
- **Verificación cruzada antes de generar:** el workspace debe ser virtual, con miembros explícitos relativos (sin globs ni `exclude`); **todas** las entradas de `[workspace.dependencies]` —incluidas las que ningún miembro hereda— y las dependencias declaradas deben resolverse a miembros del workspace por `path` (no se admiten dependencias externas, `git`, `registry`, `[dev-dependencies]`, `[build-dependencies]` ni `[target.*]`); todos los miembros deben declarar la misma expresión de licencia; `Cargo.lock` debe contener exactamente los miembros con sus versiones y las mismas aristas que los manifiestos. Cualquier discrepancia o hueco falla con un mensaje explícito antes de escribir. También se rechazan entradas externas no usadas en `[workspace.dependencies]` (regresión cubierta por test).
- **Solo lectura sobre Cargo:** el generador lee bytes de `Cargo.toml`, los `Cargo.toml` de las crates y `Cargo.lock`; nunca los modifica ni actualiza el lockfile. Los hashes se calculan sobre esos bytes exactos.

## Comandos

Todos los comandos se ejecutan **desde la raíz del repositorio**:

```bash
# 1. Regenerar el artefacto (crea docs/compliance/sbom/ si hace falta; escritura determinista)
python3 tools/sbom/generate_sbom.py

# 2. Comprobar frescura byte a byte sin escribir; sale con código != 0 si falta o difiere
python3 tools/sbom/generate_sbom.py --check

# 3. Validar JSON, estructura del subconjunto, valores esperados y ausencia de campos variables
python3 tools/sbom/validate_sbom.py

# 4. Validación completa: lo anterior + comparación byte a byte con la salida del generador
python3 tools/sbom/validate_sbom.py --check

# 5. Tests del tooling (solo biblioteca estándar)
python3 -m unittest discover -s tools/sbom -p 'test_*.py'

# 6. Hash del artefacto (macOS / Linux)
shasum -a 256 docs/compliance/sbom/tivirust-sbom.cdx.json
sha256sum docs/compliance/sbom/tivirust-sbom.cdx.json
```

Opciones útiles para pruebas o para otro checkout: `generate_sbom.py` acepta `--root DIR` y `--output RUTA`; `validate_sbom.py` acepta `--root DIR` y `--artifact RUTA`. Por defecto la raíz se infiere de la ubicación del script y el artefacto es `docs/compliance/sbom/tivirust-sbom.cdx.json`. Los códigos de salida son `0` si todo pasa y `1` si faltan entradas, la validación falla o el artefacto no coincide.

- `generate_sbom.py --check` no modifica el artefacto: reconstruye la salida esperada en memoria y la compara byte a byte; si difiere muestra los SHA-256 esperado y encontrado y recuerda el comando de regeneración.
- `validate_sbom.py` sin `--check` valida contenido y valores esperados; con `--check` añade la igualdad byte a byte y falla ante diferencias solo de formato (orden de claves, espacios, saltos de línea, etc.).
- `sha256sum`/`shasum` son utilidades del sistema para verificar el hash mostrado; no forman parte del generador.

## Reproducibilidad: qué significa y qué no

**Significa** que, para los mismos bytes de entrada del workspace (`Cargo.toml`, `Cargo.toml` de cada crate, `Cargo.lock`) y la misma versión del generador/perfil, la salida es **idéntica byte a byte** y tiene el mismo SHA-256:

- no depende del reloj ni de la fecha (no hay `timestamp`), de la máquina, del directorio absoluto donde esté el checkout, de la rama/commit/HEAD de Git, del orden del sistema de ficheros ni de ejecuciones previas;
- el orden de claves y de arrays es fijo, la indentación es de 2 espacios, la codificación es UTF-8 y el fichero termina en un único `\n`;
- el `serialNumber` es un UUIDv5 derivado de las entradas, no aleatorio;
- dos ejecuciones consecutivas producen los mismos bytes; hacer commit de estos ficheros no cambia ninguna entrada, por lo que el artefacto y `--check` siguen siendo válidos después del commit;
- `generate_sbom.py --check` y `validate_sbom.py --check` fallan con código distinto de 0 si el artefacto versionado no coincide con la salida generada (por ejemplo, si alguien edita el JSON a mano o cambia `Cargo.toml`/`Cargo.lock` sin regenerar).

**No significa** que exista una atestación de build reproducible del APK de producto (no hay APK de producto; el del spike de packaging es un artefacto de laboratorio no versionado con su propio SBOM), ni que el SBOM esté firmado, ni que su hash sea el de un binario de release, ni que herramientas CycloneDX externas lo acepten. La reproducibilidad aquí es determinismo del artefacto a partir de los ficheros de entrada actuales.

## Validación realizada y evidencia

Entorno de verificación: `Python 3.10.2` (sin `tomllib`, sin `jsonschema`, sin `cyclonedx-cli`), en la raíz del worktree de la rama, sin instalar herramientas ni usar red, con `cargo` fuera del `PATH` (el generador no lo necesita).

Comprobaciones ejecutadas:

| Comprobación | Resultado |
|---|---|
| Dos generaciones consecutivas con `python3 tools/sbom/generate_sbom.py` | Bytes idénticos; mismo SHA-256 y tamaño en ambas. |
| `python3 -m json.tool docs/compliance/sbom/tivirust-sbom.cdx.json` | JSON válido. |
| `python3 tools/sbom/generate_sbom.py --check` | Código 0; artefacto al día. |
| `python3 tools/sbom/validate_sbom.py` y `validate_sbom.py --check` | Código 0; 2 componentes y 1 arista; `--check` confirma bytes idénticos. |
| `python3 -m unittest discover -s tools/sbom -p 'test_*.py'` | 36 tests OK. |
| `git status` / `git diff` sobre `Cargo.toml` y `Cargo.lock` | Sin cambios; hashes de evidencia en el JSON coinciden con los ficheros actuales. |

Qué cubre el validador (`validate_sbom.py`):

- JSON UTF-8 válido, sin claves duplicadas en objetos; rechazo de JSON inválido o bytes no UTF-8.
- Claves de primer nivel y de cada objeto restringidas al subconjunto: cualquier campo extra (incluidos `timestamp`, `commit`, `gitHead`, `revision`, fechas o claves VCS) hace fallar la validación; `bomFormat`, `specVersion` y `version` deben tener los valores esperados.
- `serialNumber` con formato `urn:uuid` de UUIDv5 en minúsculas, versión 5 y variante RFC 4122, y exactamente igual al derivado de las entradas actuales.
- `metadata.tools.components`: exactamente una herramienta con tipo, nombre, versión y descripción esperados. `metadata.component`: campos fijos, versión común, licencia y `bom-ref` esperados.
- Propiedades de `metadata` y de cada componente: nombres, orden y valores exactos; los SHA-256 se recalculan desde los ficheros reales y las rutas deben ser relativas POSIX (`crates/.../Cargo.toml`), sin rutas absolutas ni `..`.
- Componentes: exactamente el conjunto derivado de los miembros actuales del workspace, sin faltantes, sobrantes ni duplicados, en orden determinista; `type: library`, versión, `purl`, `bom-ref` igual al `purl`, `description` coherente y licencia `[{"expression": "GPL-3.0-or-later"}]` (se comprueba de forma independiente la expresión SPDX esperada del proyecto).
- Dependencias: entradas únicas con `ref` y `dependsOn`; toda referencia debe resolver a un componente declarado; sin autorreferencias ni duplicados; `dependsOn` ordenado; el grafo debe coincidir exactamente con el derivado de `Cargo.lock` y los manifiestos (hoy `tivirust-core` sin dependencias y `tivirust-m3u` → `tivirust-core`).
- Escaneo de todas las claves y cadenas en busca de rutas locales absolutas, URIs `file://`, fechas u horas con forma ISO; además, comparación semántica completa contra el SBOM derivado de las entradas actuales.
- Con `--check`: igualdad byte a byte con la salida canónica del generador.

Los 36 tests incluyen, además de la generación y la validación del artefacto real, pruebas sintéticas de: parser TOML mínimo (construcciones admitidas y rechazo de sintaxis no soportada), parser de `Cargo.lock`, grafo de workspace con paquetes externos/versiones/aristas inconsistentes, workspace sintético con herencia de `[workspace.package]`, dependencias por path/renombradas, rechazo de dependencias externas, `[dev-dependencies]`, `[target.*]`, globs, paquete raíz, licencia ausente o mezclada y lockfile ausente; entrada externa no usada en `[workspace.dependencies]`; y manipulación del artefacto (timestamp, commit, licencia, componente extra o ausente, purl, hash de evidencia, ruta absoluta, serial, aristas, claves JSON duplicadas, JSON inválido, UTF-8 inválido, reformateo que solo `--check` detecta).

### Evidencia de la instantánea actual

Instantánea del artefacto versionado en este cambio (actualizar si se regenera por un cambio de entradas; la comprobación automática es `--check`):

```text
python3 tools/sbom/generate_sbom.py
Wrote docs/compliance/sbom/tivirust-sbom.cdx.json (sha256 c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6; 2916 bytes; 2 components; 1 dependency edge(s)).

python3 tools/sbom/generate_sbom.py   # segunda ejecución consecutiva
Wrote docs/compliance/sbom/tivirust-sbom.cdx.json (sha256 c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6; 2916 bytes; 2 components; 1 dependency edge(s)).

python3 tools/sbom/generate_sbom.py --check
OK: SBOM is up to date (docs/compliance/sbom/tivirust-sbom.cdx.json; sha256 c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6; 2916 bytes; 2 components; 1 dependency edge(s)).

python3 tools/sbom/validate_sbom.py --check
OK: SBOM validation passed (byte-identical to generated output) (docs/compliance/sbom/tivirust-sbom.cdx.json; sha256 c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6; 2916 bytes; 2 components; 1 dependency edge(s)).

python3 -m unittest discover -s tools/sbom -p 'test_*.py'
Ran 36 tests in 0.153s
OK
```

- `sha256` del artefacto: `c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6`; 2.916 bytes.
- `serialNumber` de esta instantánea: `urn:uuid:a7d3387e-0227-545c-9154-e1a17c995b65`.
- SHA-256 de evidencia: `Cargo.lock` `59f0520fe38df54d7e187879a5816379a56a96656c10a047f504f506d1d2e539`; `Cargo.toml` raíz `c7a1bcbc14ea9902a45f194894de053014227800f72968896efb0ffb9e2d8a1d`; `crates/tivirust-core/Cargo.toml` `73ed3a7e1ef3589122170ed7f7d51f3ebc83081a83ae03ee343ef1198b6a787a`; `crates/tivirust-m3u/Cargo.toml` `6eb56c8b0db96020c56cbf97fbf6d5515f8eb651f73cf3f1f7f41578c4027b8a`.

No se ha ejecutado en la validación de este SBOM: validación con el esquema JSON oficial de CycloneDX, `cyclonedx-cli` ni otra herramienta de referencia; build Android/APK de producto; revisión legal profesional ni revisión independiente del PR. La ejecución del job `sbom` en CI de GitHub y el SBOM aparte del APK del spike constan en la sección [Validación e integración](#validación-e-integración-ola-2-2026-12-25) y en [`../README.md`](../README.md) §10.

## Limitaciones y afirmaciones que no se hacen

- **Sin validación con el estándar oficial.** No se ha contrastado el JSON contra `bom-1.5.schema.json` ni con `cyclonedx-cli`/herramientas equivalentes porque no se instalaron herramientas. El perfil es un subconjunto documentado propio; no se proclama conformidad plena con CycloneDX 1.5 ni «certificación» CycloneDX. La validación realizada es la estructural y semántica descrita arriba, implementada en este repositorio.
- **Alcance de workspace, no de APK.** No hay app Android, APK, host Kotlin, Gradle ni dependencias externas en el **workspace raíz** todavía. El SBOM no incluye Media3, Gradle, NDK, FFmpeg, assets, herramientas de build ni toolchain. Los spikes de la ola 2 sí tienen proyectos Android/Gradle y dependencias externas aisladas, y el APK del spike de packaging tiene SBOM propio; **nada de eso entra en este BOM**. Tampoco incluye componentes planificados «por si acaso»: el artefacto describe solo lo que existe en el workspace raíz.
- **No es un SBOM de release ni una evaluación de seguridad.** No hay análisis de vulnerabilidades/CVE/VEX, firmas, atestaciones, hashes de binarios ni SLSA; no es asesoría legal ni sustituye la revisión de licencias/avisos de [`dependency-inventory.md`](../dependency-inventory.md) y [`third-party-notices.md`](../third-party-notices.md).
- **Perfil deliberadamente restrictivo y fail-closed.** El generador solo entiende un workspace virtual con miembros explícitos y dependencias de workspace por path entre miembros, una única expresión de licencia compartida y un subconjunto de TOML. Rechaza (con error, sin generar un SBOM incompleto) paquetes externos en `Cargo.lock`, dependencias externas o `git`/`registry` (incluidas entradas externas no usadas de `[workspace.dependencies]`), tablas `[dev-dependencies]`, `[build-dependencies]`, `[target.*]`, `[patch]`/`[replace]`, `[workspace.exclude]`, globs en `members`, paquete raíz, `license-file` sin expresión de licencia, licencias mezcladas, cadenas multilínea/flotantes y cualquier discrepancia entre manifiestos y `Cargo.lock`. Ampliar el perfil exige cambiar el generador y revisar el diff; no basta con editar el JSON.
- **Evidencia limitada a ficheros de entrada.** Los hashes son de `Cargo.lock` y `Cargo.toml`; no hay hashes de fuentes `.rs`, binarios ni del árbol completo. No se inspeccionan `build.rs`, fuentes `.rs` ni artefactos de build: el perfil asume que no hay scripts de build (hoy no existe ninguno) y una revisión humana debe comprobar cualquier `build.rs` o código generado que se añada. Los campos de evidencia usan `properties` propias (`tivirust:sbom:...`), no el campo `hashes`/`evidence` de CycloneDX.
- **Sin historial de revisiones del BOM.** `version` es siempre `1`; el `serialNumber` deriva del contenido, no identifica una release del producto. No hay `timestamp` por diseño; la frescura se comprueba con `--check`, no por fecha.
- **Integrado en CI (ola 2), con cobertura ampliada en la integración y exigido por el ruleset desde el 2026-12-25.** El job `sbom` (`SBOM`) de [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml) ejecuta `python3 tools/sbom/validate_sbom.py --check` (que incluye la frescura byte a byte; decisión `SBOM-D1`/`GOV-06`). En la integración de la ola 2 el Lead amplió ese job para ejecutar también los tests de `tools/sbom` (`python3 -m unittest discover -s tools/sbom -p 'test_*.py' -v`, 70 tests), `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check` (SBOM del APK del spike), y actualizó `scripts/README.md`, `docs/development.md`, `docs/agents/workflow.md` y `scripts/tests/test_ci_workflow.py`. **Esa cobertura ampliada se ejecutó en verde en el PR #28 (run `51840478446`, commit `d7b8373`)**; no se atribuye a S5/S8. La ejecución anterior del workflow en PR #24 (run `51762577936`) pasó el job tal como existía entonces (solo `validate_sbom.py --check`). `scripts/check.sh` no se modificó. **Continuación (2026-12-25, CONT-06):** el ruleset `Proteger main` está **configurado** y exige PR + los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning`; 0 aprobaciones obligatorias por maintainer único (la revisión independiente sigue siendo requisito de proceso); sin bypass; el owner puede modificarlo.
- **El componente raíz no es un artefacto distribuible.** `tivirust-workspace` con `type: application` es solo el sujeto del BOM; no afirma que exista una app ni un APK.

## Cuándo y cómo actualizar el SBOM

**Disparadores:** cualquier cambio en `Cargo.toml` raíz, en un `Cargo.toml` de crate miembro o en `Cargo.lock` que afecte a miembros, versiones, licencias, descripciones, rutas de manifiesto o aristas; cambios en el generador/perfil; y, más adelante, la incorporación de componentes Android/Media3/Gradle/NDK/FFmpeg/assets.

**Procedimiento general (cambios dentro del workspace actual):**

1. Revisar el cambio de manifiesto/lockfile como siempre (licencia, procedencia, necesidad de la dependencia, ADR/owner si aplica).
2. Regenerar con `python3 tools/sbom/generate_sbom.py`. No editar nunca `tivirust-sbom.cdx.json` a mano.
3. Revisar `git diff docs/compliance/sbom/tivirust-sbom.cdx.json`: deben aparecer solo los componentes, hashes, serial y aristas esperados. Un componente o arista inesperada es un fallo de revisión.
4. Ejecutar `python3 tools/sbom/validate_sbom.py --check`, los tests del tooling y `python3 scripts/check-docs.py`. Actualizar la instantánea de hash de este README si se regenera (o retirar la instantánea caducada).
5. Incluir el artefacto y este README en el mismo PR/commit que el cambio de `Cargo.toml`/`Cargo.lock`; no dejar el SBOM desactualizado respecto a las entradas.

**Añadir una crate al workspace:** añadirla a `[workspace].members` y a `Cargo.lock` (con el flujo normal de Cargo), declarar `version.workspace = true` y `license.workspace = true` (GPL-3.0-or-later) o los valores equivalentes, y usar dependencias de workspace por path hacia miembros. Al regenerar, el nuevo componente y sus aristas aparecen automáticamente; revisar el diff. El componente raíz toma la versión común si todos los miembros comparten una; si no, se omite su `version`. Si un miembro no declara licencia o las licencias no coinciden, el generador falla en cerrado: no se debe forzar una licencia mixta sin decisión del owner/ADR.

**Si aparecen dependencias externas (por ejemplo crates de crates.io o futuras dependencias del host):** el generador fallará con un mensaje explícito al detectar paquetes no miembros en `Cargo.lock` o dependencias externas en los manifiestos. No se debe esquivar borrando paquetes del lockfile, relajando el validador o editando el JSON a mano. Hay que ampliar el generador/perfil para incluir esos componentes con su licencia SPDX verificada, `purl`, evidencia y avisos, y actualizar [`dependency-inventory.md`](../dependency-inventory.md) y [`third-party-notices.md`](../third-party-notices.md) en el mismo PR. Lo mismo aplica a `[dev-dependencies]`, `[build-dependencies]` o `[target.*]` si se incorporan: hoy el perfil los rechaza de forma explícita.

**Cambios de licencia:** cualquier cambio de licencia del proyecto o de una crate requiere aprobación del owner y, si procede, ADR según [`AGENTS.md`](../../../AGENTS.md) y [`0003-license.md`](../../adr/0003-license.md). El generador refleja lo que declaran los manifiestos, pero el validador exige la expresión `GPL-3.0-or-later` esperada; cambiar la licencia sin actualizar política, perfil y validador hará fallar la validación.

**Coordinación con AG-006 / issue [#4](https://github.com/skttbv/TiviRust/issues/4) (empaquetado, firma y SBOM del APK):** el comentario de coordinación de la issue #8 indica coordinar el SBOM y los avisos de licencias del empaquetado con AG-006. Este artefacto es el SBOM del workspace actual y no cierra ni duplica AG-006. Cuando exista el host Android y el APK, AG-006 deberá producir el SBOM de release correspondiente (incluyendo los componentes Kotlin/Java/Android/Media3/Gradle/NDK/FFmpeg/assets que realmente entren en el paquete, sus licencias, hashes y avisos) reutilizando o extendiendo este generador reproducible y su modo `--check`; este README y el artefacto del workspace seguirán siendo la base Rust y deberán regenerarse en el mismo commit/etiqueta. Hasta entonces, no se afirma que este SBOM cubra el APK.

**Integración en CI (ola 2):** el job `sbom` (`SBOM`) del workflow ejecuta `python3 tools/sbom/validate_sbom.py --check` (que ya incluye la comparación byte a byte); en la integración se amplió para ejecutar además los tests de `tools/sbom` (70), `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check`. La cobertura ampliada se ejecutó en verde en el PR #28 (run `51840478446`, commit `d7b8373`); la comprobación local equivalente del SBOM raíz es `python3 tools/sbom/generate_sbom.py --check`. `scripts/check.sh` no se modificó.

### Validación e integración (ola 2, 2026-12-25)

- **Reconciliación (2026-12-25):** `python3 tools/sbom/validate_sbom.py --check` → OK (artefacto raíz sin cambios: `c680c11a…0ae6`, 2.916 B, 2 componentes, 1 arista); `Cargo.lock` raíz con 2 `[[package]]` y 0 `source =`/`checksum =`; `git diff -- Cargo.toml Cargo.lock` vacío. El SBOM del APK del spike (`validate_apk_sbom.py --check`) es un perfil aparte y no modifica este.
- **Verificación local de la reconciliación:** `python3 scripts/check-docs.py` → `OK: 71 ficheros Markdown, 1641 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.` (exit 0); `python3 -m unittest discover -s tools/sbom -p 'test_*.py'` → `Ran 70 tests ... OK`; `python3 -m unittest discover -s scripts/tests -p 'test_*.py'` → `Ran 43 tests ... OK`; `python3 tools/sbom/generate_apk_sbom.py --check` y `validate_apk_sbom.py --check` → OK (`45e964fa…22c4`, 28.805 B, 12 componentes, 13 herramientas build-only, 14 aristas); `git diff --check` → OK. La ejecución del workflow en GitHub (PR #28: runs `51840478446` sobre `d7b8373` y `51840712086` sobre `76df1c8`, 4/4 jobs en verde) consta en la sección anterior.
- **CI (cobertura ampliada en la integración):** el job `sbom` (`SBOM`) ejecuta los tests de `tools/sbom` (70), `validate_sbom.py --check`, `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check`. Esta ampliación la añadió el Lead en la integración (con cambios en `scripts/README.md`, `docs/development.md`, `docs/agents/workflow.md` y `scripts/tests/test_ci_workflow.py`) y se ejecutó en verde en el PR #28 (run `51840478446`, commit `d7b8373`); no se atribuye a S5/S8. La ejecución anterior (PR #24, run `51762577936`) pasó el job tal como existía entonces (solo `validate_sbom.py --check`). El ruleset/branch protection **no** está configurado ni afirmado. `scripts/check.sh` no ejecuta el SBOM.
- **CI (cobertura ampliada en la integración) y ruleset:** el job `sbom` (`SBOM`) ejecuta los tests de `tools/sbom` (70), `validate_sbom.py --check`, `generate_apk_sbom.py --check` y `validate_apk_sbom.py --check`. Esta ampliación la añadió el Lead en la integración (con cambios en `scripts/README.md`, `docs/development.md`, `docs/agents/workflow.md` y `scripts/tests/test_ci_workflow.py`) y se ejecutó en verde en el PR #28 (run `51840478446`, commit `d7b8373`); no se atribuye a S5/S8. La ejecución anterior (PR #24, run `51762577936`) pasó el job tal como existía entonces (solo `validate_sbom.py --check`). **Continuación (2026-12-25):** el ruleset `Proteger main` quedó **configurado** y exige PR + los checks `Calidad y documentación`, `DCO`, `SBOM` y `Secret scanning` (0 aprobaciones obligatorias por maintainer único; la revisión independiente sigue siendo requisito de proceso; sin bypass; el owner puede modificarlo). `scripts/check.sh` no ejecuta el SBOM.
- **Spikes:** `dependency-inventory.md` §4A y `third-party-notices.md` §1A registran las dependencias de los spikes; el único SBOM de spike es el del APK de packaging ([`APK-SBOM.md`](APK-SBOM.md), perfil `tivirust-apk-cdx-1.5-subset-v1`). Este BOM raíz no se amplió a los spikes.
- **Continuación de Fase 0 (2026-12-25, ejecutado en local):** `python3 scripts/check-docs.py` → `OK: 74 ficheros Markdown, 1919 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.`; `python3 tools/sbom/validate_sbom.py --check` → OK (`c680c11a…0ae6`, 2.916 B, 2 componentes, 1 arista; byte-idéntico generado); `python3 tools/sbom/generate_apk_sbom.py --check` y `validate_apk_sbom.py --check` → OK (`45e964fa…22c4`, 28.805 B, 12 componentes, 13 herramientas, 14 aristas; perfil aparte); `git diff --check` → OK; `Cargo.lock` raíz con 2 `[[package]]` y 0 `source =`/`checksum =`. ADR-0007 aceptado y ruleset configurado se reflejan en la documentación según la decisión del owner (`CONT-01`/`CONT-06`); **no se ha refrescado la API de GitHub ni ejecutado el workflow en esta rama**. Sigue sin haber release ni revisión legal; el gate de Fase 0 sigue abierto (#29/AG-011).

## Documentos y archivos relacionados

- Índice de la revisión de cumplimiento: [`../README.md`](../README.md)
- Inventario de dependencias y licencias: [`../dependency-inventory.md`](../dependency-inventory.md)
- Revisión de gobernanza y clean-room: [`../governance-review.md`](../governance-review.md)
- Registro de riesgos de privacidad: [`../privacy-risk-register.md`](../privacy-risk-register.md)
- Registro de assets: [`../asset-register.md`](../asset-register.md) (ningún asset entra todavía en este SBOM)
- Avisos de terceros y obligaciones de assets: [`../third-party-notices.md`](../third-party-notices.md)
- Licencia del proyecto y decisión: [`0003-license.md`](../../adr/0003-license.md), [`../../../LICENSE`](../../../LICENSE)
- Clean-room y procedencia: [`../../clean-room.md`](../../clean-room.md)
- Hoja de ruta (criterio «Licencias y procedencia revisadas; SBOM inicial disponible»): [`../../roadmap.md`](../../roadmap.md)
- Guía de desarrollo: [`../../development.md`](../../development.md)
- Entradas del SBOM: [`../../../Cargo.toml`](../../../Cargo.toml), [`../../../Cargo.lock`](../../../Cargo.lock)
- Herramientas: [`generate_sbom.py`](../../../tools/sbom/generate_sbom.py), [`validate_sbom.py`](../../../tools/sbom/validate_sbom.py), [`sbom_lib.py`](../../../tools/sbom/sbom_lib.py), [`mini_toml.py`](../../../tools/sbom/mini_toml.py), [`test_sbom.py`](../../../tools/sbom/test_sbom.py)
- Artefacto: [`tivirust-sbom.cdx.json`](tivirust-sbom.cdx.json)
- SBOM del APK del spike (perfil propio, separado): [`APK-SBOM.md`](APK-SBOM.md), [`tivirust-apk-spike-sbom.cdx.json`](tivirust-apk-spike-sbom.cdx.json), [`apk-artifacts.json`](apk-artifacts.json), [`apk-spike-inventory.json`](apk-spike-inventory.json)
- Inventario de los spikes de la ola 2: [`dependency-inventory.md` §4A](../dependency-inventory.md#4a-spikes-de-la-ola-2-no-producto)
- Decisiones del owner (ola 2): [`../../decisions/2026-12-25-wave-2.md`](../../decisions/2026-12-25-wave-2.md) (`SBOM-D1`/`GOV-06`)
- Decisiones del owner (continuación de Fase 0): [`../../decisions/2026-12-25-continuacion-fase-0.md`](../../decisions/2026-12-25-continuacion-fase-0.md) (`CONT-01` ADR-0007 aceptado; `CONT-06` ruleset configurado; gate abierto) · [plan de Fase 1](../../plans/phase-1.md) · [runbook de TV real](../../plans/tv-real-validation.md) · [AG-011 / #29](https://github.com/skttbv/TiviRust/issues/29)
- ADR-0007: [`../../adr/0007-ffi-boundary.md`](../../adr/0007-ffi-boundary.md) (Aceptado el 2026-12-25; no implementado en producto)
