# Clean-room y procedencia

**Regla de oro:** si no puedes explicar de dónde salió una línea, un icono o un texto, no entra en TiviRust.

TiviRust es una implementación independiente inspirada en ideas y flujos de producto del sector. **No es un port, una traducción ni una obra derivada** de TiviMate ni de ningún otro cliente. La inspiración funcional es legítima; copiar la expresión —código, recursos, textos, diseño o secretos— no lo es.

Este documento aplica a código, tests, fixtures, documentación, diseños, issues, PRs, capturas y conversaciones del proyecto.

## Qué se puede usar

- **Estándares y documentación pública:** M3U/M3U8, XMLTV, HLS, MPEG-TS, DASH, documentación pública de APIs de proveedores, documentación de Android, Media3, Rust y librerías conformes.
- **Idea funcional y comportamiento observable:** que una guía muestre días, que el mando navegue por filas, que exista favoritos o búsqueda. Las ideas y los flujos no son expresión.
- **Diseño y redacción propios:** iconos, textos, traducciones, tipografía, paleta, layouts, nombres internos, pruebas y documentación creados por el equipo.
- **Alta fidelidad visual con expresión propia:** composición, densidad, foco, movimiento y QA visual pueden inspirarse en la experiencia de producto; los archivos, assets, textos, iconos, fuentes y layouts concretos deben ser propios (véase [ADR-0004](adr/0004-visual-parity-and-open-assets.md) y [visual-spec.md](visual-spec.md)).
- **Datos sintéticos:** listas, canales, programas, cuentas y URLs inventadas, preferentemente con dominios `.invalid` o `.test`.
- **Pruebas de caja negra** sobre el producto observable y acuerdos de interoperabilidad revisados, sin examinar código ni recursos propietarios.

## Qué está prohibido

- **Código o pseudocódigo ajeno:** smali, dex, bytecode, código descompilado, decompilado, reconstruido o traducido; también «reescrituras» generadas a partir de él.
- **Recursos ajenos:** iconos, ilustraciones, fuentes, sonidos, vídeos, traducciones, strings, textos legales, bases de datos, esquemas o layouts copiados.
- **Ingeniería inversa de expresión:** nombres internos, estructura, árbol de recursos, consultas, endpoints privados, claves o configuración extraídos de otro cliente.
- **Bypasses o secretos:** licencias, firmas, certificados fabricados, anti-tamper, claves de Firebase/Play/Billing/Trakt/OpenSubtitles o credenciales de cualquier servicio.
- **Marca y apariencia:** logo, icono, nombre de paquete, fuentes o una UI indistinguible o píxel a píxel de TiviMate. «TiviMate» solo puede mencionarse de forma descriptiva y veraz, sin sugerir afiliación.
- **Datos reales:** listas, credenciales, grabaciones, backups `.tmb`, logs, capturas con datos personales o cualquier contenido del usuario.
- **Material de dudosa procedencia:** código copiado de foros, gists, repositorios sin licencia compatible o generado a partir de material propietario.

**La herramienta no cambia la procedencia.** Si un asistente de IA, un script o un colaborador transforman código o recursos propietarios en un supuesto «código original», el resultado sigue siendo material derivado y no es aceptable.

## Cómo se trabaja

### Especificación antes que implementación

- Las funcionalidades se especifican a partir de estándares, documentación pública, necesidades de usuario y comportamiento observable legítimo.
- La especificación no incluye smali, nombres internos, recursos extraídos, capturas de implementación ajena ni detalles no públicos de otro cliente.
- Los estándares abiertos se citan; lo que no esté claro se prueba con fixtures sintéticos.

### Implementación independiente

- Cada contribución debe ser original o compatible con GPL-3.0-or-later y con su procedencia documentada.
- Si has tenido acceso a código, recursos, bases de datos o material de ingeniería inversa de otro cliente IPTV, **no contribuyas a las áreas afectadas** sin hablarlo antes con los maintainers.
- No pegues en issues, PRs o chats material propietario ni enlaces a dumps. Describe el comportamiento o el estándar, no la implementación ajena.
- Los revisores pueden rechazar una contribución cuya procedencia no sea demostrable, aunque funcione.

### Fixtures y pruebas

- Todo fixture es sintético, mínimo y revisable; nada de listas reales, URLs con credenciales ni cuentas de proveedores.
- No se hacen llamadas a servicios reales en tests ni CI.
- Las capturas que se publiquen usan datos inventados y no muestran rutas, tokens ni nombres de usuario.
- Los formatos de interoperabilidad con terceros (por ejemplo, importar un backup propietario) requieren una revisión específica de licencia, procedencia y privacidad antes de aceptarse.

### Issues, PRs y diseño

- Indica en el PR si el cambio se basa en un estándar, documentación pública, una idea propia o una corrección de accesibilidad. Si hay dudas, pregunta antes de escribir código.
- Los commits se firman con DCO (`git commit -s`). Con ello certificas que tienes derecho a aportar el trabajo bajo la licencia del proyecto.
- Cualquier material de terceros debe traer su licencia y aviso de atribución; si no es compatible con GPL-3.0-or-later, no se incorpora.
- El diseño de UI parte de principios propios (10-foot, D-pad, claridad), no de calcar pantallas ajenas.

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

- [CONTRIBUTING.md](../CONTRIBUTING.md)
- [Licencia GPL-3.0-or-later](../LICENSE)
- [ADR-0003: licencia](adr/0003-license.md)
