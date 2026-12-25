# Clean-room de expresión y procedencia

**Regla de oro:** si no puedes explicar de dónde salió una línea, un icono o un texto, no entra en TiviRust.

TiviRust es una reimplementación independiente en Rust, casi 1:1 en funcionalidad y experiencia visual respecto a TiviMate. **TiviMate es la referencia principal** y se consulta para llegar a ese objetivo. El clean-room de TiviRust es **de expresión**, no de acceso ciego: la referencia —app, APK mod, decompilados, capturas y documentación pública— se puede leer y analizar para obtener información; lo que no se puede copiar es la expresión ajena.

Leer, medir y describir la referencia es el trabajo previo; reimplementar su comportamiento en Rust con nombres, organización, tokens, assets, copy y marca propios es el trabajo. No es un port literal de código ni una copia de recursos. La calificación legal de la similitud se revisa antes de publicar (véanse [ADR-0004](adr/0004-visual-parity-and-open-assets.md) y [ADR-0005](adr/0005-tivimate-as-primary-reference.md)).

Este documento aplica a código, tests, fixtures, documentación, diseños, issues, PRs, capturas y conversaciones del proyecto.

## Qué se puede usar

- **Referencia TiviMate:** la app en marcha, el APK mod, los decompilados de referencia (smali/dex, Java/Kotlin, manifiesto, recursos, valores, layouts, animaciones y datos de referencia), capturas de referencia y documentación pública. Es la única fuente de referencia de producto acordada; Patina u otros clientes no se usan como base. El procedimiento está en [`docs/tivimate-reference.md`](tivimate-reference.md).
- **Consulta para obtener información:** puedes leer el código y los recursos de referencia para entender funciones, pantallas, flujos, estados, defaults, límites, medidas, colores, timings, formatos y casos borde. Resume los hechos en palabras propias y reimplementa la lógica en Rust idiomático.
- **Estándares y documentación pública:** M3U/M3U8, XMLTV, HLS, MPEG-TS, DASH, documentación pública de APIs de proveedores, documentación de Android, Media3, Rust y librerías conformes.
- **Comportamiento observable:** que una guía muestre días, que el mando navegue por filas, que exista favoritos o búsqueda; también los recorridos D-pad, estados, defaults y la estructura de pantallas que se observa en TiviMate.
- **Diseño y redacción propios:** iconos, textos, traducciones, tipografía, paleta, layouts, nombres internos, pruebas y documentación creados por el equipo.
- **Alta fidelidad visual con expresión propia:** composición, densidad, foco, movimiento y QA visual se inspiran en TiviMate y se miden contra ella; los archivos, assets, textos, iconos, fuentes y layouts concretos son propios (véase [ADR-0004](adr/0004-visual-parity-and-open-assets.md) y [visual-spec.md](visual-spec.md)).
- **Capturas de referencia:** se pueden usar en local o adjuntar al PR para comparar; no se incorporan al producto ni se versionan en `docs/`. Las capturas que se publiquen como producto o documentación son propias y usan datos sintéticos.
- **Datos sintéticos:** listas, canales, programas, cuentas y URLs inventadas, preferentemente con dominios `.invalid` o `.test`.
- **Pruebas de caja negra** sobre el producto observable y acuerdos de interoperabilidad revisados, sin reutilizar código ni recursos propietarios.

## Qué está prohibido

- **Código copiado o portado literalmente:** pegar smali, dex, bytecode o Java/Kotlin decompilado; trasladarlo línea a línea con la misma estructura, nombres y comentarios. Leerlo, analizarlo y reimplementar la lógica en Rust idiomático es el trabajo esperado.
- **Recursos ajenos:** copiar o incorporar como assets iconos, ilustraciones, fuentes, sonidos, drawables, traducciones, strings, textos legales, bases de datos, archivos de layout o animaciones. Medir valores y usar capturas como referencia no es incorporarlos.
- **Textos ajenos:** copiar cadenas, traducciones, textos legales, descripciones o mensajes de los recursos; redacta copy propio con el mismo significado y jerarquía. Los términos funcionales genéricos inevitables no convierten el copy en copiado.
- **Marca y trade dress:** usar «TiviMate» como nombre de producto, su logo, icono, paquete, banner o una UI literal píxel a píxel. La alta fidelidad perceptual con expresión propia sí es el objetivo.
- **Claves y secretos:** certificados fabricados, anti-tamper, claves de Firebase/Play/Billing/Trakt/OpenSubtitles, tokens, credenciales o secretos de cualquier servicio.
- **Datos reales:** listas, credenciales, grabaciones, backups `.tmb`, logs, capturas con datos personales o cualquier contenido del usuario.
- **Informes internos del owner:** los informes internos y análisis de costes, incluido el informe de costes. No se leen, no se usan como especificación, no se copian a docs públicas y no se enlazan.
- **Material de dudosa procedencia:** código copiado de foros, gists, repositorios sin licencia compatible o generado a partir de material propietario sin reexpresarlo.

**La herramienta no cambia la procedencia.** Si un asistente de IA, un script o un colaborador se limitan a copiar, reformatear o traducir literalmente código o recursos propietarios, el resultado sigue siendo material derivado aunque se presente como «reescritura». La reimplementación informada por la referencia es otra cosa: comportamiento reexpresado con código, arquitectura, datos y assets propios.

## Cómo se trabaja

### Especificación antes que implementación

