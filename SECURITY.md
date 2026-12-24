# Política de seguridad

TiviRust todavía está en Fase 0 y **no tiene releases ni app instalable**. Esta política se aplica al código y a la infraestructura del repositorio, y se actualizará cuando exista una versión distribuible.

## Versiones soportadas

| Versión | Soportada |
|---|---|
| `main` (desarrollo) | Sí, con las limitaciones propias de código en construcción |
| Releases publicadas | Aún no existen |

## Cómo reportar una vulnerabilidad

**No abras un issue público ni publiques detalles explotables.**

Usa el aviso privado de GitHub: [Security → Report a vulnerability](https://github.com/skttbv/TiviRust/security/advisories/new). Es el canal privado que solo ven los maintainers. Si no estuviera disponible, contacta con [@skttbv](https://github.com/skttbv) por una vía privada de GitHub sin incluir detalles sensibles en un mensaje público.

Incluye, en la medida de lo posible:

- componente, commit o versión afectada;
- impacto y escenario de explotación;
- pasos mínimos para reproducirlo, con datos **sintéticos**;
- prueba de concepto o parche sugerido, si lo tienes;
- cualquier límite de divulgación o crédito que quieras solicitar.

No adjuntes listas reales, credenciales, tokens, URLs de suscripción, datos de usuarios ni contenido de terceros. Si has encontrado una credencial expuesta, cámbiala primero y describe el hallazgo sin publicarla.

## Qué esperar

- No hay un SLA formal ni recompensa económica. El maintainer hará lo posible por acusar recibo y coordinar una solución.
- Confirmaremos el alcance, pediremos aclaraciones si hacen falta y acordaremos un plazo razonable de divulgación antes de publicar.
- Si lo pides, te acreditaremos en el aviso; si prefieres anonimato, lo respetaremos.
- Los avisos se publicarán en GitHub Security Advisories cuando el problema esté mitigado o resuelto.

## Alcance

**Dentro del alcance:**

- código Rust del repositorio: parsers, futuros clientes de red, almacenamiento, lógica de dominio;
- futura app Android, host Kotlin, integración FFI y pipeline de build/release;
- manipulación de credenciales, backups y datos locales;
- vulnerabilidades en dependencias que afecten al proyecto;
- configuraciones de CI o supply chain del repositorio.

**Fuera del alcance:**

- servicios, listas, EPG o contenido de terceros que el usuario decida usar;
- ataques que requieran acceso físico al dispositivo o a una cuenta ya comprometida sin impacto adicional en TiviRust;
- ingeniería social, spam o denuncias de contenido, que deben dirigirse a los proveedores correspondientes;
- pruebas destructivas sobre datos o dispositivos ajenos sin autorización.

## Prácticas del proyecto

- Los fixtures y tests son sintéticos; no se usan credenciales reales ni llamadas a servicios externos.
- Las URLs de proveedores pueden contener credenciales y se tratan como secretas en logs, errores y capturas.
- Las dependencias se revisan por licencia, mantenimiento y vulnerabilidades; antes de una release se generará SBOM.
- Los secretos se guardan fuera del repositorio. Si se filtra uno, se rota de inmediato y se avisa en privado.
- Las decisiones de cifrado, almacenamiento y red quedarán documentadas en ADRs y cubiertas por pruebas.

## Investigación de seguridad responsable

Aceptamos investigación de buena fe que respete la privacidad, no acceda a datos de otras personas, no interrumpa servicios ni destruya información, y nos dé un tiempo razonable para corregir antes de divulgar. No tomaremos represalias por informes hechos de buena fe siguiendo esta política. Esta declaración no autoriza pruebas contra sistemas ajenos a TiviRust.

## Conducta y procedencia

Este canal es para vulnerabilidades técnicas. Para incidentes de conducta o dudas de procedencia, usa el mismo aviso privado indicando `[CONDUCTA]` o `[PROCEDENCIA]` en el título, según se describe en [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) y [docs/clean-room.md](docs/clean-room.md).
