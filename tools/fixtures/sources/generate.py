#!/usr/bin/env python3
"""Deterministic validator and materializer for AG-009 `sources` fixtures.

The versioned fixtures under ``fixtures/m3u`` and ``fixtures/xtream`` are the
single source of truth. This script:

* validates them (JSON shape, cross-file references, synthetic domain and
  credential policy, the current M3U grammar, and expected values);
* materializes derived artifacts (``expected_m3u.json``, ``xtream_summary.json``
  and ``manifest.json``) into ``tools/fixtures/out/sources`` by default;
* supports ``--check`` to regenerate into a temporary directory, compare
  SHA-256 hashes and never rewrite the output directory;
* supports ``--parser-check`` to additionally run the real Rust
  ``tivirust-m3u`` parser through ``verify_with_parser.py``. That optional step
  needs a Rust toolchain; the standard check never does.

Only the Python 3.10+ standard library is used. Nothing here touches the
network. All content is synthetic: hosts use ``.invalid``/``.test`` and every
credential-like marker is an explicitly non-secret invented string.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

GENERATOR_VERSION = 1
SCHEMA_VERSION = 1
SOURCES_DIR = Path(__file__).resolve().parent
REPO_ROOT = SOURCES_DIR.parents[2]
FIXTURES_DIR = SOURCES_DIR / "fixtures"
M3U_DIR = FIXTURES_DIR / "m3u"
XTREAM_DIR = FIXTURES_DIR / "xtream"
DEFAULT_OUT = REPO_ROOT / "tools" / "fixtures" / "out" / "sources"

ARTIFACTS = ("expected_m3u.json", "xtream_summary.json", "manifest.json")
M3U_MAX_BYTES = 4096
XTREAM_MAX_BYTES = 32768

ALLOWED_HOST_SUFFIXES = (".invalid", ".test")

SYNTHETIC_USER = "synthetic_user_ag009"
SYNTHETIC_PASSWORD = "synthetic-pass-not-a-secret"
SYNTHETIC_CREDENTIAL_ALLOWLIST = frozenset(
    {
        SYNTHETIC_USER,
        SYNTHETIC_PASSWORD,
        "synthetic-token-ag009",
        "synthetic-session-ag009",
    }
)
SYNTHETIC_SID_PREFIX = "synthetic-sid-"
SYNTHETIC_VALUE_RE = re.compile(r"^synthetic-[A-Za-z0-9._-]+$")
SYNTHETIC_USER_PREFIX = "synthetic_"
SYNTHETIC_USER_RE = re.compile(r"^synthetic_[A-Za-z0-9._-]+$")

M3U_ERROR_KINDS = (
    "MissingHeader",
    "ExtInfWithoutUrl",
    "UrlWithoutExtInf",
    "MalformedExtInf",
    "EmptyName",
    "EmptyPlaylist",
    "InvalidChannel",
)

URL_RE = re.compile(r"https?://[^\s\"'<>]+")
IPV4_RE = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
CRED_QUERY_RE = re.compile(
    r"[?&](user|username|pass|password|token|session|key|api_key|secret)=([^&\s\"'#]+)"
)
CRED_JSON_RE = re.compile(
    r'"(password|pass|token|secret|api_key|session|username|user|custom_sid)"\s*:\s*"([^"]*)"'
)
SECRET_PATTERNS = (
    ("private key block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9._-]{8,}")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("OpenAI-style key", re.compile(r"\bsk-[A-Za-z0-9]{16,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CLOCK_RE = re.compile(r"^(\d{2,}):([0-5]\d):([0-5]\d)$")
SNAPSHOT_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
CONTAINER_EXT_RE = re.compile(r"^[a-z0-9]{2,5}$")
DURATION_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")


class FixtureError(Exception):
    """Raised when fixtures or generated artifacts fail validation."""


class M3uReferenceError(Exception):
    """Failure raised by the Python reference model of the M3U parser."""

    def __init__(self, kind: str, line: int) -> None:
        super().__init__(f"line {line}: {kind}")
        self.kind = kind
        self.line = line


class Audit:
    """Collects validation problems so one run reports as many as possible."""

    def __init__(self) -> None:
        self.errors: list[str] = []

    def fail(self, message: str) -> None:
        self.errors.append(message)

    def req(self, condition: bool, message: str) -> bool:
        if not condition:
            self.fail(message)
        return bool(condition)

    def raise_if_errors(self) -> None:
        if self.errors:
            raise FixtureError("\n".join(self.errors))


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: Any) -> bytes:
    """Serialize deterministic, readable JSON with a final newline."""
    text = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return text.encode("utf-8")


def read_json(path: Path, label: str) -> Any:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise FixtureError(f"{label}: no se puede leer: {exc}") from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise FixtureError(f"{label}: no es UTF-8 válido: {exc}") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise FixtureError(f"{label}: JSON inválido: {exc}") from exc


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_num(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and value.strip() != ""


def is_digits(value: Any) -> bool:
    return isinstance(value, str) and value.isdigit()


def is_date_str(value: Any) -> bool:
    if not isinstance(value, str) or DATE_RE.match(value) is None:
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def parse_clock_seconds(value: Any) -> int | None:
    if not isinstance(value, str):
        return None
    match = CLOCK_RE.match(value)
    if match is None:
        return None
    hours, minutes, seconds = (int(part) for part in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def parse_utc_datetime(value: Any, fmt: str) -> int | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return int(parsed.timestamp())


def fmt_utc(epoch: int, fmt: str) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime(fmt)


def is_synthetic_credential(value: str) -> bool:
    if value in SYNTHETIC_CREDENTIAL_ALLOWLIST:
        return True
    if value.startswith(SYNTHETIC_SID_PREFIX) and SYNTHETIC_VALUE_RE.match(value):
        return True
    if value.startswith(SYNTHETIC_USER_PREFIX) and SYNTHETIC_USER_RE.match(value):
        return True
    return bool(SYNTHETIC_VALUE_RE.match(value))


# ---------------------------------------------------------------------------
# Reference model of the current tivirust-m3u parser
# ---------------------------------------------------------------------------
#
# This mirrors the documented grammar implemented in
# crates/tivirust-m3u/src/{lib,extinf,error}.rs so fixtures can be checked
# without a Rust toolchain. The real parser is authoritative and is optionally
# exercised by verify_with_parser.py (generate.py --parser-check).


def _is_ws(character: str) -> bool:
    """Approximation of Rust's char::is_whitespace for fixture inputs."""
    code = ord(character)
    return (
        character in "\t\n\x0b\x0c\r \x85\xa0"
        or code == 0x1680
        or 0x2000 <= code <= 0x200A
        or code in (0x2028, 0x2029, 0x202F, 0x205F, 0x3000)
    )


def _trim(value: str) -> str:
    start = 0
    end = len(value)
    while start < end and _is_ws(value[start]):
        start += 1
    while end > start and _is_ws(value[end - 1]):
        end -= 1
    return value[start:end]


def _trim_start(value: str) -> str:
    start = 0
    while start < len(value) and _is_ws(value[start]):
        start += 1
    return value[start:]


def _rust_lines(text: str) -> list[str]:
    """Split like Rust's str::lines(): only LF and CRLF end a line."""
    lines = text.split("\n")
    return [line[:-1] if line.endswith("\r") else line for line in lines]


def _is_header(line: str) -> bool:
    if not line.startswith("#EXTM3U"):
        return False
    rest = line[len("#EXTM3U") :]
    return rest == "" or _is_ws(rest[0])


def _is_bare_extinf(line: str) -> bool:
    if not line.startswith("#EXTINF"):
        return False
    rest = line[len("#EXTINF") :]
    return rest == "" or _is_ws(rest[0]) or rest[0] == ","


def _split_title(payload: str) -> tuple[str, str] | None:
    in_quotes = False
    for index, character in enumerate(payload):
        if character == '"':
            in_quotes = not in_quotes
        elif character == "," and not in_quotes:
            return payload[:index], payload[index + 1 :]
    return None


def _is_duration(token: str) -> bool:
    if not token or DURATION_RE.match(token) is None:
        return False
    try:
        value = float(token)
    except ValueError:
        return False
    return math.isfinite(value)


def _is_attr_key(key: str) -> bool:
    if not key:
        return False
    for character in key:
        if not (
            character.isascii()
            and (character.isalnum() or character in "-_.")
        ):
            return False
    return True


def _parse_attributes(raw: str) -> dict[str, str | None]:
    attributes: dict[str, str | None] = {
        "tvg-id": None,
        "tvg-name": None,
        "tvg-logo": None,
        "group-title": None,
    }
    remaining = raw
    while True:
        remaining = _trim_start(remaining)
        if remaining == "":
            return attributes
        if "=" not in remaining:
            raise M3uReferenceError("MalformedExtInf", 0)
        key, after_key = remaining.split("=", 1)
        if not _is_attr_key(key):
            raise M3uReferenceError("MalformedExtInf", 0)
        if not after_key.startswith('"'):
            raise M3uReferenceError("MalformedExtInf", 0)
        quoted = after_key[1:]
        closing = quoted.find('"')
        if closing == -1:
            raise M3uReferenceError("MalformedExtInf", 0)
        value = quoted[:closing]
        after_value = quoted[closing + 1 :]
        if after_value != "" and not _is_ws(after_value[0]):
            raise M3uReferenceError("MalformedExtInf", 0)
        trimmed = _trim(value)
        normalized: str | None = trimmed if trimmed != "" else None
        if key in attributes:
            attributes[key] = normalized
        remaining = after_value


def _parse_extinf(payload: str) -> dict[str, str | None]:
    split = _split_title(payload)
    if split is None:
        raise M3uReferenceError("MalformedExtInf", 0)
    spec, title = split
    spec = _trim_start(spec)
    duration_end = len(spec)
    for index, character in enumerate(spec):
        if _is_ws(character):
            duration_end = index
            break
    duration = spec[:duration_end]
    if not _is_duration(duration):
        raise M3uReferenceError("MalformedExtInf", 0)
    attributes = _parse_attributes(spec[duration_end:])

    title = _trim(title)
    if title == "":
        name = attributes["tvg-name"] or ""
    else:
        name = title
    if name == "":
        raise M3uReferenceError("EmptyName", 0)
    return {
        "name": name,
        "epg_id": attributes["tvg-id"],
        "logo_url": attributes["tvg-logo"],
        "group_title": attributes["group-title"],
    }


def m3u_reference_parse(text: str) -> list[dict[str, str | None]]:
    """Parse M3U text following the current parser's documented grammar."""
    if text.startswith("\ufeff"):
        text = text[1:]

    channels: list[dict[str, str | None]] = []
    header_line: int | None = None
    pending: dict[str, Any] | None = None
    next_extgrp: str | None = None

    for index, raw_line in enumerate(_rust_lines(text)):
        line_number = index + 1
        line = _trim(raw_line)
        if line == "":
            continue

        if header_line is None:
            if _is_header(line):
                header_line = line_number
                continue
            raise M3uReferenceError("MissingHeader", line_number)

        if line.startswith("#EXTINF:"):
            if pending is not None:
                raise M3uReferenceError("ExtInfWithoutUrl", pending["line"])
            payload = line[len("#EXTINF:") :]
            try:
                ext = _parse_extinf(payload)
            except M3uReferenceError as exc:
                raise M3uReferenceError(exc.kind, line_number) from exc
            pending = {"line": line_number, "ext": ext, "extgrp": next_extgrp}
            next_extgrp = None
            continue

        if _is_bare_extinf(line):
            raise M3uReferenceError("MalformedExtInf", line_number)

        if line.startswith("#EXTGRP:"):
            group = _trim(line[len("#EXTGRP:") :])
            normalized = group if group != "" else None
            if pending is not None:
                pending["extgrp"] = normalized
            else:
                next_extgrp = normalized
            continue

        if line.startswith("#"):
            continue

        if pending is None:
            raise M3uReferenceError("UrlWithoutExtInf", line_number)
        entry = pending
        pending = None
        ext = entry["ext"]
        group_title = ext["group_title"]
        group = group_title if group_title is not None else entry["extgrp"]
        channels.append(
            {
                "name": ext["name"],
                "stream_url": line,
                "epg_id": ext["epg_id"],
                "group": group,
                "logo_url": ext["logo_url"],
            }
        )

    if header_line is None:
        raise M3uReferenceError("MissingHeader", 1)
    if pending is not None:
        raise M3uReferenceError("ExtInfWithoutUrl", pending["line"])
    if not channels:
        raise M3uReferenceError("EmptyPlaylist", header_line)
    return channels


