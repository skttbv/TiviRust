# Guía/EPG sintética de referencia (AG-009)

Dataset y validador deterministas de guía/EPG para el futuro parser de EPG de
**AG-004 (issue #3)**. Genera **exactamente 3.000 canales y 50.000 programas**,
con zonas horarias y un cambio de hora real, títulos largos, huecos, canales sin
EPG y programas pasados, actuales y futuros respecto a una hora de referencia
fija.

Todo el contenido es inventado. No hay EPG de ningún proveedor, marcas reales,
credenciales ni peticiones de red. Las URLs usan exclusivamente dominios
`.invalid`. El dataset grande **no se versiona**: vive en
`tools/fixtures/out/guide/`, que está ignorado por Git; solo se versionan el
generador, este README y la evidencia local del worktree.

## Ficheros

| Ruta | Papel |
|---|---|
| [`generate.py`](generate.py) | Generador + validador + comprobación de determinismo. Python 3.10+ stdlib. |
| `README.md` | Este documento. |
| `tools/fixtures/out/guide/guide.xml.gz` | XMLTV 1.0 en UTF-8, gzip reproducible. Generado, ignorado. |
| `tools/fixtures/out/guide/lineup.m3u` | Lista M3U extendida de 3.000 entradas. Generada, ignorada. |
| `tools/fixtures/out/guide/manifest.json` | Manifiesto con conteos, cobertura, ventana, DST y hashes. Generado, ignorado. |

El wrapper común [`tools/fixtures/generate.py`](../generate.py) invoca este
script con `--out DIR` y, para verificar, con `--check`; su CLI es compatible.
La guía también se puede generar y verificar por separado, que es lo
recomendado al trabajar solo en esta área.

## Comandos

Desde la raíz del repositorio:

```bash
# Generar en tools/fixtures/out/guide y autovalidar
python3 tools/fixtures/guide/generate.py

# Validar lo existente y demostrar determinismo (no reescribe el directorio)
python3 tools/fixtures/guide/generate.py --check

# Generar o verificar en otro directorio
python3 tools/fixtures/guide/generate.py --out /tmp/tivirust-guide
python3 tools/fixtures/guide/generate.py --check --out /tmp/tivirust-guide

# Regeneración desde limpio (borra solo la salida ignorada de la guía)
rm -rf tools/fixtures/out/guide && python3 tools/fixtures/guide/generate.py
```

- `--out DIR` es relativo al directorio actual; si se omite, se usa
  `tools/fixtures/out/guide` resuelto desde la ubicación de `generate.py`.
- Sin `--check`, el script escribe los tres artefactos, construye el manifiesto
  a partir de los datos ya parseados y se autovalida.
- Con `--check`, el script valida lo existente, **regenera en un directorio
  temporal** y compara byte a byte los tres ficheros. No reescribe `--out`; la
  comprobación también falla si cambia el `mtime` o el hash de la salida.
- Código de salida `0` si todo pasa; `1` con `FAIL: ...` en stderr si algo falla.
- No hace falta instalar nada, ni `pip`, ni `cargo`, ni `xmllint`. No se accede
  a la red ni al reloj local.

## Diseño del dataset

### Semilla y determinismo

- Semilla fija **`20261224`** (`SEED`). No se usa `random`, ni el reloj, ni la
  zona horaria del sistema, ni el locale, ni variables de entorno. Las
  decisiones son fórmulas sobre el índice del canal y el ordinal del programa
  (p. ej. `(channel_index * 47 + SEED) % (L - quota + 1)`); la semilla está
  embebida en esas fórmulas.
- El orden de canales y programas es determinista: `guide-0001`..`guide-3000`
  y, dentro de cada canal, por instante de inicio ascendente.
- `guide.xml.gz` se comprime con `gzip.compress(..., compresslevel=9, mtime=0)`:
  cabecera gzip con `mtime=0`, flags `0` (sin `FNAME`, `FEXTRA`, `FCOMMENT` ni
  `FHCRC`) y SO `255`. `inspect_gzip` comprueba esos bytes, el CRC32, el
  `ISIZE` y que el contenido descomprimido sea UTF-8 válido.
- El manifiesto se serializa con claves ordenadas, UTF-8, `\n` y sin marcas de
  tiempo de generación, rutas absolutas ni nombres de ficheros temporales.
- El contenido no depende de `--out`: generar en dos directorios distintos
  produce los mismos bytes. La evidencia local incluye dos generaciones y la
  comparación `cmp`/SHA-256.
- El determinismo byte a byte se ha comprobado en el mismo entorno (Python
  3.10.2, zlib 1.2.11). La descompresión es portable, pero el flujo deflate
  comprimido puede variar entre versiones de zlib; por eso el manifiesto
  publica también `uncompressed_sha256` y el XMLTV es la referencia semántica.

### Ventana temporal y hora de referencia

| Campo | Valor |
|---|---|
| `window.start` | `2026-10-22T00:00:00Z` |
| `window.stop` | `2026-10-29T00:00:00Z` |
| Duración | 7 días = 336 slots de 30 minutos (`SLOT_MINUTES = 30`) |
| `reference_time` | `2026-10-24T18:17:00Z` |
| Transición DST | `2026-10-25T01:00:00Z` |

`reference_time` no cae en un borde de slot (18:17Z queda dentro del slot
18:00–18:30Z), de modo que hay programas que lo contienen. La partición
validada es:

- **pasado**: `stop <= reference_time` → **19.054** programas;
- **actual**: `start <= reference_time < stop` → **175** programas (175 canales);
- **futuro**: `start > reference_time` → **30.771** programas.

Todos los programas duran 30 minutos, empiezan y acaban dentro de la ventana y
cumplen `start < stop` en tiempo absoluto (UTC). Los timestamps XMLTV se
escriben como hora local con **offset numérico explícito**
(`YYYYMMDDHHMMSS +HHMM`), nunca como UTC implícito ni como hora local sin
offset.

### Zonas horarias y DST

Los 3.000 canales se asignan por bloques contiguos; la zona se deduce del
índice y está documentada en el manifiesto (`coverage.zones` y `dst.zones`):

| Canales | Zona | Offset antes | Offset después | Canales con EPG |
|---|---|---|---|---:|
| `guide-0001`..`guide-2400` | `Europe/Madrid` | `+0200` (CEST) | `+0100` (CET) | 2.304 |
| `guide-2401`..`guide-2800` | `Atlantic/Canary` | `+0100` (WEST) | `+0000` (WET) | 384 |
| `guide-2801`..`guide-3000` | `UTC` | `+0000` | `+0000` | 192 |

La transición es el fin del horario de verano de la UE (último domingo de
octubre): **2026-10-25T01:00:00Z**.

- `Europe/Madrid`: `2026-10-25T03:00:00+02:00` → `2026-10-25T02:00:00+01:00`.
- `Atlantic/Canary`: `2026-10-25T02:00:00+01:00` → `2026-10-25T01:00:00+00:00`.
- `UTC`: sin cambio; siempre `+0000`.

Los offsets son constantes explícitas basadas en la regla europea; **no se usa
`zoneinfo` ni la base tzdata del sistema**, de modo que el resultado no depende
de la máquina. La ventana contiene la transición (`WINDOW_START < T < WINDOW_STOP`)
y el validador comprueba, para cada timestamp, que el offset observado es el
que corresponde al instante UTC en su zona.

Las agendas se construyen en slots UTC de 30 minutos. Para no tener ningún
programa que cruce el cambio de hora, los canales de `Europe/Madrid` y
`Atlantic/Canary` **omiten el slot UTC `00:30–01:00Z`** del 2026-10-25. Así:

- no hay programas que empiecen antes y acaben después de la transición;
- un canal con programas a ambos lados muestra offsets distintos;
- si un bloque de programas cruza ese punto, aparece un **hueco de 30 minutos**
  en UTC y la hora local retrocede (la hora `02:00–02:30` de Madrid se repite:
  primero con `+0200` y después con `+0100`, como en un cambio de hora real).

Ejemplo real del dataset (`guide-0028`, tramo alrededor de la transición):

```text
start=20261025020000 +0200  stop=20261025023000 +0200   # 00:00Z -> 00:30Z
start=20261025020000 +0100  stop=20261025023000 +0100   # 01:00Z -> 01:30Z
start=20261025023000 +0100  stop=20261025030000 +0100   # 01:30Z -> 02:00Z
```

El reloj local va de `02:30 +0200` a `02:00 +0100`; en UTC hay un hueco de
30 minutos (`00:30Z` → `01:00Z`). Un parser que ignore los offsets verá horas
repetidas; es exactamente el caso que el fixture quiere cubrir.

Cobertura DST validada:

- offsets observados antes de la transición: `+0000`, `+0100`, `+0200`;
  después: `+0000`, `+0100` (por zona, según la tabla anterior);
- **150** canales muestran los dos offsets (123 de Madrid, 27 de Canarias);
- **141** huecos de 30 min causados por el slot DST omitido;
- programas antes de la transición: 16.838 Madrid / 2.985 Canarias / 1.469 UTC;
  después: 23.161 / 3.679 / 1.868.

### Canales, grupos y canales sin EPG

- IDs `guide-0001`..`guide-3000`; `tvg-id` en M3U y `id` en XMLTV coinciden.
- Nombre inventado `Canal <palabra> NNNN` (palabras con tildes, eñes y
  diéresis: `Ámbar`, `Cigüeña`, `Xilófono`, ...). Los 3.000 nombres son
  únicos; el número final garantiza la unicidad.
- 12 grupos sintéticos (`Cine`, `Series`, `Documentales`, `Infantil`,
  `Música`, `Deportes`, `Cultura`, `Viajes`, `Cocina`, `Naturaleza`,
  `Historia`, `Ciencia`), asignados cíclicamente: **250 canales por grupo**.
  El grupo M3U de cada canal es también la `<category>` de todos sus programas.
- **120 canales sin EPG**: todos los índices divisibles por 25
  (`guide-0025`, `guide-0050`, ..., `guide-3000`), repartidos 96 Madrid /
  16 Canarias / 8 UTC. La lista completa está en
  `coverage.channels_without_epg.ids`. Los otros **2.880** tienen EPG.
- Logos en `https://logos.guide.invalid/guide-NNNN.png` y streams en
  `https://streams.guide.invalid/live/guide-NNNN/index.m3u8`; el mismo logo
  aparece como `<icon src="...">` en XMLTV y como `tvg-logo` en M3U.
- Política de hosts validada: solo `https`, sin usuario/contraseña, sin puerto
  explícito, sin IP literal y con host bajo `.invalid` o `.test`. En este
  dataset solo se usan `*.guide.invalid` y `fixtures.tivirust.invalid`.

### Reparto exacto de los 50.000 programas

No es un número aproximado ni un recorte posterior:

1. Los 2.880 canales con EPG reciben una cuota base
   `10 + (ordinal_epg % 11)`; la suma base es **43.191**.
2. Quedan **6.809** programas. Se reparten de uno en uno en orden
   round-robin con paso **37** sobre los 2.880 canales (37 es coprimo con
   2.880): dos pasadas completas (5.760) más 1.049 extras.
3. `sum(quotas) == 50_000` se comprueba con una aserción antes de construir
   nada. `build_programmes` falla si el ordinal final no es 50.000, y el
   validador recalcula el total desde el XMLTV y lo compara con el contrato
   `EXPECTED_COUNTS`.

Resultado: cuotas por canal con EPG de **12 a 23** programas (media 17,36,
mediana 17); sobre los 3.000 canales, mínimo 0 (sin EPG), máximo 23, mediana
17, media 16,67. Histograma de canales con EPG por nº de programas:

```text
12:166  13:261  14:264  15:263  16:261  17:261
18:262  19:262  20:262  21:263  22:261  23:94    (suma 2.880; programas 50.000)
```

### Agenda, huecos y días sin programas

- Cada canal con EPG tiene un bloque contiguo de `quota` slots elegidos entre
  los slots elegibles de su zona (336 en UTC; 335 en las zonas con DST).
- El inicio del bloque es `(channel_index * 47 + SEED) % (L - quota + 1)` si
  el canal no está partido, o `(channel_index * 47 + SEED) % (L - quota - 6 + 1)`
  si lo está; `L` es el número de slots elegibles.
- **Cada 5.º canal con EPG** (ordinal 0, 5, 10, ...; 576 canales) se parte en
  dos bloques separados por **6 slots elegibles vacíos** (3 h). Al cruzar el
  slot DST omitido, el hueco pasa de 180 a 210 minutos (9 casos).
- Huecos totales: **717** = **576** intencionados (567 de 180 min + 9 de
  210 min) + **141** por el slot DST omitido (30 min). Afectan a **686**
  canales. Los programas contiguos no tienen hueco (`start == stop` anterior).
- Además hay **días sin programas**: cada canal con EPG tiene programas en
  solo 1 o 2 de los 7 días UTC de la ventana; `empty_channel_days` suma
  **16.334** días-canal vacíos, con mínimo **5** y máximo **6** por canal.
- No hay solapes: por canal, cada programa empieza en o después del `stop` del
  anterior, comparando instantes UTC con sus offsets.

### Títulos, descripciones y escapado XML

- Títulos cortos inventados (< 120 caracteres) a partir de listas propias
  (`Cuadernos`, `Crónicas`, ... + `del litoral imaginario`, ...), con variantes
  `— TnEm`, `Especial:`, `· edición sintética`, `& otras historias`.
- **300 títulos largos** (≥ 120 caracteres), en las posiciones
  `(k * 50_000) // 300` para `k = 0..299`, repartidas por todo el dataset. Se
  ciclan 4 plantillas: longitudes **195–241**; **150** superan los 200
  caracteres. Todos incluyen tildes/eñes/diéresis, comillas rectas `"`,
  `&`, `<...>`, rayas `—` y comillas angulares; 75 incluyen apóstrofo `'`.
  Caracteres especiales contados sobre los títulos parseados: `&` 300,
  `"` 300, `<`+`>` 300, `—` 300, diacríticos 300, `'` 75.
- Los títulos largos son únicos; sus claves `canal@inicio_UTC` están en
  `coverage.long_titles.programme_keys` para que los tests puedan localizarlos
  sin recorrer el XML a ciegas.
- Cada programa tiene `<desc lang="es">` inventada (con su número de ficha) y
  `<category lang="es">` igual al grupo del canal. Los textos incluyen `&`,
  comillas, tildes y signos; se escapan `&`, `<`, `>`, `"` y `'` como entidades
  XML (`&amp;`, `&lt;`, `&gt;`, `&quot;`, `&apos;`) tanto en texto como en
  atributos. El validador rechaza caracteres de control inválidos en XML 1.0 y
  comprueba que el texto parseado no contiene entidades literales
  (`&amp;` etc.), lo que detectaría un doble escapado.
- No se añade atributo `id` a `<programme>`: la unicidad es por
  `(channel, start)` y se valida además que no haya duplicados de esa clave,
  ni de `channel` desconocidos, ni de `start >= stop`.

### XMLTV

Estructura fija y estrecha (el validador rechaza elementos o atributos
inesperados):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE tv SYSTEM "xmltv.dtd">
<tv generator-info-name="TiviRust AG-009 synthetic guide fixture"
    generator-info-url="https://fixtures.tivirust.invalid/guide"
    source-info-name="Synthetic guide fixture (invented data)" source-info-language="es">
  <channel id="guide-0001">
    <display-name lang="es">Canal Ámbar 0001</display-name>
    <icon src="https://logos.guide.invalid/guide-0001.png"/>
  </channel>
  <!-- 2.999 canales más, en orden guide-0002..guide-3000 -->
  <programme start="20261026133000 +0100" stop="20261026140000 +0100" channel="guide-0001">
    <title lang="es">«Crónica de la travesía imposible» — &quot;Bitácora del faro &amp; la marea&quot;: …</title>
    <desc lang="es">Ficha sintética 00000: …</desc>
    <category lang="es">Cine</category>
  </programme>
  <!-- 49.999 programas más -->
</tv>
```

- `guide.xml.gz` descomprimido ocupa 25.350.114 bytes; el gzip, 880.804 bytes.
- El `DOCTYPE` es la declaración XMLTV habitual; **no se descarga ni valida el
  DTD**: `xml.etree.ElementTree` (expat) comprueba que el documento esté bien
  formado, no la validez contra `xmltv.dtd`. No hay red.
- Los `channel` van antes que los `programme`. Los programas se agrupan por
  canal y van ordenados por inicio.

### M3U

Cabecera y una entrada por canal, con título tras la primera coma:

```text
#EXTM3U x-tvg-url="https://epg.guide.invalid/guide.xml.gz"
#EXTINF:-1 tvg-id="guide-0001" tvg-name="Canal Ámbar 0001" tvg-logo="https://logos.guide.invalid/guide-0001.png" group-title="Cine",Canal Ámbar 0001
https://streams.guide.invalid/live/guide-0001/index.m3u8
```

- 3.000 entradas; `tvg-id` únicos y en el mismo orden que los canales XMLTV;
  `tvg-id` ↔ `id`; título ↔ `tvg-name` ↔ `<display-name>`; `tvg-logo` ↔
  `<icon src>`; `group-title` ↔ `<category>` de los programas del canal.
- Atributos siempre entre comillas dobles, valores sin comillas internas ni
  saltos de línea; duración `-1`; sin comillas sin cerrar; URL de stream en su
  propia línea; solo LF y salto final; sin BOM. Los 3.000 streams son únicos.
- `lineup.m3u` ocupa 634.117 bytes.
- El validador incluye un **mini-parser fiel** a `crates/tivirust-m3u`
  (cabecera, gramática de `#EXTINF`, duración decimal finita, atributos
  `key="value"`, comas fuera de comillas, `tvg-name` de reserva, `#EXTGRP`,
  directivas desconocidas ignoradas y emparejamiento EXTINF→URL). No se invoca
  el parser Rust desde `generate.py` para mantener el generador stdlib y
  portable. Como comprobación puntual (ver evidencia local) se compiló un
  pequeño programa contra la crate real `tivirust-m3u` ya construida y se
  parseó `lineup.m3u`: **OK, 3000 canales, 3000 tvg-id únicos**, sin modificar
  la crate. Si el parser Rust cambia su gramática, hay que actualizar el
  mini-parser.

