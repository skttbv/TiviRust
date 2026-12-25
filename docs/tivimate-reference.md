# TiviMate como referencia

**Estado:** guía operativa · **Última revisión:** 2026-12-24

**Decisión:** [ADR-0005](adr/0005-tivimate-as-primary-reference.md) · **Procedencia:** [clean-room.md](clean-room.md) · **Guía visual:** [visual-spec.md](visual-spec.md)

## 1. Norte

**TiviMate es la referencia principal y la inspiración de producto de TiviRust.** El objetivo es una reescritura casi 1:1 en Rust (Rust-first, no Rust-only) de su funcionalidad y su experiencia: cobertura equivalente de pantallas, flujos, estados, navegación D-pad, densidad, foco, movimiento y comportamiento, salvo las exclusiones de alcance acordadas. La expresión —código Rust, tokens, assets, textos y marca— es propia.

- **La referencia se consulta; no se adivina.** Antes de especificar, diseñar o implementar una pantalla, un flujo o una regla, mira TiviMate: la app, su material de trabajo (APK mod y decompilados), capturas de referencia y documentación pública.
- **La referencia informa; no se copia.** El APK mod y sus decompilados están disponibles para consulta. No se copian código, assets, textos, iconos, fuentes, layouts, animaciones, bases de datos, claves, secretos ni marca.
- **La paridad es el punto de partida.** Dentro del alcance y de la arquitectura aprobada, sigue el comportamiento y el acabado de TiviMate. Las diferencias deben ser intencionadas y quedar registradas: marca y expresión propias, licencias, alcance, plataforma, accesibilidad, rendimiento o decisión del owner.
- **Casi 1:1 no es «pixel diff» cero.** El criterio es funcional y perceptual (a distancia de sofá y con D-pad), no una comparación binaria de píxeles. Un parecido alto es el objetivo; las diferencias no explicadas se registran y justifican.

**Fuera del objetivo:** cuenta, activación, billing, nube, Google Drive, publicidad, telemetría, anti-tamper, bypass de licencias/Premium y DRM circumvention. La shell de UI quedó decidida para Fase 1 en [ADR-0002](adr/0002-ui-shell-spike.md) (revisión ola 2, 2026-12-25: Compose for TV, con validación en TV real pendiente); la referencia no la decide.

**Fuente de referencia de producto:** TiviMate y su material de trabajo. Patina y otros clientes no se usan como base ni como referencia de paridad.

## 2. Fuentes permitidas

| Fuente | Para qué sirve | Límite |
|---|---|---|
| App TiviMate en dispositivo o emulador | Observar flujos, foco, estados, ajustes, tiempos y comportamiento real | Usa datos sintéticos; no uses la cuenta ni datos reales del owner |
| APK mod y árbol decompilado de referencia | Leer implementación y recursos para entender funciones, pantallas, estados, defaults, límites, medidas, colores, timing, formatos y casos borde | Es material de consulta, no base que se copie, redistribuya o incluya en el build |
| Capturas de referencia: públicas, del material de referencia o tomadas por el equipo | Comparar composición, densidad, foco, movimiento y estados | No son assets del producto ni se versionan en `docs/` |
| Documentación pública, ayuda, ficha de tienda, vídeos y reseñas | Inventario de funciones, vocabulario de producto y expectativas de usuarios | No sustituye a la app, al APK ni a los decompilados cuando el detalle importa |

El material de referencia incluye smali/dex, Java/Kotlin descompilado, manifiesto, recursos, valores, layouts, animaciones y datos de referencia. Se puede consultar para obtener información; el APK y sus ficheros no se versionan en Git ni se incorporan al APK de TiviRust. No fijes otra versión de referencia por tu cuenta.

**Referencia vigente (a 2026-12-24):** TiviMate 6.0.0. La ruta local autorizada en el proyecto es **`local/reference/tivimate/`** (ignorada por Git; no forma parte del producto). Si no está disponible en tu workspace, pídelo al owner. Si se actualiza la referencia, se revisa esta ruta y la paridad afectada.