# ---------------------------------------------------------------------------
# Synthetic domain and credential policy
# ---------------------------------------------------------------------------


def is_allowed_url(value: Any) -> bool:
    if not isinstance(value, str) or value == "":
        return False
    try:
        parts = urlsplit(value)
    except ValueError:
        return False
    if parts.scheme not in ("http", "https"):
        return False
    if parts.username is not None or parts.password is not None:
        return False
    host = parts.hostname
    if not host:
        return False
    host = host.lower()
    if IPV4_RE.fullmatch(host) or ":" in host:
        return False
    return any(host.endswith(suffix) for suffix in ALLOWED_HOST_SUFFIXES)


def is_allowed_host(value: Any) -> bool:
    if not isinstance(value, str) or value == "":
        return False
    host = value.lower()
    if any(character.isspace() or character in "/:@" for character in host):
        return False
    if IPV4_RE.fullmatch(host) or ":" in host:
        return False
    return any(host.endswith(suffix) for suffix in ALLOWED_HOST_SUFFIXES)


def check_text_policy(text: str, where: str, audit: Audit) -> None:
    """Reject non-synthetic hosts, IP literals, real-looking secrets and
    credential-like values that are not explicit synthetic markers."""
    for url in URL_RE.findall(text):
        if not is_allowed_url(url):
            audit.fail(f"{where}: URL fuera de la política .invalid/.test: {url!r}")

    for literal in IPV4_RE.findall(text):
        audit.fail(f"{where}: literal IPv4 no permitido: {literal!r}")

    for label, pattern in SECRET_PATTERNS:
        for match in pattern.finditer(text):
            audit.fail(f"{where}: patrón de secreto real ({label}): {match.group(0)[:24]!r}")

    for match in CRED_QUERY_RE.finditer(text):
        key, value = match.group(1), match.group(2)
        if not is_synthetic_credential(value):
            audit.fail(
                f"{where}: parámetro de credencial {key!r} con valor no sintético: {value!r}"
            )

    for match in CRED_JSON_RE.finditer(text):
        key, value = match.group(1), match.group(2)
        if key == "custom_sid":
            if not value.startswith(SYNTHETIC_SID_PREFIX) or not SYNTHETIC_VALUE_RE.match(value):
                audit.fail(f"{where}: custom_sid no sintético: {value!r}")
        elif not is_synthetic_credential(value):
            audit.fail(
                f"{where}: campo de credencial {key!r} con valor no sintético: {value!r}"
            )


def safe_fixture_path(base: Path, relative: Any, label: str) -> Path | None:
    if not isinstance(relative, str) or relative == "":
        return None
    if relative.startswith("/") or "\\" in relative or ".." in Path(relative).parts:
        return None
    candidate = (base / relative).resolve()
    try:
        candidate.relative_to(base.resolve())
    except ValueError:
        return None
    if not candidate.is_file():
        return None
    return candidate


# ---------------------------------------------------------------------------
# M3U fixtures
# ---------------------------------------------------------------------------


def validate_m3u() -> dict[str, Any]:
    audit = Audit()
    expected_path = M3U_DIR / "expected.json"
    expected = read_json(expected_path, "fixtures/m3u/expected.json")
    if not isinstance(expected, dict):
        raise FixtureError("fixtures/m3u/expected.json: se esperaba un objeto")
    if expected.get("schema") != SCHEMA_VERSION:
        raise FixtureError(
            f"fixtures/m3u/expected.json: schema esperado {SCHEMA_VERSION}, "
            f"recibido {expected.get('schema')!r}"
        )
    valid_entries = expected.get("valid")
    invalid_entries = expected.get("invalid")
    if not isinstance(valid_entries, list) or not isinstance(invalid_entries, list):
        raise FixtureError("fixtures/m3u/expected.json: 'valid' e 'invalid' deben ser listas")
    if not valid_entries or not invalid_entries:
        raise FixtureError("fixtures/m3u/expected.json: se esperaban fixtures válidos e inválidos")

    expected_files: set[str] = set()
    results_valid: list[dict[str, Any]] = []
    results_invalid: list[dict[str, Any]] = []

    for entry in valid_entries:
        if not isinstance(entry, dict):
            audit.fail("fixtures/m3u/expected.json: entrada 'valid' no es un objeto")
            continue
        rel = entry.get("file")
        description = entry.get("description")
        expected_channels = entry.get("channels")
        if not isinstance(rel, str) or rel in expected_files or not rel.startswith("valid/"):
            audit.fail(f"fixtures/m3u/expected.json: fichero válido inválido o duplicado: {rel!r}")
            continue
        expected_files.add(rel)
        path = safe_fixture_path(M3U_DIR, rel, "m3u")
        where = f"fixtures/m3u/{rel}"
        if path is None:
            audit.fail(f"{where}: no existe o queda fuera de fixtures/m3u")
            continue
        if not isinstance(description, str) or description.strip() == "":
            audit.fail(f"{where}: falta una descripción no vacía")
        if not isinstance(expected_channels, list) or not expected_channels:
            audit.fail(f"{where}: 'channels' debe ser una lista no vacía")
            expected_channels = []

        data = path.read_bytes()
        audit.req(
            0 < len(data) <= M3U_MAX_BYTES,
            f"{where}: tamaño {len(data)} bytes fuera del rango 1..{M3U_MAX_BYTES}",
        )
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            audit.fail(f"{where}: no es UTF-8 válido: {exc}")
            continue
        check_text_policy(text, where, audit)

        actual: list[dict[str, str | None]] | None
        try:
            actual = m3u_reference_parse(text)
        except M3uReferenceError as exc:
            audit.fail(
                f"{where}: el modelo del parser esperaba éxito, obtuvo "
                f"{exc.kind} en la línea {exc.line}"
            )
            actual = None

        if actual is not None and actual != expected_channels:
            audit.fail(
                f"{where}: canales esperados != resultado del modelo del parser\n"
                f"  esperado: {json.dumps(expected_channels, ensure_ascii=False)}\n"
                f"  obtenido: {json.dumps(actual, ensure_ascii=False)}"
            )

        channels_for_policy = actual if actual is not None else expected_channels
        channel_keys = {"name", "stream_url", "epg_id", "group", "logo_url"}
        for position, channel in enumerate(channels_for_policy):
            cwhere = f"{where}: canal {position + 1}"
            if not isinstance(channel, dict) or set(channel) != channel_keys:
                audit.fail(f"{cwhere}: forma de canal inesperada: {channel!r}")
                continue
            if not is_nonempty_str(channel.get("name")):
                audit.fail(f"{cwhere}: name debe ser texto no vacío")
            if not is_allowed_url(channel.get("stream_url")):
                audit.fail(
                    f"{cwhere}: stream_url debe ser URL http(s) .invalid/.test: "
                    f"{channel.get('stream_url')!r}"
                )
            for optional_key in ("epg_id", "group", "logo_url"):
                value = channel.get(optional_key)
                if value is None:
                    continue
                if not is_nonempty_str(value) or not isinstance(value, str) or value != value.strip():
                    audit.fail(f"{cwhere}: {optional_key} debe ser texto no vacío y recortado: {value!r}")
            if channel.get("logo_url") is not None and not is_allowed_url(channel.get("logo_url")):
                audit.fail(f"{cwhere}: logo_url fuera de la política .invalid/.test: {channel.get('logo_url')!r}")

        results_valid.append(
            {
                "file": rel,
                "bytes": len(data),
                "sha256": sha256_hex(data),
                "description": description if isinstance(description, str) else "",
                "channels": actual if actual is not None else expected_channels,
            }
        )

    for entry in invalid_entries:
        if not isinstance(entry, dict):
            audit.fail("fixtures/m3u/expected.json: entrada 'invalid' no es un objeto")
            continue
        rel = entry.get("file")
        description = entry.get("description")
        expected_error = entry.get("error")
        if not isinstance(rel, str) or rel in expected_files or not rel.startswith("invalid/"):
            audit.fail(f"fixtures/m3u/expected.json: fichero inválido inválido o duplicado: {rel!r}")
            continue
        expected_files.add(rel)
        path = safe_fixture_path(M3U_DIR, rel, "m3u")
        where = f"fixtures/m3u/{rel}"
        if path is None:
            audit.fail(f"{where}: no existe o queda fuera de fixtures/m3u")
            continue
        if not isinstance(description, str) or description.strip() == "":
            audit.fail(f"{where}: falta una descripción no vacía")
        if not isinstance(expected_error, dict) or set(expected_error) != {"kind", "line"}:
            audit.fail(f"{where}: 'error' debe tener exactamente kind y line")
            continue
        kind = expected_error.get("kind")
        line = expected_error.get("line")
        if kind not in M3U_ERROR_KINDS:
            audit.fail(f"{where}: kind desconocido: {kind!r}")
        if not is_int(line) or line < 1:
            audit.fail(f"{where}: line debe ser un entero >= 1: {line!r}")

        data = path.read_bytes()
        audit.req(
            0 <= len(data) <= M3U_MAX_BYTES,
            f"{where}: tamaño {len(data)} bytes fuera del rango 0..{M3U_MAX_BYTES}",
        )
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            audit.fail(f"{where}: no es UTF-8 válido: {exc}")
            continue
        check_text_policy(text, where, audit)

        actual_error: M3uReferenceError | None = None
        try:
            parsed = m3u_reference_parse(text)
        except M3uReferenceError as exc:
            actual_error = exc
        else:
            audit.fail(
                f"{where}: se esperaba error {kind} en línea {line}, "
                f"pero el modelo del parser aceptó {len(parsed)} canal(es)"
            )
        if actual_error is not None and (actual_error.kind != kind or actual_error.line != line):
            audit.fail(
                f"{where}: error esperado {kind} en línea {line}, "
                f"obtenido {actual_error.kind} en línea {actual_error.line}"
            )
        results_invalid.append(
            {
                "file": rel,
                "bytes": len(data),
                "sha256": sha256_hex(data),
                "description": description if isinstance(description, str) else "",
                "error": {
                    "kind": actual_error.kind if actual_error is not None else kind,
                    "line": actual_error.line if actual_error is not None else line,
                },
            }
        )

    # Inventory: every M3U/M3U8 under fixtures/m3u must be declared, and no
    # unexpected file may live under fixtures/m3u.
    disk_files = {
        path.relative_to(M3U_DIR).as_posix()
        for path in M3U_DIR.rglob("*")
        if path.is_file()
    }
    declared = expected_files | {"expected.json", ".gitattributes"}
    for rel in sorted(declared - disk_files):
        audit.fail(f"fixtures/m3u/{rel}: declarado en expected.json pero ausente")
    for rel in sorted(disk_files - declared):
        if Path(rel).suffix.lower() in (".m3u", ".m3u8"):
            audit.fail(f"fixtures/m3u/{rel}: fixture M3U no declarado en expected.json")
        else:
            audit.fail(f"fixtures/m3u/{rel}: fichero inesperado en fixtures/m3u")

    audit.raise_if_errors()

    invalid_by_kind = dict(sorted(Counter(item["error"]["kind"] for item in results_invalid).items()))
    model = {
        "schema": SCHEMA_VERSION,
        "source": "fixtures/m3u/expected.json",
        "contract": (
            "Current tivirust-m3u parser grammar (issue #13 Xtream adapter not included). "
            "Channel order is preserved."
        ),
        "fixture_counts": {
            "valid": len(results_valid),
            "invalid": len(results_invalid),
            "channels": sum(len(item["channels"]) for item in results_valid),
            "invalid_by_kind": invalid_by_kind,
        },
        "valid": results_valid,
        "invalid": results_invalid,
    }
    return model


# ---------------------------------------------------------------------------
# Xtream fixtures: small structural helpers
# ---------------------------------------------------------------------------