### Manifiesto

`schema: "tivirust.fixtures.guide.manifest.v1"`, `area: "guide"`,
`seed`, `generator`, `reference_time`, `window`, `dst`, `counts`, `coverage`,
`artifacts` (solo `guide.xml.gz` y `lineup.m3u`; **no se incluye a sí mismo**).
No hay `generated_at` ni rutas absolutas.

- `counts`: los escalares del contrato (canales, con/sin EPG, programas, M3U,
  títulos largos, huecos, canales con huecos, canales con cambio de offset,
  pasado/actual/futuro y días-canal vacíos).
- `coverage`: desglose por zona y grupo, estadísticas por canal, lista de
  canales sin EPG, claves de los títulos largos y su cobertura de caracteres,
  huecos (intencionados/DST y duración), partición respecto a `reference_time`,
  días vacíos, duraciones, offsets observados antes/después y por zona.
- `artifacts`: `path` relativo, `bytes`, `sha256` del fichero en disco;
  `guide.xml.gz` añade `uncompressed_bytes` y `uncompressed_sha256`.
- Los valores de `counts`/`coverage` se calculan **parseando los artefactos**,
  no a partir de las estructuras del modelo; el validador vuelve a parsear y
  exige igualdad exacta.

## Cobertura (última ejecución)

