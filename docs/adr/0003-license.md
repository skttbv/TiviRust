# ADR-0003: Licencia GPL-3.0-or-later

- **Estado:** Aceptado
- **Fecha:** 2026-12-24
- **Ámbito:** licencias y gobernanza
- **Relacionados:** [LICENSE](../../LICENSE), [CONTRIBUTING.md](../../CONTRIBUTING.md), [clean-room](../clean-room.md)

## Contexto

TiviRust se plantea como una app gratuita, local-first y open source, sin cuenta ni billing. Conviene fijar una licencia desde el primer commit para que las contribuciones tengan reglas claras y no haya que reescribir la historia de licencias más adelante.

Las opciones principales son:

- **GPL-3.0-or-later:** copyleft fuerte; mantiene abiertas las mejoras del proyecto y encaja con una app local y gratuita. Exige compatibilidad con las dependencias que se incorporen.
- **Apache-2.0 o MIT:** máxima adopción y posible integración por terceros, incluidos forks cerrados; no obliga a compartir mejoras.
- **AGPL-3.0:** añade la cláusula de red, poco relevante mientras no exista un servicio en red operado por el proyecto.

## Decisión

1. El código del repositorio se licencia bajo **GNU General Public License v3.0 o posterior** (`GPL-3.0-or-later`). El texto completo está en [`LICENSE`](../../LICENSE).
2. Las contribuciones se aceptan bajo la misma licencia mediante **Developer Certificate of Origin 1.1** (`git commit -s`); no se introduce un CLA.
3. Las dependencias y assets de terceros deben ser compatibles con GPL-3.0-or-later y conservar sus avisos. Una dependencia incompatible no se incorpora.
4. Se fija `GPL-3.0-or-later` en los metadatos de Cargo y se puede usar el identificador SPDX en cabeceras de archivo cuando aporte claridad.

## Alternativas consideradas

- **MIT/Apache-2.0.** Permite forks cerrados y simplifica la integración en productos propietarios, pero no garantiza que las mejoras vuelvan al proyecto. Se descarta salvo revisión futura del modelo.
- **AGPL-3.0.** Útil si se ofreciera un servicio de red propio; hoy no existe backend ni nube del proyecto. Se descarta por innecesaria.
- **Licencia propia o «open source» sin archivo LICENSE.** Incompatible con una gobernanza clara. Se descarta.

## Consecuencias

- Quien distribuya una versión modificada debe cumplir la GPL (incluida la disponibilidad del código correspondiente).
- Dependencias como Media3 (Apache-2.0) o crates MIT/Apache-2.0 son compatibles. Si en el futuro se empaqueta FFmpeg u otra librería con condiciones LGPL/GPL, se revisará el build completo y no se usará `--enable-nonfree`.
- La licencia cubre el código, no concede derechos sobre el nombre o la marca «TiviRust» ni sobre marcas de terceros.
- Antes de una release se generará SBOM y se revisarán avisos y licencias; esto es una decisión de ingeniería, no asesoramiento jurídico.
