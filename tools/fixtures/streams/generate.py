#!/usr/bin/env python3
"""Deterministic synthetic stream fixtures for AG-009 (TiviRust).

Generates the 26 stream scenarios described by the versioned matrix
``scenarios.json`` (20 playable: S01-S14 + S21-S26; 4 error + 2 recovery:
S15-S20) and writes the media, playlists, subtitles and catalogue under
``tools/fixtures/out/streams`` (ignored by Git).  Everything
is synthetic: video comes from ffmpeg's ``testsrc2`` + ``hue`` filters, audio
from ``sine``, subtitles and catch-up text are invented in this file.

No external URLs are stored in any artifact.  Text artifacts use only relative
URIs or the allowed loopback/reserved endpoints; H.264 SEI NAL units (which
would carry libx264's version banner with its project URL) are stripped with
``-bsf:v filter_units=remove_types=6`` and x265 is silenced with ``info=0``,
so binary media contains zero http(s) URLs.  The output is not an exception.

The generator is offline and clock-independent: it never opens a socket,
never resolves DNS and never uses the wall clock.  All paths are resolved from
this file, so it behaves the same from any working directory.

Usage
-----
    python3 tools/fixtures/streams/generate.py [--out DIR]
        Build every scenario from scratch, self-validate (counts, URL policy,
        ffprobe, full ffmpeg decoding, fault-injection planning) and write
        ``manifest.json``.

    python3 tools/fixtures/streams/generate.py --check [--out DIR]
        Validate the existing output and prove byte-for-byte determinism by
        regenerating everything into a temporary directory and comparing
        hashes.  Never rewrites ``--out``.

Options
-------
    --out DIR   Output directory (default: tools/fixtures/out/streams,
                resolved from this script; a relative DIR is resolved from the
                current directory).
    --check     Check mode described above.
    -h, --help  Show this help.

Requirements: Python 3.10 standard library plus ``ffmpeg`` and ``ffprobe``
8.0.1 (libx264/libx265/aac/ac3/mp2 in the FFmpeg build).  No third-party
Python packages, no network.  Output bytes depend on the FFmpeg build; the
manifest records the ffmpeg/ffprobe versions.  The fault-injection server
``serve.py`` is never started here; its pure planning logic is imported and
checked without opening sockets.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, NoReturn, Sequence
from urllib.parse import urlsplit

SCRIPT_DIR = Path(__file__).resolve().parent
SCENARIOS_PATH = SCRIPT_DIR / "scenarios.json"
DEFAULT_OUT = SCRIPT_DIR.parent / "out" / "streams"
REPO_ROOT = SCRIPT_DIR.parents[2]

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
try:
    import serve as fixture_server
except Exception as _serve_error:  # pragma: no cover - reported with context in main()
    fixture_server = None  # type: ignore[assignment]
    _SERVE_IMPORT_ERROR: str | None = str(_serve_error)
else:
    _SERVE_IMPORT_ERROR = None

# ---------------------------------------------------------------------------
# Fixed constants (the matrix must agree with these; see validate_matrix)
# ---------------------------------------------------------------------------

SEED = 20261224
LOOPBACK_HOST = "127.0.0.1"
LOOPBACK_PORT = 8765
BASE_URL = f"http://{LOOPBACK_HOST}:{LOOPBACK_PORT}"
LOOPBACK = {"host": LOOPBACK_HOST, "port": LOOPBACK_PORT, "base_url": BASE_URL + "/"}
SCHEMA_MATRIX = "tivirust.fixtures.streams.scenarios.v1"
SCHEMA_MANIFEST = "tivirust.fixtures.streams.manifest.v1"
GENERATOR_REL = "tools/fixtures/streams/generate.py"
SERVER_REL = "tools/fixtures/streams/serve.py"
CAPTURE_PROJECT_REL = "tools/fixtures/streams"

EXPECTED_IDS = [f"S{i:02d}" for i in range(1, 27)]
EXPECTED_COUNTS = {"scenarios": 26, "playable": 20, "error": 4, "recovery": 2}
EXPECTED_FAMILIES_PLAYABLE = {
    "hls-live",
    "hls-vod",
    "mpegts-progressive",
    "vod-mp4",
    "catch-up",
}
EXPECTED_CATEGORY_BY_FAMILY = {
    "hls-live": "live",
    "hls-vod": "vod",
    "mpegts-progressive": "progressive",
    "vod-mp4": "vod",
    "catch-up": "catch-up",
}
EXPECTED_AUDIO_CONFIGS = {("aac", 2), ("aac", 6), ("ac3", 6), ("mp2", 2)}
EXPECTED_FAILURE_MODES = {
    "http-404",
    "timeout-stall",
    "malformed-playlist",
    "transient-503-then-200",
    "midstream-drop-once-then-retry",
    "dns-invalid",
}
EXPECTED_ERROR_MODES = {"http-404", "timeout-stall", "malformed-playlist", "dns-invalid"}
EXPECTED_RECOVERY_MODES = {"transient-503-then-200", "midstream-drop-once-then-retry"}
FAILURE_MODE_TO_KIND = {
    "http-404": "http_404",
    "timeout-stall": "stall",
    "malformed-playlist": "malformed_playlist",
    "transient-503-then-200": "transient_503",
    "midstream-drop-once-then-retry": "drop_once_truncated_segment",
    "dns-invalid": "dns_nxdomain",
}
EXPECTED_FAULT_KINDS = set(FAILURE_MODE_TO_KIND.values())
EXPECTED_SUBTITLE_TYPES = {"webvtt", "mov_text", "srt"}
EXPECTED_SUBTITLE_DELIVERIES = {"in-band-hls", "embedded", "sidecar"}

SCENARIO_KEYS = {
    "id",
    "slug",
    "title",
    "family",
    "category",
    "protocol",
    "container",
    "expected",
    "failure_mode",
    "url",
    "path",
    "auxiliary_urls",
    "duration_seconds",
    "live",
    "video",
    "audio",
    "subtitles",
    "variants",
    "fault",
    "synthetic_source",
    "expected_behavior",
    "notes",
    "artifacts",
}

# Policy: zero external URLs in every generated artifact.  Text artifacts may
# only contain the loopback / .invalid / .test URLs accepted by
# parse_allowed_url (currently just the loopback base and iptv.invalid in
# scenarios.json; playlists, subtitles and the catch-up catalogue use relative
# URIs).  Binary media must contain no http(s) URL at all and no encoder
# banner: H.264 bitstreams would normally carry libx264's SEI version banner
# (which includes its project URL), so _video_codec_args strips SEI NAL units
# (type 6) with the filter_units bitstream filter; x265 is silenced with
# info=0.  There are no allowlisted URL exceptions.
TEXT_SUFFIXES = {".json", ".m3u8", ".vtt", ".srt", ".txt"}
SAFE_ARTIFACT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")
HOST_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
URL_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://[^\s\"'<>()\[\]{}]+")
# Raw byte scans for binary media: any http(s):// sequence, or any encoder
# banner marker, is a validation failure.  The banner markers also catch a
# split or truncated URL left behind if SEI removal regresses.
HTTP_URL_BYTES_RE = re.compile(rb"https?://", re.IGNORECASE)
ENCODER_BANNER_MARKERS = (b"videolan", b"x265.org", b"x264 - core")
FORBIDDEN_ABS_MARKERS = (
    b"/Users/",
    b"/private/tmp/",
    b"/var/folders/",
    b"file:///",
)
FORBIDDEN_TEXT_RE = re.compile(
    r"(?i)(password|passwd|api[_-]?key|bearer\s|authorization:|token=)"
)
FORBIDDEN_BRAND_RE = re.compile(r"(?i)tivimate")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

# Subtitle cues (invented Spanish sentences, seconds on the media timeline).
SUBTITLE_CUES = ((0.5, 3.5, "primera frase"), (4.2, 7.5, "segunda frase"))


class GenerateError(Exception):
    """User-facing error: printed as ``error: ...`` without a traceback."""


def require(condition: Any, message: str) -> None:
    if not condition:
        raise GenerateError(message)


def fail(message: str) -> NoReturn:
    raise GenerateError(message)


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------

_TOOL_ENV: dict[str, str] | None = None
_PROBE_CALLS = 0
_DECODE_CALLS = 0
_FFMPEG_CALLS = 0


def _env() -> dict[str, str]:
    """Environment for child tools: no locale/timezone influence, no proxies."""
    global _TOOL_ENV
    if _TOOL_ENV is None:
        env = os.environ.copy()
        env.update({"TZ": "UTC", "LC_ALL": "C", "LANG": "C"})
        _TOOL_ENV = env
    return _TOOL_ENV


def tool_path(name: str) -> str:
    found = shutil.which(name)
    if not found:
        fail(
            f"no se encontró {name!r} en PATH; el generador necesita ffmpeg y ffprobe 8.0.1 instalados"
        )
    return found


def run_ffmpeg(args: Sequence[str]) -> None:
    global _FFMPEG_CALLS
    command = [
        tool_path("ffmpeg"),
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-y",
        *args,
    ]
    proc = subprocess.run(
        command,
        capture_output=True,
        text=True,
        env=_env(),
        check=False,
    )
    _FFMPEG_CALLS += 1
    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        if len(stderr) > 1800:
            stderr = stderr[-1800:]
        fail(f"ffmpeg falló (código {proc.returncode}): {stderr or 'sin diagnóstico'}")


def _first_version_line(name: str) -> str:
    proc = subprocess.run(
        [tool_path(name), "-version"],
        capture_output=True,
        text=True,
        env=_env(),
        check=False,
    )
    if proc.returncode != 0:
        fail(f"{name} -version falló (código {proc.returncode})")
    lines = (proc.stdout or "").splitlines()
    return lines[0].strip() if lines else ""


def tool_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    for name in ("ffmpeg", "ffprobe"):
        first = _first_version_line(name)
        match = re.search(r"version\s+(\S+)", first)
        if not match:
            fail(f"no se pudo leer la versión de {name} en {first!r}")
        versions[name] = match.group(1)
    return versions


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def probe_json(target: Path) -> dict:
    """Run ffprobe on a local file/playlist and return its JSON."""
    global _PROBE_CALLS
    proc = subprocess.run(
        [
            tool_path("ffprobe"),
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(target),
        ],
        capture_output=True,
        text=True,
        env=_env(),
        check=False,
    )
    _PROBE_CALLS += 1
    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        fail(f"ffprobe falló sobre {target.name}: {stderr or 'sin diagnóstico'}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as error:
        fail(f"ffprobe devolvió JSON inválido para {target.name}: {error}")


def ffprobe_returncode(target: Path) -> tuple[int, str]:
    """Run ffprobe and return (returncode, stderr) without raising."""
    global _PROBE_CALLS
    try:
        proc = subprocess.run(
            [
                tool_path("ffprobe"),
                "-v",
                "error",
                "-show_entries",
                "format=format_name",
                "-of",
                "json",
                str(target),
            ],
            capture_output=True,
            text=True,
            env=_env(),
            timeout=60,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    _PROBE_CALLS += 1
    return proc.returncode, (proc.stderr or "").strip()


# ---------------------------------------------------------------------------
# URL / domain policy
# ---------------------------------------------------------------------------


def parse_allowed_url(url: str, *, context: str) -> dict[str, str]:
    """Validate one URL against the loopback / reserved-domain policy."""
    require(isinstance(url, str) and url != "", f"{context}: URL vacía o no textual")
    require(url == url.strip(), f"{context}: URL con espacios alrededor: {url!r}")
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as error:
        fail(f"{context}: URL inválida {url!r}: {error}")
    require(parts.scheme == "http", f"{context}: solo se permite http en {url!r}")
    require(parts.username is None and parts.password is None, f"{context}: prohibidas credenciales en {url!r}")
    require("@" not in parts.netloc, f"{context}: prohibido '@' en {url!r}")
    require(parts.query == "", f"{context}: no se permiten query strings en {url!r}")
    require(parts.fragment == "", f"{context}: no se permiten fragmentos en {url!r}")
    host = parts.hostname
    require(isinstance(host, str) and host != "", f"{context}: URL sin host: {url!r}")
    require(host == host.lower(), f"{context}: host en minúsculas obligatorio: {url!r}")
    if host == LOOPBACK_HOST:
        require(
            parts.netloc == f"{LOOPBACK_HOST}:{LOOPBACK_PORT}" and port == LOOPBACK_PORT,
            f"{context}: el loopback solo se admite como {LOOPBACK_HOST}:{LOOPBACK_PORT} en {url!r}",
        )
        require(
            parts.path.startswith("/"),
            f"{context}: ruta de loopback inválida en {url!r}",
        )
        require(".." not in parts.path.split("/"), f"{context}: '..' prohibido en {url!r}")
        return {"kind": "loopback", "host": host, "path": parts.path, "url": url}
    if host.endswith(".invalid") or host.endswith(".test"):
        require(
            parts.netloc == host and port is None,
            f"{context}: los dominios reservados no llevan puerto ni credenciales: {url!r}",
        )
        labels = host.split(".")
        require(
            len(labels) >= 2 and all(HOST_LABEL_RE.match(label) for label in labels),
            f"{context}: host reservado inválido {host!r}",
        )
        require(
            parts.path.startswith("/") and len(parts.path) > 1,
            f"{context}: ruta inválida en {url!r}",
        )
        require(".." not in parts.path.split("/"), f"{context}: '..' prohibido en {url!r}")
        return {"kind": "reserved", "host": host, "path": parts.path, "url": url}
    fail(
        f"{context}: host prohibido {host!r} en {url!r}; solo se admite "
        f"{LOOPBACK_HOST}:{LOOPBACK_PORT} o sufijos reservados .invalid/.test"
    )


def validate_text_urls(text: str, *, context: str) -> None:
    for match in URL_RE.finditer(text):
        url = match.group(0).rstrip(".,;:")
        parse_allowed_url(url, context=context)


# ---------------------------------------------------------------------------
# Scenario matrix validation
# ---------------------------------------------------------------------------


def counts_from_scenarios(scenarios: Sequence[dict]) -> dict[str, int]:
    counts = {"scenarios": len(scenarios), "playable": 0, "error": 0, "recovery": 0}
    for scenario in scenarios:
        expected = scenario.get("expected")
        if expected not in ("playable", "error", "recovery"):
            fail(f"escenario {scenario.get('id')}: expected inesperado {expected!r}")
        counts[expected] += 1
    return counts


def validate_video_meta(video: Any, *, context: str) -> None:
    require(isinstance(video, dict), f"{context}: video debe ser un objeto")
    for key in ("codec", "label", "profile", "width", "height", "fps", "pix_fmt"):
        require(key in video, f"{context}: falta video.{key}")
    require(video["codec"] in ("h264", "hevc"), f"{context}: códec de vídeo no soportado {video['codec']!r}")
    require(
        (video["width"], video["height"]) in {(1920, 1080), (1280, 720), (3840, 2160)},
        f"{context}: resolución inesperada {video['width']}x{video['height']}",
    )
    require(video["fps"] in (25, 50), f"{context}: fps inesperados {video['fps']!r}")
    require(isinstance(video["label"], str) and video["label"], f"{context}: video.label vacío")
    if video["codec"] == "h264":
        require(video["profile"] == "High", f"{context}: H.264 debe ser High")
        require(video["pix_fmt"] == "yuv420p", f"{context}: H.264 debe ser yuv420p (8 bits)")
    else:
        require(video["profile"] in ("Main", "Main 10"), f"{context}: perfil HEVC inesperado")
        expected_pix = "yuv420p10le" if video["profile"] == "Main 10" else "yuv420p"
        require(video["pix_fmt"] == expected_pix, f"{context}: pix_fmt incoherente con el perfil HEVC")


def validate_audio_meta(audio: Any, *, context: str, artifacts: set[str]) -> None:
    require(isinstance(audio, dict), f"{context}: cada pista de audio debe ser un objeto")
    for key in ("codec", "label", "channels", "channel_layout", "sample_rate", "language", "role", "default"):
        require(key in audio, f"{context}: falta audio.{key}")
    require(audio["codec"] in ("aac", "ac3", "mp2"), f"{context}: códec de audio inesperado {audio['codec']!r}")
    require(audio["channels"] in (2, 6), f"{context}: canales inesperados")
    require(audio["channel_layout"] in ("stereo", "5.1"), f"{context}: layout inesperado")
    require(
        (audio["channels"], audio["channel_layout"]) in {(2, "stereo"), (6, "5.1")},
        f"{context}: canales/layout incoherentes",
    )
    require(audio["sample_rate"] == 48000, f"{context}: sample_rate debe ser 48000")
    require(isinstance(audio["language"], str) and re.fullmatch(r"[a-z]{3}", audio["language"]), f"{context}: idioma inválido")
    require(audio["role"] in ("main", "alternate"), f"{context}: role inválido")
    require(isinstance(audio["default"], bool), f"{context}: default debe ser booleano")
    require(isinstance(audio["label"], str) and audio["label"], f"{context}: audio.label vacío")
    if audio["role"] == "alternate":
        require(audio.get("name"), f"{context}: audio alternativo sin name")
        require(audio.get("group") == "aud", f"{context}: audio alternativo sin grupo 'aud'")
        require(audio.get("playlist") in artifacts, f"{context}: playlist de audio alternativo no declarada")


def _safe_artifact_path(rel: Any, *, context: str) -> str:
    require(isinstance(rel, str) and bool(rel), f"{context}: ruta de artefacto vacía")
    require(rel == rel.strip(), f"{context}: ruta con espacios alrededor: {rel!r}")
    require(SAFE_ARTIFACT_RE.match(rel) is not None, f"{context}: ruta de artefacto no permitida: {rel!r}")
    require("//" not in rel and "/./" not in rel and "/../" not in rel and not rel.endswith("/"), f"{context}: ruta no normalizada: {rel!r}")
    require(rel not in ("manifest.json", "scenarios.json"), f"{context}: {rel} está reservado")
    return rel


def validate_matrix(doc: Any) -> None:
    """Validate scenarios.json (contract, policy, coverage, IDs, counts)."""
    require(isinstance(doc, dict), "scenarios.json debe ser un objeto JSON")
    require(doc.get("schema") == SCHEMA_MATRIX, f"schema inesperado: {doc.get('schema')!r}")
    require(doc.get("area") == "streams", "area debe ser 'streams'")
    require(doc.get("seed") == SEED, f"seed debe ser {SEED}")
    require(doc.get("loopback") == LOOPBACK, f"loopback debe ser {LOOPBACK}")
    require(doc.get("generator") == GENERATOR_REL, "generator inesperado en la matriz")
    require(doc.get("server") == SERVER_REL, "server inesperado en la matriz")
    policy = doc.get("policy")
    require(isinstance(policy, dict), "falta policy en la matriz")
    require(policy.get("real_domains_forbidden") is True, "policy.real_domains_forbidden debe ser true")
    require(policy.get("network_access_during_generation") is False, "policy.network_access_during_generation debe ser false")
    media = doc.get("media")
    require(isinstance(media, dict) and media.get("synthetic") is True, "media.synthetic debe ser true")
    require(doc.get("expected_counts") == EXPECTED_COUNTS, f"expected_counts debe ser {EXPECTED_COUNTS}")

    scenarios = doc.get("scenarios")
    require(isinstance(scenarios, list), "scenarios debe ser una lista")
    require(
        len(scenarios) == EXPECTED_COUNTS["scenarios"],
        f"se esperaban exactamente {EXPECTED_COUNTS['scenarios']} escenarios; hay {len(scenarios)}",
    )
    ids = [s.get("id") if isinstance(s, dict) else None for s in scenarios]
    require(ids == EXPECTED_IDS, f"IDs/orden inesperados: {ids}")

    all_artifacts: dict[str, str] = {}
    slugs: set[str] = set()
    actual_counts = counts_from_scenarios(scenarios)
    require(actual_counts == EXPECTED_COUNTS, f"conteos esperados {EXPECTED_COUNTS}; obtenidos {actual_counts}")

    playable: list[dict] = []
    errors: list[dict] = []
    recoveries: list[dict] = []

    for scenario in scenarios:
        sid = scenario["id"]
        ctx = f"escenario {sid}"
        require(set(scenario.keys()) == SCENARIO_KEYS, f"{ctx}: claves inesperadas {sorted(set(scenario.keys()) ^ SCENARIO_KEYS)}")
        slug = scenario["slug"]
        require(isinstance(slug, str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) is not None, f"{ctx}: slug inválido {slug!r}")
        require(slug not in slugs, f"{ctx}: slug duplicado {slug!r}")
        slugs.add(slug)
        require(isinstance(scenario["title"], str) and scenario["title"].strip(), f"{ctx}: title vacío")
        require(isinstance(scenario["expected_behavior"], str) and len(scenario["expected_behavior"]) > 20, f"{ctx}: expected_behavior vacío")
        require(isinstance(scenario["notes"], str) and scenario["notes"].strip(), f"{ctx}: notes vacío")
        require(isinstance(scenario["protocol"], str) and scenario["protocol"].strip(), f"{ctx}: protocol vacío")
        require(scenario["container"] is None or isinstance(scenario["container"], str), f"{ctx}: container inválido")

        expected = scenario["expected"]
        require(expected in ("playable", "error", "recovery"), f"{ctx}: expected inválido")
        family = scenario["family"]
        category = scenario["category"]
        failure_mode = scenario["failure_mode"]
        fault = scenario["fault"]
        artifacts = scenario["artifacts"]
        require(isinstance(artifacts, list), f"{ctx}: artifacts debe ser lista")
        require(artifacts == sorted(artifacts), f"{ctx}: artifacts debe estar ordenado")
        require(len(artifacts) == len(set(artifacts)), f"{ctx}: artifacts duplicados")
        artifact_set: set[str] = set()
        for rel in artifacts:
            safe = _safe_artifact_path(rel, context=ctx)
            require(safe not in all_artifacts, f"{ctx}: artefacto {safe!r} ya declarado por {all_artifacts.get(safe)}")
            all_artifacts[safe] = sid
            artifact_set.add(safe)

        # --- URL / path policy -------------------------------------------------
        url = scenario["url"]
        parsed_url = parse_allowed_url(url, context=f"{ctx}.url")
        path = scenario["path"]
        require(isinstance(path, str) and path == parsed_url["path"], f"{ctx}: path no coincide con la URL")
        require(path.startswith("/") and len(path) > 1 and ".." not in path.split("/"), f"{ctx}: path inválido")
        aux = scenario["auxiliary_urls"]
        require(isinstance(aux, list), f"{ctx}: auxiliary_urls debe ser lista")
        parsed_aux = [parse_allowed_url(item, context=f"{ctx}.auxiliary_urls") for item in aux]
        require(len(aux) == len(set(aux)), f"{ctx}: auxiliary_urls duplicadas")

        if parsed_url["kind"] == "reserved":
            require(expected == "error", f"{ctx}: solo los escenarios de error pueden usar dominios reservados")
            require(failure_mode == "dns-invalid", f"{ctx}: un dominio reservado debe corresponder a dns-invalid")
            require(family == "dns-invalid", f"{ctx}: familia inesperada para DNS reservado")
            require(artifacts == [] and aux == [], f"{ctx}: el escenario DNS no debe declarar artefactos ni URLs auxiliares")
        else:
            require(not parsed_url["host"].endswith(".invalid"), f"{ctx}: host reservado inesperado")

        # Every loopback URL must point at a declared artifact, except the
        # synthetic 404 prefix which deliberately has no file behind it.
        fault_prefix = fault.get("path_prefix") if isinstance(fault, dict) and fault.get("kind") == "http_404" else None
        for item in [parsed_url, *parsed_aux]:
            if item["kind"] != "loopback":
                continue
            rel = item["path"].lstrip("/")
            if fault_prefix and item["path"].startswith(fault_prefix):
                continue
            require(
                rel in artifact_set,
                f"{ctx}: la URL de loopback {item['url']} no corresponde a ningún artefacto declarado ({rel})",
            )

        # --- expected / failure mode / fault ----------------------------------
        if expected == "playable":
            playable.append(scenario)
            require(failure_mode is None and fault is None, f"{ctx}: un escenario reproducible no lleva failure_mode ni fault")
            require(family in EXPECTED_FAMILIES_PLAYABLE, f"{ctx}: familia de reproducible inesperada {family!r}")
            require(category == EXPECTED_CATEGORY_BY_FAMILY[family], f"{ctx}: category incoherente con family")
            require(parsed_url["kind"] == "loopback", f"{ctx}: los escenarios reproducibles usan loopback")
            require(not scenario["auxiliary_urls"] or all(a["kind"] == "loopback" for a in parsed_aux), f"{ctx}: auxiliares no loopback")
        elif expected == "error":
            errors.append(scenario)
            require(category == "error", f"{ctx}: category debe ser error")
            require(family in ("fault-injection", "dns-invalid"), f"{ctx}: familia de error inesperada {family!r}")
            require(failure_mode in EXPECTED_ERROR_MODES, f"{ctx}: failure_mode de error inesperado {failure_mode!r}")
        else:
            recoveries.append(scenario)
            require(category == "recovery", f"{ctx}: category debe ser recovery")
            require(family == "fault-injection", f"{ctx}: familia de recuperación inesperada {family!r}")
            require(failure_mode in EXPECTED_RECOVERY_MODES, f"{ctx}: failure_mode de recuperación inesperado {failure_mode!r}")

        if expected != "playable":
            require(family != "dns-invalid" or failure_mode == "dns-invalid", f"{ctx}: dns-invalid incoherente")
            require(isinstance(fault, dict), f"{ctx}: falta fault")
            require(fault.get("kind") == FAILURE_MODE_TO_KIND[failure_mode], f"{ctx}: fault.kind incoherente con failure_mode")
        else:
            require(isinstance(fault, dict) is False, f"{ctx}: fault debe ser null")

        # --- media metadata ----------------------------------------------------
        video = scenario["video"]
        audio = scenario["audio"]
        require(isinstance(audio, list), f"{ctx}: audio debe ser lista")
        if expected == "playable":
            require(video is not None, f"{ctx}: falta video")
            validate_video_meta(video, context=ctx)
            require(len(audio) >= 1, f"{ctx}: falta audio")
            for index, entry in enumerate(audio):
                validate_audio_meta(entry, context=f"{ctx}.audio[{index}]", artifacts=artifact_set)
            roles = [entry["role"] for entry in audio]
            require("main" in roles or family == "hls-vod" and all(role == "alternate" for role in roles), f"{ctx}: rol de audio inesperado")
        else:
            if video is not None:
                validate_video_meta(video, context=ctx)
            for index, entry in enumerate(audio):
                validate_audio_meta(entry, context=f"{ctx}.audio[{index}]", artifacts=artifact_set)
            if video is None:
                require(audio == [], f"{ctx}: audio sin vídeo")
                require(not scenario["live"], f"{ctx}: live sin vídeo")

        duration = scenario["duration_seconds"]
        live = scenario["live"]
        require(isinstance(live, bool), f"{ctx}: live debe ser booleano")
        if video is not None:
            require(isinstance(duration, (int, float)) and not isinstance(duration, bool), f"{ctx}: duration_seconds inválido")
            require(4 <= duration <= 20, f"{ctx}: duración fuera de 4-20 s ({duration})")
        else:
            require(duration is None, f"{ctx}: duración sin medios")
        if family == "hls-live":
            require(live is True and expected == "playable", f"{ctx}: hls-live debe ser live y reproducible")
        else:
            require(live is False, f"{ctx}: solo hls-live puede ser live")

        # --- subtitles ----------------------------------------------------------
        subtitles = scenario["subtitles"]
        require(isinstance(subtitles, list), f"{ctx}: subtitles debe ser lista")
        if expected != "playable":
            require(subtitles == [], f"{ctx}: los escenarios de fallo no llevan subtítulos")
        for index, sub in enumerate(subtitles):
            require(isinstance(sub, dict), f"{ctx}: subtitles[{index}] debe ser objeto")
            stype = sub.get("type")
            delivery = sub.get("delivery")
            require(stype in EXPECTED_SUBTITLE_TYPES, f"{ctx}: tipo de subtítulo inesperado {stype!r}")
            require(delivery in EXPECTED_SUBTITLE_DELIVERIES, f"{ctx}: entrega de subtítulo inesperada {delivery!r}")
            require(sub.get("language") == "spa", f"{ctx}: los subtítulos sintéticos son 'spa'")
            require(isinstance(sub.get("label"), str) and sub["label"], f"{ctx}: subtítulo sin label")
            if delivery == "in-band-hls":
                require(stype == "webvtt" and family == "hls-vod", f"{ctx}: in-band-hls debe ser WebVTT en HLS VOD")
                require(sub.get("group") == "subs", f"{ctx}: grupo de subtítulos debe ser 'subs'")
                require(sub.get("playlist") in artifact_set, f"{ctx}: playlist de subtítulos no declarada")
                segs = sub.get("segments")
                require(isinstance(segs, list) and len(segs) >= 1, f"{ctx}: faltan segmentos VTT")
                for seg in segs:
                    require(seg in artifact_set, f"{ctx}: segmento VTT no declarado {seg!r}")
            elif delivery == "embedded":
                require(stype == "mov_text" and family == "vod-mp4", f"{ctx}: embedded debe ser mov_text en MP4")
            else:
                require(stype in ("srt", "webvtt") and family == "vod-mp4", f"{ctx}: sidecar debe ser SRT/WebVTT en MP4")
                require(sub.get("path") in artifact_set, f"{ctx}: sidecar no declarado")

        # --- variants ----------------------------------------------------------
        variants = scenario["variants"]
        require(isinstance(variants, list), f"{ctx}: variants debe ser lista")
        if variants:
            require(sid in ("S05", "S23"), f"{ctx}: variantes solo en los escenarios ABR S05 y S23")
            require(family in ("hls-vod", "hls-live"), f"{ctx}: variantes en familia inesperada {family!r}")
            require(len(variants) >= 2, f"{ctx}: ABR necesita al menos 2 variantes")
            for index, variant in enumerate(variants):
                require(isinstance(variant, dict), f"{ctx}: variants[{index}] debe ser objeto")
                for key in ("id", "width", "height", "fps", "video_codec", "playlist"):
                    require(key in variant, f"{ctx}: falta variants[{index}].{key}")
                require(variant["playlist"] in artifact_set, f"{ctx}: playlist de variante no declarada")
            require(
                [(variant["width"], variant["height"]) for variant in variants]
                == [(1920, 1080), (1280, 720)],
                f"{ctx}: variantes inesperadas {[(v['width'], v['height']) for v in variants]}",
            )
            require(
                all(variant["fps"] == 25 and variant["video_codec"] == "h264" for variant in variants),
                f"{ctx}: las variantes ABR deben ser H.264 a 25 fps",
            )
        if sid in ("S05", "S23"):
            require(len(variants) == 2, f"{ctx}: {sid} debe declarar 2 variantes")

        # --- synthetic source --------------------------------------------------
        source = scenario["synthetic_source"]
        if video is not None:
            require(isinstance(source, dict), f"{ctx}: falta synthetic_source")
            require(source.get("pattern") == "testsrc2", f"{ctx}: patrón sintético inesperado")
            require(isinstance(source.get("hue_deg"), int) and 0 <= source["hue_deg"] <= 359, f"{ctx}: hue_deg inválido")
            require(isinstance(source.get("tone_hz"), (int, float)) and 100 <= source["tone_hz"] <= 5000, f"{ctx}: tone_hz inválido")
        else:
            require(source is None, f"{ctx}: synthetic_source debe ser null sin medios")

        # --- fault-specific checks --------------------------------------------
        if isinstance(fault, dict):
            kind = fault["kind"]
            if kind == "http_404":
                require(fault.get("path_prefix") == "/faults/not-found/" and fault.get("status") == 404, f"{ctx}: fault http_404 inválido")
                require(path.startswith(fault["path_prefix"]), f"{ctx}: la URL debe caer bajo el prefijo 404")
                require(artifacts == [], f"{ctx}: 404 no debe tener artefactos")
            elif kind == "stall":
                require(fault.get("path_prefix") == "/faults/stall/" and fault.get("match_suffix") == ".ts", f"{ctx}: fault stall inválido")
                require(isinstance(fault.get("delay_seconds"), (int, float)) and fault["delay_seconds"] >= 5, f"{ctx}: delay de stall insuficiente")
                hint = fault.get("client_timeout_hint_ms")
                require(isinstance(hint, int) and 0 < hint < fault["delay_seconds"] * 1000, f"{ctx}: client_timeout_hint_ms incoherente")
                require(path.lstrip("/") in artifact_set, f"{ctx}: la playlist de stall debe existir")
                require(any(a.startswith("faults/stall/") and a.endswith(".ts") for a in artifacts), f"{ctx}: faltan segmentos de stall")
            elif kind == "malformed_playlist":
                require(fault.get("path") == path and path.lstrip("/") in artifact_set, f"{ctx}: fault malformed_playlist inválido")
                require(artifacts == [path.lstrip("/")], f"{ctx}: la playlist malformada debe ser el único artefacto")
            elif kind == "transient_503":
                require(fault.get("path") == path and path.lstrip("/") in artifact_set, f"{ctx}: fault transient_503 inválido")
                require(isinstance(fault.get("failures"), int) and fault["failures"] >= 1, f"{ctx}: failures debe ser >= 1")
                require(isinstance(fault.get("retry_after_seconds"), int) and fault["retry_after_seconds"] >= 0, f"{ctx}: Retry-After inválido")
                require(any(a.startswith("faults/flaky-503/") and a.endswith(".ts") for a in artifacts), f"{ctx}: faltan segmentos de flaky-503")
            elif kind == "drop_once_truncated_segment":
                target = fault.get("path")
                require(isinstance(target, str) and target.startswith("/faults/drop-once/") and target.endswith(".ts"), f"{ctx}: fault drop_once inválido")
                require(target.lstrip("/") in artifact_set, f"{ctx}: el segmento a truncar debe ser artefacto")
                require(isinstance(fault.get("truncate_after_bytes"), int) and fault["truncate_after_bytes"] >= 1, f"{ctx}: truncate_after_bytes inválido")
                require(len([a for a in artifacts if a.startswith("faults/drop-once/") and a.endswith(".ts")]) >= 3, f"{ctx}: hacen falta al menos 3 segmentos para la caída")
            elif kind == "dns_nxdomain":
                require(failure_mode == "dns-invalid", f"{ctx}: kind dns_nxdomain incoherente")
                require(fault.get("host") == parsed_url["host"], f"{ctx}: fault.host debe coincidir con la URL")
                require(parsed_url["host"].endswith(".invalid"), f"{ctx}: el host DNS debe terminar en .invalid")
                require(not fault.get("host", "").endswith(".test"), f"{ctx}: se exige .invalid para el escenario DNS")

    # --- Global coverage -------------------------------------------------------
    require(set(actual_counts) == {"scenarios", "playable", "error", "recovery"}, "conteos incompletos")
    playable_families = {s["family"] for s in playable}
    require(playable_families == EXPECTED_FAMILIES_PLAYABLE, f"familias reproducibles inesperadas: {sorted(playable_families)}")
    live_count = sum(1 for s in playable if s["family"] == "hls-live")
    require(live_count >= 2, "se esperaban al menos 2 escenarios HLS en directo")
    require(any(s["family"] == "catch-up" for s in playable), "falta catch-up")

    resolutions = {(s["video"]["width"], s["video"]["height"]) for s in playable if s["video"]}
    require((1920, 1080) in resolutions, "falta 1080p entre los escenarios reproducibles")
    require((3840, 2160) in resolutions, "falta 4K (3840x2160) entre los escenarios reproducibles")
    require(any(s["video"]["codec"] == "hevc" for s in playable), "falta HEVC entre los escenarios reproducibles")
    require(any(s["video"]["fps"] == 50 for s in playable), "falta un escenario a 50 fps")

    audio_configs = {
        (entry["codec"], entry["channels"])
        for s in playable
        for entry in s["audio"]
    }
    require(
        audio_configs == EXPECTED_AUDIO_CONFIGS,
        f"configuraciones de audio esperadas {sorted(EXPECTED_AUDIO_CONFIGS)}; obtenidas {sorted(audio_configs)}",
    )
    require(any(len(s["audio"]) >= 2 for s in playable), "falta al menos un escenario multiaudio")
    require(
        any(entry["codec"] == "ac3" for s in playable for entry in s["audio"]),
        "falta AC-3",
    )
    require(
        any(entry["codec"] == "mp2" for s in playable for entry in s["audio"]),
        "falta MP2",
    )

    playable_with_subs = [s for s in playable if s["subtitles"]]
    require(len(playable_with_subs) >= 3, "se esperaban al menos 3 escenarios reproducibles con subtítulos")
    deliveries = {sub["delivery"] for s in playable for sub in s["subtitles"]}
    require(deliveries == EXPECTED_SUBTITLE_DELIVERIES, f"entregas de subtítulos inesperadas: {sorted(deliveries)}")
    require(
        any(
            s["family"] == "hls-vod" and any(sub["type"] == "webvtt" and sub["delivery"] == "in-band-hls" for sub in s["subtitles"])
            for s in playable
        ),
        "falta WebVTT en HLS",
    )
    require(
        any(sub["type"] == "mov_text" and sub["delivery"] == "embedded" for s in playable for sub in s["subtitles"]),
        "falta mov_text incrustado en MP4",
    )
    require(
        any(sub["delivery"] == "sidecar" for s in playable for sub in s["subtitles"]),
        "falta subtítulo sidecar SRT/WebVTT",
    )

    modes = {s["failure_mode"] for s in scenarios if s["failure_mode"]}
    require(modes == EXPECTED_FAILURE_MODES, f"modos de fallo/recuperación inesperados: {sorted(modes)}")
    error_modes = {s["failure_mode"] for s in errors}
    recovery_modes = {s["failure_mode"] for s in recoveries}
    require(error_modes == EXPECTED_ERROR_MODES, f"modos de error inesperados: {sorted(error_modes)}")
    require(recovery_modes == EXPECTED_RECOVERY_MODES, f"modos de recuperación inesperados: {sorted(recovery_modes)}")
    kinds = {s["fault"]["kind"] for s in scenarios if isinstance(s.get("fault"), dict)}
    require(kinds == EXPECTED_FAULT_KINDS, f"tipos de fallo inyectado inesperados: {sorted(kinds)}")
    require(sum(1 for s in scenarios if s["family"] == "dns-invalid") == 1, "se esperaba exactamente un escenario DNS .invalid")
    require(any(s["video"] and s["video"]["profile"] == "Main 10" for s in playable), "falta un escenario HEVC Main 10 (10 bits)")

    # --- Coverage added for the wave-2 matrix (QA-02): S21-S26 ---------------
    playable_by_id = {s["id"]: s for s in playable}
    wave2_ids = {f"S{i:02d}" for i in range(21, 27)}
    require(
        wave2_ids <= set(playable_by_id),
        f"faltan los escenarios jugables S21-S26: {sorted(wave2_ids - set(playable_by_id))}",
    )
    require(
        any(
            s["family"] == "hls-vod"
            and "fMP4" in (s["container"] or "")
            and s["video"]["codec"] == "h264"
            and any(a["codec"] == "aac" and a["channels"] == 2 for a in s["audio"])
            for s in playable
        ),
        "falta HLS VOD fMP4 con H.264 + AAC estéreo (S21)",
    )
    require(
        any(
            s["family"] == "mpegts-progressive"
            and s["video"]["codec"] == "h264"
            and any(a["codec"] == "aac" and a["channels"] == 2 for a in s["audio"])
            for s in playable
        ),
        "falta MPEG-TS progresivo H.264 + AAC estéreo (S22)",
    )
    require(
        any(s["family"] == "hls-live" and len(s["variants"]) >= 2 for s in playable),
        "falta HLS live ABR con al menos 2 variantes (S23)",
    )
    require(
        any(
            s["family"] == "hls-vod"
            and s["video"]["codec"] == "hevc"
            and s["video"]["profile"] == "Main"
            and s["video"]["height"] == 1080
            and any(a["codec"] == "aac" and a["channels"] == 6 for a in s["audio"])
            for s in playable
        ),
        "falta HLS VOD HEVC Main 8 bits 1080p + AAC 5.1 (S24)",
    )
    require(
        any(
            s["family"] == "vod-mp4"
            and s["video"]["codec"] == "h264"
            and s["video"]["height"] == 1080
            and any(a["codec"] == "aac" and a["channels"] == 6 for a in s["audio"])
            for s in playable
        ),
        "falta MP4 faststart 1080p H.264 + AAC 5.1 (S25)",
    )
    require(
        any(
            s["family"] == "vod-mp4"
            and s["video"]["width"] == 1280
            and s["video"]["height"] == 720
            and any(a["codec"] == "aac" and a["channels"] == 2 for a in s["audio"])
            and any(sub["type"] == "mov_text" and sub["delivery"] == "embedded" for sub in s["subtitles"])
            for s in playable
        ),
        "falta MP4 faststart 720p H.264 + AAC estéreo + mov_text (S26)",
    )


# ---------------------------------------------------------------------------
# Synthetic media encoding
# ---------------------------------------------------------------------------

BITRATES = {
    ("aac", 2): "128k",
    ("aac", 6): "256k",
    ("ac3", 6): "384k",
    ("mp2", 2): "192k",
}
H264_PROFILE = {"High": "high", "Main": "main"}
HEVC_PROFILE = {"Main": "main", "Main 10": "main10"}
AVC_PROFILE_IDC = {"High": 0x64, "Main": 0x4D, "Constrained Baseline": 0x42, "Baseline": 0x42}
SUBTITLE_LABEL_PHRASES = {"primera frase", "segunda frase"}


@dataclass(frozen=True)
class VideoSpec:
    codec: str
    width: int
    height: int
    fps: int
    ff_profile: str
    profile_label: str
    pix_fmt: str
    crf: int


@dataclass(frozen=True)
class AudioSpec:
    codec: str
    channels: int
    sample_rate: int
    bitrate: str
    language: str


def video_spec_from(meta: dict) -> VideoSpec:
    codec = meta["codec"]
    width = int(meta["width"])
    height = int(meta["height"])
    fps = int(meta["fps"])
    profile = meta["profile"]
    pix_fmt = meta["pix_fmt"]
    if codec == "h264":
        ff_profile = H264_PROFILE[profile]
        crf = 30
    elif codec == "hevc":
        ff_profile = HEVC_PROFILE[profile]
        crf = 34 if width * height >= 3840 * 2160 else 30
    else:  # pragma: no cover - matrix validation catches it first
        fail(f"códec de vídeo no soportado: {codec!r}")
    return VideoSpec(codec, width, height, fps, ff_profile, profile, pix_fmt, crf)


def audio_spec_from(meta: dict) -> AudioSpec:
    codec = meta["codec"]
    channels = int(meta["channels"])
    return AudioSpec(
        codec=codec,
        channels=channels,
        sample_rate=int(meta["sample_rate"]),
        bitrate=BITRATES[(codec, channels)],
        language=str(meta["language"]),
    )


def source_of(scenario: dict) -> tuple[int, int]:
    source = scenario["synthetic_source"]
    return int(source["hue_deg"]), int(source["tone_hz"])


def _video_input(video: VideoSpec, duration: float, hue: int) -> list[str]:
    # Synthetic pattern generated on the fly (ffmpeg lavfi): testsrc2 plus a
    # per-scenario hue rotation.  No external assets or third-party content.
    return [
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=size={video.width}x{video.height}:rate={video.fps}:duration={duration:g},hue=h={hue}",
    ]


def _audio_input(tone: int, duration: float) -> list[str]:
    # Pure synthesized sine tone, mono; encoded/upmixed to the target layout.
    return [
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency={tone}:sample_rate=48000:duration={duration:g}",
    ]


def _video_codec_args(video: VideoSpec, *, seg: float, tag: str | None = None) -> list[str]:
    gop = video.fps * 2
    args = ["-c:v"]
    if video.codec == "h264":
        # filter_units=remove_types=6 strips every SEI NAL unit (type 6).
        # libx264 writes its version/options banner as SEI user data, including
        # an external URL pointing to its project; removing it makes all H.264
        # media (HLS TS, MP4, progressive TS and fault clips) free of external
        # URLs while remaining fully decodable.
        args += [
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            str(video.crf),
            "-profile:v",
            video.ff_profile,
            "-pix_fmt",
            video.pix_fmt,
            "-g",
            str(gop),
            "-keyint_min",
            str(gop),
            "-sc_threshold",
            "0",
            "-threads",
            "4",
            "-bf",
            "0",
            "-flags:v",
            "+bitexact",
            "-bsf:v",
            "filter_units=remove_types=6",
        ]
    else:
        # Pin threads and x265 options: same-host output is byte reproducible
        # with -threads 4; info=0 omits the libx265 SEI version banner (which
        # would otherwise carry an external URL to its project).
        args += [
            "libx265",
            "-preset",
            "ultrafast",
            "-crf",
            str(video.crf),
            "-profile:v",
            video.ff_profile,
            "-pix_fmt",
            video.pix_fmt,
            "-g",
            str(gop),
            "-threads",
            "4",
            "-x265-params",
            "log-level=error:bframes=0:info=0",
            "-flags:v",
            "+bitexact",
        ]
        if tag:
            args += ["-tag:v", tag]
    args += ["-force_key_frames", f"expr:gte(t,n_forced*{seg:g})"]
    return args


def _audio_codec_args(audio: AudioSpec) -> list[str]:
    return [
        "-c:a",
        audio.codec,
        "-b:a",
        audio.bitrate,
        "-ac",
        str(audio.channels),
        "-ar",
        str(audio.sample_rate),
        "-flags:a",
        "+bitexact",
    ]


def muxed_hls_ts(
    out_dir: Path,
    playlist_name: str,
    *,
    video: VideoSpec,
    audio: AudioSpec,
    duration: float,
    seg: float,
    hue: int,
    tone: int,
) -> None:
    """Encode video+audio to an HLS playlist with MPEG-TS segments."""
    out_dir.mkdir(parents=True, exist_ok=True)
    args = [
        "-fflags",
        "+bitexact",
        *_video_input(video, duration, hue),
        *_audio_input(tone, duration),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-t",
        f"{duration:g}",
        *_video_codec_args(video, seg=seg),
        *_audio_codec_args(audio),
        "-metadata:s:a:0",
        f"language={audio.language}",
        "-map_metadata",
        "-1",
        "-fflags",
        "+bitexact",
        "-f",
        "hls",
        "-hls_time",
        f"{seg:g}",
        "-hls_playlist_type",
        "vod",
        "-hls_segment_filename",
        str(out_dir / "seg-%03d.ts"),
        # Start timestamps near zero so WebVTT X-TIMESTAMP-MAP and playlist
        # time line up; also keeps raw TS start_time at 0.
        "-muxdelay",
        "0",
        "-muxpreload",
        "0",
        str(out_dir / playlist_name),
    ]
    run_ffmpeg(args)


def video_only_hls_ts(
    out_dir: Path,
    playlist_name: str,
    *,
    video: VideoSpec,
    duration: float,
    seg: float,
    hue: int,
) -> None:
    """Encode a video-only HLS playlist with MPEG-TS segments (S06 video)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    args = [
        "-fflags",
        "+bitexact",
        *_video_input(video, duration, hue),
        "-map",
        "0:v:0",
        "-t",
        f"{duration:g}",
        *_video_codec_args(video, seg=seg),
        "-map_metadata",
        "-1",
        "-fflags",
        "+bitexact",
        "-f",
        "hls",
        "-hls_time",
        f"{seg:g}",
        "-hls_playlist_type",
        "vod",
        "-hls_segment_filename",
        str(out_dir / "seg-%03d.ts"),
        "-muxdelay",
        "0",
        "-muxpreload",
        "0",
        str(out_dir / playlist_name),
    ]
    run_ffmpeg(args)