| Métrica | Valor |
|---|---:|
| Canales totales | 3.000 |
| Canales con EPG / sin EPG | 2.880 / 120 |
| Programas | 50.000 |
| Entradas M3U | 3.000 |
| Programas por canal (todos): mín / mediana / máx / media | 0 / 17 / 23 / 16,67 |
| Programas por canal con EPG: mín / mediana / máx / media | 12 / 17 / 23 / 17,36 |
| Títulos largos (≥ 120) / de ellos ≥ 200 | 300 / 150 |
| Longitud de títulos largos: mín–máx | 195–241 |
| Huecos totales (intencionados + DST) | 717 (576 + 141) |
| Canales con algún hueco | 686 |
| Canales con cambio de offset (ambos lados del DST) | 150 |
| Programas pasados / actuales / futuros | 19.054 / 175 / 30.771 |
| Días-canal sin programas (de 7 días × 2.880 canales) | 16.334 (mín 5, máx 6) |
| Offsets observados antes / después de la transición | `+0000,+0100,+0200` / `+0000,+0100` |
| Duración de todos los programas | 30 min |

Por zona (`coverage.zones`):

| Zona | Canales | Con EPG | Programas | Antes DST | Después DST | Cambian offset |
|---|---:|---:|---:|---:|---:|---:|
| `Europe/Madrid` | 2.400 | 2.304 | 39.999 | 16.838 | 23.161 | 123 |
| `Atlantic/Canary` | 400 | 384 | 6.664 | 2.985 | 3.679 | 27 |
| `UTC` | 200 | 192 | 3.337 | 1.469 | 1.868 | 0 |