- Las funcionalidades se especifican a partir de la referencia TiviMate (app, APK mod y decompilados), estándares, documentación pública y necesidades de usuario.
- La especificación resume en palabras propias el comportamiento observado. Puede citar la pantalla, el flujo o la ruta relativa del decompilado consultado, pero no incluye bloques de smali/Java, XML, cadenas ni volcados de recursos. Distingue hechos observados de inferencias.
- Los estándares abiertos se citan; lo que no esté claro se prueba con fixtures sintéticos.
- La paridad esperada y las desviaciones intencionadas se acuerdan antes de implementar, según [`docs/tivimate-reference.md`](tivimate-reference.md).

### Implementación independiente

- Cada contribución debe ser original o compatible con GPL-3.0-or-later y con su procedencia documentada.
- Consultar TiviMate, su APK mod y sus decompilados es parte del método y no impide contribuir. No se exige separar a quien lee la referencia de quien implementa; el clean-room es de expresión. Si una revisión legal concreta exige un clean-room clásico de acceso ciego, lo indicará el owner.
- Si reutilizas código o materiales de terceros, deben tener licencia compatible y aviso de atribución. No se reutiliza código del APK ni se extraen sus recursos.
- No pegues en issues, PRs o chats bloques de smali/Java, ficheros de recursos, XML, cadenas ni volcados de datos; las capturas de referencia sí pueden adjuntarse para comparar. Describe el comportamiento y cita la pantalla o el flujo. Los informes internos no se enlazan.
- Los revisores pueden rechazar una contribución cuya procedencia no sea demostrable o que copie expresión ajena, aunque funcione.

### Fixtures y pruebas

- Todo fixture es sintético, mínimo y revisable; nada de listas reales, URLs con credenciales ni cuentas de proveedores. No se copian fixtures, listas, EPG ni bases de datos de TiviMate.
- No se hacen llamadas a servicios reales en tests ni CI.
- Las capturas que se publiquen usan datos inventados y no muestran rutas, tokens ni nombres de usuario.
- Los formatos de interoperabilidad con terceros (por ejemplo, importar un backup propietario) requieren una revisión específica de licencia, procedencia y privacidad antes de aceptarse.

### Issues, PRs y diseño

- Indica en el PR si el cambio se basa en un estándar, documentación pública, la referencia TiviMate (pantalla o flujo), una idea propia o una corrección de accesibilidad. Responde también a qué paridad se aspira y qué desviaciones son intencionadas.
- El diseño de UI parte de la referencia TiviMate —composición, jerarquía, foco, movimiento— y se recrea con implementación, tokens, assets, copy y marca propios; no se calcan ficheros ni se copian capturas como assets. Medir y comparar es parte del trabajo.
- Los commits se firman con DCO (`git commit -s`). Con ello certificas que tienes derecho a aportar el trabajo bajo la licencia del proyecto.
- Cualquier material de terceros que se incorpore debe traer su licencia y aviso de atribución; si no es compatible con GPL-3.0-or-later, no se incorpora. La referencia TiviMate se consulta, no se incorpora.
- El registro de avisos y obligaciones de terceros está en [docs/compliance/third-party-notices.md](compliance/third-party-notices.md) y el registro de assets en [docs/compliance/asset-register.md](compliance/asset-register.md); el inventario de componentes vive en [docs/compliance/dependency-inventory.md](compliance/dependency-inventory.md). Antes de incorporar un asset o una dependencia, registra origen, versión, licencia, atribución y hash en el PR y actualiza el inventario y el SBOM; la lista aprobada de assets es la de [ADR-0004](adr/0004-visual-parity-and-open-assets.md) y cualquier alta fuera de ella o con licencia nueva exige decisión del owner (`DEC-03`/`GOV-03`).

## Datos, seguridad y contenido

- TiviRust no incluye ni distribuye listas, EPG, credenciales, grabaciones ni contenido.
- Las URLs de fuentes pueden contener credenciales: no deben aparecer en logs, issues, capturas, commits ni fixtures.
- Los backups y ficheros de usuario son datos sensibles. Se manipulan en local y nunca se suben al repositorio.
- El proyecto no acepta contribuciones que implementen bypass de licencias, DRM circumvention o medidas anti-tamper.

## Marca provisional

**TiviRust** es un nombre de trabajo y no una marca registrada del proyecto. Antes de una release pública se revisarán nombre, dominio, icono y paquete. El proyecto no está afiliado, patrocinado ni aprobado por Armobsoft FZE ni por los titulares de TiviMate. Cualquier referencia a terceros es nominativa y descriptiva.

## Comunicar una duda de procedencia

Si detectas material sospechoso o crees que una contribución puede violar estas reglas, no lo discutas en público con datos sensibles: usa un aviso privado en https://github.com/skttbv/TiviRust/security/advisories/new indicando `[PROCEDENCIA]` en el título o contacta con los maintainers por un canal privado.

Ante la duda, **no se mezcla**. Es más barato rehacer un módulo que asumir un riesgo legal para todo el proyecto.

## Documentos relacionados

- [TiviMate como referencia](tivimate-reference.md)
- [ADR-0005: TiviMate como referencia](adr/0005-tivimate-as-primary-reference.md)
- [ADR-0004: alta fidelidad visual y assets abiertos](adr/0004-visual-parity-and-open-assets.md)
- [CONTRIBUTING.md](../CONTRIBUTING.md)
- [Licencia GPL-3.0-or-later](../LICENSE)
- [ADR-0003: licencia](adr/0003-license.md)
