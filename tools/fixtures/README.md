# Fixtures sintéticos de TiviRust — `tools/fixtures`

Utilidades de QA de **AG-009** ([issue #19](https://github.com/skttbv/TiviRust/issues/19)) para generar, validar y referenciar datos sintéticos reproducibles: 20 escenarios de stream, una guía de 3.000 canales y 50.000 programas, y fixtures de fuentes M3U/Xtream. No contiene datos reales, listas de proveedores, credenciales ni contenido de terceros: los hosts son `.invalid`/`.test` o loopback y todo el contenido es inventado.

La guía de uso, la matriz de dispositivos, el formato de evidencia y la política de saneado están en [`docs/testing.md`](../../docs/testing.md).

## Puesta en marcha

Requisitos: Python 3.10+ con la biblioteca estándar. Solo el área `streams` necesita además `ffmpeg` y `ffprobe` en `PATH`. No se instala nada y los generadores no acceden a la red.

```bash
# Desde la raíz del repositorio
python3 tools/fixtures/generate.py all       # genera todo y luego verifica (incluye determinismo)
python3 tools/fixtures/generate.py generate  # solo genera y autovalida
python3 tools/fixtures/generate.py verify    # solo verifica salidas existentes + determinismo
python3 tools/fixtures/generate.py clean     # borra tools/fixtures/out (solo salidas generadas)
python3 tools/fixtures/generate.py list      # áreas y conteos de cabecera

python3 tools/fixtures/generate.py --help
python3 tools/fixtures/generate.py --out-root /tmp/tivirust-fixtures all
```

- **`all`** (o sin argumentos) ejecuta `generate` y después `verify`. Es la forma recomendada de comprobar determinismo y conteos desde limpio.
- **`--out-root DIR`** cambia la base de salida (por defecto `tools/fixtures/out/`). Cada área admite también `--out DIR` y `--check` por separado.
- Las salidas por defecto viven en `tools/fixtures/out/<área>/` y están ignoradas por Git. **No se versionan**: se regeneran.
- `generate.py` imprime los conteos y el `manifest_sha256` de cada área; con las tres áreas presentes escribe también `out/manifest.json` (manifiesto agregado). `verify` falla si, estando las tres áreas, el agregado falta o está obsoleto.

Cada área se puede usar sola:

```bash
python3 tools/fixtures/streams/generate.py --check
python3 tools/fixtures/guide/generate.py --check
python3 tools/fixtures/sources/generate.py --check
```

## Qué hay dentro

| Área | README | Qué aporta | Conteos de cabecera |
|---|---|---|---|
| [`streams/`](streams/README.md) | [streams/README.md](streams/README.md) | Matriz de 20 escenarios, generador con ffmpeg/ffprobe, medios sintéticos y servidor de loopback con fallos inyectados (`serve.py`) | 20 escenarios: 14 reproducibles, 4 de error, 2 de recuperación |
| [`guide/`](guide/README.md) | [guide/README.md](guide/README.md) | Generador y validador de guía/EPG con XMLTV gzip + M3U, DST, huecos, títulos largos y canales sin EPG | 3.000 canales · 50.000 programas |
| [`sources/`](sources/README.md) | [sources/README.md](sources/README.md) | Fixtures M3U válidos/inválidos, contrato Xtream sintético y verificación opcional con el parser real | 13 M3U válidos (35 canales) · 21 inválidos · 17 ficheros Xtream |

Ficheros de nivel superior:

- [`generate.py`](generate.py) — entrypoint común (wrapper de los tres generadores, validación de conteos de cabecera y manifiesto agregado).
- [`.gitignore`](.gitignore) — ignora `out/` y `__pycache__/` y re-incluye solo `sources/fixtures/m3u/**` (los fixtures pequeños y revisados), que el `.gitignore` raíz bloquea por defecto.
- [`README.md`](README.md) — este documento.

### Salidas y semillas

| Área | Semilla fija | Salidas principales en `out/<área>/` | Manifiesto |
|---|---|---|---|
| `streams` | `20261224` | `scenarios.json`, medios HLS/TS/MP4, subtítulos, `manifest.json` | `out/streams/manifest.json` |
| `guide` | `20261224` | `guide.xml.gz`, `lineup.m3u`, `manifest.json` | `out/guide/manifest.json` |
| `sources` | no aplica (sin azar; fixtures versionados) | `expected_m3u.json`, `xtream_summary.json`, `manifest.json` | `out/sources/manifest.json` |
| todas | — | `out/manifest.json` (agregado; solo tras `generate all` / `all`) | `out/manifest.json` |

Los manifiestos incluyen `schema`, `area`, `counts` y `artifacts` (`path`, `bytes`, `sha256`) y —cuando aplica— `seed`, cobertura, ventana temporal o versión de `ffmpeg`. No incluyen timestamps de generación ni rutas absolutas. Los hashes vigentes se obtienen con `verify` o leyendo los manifiestos; no se copian a mano a esta documentación.

**Detalle por área:**

- **streams** — `scenarios.json` es la matriz versionada (IDs `S01`–`S20`, unique, con protocolo, códecs, resolución, audio, subtítulos, URL de loopback, resultado esperado y modo de fallo). Las salidas de medios son clips sintéticos cortos (patrones `lavfi`, tonos y subtítulos inventados) que demuestran el formato; el README tiene recetas para alargar/loopear de cara a la sesión de 1 h de AG-002. `serve.py` sirve `out/streams/` y los endpoints de fallo deterministas en `127.0.0.1:8765` (configurable); solo se arranca a mano y nunca escucha fuera de loopback. En un emulador/TV, `127.0.0.1` es el dispositivo: hay que ejecutar `adb reverse tcp:8765 tcp:8765` en el host para que ese puerto llegue al servidor (ver `docs/testing.md` §7 y el README de streams; no probado en esta sesión).
- **guide** — `guide.xml.gz` (XMLTV 1.0 UTF-8 válido, gzip determinista) y `lineup.m3u` (3.000 entradas) se generan juntos y se cruzan por `tvg-id`. Ventana `2026-10-22T00:00:00Z`–`2026-10-29T00:00:00Z`, `reference_time` fijo `2026-10-24T18:17:00Z` y transición DST `2026-10-25T01:00:00Z`; 2.880 canales con EPG y 120 sin EPG, 717 huecos, 300 títulos largos. El dataset completo no se versiona.
- **sources** — fixtures pequeños versionados bajo `sources/fixtures/` (M3U y Xtream) y derivados deterministas en `out/sources/`. Los M3U válidos se comprueban contra el parser real `tivirust_m3u::parse` (sin modificar la crate; `verify_with_parser.py`, opcional) y los inválidos contra su `M3uErrorKind`/línea esperados. El contrato Xtream es una **propuesta sintética** para el futuro adaptador, no un estándar ni una prueba contra proveedores reales. Las limitaciones del parser actual (catch-up, pistas, VOD/series, dominios) están documentadas en su README, no se parchean aquí.

## Cómo lo consumen AG-002 y AG-004

El contrato y los comandos exactos están en [`docs/testing.md` §7](../../docs/testing.md#7-cómo-referencian-los-datasets-ag-002-y-ag-004). En resumen:

- **AG-002** (reproducción con Media3, [#2](https://github.com/skttbv/TiviRust/issues/2)): usa `out/streams/scenarios.json` y el servidor de loopback (`adb reverse tcp:8765 tcp:8765` si el reproductor está en emulador/TV); identifica cada resultado con `S01`–`S20`, la duración y el dispositivo (D01–D04 o el confirmado por el owner), y cita el `manifest_sha256` de streams. Los resultados esperados de error/recuperación son hipótesis hasta medirse. La matriz es **14 reproducibles + 6 de fallo/recuperación**: el criterio «18/20» de #2/roadmap no se alcanza contando S15–S20 como estables y está pendiente de decisión del owner (ver `docs/testing.md` §7).
- **AG-004** (guía/EPG a escala, [#3](https://github.com/skttbv/TiviRust/issues/3)): usa `out/guide/guide.xml.gz` y `out/guide/lineup.m3u`; cita `seed`, `reference_time`, ventana y `manifest_sha256`, y declara cualquier desviación respecto al `reference_time` del dataset.
- Nadie copia las salidas generadas al repo ni a los PR: se regeneran con la semilla fija y se enlazan el manifiesto, el escenario y la receta.

La matriz de dispositivos (estado `disponible` / `por confirmar` / `no disponible`), el formato de evidencia y la política de saneado están en [`docs/testing.md`](../../docs/testing.md). En esta sesión no hay TV real ni emulador Android TV; el único AVD del host es de teléfono y no cuenta como Android TV.

## Verificación y límites

Lo que sí se comprueba en escritorio:

- Generación desde limpio y repetición determinista (`--check` regenera en un directorio temporal y compara SHA-256; `verify` lo hace en todas las áreas).
- Conteos exactos: 20 escenarios, 3.000 canales, 50.000 programas, 3.000 entradas M3U.
- XML/JSON/gzip válidos, cruces M3U↔XMLTV, DST/offsets, huecos, títulos largos y canales sin EPG; `ffprobe` de los medios de streams (códecs, resolución, audio, subtítulos); política de hosts/credenciales sintéticas; parser M3U real para los fixtures de sources.
- `./scripts/check.sh` y `python3 scripts/check-docs.py` en verde.

Lo que **no** se ha verificado: reproducción con Media3, tiempos de primer frame, frames perdidos, memoria/CPU, estabilidad de una hora, zapping, D-pad/scroll, UI ni ningún comportamiento en TV real o emulador Android TV. Tampoco el futuro parser XMLTV, el adaptador Xtream ni compatibilidad con proveedores reales. Los datos son inventados y las salidas generadas no se versionan.

## Referencias

- [`docs/testing.md`](../../docs/testing.md) — guía de pruebas, inventario, matriz de dispositivos, evidencia y saneado.
- [`docs/clean-room.md`](../../docs/clean-room.md) y [`docs/development.md`](../../docs/development.md) — procedencia y entorno de desarrollo.
- [`AGENTS.md`](../../AGENTS.md) — reglas operativas; [`docs/agents/workflow.md`](../../docs/agents/workflow.md) — flujo de trabajo.
- Issue de la tarea: [#19](https://github.com/skttbv/TiviRust/issues/19) (AG-009).
