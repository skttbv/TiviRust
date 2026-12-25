#!/usr/bin/env python3
"""Deterministic synthetic guide/EPG fixture generator and validator.

AG-009 (issue #19) produces a reference dataset for the future EPG/guide
parser tracked by AG-004 (issue #3): exactly 3,000 channels and 50,000
programmes, with time zones and a real DST change, long titles, gaps,
channels without EPG and past/current/future programmes relative to a fixed
reference time.

The dataset is entirely invented, uses only ``.invalid`` hosts and never
touches the network, the system clock or the local time zone. Everything is
derived from the fixed ``SEED`` and index-based formulas.

Usage
-----
    python3 tools/fixtures/guide/generate.py [--out DIR]
        Generate ``guide.xml.gz``, ``lineup.m3u`` and ``manifest.json`` in
        DIR (default: tools/fixtures/out/guide), then validate the result.

    python3 tools/fixtures/guide/generate.py --check [--out DIR]
        Validate the existing outputs, regenerate them in a temporary
        directory and compare every artifact byte for byte. The existing
        output directory is never rewritten.

Only the Python 3.10+ standard library is used. The generated artifacts are
ignored by Git (``tools/fixtures/.gitignore``); do not commit them.
"""

from __future__ import annotations

import argparse
import codecs
import gzip
import hashlib
import ipaddress
import json
import math
import re
import statistics
import struct
import sys
import tempfile
import time
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Mapping, Optional, Sequence, Tuple
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

# ---------------------------------------------------------------------------
# Constants: everything below is fixed and part of the dataset contract.
# ---------------------------------------------------------------------------

SEED = 20261224
AREA = "guide"
SCHEMA = "tivirust.fixtures.guide.manifest.v1"
GENERATOR_NAME = "tivirust-guide-fixture"
GENERATOR_VERSION = "1.0.0"
GENERATOR_INFO_NAME = "TiviRust AG-009 synthetic guide fixture"
GENERATOR_INFO_URL = "https://fixtures.tivirust.invalid/guide"
SOURCE_INFO_NAME = "Synthetic guide fixture (invented data)"
EPG_URL = "https://epg.guide.invalid/guide.xml.gz"
LOGO_HOST = "logos.guide.invalid"
STREAM_HOST = "streams.guide.invalid"

TOTAL_CHANNELS = 3000
TOTAL_PROGRAMMES = 50000
NO_EPG_EVERY = 25
TOTAL_SLOTS = 336
SLOT_MINUTES = 30

WINDOW_START = datetime(2026, 10, 22, 0, 0, tzinfo=timezone.utc)
WINDOW_STOP = datetime(2026, 10, 29, 0, 0, tzinfo=timezone.utc)
REFERENCE_TIME = datetime(2026, 10, 24, 18, 17, tzinfo=timezone.utc)
DST_TRANSITION_UTC = datetime(2026, 10, 25, 1, 0, tzinfo=timezone.utc)
# Slot [00:30Z, 01:00Z) on 2026-10-25, immediately before the fall-back.
# DST-observing zones omit it so that no programme spans the transition.
DST_SKIPPED_SLOT = 145
DST_SKIPPED_SLOT_START = DST_TRANSITION_UTC - timedelta(minutes=SLOT_MINUTES)

LONG_TITLE_THRESHOLD = 120
LONG_TITLE_TARGET = 300
SPLIT_EVERY = 5
INTENTIONAL_HOLE_SLOTS = 6
QUOTA_BASE = 10
QUOTA_MODULUS = 11
QUOTA_ROUND_ROBIN_STRIDE = 37

OUTPUT_XML = "guide.xml.gz"
OUTPUT_M3U = "lineup.m3u"
OUTPUT_MANIFEST = "manifest.json"
OUTPUT_FILES = (OUTPUT_XML, OUTPUT_M3U, OUTPUT_MANIFEST)
DEFAULT_OUT = Path(__file__).resolve().parent.parent / "out" / "guide"

XML_DECLARATION = '<?xml version="1.0" encoding="UTF-8"?>'
XML_DOCTYPE = '<!DOCTYPE tv SYSTEM "xmltv.dtd">'
XML_PREFIX = f'{XML_DECLARATION}\n{XML_DOCTYPE}\n<tv '.encode("utf-8")

GROUPS = (
    "Cine",
    "Series",
    "Documentales",
    "Infantil",
    "Música",
    "Deportes",
    "Cultura",
    "Viajes",
    "Cocina",
    "Naturaleza",
    "Historia",
    "Ciencia",
)

CHANNEL_WORDS = (
    "Ámbar",
    "Búho",
    "Cigüeña",
    "Duna",
    "Ébano",
    "Faro",
    "Gaviota",
    "Horizonte",
    "Isla",
    "Jazmín",
    "Lince",
    "Marea",
    "Nube",
    "Ostra",
    "Pinar",
    "Quetzal",
    "Roble",
    "Sauce",
    "Tiburón",
    "Urraca",
    "Viento",
    "Xilófono",
    "Yate",
    "Zafiro",
    "Alondra",
    "Bruma",
    "Coral",
    "Draco",
    "Encina",
    "Frambuesa",
    "Girasol",
    "Hiedra",
)

ZONE_BLOCKS = (
    ("Europe/Madrid", 2400),
    ("Atlantic/Canary", 400),
    ("UTC", 200),
)
ZONE_ORDER = tuple(name for name, _count in ZONE_BLOCKS)
ZONE_RULES = {
    "Europe/Madrid": {
        "offset_before_minutes": 120,
        "offset_after_minutes": 60,
        "observes_dst": True,
    },
    "Atlantic/Canary": {
        "offset_before_minutes": 60,
        "offset_after_minutes": 0,
        "observes_dst": True,
    },
    "UTC": {
        "offset_before_minutes": 0,
        "offset_after_minutes": 0,
        "observes_dst": False,
    },
}

TITLE_LEADS = (
    "Cuadernos",
    "Crónicas",
    "Estampas",
    "Relatos",
    "Bitácoras",
    "Rutas",
    "Talleres",
    "Cartas",
    "Mapas",
    "Diarios",
    "Visiones",
    "Apuntes",
)
TITLE_TOPICS = (
    "del litoral imaginario",
    "de la sierra de cristal",
    "del huerto lunar",
    "de los puertos de niebla",
    "de la estepa dorada",
    "de las islas de papel",
    "del valle sin nombre",
    "de la ciudad de sal",
    "de los bosques de cobre",
    "del río de tinta",
    "de las cumbres quietas",
    "del mercado de las nubes",
)
DESC_PHRASES = (
    'Propuesta inventada para la guía de referencia: "un viaje de ida y vuelta" '
    "por paisajes que no existen.",
    "Capítulo ficticio con relato, cocina & naturaleza, escrito solo para probar "
    "la guía sintética.",
    "Texto de prueba con tildes, eñes y algún & suelto: pingüino, ñandú, cigüeña "
    "y murciélago cruzan un atlas de papel.",
    "Emisión imaginaria —guiones, nombres y lugares inventados— para comprobar "
    "el escapado XML y la presentación de descripciones.",
    "Sinopsis de laboratorio: una brújula que señala al norte equivocado & un faro "
    "que solo alumbra mapas.",
    "Material de prueba generado con semilla fija; no describe ningún programa, "
    "persona, cadena ni servicio real.",
)
# Long titles deliberately mix accents, eñes, diéresis, straight quotes, angle
# brackets, ampersands, em dashes and an apostrophe. Templates 0 and 3 stay
# below 200 characters; templates 1 and 2 are above 200 characters.
LONG_TITLE_TEMPLATES = (
    '«Crónica de la travesía imposible» — "Bitácora del faro & la marea": '
    "capítulo {n} de «La ruta de los puertos que no existen», con ñandúes, "
    "pingüinos y murciélagos [ficha {g:05d}; <archivo sintético>]",
    "Diario de un viaje que nunca ocurrió — «Café, tostadas & una brújula»: "
    '"El mapa del río de tinta" y otras historias d\'ultramar, con tildes, '
    "eñes, signos ¿? ¡!, guiones —largos— y comillas — [ficha {g:05d}; "
    "<guía sintética>]",
    'Apuntes para una expedición diminuta — "La estepa dorada & el huerto '
    'lunar": capítulo {n} de «Cumbres quietas, ríos de tinta», donde el '
    "pingüino, el ñandú y la cigüeña descubren un atlas de papel; ¿será "
    "verdad? [ficha {g:05d}; <nota sintética>]",
    'Bitácora del mercado de las nubes — "Voces de sal & pimienta": «Un faro '
    "que aprendió a nadar», con diéresis (pingüino), comillas, guiones - y &; "
    "texto inventado [ficha {g:05d}; <registro sintético>]",
)

# ---------------------------------------------------------------------------
# Expected coverage. These values are the design contract: the validator
# recomputes them from the artifacts and fails if any value drifts.
# ---------------------------------------------------------------------------

EXPECTED_COUNTS = {
    "channels": 3000,
    "channels_with_epg": 2880,
    "channels_without_epg": 120,
    "programmes": 50000,
    "m3u_entries": 3000,
    "long_titles": 300,
    "long_titles_over_200": 150,
    "gaps": 717,
    "intentional_gaps": 576,
    "dst_gaps": 141,
    "channels_with_gaps": 686,
    "channels_with_dst_offset_change": 150,
    "past_programmes": 19054,
    "current_programmes": 175,
    "future_programmes": 30771,
    "empty_channel_days": 16334,
}

EXPECTED_EPG_HISTOGRAM = {
    12: 166,
    13: 261,
    14: 264,
    15: 263,
    16: 261,
    17: 261,
    18: 262,
    19: 262,
    20: 262,
    21: 263,
    22: 261,
    23: 94,
}
EXPECTED_GAP_DURATIONS = {30: 141, 180: 567, 210: 9}
EXPECTED_LONG_TITLE_LENGTHS = (195, 241)
EXPECTED_LONG_TITLE_OVER_200 = 150
EXPECTED_LONG_TITLE_CHAR_COUNTS = {
    "ampersand": 300,
    "double_quote": 300,
    "angle_brackets": 300,
    "em_dash": 300,
    "diacritics": 300,
    "apostrophe": 75,
}
EXPECTED_PROGRAMME_STATS = {
    "all_channels": {"min": 0, "max": 23, "median": 17, "mean": 16.67},
    "epg_channels": {"min": 12, "max": 23, "median": 17, "mean": 17.36},
}
EXPECTED_EMPTY_DAYS = {"min": 5, "max": 6}
EXPECTED_ZONE_STATS = {
    "Europe/Madrid": {
        "channels": 2400,
        "channels_with_epg": 2304,
        "channels_without_epg": 96,
        "programmes": 39999,
        "programmes_before_transition": 16838,
        "programmes_after_transition": 23161,
        "channels_with_offset_change": 123,
    },
    "Atlantic/Canary": {
        "channels": 400,
        "channels_with_epg": 384,
        "channels_without_epg": 16,
        "programmes": 6664,
        "programmes_before_transition": 2985,
        "programmes_after_transition": 3679,
        "channels_with_offset_change": 27,
    },
    "UTC": {
        "channels": 200,
        "channels_with_epg": 192,
        "channels_without_epg": 8,
        "programmes": 3337,
        "programmes_before_transition": 1469,
        "programmes_after_transition": 1868,
        "channels_with_offset_change": 0,
    },
}
EXPECTED_GROUP_PROGRAMMES = {
    "Cine": 4159,
    "Series": 4169,
    "Documentales": 4180,
    "Infantil": 4181,
    "Música": 4180,
    "Deportes": 4181,
    "Cultura": 4158,
    "Viajes": 4159,
    "Cocina": 4158,
    "Naturaleza": 4158,
    "Historia": 4159,
    "Ciencia": 4158,
}
EXPECTED_OFFSETS_BEFORE = ("+0000", "+0100", "+0200")
EXPECTED_OFFSETS_AFTER = ("+0000", "+0100")
EXPECTED_OFFSETS_BY_ZONE = {
    "before": {
        "Europe/Madrid": ("+0200",),
        "Atlantic/Canary": ("+0100",),
        "UTC": ("+0000",),
    },
    "after": {
        "Europe/Madrid": ("+0100",),
        "Atlantic/Canary": ("+0000",),
        "UTC": ("+0000",),
    },
}