def _keys(
    audit: Audit,
    where: str,
    obj: Any,
    required: tuple[str, ...],
    optional: tuple[str, ...] = (),
) -> bool:
    if not isinstance(obj, dict):
        audit.fail(f"{where}: se esperaba un objeto JSON")
        return False
    allowed = set(required) | set(optional)
    missing = [key for key in required if key not in obj]
    extra = sorted(key for key in obj if key not in allowed)
    if missing:
        audit.fail(f"{where}: faltan campos: {', '.join(missing)}")
    if extra:
        audit.fail(f"{where}: campos no previstos en el contrato: {', '.join(extra)}")
    return not missing and not extra


def _url_field(
    audit: Audit,
    where: str,
    field: str,
    value: Any,
    allow_none: bool = False,
    allow_empty: bool = False,
) -> bool:
    if value is None and allow_none:
        return True
    if value == "" and allow_empty:
        return True
    ok = is_allowed_url(value)
    if not ok:
        audit.fail(
            f"{where}: {field} debe ser una URL http(s) con host .invalid/.test: {value!r}"
        )
    return ok


def _check_rating(
    audit: Audit,
    where: str,
    value: Any,
    allow_none: bool,
    maximum: float,
    field: str,
) -> None:
    if value is None and allow_none:
        return
    if not isinstance(value, str):
        audit.fail(f"{where}: {field} debe ser un string numérico o null: {value!r}")
        return
    try:
        number = float(value)
    except ValueError:
        audit.fail(f"{where}: {field} no es numérico: {value!r}")
        return
    if not math.isfinite(number) or not 0.0 <= number <= maximum:
        audit.fail(f"{where}: {field} fuera del rango 0..{maximum:g}: {value!r}")


def _check_rating_5based(
    audit: Audit, where: str, value: Any, allow_none: bool
) -> None:
    if value is None and allow_none:
        return
    if not is_num(value) or not 0.0 <= float(value) <= 5.0:
        audit.fail(f"{where}: rating_5based debe ser un número en 0..5 o null: {value!r}")


def _check_url_list(
    audit: Audit, where: str, field: str, value: Any, allow_empty: bool
) -> None:
    if not isinstance(value, list) or (not value and not allow_empty):
        audit.fail(f"{where}: {field} debe ser una lista de URLs" + (" (puede estar vacía)" if allow_empty else ""))
        return
    for index, url in enumerate(value):
        if not is_allowed_url(url):
            audit.fail(f"{where}: {field}[{index}] fuera de la política .invalid/.test: {url!r}")


def _check_id_list(
    audit: Audit,
    where: str,
    field: str,
    actual: list[Any],
    expected: Any,
) -> None:
    audit.req(
        actual == expected,
        f"{where}: {field} esperado {expected!r}, obtenido {actual!r}",
    )
    audit.req(
        len(set(actual)) == len(actual),
        f"{where}: {field} contiene identificadores duplicados: {actual!r}",
    )


def _ordered_unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            ordered.append(value)
    return ordered


# ---------------------------------------------------------------------------
# Xtream fixtures: per-file validators
# ---------------------------------------------------------------------------


def _validate_categories(
    audit: Audit, where: str, obj: Any, spec: dict[str, Any], label: str
) -> dict[str, Any] | None:
    if not isinstance(obj, list):
        audit.fail(f"{where}: se esperaba una lista de categorías")
        return None
    audit.req(
        len(obj) == spec["count"],
        f"{where}: se esperaban {spec['count']} categorías, hay {len(obj)}",
    )
    categories: list[dict[str, str]] = []
    for index, item in enumerate(obj):
        item_where = f"{where}[{index}]"
        if not _keys(
            audit, item_where, item, ("category_id", "category_name", "parent_id")
        ):
            continue
        category_id = item["category_id"]
        category_name = item["category_name"]
        parent_id = item["parent_id"]
        ok = True
        ok &= audit.req(
            is_digits(category_id), f"{item_where}: category_id debe ser string de dígitos: {category_id!r}"
        )
        ok &= audit.req(
            isinstance(category_name, str) and category_name.strip() != "",
            f"{item_where}: category_name debe ser texto no vacío",
        )
        ok &= audit.req(
            is_int(parent_id) and parent_id == 0,
            f"{item_where}: parent_id debe ser 0 (catálogo plano sintético): {parent_id!r}",
        )
        if ok:
            categories.append({"category_id": category_id, "category_name": category_name})
    if len(categories) == len(obj):
        ids = [category["category_id"] for category in categories]
        _check_id_list(audit, where, "category_ids", ids, spec["category_ids"])
    return {"categories": categories}


def _validate_live_streams(
    audit: Audit, where: str, obj: Any, spec: dict[str, Any]
) -> dict[str, Any] | None:
    if not isinstance(obj, list):
        audit.fail(f"{where}: se esperaba una lista de streams en directo")
        return None
    audit.req(
        len(obj) == spec["count"],
        f"{where}: se esperaban {spec['count']} streams en directo, hay {len(obj)}",
    )
    required = ("num", "name", "stream_type", "stream_id", "category_id")
    optional = (
        "stream_icon",
        "epg_channel_id",
        "added",
        "custom_sid",
        "tv_archive",
        "tv_archive_duration",
        "direct_source",
        "is_adult",
    )
    streams: list[dict[str, Any]] = []
    for index, item in enumerate(obj):
        item_where = f"{where}[{index}]"
        if not _keys(audit, item_where, item, required, optional):
            continue
        if not audit.req(
            is_int(item["num"]), f"{item_where}: num debe ser entero: {item['num']!r}"
        ):
            continue
        if not audit.req(
            is_int(item["stream_id"]),
            f"{item_where}: stream_id debe ser entero: {item['stream_id']!r}",
        ):
            continue
        audit.req(
            isinstance(item["name"], str) and item["name"].strip() != "",
            f"{item_where}: name debe ser texto no vacío",
        )
        audit.req(
            item["stream_type"] == "live",
            f"{item_where}: stream_type debe ser 'live': {item['stream_type']!r}",
        )
        audit.req(
            is_digits(item["category_id"]),
            f"{item_where}: category_id debe ser string de dígitos: {item['category_id']!r}",
        )
        if "stream_icon" in item and item["stream_icon"] is not None:
            _url_field(audit, item_where, "stream_icon", item["stream_icon"])
        if "epg_channel_id" in item and item["epg_channel_id"] is not None:
            audit.req(
                isinstance(item["epg_channel_id"], str)
                and item["epg_channel_id"].strip() != "",
                f"{item_where}: epg_channel_id debe ser texto no vacío o null: {item['epg_channel_id']!r}",
            )
        if "added" in item:
            audit.req(
                is_digits(item["added"]),
                f"{item_where}: added debe ser epoch Unix en string: {item['added']!r}",
            )
        if "custom_sid" in item and item["custom_sid"] is not None:
            sid = item["custom_sid"]
            audit.req(
                isinstance(sid, str)
                and sid.startswith(SYNTHETIC_SID_PREFIX)
                and bool(SYNTHETIC_VALUE_RE.match(sid)),
                f"{item_where}: custom_sid debe ser marcador sintético: {sid!r}",
            )
        if "tv_archive" in item:
            audit.req(
                is_int(item["tv_archive"]) and item["tv_archive"] in (0, 1),
                f"{item_where}: tv_archive debe ser 0 o 1: {item['tv_archive']!r}",
            )
        if "tv_archive_duration" in item:
            audit.req(
                is_int(item["tv_archive_duration"]) and item["tv_archive_duration"] >= 0,
                f"{item_where}: tv_archive_duration debe ser entero >= 0: {item['tv_archive_duration']!r}",
            )
        if item.get("tv_archive") == 1:
            audit.req(
                is_int(item.get("tv_archive_duration"))
                and item.get("tv_archive_duration", 0) > 0,
                f"{item_where}: tv_archive=1 exige tv_archive_duration > 0",
            )
        if "direct_source" in item:
            _url_field(
                audit, item_where, "direct_source", item["direct_source"], allow_empty=True
            )
        if "is_adult" in item:
            audit.req(
                item["is_adult"] in ("0", "1"),
                f"{item_where}: is_adult debe ser '0' o '1': {item['is_adult']!r}",
            )
        streams.append(item)

    if len(streams) == len(obj):
        ids = [stream["stream_id"] for stream in streams]
        _check_id_list(audit, where, "stream_ids", ids, spec["stream_ids"])
        nums = [stream["num"] for stream in streams]
        audit.req(len(set(nums)) == len(nums), f"{where}: num duplicado en streams: {nums!r}")
        category_ids = _ordered_unique([stream["category_id"] for stream in streams])
        _check_id_list(audit, where, "category_ids", category_ids, spec["category_ids"])
        epg_ids = [
            stream["epg_channel_id"]
            for stream in streams
            if isinstance(stream.get("epg_channel_id"), str)
        ]
        _check_id_list(audit, where, "epg_channel_ids", epg_ids, spec["epg_channel_ids"])
        audit.req(
            len(set(epg_ids)) == len(epg_ids),
            f"{where}: epg_channel_id repetido entre streams: {epg_ids!r}",
        )
        archive_ids = [
            stream["stream_id"] for stream in streams if stream.get("tv_archive") == 1
        ]
        _check_id_list(
            audit, where, "archive_stream_ids", archive_ids, spec["archive_stream_ids"]
        )
    return {"streams": streams}


def _validate_vod_streams(
    audit: Audit, where: str, obj: Any, spec: dict[str, Any]
) -> dict[str, Any] | None:
    if not isinstance(obj, list):
        audit.fail(f"{where}: se esperaba una lista de películas VOD")
        return None
    audit.req(
        len(obj) == spec["count"],
        f"{where}: se esperaban {spec['count']} películas VOD, hay {len(obj)}",
    )
    required = (
        "num",
        "name",
        "stream_type",
        "stream_id",
        "stream_icon",
        "rating",
        "rating_5based",
        "added",
        "category_id",
        "container_extension",
        "direct_source",
        "is_adult",
    )
    optional = ("custom_sid",)
    streams: list[dict[str, Any]] = []
    for index, item in enumerate(obj):
        item_where = f"{where}[{index}]"
        if not _keys(audit, item_where, item, required, optional):
            continue
        if not audit.req(
            is_int(item["num"]), f"{item_where}: num debe ser entero: {item['num']!r}"
        ):
            continue
        if not audit.req(
            is_int(item["stream_id"]),
            f"{item_where}: stream_id debe ser entero: {item['stream_id']!r}",
        ):
            continue
        audit.req(
            isinstance(item["name"], str) and item["name"].strip() != "",
            f"{item_where}: name debe ser texto no vacío",
        )
        audit.req(
            item["stream_type"] == "movie",
            f"{item_where}: stream_type debe ser 'movie': {item['stream_type']!r}",
        )
        if item["stream_icon"] is not None:
            _url_field(audit, item_where, "stream_icon", item["stream_icon"])
        _check_rating(audit, item_where, item["rating"], True, 10.0, "rating")
        _check_rating_5based(audit, item_where, item["rating_5based"], True)
        audit.req(
            is_digits(item["added"]),
            f"{item_where}: added debe ser epoch Unix en string: {item['added']!r}",
        )
        audit.req(
            is_digits(item["category_id"]),
            f"{item_where}: category_id debe ser string de dígitos: {item['category_id']!r}",
        )
        audit.req(
            isinstance(item["container_extension"], str)
            and CONTAINER_EXT_RE.match(item["container_extension"]) is not None,
            f"{item_where}: container_extension inválida: {item['container_extension']!r}",
        )
        _url_field(audit, item_where, "direct_source", item["direct_source"])
        audit.req(
            item["is_adult"] in ("0", "1"),
            f"{item_where}: is_adult debe ser '0' o '1': {item['is_adult']!r}",
        )
        if "custom_sid" in item and item["custom_sid"] is not None:
            sid = item["custom_sid"]
            audit.req(
                isinstance(sid, str)
                and sid.startswith(SYNTHETIC_SID_PREFIX)
                and bool(SYNTHETIC_VALUE_RE.match(sid)),
                f"{item_where}: custom_sid debe ser marcador sintético: {sid!r}",
            )
        streams.append(item)

    if len(streams) == len(obj):
        ids = [stream["stream_id"] for stream in streams]
        _check_id_list(audit, where, "stream_ids", ids, spec["stream_ids"])
        nums = [stream["num"] for stream in streams]
        audit.req(len(set(nums)) == len(nums), f"{where}: num duplicado en VOD: {nums!r}")
        category_ids = _ordered_unique([stream["category_id"] for stream in streams])
        _check_id_list(audit, where, "category_ids", category_ids, spec["category_ids"])
    return {"streams": streams}