def audio_only_hls_ts(
    out_dir: Path,
    playlist_name: str,
    *,
    audio: AudioSpec,
    duration: float,
    seg: float,
    tone: int,
) -> None:
    """Encode an audio-only HLS playlist with MPEG-TS segments (S06)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    args = [
        "-fflags",
        "+bitexact",
        *_audio_input(tone, duration + 0.1),
        "-map",
        "0:a:0",
        "-vn",
        "-t",
        f"{duration:g}",
        *_audio_codec_args(audio),
        "-metadata:s:a:0",
        f"language={audio.language}",
        "-map_metadata",
        "-1",
        "-fflags",
        "+bitexact",
        "-f",
        "hls",
        "-hls_time",
        f"{seg:g}",
        "-hls_playlist_type",
        "vod",
        "-hls_segment_filename",
        str(out_dir / "seg-%03d.ts"),
        "-muxdelay",
        "0",
        "-muxpreload",
        "0",
        str(out_dir / playlist_name),
    ]
    run_ffmpeg(args)


def muxed_hls_fmp4(
    out_dir: Path,
    playlist_name: str,
    *,
    video: VideoSpec,
    audio: AudioSpec,
    duration: float,
    seg: float,
    hue: int,
    tone: int,
) -> None:
    """Encode video+audio to an HLS playlist with fMP4/CMAF segments."""
    out_dir.mkdir(parents=True, exist_ok=True)
    args = [
        "-fflags",
        "+bitexact",
        *_video_input(video, duration, hue),
        *_audio_input(tone, duration),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-t",
        f"{duration:g}",
        *_video_codec_args(video, seg=seg, tag="hvc1" if video.codec == "hevc" else None),
        *_audio_codec_args(audio),
        "-metadata:s:a:0",
        f"language={audio.language}",
        "-map_metadata",
        "-1",
        "-fflags",
        "+bitexact",
        "-f",
        "hls",
        "-hls_time",
        f"{seg:g}",
        "-hls_playlist_type",
        "vod",
        "-hls_segment_type",
        "fmp4",
        "-hls_fmp4_init_filename",
        "init.mp4",
        "-hls_segment_filename",
        str(out_dir / "seg-%03d.m4s"),
        "-muxdelay",
        "0",
        "-muxpreload",
        "0",
        str(out_dir / playlist_name),
    ]
    run_ffmpeg(args)


def progressive_ts(
    path: Path,
    *,
    video: VideoSpec,
    audio: AudioSpec,
    duration: float,
    hue: int,
    tone: int,
) -> None:
    """Encode a single progressive-download MPEG-TS file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    args = [
        "-fflags",
        "+bitexact",
        *_video_input(video, duration, hue),
        *_audio_input(tone, duration),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-t",
        f"{duration:g}",
        *_video_codec_args(video, seg=4),
        *_audio_codec_args(audio),
        "-metadata:s:a:0",
        f"language={audio.language}",
        "-map_metadata",
        "-1",
        "-fflags",
        "+bitexact",
        "-muxdelay",
        "0",
        "-muxpreload",
        "0",
        "-f",
        "mpegts",
        str(path),
    ]
    run_ffmpeg(args)