Grupos: 250 canales cada uno; programas por grupo entre 4.158 y 4.181 (detalle
en `coverage.groups`).

Artefactos de la ejecución de referencia (macOS arm64, Python 3.10.2, zlib
1.2.11; el manifiesto es la fuente de verdad de hashes y tamaños):

| Fichero | Bytes | SHA-256 |
|---|---:|---|
| `guide.xml.gz` | 880.804 | `f3c43be22207650fef20b2945c37c55ddfd7d561f8ed6bcf4948d69493b8ad5d` |
| `lineup.m3u` | 634.117 | `84af806e3c6c1e0184bdaf7aa211a9cbf5265f698208727a55211fbbaa5ddca2` |
| `manifest.json` | 23.246 | `4c6fbcf26c8f2a8a4189c3d1166b84d568975016c7c84262228315c51aa06716` |

XMLTV descomprimido: 25.350.114 bytes, SHA-256
`7d5234ba21a3feb027f47286149361d840823b23c2e001aa01ad9c3a16289326`.
Estos hashes cambian si se modifica el generador; los vigentes se obtienen de
`manifest.json` (y `--check` los imprime).

## Qué valida `--check`

1. **Manifiesto**: esquema, `area`, semilla y bloques fijos (`generator`,
   `reference_time`, `window`, `dst`); claves de primer nivel exactas; que
   `artifacts` enumera solo los dos ficheros de datos, con `path` relativo sin
   traversal y con `bytes`/`sha256` que coinciden con disco. El manifiesto no
   puede listarse a sí mismo.