def _validate_vod_info(
    audit: Audit, where: str, obj: Any, spec: dict[str, Any]
) -> dict[str, Any] | None:
    if not _keys(audit, where, obj, ("info", "movie_data")):
        return None
    info = obj["info"]
    movie = obj["movie_data"]
    info_required = (
        "tmdb_id",
        "name",
        "o_name",
        "cover_big",
        "movie_image",
        "releasedate",
        "episode_run_time",
        "youtube_trailer",
        "director",
        "actors",
        "country",
        "genre",
        "plot",
        "rating",
        "rating_5based",
        "backdrop_path",
        "duration_secs",
        "duration",
        "bitrate",
    )
    info_ok = _keys(audit, f"{where}.info", info, info_required)
    movie_required = (
        "stream_id",
        "name",
        "added",
        "category_id",
        "container_extension",
        "custom_sid",
        "direct_source",
    )
    movie_ok = _keys(audit, f"{where}.movie_data", movie, movie_required)
    if not movie_ok:
        return None

    audit.req(
        is_int(movie["stream_id"]) and movie["stream_id"] == spec["stream_id"],
        f"{where}.movie_data: stream_id esperado {spec['stream_id']}, obtenido {movie['stream_id']!r}",
    )
    audit.req(
        isinstance(movie["name"], str) and movie["name"].strip() != "",
        f"{where}.movie_data: name debe ser texto no vacío",
    )
    audit.req(
        is_digits(movie["added"]), f"{where}.movie_data: added debe ser epoch string"
    )
    audit.req(
        is_digits(movie["category_id"]),
        f"{where}.movie_data: category_id debe ser string de dígitos",
    )
    audit.req(
        isinstance(movie["container_extension"], str)
        and CONTAINER_EXT_RE.match(movie["container_extension"]) is not None,
        f"{where}.movie_data: container_extension inválida: {movie['container_extension']!r}",
    )
    sid = movie["custom_sid"]
    audit.req(
        isinstance(sid, str)
        and sid.startswith(SYNTHETIC_SID_PREFIX)
        and bool(SYNTHETIC_VALUE_RE.match(sid)),
        f"{where}.movie_data: custom_sid debe ser marcador sintético: {sid!r}",
    )
    _url_field(audit, f"{where}.movie_data", "direct_source", movie["direct_source"])

    if info_ok:
        iw = f"{where}.info"
        audit.req(is_digits(info["tmdb_id"]), f"{iw}: tmdb_id debe ser string de dígitos")
        audit.req(
            isinstance(info["name"], str) and info["name"].strip() != "",
            f"{iw}: name debe ser texto no vacío",
        )
        audit.req(
            isinstance(info["o_name"], str) and info["o_name"].strip() != "",
            f"{iw}: o_name debe ser texto no vacío",
        )
        _url_field(audit, iw, "cover_big", info["cover_big"])
        _url_field(audit, iw, "movie_image", info["movie_image"])
        audit.req(is_date_str(info["releasedate"]), f"{iw}: releasedate debe ser YYYY-MM-DD")
        audit.req(
            is_digits(info["episode_run_time"]),
            f"{iw}: episode_run_time debe ser minutos en string",
        )
        if info["youtube_trailer"] is not None:
            _url_field(audit, iw, "youtube_trailer", info["youtube_trailer"], allow_none=True)
        audit.req(
            isinstance(info["director"], str) and info["director"].strip() != "",
            f"{iw}: director debe ser texto no vacío",
        )
        audit.req(
            isinstance(info["actors"], str) and info["actors"].strip() != "",
            f"{iw}: actors debe ser texto no vacío",
        )
        audit.req(
            isinstance(info["country"], str) and info["country"].strip() != "",
            f"{iw}: country debe ser texto no vacío",
        )
        audit.req(
            isinstance(info["genre"], str) and info["genre"].strip() != "",
            f"{iw}: genre debe ser texto no vacío",
        )
        audit.req(
            isinstance(info["plot"], str) and info["plot"].strip() != "",
            f"{iw}: plot debe ser texto no vacío",
        )
        _check_rating(audit, iw, info["rating"], False, 10.0, "rating")
        _check_rating_5based(audit, iw, info["rating_5based"], False)
        _check_url_list(audit, iw, "backdrop_path", info["backdrop_path"], allow_empty=False)
        audit.req(
            is_int(info["duration_secs"]) and info["duration_secs"] > 0,
            f"{iw}: duration_secs debe ser entero > 0: {info['duration_secs']!r}",
        )
        duration_seconds = parse_clock_seconds(info["duration"])
        audit.req(
            duration_seconds is not None
            and is_int(info["duration_secs"])
            and duration_seconds == info["duration_secs"],
            f"{iw}: duration {info['duration']!r} no coincide con duration_secs {info['duration_secs']!r}",
        )
        audit.req(
            is_int(info["bitrate"]) and info["bitrate"] > 0,
            f"{iw}: bitrate debe ser entero > 0: {info['bitrate']!r}",
        )
    return {"info": info if info_ok else None, "movie_data": movie}


def _validate_series(
    audit: Audit, where: str, obj: Any, spec: dict[str, Any]
) -> dict[str, Any] | None:
    if not isinstance(obj, list):
        audit.fail(f"{where}: se esperaba una lista de series")
        return None
    audit.req(
        len(obj) == spec["count"],
        f"{where}: se esperaban {spec['count']} series, hay {len(obj)}",
    )
    required = (
        "num",
        "name",
        "series_id",
        "cover",
        "plot",
        "cast",
        "director",
        "genre",
        "releaseDate",
        "last_modified",
        "rating",
        "rating_5based",
        "backdrop_path",
        "youtube_trailer",
        "episode_run_time",
        "category_id",
    )
    series: list[dict[str, Any]] = []
    for index, item in enumerate(obj):
        item_where = f"{where}[{index}]"
        if not _keys(audit, item_where, item, required):
            continue
        if not audit.req(
            is_int(item["num"]), f"{item_where}: num debe ser entero: {item['num']!r}"
        ):
            continue
        if not audit.req(
            is_int(item["series_id"]),
            f"{item_where}: series_id debe ser entero: {item['series_id']!r}",
        ):
            continue
        audit.req(
            isinstance(item["name"], str) and item["name"].strip() != "",
            f"{item_where}: name debe ser texto no vacío",
        )
        if item["cover"] is not None:
            _url_field(audit, item_where, "cover", item["cover"])
        audit.req(
            isinstance(item["plot"], str) and item["plot"].strip() != "",
            f"{item_where}: plot debe ser texto no vacío",
        )
        for text_field in ("cast", "director", "genre"):
            audit.req(
                isinstance(item[text_field], str),
                f"{item_where}: {text_field} debe ser string: {item[text_field]!r}",
            )
        audit.req(
            is_date_str(item["releaseDate"]),
            f"{item_where}: releaseDate debe ser YYYY-MM-DD: {item['releaseDate']!r}",
        )
        audit.req(
            is_digits(item["last_modified"]),
            f"{item_where}: last_modified debe ser epoch Unix en string: {item['last_modified']!r}",
        )
        _check_rating(audit, item_where, item["rating"], True, 10.0, "rating")
        _check_rating_5based(audit, item_where, item["rating_5based"], True)
        _check_url_list(
            audit, item_where, "backdrop_path", item["backdrop_path"], allow_empty=True
        )
        if item["youtube_trailer"] is not None:
            _url_field(
                audit, item_where, "youtube_trailer", item["youtube_trailer"], allow_none=True
            )
        if item["episode_run_time"] is not None:
            audit.req(
                is_digits(item["episode_run_time"]),
                f"{item_where}: episode_run_time debe ser minutos en string o null",
            )
        audit.req(
            is_digits(item["category_id"]),
            f"{item_where}: category_id debe ser string de dígitos: {item['category_id']!r}",
        )
        series.append(item)

    if len(series) == len(obj):
        ids = [item["series_id"] for item in series]
        _check_id_list(audit, where, "series_ids", ids, spec["series_ids"])
        nums = [item["num"] for item in series]
        audit.req(len(set(nums)) == len(nums), f"{where}: num duplicado en series: {nums!r}")
        category_ids = _ordered_unique([item["category_id"] for item in series])
        _check_id_list(audit, where, "category_ids", category_ids, spec["category_ids"])
    return {"series": series}


def _validate_series_info(
    audit: Audit, where: str, obj: Any, spec: dict[str, Any]
) -> dict[str, Any] | None:
    if not _keys(audit, where, obj, ("seasons", "episodes")):
        return None
    seasons = obj["seasons"]
    episodes = obj["episodes"]
    if not isinstance(seasons, list):
        audit.fail(f"{where}.seasons: se esperaba una lista")
        return None
    if not isinstance(episodes, dict):
        audit.fail(f"{where}.episodes: se esperaba un objeto indexado por temporada")
        return None

    clean_seasons: list[dict[str, Any]] = []
    season_numbers: list[int] = []
    for index, season in enumerate(seasons):
        sw = f"{where}.seasons[{index}]"
        if not _keys(
            audit,
            sw,
            season,
            ("season_number", "name", "cover", "episode_count"),
        ):
            continue
        if not audit.req(
            is_int(season["season_number"]) and season["season_number"] >= 1,
            f"{sw}: season_number debe ser entero >= 1: {season['season_number']!r}",
        ):
            continue
        audit.req(
            isinstance(season["name"], str) and season["name"].strip() != "",
            f"{sw}: name debe ser texto no vacío",
        )
        _url_field(audit, sw, "cover", season["cover"])
        audit.req(
            is_int(season["episode_count"]) and season["episode_count"] >= 1,
            f"{sw}: episode_count debe ser entero >= 1: {season['episode_count']!r}",
        )
        clean_seasons.append(season)
        season_numbers.append(season["season_number"])

    audit.req(
        len(set(season_numbers)) == len(season_numbers),
        f"{where}: season_number duplicado: {season_numbers!r}",
    )

    episode_keys = set(episodes.keys())
    expected_keys = {str(number) for number in season_numbers}
    if episode_keys != expected_keys:
        audit.fail(
            f"{where}.episodes: claves {sorted(episode_keys)!r} != temporadas {sorted(expected_keys)!r}"
        )

    clean_episodes: dict[str, list[dict[str, Any]]] = {}
    episode_ids: list[str] = []
    episode_counts: dict[str, int] = {}
    seen_episode_ids: set[str] = set()

    for season_number in season_numbers:
        key = str(season_number)
        raw_list = episodes.get(key)
        if not isinstance(raw_list, list):
            audit.fail(f"{where}.episodes[{key!r}]: se esperaba una lista")
            continue
        clean_list: list[dict[str, Any]] = []
        for index, episode in enumerate(raw_list):
            ew = f"{where}.episodes[{key!r}][{index}]"
            ep_required = (
                "id",
                "episode_num",
                "title",
                "container_extension",
                "custom_sid",
                "added",
                "season",
                "direct_source",
                "info",
            )
            if not _keys(audit, ew, episode, ep_required):
                continue
            ok = True
            ok &= audit.req(
                is_digits(episode["id"]), f"{ew}: id debe ser string de dígitos: {episode['id']!r}"
            )
            ok &= audit.req(
                is_int(episode["episode_num"]) and episode["episode_num"] >= 1,
                f"{ew}: episode_num debe ser entero >= 1: {episode['episode_num']!r}",
            )
            ok &= audit.req(
                isinstance(episode["title"], str) and episode["title"].strip() != "",
                f"{ew}: title debe ser texto no vacío",
            )
            ok &= audit.req(
                isinstance(episode["container_extension"], str)
                and CONTAINER_EXT_RE.match(episode["container_extension"]) is not None,
                f"{ew}: container_extension inválida: {episode['container_extension']!r}",
            )
            sid = episode["custom_sid"]
            ok &= audit.req(
                isinstance(sid, str)
                and sid.startswith(SYNTHETIC_SID_PREFIX)
                and bool(SYNTHETIC_VALUE_RE.match(sid)),
                f"{ew}: custom_sid debe ser marcador sintético: {sid!r}",
            )
            ok &= audit.req(
                is_digits(episode["added"]),
                f"{ew}: added debe ser epoch Unix en string: {episode['added']!r}",
            )
            ok &= audit.req(
                is_int(episode["season"])
                and episode["season"] == season_number,
                f"{ew}: season {episode['season']!r} != temporada {season_number}",
            )
            ok &= _url_field(audit, ew, "direct_source", episode["direct_source"])

            info = episode["info"]
            info_required = (
                "tmdb_id",
                "releasedate",
                "plot",
                "duration_secs",
                "duration",
                "movie_image",
                "season",
                "rating",
                "rating_5based",
            )
            if _keys(audit, f"{ew}.info", info, info_required):
                iw = f"{ew}.info"
                ok &= audit.req(
                    is_digits(info["tmdb_id"]),
                    f"{iw}: tmdb_id debe ser string de dígitos: {info['tmdb_id']!r}",
                )
                ok &= audit.req(
                    is_date_str(info["releasedate"]),
                    f"{iw}: releasedate debe ser YYYY-MM-DD: {info['releasedate']!r}",
                )
                ok &= audit.req(
                    isinstance(info["plot"], str) and info["plot"].strip() != "",
                    f"{iw}: plot debe ser texto no vacío",
                )
                ok &= audit.req(
                    is_int(info["duration_secs"]) and info["duration_secs"] > 0,
                    f"{iw}: duration_secs debe ser entero > 0",
                )
                duration_seconds = parse_clock_seconds(info["duration"])
                ok &= audit.req(
                    duration_seconds is not None
                    and duration_seconds == info["duration_secs"],
                    f"{iw}: duration {info['duration']!r} no coincide con duration_secs {info['duration_secs']!r}",
                )
                ok &= _url_field(audit, iw, "movie_image", info["movie_image"])
                ok &= audit.req(
                    is_int(info["season"]) and info["season"] == season_number,
                    f"{iw}: season debe ser {season_number}: {info['season']!r}",
                )
                before = len(audit.errors)
                _check_rating(audit, iw, info["rating"], False, 10.0, "rating")
                _check_rating_5based(audit, iw, info["rating_5based"], False)
                ok &= len(audit.errors) == before
            else:
                ok = False
            if not ok:
                continue
            episode_id = episode["id"]
            if episode_id in seen_episode_ids:
                audit.fail(f"{ew}: id de episodio duplicado: {episode_id!r}")
            seen_episode_ids.add(episode_id)
            clean_list.append(episode)
            episode_ids.append(episode_id)

        audit.req(
            len(clean_list) == len(raw_list),
            f"{where}.episodes[{key!r}]: hay episodios inválidos; no se puede comprobar el recuento",
        )
        clean_episodes[key] = clean_list
        episode_counts[key] = len(raw_list)
        declared = next(
            (season["episode_count"] for season in clean_seasons if season["season_number"] == season_number),
            None,
        )
        audit.req(
            declared == len(raw_list),
            f"{where}: season {season_number} declara episode_count={declared!r} pero tiene {len(raw_list)} episodios",
        )
        actual_nums = [ep["episode_num"] for ep in clean_list]
        audit.req(
            actual_nums == list(range(1, len(raw_list) + 1)),
            f"{where}.episodes[{key!r}]: episode_num debe ser secuencial 1..{len(raw_list)}: {actual_nums!r}",
        )

    if len(clean_seasons) == len(seasons):
        _check_id_list(
            audit, where, "season_numbers", season_numbers, spec["season_numbers"]
        )
    audit.req(
        episode_counts == spec["episode_counts"],
        f"{where}: episode_counts esperado {spec['episode_counts']!r}, obtenido {episode_counts!r}",
    )
    audit.req(
        episode_ids == spec["episode_ids"],
        f"{where}: episode_ids esperado {spec['episode_ids']!r}, obtenido {episode_ids!r}",
    )
    return {
        "seasons": clean_seasons,
        "episodes": clean_episodes,
        "season_numbers": season_numbers,
        "episode_counts": episode_counts,
        "episode_ids": episode_ids,
    }