def mp4_vod(
    path: Path,
    *,
    video: VideoSpec,
    audio: AudioSpec,
    duration: float,
    hue: int,
    tone: int,
    subtitle_text: str | None = None,
    subtitle_language: str = "spa",
) -> None:
    """Encode a faststart MP4 VOD, optionally with a mov_text subtitle track."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tivirust-streams-sub-") as tmp:
        args = [
            "-fflags",
            "+bitexact",
            *_video_input(video, duration, hue),
            *_audio_input(tone, duration),
        ]
        maps = ["-map", "0:v:0", "-map", "1:a:0"]
        if subtitle_text is not None:
            srt_path = Path(tmp) / "subs.srt"
            # Temp file lives outside the output directory; its path never
            # enters the MP4 (no metadata/path is copied by ffmpeg).
            with srt_path.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(subtitle_text)
            args += ["-i", str(srt_path)]
            maps += ["-map", "2:s:0"]
        args += [
            *maps,
            "-t",
            f"{duration:g}",
            *_video_codec_args(video, seg=4, tag="hvc1" if video.codec == "hevc" else None),
            *_audio_codec_args(audio),
            "-metadata:s:a:0",
            f"language={audio.language}",
        ]
        if subtitle_text is not None:
            args += [
                "-c:s",
                "mov_text",
                "-metadata:s:s:0",
                f"language={subtitle_language}",
                "-disposition:s:0",
                "default",
            ]
        args += [
            "-map_metadata",
            "-1",
            "-fflags",
            "+bitexact",
            "-movflags",
            "+faststart",
            "-f",
            "mp4",
            str(path),
        ]
        run_ffmpeg(args)


# ---------------------------------------------------------------------------
# Text artifacts: playlists, subtitles, malformed playlist, catch-up catalogue
# ---------------------------------------------------------------------------


def byte_bandwidth(files: Iterable[Path], duration: float) -> int:
    total = sum(item.stat().st_size for item in files)
    return max(1, math.ceil(total * 8 / duration))


def normalize_hls_playlist(path: Path, *, live: bool) -> None:
    """Normalise an ffmpeg-written playlist to the scenario's contract.

    * EXT-X-TARGETDURATION becomes ceil(max EXTINF) (ffmpeg writes 4 even for
      audio segments of 4.010667 s).
    * Live playlists lose EXT-X-PLAYLIST-TYPE and EXT-X-ENDLIST (the default
      ffmpeg HLS muxer always appends ENDLIST when it finishes).
    * VOD playlists keep/ensure EXT-X-ENDLIST.
    """
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0] != "#EXTM3U":
        fail(f"{path.name}: la playlist generada no empieza por #EXTM3U")
    extinf = [
        float(match.group(1))
        for line in lines
        if (match := re.match(r"^#EXTINF:([0-9]+(?:\.[0-9]+)?),", line))
    ]
    if not extinf:
        fail(f"{path.name}: la playlist generada no tiene entradas EXTINF")
    target = max(1, math.ceil(max(extinf) - 1e-6))
    output: list[str] = []
    saw_endlist = False
    for line in lines:
        if line.startswith("#EXT-X-TARGETDURATION:"):
            output.append(f"#EXT-X-TARGETDURATION:{target}")
        elif line == "#EXT-X-ENDLIST":
            saw_endlist = True
            if not live:
                output.append(line)
        elif live and line.startswith("#EXT-X-PLAYLIST-TYPE:"):
            continue
        else:
            output.append(line)
    if not live and not saw_endlist:
        output.append("#EXT-X-ENDLIST")
    if live and any(line == "#EXT-X-ENDLIST" for line in output):
        fail(f"{path.name}: una playlist live no puede conservar ENDLIST")
    write_text(path, "\n".join(output) + "\n")


def _fmt_hms(seconds: float, *, sep: str) -> str:
    total_ms = int(round(seconds * 1000))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{sep}{millis:03d}"


def cues_for(sid: str) -> list[tuple[float, float, str]]:
    return [
        (start, end, f"[{sid}] Subtítulo sintético · {phrase}.")
        for (start, end, phrase) in SUBTITLE_CUES
    ]


def srt_text(cues: Sequence[tuple[float, float, str]]) -> str:
    blocks: list[str] = []
    for index, (start, end, text) in enumerate(cues, start=1):
        blocks.append(f"{index}\n{_fmt_hms(start, sep=',')} --> {_fmt_hms(end, sep=',')}\n{text}\n")
    return "\n".join(blocks)


def vtt_text(cues: Sequence[tuple[float, float, str]]) -> str:
    blocks = ["WEBVTT\n"]
    for start, end, text in cues:
        blocks.append(f"{_fmt_hms(start, sep='.')} --> {_fmt_hms(end, sep='.')}\n{text}\n")
    return "\n".join(blocks)


def write_hls_vtt(
    out_dir: Path,
    *,
    cues: Sequence[tuple[float, float, str]],
    seg: float,
    duration: float,
    playlist_name: str = "index.m3u8",
) -> None:
    """Write segmented HLS WebVTT: one .vtt per media segment + playlist.

    Each segment carries ``X-TIMESTAMP-MAP=LOCAL:00:00:00.000,MPEGTS:<ms>``
    with MPEGTS = segment start * 90000 and cue times local to the segment
    (the TS segments start at PTS ~0.02 s thanks to -muxdelay 0).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    segment_count = int(round(duration / seg))
    require(segment_count >= 1 and abs(segment_count * seg - duration) < 1e-6, "duración VTT no divisible")
    playlist_lines = ["#EXTM3U", "#EXT-X-VERSION:3", f"#EXT-X-TARGETDURATION:{math.ceil(seg)}", "#EXT-X-MEDIA-SEQUENCE:0", "#EXT-X-PLAYLIST-TYPE:VOD"]
    for index in range(segment_count):
        seg_start = index * seg
        seg_end = seg_start + seg
        local_cues = [
            (max(start, seg_start) - seg_start, min(end, seg_end) - seg_start, text)
            for (start, end, text) in cues
            if seg_start <= start < seg_end
        ]
        require(bool(local_cues), f"el segmento VTT {index} no tiene cues")
        lines = ["WEBVTT", f"X-TIMESTAMP-MAP=LOCAL:00:00:00.000,MPEGTS:{int(round(seg_start * 90000))}"]
        for start, end, text in local_cues:
            lines += ["", f"{_fmt_hms(start, sep='.')} --> {_fmt_hms(end, sep='.')}", text]
        name = f"sub-{index:03d}.vtt"
        write_text(out_dir / name, "\n".join(lines) + "\n")
        playlist_lines += [f"#EXTINF:{seg:.3f},", name]
    playlist_lines.append("#EXT-X-ENDLIST")
    write_text(out_dir / playlist_name, "\n".join(playlist_lines) + "\n")