### Ruta local autorizada

Desde la raíz de TiviRust, todo el material autorizado en disco está bajo `local/reference/tivimate/`:

| Ruta | Contenido |
|---|---|
| `apk/tvmate-6.0.0-mod.apk` | APK mod 6.0.0 |
| `decompiled/smali_orig/` | smali original de TiviMate 6.0.0 |
| `decompiled/resources/` | 119 recursos XML descifrados |
| `decompiled/strings.tsv` | cadenas extraídas de referencia |
| `decompiled/dec_res_manifest.tsv` | manifiesto de recursos descifrados |
| `screenshots/ui/` | 8 capturas de UI, ajustes y reproducción |
| `screenshots/verify/` | 15 capturas de la verificación de la app |

El manifiesto de enlaces y orígenes, con el hash del APK, está en `local/reference/tivimate/README.md`. La app instalada se observa en el dispositivo o emulador del owner; pídele acceso. La ruta local no se versiona ni se copia a `docs/`; para añadir capturas, usa `local/reference/tivimate/screenshots/`.

**Siguen fuera del clean-room:** los informes internos y análisis de costes del owner, incluido el informe de costes. No los leas: son material interno, no especificación. No copies su contenido y no los enlaces en docs públicas. Tampoco uses credenciales, cuentas ni datos reales de TiviMate.

## 3. Qué puedes obtener y qué no puedes copiar

De la referencia se puede obtener información sobre: mapa de pantallas y flujos, navegación D-pad y memoria de foco, estados de carga/vacío/error, ajustes y defaults, opciones de menú, reglas de negocio, formatos, límites, casos borde, medidas, paleta, tipografía, timing y significado del copy.

No copies:

- **Código:** bloques de smali, dex, bytecode o Java/Kotlin descompilado, ni una traducción literal con la misma estructura de código, nombres y comentarios. Reimplementa la lógica en Rust idiomático, con nombres y organización propios.
- **Assets:** iconos, ilustraciones, fuentes, sonidos, drawables, archivos de animación o layouts incorporados desde el APK o copiados de capturas. Usa Phosphor, Roboto, Noto o Material Symbols según [ADR-0004](adr/0004-visual-parity-and-open-assets.md), o assets propios.
- **Textos:** cadenas, traducciones, textos legales, descripciones y mensajes copiados de los recursos. Redacta copy propio que conserve el significado y la jerarquía; son inevitables términos funcionales genéricos como «Guía», «Ajustes» o «Buscar».
- **Marca:** «TiviMate» como nombre de producto, logo, icono de app, paquete, banner o trade dress; tampoco recursos de Patina u otro cliente.
- **Secretos y datos:** claves, certificados, tokens, credenciales, endpoints privados ligados a cuentas, bases de datos personales o cualquier dato de usuario.
- **Pruebas ajenas:** fixtures, listas, EPG o capturas con datos reales; los nuestros son sintéticos.

**Formatos y datos:** puedes estudiar esquemas, formatos, catálogos y endpoints no ligados a una cuenta para reproducir comportamiento e interoperabilidad; no copies volcados, bases de datos ni datos de usuario.

**Medir no es copiar.** Puedes leer valores de recursos y medir capturas para fijar tu propia paleta, dimensiones, radios, densidades y timings; el objetivo es un sistema de tokens propio que se perciba equivalente (pueden coincidir valores como hex, dp o ms; no se vuelcan `colors.xml`, `dimens.xml` ni drawables). No se pegan bloques de código, ficheros de recursos, XML ni cadenas ajenas en el repositorio, el PR ni los tests; las capturas de referencia sí pueden adjuntarse al PR para comparar.

## 4. Procedimiento de trabajo