def _validate_snapshot_fields(
    audit: Audit, where: str, server: dict[str, Any], expected_epoch: int
) -> None:
    audit.req(
        server.get("timezone") == "UTC",
        f"{where}: timezone debe ser 'UTC': {server.get('timezone')!r}",
    )
    audit.req(
        is_int(server.get("timestamp_now")) and server.get("timestamp_now") == expected_epoch,
        f"{where}: timestamp_now esperado {expected_epoch}, obtenido {server.get('timestamp_now')!r}",
    )
    expected_time = fmt_utc(expected_epoch, "%Y-%m-%d %H:%M:%S")
    audit.req(
        server.get("time_now") == expected_time,
        f"{where}: time_now esperado {expected_time!r}, obtenido {server.get('time_now')!r}",
    )


def _validate_auth(
    audit: Audit,
    where: str,
    obj: Any,
    spec: dict[str, Any],
    expected_epoch: int,
    expected_password: str,
) -> dict[str, Any] | None:
    if not _keys(audit, where, obj, ("user_info", "server_info")):
        return None
    user = obj["user_info"]
    server = obj["server_info"]
    is_ok = spec["auth"] == 1
    if is_ok:
        user_required = (
            "username",
            "password",
            "message",
            "auth",
            "status",
            "exp_date",
            "is_trial",
            "active_cons",
            "created_at",
            "max_connections",
            "allowed_output_formats",
        )
        server_required = (
            "url",
            "port",
            "https_port",
            "server_protocol",
            "rtmp_port",
            "timezone",
            "timestamp_now",
            "time_now",
        )
    else:
        user_required = ("username", "auth", "status", "message")
        server_required = (
            "url",
            "port",
            "server_protocol",
            "timezone",
            "timestamp_now",
            "time_now",
        )
    user_optional = ("exp_date",) if not is_ok else ()
    user_ok = _keys(audit, f"{where}.user_info", user, user_required, user_optional)
    server_ok = _keys(audit, f"{where}.server_info", server, server_required)
    if not server_ok:
        return None

    audit.req(
        server.get("url") == "api.xtream.invalid",
        f"{where}.server_info: url esperada 'api.xtream.invalid': {server.get('url')!r}",
    )
    audit.req(
        is_allowed_host(server.get("url")),
        f"{where}.server_info: url fuera de .invalid/.test: {server.get('url')!r}",
    )
    for port_field in ("port", "https_port", "rtmp_port"):
        if port_field in server:
            audit.req(
                is_digits(server.get(port_field)),
                f"{where}.server_info: {port_field} debe ser string de dígitos: {server.get(port_field)!r}",
            )
    audit.req(
        server.get("server_protocol") in ("http", "https"),
        f"{where}.server_info: server_protocol debe ser http o https: {server.get('server_protocol')!r}",
    )
    _validate_snapshot_fields(audit, f"{where}.server_info", server, expected_epoch)

    if user_ok:
        audit.req(
            user.get("username") == spec["username"],
            f"{where}.user_info: username esperado {spec['username']!r}, obtenido {user.get('username')!r}",
        )
        audit.req(
            is_int(user.get("auth")) and user.get("auth") == spec["auth"],
            f"{where}.user_info: auth esperado {spec['auth']}, obtenido {user.get('auth')!r}",
        )
        message = user.get("message")
        audit.req(
            isinstance(message, str)
            and "synthetic" in message.casefold()
            and ("not a secret" in message.casefold() or "no real" in message.casefold()),
            f"{where}.user_info: message debe declarar que es sintético y no secreto",
        )
        audit.req(
            isinstance(user.get("status"), str) and user["status"].strip() != "",
            f"{where}.user_info: status debe ser texto no vacío",
        )
        if is_ok:
            audit.req(
                user.get("password") == expected_password,
                f"{where}.user_info: password debe ser el marcador sintético {expected_password!r}",
            )
            audit.req(
                is_digits(user.get("exp_date")),
                f"{where}.user_info: exp_date debe ser epoch Unix en string: {user.get('exp_date')!r}",
            )
            audit.req(
                user.get("is_trial") in ("0", "1"),
                f"{where}.user_info: is_trial debe ser '0' o '1': {user.get('is_trial')!r}",
            )
            audit.req(
                is_digits(user.get("active_cons")),
                f"{where}.user_info: active_cons debe ser string de dígitos: {user.get('active_cons')!r}",
            )
            audit.req(
                is_digits(user.get("created_at")),
                f"{where}.user_info: created_at debe ser epoch Unix en string: {user.get('created_at')!r}",
            )
            audit.req(
                is_digits(user.get("max_connections")),
                f"{where}.user_info: max_connections debe ser string de dígitos: {user.get('max_connections')!r}",
            )
            formats = user.get("allowed_output_formats")
            audit.req(
                isinstance(formats, list)
                and bool(formats)
                and all(isinstance(item, str) and item in ("m3u8", "ts") for item in formats),
                f"{where}.user_info: allowed_output_formats debe ser una lista no vacía de 'm3u8'/'ts': {formats!r}",
            )
        else:
            audit.req(
                "password" not in user,
                f"{where}.user_info: la respuesta de fallo no debe incluir password",
            )
            audit.req(
                user.get("exp_date") is None or is_digits(user.get("exp_date")),
                f"{where}.user_info: exp_date debe ser null o epoch string: {user.get('exp_date')!r}",
            )
    return {"user_info": user if user_ok else None, "server_info": server}


def _validate_connection(
    audit: Audit, obj: Any, spec: dict[str, Any]
) -> dict[str, Any] | None:
    where = "fixtures/xtream/connection.json"
    required = (
        "note",
        "base_url",
        "username",
        "password",
        "player_api_path",
        "output_format",
    )
    if not _keys(audit, where, obj, required):
        return None
    note = obj["note"]
    audit.req(
        isinstance(note, str)
        and "synthetic" in note.casefold()
        and ("non-secret" in note.casefold() or "not a secret" in note.casefold()),
        f"{where}: note debe declarar marcadores sintéticos y no secretos",
    )
    audit.req(
        obj["base_url"] == spec["base_url"] and is_allowed_url(obj["base_url"]),
        f"{where}: base_url esperada {spec['base_url']!r} con host .invalid: {obj['base_url']!r}",
    )
    audit.req(
        obj["username"] == spec["username"],
        f"{where}: username esperado {spec['username']!r}: {obj['username']!r}",
    )
    audit.req(
        obj["password"] == spec["password"],
        f"{where}: password debe ser el marcador sintético {spec['password']!r}",
    )
    audit.req(
        obj["player_api_path"] == "/player_api.php",
        f"{where}: player_api_path esperado '/player_api.php': {obj['player_api_path']!r}",
    )
    audit.req(
        obj["output_format"] == "m3u8",
        f"{where}: output_format esperado 'm3u8': {obj['output_format']!r}",
    )
    return obj