class FixtureError(Exception):
    """Raised when generated or existing guide output violates the contract."""


def _fail(message: str) -> None:
    raise FixtureError(message)


# ---------------------------------------------------------------------------
# Time and URL helpers
# ---------------------------------------------------------------------------


def iso_utc(instant: datetime) -> str:
    """Format an aware datetime as ``YYYY-MM-DDTHH:MM:SSZ`` in UTC."""
    return instant.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def format_offset(minutes: int) -> str:
    """Format a UTC offset in minutes as XMLTV's ``+HHMM``."""
    sign = "+" if minutes >= 0 else "-"
    minutes = abs(minutes)
    return f"{sign}{minutes // 60:02d}{minutes % 60:02d}"


def zone_offset_minutes(zone: str, instant: datetime) -> int:
    """Return the offset of ``zone`` at an aware UTC instant.

    Offsets are explicit constants based on the EU rule (summer time ends on
    the last Sunday of October); no system time zone database is consulted.
    """
    rule = ZONE_RULES[zone]
    if rule["observes_dst"] and instant >= DST_TRANSITION_UTC:
        return rule["offset_after_minutes"]
    return rule["offset_before_minutes"]


def format_xmltv_timestamp(instant: datetime, zone: str) -> str:
    """Format an instant as local wall time plus an explicit numeric offset."""
    offset = zone_offset_minutes(zone, instant)
    local = instant.astimezone(timezone.utc) + timedelta(minutes=offset)
    return f"{local.strftime('%Y%m%d%H%M%S')} {format_offset(offset)}"


_XMLTV_TIMESTAMP_RE = re.compile(r"^\d{14} [+-]\d{4}$")