1. **Localiza la referencia.** Identifica la pantalla, el flujo o la regla en la app y en el material de referencia. Si no tienes acceso al APK mod, a los decompilados o a una captura, pídelo al owner; no rellenes con invenciones.
2. **Consulta antes de planificar.** Observa el comportamiento, prueba la app con datos sintéticos si es posible y revisa el material de referencia cuando haga falta. Separa hechos observados de inferencias.
3. **Deja notas propias en la tarea.** Resume en la issue/PR: pantalla o flujo, fuente consultada, comportamiento, estados, medidas y paridad esperada. No pegues volcados de smali/Java, ficheros de recursos ni cadenas; las capturas de referencia sí pueden adjuntarse al PR.
4. **Planifica la paridad.** Incluye en el plan los criterios funcionales y visuales que vas a igualar y las desviaciones intencionadas. Si una diferencia es de alcance, arquitectura o marca, la decide el owner (con ADR si aplica).
5. **Implementa con expresión propia.** Reimplementa en Rust y en la shell de UI elegida; escribe tests y fixtures sintéticos. La composición y la estructura de pantalla pueden ser equivalentes; la estructura del código, los nombres y los comentarios son propios.
6. **Compara antes de cerrar.** Contrasta comportamiento y acabado con TiviMate (app o capturas de referencia) en la medida de lo posible: foco, recorridos, estados, textos largos, RTL, 1080p/4K. Registra la evidencia y las diferencias.
7. **Revisión independiente.** El revisor verifica que la paridad prometida se cumple, que las desviaciones están justificadas y que no se ha colado expresión ajena.

**Si no hay dispositivo:** consulta el APK mod, los decompilados y las capturas; declara que no has verificado el comportamiento en TV. Un emulador no equivale a una TV real. No declares paridad visual completa sin una comparación real.

## 5. Criterios de paridad

Una tarea de producto, UX, visual, datos o comportamiento está alineada con TiviMate cuando:

- cubre las mismas pantallas, acciones, estados y datos que la referencia dentro del alcance;
- reproduce recorridos D-pad, foco inicial, memoria de foco, Back/Menu y el comportamiento de los estados de carga, vacío y error;
- acerca a distancia de sofá la jerarquía, composición, densidad, espaciado, tipografía, paleta, foco, movimiento y calidad de acabado;
- conserva defaults y reglas de negocio, incluidos los casos límite observados, salvo decisión contraria del owner;
- las diferencias son intencionadas (marca y assets propios, copy propio, fuentes abiertas, exclusiones de alcance, restricciones de Android/Media3, accesibilidad, rendimiento o decisión del owner) y están registradas.

El QA visual se describe en [visual-spec.md](visual-spec.md). Usa capturas de TiviRust con datos sintéticos para la evidencia publicada. Las capturas de TiviMate pueden guardarse en `local/reference/tivimate/screenshots/` (ignorado por Git) o adjuntarse al PR como referencia, pero no se incorporan al producto ni a `docs/`.

## 6. Evidencia que se pide

En la issue/PR, y en el handoff cuando aplique:

- **Referencia consultada:** pantalla, flujo o regla; y fuente (app, APK mod, decompilado, captura pública o propia).
- **Qué se ha reproducido:** comportamiento, estados, foco, medidas o acabado.
- **Desviaciones intencionadas:** cuáles y por qué. Si no hay: «ninguna conocida».
- **Verificación:** pruebas ejecutadas, dispositivo o emulador, resolución, datos sintéticos y comparación lado a lado. Lo no verificado se declara.
- **Procedencia:** confirmación de que no se han pegado código, recursos, textos ni capturas ajenas como assets y de que no se han leído informes internos.

Cuando la tarea sea solo de infraestructura, documentación o CI, indica «no aplica» si no hay paridad que evaluar.

## 7. Errores frecuentes

- **No consultar TiviMate** y diseñar «a ciegas»: se aparta del objetivo y produce diferencias no justificadas.
- **Leer solo el código** y olvidar el comportamiento visible: foco, movimiento, estados y accesibilidad también son producto.
- **Copiar la referencia** en código, textos o assets: deja de ser una reimplementación propia.
- **Leer informes internos o análisis de costes** como atajo: siguen fuera del clean-room y no se leen.
- **Declarar paridad** sin comparación registrada o sin TV real cuando la tarea lo exige.