def _validate_epg_listings(
    audit: Audit,
    where: str,
    obj: Any,
    spec: dict[str, Any],
    snapshot_epoch: int,
    seen_listing_ids: set[str],
) -> dict[str, Any] | None:
    if not _keys(audit, where, obj, ("epg_listings",)):
        return None
    listings = obj["epg_listings"]
    if not isinstance(listings, list):
        audit.fail(f"{where}: epg_listings debe ser una lista")
        return None
    audit.req(
        len(listings) == spec["count"],
        f"{where}: se esperaban {spec['count']} listings, hay {len(listings)}",
    )
    required = (
        "id",
        "epg_id",
        "title",
        "lang",
        "start",
        "end",
        "description",
        "channel_id",
        "start_timestamp",
        "stop_timestamp",
        "now_playing",
        "has_archive",
    )
    clean: list[dict[str, Any]] = []
    for index, item in enumerate(listings):
        lw = f"{where}.epg_listings[{index}]"
        if not _keys(audit, lw, item, required):
            continue
        ok = True
        item_id = item["id"]
        ok &= audit.req(
            is_digits(item_id), f"{lw}: id debe ser string de dígitos: {item_id!r}"
        )
        if isinstance(item_id, str):
            if item_id in seen_listing_ids:
                audit.fail(f"{lw}: id de listing duplicado entre ficheros EPG: {item_id!r}")
            seen_listing_ids.add(item_id)
        ok &= audit.req(
            is_nonempty_str(item["epg_id"]),
            f"{lw}: epg_id debe ser texto no vacío: {item['epg_id']!r}",
        )
        ok &= audit.req(
            isinstance(item["title"], str) and item["title"].strip() != "",
            f"{lw}: title debe ser texto no vacío",
        )
        ok &= audit.req(
            isinstance(item["lang"], str) and item["lang"].strip() != "",
            f"{lw}: lang debe ser texto no vacío: {item['lang']!r}",
        )
        start_epoch = parse_utc_datetime(item["start"], "%Y-%m-%d %H:%M:%S")
        stop_epoch = parse_utc_datetime(item["end"], "%Y-%m-%d %H:%M:%S")
        ok &= audit.req(
            start_epoch is not None,
            f"{lw}: start debe ser 'YYYY-MM-DD HH:MM:SS' UTC: {item['start']!r}",
        )
        ok &= audit.req(
            stop_epoch is not None,
            f"{lw}: end debe ser 'YYYY-MM-DD HH:MM:SS' UTC: {item['end']!r}",
        )
        if start_epoch is None or stop_epoch is None:
            continue
        ok &= audit.req(
            stop_epoch > start_epoch,
            f"{lw}: end ({item['end']}) debe ser posterior a start ({item['start']})",
        )
        ok &= audit.req(
            is_digits(item["start_timestamp"]),
            f"{lw}: start_timestamp debe ser epoch Unix en string: {item['start_timestamp']!r}",
        )
        ok &= audit.req(
            is_digits(item["stop_timestamp"]),
            f"{lw}: stop_timestamp debe ser epoch Unix en string: {item['stop_timestamp']!r}",
        )
        if is_digits(item["start_timestamp"]) and is_digits(item["stop_timestamp"]):
            ok &= audit.req(
                int(item["start_timestamp"]) == start_epoch,
                f"{lw}: start_timestamp {item['start_timestamp']} no corresponde a start {item['start']} (UTC epoch {start_epoch})",
            )
            ok &= audit.req(
                int(item["stop_timestamp"]) == stop_epoch,
                f"{lw}: stop_timestamp {item['stop_timestamp']} no corresponde a end {item['end']} (UTC epoch {stop_epoch})",
            )
        ok &= audit.req(
            isinstance(item["description"], str) and item["description"].strip() != "",
            f"{lw}: description debe ser texto no vacío",
        )
        ok &= audit.req(
            item["channel_id"] == str(spec["stream_id"]),
            f"{lw}: channel_id esperado {str(spec['stream_id'])!r}, obtenido {item['channel_id']!r}",
        )
        ok &= audit.req(
            item["epg_id"] == spec["epg_channel_id"],
            f"{lw}: epg_id esperado {spec['epg_channel_id']!r}, obtenido {item['epg_id']!r}",
        )
        ok &= audit.req(
            is_int(item["now_playing"]) and item["now_playing"] in (0, 1),
            f"{lw}: now_playing debe ser 0 o 1: {item['now_playing']!r}",
        )
        ok &= audit.req(
            is_int(item["has_archive"]) and item["has_archive"] in (0, 1),
            f"{lw}: has_archive debe ser 0 o 1: {item['has_archive']!r}",
        )
        if ok:
            expected_now_playing = 1 if start_epoch <= snapshot_epoch < stop_epoch else 0
            ok &= audit.req(
                item["now_playing"] == expected_now_playing,
                f"{lw}: now_playing esperado {expected_now_playing} para la instantánea "
                f"{fmt_utc(snapshot_epoch, '%Y-%m-%d %H:%M:%S')} UTC, obtenido {item['now_playing']}",
            )
        if ok:
            clean.append(item)

    if len(clean) == len(listings):
        ids = [item["id"] for item in clean]
        _check_id_list(audit, where, "listing_ids", ids, spec["listing_ids"])
        now_playing_ids = [item["id"] for item in clean if item["now_playing"] == 1]
        _check_id_list(
            audit, where, "now_playing_ids", now_playing_ids, spec["now_playing_ids"]
        )
        archive_ids = [item["id"] for item in clean if item["has_archive"] == 1]
        _check_id_list(
            audit, where, "archive_listing_ids", archive_ids, spec["archive_listing_ids"]
        )
    return {
        "listings": clean,
        "epg_channel_id": spec["epg_channel_id"],
        "stream_id": spec["stream_id"],
        "listing_ids": [item["id"] for item in clean],
        "now_playing_ids": [item["id"] for item in clean if item.get("now_playing") == 1],
        "archive_listing_ids": [item["id"] for item in clean if item.get("has_archive") == 1],
        "count": len(listings),
    }


# ---------------------------------------------------------------------------
# Xtream fixtures: cross-file validation and summary
# ---------------------------------------------------------------------------