def audio_media_line(*, group: str, name: str, language: str, default: bool, autoselect: bool, channels: int, uri: str) -> str:
    return (
        f'#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="{group}",NAME="{name}",LANGUAGE="{language}",'
        f'DEFAULT={"YES" if default else "NO"},AUTOSELECT={"YES" if autoselect else "NO"},'
        f'CHANNELS="{channels}",URI="{uri}"'
    )


def subtitle_media_line(*, group: str, name: str, language: str, default: bool, autoselect: bool, uri: str) -> str:
    return (
        f'#EXT-X-MEDIA:TYPE=SUBTITLES,GROUP-ID="{group}",NAME="{name}",LANGUAGE="{language}",'
        f'DEFAULT={"YES" if default else "NO"},AUTOSELECT={"YES" if autoselect else "NO"},'
        f'FORCED=NO,URI="{uri}"'
    )


def master_text(*, version: int, media: Sequence[str], variants: Sequence[tuple[dict[str, str], str]]) -> str:
    lines = ["#EXTM3U", f"#EXT-X-VERSION:{version}", "#EXT-X-INDEPENDENT-SEGMENTS", *media]
    for attrs, uri in variants:
        attr_text = ",".join(f"{key}={value}" for key, value in attrs.items())
        lines += [f"#EXT-X-STREAM-INF:{attr_text}", uri]
    return "\n".join(lines) + "\n"


def hls_codec_string(media: Path, audio_codecs: Sequence[str]) -> str:
    """Build an RFC 6381 CODECS value from the encoded stream metadata."""
    info = probe_json(media)
    videos = [stream for stream in info.get("streams", []) if stream.get("codec_type") == "video"]
    require(len(videos) == 1, f"{media.name}: se esperaba un flujo de vídeo para CODECS")
    video = videos[0]
    codec = video.get("codec_name")
    if codec == "h264":
        profile = video.get("profile")
        level = int(video.get("level", 0))
        idc = AVC_PROFILE_IDC.get(profile)
        require(idc is not None and level > 0, f"{media.name}: perfil/nivel H.264 desconocidos")
        video_codec = f"avc1.{idc:02x}00{level:02x}"
    elif codec == "hevc":
        level = int(video.get("level", 0))
        require(level > 0, f"{media.name}: nivel HEVC desconocido")
        video_codec = f"hvc1.1.6.L{level}.B0"
    else:
        fail(f"{media.name}: códec de vídeo sin cadena CODECS ({codec!r})")
    audio_map = {"aac": "mp4a.40.2", "ac3": "ac-3"}
    parts = [video_codec]
    for audio_codec in dict.fromkeys(audio_codecs):
        require(audio_codec in audio_map, f"códec de audio sin cadena CODECS: {audio_codec!r}")
        parts.append(audio_map[audio_codec])
    return ",".join(parts)