2. **Gzip**: cabecera, `mtime=0`, flags sin nombre embebido, CRC32 e `ISIZE`
   frente al flujo descomprimido, UTF-8 incremental y prefijo XML fijo.
3. **XMLTV** con `iterparse` sobre `gzip.open` (sin cargar el árbol entero):
   un solo root `<tv>` y atributos esperados; hijos permitidos; 3.000 canales
   `guide-0001..3000` en orden, con `display-name` e `icon`; 50.000
   `<programme>` con `start`/`stop`/`channel`, `title`/`desc`/`category`, `lang`
   `es`; timestamps bien formados y `start < stop`; ventana; referencias de
   canal; categoría ↔ grupo M3U; higiene y no doble escapado de textos.
4. **Conteos y unicidad**: 3.000 canales, 2.880 con EPG y 120 sin EPG (los
   múltiplos de 25), 50.000 programas, 3.000 entradas M3U; `(channel, start)`
   único; nombres e IDs únicos; 3.000 streams únicos.
5. **Agenda**: sin solapes por canal; huecos clasificados (576 intencionados de
   180/210 min + 141 DST de 30 min = 717; histograma exacto `{30:141, 180:567,
   210:9}`); días-canal vacíos (16.334; mín 5, máx 6); duración de 30 min.
6. **DST y offsets**: offsets por zona para cada timestamp; programas DST
   íntegramente antes o después de la transición; offsets observados
   `{+0000,+0100,+0200}` antes y `{+0000,+0100}` después; por zona; 150 canales
   con cambio de offset; la ventana contiene la transición; se comprueba que
   hay programas antes y después.