def validate_xtream() -> dict[str, Any]:
    audit = Audit()
    expected = read_json(XTREAM_DIR / "expected.json", "fixtures/xtream/expected.json")
    if not isinstance(expected, dict):
        raise FixtureError("fixtures/xtream/expected.json: se esperaba un objeto")
    if expected.get("schema") != SCHEMA_VERSION:
        raise FixtureError(
            f"fixtures/xtream/expected.json: schema esperado {SCHEMA_VERSION}, "
            f"recibido {expected.get('schema')!r}"
        )

    snapshot_utc = expected.get("snapshot_utc")
    snapshot_epoch = expected.get("snapshot_epoch")
    if not isinstance(snapshot_utc, str) or SNAPSHOT_UTC_RE.match(snapshot_utc) is None:
        raise FixtureError("fixtures/xtream/expected.json: snapshot_utc inválido")
    parsed_snapshot = parse_utc_datetime(snapshot_utc, "%Y-%m-%dT%H:%M:%SZ")
    if parsed_snapshot is None:
        raise FixtureError("fixtures/xtream/expected.json: snapshot_utc no es una fecha UTC válida")
    if not is_int(snapshot_epoch) or snapshot_epoch != parsed_snapshot:
        raise FixtureError(
            "fixtures/xtream/expected.json: snapshot_epoch no coincide con snapshot_utc"
        )

    connection_spec = expected.get("connection")
    file_specs = expected.get("files")
    if not isinstance(connection_spec, dict) or not isinstance(file_specs, dict):
        raise FixtureError(
            "fixtures/xtream/expected.json: 'connection' y 'files' deben ser objetos"
        )
    if connection_spec.get("file") != "connection.json":
        raise FixtureError("fixtures/xtream/expected.json: connection.file debe ser 'connection.json'")
    for field in ("base_url", "username", "password"):
        if not isinstance(connection_spec.get(field), str):
            raise FixtureError(f"fixtures/xtream/expected.json: connection.{field} inválido")
    if connection_spec["username"] != SYNTHETIC_USER:
        raise FixtureError(
            f"fixtures/xtream/expected.json: connection.username debe ser {SYNTHETIC_USER!r}"
        )
    if connection_spec["password"] != SYNTHETIC_PASSWORD:
        raise FixtureError(
            "fixtures/xtream/expected.json: connection.password debe ser el marcador sintético"
        )

    # Inventory of the Xtream directory.
    disk_json = {
        path.name
        for path in XTREAM_DIR.rglob("*")
        if path.is_file()
    }
    expected_names = set(file_specs) | {"expected.json", "connection.json"}
    for name in sorted(disk_json - expected_names):
        audit.fail(f"fixtures/xtream/{name}: fichero inesperado en fixtures/xtream")
    for name in sorted(expected_names - disk_json):
        audit.fail(f"fixtures/xtream/{name}: declarado en expected.json pero ausente")
    for name in sorted(set(file_specs) & {"expected.json", "connection.json"}):
        audit.fail(f"fixtures/xtream/expected.json: '{name}' no debe listarse en files")

    raw_records: dict[str, dict[str, Any]] = {}
    parsed: dict[str, dict[str, Any]] = {}
    summaries: dict[str, dict[str, Any]] = {}
    seen_listing_ids: set[str] = set()

    def load(name: str) -> dict[str, Any] | None:
        if name in raw_records:
            return raw_records[name]
        path = XTREAM_DIR / name
        where = f"fixtures/xtream/{name}"
        try:
            data = path.read_bytes()
        except OSError as exc:
            audit.fail(f"{where}: no se puede leer: {exc}")
            return None
        audit.req(
            0 < len(data) <= XTREAM_MAX_BYTES,
            f"{where}: tamaño {len(data)} bytes fuera del rango 1..{XTREAM_MAX_BYTES}",
        )
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            audit.fail(f"{where}: no es UTF-8 válido: {exc}")
            return None
        check_text_policy(text, where, audit)
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as exc:
            audit.fail(f"{where}: JSON inválido: {exc}")
            return None
        record = {
            "path": path,
            "bytes": data,
            "text": text,
            "obj": obj,
            "sha256": sha256_hex(data),
        }
        raw_records[name] = record
        return record

    # Validate connection.json.
    connection_raw = load("connection.json")
    if connection_raw is not None:
        connection_obj = _validate_connection(audit, connection_raw["obj"], connection_spec)
        if connection_obj is not None:
            parsed["connection.json"] = {"obj": connection_obj}
            summaries["connection.json"] = {
                "file": "connection.json",
                "kind": "connection",
                "bytes": len(connection_raw["bytes"]),
                "sha256": connection_raw["sha256"],
                "base_url": connection_obj["base_url"],
                "username": connection_obj["username"],
            }

    for name, spec in file_specs.items():
        if not isinstance(spec, dict):
            audit.fail(f"fixtures/xtream/expected.json: spec de {name} no es un objeto")
            continue
        raw = load(name)
        if raw is None:
            continue
        obj = raw["obj"]
        where = f"fixtures/xtream/{name}"
        kind = spec.get("kind")
        base_summary: dict[str, Any] = {
            "file": name,
            "kind": kind,
            "endpoint": spec.get("endpoint"),
            "bytes": len(raw["bytes"]),
            "sha256": raw["sha256"],
        }
        result: dict[str, Any] | None = None

        if kind == "auth":
            result = _validate_auth(
                audit,
                where,
                obj,
                spec,
                snapshot_epoch,
                connection_spec["password"],
            )
            if result is not None:
                base_summary.update(
                    {
                        "auth": spec["auth"],
                        "username": spec["username"],
                        "server_timestamp_now": snapshot_epoch,
                        "server_time_now": fmt_utc(snapshot_epoch, "%Y-%m-%d %H:%M:%S"),
                        "credentials_are_synthetic_non_secrets": True,
                        "password_echoed": True,
                    }
                )
                if spec["auth"] == 0:
                    base_summary["password_echoed"] = False
        elif kind == "auth_failed":
            result = _validate_auth(
                audit,
                where,
                obj,
                spec,
                snapshot_epoch,
                connection_spec["password"],
            )
            if result is not None:
                base_summary.update(
                    {
                        "auth": spec["auth"],
                        "username": spec["username"],
                        "password_echoed": False,
                    }
                )
        elif kind == "live_categories":
            result = _validate_categories(audit, where, obj, spec, "live")
        elif kind == "vod_categories":
            result = _validate_categories(audit, where, obj, spec, "vod")
        elif kind == "series_categories":
            result = _validate_categories(audit, where, obj, spec, "series")
        elif kind == "live_streams":
            result = _validate_live_streams(audit, where, obj, spec)
        elif kind == "vod_streams":
            result = _validate_vod_streams(audit, where, obj, spec)
        elif kind == "vod_info":
            result = _validate_vod_info(audit, where, obj, spec)
        elif kind == "series":
            result = _validate_series(audit, where, obj, spec)
        elif kind == "series_info":
            result = _validate_series_info(audit, where, obj, spec)
        elif kind in ("short_epg", "simple_data_table"):
            result = _validate_epg_listings(
                audit,
                where,
                obj,
                spec,
                snapshot_epoch,
                seen_listing_ids,
            )
        else:
            audit.fail(f"{where}: kind desconocido en expected.json: {kind!r}")
            continue

        if result is None:
            continue
        parsed[name] = result
        if kind in ("live_categories", "vod_categories", "series_categories"):
            category_ids = [category["category_id"] for category in result["categories"]]
            base_summary.update({"count": len(result["categories"]), "ids": category_ids})
        elif kind in ("live_streams", "vod_streams"):
            streams = result["streams"]
            base_summary.update(
                {
                    "count": len(streams),
                    "ids": [stream["stream_id"] for stream in streams],
                }
            )
            if kind == "live_streams":
                base_summary["category_ids"] = _ordered_unique(
                    [stream["category_id"] for stream in streams]
                )
                base_summary["epg_channel_ids"] = [
                    stream["epg_channel_id"]
                    for stream in streams
                    if isinstance(stream.get("epg_channel_id"), str)
                ]
                base_summary["archive_stream_ids"] = [
                    stream["stream_id"] for stream in streams if stream.get("tv_archive") == 1
                ]
            else:
                base_summary["category_ids"] = _ordered_unique(
                    [stream["category_id"] for stream in streams]
                )
        elif kind == "vod_info":
            base_summary.update(
                {
                    "stream_id": spec["stream_id"],
                    "name": result["info"]["name"] if result["info"] else None,
                }
            )
        elif kind == "series":
            series = result["series"]
            base_summary.update(
                {
                    "count": len(series),
                    "ids": [item["series_id"] for item in series],
                    "category_ids": _ordered_unique(
                        [item["category_id"] for item in series]
                    ),
                }
            )
        elif kind == "series_info":
            base_summary.update(
                {
                    "series_id": spec["series_id"],
                    "count": len(result["episode_ids"]),
                    "season_numbers": result["season_numbers"],
                    "episode_counts": result["episode_counts"],
                    "episode_ids": result["episode_ids"],
                }
            )
        elif kind in ("short_epg", "simple_data_table"):
            base_summary.update(
                {
                    "stream_id": spec["stream_id"],
                    "epg_channel_id": spec["epg_channel_id"],
                    "count": result["count"],
                    "listing_ids": result["listing_ids"],
                    "now_playing_ids": result["now_playing_ids"],
                    "archive_listing_ids": result["archive_listing_ids"],
                }
            )
        summaries[name] = base_summary

    # ---- Cross-file checks -------------------------------------------------
    live_categories = parsed.get("get_live_categories.json", {}).get("categories")
    live_streams = parsed.get("get_live_streams.json", {}).get("streams")
    live_streams_empty = parsed.get("get_live_streams_empty.json", {}).get("streams")
    vod_categories = parsed.get("get_vod_categories.json", {}).get("categories")
    vod_streams = parsed.get("get_vod_streams.json", {}).get("streams")
    series_categories = parsed.get("get_series_categories.json", {}).get("categories")
    series = parsed.get("get_series.json", {}).get("series")

    def check_category_refs(
        category_file: str,
        streams: list[dict[str, Any]] | None,
        streams_file: str,
        id_field: str,
        label: str,
    ) -> None:
        categories = parsed.get(category_file, {}).get("categories")
        spec = file_specs.get(category_file, {})
        if categories is None or streams is None:
            return
        known = {category["category_id"] for category in categories}
        referenced: set[str] = set()
        for index, stream in enumerate(streams):
            category_id = stream.get("category_id")
            referenced.add(category_id)
            if category_id not in known:
                audit.fail(
                    f"fixtures/xtream/{streams_file}[{index}]: category_id {category_id!r} "
                    f"no existe en {category_file}"
                )
        empty_ids = [
            category["category_id"]
            for category in categories
            if category["category_id"] not in referenced
        ]
        audit.req(
            empty_ids == spec.get("empty_category_ids"),
            f"fixtures/xtream/{category_file}: categorías vacías esperadas "
            f"{spec.get('empty_category_ids')!r}, obtenidas {empty_ids!r}",
        )

    if live_categories is not None and live_streams is not None:
        check_category_refs(
            "get_live_categories.json", live_streams, "get_live_streams.json", "stream_id", "live"
        )
    if vod_categories is not None and vod_streams is not None:
        check_category_refs(
            "get_vod_categories.json", vod_streams, "get_vod_streams.json", "stream_id", "vod"
        )
    if series_categories is not None and series is not None:
        check_category_refs(
            "get_series_categories.json", series, "get_series.json", "series_id", "series"
        )

    # get_vod_info must describe a movie present in get_vod_streams.
    vod_info = parsed.get("get_vod_info.json")
    if vod_info is not None and vod_streams is not None:
        spec = file_specs.get("get_vod_info.json", {})
        target_id = spec.get("stream_id")
        target = next(
            (stream for stream in vod_streams if stream.get("stream_id") == target_id), None
        )
        if target is None:
            audit.fail(
                f"fixtures/xtream/get_vod_info.json: stream_id {target_id!r} no existe en get_vod_streams.json"
            )
        else:
            info = vod_info.get("info")
            movie = vod_info.get("movie_data") or {}
            if info is not None:
                audit.req(
                    info["name"] == target["name"],
                    "fixtures/xtream/get_vod_info.json: info.name no coincide con get_vod_streams.json",
                )
                audit.req(
                    info["movie_image"] == target["stream_icon"],
                    "fixtures/xtream/get_vod_info.json: info.movie_image no coincide con stream_icon",
                )
                audit.req(
                    float(info["rating"]) == float(target["rating"]),
                    "fixtures/xtream/get_vod_info.json: info.rating no coincide con get_vod_streams.json",
                )
                audit.req(
                    float(info["rating_5based"]) == float(target["rating_5based"]),
                    "fixtures/xtream/get_vod_info.json: info.rating_5based no coincide con get_vod_streams.json",
                )
            for field in ("name", "added", "category_id", "container_extension", "direct_source"):
                audit.req(
                    movie.get(field) == target.get(field),
                    f"fixtures/xtream/get_vod_info.json: movie_data.{field} no coincide con get_vod_streams.json",
                )
            if target.get("custom_sid") is not None:
                audit.req(
                    movie.get("custom_sid") == target.get("custom_sid"),
                    "fixtures/xtream/get_vod_info.json: movie_data.custom_sid no coincide con get_vod_streams.json",
                )

    # get_series_info files must reference existing series.
    series_ids = {item["series_id"] for item in series} if series is not None else None
    if series_ids is not None:
        for name in ("get_series_info.json", "get_series_info_empty.json"):
            if name not in parsed:
                continue
            spec = file_specs.get(name, {})
            target = spec.get("series_id")
            audit.req(
                target in series_ids,
                f"fixtures/xtream/{name}: series_id {target!r} no existe en get_series.json",
            )

    # EPG files must reference valid live streams and their EPG ids.
    live_by_id = {
        stream["stream_id"]: stream for stream in live_streams or []
    }
    epg_files = [
        name
        for name, spec in file_specs.items()
        if isinstance(spec, dict) and spec.get("kind") in ("short_epg", "simple_data_table")
    ]
    epg_collected: list[tuple[str, dict[str, Any]]] = []
    for name in epg_files:
        if name not in parsed:
            continue
        spec = file_specs[name]
        result = parsed[name]
        target = live_by_id.get(spec["stream_id"])
        if target is None:
            audit.fail(
                f"fixtures/xtream/{name}: stream_id {spec['stream_id']!r} no existe en get_live_streams.json"
            )
            continue
        target_epg = target.get("epg_channel_id")
        audit.req(
            target_epg == spec["epg_channel_id"],
            f"fixtures/xtream/{name}: epg_channel_id esperado {spec['epg_channel_id']!r}, "
            f"pero el stream {spec['stream_id']} tiene {target_epg!r}",
        )
        archivable = target.get("tv_archive") == 1
        for index, listing in enumerate(result["listings"]):
            lw = f"fixtures/xtream/{name}: listing {listing['id']}"
            audit.req(
                listing["epg_id"] == spec["epg_channel_id"],
                f"{lw}: epg_id {listing['epg_id']!r} no coincide con epg_channel_id {spec['epg_channel_id']!r}",
            )
            start_epoch = int(listing["start_timestamp"])
            expected_archive = 1 if archivable and start_epoch <= snapshot_epoch else 0
            audit.req(
                listing["has_archive"] == expected_archive,
                f"{lw}: has_archive esperado {expected_archive} "
                f"(tv_archive={target.get('tv_archive')!r}, inicio {listing['start']} UTC), "
                f"obtenido {listing['has_archive']}",
            )
            epg_collected.append((name, listing))

    # Listings that describe the same stream and interval across files must
    # carry the same metadata (e.g. get_short_epg_archive vs get_simple_data_table).
    intervals: dict[tuple[int, int, int], dict[str, Any]] = {}
    for source_name, listing in epg_collected:
        key = (
            int(listing["channel_id"]),
            int(listing["start_timestamp"]),
            int(listing["stop_timestamp"]),
        )
        signature = {
            field: listing[field]
            for field in ("epg_id", "title", "description", "lang")
        }
        if key in intervals:
            audit.req(
                intervals[key]["signature"] == signature,
                f"fixtures/xtream: listings solapados para stream {key[0]} "
                f"[{intervals[key]['listing_id']} vs {listing['id']}] con metadatos distintos",
            )
        else:
            intervals[key] = {"signature": signature, "listing_id": listing["id"]}
    if "get_short_epg_archive.json" in parsed and "get_simple_data_table.json" in parsed:
        overlap = set(
            (
                int(listing["channel_id"]),
                int(listing["start_timestamp"]),
                int(listing["stop_timestamp"]),
            )
            for listing in parsed["get_short_epg_archive.json"]["listings"]
        ) & set(
            (
                int(listing["channel_id"]),
                int(listing["start_timestamp"]),
                int(listing["stop_timestamp"]),
            )
            for listing in parsed["get_simple_data_table.json"]["listings"]
        )
        audit.req(
            len(overlap) == 2,
            f"fixtures/xtream: get_short_epg_archive y get_simple_data_table deben compartir 2 intervalos, comparten {len(overlap)}",
        )

    audit.raise_if_errors()

    # ---- Build the validated model and summary ----------------------------
    files_summary = [summaries[name] for name in sorted(summaries)]
    live_categories_model = parsed["get_live_categories.json"]["categories"]
    vod_categories_model = parsed["get_vod_categories.json"]["categories"]
    series_categories_model = parsed["get_series_categories.json"]["categories"]
    vod_streams_model = parsed["get_vod_streams.json"]["streams"]
    series_model = parsed["get_series.json"]["series"]

    live_cat_streams: dict[str, list[int]] = {
        category["category_id"]: [] for category in live_categories_model
    }
    for stream in live_streams or []:
        live_cat_streams[stream["category_id"]].append(stream["stream_id"])
    vod_cat_streams: dict[str, list[int]] = {
        category["category_id"]: [] for category in vod_categories_model
    }
    for stream in vod_streams_model:
        vod_cat_streams[stream["category_id"]].append(stream["stream_id"])
    series_cat_items: dict[str, list[int]] = {
        category["category_id"]: [] for category in series_categories_model
    }
    for item in series_model:
        series_cat_items[item["category_id"]].append(item["series_id"])

    epg_channels: dict[str, dict[str, Any]] = {}
    for stream in live_streams or []:
        epg_id = stream.get("epg_channel_id")
        if not isinstance(epg_id, str):
            continue
        epg_channels.setdefault(
            epg_id, {"epg_channel_id": epg_id, "stream_ids": [], "listing_files": []}
        )["stream_ids"].append(stream["stream_id"])
    for name in sorted(epg_files):
        if name not in parsed:
            continue
        epg_channel_id = parsed[name].get("epg_channel_id")
        if not isinstance(epg_channel_id, str):
            continue
        epg_channels.setdefault(
            epg_channel_id,
            {"epg_channel_id": epg_channel_id, "stream_ids": [], "listing_files": []},
        )["listing_files"].append(name)

    empty_lists = sorted(
        name
        for name, summary in summaries.items()
        if isinstance(summary.get("count"), int)
        and summary["count"] == 0
        and summary.get("kind") in ("live_streams", "short_epg", "simple_data_table", "series_info")
    )
    epg_listings_total = sum(
        parsed[name]["count"] for name in epg_files if name in parsed
    )
    seasons_total = sum(
        len(parsed[name]["seasons"])
        for name in ("get_series_info.json", "get_series_info_empty.json")
        if name in parsed
    )
    episodes_total = sum(
        len(parsed[name]["episode_ids"])
        for name in ("get_series_info.json", "get_series_info_empty.json")
        if name in parsed
    )

    model = {
        "schema": SCHEMA_VERSION,
        "source": "fixtures/xtream/expected.json",
        "snapshot_utc": snapshot_utc,
        "snapshot_epoch": snapshot_epoch,
        "connection": {
            "file": "connection.json",
            "base_url": connection_spec["base_url"],
            "username": connection_spec["username"],
            "password": connection_spec["password"],
            "credentials_are_synthetic_non_secrets": True,
        },
        "files": files_summary,
        "entities": {
            "live_categories": [
                {
                    "category_id": category["category_id"],
                    "category_name": category["category_name"],
                    "stream_ids": live_cat_streams[category["category_id"]],
                }
                for category in live_categories_model
            ],
            "vod_categories": [
                {
                    "category_id": category["category_id"],
                    "category_name": category["category_name"],
                    "stream_ids": vod_cat_streams[category["category_id"]],
                }
                for category in vod_categories_model
            ],
            "series_categories": [
                {
                    "category_id": category["category_id"],
                    "category_name": category["category_name"],
                    "series_ids": series_cat_items[category["category_id"]],
                }
                for category in series_categories_model
            ],
            "epg_channels": [
                epg_channels[epg_id] for epg_id in sorted(epg_channels)
            ],
            "archive_stream_ids": [
                stream["stream_id"]
                for stream in live_streams or []
                if stream.get("tv_archive") == 1
            ],
            "empty_lists": empty_lists,
            "empty_categories": {
                "live": [
                    category["category_id"]
                    for category in live_categories_model
                    if not live_cat_streams[category["category_id"]]
                ],
                "vod": [
                    category["category_id"]
                    for category in vod_categories_model
                    if not vod_cat_streams[category["category_id"]]
                ],
                "series": [
                    category["category_id"]
                    for category in series_categories_model
                    if not series_cat_items[category["category_id"]]
                ],
            },
        },
        "totals": {
            "files": len(files_summary),
            "live_categories": len(live_categories_model),
            "live_streams": len(live_streams or []),
            "live_streams_empty_response": len(live_streams_empty or []),
            "vod_categories": len(vod_categories_model),
            "vod_streams": len(vod_streams_model),
            "series_categories": len(series_categories_model),
            "series": len(series_model),
            "seasons": seasons_total,
            "episodes": episodes_total,
            "epg_files": len(epg_files),
            "epg_listings": epg_listings_total,
        },
    }
    return model