def parse_xmltv_timestamp(raw: str, where: str) -> Tuple[datetime, int]:
    """Parse an XMLTV timestamp into an aware UTC instant and offset minutes."""
    if not _XMLTV_TIMESTAMP_RE.fullmatch(raw):
        _fail(f"{where}: malformed XMLTV timestamp {raw!r} (expected YYYYMMDDHHMMSS +HHMM)")
    try:
        parsed = datetime.strptime(raw, "%Y%m%d%H%M%S %z")
    except ValueError as exc:
        _fail(f"{where}: invalid XMLTV timestamp {raw!r}: {exc}")
    offset = parsed.utcoffset()
    if offset is None:  # pragma: no cover - strptime %z always yields an offset
        _fail(f"{where}: timestamp {raw!r} has no numeric offset")
    offset_minutes = int(offset.total_seconds() // 60)
    return parsed.astimezone(timezone.utc), offset_minutes


def check_url_policy(url: str, where: str) -> str:
    """Validate the fixture host policy and return the host.

    Only ``https`` URLs on ``.invalid`` or ``.test`` hosts are allowed. User
    info, explicit ports, IP literals and real TLDs are rejected.
    """
    if not isinstance(url, str) or not url or any(ch.isspace() for ch in url):
        _fail(f"{where}: invalid URL {url!r}")
    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        _fail(f"{where}: invalid URL {url!r}: {exc}")
    if parsed.scheme != "https":
        _fail(f"{where}: URL must use https, got {url!r}")
    if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        _fail(f"{where}: URL must not embed credentials or user info: {url!r}")
    try:
        port = parsed.port
    except ValueError:
        _fail(f"{where}: invalid port in URL {url!r}")
    if port is not None:
        _fail(f"{where}: explicit ports are not allowed: {url!r}")
    host = (parsed.hostname or "").lower()
    if not host:
        _fail(f"{where}: URL has no host: {url!r}")
    if not (host.endswith(".invalid") or host.endswith(".test")):
        _fail(f"{where}: host {host!r} is not under .invalid or .test ({url!r})")
    if host in ("invalid", "test") or host.endswith("..invalid") or host.endswith("..test"):
        _fail(f"{where}: host {host!r} is not a valid synthetic host name")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        _fail(f"{where}: IP literal hosts are not allowed: {url!r}")
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?", host):
        _fail(f"{where}: host {host!r} has unexpected characters")
    return host


# ---------------------------------------------------------------------------
# Channel layout, quotas and schedules (the deterministic model)
# ---------------------------------------------------------------------------


def _channel_zone_lookup() -> Tuple[Optional[str], ...]:
    zones: List[Optional[str]] = [None]
    for zone, count in ZONE_BLOCKS:
        zones.extend([zone] * count)
    if len(zones) != TOTAL_CHANNELS + 1:
        raise RuntimeError("ZONE_BLOCKS must add up to TOTAL_CHANNELS")
    return tuple(zones)


ZONE_BY_CHANNEL = _channel_zone_lookup()


def channel_id(index: int) -> str:
    return f"guide-{index:04d}"


def channel_name(index: int) -> str:
    word = CHANNEL_WORDS[(index - 1) % len(CHANNEL_WORDS)]
    return f"Canal {word} {index:04d}"


def channel_group(index: int) -> str:
    return GROUPS[(index - 1) % len(GROUPS)]


def channel_index_from_id(value: str) -> int:
    match = re.fullmatch(r"guide-(\d{4})", value)
    if match is None:
        _fail(f"unknown channel id {value!r} (expected guide-NNNN)")
    index = int(match.group(1))
    if not 1 <= index <= TOTAL_CHANNELS or value != channel_id(index):
        _fail(f"unknown channel id {value!r} (expected guide-0001..guide-3000)")
    return index


def logo_url(index: int) -> str:
    return f"https://{LOGO_HOST}/{channel_id(index)}.png"


def stream_url(index: int) -> str:
    return f"https://{STREAM_HOST}/live/{channel_id(index)}/index.m3u8"


def _eligible_slots(zone: str) -> Tuple[int, ...]:
    if zone == "UTC":
        return tuple(range(TOTAL_SLOTS))
    return tuple(slot for slot in range(TOTAL_SLOTS) if slot != DST_SKIPPED_SLOT)


ELIGIBLE_SLOTS_BY_ZONE = {zone: _eligible_slots(zone) for zone in ZONE_ORDER}


def epg_channel_indices() -> List[int]:
    """Channels with EPG: every channel whose index is not divisible by 25."""
    return [index for index in range(1, TOTAL_CHANNELS + 1) if index % NO_EPG_EVERY != 0]


def programme_quotas() -> Tuple[List[int], List[int]]:
    """Return (EPG channel indices, exact quota per EPG channel).

    Start from ``10 + (epg_ordinal % 11)`` programmes per EPG channel, then
    spread the remainder round-robin with a stride coprime with 2,880 until
    the total is exactly 50,000. No programme is truncated or duplicated.
    """
    indices = epg_channel_indices()
    quotas = [QUOTA_BASE + (ordinal % QUOTA_MODULUS) for ordinal in range(len(indices))]
    remainder = TOTAL_PROGRAMMES - sum(quotas)
    if remainder < 0:
        raise RuntimeError("base quotas already exceed TOTAL_PROGRAMMES")
    cursor = 0
    while remainder > 0:
        quotas[cursor] += 1
        cursor = (cursor + QUOTA_ROUND_ROBIN_STRIDE) % len(quotas)
        remainder -= 1
    if sum(quotas) != TOTAL_PROGRAMMES:
        raise RuntimeError("exact quota distribution failed")
    return indices, quotas


def channel_slots(channel_index: int, zone: str, quota: int, split: bool) -> Tuple[int, ...]:
    """Pick 30-minute slot indices for one EPG channel.

    Slots are positions in the eligible-slot list of the zone (DST-observing
    zones omit the slot just before the fall-back). A normal channel gets one
    contiguous block; a split channel gets two blocks separated by
    ``INTENTIONAL_HOLE_SLOTS`` empty eligible slots. The block start is a pure
    function of the channel index and the fixed seed.
    """
    eligible = ELIGIBLE_SLOTS_BY_ZONE[zone]
    length = len(eligible)
    if split:
        first = quota // 2
        span = quota + INTENTIONAL_HOLE_SLOTS
        max_start = length - span
        if max_start < 0:
            raise RuntimeError(f"quota {quota} does not fit in zone {zone}")
        start = (channel_index * 47 + SEED) % (max_start + 1)
        wanted = list(range(start, start + first)) + list(
            range(start + first + INTENTIONAL_HOLE_SLOTS, start + quota + INTENTIONAL_HOLE_SLOTS)
        )
    else:
        max_start = length - quota
        if max_start < 0:
            raise RuntimeError(f"quota {quota} does not fit in zone {zone}")
        start = (channel_index * 47 + SEED) % (max_start + 1)
        wanted = list(range(start, start + quota))
    slots = tuple(eligible[position] for position in wanted)
    if len(slots) != quota or list(slots) != sorted(slots) or len(set(slots)) != quota:
        raise RuntimeError(f"invalid slot schedule for channel {channel_index}")
    return slots


@dataclass(frozen=True)
class ChannelSpec:
    index: int
    id: str
    name: str
    group: str
    zone: str
    epg: bool
    quota: int
    slots: Tuple[int, ...]
    logo_url: str
    stream_url: str


def build_channel_specs() -> List[ChannelSpec]:
    """Build the 3,000-channel layout and per-channel opportunity slots."""
    epg_indices, quotas = programme_quotas()
    if len(epg_indices) != 2880 or sum(quotas) != TOTAL_PROGRAMMES:
        raise RuntimeError("unexpected EPG channel/quota layout")
    quota_by_index = dict(zip(epg_indices, quotas))
    ordinal_by_index = {index: ordinal for ordinal, index in enumerate(epg_indices)}
    specs: List[ChannelSpec] = []
    for index in range(1, TOTAL_CHANNELS + 1):
        zone = ZONE_BY_CHANNEL[index]
        if zone is None:  # pragma: no cover - guarded by _channel_zone_lookup
            raise RuntimeError("missing zone")
        epg = index in quota_by_index
        quota = quota_by_index.get(index, 0)
        slots: Tuple[int, ...] = ()
        if epg:
            slots = channel_slots(
                index,
                zone,
                quota,
                split=(ordinal_by_index[index] % SPLIT_EVERY == 0),
            )
        specs.append(
            ChannelSpec(
                index=index,
                id=channel_id(index),
                name=channel_name(index),
                group=channel_group(index),
                zone=zone,
                epg=epg,
                quota=quota,
                slots=slots,
                logo_url=logo_url(index),
                stream_url=stream_url(index),
            )
        )
    if len(specs) != TOTAL_CHANNELS:
        raise RuntimeError("channel count mismatch")
    if len({spec.id for spec in specs}) != TOTAL_CHANNELS:
        raise RuntimeError("duplicate channel id")
    if len({spec.name for spec in specs}) != TOTAL_CHANNELS:
        raise RuntimeError("duplicate channel name")
    if sum(1 for spec in specs if spec.epg) != 2880:
        raise RuntimeError("EPG channel count mismatch")
    if sum(spec.quota for spec in specs) != TOTAL_PROGRAMMES:
        raise RuntimeError("programme quota total mismatch")
    for spec in specs:
        if len(spec.slots) != spec.quota:
            raise RuntimeError(f"slot/quota mismatch on {spec.id}")
        for value in (spec.id, spec.name, spec.group, spec.logo_url, spec.stream_url):
            if '"' in value or "\n" in value or "\r" in value:
                raise RuntimeError(f"M3U-unsafe value in channel {spec.id}: {value!r}")
    return specs


# ---------------------------------------------------------------------------
# Programme content (titles, descriptions, categories)
# ---------------------------------------------------------------------------


def long_title_positions() -> Tuple[List[int], Dict[int, int]]:
    """Return the 300 evenly spread programme ordinals that get a long title."""
    positions = [(k * TOTAL_PROGRAMMES) // LONG_TITLE_TARGET for k in range(LONG_TITLE_TARGET)]
    if len(positions) != LONG_TITLE_TARGET or len(set(positions)) != LONG_TITLE_TARGET:
        raise RuntimeError("long-title positions must be unique")
    return positions, {position: k for k, position in enumerate(positions)}


def programme_title(ordinal: int, long_ordinal: Mapping[int, int]) -> str:
    """Build an invented title for a programme ordinal."""
    if ordinal in long_ordinal:
        k = long_ordinal[ordinal]
        template = LONG_TITLE_TEMPLATES[k % len(LONG_TITLE_TEMPLATES)]
        return template.format(n=(ordinal % 97) + 1, g=ordinal)
    lead = TITLE_LEADS[(ordinal * 5 + 3) % len(TITLE_LEADS)]
    topic = TITLE_TOPICS[(ordinal * 7 + 1) % len(TITLE_TOPICS)]
    form = ordinal % 5
    if form == 0:
        return f"{lead} {topic}"
    if form == 1:
        return f"{lead} {topic} — T{(ordinal % 9) + 1:02d}E{(ordinal % 24) + 1:02d}"
    if form == 2:
        return f"Especial: {lead} {topic}"
    if form == 3:
        return f"{lead} {topic} · edición sintética {ordinal % 97:02d}"
    return f"{lead} {topic} & otras historias"


def programme_description(ordinal: int) -> str:
    """Build an invented description for a programme ordinal."""
    phrase = DESC_PHRASES[ordinal % len(DESC_PHRASES)]
    topic = TITLE_TOPICS[(ordinal * 7 + 1) % len(TITLE_TOPICS)]
    return (
        f"Ficha sintética {ordinal:05d}: {phrase} Motivo: {topic}. "
        "Contenido inventado sin relación con emisiones, personas o marcas reales."
    )


@dataclass(frozen=True)
class ProgrammeSpec:
    channel: str
    channel_index: int
    zone: str
    start: datetime
    stop: datetime
    title: str
    description: str
    category: str
    ordinal: int
    long_title: bool


def build_programmes(specs: Sequence[ChannelSpec]) -> List[ProgrammeSpec]:
    """Expand the schedules into exactly 50,000 programme specifications."""
    positions, long_ordinal = long_title_positions()
    programmes: List[ProgrammeSpec] = []
    ordinal = 0
    for spec in specs:
        for slot in spec.slots:
            start = WINDOW_START + timedelta(minutes=SLOT_MINUTES * slot)
            stop = start + timedelta(minutes=SLOT_MINUTES)
            title = programme_title(ordinal, long_ordinal)
            programmes.append(
                ProgrammeSpec(
                    channel=spec.id,
                    channel_index=spec.index,
                    zone=spec.zone,
                    start=start,
                    stop=stop,
                    title=title,
                    description=programme_description(ordinal),
                    category=spec.group,
                    ordinal=ordinal,
                    long_title=ordinal in long_ordinal,
                )
            )
            ordinal += 1
    if ordinal != TOTAL_PROGRAMMES:
        raise RuntimeError(f"expected {TOTAL_PROGRAMMES} programmes, built {ordinal}")
    long_count = sum(1 for programme in programmes if len(programme.title) >= LONG_TITLE_THRESHOLD)
    if long_count != LONG_TITLE_TARGET:
        raise RuntimeError(f"expected {LONG_TITLE_TARGET} long titles, built {long_count}")
    if len({programme.title for programme in programmes if programme.long_title}) != LONG_TITLE_TARGET:
        raise RuntimeError("long titles must be unique")
    return programmes


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def escape_xml(value: str) -> str:
    """Escape text for XML text nodes and double-quoted attributes.

    XML 1.0 forbids most control characters even when escaped, so reject them
    instead of writing an invalid document. ``&apos;`` and ``&quot;`` are
    escaped too so that every special character in the long titles exercises
    entity decoding.
    """
    for character in value:
        code = ord(character)
        if code in (0x09, 0x0A, 0x0D):
            continue
        if code < 0x20 or code in (0xFFFE, 0xFFFF) or 0xD800 <= code <= 0xDFFF:
            _fail(f"character U+{code:04X} is not allowed in XML 1.0 text")
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def _xml_attr(value: str) -> str:
    return escape_xml(value)


def render_xmltv(specs: Sequence[ChannelSpec], programmes: Sequence[ProgrammeSpec]) -> bytes:
    """Render the XMLTV document as UTF-8 bytes (before gzip)."""
    lines: List[str] = [XML_DECLARATION, XML_DOCTYPE]
    lines.append(
        f'<tv generator-info-name="{_xml_attr(GENERATOR_INFO_NAME)}" '
        f'generator-info-url="{_xml_attr(GENERATOR_INFO_URL)}" '
        f'source-info-name="{_xml_attr(SOURCE_INFO_NAME)}" source-info-language="es">'
    )
    for spec in specs:
        lines.append(f'  <channel id="{_xml_attr(spec.id)}">')
        lines.append(f'    <display-name lang="es">{escape_xml(spec.name)}</display-name>')
        lines.append(f'    <icon src="{_xml_attr(spec.logo_url)}"/>')
        lines.append("  </channel>")
    for programme in programmes:
        start = format_xmltv_timestamp(programme.start, programme.zone)
        stop = format_xmltv_timestamp(programme.stop, programme.zone)
        lines.append(
            f'  <programme start="{start}" stop="{stop}" '
            f'channel="{_xml_attr(programme.channel)}">'
        )
        lines.append(f'    <title lang="es">{escape_xml(programme.title)}</title>')
        lines.append(f'    <desc lang="es">{escape_xml(programme.description)}</desc>')
        lines.append(f'    <category lang="es">{escape_xml(programme.category)}</category>')
        lines.append("  </programme>")
    lines.append("</tv>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def render_m3u(specs: Sequence[ChannelSpec]) -> bytes:
    """Render the 3,000-entry M3U lineup as UTF-8 bytes."""
    lines: List[str] = [f'#EXTM3U x-tvg-url="{EPG_URL}"']
    for spec in specs:
        lines.append(
            f'#EXTINF:-1 tvg-id="{spec.id}" tvg-name="{spec.name}" '
            f'tvg-logo="{spec.logo_url}" group-title="{spec.group}",{spec.name}'
        )
        lines.append(spec.stream_url)
    return ("\n".join(lines) + "\n").encode("utf-8")


# ---------------------------------------------------------------------------
# Gzip inspection
# ---------------------------------------------------------------------------


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inspect_gzip(path: Path) -> Dict[str, object]:
    """Check gzip determinism/integrity and return size and hash metadata."""
    raw = path.read_bytes()
    if len(raw) < 18:
        _fail(f"{path.name}: file is too short to be a gzip stream")
    if raw[:2] != b"\x1f\x8b":
        _fail(f"{path.name}: missing gzip magic bytes")
    if raw[2] != 8:
        _fail(f"{path.name}: unsupported gzip compression method {raw[2]}")
    flags = raw[3]
    if flags != 0:
        _fail(
            f"{path.name}: gzip flags must be 0 (no FNAME/FEXTRA/FCOMMENT/FHCRC); got {flags:#04x}"
        )
    mtime = struct.unpack("<I", raw[4:8])[0]
    if mtime != 0:
        _fail(f"{path.name}: gzip mtime must be 0 for reproducible bytes; got {mtime}")
    decoded_hash = hashlib.sha256()
    crc = 0
    size = 0
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    head = b""
    try:
        with gzip.open(path, "rb") as stream:
            while True:
                chunk = stream.read(1 << 20)
                if not chunk:
                    break
                if len(head) < len(XML_PREFIX) + 16:
                    head += chunk[: len(XML_PREFIX) + 16 - len(head)]
                decoder.decode(chunk)
                decoded_hash.update(chunk)
                crc = zlib.crc32(chunk, crc)
                size += len(chunk)
            decoder.decode(b"", final=True)
    except (OSError, EOFError, zlib.error, UnicodeDecodeError) as exc:
        _fail(f"{path.name}: gzip/UTF-8 integrity error: {exc}")
    trailer_crc, trailer_size = struct.unpack("<II", raw[-8:])
    if trailer_crc != crc & 0xFFFFFFFF:
        _fail(f"{path.name}: gzip CRC mismatch (trailer {trailer_crc:#010x}, computed {crc:#010x})")
    if trailer_size != size & 0xFFFFFFFF:
        _fail(f"{path.name}: gzip ISIZE mismatch (trailer {trailer_size}, decoded {size})")
    if head.startswith(b"\xef\xbb\xbf"):
        _fail(f"{path.name}: XML must not start with a UTF-8 BOM")
    if not head.startswith(XML_PREFIX):
        _fail(
            f"{path.name}: XML must start with the fixed UTF-8 declaration, XMLTV DOCTYPE and <tv> root"
        )
    return {
        "bytes": len(raw),
        "sha256": sha256_bytes(raw),
        "uncompressed_bytes": size,
        "uncompressed_sha256": decoded_hash.hexdigest(),
    }


# ---------------------------------------------------------------------------
# XMLTV parser (streaming with iterparse)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ParsedChannel:
    id: str
    name: str
    icon: str


@dataclass(frozen=True)
class ParsedProgramme:
    channel: str
    start: datetime
    stop: datetime
    title: str
    description: str
    category: str
    start_offset_minutes: int
    stop_offset_minutes: int


def _clean_text(element: ET.Element, tag: str, where: str) -> str:
    if element.text is None or element.text == "":
        _fail(f"{where}: <{tag}> has no text")
    text = element.text
    if text != text.strip():
        _fail(f"{where}: <{tag}> text has leading or trailing whitespace")
    return text


def _validate_tv_attributes(root: ET.Element) -> None:
    attrs = dict(root.attrib)
    expected = {
        "generator-info-name",
        "generator-info-url",
        "source-info-name",
        "source-info-language",
    }
    if set(attrs) != expected:
        _fail(f"XMLTV <tv> attributes {sorted(attrs)} differ from expected {sorted(expected)}")
    if attrs["generator-info-name"] != GENERATOR_INFO_NAME:
        _fail("XMLTV generator-info-name does not match the fixture generator")
    if attrs["source-info-name"] != SOURCE_INFO_NAME:
        _fail("XMLTV source-info-name does not match the fixture description")
    if attrs["source-info-language"] != "es":
        _fail("XMLTV source-info-language must be 'es'")
    check_url_policy(attrs["generator-info-url"], "XMLTV generator-info-url")


def _parse_channel_element(element: ET.Element, expected_index: int) -> ParsedChannel:
    attrs = dict(element.attrib)
    where = f"XMLTV channel #{expected_index + 1}"
    if set(attrs) != {"id"}:
        _fail(f"{where}: unexpected attributes {sorted(attrs)}")
    cid = attrs["id"]
    expected_id = channel_id(expected_index + 1)
    if cid != expected_id:
        _fail(f"{where}: channel id {cid!r} is out of order (expected {expected_id!r})")
    display_names = [child for child in element if child.tag == "display-name"]
    icons = [child for child in element if child.tag == "icon"]
    if len(display_names) != 1 or len(icons) != 1 or len(element) != 2:
        _fail(f"{where}: expected exactly one <display-name>, one <icon> and nothing else")
    display = display_names[0]
    if dict(display.attrib) != {"lang": "es"}:
        _fail(f"{where}: <display-name> must only have lang=\"es\"")
    name = _clean_text(display, "display-name", where)
    icon = icons[0]
    if set(icon.attrib) != {"src"}:
        _fail(f"{where}: <icon> must only have a src attribute")
    src = icon.attrib["src"]
    check_url_policy(src, f"{where} icon")
    return ParsedChannel(id=cid, name=name, icon=src)


def _parse_programme_element(element: ET.Element) -> ParsedProgramme:
    attrs = dict(element.attrib)
    where = "XMLTV programme"
    if set(attrs) != {"start", "stop", "channel"}:
        _fail(f"{where}: unexpected attributes {sorted(attrs)}")
    cid = attrs["channel"]
    if not cid:
        _fail(f"{where}: empty channel reference")
    start, start_offset = parse_xmltv_timestamp(attrs["start"], f"{where} ({cid}) start")
    stop, stop_offset = parse_xmltv_timestamp(attrs["stop"], f"{where} ({cid}) stop")
    if not start < stop:
        _fail(
            f"{where} on {cid}: start {attrs['start']!r} is not before stop {attrs['stop']!r}"
        )
    titles = [child for child in element if child.tag == "title"]
    descriptions = [child for child in element if child.tag == "desc"]
    categories = [child for child in element if child.tag == "category"]
    if len(titles) != 1 or len(descriptions) != 1 or len(categories) != 1 or len(element) != 3:
        _fail(f"{where} on {cid}: expected one <title>, one <desc>, one <category>")
    for child, tag in ((titles[0], "title"), (descriptions[0], "desc"), (categories[0], "category")):
        if dict(child.attrib) != {"lang": "es"}:
            _fail(f"{where} on {cid}: <{tag}> must only have lang=\"es\"")
    title = _clean_text(titles[0], "title", f"{where} on {cid}")
    description = _clean_text(descriptions[0], "desc", f"{where} on {cid}")
    category = _clean_text(categories[0], "category", f"{where} on {cid}")
    return ParsedProgramme(
        channel=cid,
        start=start,
        stop=stop,
        title=title,
        description=description,
        category=category,
        start_offset_minutes=start_offset,
        stop_offset_minutes=stop_offset,
    )


def parse_xmltv(path: Path) -> Dict[str, object]:
    """Parse and structurally validate the XMLTV gzip stream.

    Uses ``iterparse`` over ``gzip.open`` so the 50,000-programme document is
    never fully held in memory and each finished channel/programme element is
    detached from the root and cleared.
    """
    channels: List[ParsedChannel] = []
    channel_by_id: Dict[str, ParsedChannel] = {}
    programmes: List[ParsedProgramme] = []
    stack: List[ET.Element] = []
    root: Optional[ET.Element] = None
    root_attributes: Dict[str, str] = {}
    allowed_children = {
        "tv": {"channel", "programme"},
        "channel": {"display-name", "icon"},
        "programme": {"title", "desc", "category"},
    }
    try:
        with gzip.open(path, "rb") as stream:
            for event, element in ET.iterparse(stream, events=("start", "end")):
                if event == "start":
                    if not stack:
                        if root is not None:
                            _fail("XMLTV: multiple root elements")
                        root = element
                        if element.tag != "tv":
                            _fail(f"XMLTV: root element is <{element.tag}>, expected <tv>")
                        _validate_tv_attributes(element)
                        root_attributes = dict(element.attrib)
                    else:
                        parent_tag = stack[-1].tag
                        allowed = allowed_children.get(parent_tag)
                        if allowed is None:
                            _fail(f"XMLTV: unexpected element <{parent_tag}>")
                        if element.tag not in allowed:
                            _fail(
                                f"XMLTV: unexpected element <{element.tag}> inside <{parent_tag}>"
                            )
                    stack.append(element)
                else:
                    if not stack or stack[-1] is not element:
                        _fail("XMLTV: unbalanced element stack")
                    stack.pop()
                    parent = stack[-1] if stack else None
                    if parent is root and root is not None:
                        if element.tag == "channel":
                            channel = _parse_channel_element(element, len(channels))
                            if channel.id in channel_by_id:
                                _fail(f"XMLTV: duplicate channel id {channel.id!r}")
                            channels.append(channel)
                            channel_by_id[channel.id] = channel
                        elif element.tag == "programme":
                            programmes.append(_parse_programme_element(element))
                        else:  # pragma: no cover - guarded on start
                            _fail(f"XMLTV: unexpected root child <{element.tag}>")
                        parent.remove(element)
                        element.clear()
    except ET.ParseError as exc:
        _fail(f"XMLTV is not well-formed: {exc}")
    except (OSError, EOFError, zlib.error) as exc:
        _fail(f"cannot read XMLTV gzip stream: {exc}")
    if root is None:
        _fail("XMLTV: empty document")
    if root.tag != "tv":
        _fail("XMLTV: root element is not <tv>")
    if stack:
        _fail("XMLTV: unclosed elements at end of document")
    return {
        "channels": channels,
        "programmes": programmes,
        "root_attributes": root_attributes,
    }


# ---------------------------------------------------------------------------
# M3U parser (faithful mini-parser for the current tivirust-m3u grammar)
# ---------------------------------------------------------------------------

_M3U_ATTR_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_M3U_DURATION_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")


@dataclass(frozen=True)
class M3uEntry:
    line: int
    name: str
    epg_id: Optional[str]
    tvg_name: Optional[str]
    logo_url: Optional[str]
    group: Optional[str]
    stream_url: str


def _rust_lines(text: str) -> Iterator[str]:
    """Approximate Rust ``str::lines()`` for LF and CRLF input."""
    for raw in text.split("\n"):
        if raw.endswith("\r"):
            raw = raw[:-1]
        yield raw


def _split_m3u_title(payload: str) -> Optional[Tuple[str, str]]:
    in_quotes = False
    for index, character in enumerate(payload):
        if character == '"':
            in_quotes = not in_quotes
        elif character == "," and not in_quotes:
            return payload[:index], payload[index + 1 :]
    return None


def _is_m3u_duration(token: str) -> bool:
    if not _M3U_DURATION_RE.fullmatch(token):
        return False
    try:
        value = float(token)
    except ValueError:  # pragma: no cover - regex already guards
        return False
    return math.isfinite(value)


def _parse_m3u_extinf(payload: str, line_number: int) -> Dict[str, Optional[str]]:
    where = f"M3U line {line_number}"
    split = _split_m3u_title(payload)
    if split is None:
        _fail(f"{where}: malformed #EXTINF (no unquoted comma before the title)")
    spec, title = split
    spec = spec.lstrip()
    duration_end = next(
        (index for index, character in enumerate(spec) if character.isspace()), len(spec)
    )
    duration = spec[:duration_end]
    rest = spec[duration_end:]
    if not _is_m3u_duration(duration):
        _fail(f"{where}: invalid #EXTINF duration {duration!r}")
    attributes: Dict[str, Optional[str]] = {}
    while True:
        rest = rest.lstrip()
        if not rest:
            break
        if "=" not in rest:
            _fail(f"{where}: #EXTINF attribute without '='")
        key, after_key = rest.split("=", 1)
        if not _M3U_ATTR_KEY_RE.fullmatch(key):
            _fail(f"{where}: invalid #EXTINF attribute key {key!r}")
        if not after_key.startswith('"'):
            _fail(f"{where}: #EXTINF attribute {key!r} is not double-quoted")
        quoted = after_key[1:]
        closing = quoted.find('"')
        if closing < 0:
            _fail(f"{where}: unterminated quote in #EXTINF attribute {key!r}")
        value = quoted[:closing]
        remaining = quoted[closing + 1 :]
        if remaining and not remaining[0].isspace():
            _fail(f"{where}: text after the closing quote of attribute {key!r}")
        value = value.strip()
        attributes[key] = value if value else None
        rest = remaining
    title = title.strip()
    tvg_name = attributes.get("tvg-name")
    name = title if title else (tvg_name or "")
    if not name:
        _fail(f"{where}: empty channel name")
    return {
        "name": name,
        "epg_id": attributes.get("tvg-id"),
        "tvg_name": tvg_name,
        "logo_url": attributes.get("tvg-logo"),
        "group": attributes.get("group-title"),
    }


def _is_m3u_header(line: str) -> bool:
    if not line.startswith("#EXTM3U"):
        return False
    rest = line[len("#EXTM3U") :]
    return not rest or rest[0].isspace()


def _parse_m3u_header_attributes(rest: str) -> Dict[str, str]:
    """Parse ``key="value"`` header attributes the same strict way as EXTINF."""
    attributes: Dict[str, str] = {}
    remaining = rest
    while True:
        remaining = remaining.lstrip()
        if not remaining:
            break
        if "=" not in remaining:
            _fail("M3U header: attribute without '='")
        key, after_key = remaining.split("=", 1)
        if not _M3U_ATTR_KEY_RE.fullmatch(key):
            _fail(f"M3U header: invalid attribute key {key!r}")
        if not after_key.startswith('"'):
            _fail(f"M3U header: attribute {key!r} is not double-quoted")
        quoted = after_key[1:]
        closing = quoted.find('"')
        if closing < 0:
            _fail(f"M3U header: unterminated quote in attribute {key!r}")
        value = quoted[:closing]
        trailing = quoted[closing + 1 :]
        if trailing and not trailing[0].isspace():
            _fail(f"M3U header: text after closing quote of attribute {key!r}")
        attributes[key] = value
        remaining = trailing
    return attributes


def parse_m3u(text: str) -> Tuple[Dict[str, str], List[M3uEntry]]:
    """Parse the M3U grammar supported by ``tivirust-m3u``.

    This is a faithful Python port of the observable grammar: header, EXTINF
    duration/attributes/title rules, quote handling, EXTGRP and URL pairing.
    Unknown directives are ignored, exactly like the Rust parser.
    """
    header_attributes: Optional[Dict[str, str]] = None
    entries: List[M3uEntry] = []
    pending: Optional[Dict[str, object]] = None
    next_extgrp: Optional[str] = None
    for line_number, raw_line in enumerate(_rust_lines(text), start=1):
        line = raw_line.strip()
        if not line:
            continue
        if header_attributes is None:
            if _is_m3u_header(line):
                header_attributes = _parse_m3u_header_attributes(line[len("#EXTM3U") :])
                continue
            _fail(f"M3U line {line_number}: missing #EXTM3U header")
        if line.startswith("#EXTINF:"):
            if pending is not None:
                _fail(
                    f"M3U line {pending['line']}: #EXTINF without a following stream URL"
                )
            ext = _parse_m3u_extinf(line[len("#EXTINF:") :], line_number)
            pending = {"line": line_number, "extgrp": next_extgrp, **ext}
            next_extgrp = None
            continue
        bare = line[len("#EXTINF") :] if line.startswith("#EXTINF") else None
        if bare is not None and (not bare or bare[0].isspace() or bare[0] == ","):
            _fail(f"M3U line {line_number}: malformed #EXTINF (missing colon)")
        if line.startswith("#EXTGRP:"):
            group = line[len("#EXTGRP:") :].strip() or None
            if pending is not None:
                pending["extgrp"] = group
            else:
                next_extgrp = group
            continue
        if line.startswith("#"):
            continue
        if pending is None:
            _fail(f"M3U line {line_number}: stream URL without a preceding #EXTINF")
        entry = pending
        pending = None
        url = line.strip()
        if not url:
            _fail(f"M3U line {line_number}: empty stream URL")
        group = entry.get("group") or entry.get("extgrp")
        entries.append(
            M3uEntry(
                line=int(entry["line"]),
                name=str(entry["name"]),
                epg_id=entry.get("epg_id"),  # type: ignore[arg-type]
                tvg_name=entry.get("tvg_name"),  # type: ignore[arg-type]
                logo_url=entry.get("logo_url"),  # type: ignore[arg-type]
                group=group,  # type: ignore[arg-type]
                stream_url=url,
            )
        )
    if header_attributes is None:
        _fail("M3U line 1: missing #EXTM3U header")
    if pending is not None:
        _fail(f"M3U line {pending['line']}: #EXTINF without a following stream URL")
    if not entries:
        _fail("M3U: playlist without channels")
    return header_attributes, entries


# ---------------------------------------------------------------------------
# Dataset validation, counts and coverage
# ---------------------------------------------------------------------------


def _normalise_number(value: object) -> object:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _distribution_stats(values: Sequence[int], scope: str) -> Dict[str, object]:
    return {
        "scope": scope,
        "min": min(values),
        "max": max(values),
        "median": _normalise_number(statistics.median(values)),
        "mean": round(sum(values) / len(values), 2),
    }


def _check_text_hygiene(text: str, where: str) -> None:
    for entity in ("&amp;", "&lt;", "&gt;", "&quot;", "&apos;"):
        if entity in text:
            _fail(f"{where}: parsed text contains literal {entity!r} (double escaping?)")
    for character in text:
        code = ord(character)
        if code < 0x20 and character not in "\t\n\r":
            _fail(f"{where}: parsed text contains an XML 1.0-invalid control character")


def validate_dataset(
    parsed: Dict[str, object], entries: Sequence[M3uEntry], header_attributes: Dict[str, str]
) -> Tuple[Dict[str, int], Dict[str, object]]:
    """Validate the parsed XMLTV + M3U dataset and return counts and coverage."""
    channels: List[ParsedChannel] = parsed["channels"]  # type: ignore[assignment]
    programmes: List[ParsedProgramme] = parsed["programmes"]  # type: ignore[assignment]
    header_attributes = dict(header_attributes)

    # ---- channels -------------------------------------------------------
    if len(channels) != TOTAL_CHANNELS:
        _fail(f"expected {TOTAL_CHANNELS} XMLTV channels, found {len(channels)}")
    channel_ids = [channel.id for channel in channels]
    expected_ids = [channel_id(index) for index in range(1, TOTAL_CHANNELS + 1)]
    if channel_ids != expected_ids:
        _fail("XMLTV channel ids are not guide-0001..guide-3000 in order")
    if len({channel.name for channel in channels}) != TOTAL_CHANNELS:
        _fail("XMLTV channel display names are not unique")
    if len({channel.icon for channel in channels}) != TOTAL_CHANNELS:
        _fail("XMLTV channel icon URLs are not unique")
    name_by_channel = {channel.id: channel.name for channel in channels}
    icon_by_channel = {channel.id: channel.icon for channel in channels}
    for channel in channels:
        _check_text_hygiene(channel.name, f"channel {channel.id} display-name")

    # ---- M3U structure and cross-references -----------------------------
    if len(entries) != TOTAL_CHANNELS:
        _fail(f"expected {TOTAL_CHANNELS} M3U entries, found {len(entries)}")
    if header_attributes.get("x-tvg-url") != EPG_URL:
        _fail(
            "M3U header must declare x-tvg-url="
            f"{EPG_URL!r}; got {header_attributes.get('x-tvg-url')!r}"
        )
    check_url_policy(EPG_URL, "M3U x-tvg-url")
    extra_header_attrs = set(header_attributes) - {"x-tvg-url"}
    if extra_header_attrs:
        _fail(f"M3U header has unexpected attributes: {sorted(extra_header_attrs)}")
    m3u_ids = [entry.epg_id for entry in entries]
    if m3u_ids != channel_ids:
        _fail("M3U tvg-ids do not match XMLTV channel ids in order")
    group_by_channel: Dict[str, str] = {}
    stream_urls: set = set()
    for entry, expected_id in zip(entries, channel_ids):
        where = f"M3U line {entry.line} ({expected_id})"
        if entry.epg_id != expected_id:
            _fail(f"{where}: tvg-id {entry.epg_id!r} does not match XMLTV id {expected_id!r}")
        if entry.name != name_by_channel[expected_id]:
            _fail(
                f"{where}: title {entry.name!r} does not match XMLTV display-name "
                f"{name_by_channel[expected_id]!r}"
            )
        if entry.tvg_name != entry.name:
            _fail(f"{where}: tvg-name {entry.tvg_name!r} does not match the title")
        if entry.group is None or entry.group not in GROUPS:
            _fail(f"{where}: group-title {entry.group!r} is not a known synthetic group")
        if entry.logo_url != icon_by_channel[expected_id]:
            _fail(f"{where}: tvg-logo does not match the XMLTV channel icon")
        if entry.logo_url is None:
            _fail(f"{where}: missing tvg-logo")
        check_url_policy(entry.logo_url, f"{where} tvg-logo")
        check_url_policy(entry.stream_url, f"{where} stream URL")
        if expected_id not in entry.stream_url:
            _fail(f"{where}: stream URL does not reference the channel id")
        if entry.stream_url in stream_urls:
            _fail(f"{where}: duplicate stream URL {entry.stream_url!r}")
        stream_urls.add(entry.stream_url)
        group_by_channel[expected_id] = entry.group
        _check_text_hygiene(entry.name, f"{where} title")
    group_channel_counts = Counter(entry.group for entry in entries)
    for group in GROUPS:
        if group_channel_counts.get(group, 0) != TOTAL_CHANNELS // len(GROUPS):
            _fail(
                f"group {group!r} must have exactly {TOTAL_CHANNELS // len(GROUPS)} channels; "
                f"got {group_channel_counts.get(group, 0)}"
            )

    # ---- programmes: references, uniqueness, window, overlaps, gaps -----
    if len(programmes) != TOTAL_PROGRAMMES:
        _fail(f"expected {TOTAL_PROGRAMMES} programmes, found {len(programmes)}")
    channel_id_set = set(channel_ids)
    seen_keys: set = set()
    counts_by_channel: Counter = Counter()
    by_channel: Dict[str, List[ParsedProgramme]] = defaultdict(list)
    for programme in programmes:
        where = f"programme on {programme.channel} at {iso_utc(programme.start)}"
        if programme.channel not in channel_id_set:
            _fail(f"{where}: unknown channel reference")
        if programme.start < WINDOW_START or programme.stop > WINDOW_STOP:
            _fail(f"{where}: outside the declared window")
        key = (programme.channel, programme.start)
        if key in seen_keys:
            _fail(f"{where}: duplicate (channel, start)")
        seen_keys.add(key)
        counts_by_channel[programme.channel] += 1
        by_channel[programme.channel].append(programme)
        if programme.category not in GROUPS:
            _fail(f"{where}: category {programme.category!r} is not a known synthetic group")
        if programme.category != group_by_channel[programme.channel]:
            _fail(
                f"{where}: category {programme.category!r} does not match M3U group "
                f"{group_by_channel[programme.channel]!r}"
            )
        _check_text_hygiene(programme.title, f"{where} title")
        _check_text_hygiene(programme.description, f"{where} desc")

    if len(seen_keys) != TOTAL_PROGRAMMES:
        _fail("programme (channel, start) keys are not unique")
    # ---- channels with and without EPG ----------------------------------
    no_epg = [cid for cid in channel_ids if counts_by_channel[cid] == 0]
    expected_no_epg = [
        channel_id(index)
        for index in range(NO_EPG_EVERY, TOTAL_CHANNELS + 1, NO_EPG_EVERY)
    ]
    if no_epg != expected_no_epg:
        _fail(
            "channels without EPG must be guide-0025, guide-0050, ..., guide-3000; "
            f"got {len(no_epg)} channels ({no_epg[:5]}...)"
        )
    epg_ids = [cid for cid in channel_ids if counts_by_channel[cid] > 0]
    if len(epg_ids) != TOTAL_CHANNELS - len(no_epg):
        _fail("EPG/no-EPG partition is inconsistent")

    # ---- overlaps and gaps ----------------------------------------------
    gaps: List[Tuple[str, datetime, datetime, int]] = []
    channel_gap_set: set = set()
    for cid in channel_ids:
        records = sorted(by_channel.get(cid, []), key=lambda item: item.start)
        for previous, following in zip(records, records[1:]):
            if following.start < previous.stop:
                _fail(
                    f"overlap on {cid}: programme at {iso_utc(following.start)} starts "
                    f"before {iso_utc(previous.stop)}"
                )
            if following.start > previous.stop:
                duration = int((following.start - previous.stop).total_seconds() // 60)
                gaps.append((cid, previous.stop, following.start, duration))
                channel_gap_set.add(cid)

    gap_intentional = 0
    gap_dst = 0
    gap_duration_histogram: Counter = Counter()
    for cid, previous_stop, following_start, duration in gaps:
        zone = ZONE_BY_CHANNEL[channel_index_from_id(cid)]
        is_dst_gap = (
            ZONE_RULES[zone]["observes_dst"]
            and previous_stop == DST_SKIPPED_SLOT_START
            and following_start == DST_TRANSITION_UTC
        )
        if is_dst_gap:
            if duration != SLOT_MINUTES:
                _fail(f"DST gap on {cid} must be {SLOT_MINUTES} minutes, got {duration}")
            gap_dst += 1
            gap_duration_histogram[duration] += 1
        else:
            if duration not in (180, 210):
                _fail(
                    f"unexpected non-DST gap of {duration} minutes on {cid} "
                    f"({iso_utc(previous_stop)} -> {iso_utc(following_start)})"
                )
            gap_intentional += 1
            gap_duration_histogram[duration] += 1
    if dict(gap_duration_histogram) != EXPECTED_GAP_DURATIONS:
        _fail(
            f"gap duration histogram {dict(gap_duration_histogram)} differs from "
            f"expected {EXPECTED_GAP_DURATIONS}"
        )

    # ---- time zones, DST, offsets ---------------------------------------
    if not (WINDOW_START < DST_TRANSITION_UTC < WINDOW_STOP):
        _fail("the dataset window must contain the DST transition")
    channel_zone: Dict[str, str] = {}
    zone_counts: Dict[str, Dict[str, int]] = {
        zone: {
            "channels": 0,
            "channels_with_epg": 0,
            "channels_without_epg": 0,
            "programmes": 0,
            "programmes_before_transition": 0,
            "programmes_after_transition": 0,
            "channels_with_offset_change": 0,
        }
        for zone in ZONE_ORDER
    }
    group_counts: Dict[str, Dict[str, int]] = {
        group: {"channels": 0, "programmes": 0} for group in GROUPS
    }
    for cid in channel_ids:
        zone = ZONE_BY_CHANNEL[channel_index_from_id(cid)]
        channel_zone[cid] = zone
        zone_counts[zone]["channels"] += 1
        if counts_by_channel[cid] > 0:
            zone_counts[zone]["channels_with_epg"] += 1
        else:
            zone_counts[zone]["channels_without_epg"] += 1
        group_counts[group_by_channel[cid]]["channels"] += 1
    for programme in programmes:
        group_counts[group_by_channel[programme.channel]]["programmes"] += 1

    offsets_before: set = set()
    offsets_after: set = set()
    zone_offsets_before: Dict[str, set] = {zone: set() for zone in ZONE_ORDER}
    zone_offsets_after: Dict[str, set] = {zone: set() for zone in ZONE_ORDER}
    channel_offsets: Dict[str, set] = defaultdict(set)
    for programme in programmes:
        zone = channel_zone[programme.channel]
        where = f"programme on {programme.channel} at {iso_utc(programme.start)}"
        expected_start = zone_offset_minutes(zone, programme.start)
        expected_stop = zone_offset_minutes(zone, programme.stop)
        if programme.start_offset_minutes != expected_start:
            _fail(
                f"{where}: start offset {format_offset(programme.start_offset_minutes)} "
                f"should be {format_offset(expected_start)} for {zone}"
            )
        if programme.stop_offset_minutes != expected_stop:
            _fail(
                f"{where}: stop offset {format_offset(programme.stop_offset_minutes)} "
                f"should be {format_offset(expected_stop)} for {zone}"
            )
        if ZONE_RULES[zone]["observes_dst"] and (
            programme.start < DST_TRANSITION_UTC <= programme.stop
        ):
            _fail(f"{where}: DST-zone programme crosses the fall-back transition")
        offsets = {
            format_offset(programme.start_offset_minutes),
            format_offset(programme.stop_offset_minutes),
        }
        channel_offsets[programme.channel].update(offsets)
        if programme.stop <= DST_TRANSITION_UTC:
            zone_counts[zone]["programmes_before_transition"] += 1
            zone_offsets_before[zone].update(offsets)
            offsets_before.update(offsets)
        elif programme.start >= DST_TRANSITION_UTC:
            zone_counts[zone]["programmes_after_transition"] += 1
            zone_offsets_after[zone].update(offsets)
            offsets_after.update(offsets)
        else:
            _fail(f"{where}: programme is not wholly before or after the DST transition")
        zone_counts[zone]["programmes"] += 1
    for cid, offsets in channel_offsets.items():
        if len(offsets) > 1:
            zone_counts[channel_zone[cid]]["channels_with_offset_change"] += 1
    channels_with_offset_change = sum(
        zone_counts[zone]["channels_with_offset_change"] for zone in ZONE_ORDER
    )

    observed_before = tuple(sorted(offsets_before))
    observed_after = tuple(sorted(offsets_after))
    if observed_before != EXPECTED_OFFSETS_BEFORE:
        _fail(
            f"offsets observed before the transition are {observed_before}, "
            f"expected {EXPECTED_OFFSETS_BEFORE}"
        )
    if observed_after != EXPECTED_OFFSETS_AFTER:
        _fail(
            f"offsets observed after the transition are {observed_after}, "
            f"expected {EXPECTED_OFFSETS_AFTER}"
        )
    for phase, expected_by_zone in (
        ("before", EXPECTED_OFFSETS_BY_ZONE["before"]),
        ("after", EXPECTED_OFFSETS_BY_ZONE["after"]),
    ):
        for zone, expected_values in expected_by_zone.items():
            actual = tuple(
                sorted(
                    zone_offsets_before[zone]
                    if phase == "before"
                    else zone_offsets_after[zone]
                )
            )
            if actual != expected_values:
                _fail(
                    f"offsets observed {phase} the transition in {zone} are {actual}, "
                    f"expected {expected_values}"
                )
    for zone in ZONE_ORDER:
        for key, expected_value in EXPECTED_ZONE_STATS[zone].items():
            if zone_counts[zone][key] != expected_value:
                _fail(
                    f"zone {zone} {key} is {zone_counts[zone][key]}, expected {expected_value}"
                )
    for group in GROUPS:
        if group_counts[group]["channels"] != 250:
            _fail(f"group {group!r} channel count is {group_counts[group]['channels']}, expected 250")
        if group_counts[group]["programmes"] != EXPECTED_GROUP_PROGRAMMES[group]:
            _fail(
                f"group {group!r} programme count is {group_counts[group]['programmes']}, "
                f"expected {EXPECTED_GROUP_PROGRAMMES[group]}"
            )

    # ---- durations -------------------------------------------------------
    duration_histogram: Counter = Counter()
    for programme in programmes:
        seconds = int((programme.stop - programme.start).total_seconds())
        if seconds <= 0 or seconds % 60 != 0:
            _fail(f"programme on {programme.channel}: duration {seconds}s is not a positive minute count")
        duration_histogram[seconds // 60] += 1
    if dict(duration_histogram) != {SLOT_MINUTES: TOTAL_PROGRAMMES}:
        _fail(
            f"expected all {TOTAL_PROGRAMMES} programmes to last {SLOT_MINUTES} minutes; "
            f"got {dict(duration_histogram)}"
        )

    # ---- long titles -----------------------------------------------------
    long_programmes = [
        programme for programme in programmes if len(programme.title) >= LONG_TITLE_THRESHOLD
    ]
    long_lengths = [len(programme.title) for programme in long_programmes]
    long_over_200 = sum(1 for length in long_lengths if length >= 200)
    if not long_lengths:
        _fail("no long titles found")
    if (min(long_lengths), max(long_lengths)) != EXPECTED_LONG_TITLE_LENGTHS:
        _fail(
            f"long title lengths range from {min(long_lengths)} to {max(long_lengths)}, "
            f"expected {EXPECTED_LONG_TITLE_LENGTHS}"
        )
    if long_over_200 != EXPECTED_LONG_TITLE_OVER_200:
        _fail(f"long titles over 200 characters: {long_over_200}, expected 150")
    if len({programme.title for programme in long_programmes}) != len(long_programmes):
        _fail("long titles are not unique")
    diacritics = set("áéíóúüñÁÉÍÓÚÜÑ¿¡")
    char_counts = {
        "ampersand": sum(1 for programme in long_programmes if "&" in programme.title),
        "double_quote": sum(1 for programme in long_programmes if '"' in programme.title),
        "angle_brackets": sum(
            1 for programme in long_programmes if "<" in programme.title and ">" in programme.title
        ),
        "em_dash": sum(1 for programme in long_programmes if "—" in programme.title),
        "diacritics": sum(
            1 for programme in long_programmes if any(ch in diacritics for ch in programme.title)
        ),
        "apostrophe": sum(1 for programme in long_programmes if "'" in programme.title),
    }
    if char_counts != EXPECTED_LONG_TITLE_CHAR_COUNTS:
        _fail(
            f"long-title character coverage {char_counts} differs from "
            f"expected {EXPECTED_LONG_TITLE_CHAR_COUNTS}"
        )
    long_title_keys = [
        f"{programme.channel}@{iso_utc(programme.start)}"
        for programme in programmes
        if len(programme.title) >= LONG_TITLE_THRESHOLD
    ]

    # ---- reference split -------------------------------------------------
    if not (WINDOW_START <= REFERENCE_TIME < WINDOW_STOP):
        _fail("reference_time must lie inside the window")
    past = [programme for programme in programmes if programme.stop <= REFERENCE_TIME]
    current = [
        programme
        for programme in programmes
        if programme.start <= REFERENCE_TIME < programme.stop
    ]
    future = [programme for programme in programmes if programme.start > REFERENCE_TIME]
    if len(past) + len(current) + len(future) != TOTAL_PROGRAMMES:
        _fail("past/current/future split does not cover every programme")
    if not current:
        _fail("reference_time falls in no programme: current coverage is empty")

    # ---- empty channel-days ----------------------------------------------
    window_dates = [
        (WINDOW_START + timedelta(days=offset)).date()
        for offset in range((WINDOW_STOP - WINDOW_START).days)
    ]
    window_date_set = set(window_dates)
    empty_days_per_channel: List[int] = []
    for cid in epg_ids:
        active_dates = {programme.start.date() for programme in by_channel[cid]}
        if not active_dates <= window_date_set:
            _fail(f"channel {cid} has a programme outside the window dates")
        empty_days_per_channel.append(len(window_date_set) - len(active_dates))
    empty_days_total = sum(empty_days_per_channel)
    empty_days_min = min(empty_days_per_channel)
    empty_days_max = max(empty_days_per_channel)
    if (empty_days_min, empty_days_max) != (EXPECTED_EMPTY_DAYS["min"], EXPECTED_EMPTY_DAYS["max"]):
        _fail(
            f"empty channel-days range is {empty_days_min}..{empty_days_max}, expected "
            f"{EXPECTED_EMPTY_DAYS['min']}..{EXPECTED_EMPTY_DAYS['max']}"
        )

    # ---- per-channel programme statistics --------------------------------
    per_channel_all = [counts_by_channel[cid] for cid in channel_ids]
    per_channel_epg = [count for count in per_channel_all if count > 0]
    stats_all = _distribution_stats(per_channel_all, "all_channels")
    stats_epg = _distribution_stats(per_channel_epg, "epg_channels")
    for label, stats, expected in (
        ("all channels", stats_all, EXPECTED_PROGRAMME_STATS["all_channels"]),
        ("EPG channels", stats_epg, EXPECTED_PROGRAMME_STATS["epg_channels"]),
    ):
        for key, expected_value in expected.items():
            if stats[key] != expected_value:
                _fail(
                    f"programmes per {label} {key} is {stats[key]!r}, expected {expected_value!r}"
                )
    histogram_actual = dict(sorted(Counter(per_channel_epg).items()))
    if histogram_actual != EXPECTED_EPG_HISTOGRAM:
        _fail(
            f"programmes-per-EPG-channel histogram {histogram_actual} differs from "
            f"expected {EXPECTED_EPG_HISTOGRAM}"
        )
    stats_epg["histogram"] = {
        str(key): value for key, value in sorted(histogram_actual.items())
    }

    # ---- counts -----------------------------------------------------------
    counts: Dict[str, int] = {
        "channels": len(channels),
        "channels_with_epg": len(epg_ids),
        "channels_without_epg": len(no_epg),
        "programmes": len(programmes),
        "m3u_entries": len(entries),
        "long_titles": len(long_programmes),
        "long_titles_over_200": long_over_200,
        "gaps": len(gaps),
        "intentional_gaps": gap_intentional,
        "dst_gaps": gap_dst,
        "channels_with_gaps": len(channel_gap_set),
        "channels_with_dst_offset_change": channels_with_offset_change,
        "past_programmes": len(past),
        "current_programmes": len(current),
        "future_programmes": len(future),
        "empty_channel_days": empty_days_total,
    }
    if counts != EXPECTED_COUNTS:
        differences = {
            key: (counts.get(key), value)
            for key, value in EXPECTED_COUNTS.items()
            if counts.get(key) != value
        }
        _fail(f"headline counts differ from the expected contract: {differences}")

    # ---- coverage ---------------------------------------------------------
    coverage: Dict[str, object] = {
        "zones": {
            zone: {
                "offset_before": format_offset(ZONE_RULES[zone]["offset_before_minutes"]),
                "offset_after": format_offset(ZONE_RULES[zone]["offset_after_minutes"]),
                **zone_counts[zone],
            }
            for zone in ZONE_ORDER
        },
        "groups": {
            group: {
                "channels": group_counts[group]["channels"],
                "programmes": group_counts[group]["programmes"],
            }
            for group in GROUPS
        },
        "programmes_per_channel": stats_all,
        "programmes_per_epg_channel": stats_epg,
        "channels_without_epg": {
            "count": len(no_epg),
            "rule": "channel index divisible by 25 (i % 25 == 0); 25, 50, ..., 3000",
            "ids": no_epg,
        },
        "long_titles": {
            "threshold": LONG_TITLE_THRESHOLD,
            "count": len(long_programmes),
            "over_200": long_over_200,
            "min_length": min(long_lengths),
            "max_length": max(long_lengths),
            "character_coverage": char_counts,
            "programme_keys": long_title_keys,
        },
        "gaps": {
            "count": len(gaps),
            "intentional": {
                "count": gap_intentional,
                "rule": (
                    "every 5th EPG channel (ordinal 0, 5, 10, ...) is split into two "
                    "blocks separated by 6 empty 30-minute slots (3 h)"
                ),
                "duration_minutes_histogram": {
                    str(duration): gap_duration_histogram[duration]
                    for duration in (180, 210)
                    if gap_duration_histogram[duration]
                },
            },
            "dst": {
                "count": gap_dst,
                "duration_minutes": SLOT_MINUTES,
                "reason": (
                    "slot 2026-10-25T00:30:00Z..2026-10-25T01:00:00Z is omitted in "
                    "Europe/Madrid and Atlantic/Canary so no programme spans the fall-back"
                ),
            },
            "channels_with_gaps": len(channel_gap_set),
        },
        "reference_split": {
            "reference_time": iso_utc(REFERENCE_TIME),
            "definitions": {
                "past": "stop <= reference_time",
                "current": "start <= reference_time < stop",
                "future": "start > reference_time",
            },
            "past": len(past),
            "current": len(current),
            "future": len(future),
            "current_channels": len({programme.channel for programme in current}),
        },
        "empty_channel_days": {
            "total": empty_days_total,
            "min": empty_days_min,
            "max": empty_days_max,
            "days_in_window": len(window_dates),
            "rule": (
                "UTC dates of the 7-day window with no programme starting that day, "
                "counted over the 2880 EPG channels"
            ),
        },
        "programme_durations_minutes": {
            str(duration): count for duration, count in sorted(duration_histogram.items())
        },
        "observed_offsets": {
            "before_transition": list(observed_before),
            "after_transition": list(observed_after),
            "by_zone_before": {
                zone: sorted(zone_offsets_before[zone]) for zone in ZONE_ORDER
            },
            "by_zone_after": {
                zone: sorted(zone_offsets_after[zone]) for zone in ZONE_ORDER
            },
        },
        "offset_change_channels": {
            zone: zone_counts[zone]["channels_with_offset_change"] for zone in ZONE_ORDER
        },
    }
    return counts, coverage


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------


def _local_transition(zone: str, before: bool) -> Optional[str]:
    if not ZONE_RULES[zone]["observes_dst"]:
        return None
    key = "offset_before_minutes" if before else "offset_after_minutes"
    offset = ZONE_RULES[zone][key]
    local = DST_TRANSITION_UTC + timedelta(minutes=offset)
    numeric = format_offset(offset)
    return local.strftime("%Y-%m-%dT%H:%M:%S") + f"{numeric[:3]}:{numeric[3:]}"


def expected_dst_block() -> Dict[str, object]:
    return {
        "rule": (
            "EU summer time ends on the last Sunday of October; 2026-10-25 "
            "(Europe/Madrid 03:00 CEST -> 02:00 CET; Atlantic/Canary 02:00 WEST -> 01:00 WET)."
        ),
        "transition_utc": iso_utc(DST_TRANSITION_UTC),
        "skipped_utc_slot": {
            "start": iso_utc(DST_SKIPPED_SLOT_START),
            "stop": iso_utc(DST_TRANSITION_UTC),
            "reason": (
                "DST-observing zones omit this slot so no programme spans the fall-back; "
                "channels whose block crosses it show a 30-minute gap."
            ),
        },
        "zones": {
            zone: {
                "offset_before": format_offset(ZONE_RULES[zone]["offset_before_minutes"]),
                "offset_after": format_offset(ZONE_RULES[zone]["offset_after_minutes"]),
                "local_transition_before": _local_transition(zone, before=True),
                "local_transition_after": _local_transition(zone, before=False),
                "observes_dst": ZONE_RULES[zone]["observes_dst"],
            }
            for zone in ZONE_ORDER
        },
    }


def expected_generator_block() -> Dict[str, str]:
    return {
        "name": GENERATOR_NAME,
        "version": GENERATOR_VERSION,
        "script": "tools/fixtures/guide/generate.py",
        "runtime": "Python 3.10+ standard library only",
    }


def expected_window_block() -> Dict[str, object]:
    return {
        "start": iso_utc(WINDOW_START),
        "stop": iso_utc(WINDOW_STOP),
        "days": (WINDOW_STOP - WINDOW_START).days,
        "slot_minutes": SLOT_MINUTES,
        "slots": TOTAL_SLOTS,
    }


def build_manifest(stats: Dict[str, object]) -> Dict[str, object]:
    """Build the deterministic manifest from validated statistics."""
    gzip_info: Dict[str, object] = stats["gzip"]  # type: ignore[assignment]
    m3u_info: Dict[str, object] = stats["m3u"]  # type: ignore[assignment]
    return {
        "schema": SCHEMA,
        "area": AREA,
        "seed": SEED,
        "generator": expected_generator_block(),
        "reference_time": iso_utc(REFERENCE_TIME),
        "window": expected_window_block(),
        "dst": expected_dst_block(),
        "counts": stats["counts"],
        "coverage": stats["coverage"],
        "artifacts": [
            {
                "path": OUTPUT_XML,
                "bytes": gzip_info["bytes"],
                "sha256": gzip_info["sha256"],
                "uncompressed_bytes": gzip_info["uncompressed_bytes"],
                "uncompressed_sha256": gzip_info["uncompressed_sha256"],
            },
            {
                "path": OUTPUT_M3U,
                "bytes": m3u_info["bytes"],
                "sha256": m3u_info["sha256"],
            },
        ],
    }


def serialise_manifest(manifest: Dict[str, object]) -> bytes:
    """Serialise the manifest deterministically (sorted keys, UTF-8, LF)."""
    text = json.dumps(
        manifest,
        ensure_ascii=False,
        sort_keys=True,
        indent=2,
        allow_nan=False,
    )
    return (text + "\n").encode("utf-8")


# ---------------------------------------------------------------------------
# Generation, validation entry points and determinism check
# ---------------------------------------------------------------------------


def inspect_outputs(out_dir: Path) -> Dict[str, object]:
    """Inspect the data artifacts in ``out_dir`` and validate the dataset.

    The manifest is not consulted here: this is also used right before the
    manifest is written, so every value in it comes from the parsed artifacts.
    """
    out_dir = Path(out_dir)
    xml_path = out_dir / OUTPUT_XML
    m3u_path = out_dir / OUTPUT_M3U
    for path in (xml_path, m3u_path):
        if not path.is_file():
            _fail(f"missing output artifact: {path.name}")

    gzip_info = inspect_gzip(xml_path)

    m3u_raw = m3u_path.read_bytes()
    if m3u_raw.startswith(b"\xef\xbb\xbf"):
        _fail(f"{OUTPUT_M3U}: must not start with a UTF-8 BOM")
    if b"\r" in m3u_raw:
        _fail(f"{OUTPUT_M3U}: must use LF line endings")
    if not m3u_raw.endswith(b"\n"):
        _fail(f"{OUTPUT_M3U}: must end with a newline")
    if b"\x00" in m3u_raw:
        _fail(f"{OUTPUT_M3U}: contains a NUL byte")
    try:
        m3u_text = m3u_raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        _fail(f"{OUTPUT_M3U}: not valid UTF-8: {exc}")
    if "\n\n" in m3u_text:
        _fail(f"{OUTPUT_M3U}: unexpected blank lines in the generated lineup")
    if m3u_text.count("#EXTINF:") != TOTAL_CHANNELS:
        _fail(
            f"{OUTPUT_M3U}: expected {TOTAL_CHANNELS} #EXTINF lines, "
            f"found {m3u_text.count('#EXTINF:')}"
        )
    header_attributes, entries = parse_m3u(m3u_text)

    parsed = parse_xmltv(xml_path)
    counts, coverage = validate_dataset(parsed, entries, header_attributes)

    return {
        "gzip": gzip_info,
        "m3u": {"bytes": len(m3u_raw), "sha256": sha256_bytes(m3u_raw)},
        "counts": counts,
        "coverage": coverage,
    }


def validate_manifest_static(manifest: object) -> None:
    """Check the fixed manifest blocks and top-level shape."""
    if not isinstance(manifest, dict):
        _fail("manifest.json must contain a JSON object")
    expected_keys = {
        "schema",
        "area",
        "seed",
        "generator",
        "reference_time",
        "window",
        "dst",
        "counts",
        "coverage",
        "artifacts",
    }
    if set(manifest) != expected_keys:
        _fail(
            f"manifest top-level keys {sorted(manifest)} differ from expected "
            f"{sorted(expected_keys)}"
        )
    static_expected = {
        "schema": SCHEMA,
        "area": AREA,
        "seed": SEED,
        "generator": expected_generator_block(),
        "reference_time": iso_utc(REFERENCE_TIME),
        "window": expected_window_block(),
        "dst": expected_dst_block(),
    }
    for key, expected in static_expected.items():
        if manifest[key] != expected:
            _fail(f"manifest.{key} does not match the guide contract")
    if not isinstance(manifest["counts"], dict) or not isinstance(manifest["coverage"], dict):
        _fail("manifest.counts and manifest.coverage must be objects")
    if not isinstance(manifest["artifacts"], list):
        _fail("manifest.artifacts must be a list")


def validate_manifest_artifacts(out_dir: Path, manifest: Dict[str, object]) -> None:
    """Check artifact paths, sizes and hashes against the files on disk."""
    out_dir = Path(out_dir)
    artifacts = manifest["artifacts"]
    if not isinstance(artifacts, list) or len(artifacts) != 2:
        _fail("manifest.artifacts must list exactly guide.xml.gz and lineup.m3u")
    paths = []
    allowed_keys = {
        OUTPUT_XML: {"path", "bytes", "sha256", "uncompressed_bytes", "uncompressed_sha256"},
        OUTPUT_M3U: {"path", "bytes", "sha256"},
    }
    for artifact in artifacts:
        if not isinstance(artifact, dict):
            _fail("each manifest artifact entry must be an object")
        path_value = artifact.get("path")
        if not isinstance(path_value, str) or not path_value:
            _fail(f"artifact without a valid path: {artifact!r}")
        if path_value != Path(path_value).name or "/" in path_value or "\\" in path_value:
            _fail(f"artifact path must be a bare relative filename: {path_value!r}")
        if path_value == OUTPUT_MANIFEST:
            _fail("manifest.json must not list itself as an artifact")
        if path_value not in allowed_keys:
            _fail(f"unexpected artifact path {path_value!r}")
        expected_keys = allowed_keys[path_value]
        if set(artifact) != expected_keys:
            _fail(
                f"artifact {path_value!r} keys {sorted(artifact)} differ from expected "
                f"{sorted(expected_keys)}"
            )
        paths.append(path_value)
        file_path = out_dir / path_value
        if not file_path.is_file():
            _fail(f"artifact listed in manifest is missing: {path_value}")
        raw = file_path.read_bytes()
        if artifact.get("bytes") != len(raw):
            _fail(
                f"{path_value}: manifest bytes={artifact.get('bytes')!r} but file has {len(raw)}"
            )
        sha = artifact.get("sha256")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            _fail(f"{path_value}: manifest sha256 is not a lowercase 64-hex digest")
        if sha != sha256_bytes(raw):
            _fail(f"{path_value}: manifest sha256 does not match the file contents")
    if paths != [OUTPUT_XML, OUTPUT_M3U]:
        _fail(f"manifest.artifacts paths must be {[OUTPUT_XML, OUTPUT_M3U]} in that order; got {paths}")


def validate_outputs(out_dir: Path) -> Dict[str, object]:
    """Validate every file in ``out_dir`` against the contract and manifest."""
    out_dir = Path(out_dir)
    if not out_dir.is_dir():
        _fail(f"output directory does not exist: {out_dir}")
    for name in OUTPUT_FILES:
        if not (out_dir / name).is_file():
            _fail(f"missing required output: {name}")
    manifest_path = out_dir / OUTPUT_MANIFEST
    try:
        manifest_raw = manifest_path.read_bytes()
        manifest = json.loads(manifest_raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        _fail(f"cannot read {OUTPUT_MANIFEST}: {exc}")
    validate_manifest_static(manifest)
    assert isinstance(manifest, dict)
    validate_manifest_artifacts(out_dir, manifest)
    stats = inspect_outputs(out_dir)

    if manifest["counts"] != stats["counts"]:
        _fail("manifest.counts does not match the counts recomputed from the artifacts")
    if manifest["coverage"] != stats["coverage"]:
        _fail("manifest.coverage does not match the coverage recomputed from the artifacts")
    gzip_info: Dict[str, object] = stats["gzip"]  # type: ignore[assignment]
    m3u_info: Dict[str, object] = stats["m3u"]  # type: ignore[assignment]
    expected_artifacts = [
        {
            "path": OUTPUT_XML,
            "bytes": gzip_info["bytes"],
            "sha256": gzip_info["sha256"],
            "uncompressed_bytes": gzip_info["uncompressed_bytes"],
            "uncompressed_sha256": gzip_info["uncompressed_sha256"],
        },
        {
            "path": OUTPUT_M3U,
            "bytes": m3u_info["bytes"],
            "sha256": m3u_info["sha256"],
        },
    ]
    if manifest["artifacts"] != expected_artifacts:
        _fail("manifest.artifacts does not match the artifact metadata recomputed from disk")
    return stats


def generate_into(out_dir: Path) -> Dict[str, object]:
    """Generate artifacts, manifest and self-validate them in ``out_dir``."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    specs = build_channel_specs()
    programmes = build_programmes(specs)
    xml_bytes = render_xmltv(specs, programmes)
    m3u_bytes = render_m3u(specs)
    gzip_bytes = gzip.compress(xml_bytes, compresslevel=9, mtime=0)
    (out_dir / OUTPUT_XML).write_bytes(gzip_bytes)
    (out_dir / OUTPUT_M3U).write_bytes(m3u_bytes)
    stats = inspect_outputs(out_dir)
    manifest = build_manifest(stats)
    (out_dir / OUTPUT_MANIFEST).write_bytes(serialise_manifest(manifest))
    validate_outputs(out_dir)
    return manifest


def check_outputs(out_dir: Path) -> Dict[str, object]:
    """Validate existing outputs and prove determinism without rewriting them."""
    out_dir = Path(out_dir)
    if not out_dir.is_dir():
        _fail(f"output directory does not exist: {out_dir}; run generate.py first")
    validate_outputs(out_dir)
    before = {
        name: (
            (out_dir / name).stat().st_mtime_ns,
            sha256_bytes((out_dir / name).read_bytes()),
        )
        for name in OUTPUT_FILES
    }
    with tempfile.TemporaryDirectory(prefix="tivirust-guide-check-") as temporary_root:
        temporary_dir = Path(temporary_root) / "guide"
        generate_into(temporary_dir)
        mismatches: List[str] = []
        regenerated: Dict[str, Dict[str, object]] = {}
        for name in OUTPUT_FILES:
            existing = (out_dir / name).read_bytes()
            fresh = (temporary_dir / name).read_bytes()
            regenerated[name] = {"bytes": len(fresh), "sha256": sha256_bytes(fresh)}
            if existing != fresh:
                mismatches.append(name)
    if mismatches:
        _fail(
            "non-deterministic output: regenerated files differ from the existing ones: "
            + ", ".join(mismatches)
        )
    after = {
        name: (
            (out_dir / name).stat().st_mtime_ns,
            sha256_bytes((out_dir / name).read_bytes()),
        )
        for name in OUTPUT_FILES
    }
    if before != after:
        _fail("--check modified the existing output directory")
    hashes = {
        name: {"bytes": (out_dir / name).stat().st_size, "sha256": after[name][1]}
        for name in OUTPUT_FILES
    }
    return {
        "hashes": hashes,
        "regenerated": regenerated,
        "unchanged": True,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def display_path(path: Path) -> str:
    """Show a repo-relative path when possible (never written into artifacts)."""
    resolved = path.resolve()
    cwd = Path.cwd().resolve()
    try:
        return resolved.relative_to(cwd).as_posix()
    except ValueError:
        return str(resolved)


def _print_artifact_summary(out_dir: Path) -> None:
    for name in OUTPUT_FILES:
        raw = (out_dir / name).read_bytes()
        print(f"  {name:<14} {len(raw):>9} bytes  sha256={sha256_bytes(raw)}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="generate.py",
        description=(
            "Generate and validate the deterministic TiviRust guide/EPG fixture "
            "(3,000 channels, 50,000 programmes)."
        ),
    )
    parser.add_argument(
        "--out",
        metavar="DIR",
        type=Path,
        default=DEFAULT_OUT,
        help=(
            "output directory (default: tools/fixtures/out/guide, resolved from "
            "this script). Relative paths are resolved from the current directory."
        ),
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=(
            "validate the existing output and prove determinism by regenerating "
            "into a temporary directory; never rewrite the output directory"
        ),
    )
    args = parser.parse_args(argv)
    out_dir: Path = args.out
    try:
        if args.check:
            started = time.perf_counter()
            result = check_outputs(out_dir)
            elapsed = time.perf_counter() - started
            print(f"Guide fixture validation: OK ({display_path(out_dir)})")
            print("Determinism: regenerated in a temporary directory; 3/3 files byte-identical")
            print("Existing output directory left untouched")
            hashes = result["hashes"]
            assert isinstance(hashes, dict)
            for name in OUTPUT_FILES:
                info = hashes[name]
                print(f"  {name:<14} {info['bytes']:>9} bytes  sha256={info['sha256']}")
            print(f"Elapsed: {elapsed:.2f}s")
            return 0
        started = time.perf_counter()
        manifest = generate_into(out_dir)
        elapsed = time.perf_counter() - started
        counts = manifest["counts"]
        assert isinstance(counts, dict)
        print(
            f"Generated {counts['channels']} channels and {counts['programmes']} programmes "
            f"in {elapsed:.2f}s: {display_path(out_dir)}"
        )
        _print_artifact_summary(out_dir)
        print("Validation: OK (XMLTV, M3U, counts, DST/offsets, gaps, long titles, hashes, hosts)")
        return 0
    except FixtureError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    except BrokenPipeError:  # pragma: no cover - CLI ergonomics
        return 1


if __name__ == "__main__":
    sys.exit(main())