7. **Títulos largos**: exactamente 300 con longitud ≥ 120 y 150 con ≥ 200;
   rango 195–241; únicos; cobertura exacta de `&`, `"`, `<`/`>`, `—`,
   diacríticos y apóstrofo; texto parseado sin entidades literales.
8. **Referencia**: partición completa pasado/actual/futuro (19.054/175/30.771)
   y al menos un programa actual para `2026-10-24T18:17:00Z`.
9. **M3U**: mini-parser fiel (cabecera, duración, atributos, comillas, comas,
   título tras la primera coma, EXTINF→URL, directivas); 3.000 entradas;
   cruce completo con XMLTV (IDs, nombres, logos, grupo/categoría); política de
   hosts `.invalid`/`.test`, `https`, sin credenciales, puertos ni IPs.
10. **Hasheo y determinismo**: `counts` y `coverage` recalculados coinciden con
    el manifiesto; se regenera en un `TemporaryDirectory` y se comparan bytes
    de los tres ficheros; se comprueba que la salida existente no cambia.
11. Los valores de cobertura se contrastan con constantes de diseño
    (`EXPECTED_COUNTS`, histogramas, rangos, totales por zona/grupo), no solo
    con el propio manifiesto.

Comprobado también en local con copias mutadas (fuera del repositorio): un host
`example.com`, un offset incorrecto, un programa de menos, un manifiesto
obsoleto y una comilla sin cerrar en `#EXTINF` hacen fallar `--check` con un
error concreto (ver `local/ag-009/guide/evidence.md`).