def write_catchup_catalog(path: Path) -> None:
    """Invented synthetic catch-up catalogue (tivirust.fixtures.catchup.v1)."""
    catalog = {
        "schema": "tivirust.fixtures.catchup.v1",
        "synthetic": True,
        "description": (
            "Catálogo de catch-up sintético e inventado para TiviRust AG-009; no es un protocolo "
            "estándar ni reproduce la API de ningún proveedor."
        ),
        "channel": {"id": "sintetico-01", "name": "Canal sintético 01"},
        "window": {
            "start": "2026-01-15T18:00:00Z",
            "end": "2026-01-16T18:00:00Z",
            "duration_hours": 24,
        },
        "programmes": [
            {
                "id": "prog-001",
                "title": "Programa sintético A",
                "start": "2026-01-15T20:00:00Z",
                "end": "2026-01-15T20:00:08Z",
                "duration_seconds": 8,
                "media_duration_seconds": 8,
                "archive_url": "archive/prog-001/index.m3u8",
                "description": "Clip de archivo HLS VOD de 8 s; archive_url es relativa a este catálogo.",
            },
            {
                "id": "prog-002",
                "title": "Programa sintético B",
                "start": "2026-01-15T20:00:08Z",
                "end": "2026-01-15T20:00:16Z",
                "duration_seconds": 8,
                "media_duration_seconds": 8,
                "archive_url": "archive/prog-002/index.m3u8",
                "description": "Segundo clip de archivo HLS VOD de 8 s; archive_url es relativa a este catálogo.",
            },
        ],
        "notes": (
            "Fechas, títulos y ventana son inventados y fijos (no dependen del reloj). "
            "El catálogo no incluye URLs absolutas: el cliente resuelve archive_url respecto a la URL del catálogo."
        ),
    }
    write_text(path, json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")


MALFORMED_PLAYLIST = (
    "#EXT-X-VERSION:3\n"
    "#EXT-X-TARGETDURATION:banana\n"
    "#EXT-X-MEDIA-SEQUENCE:0\n"
    "#EXTINF:not-a-number,\n"
    "esto no es una uri\n"
    "#EXTINF:4.0,\n"
)


# ---------------------------------------------------------------------------
# Dataset build (deterministic from scenarios.json + this file)
# ---------------------------------------------------------------------------


def build_dataset(out_dir: Path, doc: dict) -> None:
    """Build all artifacts for the 26 scenarios inside ``out_dir``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    S = {scenario["id"]: scenario for scenario in doc["scenarios"]}

    def media_inputs(sid: str, *, audio_index: int = 0) -> tuple[VideoSpec, AudioSpec, float, int, int]:
        scenario = S[sid]
        video = video_spec_from(scenario["video"])
        audio = audio_spec_from(scenario["audio"][audio_index])
        duration = float(scenario["duration_seconds"])
        hue, tone = source_of(scenario)
        return video, audio, duration, hue, tone

    # S01 — HLS live 1080p25 H.264 + AAC stereo (5 x 4 s, no ENDLIST).
    sid = "S01"
    v, a, dur, hue, tone = media_inputs(sid)
    out = out_dir / "hls/live-1080p-avc-aac"
    muxed_hls_ts(out, "index.m3u8", video=v, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
    normalize_hls_playlist(out / "index.m3u8", live=True)

    # S02 — HLS live 4K HEVC Main + AC-3 5.1 (3 x 4 s, no ENDLIST).
    sid = "S02"
    v, a, dur, hue, tone = media_inputs(sid)
    out = out_dir / "hls/live-4k-hevc-ac3"
    muxed_hls_ts(out, "index.m3u8", video=v, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
    normalize_hls_playlist(out / "index.m3u8", live=True)

    # S03 — HLS VOD 1080p with WebVTT subtitle rendition (TS + .vtt).
    sid = "S03"
    v, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "hls/vod-1080p-avc-aac-subs"
    muxed_hls_ts(root / "video", "index.m3u8", video=v, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
    normalize_hls_playlist(root / "video/index.m3u8", live=False)
    write_hls_vtt(root / "subs", cues=cues_for(sid), seg=4, duration=dur)
    bw = byte_bandwidth([root / "video/index.m3u8", *sorted((root / "video").glob("seg-*.ts"))], dur)
    codecs = hls_codec_string(root / "video/index.m3u8", [a.codec])
    master = master_text(
        version=3,
        media=[
            subtitle_media_line(
                group="subs",
                name="Español (WebVTT)",
                language="spa",
                default=True,
                autoselect=True,
                uri="subs/index.m3u8",
            )
        ],
        variants=[
            (
                {
                    "BANDWIDTH": str(bw),
                    "RESOLUTION": f"{v.width}x{v.height}",
                    "FRAME-RATE": f"{v.fps:.3f}",
                    "CODECS": f'"{codecs}"',
                    "SUBTITLES": '"subs"',
                },
                "video/index.m3u8",
            )
        ],
    )
    write_text(root / "master.m3u8", master)

    # S04 — HLS VOD 4K fMP4 (EXT-X-MAP) HEVC + AAC 5.1.
    sid = "S04"
    v, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "hls/vod-4k-hevc-aac51-fmp4"
    muxed_hls_fmp4(root / "video", "index.m3u8", video=v, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
    normalize_hls_playlist(root / "video/index.m3u8", live=False)
    bw = byte_bandwidth(sorted((root / "video").iterdir()), dur)
    codecs = hls_codec_string(root / "video/index.m3u8", [a.codec])
    master = master_text(
        version=7,
        media=[],
        variants=[
            (
                {
                    "BANDWIDTH": str(bw),
                    "RESOLUTION": f"{v.width}x{v.height}",
                    "FRAME-RATE": f"{v.fps:.3f}",
                    "CODECS": f'"{codecs}"',
                },
                "video/index.m3u8",
            )
        ],
    )
    write_text(root / "master.m3u8", master)

    # S05 — HLS VOD ABR: 1080p + 720p variants, H.264 + AAC stereo.
    sid = "S05"
    scenario = S[sid]
    _, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "hls/vod-abr-1080p-720p-avc-aac"
    v1080 = video_spec_from(scenario["video"])
    v720 = video_spec_from({**scenario["video"], "width": 1280, "height": 720})
    variant_specs = [("v1080", v1080), ("v720", v720)]
    variants: list[tuple[dict[str, str], str]] = []
    for name, variant_video in variant_specs:
        variant_dir = root / name
        muxed_hls_ts(variant_dir, "index.m3u8", video=variant_video, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
        normalize_hls_playlist(variant_dir / "index.m3u8", live=False)
        bw = byte_bandwidth([variant_dir / "index.m3u8", *sorted(variant_dir.glob("seg-*.ts"))], dur)
        codecs = hls_codec_string(variant_dir / "index.m3u8", [a.codec])
        variants.append(
            (
                {
                    "BANDWIDTH": str(bw),
                    "RESOLUTION": f"{variant_video.width}x{variant_video.height}",
                    "FRAME-RATE": f"{variant_video.fps:.3f}",
                    "CODECS": f'"{codecs}"',
                },
                f"{name}/index.m3u8",
            )
        )
    write_text(root / "master.m3u8", master_text(version=3, media=[], variants=variants))

    # S06 — HLS VOD multiaudio: video-only TS + AAC stereo (spa) / AAC 5.1 (eng).
    sid = "S06"
    scenario = S[sid]
    v = video_spec_from(scenario["video"])
    audio_es = audio_spec_from(scenario["audio"][0])
    audio_en = audio_spec_from(scenario["audio"][1])
    duration = float(scenario["duration_seconds"])
    hue, tone = source_of(scenario)
    root = out_dir / "hls/vod-1080p-multiaudio"
    video_dir = root / "video"
    video_only_hls_ts(video_dir, "index.m3u8", video=v, duration=duration, seg=4, hue=hue)
    normalize_hls_playlist(video_dir / "index.m3u8", live=False)
    # Audio renditions last 7.9 s: two full segments instead of a 0.02 s tail.
    audio_duration = 7.9
    for name, audio_spec, audio_tone in (("audio-es", audio_es, tone), ("audio-en", audio_en, tone + 100)):
        audio_dir = root / name
        audio_only_hls_ts(audio_dir, "index.m3u8", audio=audio_spec, duration=audio_duration, seg=4, tone=audio_tone)
        normalize_hls_playlist(audio_dir / "index.m3u8", live=False)
    media_lines = [
        audio_media_line(
            group="aud",
            name="Español (estéreo)",
            language=audio_es.language,
            default=True,
            autoselect=True,
            channels=audio_es.channels,
            uri="audio-es/index.m3u8",
        ),
        audio_media_line(
            group="aud",
            name="Original (5.1)",
            language=audio_en.language,
            default=False,
            autoselect=True,
            channels=audio_en.channels,
            uri="audio-en/index.m3u8",
        ),
    ]
    bw = byte_bandwidth(
        [
            video_dir / "index.m3u8",
            *sorted(video_dir.glob("seg-*.ts")),
            root / "audio-es/index.m3u8",
            *sorted((root / "audio-es").glob("seg-*.ts")),
            root / "audio-en/index.m3u8",
            *sorted((root / "audio-en").glob("seg-*.ts")),
        ],
        duration,
    )
    codecs = hls_codec_string(video_dir / "index.m3u8", [audio_es.codec, audio_en.codec])
    write_text(
        root / "master.m3u8",
        master_text(
            version=3,
            media=media_lines,
            variants=[
                (
                    {
                        "BANDWIDTH": str(bw),
                        "RESOLUTION": f"{v.width}x{v.height}",
                        "FRAME-RATE": f"{v.fps:.3f}",
                        "CODECS": f'"{codecs}"',
                        "AUDIO": '"aud"',
                    },
                    "video/index.m3u8",
                )
            ],
        ),
    )

    # S07 — MPEG-TS progressive 1080p H.264 + MP2 stereo.
    sid = "S07"
    v, a, dur, hue, tone = media_inputs(sid)
    progressive_ts(out_dir / "ts/progressive-1080p-avc-mp2.ts", video=v, audio=a, duration=dur, hue=hue, tone=tone)

    # S08 — MPEG-TS progressive 1080p HEVC + AAC 5.1.
    sid = "S08"
    v, a, dur, hue, tone = media_inputs(sid)
    progressive_ts(out_dir / "ts/progressive-1080p-hevc-aac51.ts", video=v, audio=a, duration=dur, hue=hue, tone=tone)

    # S09 — MP4 faststart 1080p H.264 + AAC stereo + mov_text (spa).
    sid = "S09"
    v, a, dur, hue, tone = media_inputs(sid)
    mp4_vod(
        out_dir / "vod/movie-1080p-avc-aac-movtext.mp4",
        video=v,
        audio=a,
        duration=dur,
        hue=hue,
        tone=tone,
        subtitle_text=srt_text(cues_for(sid)),
        subtitle_language=S[sid]["subtitles"][0]["language"],
    )

    # S10 — MP4 faststart 1080p H.264 + AC-3 5.1 + sidecar SRT/WebVTT.
    sid = "S10"
    v, a, dur, hue, tone = media_inputs(sid)
    mp4_vod(out_dir / "vod/movie-1080p-avc-ac3.mp4", video=v, audio=a, duration=dur, hue=hue, tone=tone)
    write_text(out_dir / "vod/movie-1080p-avc-ac3.es.srt", srt_text(cues_for(sid)))
    write_text(out_dir / "vod/movie-1080p-avc-ac3.es.vtt", vtt_text(cues_for(sid)))

    # S11 — MP4 faststart 4K HEVC + AAC 5.1.
    sid = "S11"
    v, a, dur, hue, tone = media_inputs(sid)
    mp4_vod(out_dir / "vod/movie-4k-hevc-aac51.mp4", video=v, audio=a, duration=dur, hue=hue, tone=tone)

    # S12 — Synthetic catch-up: catalogue + two archive HLS VOD clips.
    sid = "S12"
    scenario = S[sid]
    v = video_spec_from(scenario["video"])
    a = audio_spec_from(scenario["audio"][0])
    duration = float(scenario["duration_seconds"])
    base_hue, base_tone = source_of(scenario)
    archive_root = out_dir / "catchup/archive"
    for index, name in enumerate(("prog-001", "prog-002")):
        clip_dir = archive_root / name
        muxed_hls_ts(
            clip_dir,
            "index.m3u8",
            video=v,
            audio=a,
            duration=duration,
            seg=4,
            hue=base_hue + index * 40,
            tone=base_tone + index * 78,
        )
        normalize_hls_playlist(clip_dir / "index.m3u8", live=False)
    write_catchup_catalog(out_dir / "catchup/catalog.json")

    # S13 — HLS VOD 1080p50 H.264 + AAC stereo.
    sid = "S13"
    v, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "hls/vod-1080p50-avc-aac"
    muxed_hls_ts(root, "index.m3u8", video=v, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
    normalize_hls_playlist(root / "index.m3u8", live=False)

    # S14 — MP4 faststart 1080p HEVC Main 10 (10 bits) + AAC stereo + mov_text.
    sid = "S14"
    v, a, dur, hue, tone = media_inputs(sid)
    mp4_vod(
        out_dir / "vod/movie-1080p-hevc10-aac-movtext.mp4",
        video=v,
        audio=a,
        duration=dur,
        hue=hue,
        tone=tone,
        subtitle_text=srt_text(cues_for(sid)),
        subtitle_language=S[sid]["subtitles"][0]["language"],
    )

    # S15 — 404: no artifacts.

    # S16 — Timeout/stall: valid 720p HLS VOD; the server delays .ts files.
    sid = "S16"
    v, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "faults/stall"
    muxed_hls_ts(root, "index.m3u8", video=v, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
    normalize_hls_playlist(root / "index.m3u8", live=False)

    # S17 — Malformed playlist text (no media).
    write_text(out_dir / "faults/malformed/index.m3u8", MALFORMED_PLAYLIST)

    # S18 — Transient 503 then 200: valid 720p HLS VOD; server injects 503s.
    sid = "S18"
    v, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "faults/flaky-503"
    muxed_hls_ts(root, "index.m3u8", video=v, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
    normalize_hls_playlist(root / "index.m3u8", live=False)

    # S19 — Mid-stream drop once: valid 720p HLS VOD, 4 x 2 s segments;
    # the server truncates the first GET of seg-002.ts.
    sid = "S19"
    v, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "faults/drop-once"
    muxed_hls_ts(root, "index.m3u8", video=v, audio=a, duration=dur, seg=2, hue=hue, tone=tone)
    normalize_hls_playlist(root / "index.m3u8", live=False)

    # S20 — DNS .invalid: no artifacts.

    # S21 — HLS VOD fMP4 (CMAF, EXT-X-MAP) 1080p25 H.264 High + AAC stereo.
    sid = "S21"
    v, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "hls/vod-1080p-avc-aac-fmp4"
    muxed_hls_fmp4(root / "video", "index.m3u8", video=v, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
    normalize_hls_playlist(root / "video/index.m3u8", live=False)
    bw = byte_bandwidth(sorted((root / "video").iterdir()), dur)
    codecs = hls_codec_string(root / "video/index.m3u8", [a.codec])
    master = master_text(
        version=7,
        media=[],
        variants=[
            (
                {
                    "BANDWIDTH": str(bw),
                    "RESOLUTION": f"{v.width}x{v.height}",
                    "FRAME-RATE": f"{v.fps:.3f}",
                    "CODECS": f'"{codecs}"',
                },
                "video/index.m3u8",
            )
        ],
    )
    write_text(root / "master.m3u8", master)

    # S22 — MPEG-TS progressive 1080p25 H.264 High + AAC stereo.
    sid = "S22"
    v, a, dur, hue, tone = media_inputs(sid)
    progressive_ts(out_dir / "ts/progressive-1080p-avc-aac.ts", video=v, audio=a, duration=dur, hue=hue, tone=tone)

    # S23 — HLS live ABR master: 1080p + 720p variants, H.264 + AAC stereo,
    # 3 x 4 s finite window per variant (no ENDLIST, no PLAYLIST-TYPE).
    sid = "S23"
    scenario = S[sid]
    _, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "hls/live-abr-1080p-720p-avc-aac"
    v1080 = video_spec_from(scenario["video"])
    v720 = video_spec_from({**scenario["video"], "width": 1280, "height": 720})
    variants = []
    for name, variant_video in (("v1080", v1080), ("v720", v720)):
        variant_dir = root / name
        muxed_hls_ts(variant_dir, "index.m3u8", video=variant_video, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
        normalize_hls_playlist(variant_dir / "index.m3u8", live=True)
        bw = byte_bandwidth([variant_dir / "index.m3u8", *sorted(variant_dir.glob("seg-*.ts"))], dur)
        codecs = hls_codec_string(variant_dir / "index.m3u8", [a.codec])
        variants.append(
            (
                {
                    "BANDWIDTH": str(bw),
                    "RESOLUTION": f"{variant_video.width}x{variant_video.height}",
                    "FRAME-RATE": f"{variant_video.fps:.3f}",
                    "CODECS": f'"{codecs}"',
                },
                f"{name}/index.m3u8",
            )
        )
    write_text(root / "master.m3u8", master_text(version=3, media=[], variants=variants))

    # S24 — HLS VOD 1080p25 HEVC Main 8-bit + AAC 5.1 (2 x 4 s TS).
    sid = "S24"
    v, a, dur, hue, tone = media_inputs(sid)
    root = out_dir / "hls/vod-1080p-hevc-aac51"
    muxed_hls_ts(root, "index.m3u8", video=v, audio=a, duration=dur, seg=4, hue=hue, tone=tone)
    normalize_hls_playlist(root / "index.m3u8", live=False)

    # S25 — VOD MP4 faststart 1080p25 H.264 High + AAC 5.1.
    sid = "S25"
    v, a, dur, hue, tone = media_inputs(sid)
    mp4_vod(out_dir / "vod/movie-1080p-avc-aac51.mp4", video=v, audio=a, duration=dur, hue=hue, tone=tone)

    # S26 — VOD MP4 faststart 720p25 H.264 High + AAC stereo + mov_text (spa).
    sid = "S26"
    v, a, dur, hue, tone = media_inputs(sid)
    mp4_vod(
        out_dir / "vod/movie-720p-avc-aac-movtext.mp4",
        video=v,
        audio=a,
        duration=dur,
        hue=hue,
        tone=tone,
        subtitle_text=srt_text(cues_for(sid)),
        subtitle_language=S[sid]["subtitles"][0]["language"],
    )

    # The generated copy is byte-identical to the versioned matrix.
    (out_dir / "scenarios.json").write_bytes(SCENARIOS_PATH.read_bytes())


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------


def build_manifest(out_dir: Path, doc: dict) -> dict:
    artifacts: list[dict[str, Any]] = []
    files = sorted(
        (
            path
            for path in out_dir.rglob("*")
            if path.is_file() and path.name != "manifest.json"
        ),
        key=lambda item: item.relative_to(out_dir).as_posix(),
    )
    for path in files:
        rel = path.relative_to(out_dir).as_posix()
        size = path.stat().st_size
        artifacts.append({"path": rel, "bytes": size, "sha256": sha256_file(path)})
    counts = counts_from_scenarios(doc["scenarios"])
    return {
        "schema": SCHEMA_MANIFEST,
        "area": "streams",
        "seed": SEED,
        "generator": GENERATOR_REL,
        "server": SERVER_REL,
        "loopback": dict(LOOPBACK),
        "tool_versions": tool_versions(),
        "counts": counts,
        "totals": {"artifacts": len(artifacts), "bytes": sum(item["bytes"] for item in artifacts)},
        "artifacts": artifacts,
    }


def manifest_bytes(manifest: dict) -> bytes:
    return (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def write_manifest(out_dir: Path, doc: dict) -> dict:
    manifest = build_manifest(out_dir, doc)
    (out_dir / "manifest.json").write_bytes(manifest_bytes(manifest))
    return manifest


# ---------------------------------------------------------------------------
# Validation (existing output or freshly staged output)
# ---------------------------------------------------------------------------


def _resolve_under(out_dir: Path, rel: str) -> Path:
    return out_dir / rel


def _fmt_duration(info: dict) -> float | None:
    raw = info.get("format", {}).get("duration")
    if raw in (None, "N/A"):
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def assert_probe(
    out_dir: Path,
    rel: str,
    *,
    kind: str,
    video: dict | None = None,
    audio: Sequence[dict] | None = None,
    duration: float | None = None,
    video_absent: bool = False,
    audio_absent: bool = False,
    context: str,
) -> dict:
    """Probe one media artifact and check container, streams and duration."""
    target = _resolve_under(out_dir, rel)
    require(target.is_file(), f"{context}: no existe el artefacto {rel}")
    info = probe_json(target)
    fmt = info.get("format", {})
    format_name = str(fmt.get("format_name", ""))
    if kind == "hls":
        require(format_name == "hls", f"{context}: {rel} no es HLS (format_name={format_name!r})")
    elif kind == "mpegts":
        require("mpegts" in format_name, f"{context}: {rel} no es MPEG-TS (format_name={format_name!r})")
    elif kind == "mp4":
        require("mp4" in format_name, f"{context}: {rel} no es MP4 (format_name={format_name!r})")
    else:  # pragma: no cover
        fail(f"{context}: tipo de contenedor desconocido {kind!r}")

    if duration is not None:
        actual = _fmt_duration(info)
        require(actual is not None, f"{context}: {rel} no informa duración")
        require(abs(actual - duration) <= 0.35, f"{context}: duración {actual:.3f}s != esperada {duration:.3f}s en {rel}")

    streams = info.get("streams", [])
    videos = [stream for stream in streams if stream.get("codec_type") == "video"]
    audios = [stream for stream in streams if stream.get("codec_type") == "audio"]
    subtitles = [stream for stream in streams if stream.get("codec_type") == "subtitle"]

    if video_absent:
        require(not videos, f"{context}: {rel} no debería tener vídeo")
    elif video is not None:
        require(len(videos) == 1, f"{context}: {rel} debe tener exactamente 1 flujo de vídeo (hay {len(videos)})")
        stream = videos[0]
        require(stream.get("codec_name") == video["codec"], f"{context}: códec {stream.get('codec_name')!r} != {video['codec']!r} en {rel}")
        require(stream.get("width") == video["width"] and stream.get("height") == video["height"], f"{context}: resolución {stream.get('width')}x{stream.get('height')} != {video['width']}x{video['height']} en {rel}")
        expected_rate = f"{video['fps']}/1"
        require(stream.get("r_frame_rate") == expected_rate, f"{context}: fps {stream.get('r_frame_rate')!r} != {expected_rate!r} en {rel}")
        require(stream.get("pix_fmt") == video["pix_fmt"], f"{context}: pix_fmt {stream.get('pix_fmt')!r} != {video['pix_fmt']!r} en {rel}")
        require(stream.get("profile") == video["profile"], f"{context}: perfil {stream.get('profile')!r} != {video['profile']!r} en {rel}")

    expected_audio = list(audio) if audio is not None else []
    if audio_absent:
        require(not audios, f"{context}: {rel} no debería tener audio")
    elif audio is not None:
        require(len(audios) == len(expected_audio), f"{context}: {rel} tiene {len(audios)} pistas de audio; se esperaban {len(expected_audio)}")
        for index, (stream, expected) in enumerate(zip(audios, expected_audio)):
            label = f"{context}: audio[{index}] en {rel}"
            require(stream.get("codec_name") == expected["codec"], f"{label}: códec {stream.get('codec_name')!r} != {expected['codec']!r}")
            require(stream.get("channels") == expected["channels"], f"{label}: canales {stream.get('channels')!r} != {expected['channels']!r}")
            require(str(stream.get("sample_rate")) == str(expected["sample_rate"]), f"{label}: sample_rate {stream.get('sample_rate')!r} != {expected['sample_rate']!r}")
            layout = str(stream.get("channel_layout", ""))
            require(layout.startswith(expected["channel_layout"]), f"{label}: layout {layout!r} no empieza por {expected['channel_layout']!r}")
            lang = stream.get("tags", {}).get("language")
            require(lang == expected["language"], f"{label}: idioma {lang!r} != {expected['language']!r}")

    return info


def mp4_top_level_atoms(path: Path) -> list[tuple[str, int, int]]:
    data = path.read_bytes()
    offset = 0
    atoms: list[tuple[str, int, int]] = []
    while offset + 8 <= len(data):
        size, kind = struct.unpack(">I4s", data[offset : offset + 8])
        header = 8
        if size == 1:
            require(offset + 16 <= len(data), f"{path.name}: átomo de 64 bits truncado")
            size = struct.unpack(">Q", data[offset + 8 : offset + 16])[0]
            header = 16
        elif size == 0:
            size = len(data) - offset
        require(size >= header, f"{path.name}: tamaño de átomo inválido en {offset}")
        atoms.append((kind.decode("latin-1"), offset, size))
        offset += size
    require(offset == len(data), f"{path.name}: átomos MP4 truncados o solapados")
    return atoms


def assert_faststart(path: Path, *, context: str) -> None:
    names = [name for name, _, _ in mp4_top_level_atoms(path)]
    require(names and names[0] == "ftyp", f"{context}: {path.name} no empieza por ftyp ({names[:3]})")
    require("moov" in names and "mdat" in names, f"{context}: {path.name} sin moov/mdat ({names})")
    require(names.index("moov") < names.index("mdat"), f"{context}: {path.name} no es faststart (moov después de mdat): {names}")


def parse_playlist_attrs(raw: str) -> dict[str, str]:
    attrs: dict[str, str] = {}
    for match in re.finditer(r'([A-Z0-9-]+)=("[^"]*"|[^,]*)', raw):
        attrs[match.group(1)] = match.group(2).strip('"')
    return attrs


@dataclass
class PlaylistInfo:
    rel: str
    text: str
    uris: list[str]
    extinfs: list[float]
    target_duration: int | None
    endlist: bool
    playlist_type: str | None
    media: list[dict[str, str]]
    stream_infs: list[tuple[dict[str, str], str]]
    maps: list[str]


def parse_playlist(out_dir: Path, rel: str) -> PlaylistInfo:
    path = _resolve_under(out_dir, rel)
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    require(lines and lines[0] == "#EXTM3U", f"{rel}: no empieza por #EXTM3U")
    uris: list[str] = []
    extinfs: list[float] = []
    target: int | None = None
    endlist = False
    playlist_type: str | None = None
    media: list[dict[str, str]] = []
    stream_infs: list[tuple[dict[str, str], str]] = []
    maps: list[str] = []
    pending_stream: dict[str, str] | None = None
    pending_extinf: float | None = None
    base = path.parent
    root = out_dir.resolve()
    for line in lines[1:]:
        if line == "":
            continue
        if line.startswith("#"):
            if line.startswith("#EXT-X-TARGETDURATION:"):
                raw = line.split(":", 1)[1].strip()
                require(raw.isdigit(), f"{rel}: TARGETDURATION no numérico")
                target = int(raw)
            elif line == "#EXT-X-ENDLIST":
                endlist = True
            elif line.startswith("#EXT-X-PLAYLIST-TYPE:"):
                playlist_type = line.split(":", 1)[1].strip()
            elif line.startswith("#EXT-X-MEDIA:"):
                attrs = parse_playlist_attrs(line.split(":", 1)[1])
                media.append(attrs)
                uri = attrs.get("URI")
                if uri:
                    _check_playlist_uri(base, root, uri, rel)
            elif line.startswith("#EXT-X-MAP:"):
                attrs = parse_playlist_attrs(line.split(":", 1)[1])
                uri = attrs.get("URI")
                require(uri is not None, f"{rel}: EXT-X-MAP sin URI")
                maps.append(uri)
                _check_playlist_uri(base, root, uri, rel)
            elif line.startswith("#EXT-X-STREAM-INF:"):
                pending_stream = parse_playlist_attrs(line.split(":", 1)[1])
            elif line.startswith("#EXTINF:"):
                raw = line[len("#EXTINF:") :].split(",", 1)[0].strip()
                try:
                    pending_extinf = float(raw)
                except ValueError:
                    fail(f"{rel}: EXTINF no numérico: {line!r}")
            continue
        # URI line
        require("://" not in line, f"{rel}: URI absoluta no permitida en playlist: {line!r}")
        require(not line.startswith("/"), f"{rel}: URI con ruta absoluta no permitida: {line!r}")
        require(".." not in line.split("/"), f"{rel}: '..' prohibido en URI: {line!r}")
        uris.append(line)
        _check_playlist_uri(base, root, line, rel)
        if pending_stream is not None:
            stream_infs.append((pending_stream, line))
            pending_stream = None
        elif pending_extinf is not None:
            extinfs.append(pending_extinf)
            pending_extinf = None
        else:
            fail(f"{rel}: URI sin EXTINF ni EXT-X-STREAM-INF: {line!r}")
    require(pending_stream is None, f"{rel}: EXT-X-STREAM-INF sin URI")
    require(pending_extinf is None, f"{rel}: EXTINF sin URI")
    require(bool(uris), f"{rel}: playlist sin URIs")
    return PlaylistInfo(rel, text, uris, extinfs, target, endlist, playlist_type, media, stream_infs, maps)


def _check_playlist_uri(base: Path, root: Path, uri: str, rel: str) -> Path:
    require(uri and not uri.startswith(("http://", "https://", "//")), f"{rel}: URI no relativa {uri!r}")
    candidate = (base / uri).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        fail(f"{rel}: URI escapa del directorio de salida: {uri!r}")
    require(candidate.is_file(), f"{rel}: URI inexistente {uri!r} -> {candidate.name}")
    return candidate


def validate_playlists(out_dir: Path, scenarios: Sequence[dict]) -> dict[str, PlaylistInfo]:
    """Validate every HLS playlist: structure, URIs, tags and durations."""
    covered = {scenario["id"]: scenario for scenario in scenarios}
    playlists: dict[str, PlaylistInfo] = {}
    by_rel = {
        rel: scenario
        for scenario in scenarios
        for rel in scenario["artifacts"]
    }
    # First pass: parse every playlist so masters can reference playlists that
    # appear later in alphabetical order (e.g. video/index.m3u8 after master.m3u8).
    for scenario in scenarios:
        for rel in scenario["artifacts"]:
            if not rel.endswith(".m3u8") or scenario["id"] == "S17":
                continue  # S17 is malformed on purpose; checked separately
            playlists[rel] = parse_playlist(out_dir, rel)
    for scenario in scenarios:
        for rel in scenario["artifacts"]:
            if not rel.endswith(".m3u8"):
                continue
            sid = scenario["id"]
            if sid == "S17":
                continue
            info = playlists[rel]
            ctx = f"{sid} {rel}"
            require(info.target_duration is None or info.target_duration >= 1, f"{ctx}: TARGETDURATION inválido")
            if info.stream_infs:
                # Master playlist.
                require(info.extinfs == [], f"{ctx}: un máster no debe tener EXTINF")
                require(info.target_duration is None, f"{ctx}: un máster no lleva TARGETDURATION")
                require(not info.endlist, f"{ctx}: un máster no lleva ENDLIST")
                for attrs, uri in info.stream_infs:
                    require("BANDWIDTH" in attrs and attrs["BANDWIDTH"].isdigit() and int(attrs["BANDWIDTH"]) > 0, f"{ctx}: variante sin BANDWIDTH válido ({uri})")
                    require("RESOLUTION" in attrs and re.fullmatch(r"\d+x\d+", attrs["RESOLUTION"]) is not None, f"{ctx}: variante sin RESOLUTION ({uri})")
                    require("FRAME-RATE" in attrs, f"{ctx}: variante sin FRAME-RATE ({uri})")
                    target_rel = (Path(rel).parent / uri).as_posix()
                    require(target_rel in playlists, f"{ctx}: la variante {uri!r} no es una playlist validada")
                if info.media:
                    groups_by_type: dict[str, set[str]] = {}
                    for attrs in info.media:
                        mtype = attrs.get("TYPE")
                        require(mtype in ("AUDIO", "SUBTITLES"), f"{ctx}: EXT-X-MEDIA con TYPE inesperado {mtype!r}")
                        group = attrs.get("GROUP-ID")
                        require(bool(group), f"{ctx}: EXT-X-MEDIA sin GROUP-ID")
                        require(bool(attrs.get("NAME")), f"{ctx}: EXT-X-MEDIA sin NAME")
                        require(bool(attrs.get("LANGUAGE")), f"{ctx}: EXT-X-MEDIA sin LANGUAGE")
                        require(attrs.get("URI") is not None, f"{ctx}: EXT-X-MEDIA sin URI")
                        require(attrs.get("URI", "").endswith(".m3u8"), f"{ctx}: EXT-X-MEDIA URI no es playlist")
                        groups_by_type.setdefault(mtype, set()).add(group or "")
                        if mtype == "AUDIO":
                            require(attrs.get("CHANNELS") in ("2", "6"), f"{ctx}: rendición de audio sin CHANNELS 2/6")
                            require(attrs.get("DEFAULT") in ("YES", "NO"), f"{ctx}: rendición de audio sin DEFAULT")
                    for attrs, uri in info.stream_infs:
                        for mtype, attr_name in (("AUDIO", "AUDIO"), ("SUBTITLES", "SUBTITLES")):
                            group = attrs.get(attr_name)
                            if group is not None:
                                require(group in groups_by_type.get(mtype, set()), f"{ctx}: la variante {uri} referencia grupo {mtype} {group!r} inexistente")
                        if attrs.get("SUBTITLES") is not None:
                            require(any(media.get("TYPE") == "SUBTITLES" for media in info.media), f"{ctx}: SUBTITLES sin EXT-X-MEDIA")
                continue
            # Media playlist.
            require(info.extinfs, f"{ctx}: playlist de medios sin EXTINF")
            require(info.target_duration is not None, f"{ctx}: playlist de medios sin TARGETDURATION")
            require(
                info.target_duration >= max(info.extinfs) - 1e-6,
                f"{ctx}: TARGETDURATION {info.target_duration} < max EXTINF {max(info.extinfs):.3f}",
            )
            expected_duration = covered[sid]["duration_seconds"]
            total = sum(info.extinfs)
            require(
                abs(total - expected_duration) <= 0.2,
                f"{ctx}: suma EXTINF {total:.3f}s != duración esperada {expected_duration}s",
            )
            if covered[sid]["live"]:
                require(not info.endlist, f"{ctx}: una playlist live no debe llevar ENDLIST")
                require(info.playlist_type is None, f"{ctx}: una playlist live no debe declarar PLAYLIST-TYPE")
            else:
                require(info.endlist, f"{ctx}: una playlist VOD debe llevar ENDLIST")
                require(info.playlist_type in (None, "VOD"), f"{ctx}: PLAYLIST-TYPE inesperado {info.playlist_type!r} para VOD")
            for uri in info.maps:
                require(uri.endswith(".mp4"), f"{ctx}: EXT-X-MAP inesperado {uri!r}")
            if info.maps:
                require(info.text.count("#EXT-X-MAP:") >= 1 and any(rel.endswith(".m4s") for rel in by_rel), f"{ctx}: mapa sin segmentos fMP4")
    return playlists


def validate_subtitles(out_dir: Path, scenarios: Sequence[dict]) -> None:
    """Validate WebVTT in HLS, mov_text in MP4 and SRT/WebVTT sidecars."""
    by_id = {scenario["id"]: scenario for scenario in scenarios}
    for scenario in scenarios:
        sid = scenario["id"]
        for sub in scenario["subtitles"]:
            ctx = f"{sid} subtítulos ({sub['delivery']}/{sub['type']})"
            if sub["delivery"] == "in-band-hls":
                playlist_rel = sub["playlist"]
                info = parse_playlist(out_dir, playlist_rel)
                require(info.endlist and not info.stream_infs, f"{ctx}: la playlist de subtítulos debe ser VOD de medios")
                require(len(info.extinfs) == 2 and all(abs(value - 4.0) < 1e-6 for value in info.extinfs), f"{ctx}: se esperaban 2 segmentos de 4 s")
                require(info.uris == ["sub-000.vtt", "sub-001.vtt"], f"{ctx}: segmentos VTT inesperados {info.uris}")
                # ffprobe understands the HLS WebVTT rendition as a subtitle stream.
                info_probe = probe_json(out_dir / playlist_rel)
                require(info_probe.get("format", {}).get("format_name") == "hls", f"{ctx}: la playlist VTT no se detecta como HLS")
                sub_streams = [s for s in info_probe.get("streams", []) if s.get("codec_type") == "subtitle"]
                require(len(sub_streams) == 1 and sub_streams[0].get("codec_name") == "webvtt", f"{ctx}: ffprobe no ve un flujo webvtt en la playlist")
                expected_maps = [0, 360000]
                expected_cues = [
                    ("00:00:00.500 --> 00:00:03.500", f"[{sid}] Subtítulo sintético · primera frase."),
                    ("00:00:00.200 --> 00:00:03.500", f"[{sid}] Subtítulo sintético · segunda frase."),
                ]
                for index, seg_rel in enumerate(sub["segments"]):
                    seg_path = out_dir / seg_rel
                    text = seg_path.read_text(encoding="utf-8")
                    require(text.startswith("WEBVTT\n"), f"{ctx}: {seg_rel} no empieza por WEBVTT")
                    expected_header = f"X-TIMESTAMP-MAP=LOCAL:00:00:00.000,MPEGTS:{expected_maps[index]}"
                    require(expected_header in text.splitlines(), f"{ctx}: {seg_rel} sin {expected_header}")
                    timing, cue_text = expected_cues[index]
                    require(timing in text, f"{ctx}: {seg_rel} sin el timing esperado {timing}")
                    require(cue_text in text, f"{ctx}: {seg_rel} sin el texto inventado esperado")
                    require(text.count("-->") == 1, f"{ctx}: {seg_rel} debe tener exactamente un cue")
                    seg_probe = probe_json(seg_path)
                    seg_streams = [s for s in seg_probe.get("streams", []) if s.get("codec_type") == "subtitle"]
                    require(len(seg_streams) == 1 and seg_streams[0].get("codec_name") == "webvtt", f"{ctx}: ffprobe no reconoce {seg_rel} como WebVTT")
                # Master must wire the subtitle group to the variant.
                master_rel = Path(sub["playlist"]).parent.parent / "master.m3u8"
                master = parse_playlist(out_dir, master_rel.as_posix())
                require(
                    any(m.get("TYPE") == "SUBTITLES" and m.get("GROUP-ID") == sub["group"] and m.get("LANGUAGE") == sub["language"] and m.get("URI") == "subs/index.m3u8" for m in master.media),
                    f"{ctx}: el máster no declara la rendición de subtítulos",
                )
                require(
                    any(attrs.get("SUBTITLES") == sub["group"] for attrs, _ in master.stream_infs),
                    f"{ctx}: la variante no referencia el grupo de subtítulos",
                )
            elif sub["delivery"] == "embedded":
                require(sub["type"] == "mov_text", f"{ctx}: embedded debe ser mov_text")
                mp4_rel = scenario["url"].split(f"{LOOPBACK_HOST}:{LOOPBACK_PORT}/", 1)[1]
                mp4_path = out_dir / mp4_rel
                info = probe_json(mp4_path)
                sub_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "subtitle"]
                require(len(sub_streams) == 1, f"{ctx}: se esperaba 1 pista de subtítulos incrustada")
                stream = sub_streams[0]
                require(stream.get("codec_name") == "mov_text", f"{ctx}: la pista incrustada no es mov_text ({stream.get('codec_name')!r})")
                require(stream.get("tags", {}).get("language") == sub["language"], f"{ctx}: idioma de la pista incrustada incorrecto")
                proc = subprocess.run(
                    [
                        tool_path("ffmpeg"),
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-nostdin",
                        "-i",
                        str(mp4_path),
                        "-map",
                        "0:s:0",
                        "-f",
                        "srt",
                        "-",
                    ],
                    capture_output=True,
                    text=True,
                    env=_env(),
                    timeout=60,
                    check=False,
                )
                require(proc.returncode == 0, f"{ctx}: no se pudo extraer mov_text con ffmpeg")
                extracted = proc.stdout
                require(f"[{sid}]" in extracted, f"{ctx}: el texto extraído no contiene el marcador [{sid}]")
                require("primera frase" in extracted and "segunda frase" in extracted, f"{ctx}: faltan frases inventadas en mov_text")
                require(extracted.count("-->") == 2, f"{ctx}: se esperaban 2 cues mov_text")
                require("00:00:00,500 --> 00:00:03,500" in extracted and "00:00:04,200 --> 00:00:07,500" in extracted, f"{ctx}: timings mov_text inesperados")
            else:
                if sub["type"] == "webvtt":
                    continue  # validated together with the paired SRT sidecar below
                srt_rel = sub["path"]
                # Validate the SRT and the WebVTT sidecar of the same scenario together.
                vtt_entries = [item for item in scenario["subtitles"] if item["delivery"] == "sidecar" and item["type"] == "webvtt"]
                require(len(vtt_entries) == 1, f"{ctx}: falta el sidecar WebVTT emparejado")
                vtt_rel = vtt_entries[0]["path"]
                srt_text_content = (out_dir / srt_rel).read_text(encoding="utf-8")
                vtt_text_content = (out_dir / vtt_rel).read_text(encoding="utf-8")
                require(srt_text_content.startswith("1\n00:00:00,500 --> 00:00:03,500\n"), f"{ctx}: SRT sin primer cue esperado")
                require("00:00:04,200 --> 00:00:07,500" in srt_text_content, f"{ctx}: SRT sin segundo cue esperado")
                require(srt_text_content.count("-->") == 2, f"{ctx}: SRT debe tener 2 cues")
                require(vtt_text_content.startswith("WEBVTT\n\n00:00:00.500 --> 00:00:03.500\n"), f"{ctx}: WebVTT sidecar sin primer cue esperado")
                require("00:00:04.200 --> 00:00:07.500" in vtt_text_content, f"{ctx}: WebVTT sidecar sin segundo cue esperado")
                require(vtt_text_content.count("-->") == 2, f"{ctx}: WebVTT sidecar debe tener 2 cues")
                for phrase in ("primera frase", "segunda frase"):
                    cue_text = f"[{sid}] Subtítulo sintético · {phrase}."
                    require(cue_text in srt_text_content, f"{ctx}: SRT sin {phrase!r}")
                    require(cue_text in vtt_text_content, f"{ctx}: WebVTT sidecar sin {phrase!r}")
                srt_probe = probe_json(out_dir / srt_rel)
                require(any(s.get("codec_name") == "subrip" for s in srt_probe.get("streams", [])), f"{ctx}: ffprobe no reconoce el SRT")
                vtt_probe = probe_json(out_dir / vtt_rel)
                require(any(s.get("codec_name") == "webvtt" for s in vtt_probe.get("streams", [])), f"{ctx}: ffprobe no reconoce el WebVTT sidecar")
                mp4_rel = scenario["url"].split(f"{LOOPBACK_HOST}:{LOOPBACK_PORT}/", 1)[1]
                mp4_probe = probe_json(out_dir / mp4_rel)
                require(not any(s.get("codec_type") == "subtitle" for s in mp4_probe.get("streams", [])), f"{ctx}: el MP4 no debe incrustar subtítulos")


def _parse_utc(value: Any, *, context: str) -> datetime:
    require(isinstance(value, str) and value.endswith("Z"), f"{context}: fecha UTC con sufijo Z obligatoria")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        fail(f"{context}: fecha UTC inválida {value!r}")


def validate_catchup(out_dir: Path, scenario: dict, artifacts: set[str]) -> None:
    """Validate the invented catch-up catalogue and its archive references."""
    ctx = f"{scenario['id']} catch-up"
    catalog_rel = "catchup/catalog.json"
    catalog_path = out_dir / catalog_rel
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"{ctx}: catálogo inválido: {error}")
    require(catalog.get("schema") == "tivirust.fixtures.catchup.v1", f"{ctx}: schema de catálogo inesperado")
    require(catalog.get("synthetic") is True, f"{ctx}: el catálogo debe marcarse synthetic=true")
    channel = catalog.get("channel")
    require(isinstance(channel, dict) and channel.get("id") and channel.get("name"), f"{ctx}: canal de catálogo inválido")
    window = catalog.get("window")
    require(isinstance(window, dict), f"{ctx}: falta window")
    w_start = _parse_utc(window.get("start"), context=f"{ctx}.window.start")
    w_end = _parse_utc(window.get("end"), context=f"{ctx}.window.end")
    require((w_end - w_start).total_seconds() == window.get("duration_hours", 0) * 3600, f"{ctx}: ventana incoherente")
    programmes = catalog.get("programmes")
    require(isinstance(programmes, list) and len(programmes) == 2, f"{ctx}: se esperaban 2 programas")
    previous_end: datetime | None = None
    for index, programme in enumerate(programmes):
        pctx = f"{ctx}.programmes[{index}]"
        require(isinstance(programme, dict), f"{pctx}: debe ser objeto")
        for key in ("id", "title", "start", "end", "duration_seconds", "media_duration_seconds", "archive_url"):
            require(key in programme, f"{pctx}: falta {key}")
        start = _parse_utc(programme["start"], context=f"{pctx}.start")
        end = _parse_utc(programme["end"], context=f"{pctx}.end")
        require(w_start <= start < end <= w_end, f"{pctx}: fuera de la ventana del catálogo")
        require((end - start).total_seconds() == programme["duration_seconds"], f"{pctx}: start/end no cuadran con duration_seconds")
        require(programme["duration_seconds"] == programme["media_duration_seconds"] == 8, f"{pctx}: duración sintética esperada de 8 s")
        if previous_end is not None:
            require(start >= previous_end, f"{pctx}: programas solapados")
        previous_end = end
        archive = programme["archive_url"]
        require(isinstance(archive, str) and "://" not in archive and not archive.startswith("/"), f"{pctx}: archive_url debe ser relativa al catálogo")
        require(".." not in archive.split("/"), f"{pctx}: '..' prohibido en archive_url")
        resolved_rel = (Path(catalog_rel).parent / archive).as_posix()
        require(resolved_rel in artifacts, f"{pctx}: archive_url {archive!r} no corresponde a un artefacto ({resolved_rel})")
        require(resolved_rel.startswith("catchup/archive/"), f"{pctx}: archivo de catch-up fuera de catchup/archive/")
    # The scenario URL is the first archive; auxiliary URLs cover catalogue and second archive.
    url_rel = scenario["path"].lstrip("/")
    require(url_rel == "catchup/archive/prog-001/index.m3u8", f"{ctx}: URL principal inesperada")
    require("catchup/catalog.json" in scenario["artifacts"], f"{ctx}: falta el catálogo en artefactos")
    require("catchup/archive/prog-002/index.m3u8" in scenario["artifacts"], f"{ctx}: falta el segundo archivo en artefactos")
    require("catchup/catalog.json" in scenario["auxiliary_urls"][0], f"{ctx}: el catálogo debe figurar en auxiliary_urls")


def validate_media(out_dir: Path, scenarios: Sequence[dict]) -> None:
    """ffprobe and content checks for every playable/recovery artifact."""
    by_id = {scenario["id"]: scenario for scenario in scenarios}
    for sid, scenario in by_id.items():
        if sid in ("S15", "S20"):
            continue
        artifacts = set(scenario["artifacts"])
        video = scenario["video"]
        audio = scenario["audio"]
        if sid == "S17":
            malformed_rel = "faults/malformed/index.m3u8"
            text = (out_dir / malformed_rel).read_text(encoding="utf-8")
            require(not text.startswith("#EXTM3U"), "S17: la playlist malformada no debe empezar por #EXTM3U")
            require("TARGETDURATION:banana" in text, "S17: falta el TARGETDURATION inválido")
            require("not-a-number" in text and "esto no es una uri" in text, "S17: falta el EXTINF/URI inválido")
            returncode, stderr = ffprobe_returncode(out_dir / malformed_rel)
            require(returncode != 0, "S17: ffprobe debería rechazar la playlist malformada y devolvió 0")
            require(bool(stderr), "S17: ffprobe no emitió diagnóstico para la playlist malformada")
            continue
        if sid == "S01":
            assert_probe(out_dir, "hls/live-1080p-avc-aac/index.m3u8", kind="hls", video=video, audio=audio, duration=None, context=sid)
        elif sid == "S02":
            assert_probe(out_dir, "hls/live-4k-hevc-ac3/index.m3u8", kind="hls", video=video, audio=audio, duration=None, context=sid)
        elif sid == "S03":
            assert_probe(out_dir, "hls/vod-1080p-avc-aac-subs/video/index.m3u8", kind="hls", video=video, audio=audio, duration=8.0, context=sid)
        elif sid == "S04":
            info = assert_probe(out_dir, "hls/vod-4k-hevc-aac51-fmp4/video/index.m3u8", kind="hls", video=video, audio=audio, duration=8.0, context=sid)
            vstream = next(s for s in info["streams"] if s["codec_type"] == "video")
            require(vstream.get("codec_tag_string") == "hvc1", "S04: el vídeo HEVC fMP4 debe llevar tag hvc1")
            playlist = parse_playlist(out_dir, "hls/vod-4k-hevc-aac51-fmp4/video/index.m3u8")
            require(playlist.maps == ["init.mp4"], f"S04: EXT-X-MAP inesperado {playlist.maps}")
            require((out_dir / "hls/vod-4k-hevc-aac51-fmp4/video/init.mp4").is_file(), "S04: falta init.mp4")
        elif sid == "S05":
            variant_expectations = [
                ("v1080", {**video, "width": 1920, "height": 1080}),
                ("v720", {**video, "width": 1280, "height": 720}),
            ]
            for name, expected_video in variant_expectations:
                assert_probe(out_dir, f"hls/vod-abr-1080p-720p-avc-aac/{name}/index.m3u8", kind="hls", video=expected_video, audio=audio, duration=8.0, context=sid)
            master = parse_playlist(out_dir, "hls/vod-abr-1080p-720p-avc-aac/master.m3u8")
            resolutions = [attrs.get("RESOLUTION") for attrs, _ in master.stream_infs]
            require(resolutions == ["1920x1080", "1280x720"], f"S05: variantes inesperadas {resolutions}")
            bandwidths = [int(attrs["BANDWIDTH"]) for attrs, _ in master.stream_infs]
            require(bandwidths[0] > bandwidths[1], f"S05: BANDWIDTH de 1080p debería superar al de 720p ({bandwidths})")
            require(all("CODECS" in attrs and attrs["CODECS"].startswith("avc1.") for attrs, _ in master.stream_infs), "S05: faltan CODECS AVC en el máster")
        elif sid == "S06":
            assert_probe(out_dir, "hls/vod-1080p-multiaudio/video/index.m3u8", kind="hls", video=video, audio=[], duration=8.0, audio_absent=True, context=sid)
            video_playlist = parse_playlist(out_dir, "hls/vod-1080p-multiaudio/video/index.m3u8")
            require(len(video_playlist.extinfs) == 2 and sum(video_playlist.extinfs) == 8.0, "S06: el vídeo debe durar 8 s en 2 segmentos")
            for index, name in enumerate(("audio-es", "audio-en")):
                audio_meta = audio[index]
                audio_info = assert_probe(out_dir, f"hls/vod-1080p-multiaudio/{name}/index.m3u8", kind="hls", video=None, audio=[audio_meta], duration=None, video_absent=True, context=f"{sid}/{name}")
                require(abs(_fmt_duration(audio_info) - 7.92) <= 0.2, f"S06/{name}: duración de audio inesperada {_fmt_duration(audio_info)}")
                playlist = parse_playlist(out_dir, f"hls/vod-1080p-multiaudio/{name}/index.m3u8")
                require(len(playlist.extinfs) == 2, f"S06/{name}: se esperaban 2 segmentos de audio (sin cola residual)")
            master = parse_playlist(out_dir, "hls/vod-1080p-multiaudio/master.m3u8")
            audio_media = [m for m in master.media if m.get("TYPE") == "AUDIO"]
            require(len(audio_media) == 2, f"S06: se esperaban 2 rendiciones de audio en el máster")
            require([m.get("LANGUAGE") for m in audio_media] == ["spa", "eng"], "S06: idiomas de audio inesperados en el máster")
            require([m.get("DEFAULT") for m in audio_media] == ["YES", "NO"], "S06: DEFAULT de audio inesperado")
            require([m.get("CHANNELS") for m in audio_media] == ["2", "6"], "S06: canales de audio inesperados en el máster")
            require(master.stream_infs[0][0].get("AUDIO") == "aud", "S06: la variante no referencia el grupo de audio 'aud'")
        elif sid == "S07":
            info = assert_probe(out_dir, "ts/progressive-1080p-avc-mp2.ts", kind="mpegts", video=video, audio=audio, duration=10.0, context=sid)
            start = float(info.get("format", {}).get("start_time", "nan"))
            require(abs(start) <= 0.1, f"S07: start_time inesperado {start}")
        elif sid == "S08":
            assert_probe(out_dir, "ts/progressive-1080p-hevc-aac51.ts", kind="mpegts", video=video, audio=audio, duration=8.0, context=sid)
        elif sid in ("S09", "S11", "S14", "S25", "S26"):
            rel = scenario["path"].lstrip("/")
            info = assert_probe(out_dir, rel, kind="mp4", video=video, audio=audio, duration=8.0, context=sid)
            assert_faststart(out_dir / rel, context=sid)
            if video["codec"] == "hevc":
                vstream = next(s for s in info["streams"] if s["codec_type"] == "video")
                require(vstream.get("codec_tag_string") == "hvc1", f"{sid}: el vídeo HEVC debe llevar tag hvc1")
        elif sid == "S10":
            rel = scenario["path"].lstrip("/")
            info = assert_probe(out_dir, rel, kind="mp4", video=video, audio=audio, duration=8.0, context=sid)
            assert_faststart(out_dir / rel, context=sid)
            subs = [s for s in info["streams"] if s["codec_type"] == "subtitle"]
            require(not subs, "S10: el MP4 no debe incrustar subtítulos")
        elif sid == "S12":
            validate_catchup(out_dir, scenario, artifacts)
            for name in ("prog-001", "prog-002"):
                assert_probe(out_dir, f"catchup/archive/{name}/index.m3u8", kind="hls", video=video, audio=audio, duration=8.0, context=f"{sid}/{name}")
        elif sid == "S13":
            info = assert_probe(out_dir, "hls/vod-1080p50-avc-aac/index.m3u8", kind="hls", video=video, audio=audio, duration=8.0, context=sid)
            vstream = next(s for s in info["streams"] if s["codec_type"] == "video")
            require(vstream.get("r_frame_rate") == "50/1", "S13: se esperaban 50 fps reales")
        elif sid in ("S16", "S18", "S19"):
            rel = scenario["path"].lstrip("/")
            info = assert_probe(out_dir, rel, kind="hls", video=video, audio=audio, duration=8.0, context=sid)
            require(info.get("format", {}).get("format_name") == "hls", f"{sid}: la playlist debe ser HLS")
        elif sid == "S21":
            rel = "hls/vod-1080p-avc-aac-fmp4/video/index.m3u8"
            assert_probe(out_dir, rel, kind="hls", video=video, audio=audio, duration=8.0, context=sid)
            playlist = parse_playlist(out_dir, rel)
            require(playlist.maps == ["init.mp4"], f"S21: EXT-X-MAP inesperado {playlist.maps}")
            require((out_dir / "hls/vod-1080p-avc-aac-fmp4/video/init.mp4").is_file(), "S21: falta init.mp4")
            require(len(playlist.uris) == 2 and all(uri.endswith(".m4s") for uri in playlist.uris), f"S21: segmentos .m4s inesperados {playlist.uris}")
            master = parse_playlist(out_dir, "hls/vod-1080p-avc-aac-fmp4/master.m3u8")
            require(len(master.stream_infs) == 1, "S21: el máster debe declarar una única variante")
            attrs, uri = master.stream_infs[0]
            require(uri == "video/index.m3u8", f"S21: variante inesperada {uri!r}")
            require(attrs.get("RESOLUTION") == "1920x1080", f"S21: RESOLUTION inesperada {attrs.get('RESOLUTION')!r}")
            require(attrs.get("CODECS", "").startswith("avc1."), f"S21: CODECS sin AVC en el máster ({attrs.get('CODECS')!r})")
        elif sid == "S22":
            info = assert_probe(out_dir, "ts/progressive-1080p-avc-aac.ts", kind="mpegts", video=video, audio=audio, duration=8.0, context=sid)
            start = float(info.get("format", {}).get("start_time", "nan"))
            require(abs(start) <= 0.1, f"S22: start_time inesperado {start}")
        elif sid == "S23":
            root_rel = "hls/live-abr-1080p-720p-avc-aac"
            variant_expectations = [
                ("v1080", {**video, "width": 1920, "height": 1080}),
                ("v720", {**video, "width": 1280, "height": 720}),
            ]
            for name, expected_video in variant_expectations:
                assert_probe(out_dir, f"{root_rel}/{name}/index.m3u8", kind="hls", video=expected_video, audio=audio, duration=None, context=f"{sid}/{name}")
                playlist = parse_playlist(out_dir, f"{root_rel}/{name}/index.m3u8")
                require(
                    len(playlist.extinfs) == 3 and all(abs(value - 4.0) < 1e-6 for value in playlist.extinfs),
                    f"S23/{name}: se esperaban 3 segmentos de 4 s ({playlist.extinfs})",
                )
                require(
                    not playlist.endlist and playlist.playlist_type is None,
                    f"S23/{name}: la variante live no debe llevar ENDLIST ni PLAYLIST-TYPE",
                )
            master = parse_playlist(out_dir, f"{root_rel}/master.m3u8")
            resolutions = [attrs.get("RESOLUTION") for attrs, _ in master.stream_infs]
            require(resolutions == ["1920x1080", "1280x720"], f"S23: variantes inesperadas {resolutions}")
            bandwidths = [int(attrs["BANDWIDTH"]) for attrs, _ in master.stream_infs]
            require(bandwidths[0] > bandwidths[1], f"S23: BANDWIDTH de 1080p debería superar al de 720p ({bandwidths})")
            require(
                all("CODECS" in attrs and attrs["CODECS"].startswith("avc1.") for attrs, _ in master.stream_infs),
                "S23: faltan CODECS AVC en el máster",
            )
            require(not master.endlist and master.playlist_type is None, "S23: el máster live no lleva ENDLIST ni PLAYLIST-TYPE")
        elif sid == "S24":
            assert_probe(out_dir, "hls/vod-1080p-hevc-aac51/index.m3u8", kind="hls", video=video, audio=audio, duration=8.0, context=sid)
            playlist = parse_playlist(out_dir, "hls/vod-1080p-hevc-aac51/index.m3u8")
            require(len(playlist.extinfs) == 2 and abs(sum(playlist.extinfs) - 8.0) <= 0.2, "S24: se esperaban 2 segmentos TS de 4 s")
            require(not playlist.maps, "S24: no debe usar EXT-X-MAP (los segmentos son MPEG-TS)")
        else:  # pragma: no cover - matrix guarantees the ID set
            fail(f"validación de medios no implementada para {sid}")

    validate_subtitles(out_dir, scenarios)


def validate_decoding(out_dir: Path, scenarios: Sequence[dict], playlists: dict[str, "PlaylistInfo"]) -> int:
    """Decode every audio/video artifact with ffmpeg to prove it is playable.

    * Every MPEG-TS and MP4 artifact is decoded individually.  This covers all
      H.264/HEVC clips (HLS TS segments, progressive TS, MP4 VOD and fault
      media) and the audio-only segments of S06.
    * Every HLS VOD media playlist that carries audio/video is decoded as a
       playlist as well; this exercises the fMP4 init + .m4s path of S04/S21
       and segment continuity for VOD, S06 audio renditions, S13/S24 and
       S16/S18/S19.
     * The live playlists S01/S02/S23 are not fed to ffmpeg as playlists: without
       ENDLIST its HLS demuxer waits for segments that never arrive (the
       generator is static).  Their segments are decoded individually and their
       structure is checked by validate_playlists/ffprobe.
    * The WebVTT subtitle rendition of S03 is not an A/V stream; it is checked
      by validate_subtitles/ffprobe.  Master playlists are not decoded because
      their media playlists are.

    Any non-zero exit code or any stderr output under ``-v error`` is a
    validation failure.  Coherent with the zero-URL policy, the decoded
    H.264 artifacts no longer carry the libx264 SEI banner.
    """
    global _DECODE_CALLS
    targets: set[str] = set()
    for scenario in scenarios:
        for rel in scenario["artifacts"]:
            if rel.endswith("/init.mp4"):
                continue  # fMP4 init is decoded through its playlist
            if rel.endswith((".ts", ".mp4")):
                targets.add(rel)
    scenario_by_playlist: dict[str, dict] = {}
    for scenario in scenarios:
        for rel in scenario["artifacts"]:
            if rel.endswith(".m3u8"):
                scenario_by_playlist[rel] = scenario
    for rel, info in playlists.items():
        scenario = scenario_by_playlist.get(rel)
        require(scenario is not None, f"{rel}: playlist sin escenario asociado")
        if not info.extinfs:
            continue  # master playlist: its media playlists are decoded
        if scenario["live"]:
            continue  # covered by per-segment decode (ffmpeg waits on live playlists)
        if any(uri.endswith(".vtt") for uri in info.uris):
            continue  # WebVTT rendition, validated in validate_subtitles
        targets.add(rel)
    ordered = sorted(targets)
    before = _DECODE_CALLS
    for rel in ordered:
        target = out_dir / rel
        try:
            proc = subprocess.run(
                [
                    tool_path("ffmpeg"),
                    "-hide_banner",
                    "-nostdin",
                    "-v",
                    "error",
                    "-i",
                    str(target),
                    "-f",
                    "null",
                    "-",
                ],
                capture_output=True,
                text=True,
                env=_env(),
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            fail(f"la decodificación de {rel} excedió 120 s")
        _DECODE_CALLS += 1
        stderr = (proc.stderr or "").strip()
        if proc.returncode != 0 or stderr:
            detail = stderr[-700:] if stderr else "sin diagnóstico"
            fail(f"ffmpeg no pudo decodificar {rel} (código {proc.returncode}): {detail}")
    count = _DECODE_CALLS - before
    require(count == len(ordered) and count > 0, "no se ejecutaron las decodificaciones esperadas")
    return count


def validate_fault_logic(out_dir: Path, scenarios: Sequence[dict]) -> None:
    """Exercise serve.py's pure fault planner without opening any socket."""
    require(fixture_server is not None, f"no se pudo importar serve.py: {_SERVE_IMPORT_ERROR}")
    by_id = {scenario["id"]: scenario for scenario in scenarios}
    specs = fixture_server.load_fault_specs(SCENARIOS_PATH)
    spec_by_id = {spec.scenario_id: spec for spec in specs}
    require(
        set(spec_by_id) == {"S15", "S16", "S17", "S18", "S19", "S20"},
        f"especificaciones de fallo inesperadas: {sorted(spec_by_id)}",
    )
    state = fixture_server.FaultState()
    plan = fixture_server.plan_request

    # S15 — 404 for any path under the prefix, GET and HEAD.
    for method in ("GET", "HEAD"):
        response = plan(state, "/faults/not-found/index.m3u8", method, specs)
        require(response.status == 404 and response.kind == "text", "S15: se esperaba 404 de texto")
        require(response.body is not None and b"404" in response.body, "S15: cuerpo 404 sin marcador")
    require(plan(state, "/faults/not-found/otro/recurso.ts", "GET", specs).status == 404, "S15: el prefijo 404 debe cubrir subrutas")
    require(not (out_dir / "faults/not-found").exists(), "S15: no debe existir faults/not-found en la salida")

    # S16 — playlist static, every .ts delayed.
    playlist_plan = plan(state, "/faults/stall/index.m3u8", "GET", specs)
    require(playlist_plan.kind == "static" and playlist_plan.status == 200 and playlist_plan.file == "faults/stall/index.m3u8", "S16: la playlist debe servirse sin retardo")
    for name in ("seg-000.ts", "seg-001.ts"):
        segment_plan = plan(state, f"/faults/stall/{name}", "GET", specs)
        require(segment_plan.kind == "stall" and segment_plan.status == 200, f"S16: {name} debe quedar en stall")
        expected_delay = float(by_id["S16"]["fault"]["delay_seconds"])
        require(abs(segment_plan.delay_seconds - expected_delay) < 1e-9, f"S16: retardo {segment_plan.delay_seconds} != {expected_delay}")
        require(out_dir / segment_plan.file is not None and (out_dir / segment_plan.file).is_file(), f"S16: falta el artefacto de {name}")
        hint = by_id["S16"]["fault"]["client_timeout_hint_ms"]
        require(segment_plan.delay_seconds * 1000 > hint, "S16: el retardo debe superar el timeout de cliente sugerido")
    require(plan(state, "/faults/stall/otro.ts", "GET", specs).kind == "stall", "S16: cualquier .ts bajo el prefijo debe sufrir stall")

    # S17 — malformed playlist is a static 200 file whose content is rejected.
    malformed_plan = plan(state, "/faults/malformed/index.m3u8", "GET", specs)
    require(malformed_plan.kind == "static" and malformed_plan.status == 200 and malformed_plan.file == "faults/malformed/index.m3u8", "S17: la playlist malformada debe servirse como estático 200")
    require(malformed_plan.file is not None and (out_dir / malformed_plan.file).is_file(), "S17: falta el artefacto malformado")

    # S18 — HEAD does not consume; first N GET are 503 with Retry-After; then 200.
    state.reset()
    flaky = "/faults/flaky-503/index.m3u8"
    failures = int(by_id["S18"]["fault"]["failures"])
    require(failures >= 1, "S18: failures debe ser >= 1")
    head_response = plan(state, flaky, "HEAD", specs)
    require(head_response.status == 503 and state.get("S18:flaky") == 0, "S18: HEAD no debe consumir el contador")
    require(head_response.body is not None and b"503" in head_response.body, "S18: el plan 503 debe conservar el cuerpo para Content-Length")
    for index in range(failures):
        response = plan(state, flaky, "GET", specs)
        require(response.status == 503 and response.kind == "text", f"S18: la petición {index + 1} debía ser 503")
        headers = dict(response.headers)
        require(headers.get("Retry-After") == str(by_id["S18"]["fault"]["retry_after_seconds"]), "S18: falta Retry-After correcto")
        require(state.get("S18:flaky") == index + 1, "S18: el contador no avanza con GET")
    served = plan(state, flaky, "GET", specs)
    require(served.status == 200 and served.kind == "static" and served.file == "faults/flaky-503/index.m3u8", f"S18: la petición {failures + 1} debía servir la playlist")
    require(state.get("S18:flaky") == failures, "S18: un 200 no debe incrementar el contador")
    segment = plan(state, "/faults/flaky-503/seg-000.ts", "GET", specs)
    require(segment.kind == "static" and state.get("S18:flaky") == failures, "S18: los segmentos no deben consumir el contador")
    state.reset()
    require(state.get("S18:flaky") == 0, "S18: reset no limpia el contador")

    # S19 — first GET of seg-002 is truncated; the retry and other segments are normal.
    state.reset()
    drop_path = "/faults/drop-once/seg-002.ts"
    require(plan(state, "/faults/drop-once/index.m3u8", "GET", specs).kind == "static", "S19: la playlist debe servirse normal")
    for name in ("seg-000.ts", "seg-001.ts"):
        require(plan(state, f"/faults/drop-once/{name}", "GET", specs).kind == "static", f"S19: {name} debe servirse normal")
    head_drop = plan(state, drop_path, "HEAD", specs)
    require(head_drop.kind == "static" and state.get("S19:drop") == 0, "S19: HEAD no debe consumir la caída")
    first = plan(state, drop_path, "GET", specs)
    require(first.kind == "truncate" and first.status == 200 and first.file == "faults/drop-once/seg-002.ts", "S19: el primer GET de seg-002 debe truncarse")
    required_bytes = int(by_id["S19"]["fault"]["truncate_after_bytes"])
    require(first.truncate_after_bytes == required_bytes, f"S19: truncado {first.truncate_after_bytes} != {required_bytes}")
    size = (out_dir / "faults/drop-once/seg-002.ts").stat().st_size
    require(0 < required_bytes < size, f"S19: truncar a {required_bytes} bytes no parte un segmento de {size} bytes")
    require(state.get("S19:drop") == 1, "S19: el contador debe registrar la caída")
    retry = plan(state, drop_path, "GET", specs)
    require(retry.kind == "static" and retry.status == 200, "S19: el reintento debe recibir el segmento completo")
    require(plan(state, "/faults/drop-once/seg-003.ts", "GET", specs).kind == "static", "S19: seg-003 debe servirse normal")
    require(state.get("S19:drop") == 1, "S19: solo debe haber una caída")
    state.reset()

    # Path normalisation / traversal must never route to a valid artifact.
    rejected = plan(state, "/faults/not-found/../faults/malformed/index.m3u8", "GET", specs)
    require(rejected.status == 400, "el planner debe rechazar '..' en la ruta")
    require(plan(state, "/faults/not-found/%2e%2e/x", "GET", specs).status in (400, 404), "el planner debe rechazar rutas codificadas sospechosas")
    require(state.summary() == {}, "el estado debe quedar limpio tras el reset")

    # S20 — DNS .invalid is never routed through the loopback server.
    s20 = by_id["S20"]
    require(s20["url"].startswith("http://") and ".invalid/" in s20["url"], "S20: URL .invalid esperada")
    require("127.0.0.1" not in s20["url"] and not s20["artifacts"], "S20: no debe implicar loopback ni artefactos")
    require(spec_by_id["S20"].kind == "dns_nxdomain" and spec_by_id["S20"].host == "iptv.invalid", "S20: especificación DNS inesperada")


def validate_artifact_bytes(out_dir: Path, artifact_paths: Sequence[str], scenarios: Sequence[dict]) -> None:
    """Policy scans over artifact bytes: URLs, brand, absolute paths, timestamps."""
    for rel in artifact_paths:
        path = out_dir / rel
        data = path.read_bytes()
        suffix = path.suffix.lower()
        is_text = suffix in TEXT_SUFFIXES
        decoded = data.decode("latin-1")
        if is_text:
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError as error:
                fail(f"{rel}: artefacto de texto no es UTF-8 válido: {error}")
            validate_text_urls(text, context=f"texto {rel}")
            match = FORBIDDEN_TEXT_RE.search(text)
            if match is not None:
                fail(f"{rel}: posible credencial/secreto en texto ({match.group(0)!r})")
            lowered_text = text.lower()
            for marker in ENCODER_BANNER_MARKERS:
                require(
                    marker.decode("ascii") not in lowered_text,
                    f"{rel}: contiene el banner del encoder ({marker.decode('ascii')!r}) en un artefacto de texto",
                )
        else:
            # Binary media: zero http(s) URLs, in any container.  The H.264
            # SEI banner is removed with filter_units=remove_types=6 and x265
            # is silenced with info=0, so there is no allowlist and no
            # exception: any match is an error.
            url_match = HTTP_URL_BYTES_RE.search(data)
            if url_match is not None:
                start = max(0, url_match.start() - 24)
                end = min(len(data), url_match.end() + 56)
                snippet = data[start:end].decode("latin-1")
                fail(f"{rel}: contiene una URL http(s) en bytes de medios: {snippet!r}")
            lowered_bytes = data.lower()
            for marker in ENCODER_BANNER_MARKERS:
                require(
                    marker not in lowered_bytes,
                    f"{rel}: contiene el banner del encoder ({marker.decode('ascii')!r}); debe eliminarse con filter_units/info=0",
                )
        # No absolute filesystem paths, no generation timestamps, no brand text.
        for marker in (b"/Users/", b"/private/tmp/", b"/var/folders/", b"file:///"):
            require(marker not in data, f"{rel}: contiene marcador de ruta absoluta {marker!r}")
        require(str(REPO_ROOT).encode("utf-8") not in data, f"{rel}: contiene la ruta del worktree")
        require(str(SCRIPT_DIR).encode("utf-8") not in data, f"{rel}: contiene la ruta del generador")
        require(b"creation_time" not in data, f"{rel}: contiene creation_time (timestamp de generación)")
        require(FORBIDDEN_BRAND_RE.search(decoded) is None, f"{rel}: contiene la marca de referencia (TiviMate)")
        # Our own fixed identifiers are allowed; a generated "now" year-day
        # other than the fixed synthetic catalogue dates would be suspicious.
        if is_text and not rel.startswith("catchup/") and rel not in ("scenarios.json",):
            require("2026-01-15" not in text and "2026-01-16" not in text, f"{rel}: fecha sintética fuera del catálogo")

    # Every text artifact was checked above with the strict URL policy and with
    # the encoder-banner markers; every binary artifact was checked for zero
    # http(s) URLs and zero encoder banner bytes.  No exception applies.


def validate_output(out_dir: Path, doc: dict) -> dict:
    """Validate an existing output directory against the matrix and manifest."""
    scenarios = doc["scenarios"]
    artifacts_by_scenario = {scenario["id"]: set(scenario["artifacts"]) for scenario in scenarios}
    declared = set().union(*artifacts_by_scenario.values())
    require(out_dir.is_dir(), f"no existe el directorio de salida {out_dir}")
    require(not out_dir.is_symlink(), f"{out_dir} no debe ser un enlace simbólico")

    # --- Raw matrix copy ---------------------------------------------------
    scenarios_copy = out_dir / "scenarios.json"
    require(scenarios_copy.is_file(), "falta scenarios.json en la salida")
    require(
        scenarios_copy.read_bytes() == SCENARIOS_PATH.read_bytes(),
        "la copia scenarios.json de la salida no coincide con tools/fixtures/streams/scenarios.json",
    )

    # --- Manifest ----------------------------------------------------------
    manifest_path = out_dir / "manifest.json"
    require(manifest_path.is_file(), "falta manifest.json en la salida")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"manifest.json inválido: {error}")
    require(isinstance(manifest, dict), "manifest.json debe ser un objeto")
    require(manifest.get("schema") == SCHEMA_MANIFEST, f"manifest.schema inesperado {manifest.get('schema')!r}")
    require(manifest.get("area") == "streams", "manifest.area debe ser 'streams'")
    require(manifest.get("seed") == SEED, f"manifest.seed debe ser {SEED}")
    require(manifest.get("generator") == GENERATOR_REL, "manifest.generator inesperado")
    require(manifest.get("server") == SERVER_REL, "manifest.server inesperado")
    require(manifest.get("loopback") == LOOPBACK, "manifest.loopback inesperado")
    require(manifest.get("tool_versions") == tool_versions(), f"manifest.tool_versions {manifest.get('tool_versions')} != {tool_versions()}")
    counts = manifest.get("counts")
    expected_counts = counts_from_scenarios(scenarios)
    require(counts == expected_counts, f"manifest.counts {counts} != {expected_counts}")
    require(counts == EXPECTED_COUNTS, f"manifest.counts {counts} != {EXPECTED_COUNTS}")

    manifest_artifacts = manifest.get("artifacts")
    require(isinstance(manifest_artifacts, list) and manifest_artifacts, "manifest.artifacts debe ser una lista no vacía")
    expected_manifest_paths = sorted(declared | {"scenarios.json"})
    listed_paths: list[str] = []
    total_bytes = 0
    for entry in manifest_artifacts:
        require(isinstance(entry, dict), "cada artefacto del manifiesto debe ser un objeto")
        require(set(entry.keys()) == {"path", "bytes", "sha256"}, f"claves de artefacto inesperadas: {sorted(entry.keys())}")
        rel = entry["path"]
        require(isinstance(rel, str) and SAFE_ARTIFACT_RE.match(rel) is not None, f"ruta de manifiesto no permitida: {rel!r}")
        require(rel not in listed_paths, f"artefacto duplicado en el manifiesto: {rel}")
        listed_paths.append(rel)
        require(rel not in ("manifest.json",), "el manifiesto no debe incluirse a sí mismo")
        require(isinstance(entry["bytes"], int) and not isinstance(entry["bytes"], bool) and entry["bytes"] >= 0, f"{rel}: bytes inválidos")
        require(isinstance(entry["sha256"], str) and SHA256_RE.match(entry["sha256"]) is not None, f"{rel}: sha256 inválido")
        path = out_dir / rel
        require(path.is_file() and not path.is_symlink(), f"{rel}: artefacto del manifiesto ausente o enlazado")
        size = path.stat().st_size
        require(size == entry["bytes"], f"{rel}: tamaño real {size} != manifiesto {entry['bytes']}")
        require(sha256_file(path) == entry["sha256"], f"{rel}: sha256 real no coincide con el manifiesto")
        total_bytes += size
    require(listed_paths == sorted(listed_paths), "manifest.artifacts debe estar ordenado por path")
    require(set(listed_paths) == set(expected_manifest_paths), f"artefactos del manifiesto != declarados: faltan {sorted(set(expected_manifest_paths) - set(listed_paths))}; sobran {sorted(set(listed_paths) - set(expected_manifest_paths))}")
    require(manifest.get("totals") == {"artifacts": len(listed_paths), "bytes": total_bytes}, "manifest.totals incoherente")

    # --- Directory contents: no extras, no symlinks, no hidden junk --------
    actual_files: set[str] = set()
    for path in out_dir.rglob("*"):
        rel = path.relative_to(out_dir).as_posix()
        require(not path.is_symlink(), f"la salida contiene un enlace simbólico: {rel}")
        if path.is_dir():
            continue
        actual_files.add(rel)
    expected_files = set(listed_paths) | {"manifest.json"}
    require(actual_files == expected_files, f"archivos inesperados en la salida: faltan {sorted(expected_files - actual_files)}; sobran {sorted(actual_files - expected_files)}")
    for scenario in scenarios:
        for rel in scenario["artifacts"]:
            require((out_dir / rel).is_file(), f"{scenario['id']}: falta el artefacto declarado {rel}")

    # --- Byte-level policy scans ------------------------------------------
    validate_artifact_bytes(out_dir, sorted(expected_files - {"manifest.json"}), scenarios)

    # --- HLS structure + media probes + fault logic ------------------------
    playlists = validate_playlists(out_dir, scenarios)
    s17_info_ok = True
    try:
        parse_playlist(out_dir, "faults/malformed/index.m3u8")
        s17_info_ok = False
    except GenerateError:
        s17_info_ok = True
    require(s17_info_ok, "S17: la playlist malformada no debe parsear como HLS válida")
    validate_media(out_dir, scenarios)
    decode_calls = validate_decoding(out_dir, scenarios, playlists)
    validate_fault_logic(out_dir, scenarios)

    return {
        "scenarios": len(scenarios),
        "counts": counts,
        "artifacts": len(listed_paths),
        "bytes": total_bytes,
        "ffprobe_calls": _PROBE_CALLS,
        "decode_calls": decode_calls,
        "playlists": len(playlists),
    }


