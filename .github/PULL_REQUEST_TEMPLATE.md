## Resumen

<!-- Qué cambia y por qué. Enlaza la issue con "Closes #N" si el PR la cierra o "Refs #N" si solo la referencia. -->

Closes #N (o `Refs #N` si el PR no cierra la issue)

## Referencia TiviMate y paridad

<!-- Si la tarea no toca producto, UX, visual, datos ni comportamiento, escribe "No aplica"; si has consultado TiviMate igualmente, indícalo. Método: docs/tivimate-reference.md. -->

- **Referencia consultada (pantalla/flujo/regla, fuente y versión si aplica):**
- **Paridad esperada / reproducida:**
- **Desviaciones intencionadas:**
- **Comparación y evidencia:**

## Agente / trazabilidad

- **Agente y rol:**
- **Tarea / issue:**
- **Write scope:**
- **Revisor independiente (si ya está asignado):**
- **`Assisted-by` (si aplica; no sustituye al DCO):**

## Tipo de cambio

- [ ] Nueva funcionalidad
- [ ] Corrección de error
- [ ] Cambio en documentación, plantillas o gobernanza
- [ ] Refactor, rendimiento o deuda técnica
- [ ] Spike o PoC
- [ ] CI, build o dependencias
- [ ] Licencias, procedencia, avisos o SBOM

## Cómo se ha probado

<!-- Comandos ejecutados, dispositivos/emuladores, escenarios y datos sintéticos usados. -->

- [ ] `./scripts/check.sh` pasa en local.
- [ ] `python3 scripts/check-docs.py` pasa en local.
- [ ] He añadido o actualizado tests para la nueva conducta (o explicado por qué no aplica).
- [ ] He contrastado con TiviMate la pantalla, el flujo o la regla tocada (o indicado «no aplica» y por qué).

## Licencias, procedencia, privacidad y avisos

<!-- Si no añades dependencias, assets, textos ni código de terceros, escribe "No aplica" en los campos. Detalle en docs/compliance/README.md. -->

- **Dependencias y assets de terceros (fuente, versión, licencia, atribución, hash):**
- **Actualización de inventario, SBOM o avisos de terceros (`docs/compliance/`):**
- **Privacidad (credenciales, backups, logs; o «no aplica»):**
- [ ] Si añado o actualizo dependencias, he revisado su licencia, compatibilidad con GPL-3.0-or-later, avisos y mantenimiento, y he actualizado `docs/compliance/dependency-inventory.md`.
- [ ] Si incorporo assets, fuentes, iconos o material de terceros, registro origen, versión, licencia compatible, atribución y hash cuando aplique en `docs/compliance/third-party-notices.md` (y en la semilla `asset-register.md` cuando el owner adopte su gate, DEC-03); no son recursos ni assets de TiviMate.
- [ ] Si cambia `Cargo.toml`/`Cargo.lock`, he regenerado y validado el SBOM (`python3 tools/sbom/validate_sbom.py --check`); si no aplica, lo indico.
- [ ] He revisado los riesgos de credenciales, backups y logs de `docs/compliance/privacy-risk-register.md` y no añado telemetría, analytics ni SDKs de publicidad o crash reporting.

## Checklist

- [ ] He leído [CONTRIBUTING.md](https://github.com/skttbv/TiviRust/blob/main/CONTRIBUTING.md) y [docs/clean-room.md](https://github.com/skttbv/TiviRust/blob/main/docs/clean-room.md).
- [ ] He leído [`AGENTS.md`](https://github.com/skttbv/TiviRust/blob/main/AGENTS.md) y he respetado alcance, roles, clean-room y límites de autonomía.
- [ ] El cambio es original y tengo derecho a aportarlo bajo GPL-3.0-or-later; no copia código, assets, recursos ni textos ajenos y la referencia TiviMate consultada está reexpresada.
- [ ] No pego smali/Java, ficheros de recursos ni cadenas de TiviMate en el PR; las capturas de referencia sí pueden adjuntarse para comparar. No he leído informes internos ni análisis de costes.
- [ ] No incluyo listas reales, credenciales, URLs con tokens, backups ni datos personales.
- [ ] Los commits están firmados con DCO (`git commit -s`) y he comprobado que todos incluyen `Signed-off-by`; si uso `Assisted-by:` es `Assisted-by: <Agente/Modelo>` y no sustituye al DCO.
- [ ] La revisión independiente está solicitada; no me autoapruebo.
- [ ] He actualizado la documentación, el ADR o el CHANGELOG cuando corresponde.
- [ ] El PR es pequeño y no mezcla cambios no relacionados.

## Notas para la revisión

<!-- Decisiones, límites, riesgos o trabajo futuro. -->