**No verificado / fuera de alcance:** validez contra el DTD `xmltv.dtd`,
compatibilidad con el futuro parser XMLTV de AG-004 (no existe), UI Android/
TiviMate, ni un parser XMLTV de terceros. El mini-parser M3U es una
reimplementación Python; la comprobación con la crate Rust real fue puntual y
manual.

## Coste aproximado

Medido en macOS arm64 con Python 3.10.2 y zlib 1.2.11 (no es una cota para
otras máquinas):

| Operación | Tiempo | RSS máx. |
|---|---:|---:|
| `generate.py` (genera + autovalida) | ≈ 4,7–5,0 s | ≈ 244 MB |
| `generate.py --check` (valida + regenera + compara) | ≈ 6,3–6,4 s | ≈ 258 MB |

Tamaños: 880.804 B (`guide.xml.gz`), 634.117 B (`lineup.m3u`), 23.246 B
(`manifest.json`); XMLTV descomprimido 25,35 MB. El `--check` hace tres
lecturas del XMLTV (validación de lo existente, inspección de la regeneración
y validación completa de esta); el tiempo es razonable para CI local. No se ha
hecho un perfilado fino de memoria.

## Decisiones y limitaciones

- **Datos 100 % sintéticos**: fechas de 2026, nombres y textos inventados; no
  es la EPG de un proveedor real ni reproduce marcas, personas ni programas.
  No se consultó material de TiviMate para construir este dataset.
- **DST explícito, sin tzdata**: los offsets son constantes de la regla UE para
  2026 (`Europe/Madrid`, `Atlantic/Canary`, `UTC`). No se modelan otras zonas ni
  cambios históricos; si se cambia la fecha, hay que revisar las constantes.
- **Sin programas que crucen el cambio de hora**: se omite el slot
  `00:30–01:00Z` en las zonas con DST y eso genera huecos de 30 min. La hora
  local repetida (`02:00–02:30` en Madrid) y los offsets distintos son
  intencionados; los consumidores deben comparar instantes UTC.
- **Slots rígidos de 30 min**: todos los programas duran 30 min. No hay
  programas de duración variable ni eventos en directo; no era necesario para
  AG-004.
- **Reparto estructural, no realista**: zonas en bloques contiguos y grupos
  cíclicos. Los canales sin EPG son siempre múltiplos de 25; los huecos
  intencionados, cada 5.º canal con EPG.
- **Sin `id` de programa**: la unicidad es `(channel, start)`; no se añade un
  atributo fuera de XMLTV. `programme_keys` del manifiesto usa
  `canal@inicio_UTC`.
- **Zona no explícita en XMLTV** (el formato no tiene campo de zona): se deduce
  del rango de IDs y está en `coverage.zones`. Los timestamps llevan su offset
  numérico.
- **Manifiesto generado tras parsear**: no es una fuente independiente de
  verdad; el contraste fuerte son las constantes de diseño del validador. Los
  SHA-256 permiten detectar cualquier cambio en los artefactos.
- **Gzip reproducible en el mismo entorno**: `mtime=0` y sin nombre garantizan
  la cabecera, pero la salida de zlib puede variar entre versiones. Para
  comparar semánticamente, usar `uncompressed_sha256` y/o el XMLTV.
- **Mini-parser M3U**: replica la gramática observada de `crates/tivirust-m3u`;
  no sustituye a sus tests. La crate no se modifica ni se invoca desde el
  script. La verificación manual contra el parser real se hizo con la rlib ya
  compilada en `target/` y un programa temporal en `/tmp`.
- **`--check` no falla por ficheros extra** en `--out` (p. ej. un `.DS_Store`):
  valida y compara los tres ficheros canónicos; no borra nada.
- **No integrado con AG-004/UI**: el parser XMLTV y la UI aún no existen; este
  trabajo deja el dataset, el manifiesto y las claves para localizar casos
  especiales. No se ha ejecutado ninguna prueba de producto con estos datos.