# ---------------------------------------------------------------------------
# Build / check flows
# ---------------------------------------------------------------------------


def load_scenarios_doc() -> dict:
    try:
        raw = SCENARIOS_PATH.read_bytes()
    except OSError as error:
        fail(f"no se pudo leer {SCENARIOS_PATH}: {error}")
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"scenarios.json no es JSON UTF-8 válido: {error}")
    validate_matrix(doc)
    return doc


def resolve_out(value: str | None) -> Path:
    if value is None:
        return DEFAULT_OUT
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    return candidate


def _protected_paths() -> set[Path]:
    protected = {Path("/"), Path.home().resolve(), REPO_ROOT.resolve(), DEFAULT_OUT.parent.resolve()}
    protected.update(SCRIPT_DIR.parents)
    protected.add(SCRIPT_DIR.resolve())
    return protected


def replace_output(stage: Path, target: Path) -> None:
    """Safely replace ``target`` with the fully built ``stage`` directory."""
    target = target.resolve()
    require(target not in _protected_paths(), f"ruta de salida protegida: {target}")
    require(not target.is_symlink(), f"la salida no puede ser un enlace simbólico: {target}")
    if target.exists():
        require(target.is_dir(), f"la salida existe y no es un directorio: {target}")
        entries = list(target.iterdir())
        if entries:
            manifest_path = target / "manifest.json"
            require(manifest_path.is_file(), f"{target} existe y no parece una salida generada (falta manifest.json); no se sobrescribe")
            try:
                previous = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
                fail(f"{target}: manifest.json ilegible ({error}); no se sobrescribe")
            require(
                isinstance(previous, dict) and previous.get("area") == "streams" and previous.get("schema") == SCHEMA_MANIFEST,
                f"{target} no parece una salida de streams generada por este script; no se sobrescribe",
            )
        backup = target.parent / (target.name + ".old")
        if backup.exists():
            shutil.rmtree(backup)
        os.replace(target, backup)
        try:
            os.replace(stage, target)
        except OSError:
            os.replace(backup, target)
            raise
        shutil.rmtree(backup, ignore_errors=True)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(stage, target)


