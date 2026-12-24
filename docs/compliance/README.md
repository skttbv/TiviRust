# Cumplimiento, licencias y cadena de suministro — revisión inicial (Fase 0)

**Estado:** revisión preliminar de ingeniería · **Fecha:** 2026-12-24 · **Issue:** [#8](https://github.com/skttbv/TiviRust/issues/8) (Sesión 4)
**Base:** `1c04776` (punta de `docs/tivimate-reference-path`; rama `docs/issue-008-licensing-sbom`, que parte de esa rama) · **Fase:** 0 — Fundaciones y PoC

> **Aviso importante.** Esta es una **revisión preliminar de ingeniería**, documentada y acotada al estado de Fase 0. **No es un dictamen legal ni una afirmación de cumplimiento legal absoluto** y no sustituye a la revisión de un profesional legal ni a la revisión independiente del PR. No cambia licencias, alcance, marca, gobernanza, política de privacidad ni ADRs: las decisiones que exceden este alcance se escalan al owner en la sección 6.

## 1. Propósito

Dejar una foto verificable y reproducible del estado de licencias, procedencia y cadena de suministro de TiviRust al final de la Fase 0, para que el proyecto pueda abrir contribuciones y llegar a una primera release sin sorpresas evitables. En concreto:

- inventariar qué dependencias y componentes existen **hoy** y cuáles están comprometidos en la documentación para el host Android, con su licencia, fuente y compatibilidad con GPL-3.0-or-later;
- generar un SBOM inicial reproducible de los componentes actuales del workspace y documentar cómo regenerarlo;
- revisar clean-room, DCO, plantillas, checklist de contribución, avisos de terceros y política de assets, y corregir solo los huecos concretos permitidos en esta sesión;
- registrar a alto nivel los riesgos de privacidad de credenciales, backups y logs, con controles y responsables propuestos;
- dejar explícitos los límites de la revisión y las decisiones que necesita el owner.

## 2. Alcance y fuera de alcance

**Dentro del alcance**

- **Dependencias actuales:** workspace Rust (`tivirust-core`, `tivirust-m3u`), `Cargo.toml`/`Cargo.lock`, metadatos de licencia y relación entre crates.
- **Componentes planificados o condicionales solo si están comprometidos en `docs/`:** Media3, Kotlin/JDK 21, Gradle, Android SDK/NDK y FFmpeg condicional. También las herramientas de desarrollo/CI relevantes para la cadena de suministro.
- **Assets aprobados** en ADR-0004 pero aún no incorporados (Phosphor Icons, Roboto, Noto Sans, Material Symbols como alternativa).
- **Gobernanza:** clean-room de expresión y procedencia, DCO, plantillas de issue/PR, plantillas de tarea y handoff, checklist de contribución, avisos de terceros y política de assets.
- **Privacidad a alto nivel:** riesgos y controles para credenciales, backups y logs (sin modelo de amenaza ni diseño criptográfico).
- **SBOM inicial reproducible** de los componentes actuales del workspace.

**Fuera del alcance (no decidido ni afirmado aquí)**

- Elegir el motor de persistencia, el cifrado, el formato de backup o el mecanismo de Keystore: es **AG-007** ([#18](https://github.com/skttbv/TiviRust/issues/18)); aquí solo hay riesgos y controles a alto nivel. No se elige ningún candidato (`rusqlite`, `sqlx`, SQLCipher, `reqwest`, `rustls`, UniFFI/JNI, etc.).
- Elegir iconos/fuentes definitivos o tokens visuales (**AG-008**, [#10](https://github.com/skttbv/TiviRust/issues/10)); los assets aprobados se listan tal como están en ADR-0004, sin incorporarlos.
- Elegir fixtures o la matriz de dispositivos (**AG-009**, [#19](https://github.com/skttbv/TiviRust/issues/19)).
- El empaquetado del APK, la firma, los checksums y el SBOM del APK: **AG-006** ([#4](https://github.com/skttbv/TiviRust/issues/4)). Este SBOM cubre solo el workspace actual.
- Asesoría legal, opinión de licencias, análisis de patentes, *trademark clearance*, revisión de *trade dress* o auditoría de vulnerabilidades/CVE. No se ha ejecutado ninguna de esas revisiones.
- Cambiar reglas, licencias, marca, alcance, gobernanza, política de privacidad, ADRs aceptadas ni `AGENTS.md`.
- Auditar material de referencia TiviMate (`local/reference/tivimate/`): no forma parte del producto, no se versiona ni se distribuye, y no entra en el inventario ni en el SBOM.

## 3. Método, roles y evidencia

**Fecha de la revisión:** 2026-12-24. **Commit base:** `1c04776` (`docs/tivimate-reference-path`), del que parte la rama `docs/issue-008-licensing-sbom`. El trabajo se hizo en el worktree aislado de la issue; no se tocó el checkout principal ni otras ramas/worktrees.

**Método**

1. Lectura de `AGENTS.md`, estado, workflow, roles, backlog, roadmap, arquitectura, clean-room, guía de referencia, ADR-0001/0003/0004/0005, `CONTRIBUTING.md`, DCO, plantillas, `Cargo.toml`/`Cargo.lock` y configuración de CI.
2. Inventario de dependencias con evidencia directa del workspace y de las fuentes oficiales de cada licencia; evaluación de compatibilidad con GPL-3.0-or-later y marca de lo que requiere revisión legal.
3. Auditoría documental de gobernanza, clean-room, DCO, plantillas, avisos y assets; propuesta de parches concretos.
4. Registro de riesgos de privacidad a alto nivel para credenciales, backups y logs, con controles y responsables propuestos.
5. Generación y validación del SBOM inicial a partir de `Cargo.toml`/`Cargo.lock`, sin dependencias nuevas y sin modificar `Cargo.lock`.
6. Revisión adversarial interna con contexto fresco (`adversarial-review`) del conjunto integrado (sobreafirmaciones legales, fuentes, huecos, enlaces, SBOM y clean-room). Resultado: **sin bloqueantes**; señaló 1 hallazgo mayor de proceso, 3 menores y 4 nits, que el Lead corrigió en esta rama antes del PR (estado de la revisión, gate de assets, estados obsoletos, credenciales en tránsito, citas literales y borde fail-closed de `[workspace.dependencies]`). Esta revisión interna **no sustituye** la revisión independiente del PR.

**Roles (subagentes nativos de DSH, mismo modelo/proveedor; sin commits ni push)**

| Rol | Write scope | Entrega |
|---|---|---|
| Lead (esta sesión) | `docs/compliance/README.md`, `docs/compliance/privacy-risk-register.md`; correcciones permitidas en README/CONTRIBUTING/plantillas; `local/issue-008/**` | Coordinación, integración, verificación y PR |
| `license-inventory` | `docs/compliance/dependency-inventory.md` | Inventario y fuentes oficiales |
| `sbom-builder` | `tools/sbom/**`, `docs/compliance/sbom/**` | Generador, artefacto, validación y regeneración |
| `governance-auditor` | `docs/compliance/governance-review.md`, `docs/compliance/third-party-notices.md` | Auditoría y parches propuestos |
| Revisión adversarial (contexto fresco) | sin escritura; informe al Lead | Contraste crítico antes de cerrar |

**Evidencia y garantías**

- Fuentes primarias del repo: `Cargo.toml`, `Cargo.lock`, manifiestos de las crates y documentación enlazada. Las fuentes oficiales de licencias están citadas en [`dependency-inventory.md`](dependency-inventory.md); cuando una fuente no se pudo verificar, se marca como no verificada.
- No se leyeron informes internos ni análisis de costes; no se usó ningún dato, lista, URL, credencial, token ni captura real. El trabajo no usa red en tests ni en el generador de SBOM.
- No se añadieron dependencias ni se instalaron herramientas. El generador y el validador usan solo la biblioteca estándar de Python disponible (3.10) y lectura de ficheros del repo.
- `Cargo.lock` no se modificó; el diff se revisó para confirmar que no hay cambios fuera del write scope.

## 4. Resumen ejecutivo

- **Hoy no hay deuda de licencias de terceros en el árbol Cargo.** `Cargo.lock` contiene solo los dos paquetes del workspace (`tivirust-core` 0.1.0 y `tivirust-m3u` 0.1.0), ambos GPL-3.0-or-later y `publish = false`, con una única relación interna (`tivirust-m3u` → `tivirust-core`). No hay dependencias Rust externas ni assets de terceros incorporados; por tanto, hoy no hay avisos de terceros que distribuir en un APK (que aún no existe).
- **El stack planificado es compatible en principio, con obligaciones y dos focos de revisión legal.** Media3, Kotlin y Gradle son Apache-2.0; el JDK 21 de OpenJDK es GPL-2.0 con Classpath Exception; el NDK es Apache-2.0 (verificar versión/términos al fijarlo); la toolchain Rust es MIT/Apache-2.0. Compatibles con GPL-3.0-or-later si se conservan licencias/avisos y atribuciones. Los **términos del Android SDK** (no es una licencia open source) y **FFmpeg condicional** (LGPL-2.1-or-later o GPL-2.0-or-later según build; patentes; nunca `--enable-nonfree`) requieren revisión legal antes de adoptarse. GPL-2.0-only sigue siendo incompatible. Las versiones Android/Gradle/NDK aún no están fijadas.
- **Los assets abiertos aprobados** (Phosphor Icons MIT, Roboto OFL-1.1, Noto Sans OFL-1.1 y Material Symbols Apache-2.0 como alternativa) son compatibles en principio con sus avisos; **no están incorporados** todavía. Se crea un registro semilla de avisos y se añaden campos de licencia/procedencia/assets/SBOM a las plantillas permitidas.
- **La base de gobernanza es sólida; faltaban piezas de proceso.** Clean-room de expresión, referencia TiviMate, DCO, revisión independiente y plantillas están bien alineados. Los huecos concretos: (a) no hay comprobación automática de `Signed-off-by` en CI; (b) las plantillas no pedían de forma explícita licencia/procedencia de dependencias y assets, ni SBOM/avisos; (c) no existía registro de avisos de terceros ni de assets; (d) README no enlazaba la revisión de cumplimiento. Se corrigen los ficheros permitidos en este PR; los parches en workflow/scripts congelados quedan propuestos en [`governance-review.md`](governance-review.md) y en el handoff.
- **SBOM inicial reproducido y limitado.** Hay generador Python estándar y artefacto en [`sbom/`](sbom/README.md) con los dos componentes actuales, sus licencias SPDX, purls y relación de dependencia. Dos ejecuciones consecutivas son idénticas byte a byte y `--check` valida frescura. **No se ha validado contra el esquema oficial de CycloneDX** (no se instalaron herramientas) y no se proclama conformidad plena; cubre solo el workspace actual, no el APK ni los componentes planificados.
- **Privacidad: riesgos identificados, controles propuestos, nada verificado en runtime.** No hay app ni runtime todavía. El registro enumera 18 riesgos (credenciales en logs/errores y en tránsito, backups automáticos y exportaciones, logs persistentes, SDKs de crash/telemetría, secretos de build). La base (sin telemetría, sin datos reales, URLs tratadas como secretas, `.gitignore`) es buena; los controles concretos dependen de AG-007 y de decisiones del owner (D1–D5 de la sección 6 y de [`privacy-risk-register.md`](privacy-risk-register.md)).
- **Límite explícito:** esta revisión es documental y de ingeniería; no es dictamen legal, no ha habido revisión legal profesional, no sustituye la revisión independiente del PR y no afirma cumplimiento legal absoluto.

## 5. Hallazgos

La tabla resume el estado; el detalle y las fuentes están en los documentos enlazados. «Corregido en este PR» significa que el cambio está en esta rama, no necesariamente ya en `main`.

| ID | Hallazgo | Valoración | Tratamiento |
|---|---|---|---|
| H-01 | Solo hay dos crates propias en `Cargo.lock`, sin dependencias externas ni assets de terceros incorporados. | Base limpia; riesgo bajo | Verificado en [`dependency-inventory.md`](dependency-inventory.md) y [`sbom/tivirust-sbom.cdx.json`](sbom/tivirust-sbom.cdx.json) |
| H-02 | El stack planificado (Media3, Kotlin, Gradle, JDK 21/OpenJDK, NDK, toolchain Rust) es compatible en principio con GPL-3.0-or-later, con obligaciones de aviso/atribución; versiones sin fijar. | Compatible con condiciones | Inventario; revisar al fijar versiones; [`third-party-notices.md`](third-party-notices.md) |
| H-03 | Android SDK Terms no son una licencia open source; FFmpeg condicional puede ser LGPL-2.1-or-later o GPL-2.0-or-later, con patentes y obligaciones de build/distribución; `--enable-nonfree` queda prohibido. GPL-2.0-only es incompatible. | Requiere revisión legal y ADR antes de adoptar | Marcado en inventario; decisiones DEC-04/DI-1/DI-2; sin decidir FFmpeg |
| H-04 | Assets abiertos aprobados en ADR-0004 (Phosphor MIT, Roboto/Noto OFL-1.1, Material Symbols Apache-2.0) aún no incorporados; no existía registro de avisos ni de assets. | Compatible con avisos; hueco de proceso | Se crean [`third-party-notices.md`](third-party-notices.md) y [`asset-register.md`](asset-register.md) semilla, y campos en plantillas; decisiones D7/DEC-02 y DEC-03 |
| H-05 | Clean-room de expresión y política de referencia TiviMate coherentes (ADR-0005, guía, clean-room, plantillas, canal privado `[PROCEDENCIA]`). Es clean-room de expresión, no de acceso ciego. | Adecuado; sin cambios de reglas | Auditado en [`governance-review.md`](governance-review.md); se conservan palabras clave de referencia/paridad |
| H-06 | DCO 1.1 y su exigencia están bien documentados, pero **no hay comprobación automática** de `Signed-off-by` en CI; un PR podría llegar al merge sin firma. | Hueco de enforcement (medio) | Propuesta de parche en `governance-review.md` (workflow/scripts congelados); decisión D6 |
| H-07 | Plantillas y checklist no pedían explícitamente licencia/procedencia de dependencias y assets, ni SBOM/avisos; el PR forzaba `Closes #` sin alternativa `Refs #`. | Hueco de proceso (medio) | Corregido en este PR: README, CONTRIBUTING, PR, issue de agente, task y handoff |
| H-08 | No existía registro de avisos de terceros ni gate de release asociado; no había avisos que distribuir porque no hay terceros en el binario. | Hueco de proceso (medio) | Registros semilla creados; decisión D7 sobre ubicación y gate |
| H-09 | El SBOM inicial es reproducible y validado estructuralmente, pero **no** se ha validado con el esquema oficial ni con `cyclonedx-cli`; no cubre el APK ni componentes planificados. | Aceptable con limitación explícita | Entregado en [`sbom/`](sbom/README.md); AG-006 extiende al APK; no se proclama conformidad plena |
| H-10 | CI no ejecuta la comprobación de frescura del SBOM, ni DCO, ni secret scanning. | Hueco de automatización | Propuestas en `governance-review.md`; decisiones D6/DEC-01 y SBOM-D1 (workflow/scripts congelados) |
| H-11 | No hay app ni runtime; los riesgos de privacidad de credenciales/backups/logs están identificados con controles propuestos, pero nada se ha podido verificar en ejecución. | Abierto; depende de AG-007 y del owner | [`privacy-risk-register.md`](privacy-risk-register.md); decisiones D1–D4; traspaso a AG-007 |
| H-12 | La revisión es de ingeniería y no es asesoría legal; no se ha realizado revisión legal profesional, de patentes, de marca ni de *trade dress*. | Límite explícito | Se documentan disparadores de revisión legal y decisiones D7/DEC-02–DEC-04 y DI-1/DI-2; no se afirma cumplimiento absoluto |

## 6. Decisiones que necesita el owner

Ninguna de estas decisiones se ha aplicado por iniciativa de esta sesión. Las recomendaciones son de ingeniería y no vinculan al owner. Los identificadores `D1`–`D5` son los de [`privacy-risk-register.md`](privacy-risk-register.md); `DEC-01`–`DEC-05`, los de [`governance-review.md`](governance-review.md); `SBOM-D1` se propone aquí.

| Origen / ID | Decisión | Recomendación | Coste / momento |
|---|---|---|---|
| Privacidad D1 | ¿El auto backup/transferencia de Android puede incluir credenciales y datos sensibles? | Excluirlos por defecto (o deshabilitar el auto backup de la app); nunca subirlos a nube del proyecto. Insumo para AG-007. | Bajo en diseño; probar en dispositivo antes de Fase 1 |
| Privacidad D2 | ¿Puede un backup manual incluir credenciales? | No por defecto; si se incluye, exportación cifrada con contraseña, aviso explícito y fuera de almacenamiento compartido. | Fase 2; diseño en AG-007 |
| Privacidad D3 | ¿Se permiten logs persistentes o diagnóstico en release? | No por defecto; si se habilita diagnóstico, opt-in, local, efímero, saneado y con retención limitada. | Bajo; antes de Fase 1 |
| Privacidad D4 | ¿Se mantiene la prohibición de telemetría/crash reporting de terceros? | Sí, sin excepciones; cualquier cambio sería de alcance y requeriría ADR y revisión de privacidad. | Sin coste mientras no se proponga |
| Privacidad D5 | ¿Se admitirá importación de backups de terceros (`.tmb` u otros)? | Fuera de alcance hasta revisión específica de licencia, procedencia y privacidad; no aceptar sin ella. | Diseño futuro (Fase 2) |
| Privacidad D6 · Gobernanza DEC-01 | ¿Se automatiza la comprobación DCO (`Signed-off-by`) y el secret scanning en CI, y se exigen checks, PR y aprobación antes del merge? | Sí: job/script DCO (parche propuesto, congelado), escaneo de secretos y ruleset con checks requeridos; preservar trailers en squash/rebase. También DCO-02/DCO-03/DEC-05. | Bajo; antes de abrir contribuciones |
| Privacidad D7 · Gobernanza DEC-02 | ¿Se adoptan `third-party-notices.md` y `asset-register.md` como registros oficiales y gate de release? ¿Hace falta un `NOTICE` raíz? | Sí a los registros y a actualizarlos con cada alta; el gate de release exige avisos/licencias/SBOM al día. Valorar `NOTICE` raíz cuando exista APK. | Bajo; antes de la primera release |
| Gobernanza DEC-03 | ¿Se crea/adopta el registro de assets y quién aprueba altas fuera de ADR-0004 o licencias nuevas? | Sí, con la semilla de `asset-register.md`; cada asset con origen, versión, licencia, copyright, hash, ruta y aprobación; altas fuera de ADR-0004 o licencias nuevas → owner y, si procede, ADR. | Bajo; antes del primer asset |
| Gobernanza DEC-04 | ¿Cuándo y con qué alcance se hace la revisión legal profesional? | Antes de la primera release pública: similitud/*trade dress*/marca, licencias/avisos y patentes si hay códecs nativos; antes de adoptar FFmpeg o redistribuir componentes del SDK. No adoptar FFmpeg sin ADR y revisión. | Medio; planificar antes de la release |
| Gobernanza DEC-05 | ¿Qué política de merge y conservación de DCO se aplica? | Mantener historia lineal; verificar `Signed-off-by` antes del merge, conservarlo en squash/rebase y añadir la firma de quien cree un commit nuevo; check DCO en CI. | Bajo; al aplicar los parches congelados |
| SBOM-D1 | ¿Se añade al CI la comprobación de SBOM al día y se encarga a AG-006 extender el SBOM al APK? | Sí: `validate_sbom.py --check` cuando cambien `Cargo.toml`/`Cargo.lock`; AG-006 genera y valida el SBOM del APK en su PoC. | Bajo; antes de la primera release |
| Licencias DI-4 | ¿Qué distribución de JDK 21 se adopta y se confirma que será solo herramienta de build? | Usar una distribución OpenJDK verificable (`GPL-2.0-only WITH Classpath-exception-2.0`) y no empaquetar el JDK; confirmar términos si se plantease empaquetar runtime. | Al crear el host Android |

Las decisiones de privacidad D1–D5 están detalladas en [`privacy-risk-register.md`](privacy-risk-register.md); D6/D7 coinciden con DEC-01/DEC-02 de [`governance-review.md`](governance-review.md), donde están DEC-03–DEC-05. Las decisiones DI-1/DI-2 del [inventario](dependency-inventory.md) se recogen en DEC-04, DI-3 en D7/DEC-02 y DI-4 tiene fila propia. Las decisiones sobre persistencia/cifrado son de AG-007; las de firma/APK, de AG-006; iconos/fuentes, de AG-008.

## 7. Riesgos y límites de esta revisión

- **No es asesoría legal ni certificación.** La compatibilidad de licencias se evalúa con criterios de ingeniería y fuentes públicas; la calificación legal final, patentes, *trade dress* y cumplimiento de obligaciones de distribución requieren profesional cualificado. No se ha contratado ni realizado esa revisión.
- **Foto de Fase 0, no de release.** No hay app Android, APK, host Kotlin ni dependencias externas todavía. El inventario y el SBOM describen lo que existe y lo que la documentación compromete; no describen un binario futuro. Versiones de Gradle, SDK, NDK, Media3 o JDK aún no están fijadas.
- **SBOM con alcance y validación limitados.** No se validó contra el esquema JSON oficial de CycloneDX ni con una herramienta de referencia; la validación es estructural y propia. No incluye APK, assets, herramientas de build ni componentes planificados; no es una evaluación de vulnerabilidades.
- **Privacidad sin verificación en ejecución.** No hay runtime; los controles son propuestos y dependen de AG-007 y de la implementación. No hay modelo de amenaza ni análisis criptográfico en este documento.
- **Automatización incompleta.** DCO, secret scanning y frescura del SBOM no están automatizados en CI a fecha de esta rama; se proponen parches para archivos congelados fuera de este write scope. La revisión humana de PR sigue siendo necesaria.
- **Fuentes externas cambian.** Las licencias y términos oficiales pueden actualizarse; las versiones futuras de los componentes deben revisarse al fijarse. Cuando una fuente oficial no se pudo consultar, el inventario lo indica como no verificado.
- **Material de referencia TiviMate excluido.** El APK mod, los decompilados y las capturas locales no se versionan, no se distribuyen y no forman parte del producto, inventario ni SBOM; su consulta es clean-room de expresión y no transfiere licencia sobre esa expresión.
- **Revisión adversarial interna ≠ revisión independiente.** El contraste con contexto fresco reduce errores y sobreafirmaciones, pero la aprobación independiente del PR y la eventual revisión legal quedan pendientes.

## 8. Mapa de documentos

| Documento | Qué contiene |
|---|---|
| [`README.md`](README.md) | Este documento: propósito, alcance, método, resumen, hallazgos, decisiones, límites y mapa |
| [`dependency-inventory.md`](dependency-inventory.md) | Inventario de dependencias actuales y planificadas, licencias, fuentes oficiales y compatibilidad con GPL-3.0-or-later |
| [`governance-review.md`](governance-review.md) | Auditoría de clean-room, DCO, plantillas, checklist, avisos y assets; hallazgos y parches propuestos |
| [`privacy-risk-register.md`](privacy-risk-register.md) | Riesgos y controles a alto nivel para credenciales, backups y logs; decisiones y traspaso a AG-007 |
| [`third-party-notices.md`](third-party-notices.md) | Registro semilla de avisos de terceros y obligaciones de assets aprobados/planificados |
| [`asset-register.md`](asset-register.md) | Semilla sin filas para registrar procedencia, licencia, atribución y hash de assets; gate sujeto a DEC-03 |
| [`sbom/README.md`](sbom/README.md) | Formato, alcance, regeneración, validación y limitaciones del SBOM inicial |
| [`sbom/tivirust-sbom.cdx.json`](sbom/tivirust-sbom.cdx.json) | Artefacto SBOM reproducible (CycloneDX 1.5 JSON, subconjunto documentado) |
| [`../../tools/sbom/generate_sbom.py`](../../tools/sbom/generate_sbom.py) | Generador determinista del SBOM (Python estándar; sin dependencias nuevas) |
| [`../../tools/sbom/validate_sbom.py`](../../tools/sbom/validate_sbom.py) | Validador estructural y comprobación de frescura (`--check`) |
| [`../../tools/sbom/sbom_lib.py`](../../tools/sbom/sbom_lib.py) · [`../../tools/sbom/mini_toml.py`](../../tools/sbom/mini_toml.py) | Modelo, serialización canónica, parser de `Cargo.lock` y parser TOML mínimo (Python estándar) |
| [`../../tools/sbom/test_sbom.py`](../../tools/sbom/test_sbom.py) | Pruebas del generador/validador con la biblioteca estándar (`unittest`) |
| [`../adr/0003-license.md`](../adr/0003-license.md) · [`../adr/0004-visual-parity-and-open-assets.md`](../adr/0004-visual-parity-and-open-assets.md) · [`../adr/0005-tivimate-as-primary-reference.md`](../adr/0005-tivimate-as-primary-reference.md) | Decisiones vigentes de licencia, assets y referencia; no se modifican |
| [`../clean-room.md`](../clean-room.md) · [`../tivimate-reference.md`](../tivimate-reference.md) | Política de procedencia y guía de referencia TiviMate |
| [`../../CONTRIBUTING.md`](../../CONTRIBUTING.md) · [`../agents/workflow.md`](../agents/workflow.md) | Flujo de contribución, DCO y revisión |

## 9. Cómo mantener esta revisión

1. **Cuándo actualizarla:** al añadir o actualizar una dependencia, un asset de terceros, una herramienta de build o un componente del host Android; al aceptarse AG-007; al cambiar la política de backups, logs o privacidad; antes de cada release; y al fijarse versiones hoy «no fijadas».
2. **SBOM:** si cambian `Cargo.toml`, `Cargo.lock` o los miembros del workspace, ejecutar el generador y revisar el diff del artefacto; no editarlo a mano. El SBOM del APK corresponde a AG-006 y se añadirá a este mapa cuando exista.
3. **Avisos y assets:** cada asset o componente de terceros incorporado debe anotarse en [`third-party-notices.md`](third-party-notices.md) y, cuando se adopte el gate, en [`asset-register.md`](asset-register.md) con fuente, versión, licencia, atribución y hash cuando aplique; revisar antes de release.
4. **Privacidad:** AG-007 debe mapear los riesgos PRIV-01…PRIV-18 y las decisiones de privacidad D1–D5 (incluida la de transporte/entrega al reproductor) a su modelo de amenaza y a sus pruebas; D6/D7 y DEC-03 se gestionan con gobernanza, avisos y registro de assets. Cualquier cambio de alcance o de política se escala al owner.
5. **Sin secretos ni datos reales:** nunca añadir credenciales, URLs reales, listas, capturas personales ni material de referencia TiviMate a estos documentos.
6. **No convertir esta revisión en una afirmación de cumplimiento:** si se añade una revisión legal externa, enlazarla y fecharla como documento aparte; no reinterpretar este README como certificación.

## 10. Verificación ejecutada

Ver «Evidencia» en el PR y el detalle en [`sbom/README.md`](sbom/README.md). Resumen de esta rama (fecha 2026-12-24; entorno local del worktree):

- `./scripts/check.sh` → `OK: documentación, formato, Clippy, tests y rustdoc.` (exit 0; el script ejecuta además doctests).
- `python3 scripts/check-docs.py` → `OK: 41 ficheros Markdown, 696 enlaces relativos, 8 ficheros de automatización y 35 ficheros obligatorios.` (exit 0).
- SBOM: dos generaciones consecutivas y `cmp` byte a byte → idénticas; SHA-256 `c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6`, 2.916 bytes, 2 componentes, 1 arista; `python3 -m json.tool` OK; `validate_sbom.py --check` y `generate_sbom.py --check` OK; `python3 -m unittest discover -s tools/sbom -p 'test_*.py'` → 36 tests OK.
- Plantillas YAML (`.github/ISSUE_TEMPLATE/*.yml`, `dependabot.yml`, `ci.yml`) parseadas con Ruby Psych sin errores; `git diff -- Cargo.toml Cargo.lock` vacío y sin ficheros fuera del write scope.
- Revisión adversarial interna con contexto fresco (`adversarial-review`, 2026-12-24): sin bloqueantes; 1 mayor, 3 menores y 4 nits, corregidos en esta rama antes del PR (estado de la revisión en este documento, gate de assets, estados obsoletos en `governance-review.md`, PRIV-18 de credenciales en tránsito, citas literales, `[workspace.dependencies]` no usadas y límites de `build.rs`/fuentes en el SBOM). No sustituye la revisión independiente del PR.
- No verificado: ejecución en CI de GitHub, build Android/APK, validación con el esquema oficial CycloneDX/`cyclonedx-cli`, revisión legal profesional, revisión independiente del PR ni pruebas de dispositivo.

## 11. Relación con otras tareas

- **AG-006 (#4) — Empaquetado, firma y SBOM:** coordina con esta revisión (comentario del owner en #8). Este SBOM cubre solo el workspace; AG-006 debe reutilizar el generador/registro cuando exista el APK, añadir las dependencias del host Android y revisar avisos/licencias del empaquetado. No se duplica ni se cierra su tarea.
- **AG-007 (#18) — Persistencia y credenciales:** dueño del modelo de amenaza y del diseño de persistencia/cifrado; [`privacy-risk-register.md`](privacy-risk-register.md) es entrada, no decisión.
- **AG-008 (#10) — Spec visual:** dueño de tokens y assets visuales; aquí solo se registra la política de assets vigente (ADR-0004) y sus obligaciones.
- **AG-009 (#19) — Fixtures:** dueño de los fixtures sintéticos; esta revisión solo recuerda la prohibición de datos reales.
- **AG-010 (#7) — Cierre de Fase 0:** puede usar este README y el inventario como evidencia de «Licencias y procedencia revisadas; SBOM inicial disponible» con los límites declarados.
