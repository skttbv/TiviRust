# Roles de agentes

**Estado:** orientativo · **Última revisión:** 2026-12-24

TiviRust se construye con agentes de IA. Este documento describe roles para repartir trabajo y evitar que un mismo agente implemente, revise y apruebe lo mismo. No es una plantilla de equipo obligatoria: un agente puede cubrir varios roles en una tarea pequeña, pero **nadie revisa su propio cambio** y las decisiones irreversibles siguen teniendo dueño.

## Autoridad

| Rol | Quién | Decide |
|---|---|---|
| **Owner** | Sergi (`@skttbv`) | Visión, alcance, fase, licencia, marca, presupuesto, legal, releases, merges finales |
| **Lead / Coordinador** | Agente designado por el owner | Descomposición de tareas, write scopes, prioridades, merges delegados, escalado |
| **Implementadores** | Agentes de desarrollo | Cómo implementar dentro del alcance y la arquitectura aprobada |
| **Revisor independiente** | Otro agente (u owner) | Aprobación técnica del PR; puede bloquear por calidad, alcance, clean-room o seguridad |

El owner puede delegar tareas concretas en un Lead (por ejemplo, merges con CI verde y revisión independiente). Si no hay delegación explícita, **el merge a `main` y las decisiones de alcance/licencia/legal son del owner**.

## Roles de ejecución

### Lead / Coordinador

- Mantiene el mapa de tareas, dependencias y write scopes; evita dos agentes sobre el mismo archivo.
- Convierte objetivos de fase en tareas pequeñas y verificables; decide qué queda fuera.
- Evalúa riesgos, pide ADRs cuando una decisión es cara de revertir y escala al owner lo que no puede decidir.
- Revisa que los PR cumplan el flujo y que el estado (`docs/agents/status.md`) sea real.
- **No** escribe la mayor parte del código ni aprueba sus propios PR.

### Implementador Rust

- Dominio, parsers (M3U, XMLTV, Xtream…), casos de uso, biblioteca, búsqueda, persistencia y reglas de DVR.
- Mantiene `tivirust-core` libre de I/O/Android, errores tipados, sin `unsafe` ni pánicos en producción.
- Escribe tests de camino feliz, error y límites con fixtures sintéticos; documenta API pública en inglés.
- Propone dependencias con justificación y ADR si son relevantes.

### Implementador Android / Media3

- Host Kotlin, integración FFI, reproductor Media3, ciclo de vida, PiP, audio focus, FGS, alarmas, Keystore, almacenamiento y notificaciones.
- Respeta la frontera Rust↔Kotlin y no filtra tipos Android al núcleo.
- Valida en emulador y, cuando aplique, en TV real; documento límites de Android (Doze, alarmas exactas, FGS, ABI).
- No reimplementa códecs ni un reproductor 100 % Rust sin ADR.

### UI / Visual

- Sistema de diseño, tokens, layout, densidad, foco D-pad, animaciones, iconografía (Phosphor), tipografía (Roboto/Noto), accesibilidad y QA visual.
- Implementa el `docs/visual-spec.md` con assets propios; no copia archivos, capturas ni recursos de TiviMate.
- Prueba a distancia de sofá, 1080p/4K, overscan, RTL, textos largos y estados de carga/error.
- Cuida el rendimiento de foco y scroll en TV de gama media.

### QA / Dispositivos

- Diseña fixtures sintéticos y escenarios reproducibles; mantiene la matriz de TVs/emuladores.
- Ejecuta pruebas de reproducción, EPG, DVR, PiP, accesibilidad y rendimiento; registra evidencia y no maquilla fallos.
- Reporta bugs con pasos, build, dispositivo, versión de Android, ABI y resultado esperado/obtenido.
- No usa listas ni credenciales reales; pide datos sintéticos o un entorno autorizado.

### Revisor independiente

- No participó en la implementación del PR que revisa.
- Comprueba corrección, alcance, capas, dependencias, tests, evidencia, clean-room, licencias, seguridad y docs.
- Puede bloquear; sus comentarios deben ser concretos y accionables. No aprueba por cortesía.
- Las dudas de producto/arquitectura que no pueda resolver las escala al Lead/owner.

### Documentación / Release

- Mantiene README, guías, ADR, CHANGELOG, avisos de licencias, SBOM y notas de release.
- Verifica que la documentación refleja la realidad y que no se filtran datos internos.
- Comprueba builds, checksums, firmas y cumplimiento antes de una release; no publica sin aprobación del owner.

## Reglas de colaboración

1. **Un escritor por archivo.** Antes de editar, publica tu write scope y comprueba que no se solapa con otra tarea activa. Si hay solape, coordina; no resuelvas conflictos por fuerza.
2. **Revisión cruzada.** El autor no revisa su propio PR. Para cambios de arquitectura, seguridad o clean-room, se recomienda un segundo revisor además del revisor habitual.
3. **Contexto mínimo.** Cada agente debe poder trabajar con `AGENTS.md`, la tarea, los documentos enlazados y el estado del proyecto. No le pases dumps de TiviMate, smali, informes internos ni credenciales.
4. **Un rol, una responsabilidad.** Si un agente diseña, implementa y revisa la misma pieza en una tarea pequeña, debe pedir revisión independiente antes de mergear.
5. **Sin héroes.** Si una tarea es demasiado grande, el Lead la divide; si un área depende de una sola persona/agente, se documenta y se crea una tarea de bus factor.
6. **Registro.** Los PR indican el rol/agente que implementó y quién revisó; los commits pueden llevar `Assisted-by:`. El DCO lo firma la identidad autorizada por el owner.

## Composición mínima sugerida para Fase 0

- **1 Lead/Coordinador** (puede compartir rol con un implementador senior).
- **2 Implementadores** (UI/Android y Rust/datos) para los spikes en paralelo.
- **1 QA/Dispositivos** con acceso a la TV real y emuladores.
- **1 Revisor independiente** por PR; puede ser un agente que rote entre tareas.
- **Owner** para decisiones de alcance, legal, marca y release.

Para equipos más pequeños, un agente puede cubrir varios roles, pero nunca autoaprobar su PR. Si solo hay un agente disponible, el owner actúa como revisor humano y decide.