def run_generate(out_dir: Path, doc: dict) -> dict:
    out_dir = out_dir.resolve()
    require(out_dir not in _protected_paths(), f"ruta de salida protegida: {out_dir}")
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".streams-stage-", dir=str(out_dir.parent)))
    try:
        build_dataset(stage, doc)
        manifest = write_manifest(stage, doc)
        info = validate_output(stage, doc)
        replace_output(stage, out_dir)
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
    return {
        **info,
        "manifest_sha256": hashlib.sha256(manifest_bytes(manifest)).hexdigest(),
        "out": str(out_dir),
        "tool_versions": manifest["tool_versions"],
        "mode": "generate",
    }


def compare_directories(existing: Path, regenerated: Path) -> dict:
    """Compare every file in two generated directories byte by byte."""
    def inventory(root: Path) -> dict[str, Path]:
        return {
            path.relative_to(root).as_posix(): path
            for path in root.rglob("*")
            if path.is_file() and not path.is_symlink()
        }

    left = inventory(existing)
    right = inventory(regenerated)
    require(set(left) == set(right), f"inventarios distintos: faltan {sorted(set(right) - set(left))}; sobran {sorted(set(left) - set(right))}")
    existing_manifest = (existing / "manifest.json").read_bytes()
    regenerated_manifest = (regenerated / "manifest.json").read_bytes()
    require(
        existing_manifest == regenerated_manifest,
        "manifest.json no es determinista: la regeneración produce bytes distintos",
    )
    digest = hashlib.sha256(existing_manifest).hexdigest()
    mismatches: list[str] = []
    for rel in sorted(left):
        left_bytes = left[rel].read_bytes()
        right_bytes = right[rel].read_bytes()
        if left_bytes != right_bytes:
            mismatches.append(
                f"{rel} (existente sha256={hashlib.sha256(left_bytes).hexdigest()[:16]}…, "
                f"regenerado sha256={hashlib.sha256(right_bytes).hexdigest()[:16]}…)"
            )
    require(not mismatches, "la regeneración no es determinista; difieren: " + "; ".join(mismatches[:8]))
    return {
        "files": len(left),
        "manifest_sha256": digest,
        "total_bytes": sum(path.stat().st_size for path in left.values()),
    }


