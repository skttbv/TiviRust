# Avisos de terceros — registro inicial

**Estado:** registro semilla (revisión de ingeniería de la issue [#8](https://github.com/skttbv/TiviRust/issues/8)) · **Fecha:** 2026-12-24 · **Base:** `1c04776` · **Rama:** `docs/issue-008-licensing-sbom`

**Qué es:** registro inicial de los componentes y assets de terceros que TiviRust usa o tiene aprobados, de las obligaciones de aviso/atribución que implican y del proceso para mantenerlo. **No es** un dictamen legal ni una declaración de cumplimiento futuro: es una revisión documental de ingeniería, preliminar y limitada al estado actual.

**No está completo para una release futura.** Hoy no hay componentes de terceros incorporados ni avisos que distribuir; en cuanto se añada una dependencia o un asset, este registro debe actualizarse en el mismo PR. Ver [Límites](#7-límites).

**Documentos relacionados:** [revisión de gobernanza](governance-review.md) · [registro de assets](asset-register.md) · [inventario de dependencias](dependency-inventory.md) · [SBOM inicial](sbom/README.md) · [resumen de cumplimiento](README.md) · [ADR-0004](../adr/0004-visual-parity-and-open-assets.md) · [ADR-0003](../adr/0003-license.md) · [clean-room](../clean-room.md) · [issues #8](https://github.com/skttbv/TiviRust/issues/8) y [AG-006 / #4](https://github.com/skttbv/TiviRust/issues/4)

## 1. Estado actual (a la fecha de esta revisión)

- **Crates propias, sin dependencias externas.** `Cargo.toml` declara solo `tivirust-core` y `tivirust-m3u` como miembros del workspace y una única dependencia de workspace, `tivirust-core` por ruta. `Cargo.lock` contiene exactamente dos paquetes, `tivirust-core` y `tivirust-m3u`; no hay crates de terceros, ni dependencias de build o de desarrollo externas.
- **Licencia de lo propio:** ambos crates heredan `license = "GPL-3.0-or-later"` de `[workspace.package]` (`Cargo.toml`). El texto del proyecto está en [`LICENSE`](../../LICENSE).
- **Sin assets de terceros incorporados.** El árbol versionado no contiene iconos, fuentes, ilustraciones, imágenes, sonidos ni recursos de layout de terceros (ni del APK de TiviMate). No hay todavía app Android/APK, UI ni sistema de diseño implementado; los assets aprobados en ADR-0004 aún no se han incorporado.
- **SBOM inicial:** el [SBOM inicial](sbom/README.md) lista solo los dos componentes propios del workspace. No hay componentes de terceros que inventariar como presentes.
- **Conclusión de este apartado:** **hoy no hay avisos de terceros de runtime que distribuir.** Lo que sí aplica es el aviso de licencia del propio proyecto (`LICENSE`, GPL-3.0-or-later) y mantener el repositorio en este estado hasta que se incorpore algo. Esta afirmación es una foto del commit base; no cubre cambios posteriores.

| Ámbito | Estado actual | Aviso de terceros a distribuir hoy |
|---|---|---|
| Crates Rust (`tivirust-core`, `tivirust-m3u`) | Presentes; propias; GPL-3.0-or-later | Ninguno de terceros; aplica `LICENSE` del proyecto |
| App Android, Media3, host Kotlin | No existen todavía | No aplica |
| Iconos, fuentes, ilustraciones, assets | Ninguno incorporado | No aplica |
| Herramientas de build/CI | Se usan en desarrollo/CI; no se empaquetan en un APK | No aplica al paquete; ver sección 4 |

## 2. Aprobados en ADR-0004 y todavía NO incorporados

[ADR-0004](../adr/0004-visual-parity-and-open-assets.md) aprueba una lista cerrada de librerías abiertas para iconografía y tipografía. **Ninguna está incorporada aún**, por lo que aquí no se copian avisos concretos ni textos de licencia: solo se anotan licencia, fuente oficial de referencia y obligaciones a verificar al incorporarlas.

| Componente | Licencia (ADR-0004) | Fuente oficial de referencia | Estado | Obligaciones principales al incorporarlo |
|---|---|---|---|---|
| Phosphor Icons | MIT | <https://github.com/phosphor-icons/core> | Aprobado; no incorporado | Conservar el aviso de copyright y el texto de la licencia MIT en copias o porciones sustanciales; atribución; sin garantía. |
| Roboto | OFL-1.1 | <https://fonts.google.com/specimen/Roboto> · <https://github.com/google/fonts/tree/main/ofl/roboto> | Aprobado; no incorporado | Incluir el aviso de copyright y el texto OFL-1.1; no vender la fuente por separado; respetar los nombres reservados que declare la versión; las fuentes modificadas siguen bajo OFL. |
| Noto Sans y variantes de script (Arabic, Hebrew, Georgian, SC) | OFL-1.1 | <https://fonts.google.com/noto> · <https://github.com/google/fonts> | Aprobado como fallback; no incorporado | Las mismas obligaciones OFL-1.1: copyright, texto de licencia, nombres reservados y no venta aislada. |
| Material Symbols | Apache-2.0 | <https://github.com/google/material-design-icons> | Alternativa aprobada en ADR-0004; no incorporada | Copia de Apache-2.0, conservar avisos de copyright y `NOTICE` si el paquete lo incluye, atribución y aviso de cambios en archivos modificados. |
| Fuentes propias o de OFL para texto de marca | OFL u otra compatible (ADR-0004) | Según la fuente elegida | Regla abierta; no hay activo concreto | Licencia compatible, aviso de copyright/licencia y registro de procedencia antes de incorporar. |

Notas:

- La versión, el hash y el texto de copyright concretos se fijarán al incorporar cada componente; no se inventan aquí avisos de componentes que aún no forman parte del producto.
- Las fuentes y los iconos se usarán como archivos propios o del paquete oficial, sin extraer recursos del APK de TiviMate ni de otro cliente.
- Cualquier librería distinta de esta lista requiere decisión del owner y revisión de licencia; no se considera aprobada por aparecer en una tabla de este documento.

## 3. Componentes planificados y condicionales

Todavía no están en el SBOM ni en el build. Se listan para que las obligaciones no aparezcan por sorpresa. Su licencia concreta se confirmará con la versión y el artefacto que se elija.

| Componente | Licencia esperada | Estado / disparador | Obligaciones y notas al incorporarlo |
|---|---|---|---|
| **Media3** (AndroidX Media3) | Apache-2.0 | Planificado para reproducción (ADR-0001; fases 0–1) | Incluir `LICENSE` y los avisos/copyright del artefacto, conservar `NOTICE` si el artefacto lo trae, atribución y aviso de cambios si se modifica. Revisar también las licencias de sus dependencias transitivas y fijar versión. |
| **Kotlin stdlib** (si se empaqueta) | Apache-2.0 (confirmar con la versión) | Planificado con el host Kotlin (ADR-0001) | Si el runtime se distribuye dentro del APK, incluir su licencia y avisos. El compilador es herramienta de build. |
| **Extensión FFmpeg** | Condicional: LGPL-2.1-or-later en build por defecto o GPL-2.0-or-later si se habilitan partes GPL; `--enable-nonfree` incompatible | **Solo si** el PoC de reproducción encuentra huecos reales de códecs/encapsulados (ADR-0001, `architecture.md`). No decidido. | Exige revisión de licencia, enlazado, código fuente/avisos y **patentes de códecs** antes de adoptarla; decisión del owner y ADR. No se afirma que se vaya a incorporar. |

## 4. Herramientas de build y CI (no distribuidas)

Se usan para construir o verificar el proyecto, pero no forman parte del APK ni de un paquete de release; por tanto no generan avisos en el producto. Se registran para la revisión de cadena de suministro y porque sus términos se revisan antes de distribuir.

| Herramienta | Licencia / términos esperados | Estado | Nota |
|---|---|---|---|
| Rust (`rustc`, Cargo, rustfmt, Clippy) | MIT o Apache-2.0 (dual, según componente) | En uso (toolchain fijada en `rust-toolchain.toml`) | Solo build/CI; no se distribuye en la app. |
| Python 3 | PSF License | En uso para `scripts/check-docs.py` | Solo CI y scripts locales; no se distribuye. |
| `actions/checkout` | MIT | En uso en CI, fijada por SHA | Solo CI; no se distribuye. |
| Dependabot | Términos/servicio de GitHub | Configurado en `.github/dependabot.yml` | Servicio de CI; no se distribuye. |
| Gradle | Apache-2.0 | Planificado para el host Android | Herramienta de build; no debe empaquetarse en el APK. Si se distribuye el wrapper o una distribución de Gradle en el repo/release, conservar su aviso. |
| JDK 21 | Si es OpenJDK: `GPL-2.0-only WITH Classpath-exception-2.0`; otras distribuciones tienen términos propios (confirmar la distribución elegida) | Planificado para el host Android | Herramienta de build; no se distribuye en la app. |
| Android SDK | Android SDK License Agreement (contrato; no es una licencia OSI; algunos componentes OSS tienen licencia propia) | Planificado para el host Android | No se distribuye en el APK; no redistribuir el SDK; revisar sus restricciones antes de fijar versión y de publicar la build. |
| Android NDK | `Apache-2.0` en el `NOTICE` del código AOSP + términos de descarga del Android SDK License Agreement (confirmar versión y paquete) | Planificado para el host Android | Herramienta de build; no se distribuye como tal en el APK. Conservar `NOTICE` aplicable y revisar los términos del paquete y sus componentes internos. |
| GitHub-hosted runners, GitHub Actions | Términos de GitHub | En uso | Infraestructura de CI; no se distribuye. |

Las versiones exactas de estas herramientas se fijarán cuando exista el host Android (AG-002, AG-003, AG-006); este registro no las inventa. `Gradle`, JDK, SDK y NDK no tienen todavía decisión de versión registrada.

## 5. Obligaciones por licencia (resumen operativo)

Resumen de trabajo para revisar antes de incorporar; prevalece siempre el texto completo de la licencia de la versión concreta y, si hay duda, la revisión del owner. No se copian aquí textos largos.

- **MIT (Phosphor Icons):** conservar el aviso de copyright y el permiso en todas las copias o porciones sustanciales; atribución; se distribuye «tal cual», sin garantía.
- **Apache-2.0 (Material Symbols; Media3; herramientas):** incluir una copia de la licencia; conservar avisos de copyright, patentes, marcas y atribución; si el componente trae `NOTICE`, incluir su contenido en el paquete o la documentación; señalar los archivos modificados; la licencia contiene una concesión de patentes con cláusula de terminación.
- **OFL-1.1 (Roboto; Noto Sans):** incluir el aviso de copyright y el texto OFL; las fuentes no se venden por separado; las versiones modificadas no pueden usar nombres reservados sin permiso y deben seguir bajo OFL; el texto de licencia debe acompañar al paquete. Comprobar los nombres reservados que declare cada fuente antes de subsetear o modificar.
- **LGPL/GPL (FFmpeg condicional):** el modo LGPL exige cumplir las condiciones de enlazado y de acceso al código/avisos; un build GPL añade obligaciones y afecta al conjunto; `--enable-nonfree` es incompatible. Los derechos de patentes sobre códecs (por ejemplo, AVC/HEVC/AAC) son independientes de la licencia de FFmpeg y requieren revisión legal específica.
- **GPL-3.0-or-later (proyecto):** quien distribuya el APK debe poder obtener el código correspondiente y la licencia; no se añaden restricciones adicionales. El aviso de licencia del proyecto va en el repositorio y en cada release.
- **Marca y assets:** no se usan la marca, el logo, el icono, el paquete ni recursos del APK de TiviMate o de otro cliente. La referencia TiviMate se consulta, no se incorpora.
- **Patentes y otros derechos:** las licencias de código no conceden derechos de patente o marca no indicados; la revisión de patentes y trade dress es un trabajo legal aparte (ver [governance-review.md §6](governance-review.md#6-revisión-legal)).

## 6. Proceso, responsable y checklist de release

### 6.1 Al añadir una dependencia, asset, texto o código de terceros

1. **Declararlo antes en la issue/PR:** fuente, versión, licencia, titular/copyright, atribución, hash del asset o del artefacto y compatibilidad con GPL-3.0-or-later. Si no está en la lista aprobada de ADR-0004 o implica una licencia nueva, **decide el owner** antes de incorporarlo.
2. **Verificar la licencia real** de la versión concreta y de sus dependencias transitivas; si no es compatible o hay duda, no se incorpora. Las dudas sensibles de procedencia van por el canal privado `[PROCEDENCIA]` de [`SECURITY.md`](../../SECURITY.md) / [`docs/clean-room.md`](../clean-room.md), nunca a un issue público.
3. **Actualizar en el mismo PR:** [`dependency-inventory.md`](dependency-inventory.md), este registro (obligaciones y atribución), el [SBOM](sbom/README.md) si cambian dependencias y, si aplica, [`asset-register.md`](asset-register.md) (semilla; origen, versión, licencia, atribución, hash y ruta; su adopción como gate está sujeta a DEC-03). Añadir los textos de licencia/aviso que correspondan.
4. **Revisión:** el autor lo declara en el PR; el revisor independiente comprueba licencia, procedencia y avisos; la revisión legal se activa según los disparadores de [governance-review.md §6](governance-review.md#6-revisión-legal). El owner aprueba releases.
5. **No copiar recursos del APK de TiviMate** ni de otro cliente, aunque se presenten como reescritura. Los assets propios se documentan igual que los de terceros.

### 6.2 Antes de una release (propuesta; no existe todavía un paquete ni un release)

- [ ] El SBOM de la release se regenera en el commit de la etiqueta y se valida.
- [ ] El inventario de dependencias refleja las versiones reales del build.
- [ ] Este registro cubre todos los componentes y assets de terceros del paquete; no hay elementos sin licencia, aviso o atribución.
- [ ] Los textos de licencia, avisos de copyright, `NOTICE` y OFL que correspondan están incluidos en el paquete de release en la ubicación acordada.
- [ ] Se incluye `LICENSE` (GPL-3.0-or-later) y se cumple la disponibilidad de código fuente correspondiente.
- [ ] No hay assets, marca ni recursos de TiviMate o de otro cliente, ni dependencias incompatibles o sin revisar.
- [ ] Se han evaluado los disparadores de revisión legal (trade dress, FFmpeg/patentes, términos de SDK, atribución) y consta la aprobación del owner.
- [ ] Las notas de release enlazan el aviso de terceros y el SBOM.

**Ubicación y responsable (propuesta, pendiente de decisión del owner, D7 de [privacy-risk-register.md](privacy-risk-register.md)):** este documento es el registro fuente de verdad durante el desarrollo. Antes de la primera release debe existir un artefacto legible de avisos (por ejemplo, `THIRD_PARTY_NOTICES` en el paquete de release, enlazado desde `README.md` y las notas) generado a partir de este registro, del inventario y del SBOM. El rol **Documentación / Release** mantiene el registro; el **revisor independiente** lo comprueba; el **owner** aprueba la release y decide si hace falta revisión legal profesional.

### 6.3 Quién revisa

| Momento | Quién | Evidencia |
|---|---|---|
| PR que añade dependencia/asset | Autor (declaración), revisor independiente (licencia, procedencia, avisos) | PR y checklist; este registro actualizado |
| Antes de un release | Documentación / Release + revisor independiente + owner (y asesoría legal si aplica) | Checklist de release, SBOM, avisos, notas |
| Duda de licencia/procedencia | Owner; canal privado `[PROCEDENCIA]` si es sensible | Aviso privado; no en issue público |

## 7. Límites

- **Registro semilla:** refleja el estado del commit base `1c04776` y de esta revisión. No es una lista completa de lo que hará falta para una release futura ni una afirmación de cumplimiento.
- **Hoy no hay terceros:** no hay avisos de terceros que distribuir porque no hay componentes de terceros en el runtime ni assets incorporados. En cuanto se añada el primero, estas secciones deben rehacerse con datos reales (versión, copyright, licencia, hash).
- **No se han generado ni copiado avisos concretos** de componentes no incorporados, ni se han incluido textos largos de licencias; las obligaciones son un resumen de trabajo y prevalece el texto oficial.
- **No es asesoría legal.** Las fuentes oficiales de licencia se consultaron para identificar obligaciones generales (MIT de Phosphor, Apache-2.0 de Material Design Icons, OFL-1.1 de Roboto y Noto Sans); no se ha realizado una revisión legal de la versión concreta ni de patentes/marca. Ver [governance-review.md §6](governance-review.md#6-revisión-legal).
- **No cubre contenido de usuario**, listas, EPG ni fuentes IPTV que el usuario aporte; TiviRust no los incluye ni distribuye. Tampoco cubre las licencias de esas fuentes ni de servicios de terceros con los que el usuario decida conectarse.
- **No hay release, APK ni app Android todavía**; no se ha podido verificar ningún paquete real ni sus avisos.

## 8. Documentos relacionados

- [Revisión de gobernanza, clean-room, DCO y plantillas](governance-review.md): hallazgos, parches propuestos y disparadores de revisión legal.
- [Registro de assets y su procedencia](asset-register.md): semilla sin filas (campos, reglas y procedimiento; gate pendiente DEC-03).
- [Inventario de dependencias y licencias](dependency-inventory.md): detalle de componentes, fuentes y compatibilidad.
- [SBOM inicial](sbom/README.md): alcance, regeneración y límites.
- [Registro de riesgos de privacidad](privacy-risk-register.md): controles de cadena de suministro (C7, C9) y decisiones D6/D7.
- [ADR-0004: alta fidelidad visual y assets abiertos](../adr/0004-visual-parity-and-open-assets.md).
- [ADR-0003: licencia GPL-3.0-or-later](../adr/0003-license.md).
- [ADR-0001: núcleo Rust-first con host Android fino y Media3](../adr/0001-rust-first-android-host.md).
- [Clean-room de expresión y procedencia](../clean-room.md).
- [Issue #8](https://github.com/skttbv/TiviRust/issues/8) · [Issue #4 / AG-006](https://github.com/skttbv/TiviRust/issues/4).