# ---------------------------------------------------------------------------
# Artifact builders
# ---------------------------------------------------------------------------


def collect_inputs() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in sorted(FIXTURES_DIR.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(SOURCES_DIR).as_posix()
        data = path.read_bytes()
        records.append(
            {
                "path": relative,
                "bytes": len(data),
                "sha256": sha256_hex(data),
            }
        )
    return records


def build_expected_m3u(m3u_model: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": SCHEMA_VERSION,
        "source": m3u_model["source"],
        "contract": m3u_model["contract"],
        "fixture_counts": m3u_model["fixture_counts"],
        "valid": m3u_model["valid"],
        "invalid": m3u_model["invalid"],
    }


def build_xtream_summary(xtream_model: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": SCHEMA_VERSION,
        "source": xtream_model["source"],
        "status": (
            "Synthetic player_api.php contract proposal for the future Xtream adapter "
            "(issue #13). Not a standard and not verified against any real provider."
        ),
        "snapshot_utc": xtream_model["snapshot_utc"],
        "snapshot_epoch": xtream_model["snapshot_epoch"],
        "connection": xtream_model["connection"],
        "files": xtream_model["files"],
        "entities": xtream_model["entities"],
        "totals": xtream_model["totals"],
    }


def build_manifest(
    m3u_model: dict[str, Any],
    xtream_model: dict[str, Any],
    artifact_bytes: dict[str, bytes],
    inputs: list[dict[str, Any]],
) -> dict[str, Any]:
    artifact_records = [
        {
            "path": name,
            "bytes": len(artifact_bytes[name]),
            "sha256": sha256_hex(artifact_bytes[name]),
        }
        for name in sorted(artifact_bytes)
    ]
    distinct_endpoints = sorted(
        {
            summary["endpoint"]
            for summary in xtream_model["files"]
            if summary.get("endpoint")
        }
    )
    return {
        "schema": SCHEMA_VERSION,
        "generator": "tools/fixtures/sources/generate.py",
        "generator_version": GENERATOR_VERSION,
        "description": (
            "Deterministic manifest for the AG-009 synthetic M3U and Xtream source fixtures. "
            "No timestamps and no absolute paths."
        ),
        "counts": {
            "fixtures_m3u_valid": m3u_model["fixture_counts"]["valid"],
            "fixtures_m3u_invalid": m3u_model["fixture_counts"]["invalid"],
            "fixtures_m3u_channels": m3u_model["fixture_counts"]["channels"],
            "fixtures_m3u_invalid_by_kind": m3u_model["fixture_counts"]["invalid_by_kind"],
            "fixtures_xtream_files": xtream_model["totals"]["files"],
            "fixtures_xtream_endpoints": len(distinct_endpoints),
            "fixtures_xtream_endpoint_names": distinct_endpoints,
            "xtream_live_categories": xtream_model["totals"]["live_categories"],
            "xtream_live_streams": xtream_model["totals"]["live_streams"],
            "xtream_vod_categories": xtream_model["totals"]["vod_categories"],
            "xtream_vod_streams": xtream_model["totals"]["vod_streams"],
            "xtream_series_categories": xtream_model["totals"]["series_categories"],
            "xtream_series": xtream_model["totals"]["series"],
            "xtream_seasons": xtream_model["totals"]["seasons"],
            "xtream_episodes": xtream_model["totals"]["episodes"],
            "xtream_epg_files": xtream_model["totals"]["epg_files"],
            "xtream_epg_listings": xtream_model["totals"]["epg_listings"],
            "inputs": len(inputs),
            "artifacts": len(artifact_records),
            "output_files": len(ARTIFACTS),
        },
        "inputs": inputs,
        "artifacts": artifact_records,
        "notes": [
            "Only synthetic content: hosts are restricted to .invalid/.test and every credential-like marker is an explicit non-secret synthetic string.",
            "inputs are versioned fixture files relative to tools/fixtures/sources/; artifacts are relative to the output directory.",
            "manifest.json is not listed in artifacts to avoid self-reference; --check verifies its SHA-256 against a temporary regeneration.",
            "Rust parser verification is optional (verify_with_parser.py or generate.py --parser-check) and is not required for --check.",
        ],
    }


def build_all() -> tuple[dict[str, bytes], dict[str, Any], dict[str, Any]]:
    m3u_model = validate_m3u()
    xtream_model = validate_xtream()
    inputs = collect_inputs()
    expected_m3u = json_bytes(build_expected_m3u(m3u_model))
    xtream_summary = json_bytes(build_xtream_summary(xtream_model))
    derived = {
        "expected_m3u.json": expected_m3u,
        "xtream_summary.json": xtream_summary,
    }
    manifest = json_bytes(build_manifest(m3u_model, xtream_model, derived, inputs))
    artifacts = {
        "expected_m3u.json": expected_m3u,
        "xtream_summary.json": xtream_summary,
        "manifest.json": manifest,
    }
    return artifacts, m3u_model, xtream_model


# ---------------------------------------------------------------------------
# CLI actions
# ---------------------------------------------------------------------------


def display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def resolve_out(raw: str | None) -> Path:
    if raw is None:
        return DEFAULT_OUT
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    return candidate


def print_generation_summary(
    out: Path, artifacts: dict[str, bytes], m3u_model: dict[str, Any], xtream_model: dict[str, Any]
) -> None:
    counts = m3u_model["fixture_counts"]
    xt = xtream_model["totals"]
    print(
        f"[generate] M3U: {counts['valid']} válidos ({counts['channels']} canales), "
        f"{counts['invalid']} inválidos {counts['invalid_by_kind']}"
    )
    print(
        f"[generate] Xtream: {xt['files']} ficheros, {xt['live_streams']} streams en directo, "
        f"{xt['vod_streams']} VOD, {xt['series']} series, {xt['epg_listings']} listings EPG"
    )
    for name in ARTIFACTS:
        data = artifacts[name]
        print(f"[generate] {display_path(out / name)} bytes={len(data)} sha256={sha256_hex(data)}")
    print(f"[generate] OK: {len(ARTIFACTS)} artefactos escritos en {display_path(out)}")


def run_generate(out: Path) -> int:
    artifacts, m3u_model, xtream_model = build_all()
    out.mkdir(parents=True, exist_ok=True)
    for name in ARTIFACTS:
        (out / name).write_bytes(artifacts[name])
    print_generation_summary(out, artifacts, m3u_model, xtream_model)
    return 0


def run_check(out: Path) -> int:
    artifacts, m3u_model, xtream_model = build_all()
    errors: list[str] = []
    hashes: dict[str, str] = {}
    if not out.is_dir():
        raise FixtureError(
            f"el directorio de salida no existe: {display_path(out)}; ejecuta generate.py primero"
        )

    with tempfile.TemporaryDirectory(prefix="tivirust-sources-check-") as temporary:
        temp_dir = Path(temporary)
        for name in ARTIFACTS:
            (temp_dir / name).write_bytes(artifacts[name])

        for name in ARTIFACTS:
            regenerated = (temp_dir / name).read_bytes()
            temp_hash = sha256_hex(regenerated)
            expected_hash = sha256_hex(artifacts[name])
            if temp_hash != expected_hash:
                errors.append(
                    f"{name}: el fichero temporal no coincide con los bytes en memoria"
                )
            target = out / name
            if not target.is_file():
                errors.append(f"falta el artefacto {display_path(target)}")
                continue
            on_disk = target.read_bytes()
            disk_hash = sha256_hex(on_disk)
            hashes[name] = disk_hash
            if disk_hash != temp_hash:
                errors.append(
                    f"{display_path(target)}: SHA-256 en disco {disk_hash} != regenerado {temp_hash}"
                )

        allowed = set(ARTIFACTS) | {".DS_Store"}
        extra = sorted(
            path.name
            for path in out.iterdir()
            if path.name not in allowed and not path.name.startswith(".")
        )
        for name in extra:
            errors.append(
                f"{display_path(out / name)}: fichero inesperado en out/sources (solo se esperan {', '.join(ARTIFACTS)})"
            )

    if errors:
        raise FixtureError("\n".join(errors))

    counts = m3u_model["fixture_counts"]
    xt = xtream_model["totals"]
    print(
        f"[check] M3U: {counts['valid']} válidos ({counts['channels']} canales), "
        f"{counts['invalid']} inválidos — OK"
    )
    print(
        f"[check] Xtream: {xt['files']} ficheros, {xt['live_streams']} streams en directo, "
        f"{xt['vod_streams']} VOD, {xt['series']} series, {xt['epg_listings']} listings EPG — OK"
    )
    for name in ARTIFACTS:
        print(f"[check] {display_path(out / name)} sha256={hashes[name]} OK")
    print(
        f"[check] determinismo: {len(ARTIFACTS)} artefactos regenerados en un directorio "
        "temporal y comparados por SHA-256 con el directorio de salida — OK"
    )
    print(f"[check] OK: sin escrituras en {display_path(out)}")
    return 0


def run_parser_check() -> int:
    script = SOURCES_DIR / "verify_with_parser.py"
    if not script.is_file():
        raise FixtureError(f"no se encuentra {display_path(script)}")
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=str(REPO_ROOT),
        text=True,
        capture_output=True,
        check=False,
    )
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode != 0:
        raise FixtureError(
            "la verificación opcional con el parser Rust (verify_with_parser.py) ha fallado; "
            "el check estándar no depende de este paso"
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Valida los fixtures sintéticos M3U/Xtream de AG-009 y materializa "
            "sus derivados deterministas. Sin red; solo biblioteca estándar de Python."
        )
    )
    parser.add_argument(
        "--out",
        metavar="DIR",
        default=None,
        help="directorio de salida (por defecto tools/fixtures/out/sources)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="valida y compara la regeneración con --out por SHA-256 sin reescribirlo",
    )
    parser.add_argument(
        "--parser-check",
        action="store_true",
        help="ejecuta además verify_with_parser.py contra el parser Rust real (requiere toolchain; opcional)",
    )
    args = parser.parse_args(argv)
    out = resolve_out(args.out)

    try:
        if args.check:
            run_check(out)
        else:
            run_generate(out)
        if args.parser_check:
            run_parser_check()
    except FixtureError as exc:
        for line in str(exc).splitlines():
            print(f"ERROR: {line}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