def run_check(out_dir: Path, doc: dict) -> dict:
    out_dir = out_dir.resolve()
    require(out_dir.is_dir(), f"no existe la salida {out_dir}; ejecuta primero generate.py")
    existing_info = validate_output(out_dir, doc)
    with tempfile.TemporaryDirectory(prefix="tivirust-streams-check-") as tmp:
        regenerated = Path(tmp) / "streams"
        build_dataset(regenerated, doc)
        write_manifest(regenerated, doc)
        comparison = compare_directories(out_dir, regenerated)
    return {
        **existing_info,
        "mode": "check",
        "out": str(out_dir),
        "files": comparison["files"],
        "manifest_sha256": comparison["manifest_sha256"],
        "total_bytes_with_manifest": comparison["total_bytes"],
        "regenerated_in": "temporary directory (removed; --out untouched)",
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="generate.py",
        description=(
            "Genera y autovalida los 26 escenarios de streams sintéticos de AG-009 "
            "(20 jugables: S01-S14 + S21-S26; 4 de error + 2 de recuperación: S15-S20). "
            "(ffmpeg/ffprobe + Python estándar; sin red ni reloj)."
        ),
        epilog=(
            "Ejemplos:\n"
            "  python3 tools/fixtures/streams/generate.py\n"
            "  python3 tools/fixtures/streams/generate.py --check\n"
            "  python3 tools/fixtures/streams/generate.py --out /tmp/streams-ag009 --check\n"
            "El servidor de fallos se arranca aparte: python3 tools/fixtures/streams/serve.py\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--out",
        default=None,
        metavar="DIR",
        help="directorio de salida (por defecto tools/fixtures/out/streams, resuelto desde este script)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="valida la salida existente y demuestra determinismo regenerando en un directorio temporal",
    )
    return parser


def format_summary(info: dict) -> str:
    counts = info["counts"]
    lines = [
        f"Escenarios: {counts['scenarios']} (playable={counts['playable']}, error={counts['error']}, recovery={counts['recovery']})",
        f"Artefactos: {info['artifacts']} · {info['bytes']} bytes · playlists HLS: {info['playlists']} · llamadas ffprobe: {info['ffprobe_calls']} · decodificaciones ffmpeg: {info['decode_calls']}",
    ]
    if "manifest_sha256" in info:
        lines.append(f"Manifest sha256: {info['manifest_sha256']}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(sys.argv[1:] if argv is None else argv)
    out_dir = resolve_out(args.out)
    try:
        require(fixture_server is not None, f"no se pudo importar serve.py desde {SCRIPT_DIR}: {_SERVE_IMPORT_ERROR}")
        require(tool_path("ffmpeg") and tool_path("ffprobe"), "faltan ffmpeg/ffprobe")
        doc = load_scenarios_doc()
        if args.check:
            info = run_check(out_dir, doc)
            print(f"OK --check: {out_dir}")
            print(
                f"Verificado: {info['scenarios']} escenarios · {info['artifacts']} artefactos · "
                f"{info['bytes']} bytes · política de URLs/dominios · ffprobe de medios · "
                f"decodificación ffmpeg ({info['decode_calls']}) · lógica de fallos"
            )
            print(
                f"Determinismo: regeneración en directorio temporal idéntica byte a byte "
                f"({info['files']} archivos, manifest sha256={info['manifest_sha256']})"
            )
            print(f"Salida existente intacta: {out_dir}")
            return 0
        info = run_generate(out_dir, doc)
        print(f"OK generate: {out_dir}")
        print(format_summary(info))
        print(
            f"Versiones: ffmpeg {info['tool_versions']['ffmpeg']} · ffprobe {info['tool_versions']['ffprobe']} · semilla {SEED}"
        )
        print(
            f"Validado: {info['scenarios']} escenarios, IDs únicos, URLs loopback/.invalid, cero URLs externas en medios, "
            "ffprobe y decodificación ffmpeg de todos los medios, subtítulos, faststart, catálogo catch-up "
            "y planificador de fallos (sin arrancar el servidor)."
        )
        return 0
    except GenerateError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
