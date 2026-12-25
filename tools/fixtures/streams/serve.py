#!/usr/bin/env python3
"""Loopback fixture server for the AG-009 synthetic streams.

Serves the generated outputs under ``tools/fixtures/out/streams`` (or the
directory passed with ``--out``) on ``127.0.0.1:8765``, including the 20
playable scenarios S01-S14 + S21-S26, and injects the deterministic faults
used by scenarios S15-S19 (HTTP 404, transient 503, stall and a one-off
truncated segment).  Scenario S20 (``.invalid`` DNS endpoint) never reaches
this server.

Only the Python standard library is used and the socket is always bound to
loopback: the server never opens outbound connections, never resolves DNS and
never serves files outside the output directory.

Usage
-----
    python3 tools/fixtures/streams/serve.py [--out DIR] [--port 8765]
        [--flaky-failures N] [--stall-seconds SECONDS] [--drop-bytes N]
        [--quiet]

Fault state (request counters for S18/S19) lives in memory per process.  It
can be reset with ``POST /__admin/reset`` or by restarting the server.
"""

from __future__ import annotations

import argparse
import json
import select
import socket
import sys
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Iterable, Sequence
from urllib.parse import unquote, urlsplit

SCRIPT_DIR = Path(__file__).resolve().parent
SCENARIOS_PATH = SCRIPT_DIR / "scenarios.json"
DEFAULT_OUT = SCRIPT_DIR.parent / "out" / "streams"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
SEED = 20261224
SCENARIO_COUNT = 26

CONTENT_TYPES = {
    ".m3u8": "application/vnd.apple.mpegurl",
    ".ts": "video/mp2t",
    ".mp4": "video/mp4",
    ".m4s": "video/iso.segment",
    ".vtt": "text/vtt; charset=utf-8",
    ".srt": "application/x-subrip; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
}
DEFAULT_CONTENT_TYPE = "application/octet-stream"

FAULT_KINDS = (
    "http_404",
    "stall",
    "malformed_playlist",
    "transient_503",
    "drop_once_truncated_segment",
    "dns_nxdomain",
)
SERVER_HANDLED_KINDS = (
    "http_404",
    "stall",
    "transient_503",
    "drop_once_truncated_segment",
)

NOT_FOUND_BODY = b"404 synthetic not found\n"
TRANSIENT_503_BODY = b"503 synthetic transient failure\n"
BAD_REQUEST_BODY = b"400 bad request path\n"
METHOD_NOT_ALLOWED_BODY = b"405 method not allowed\n"
RANGE_NOT_SATISFIABLE_BODY = b"416 range not satisfiable\n"
CHUNK_SIZE = 64 * 1024


# --------------------------------------------------------------------------
# Fault configuration (parsed from scenarios.json, never from the network)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class FaultSpec:
    """One deterministic fault declared by an error/recovery scenario."""

    kind: str
    scenario_id: str
    path: str | None = None
    path_prefix: str | None = None
    match_suffix: str | None = None
    failures: int = 0
    retry_after_seconds: int = 1
    delay_seconds: float = 0.0
    truncate_after_bytes: int = 0
    host: str | None = None


@dataclass
class FaultState:
    """In-memory request counters for the stateful fault injections."""

    counters: dict[str, int] = field(default_factory=dict)

    def get(self, key: str) -> int:
        return self.counters.get(key, 0)

    def bump(self, key: str) -> int:
        value = self.get(key) + 1
        self.counters[key] = value
        return value

    def reset(self) -> None:
        self.counters.clear()

    def summary(self) -> dict[str, int]:
        return dict(sorted(self.counters.items()))


@dataclass(frozen=True)
class PlannedResponse:
    """Pure routing decision; the handler turns it into HTTP bytes."""

    status: int
    kind: str  # text | empty | static | stall | truncate
    file: str | None = None
    body: bytes | None = None
    headers: tuple[tuple[str, str], ...] = ()
    delay_seconds: float = 0.0
    truncate_after_bytes: int | None = None
    note: str = ""


def load_scenarios(path: Path = SCENARIOS_PATH) -> dict:
    """Read the versioned scenario matrix (local file, no network)."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read scenarios file {path}: {error}") from error


def load_fault_specs(
    scenarios_path: Path = SCENARIOS_PATH,
    *,
    flaky_failures: int | None = None,
    stall_seconds: float | None = None,
    drop_bytes: int | None = None,
) -> list[FaultSpec]:
    """Build the server fault rules from the scenarios' ``fault`` objects.

    Optional overrides mirror the CLI flags; without overrides the defaults
    declared in ``scenarios.json`` are used.
    """
    doc = load_scenarios(scenarios_path)
    scenarios = doc.get("scenarios")
    if not isinstance(scenarios, list):
        raise ValueError("scenarios.json has no scenarios list")
    specs: list[FaultSpec] = []
    for scenario in scenarios:
        fault = scenario.get("fault")
        if not fault:
            continue
        kind = fault.get("kind")
        if kind not in FAULT_KINDS:
            raise ValueError(
                f"scenario {scenario.get('id')}: unknown fault kind {kind!r}"
            )
        common = {"kind": kind, "scenario_id": str(scenario.get("id"))}
        if kind == "http_404":
            prefix = fault.get("path_prefix")
            if not isinstance(prefix, str) or not prefix.startswith("/"):
                raise ValueError(f"scenario {common['scenario_id']}: bad path_prefix")
            specs.append(FaultSpec(**common, path_prefix=prefix))
        elif kind == "stall":
            prefix = fault.get("path_prefix")
            if not isinstance(prefix, str) or not prefix.startswith("/"):
                raise ValueError(f"scenario {common['scenario_id']}: bad path_prefix")
            delay = (
                float(stall_seconds)
                if stall_seconds is not None
                else float(fault.get("delay_seconds", 30))
            )
            if delay <= 0:
                raise ValueError("--stall-seconds must be > 0")
            suffix = fault.get("match_suffix")
            specs.append(
                FaultSpec(
                    **common,
                    path_prefix=prefix,
                    match_suffix=suffix if isinstance(suffix, str) else None,
                    delay_seconds=delay,
                )
            )
        elif kind == "malformed_playlist":
            specs.append(FaultSpec(**common, path=fault.get("path")))
        elif kind == "transient_503":
            failures = (
                int(flaky_failures)
                if flaky_failures is not None
                else int(fault.get("failures", 3))
            )
            if failures < 0:
                raise ValueError("--flaky-failures must be >= 0")
            retry_after = int(fault.get("retry_after_seconds", 1))
            if retry_after < 0:
                raise ValueError("retry_after_seconds must be >= 0")
            specs.append(
                FaultSpec(
                    **common,
                    path=fault.get("path"),
                    failures=failures,
                    retry_after_seconds=retry_after,
                )
            )
        elif kind == "drop_once_truncated_segment":
            truncate = (
                int(drop_bytes)
                if drop_bytes is not None
                else int(fault.get("truncate_after_bytes", 4096))
            )
            if truncate < 1:
                raise ValueError("--drop-bytes must be >= 1")
            specs.append(
                FaultSpec(
                    **common,
                    path=fault.get("path"),
                    truncate_after_bytes=truncate,
                )
            )
        elif kind == "dns_nxdomain":
            specs.append(FaultSpec(**common, host=fault.get("host")))
    return specs


# --------------------------------------------------------------------------
# Pure request planning (used by serve.py and by generate.py --check so that
# the fault logic can be validated without opening a socket)
# --------------------------------------------------------------------------


def normalize_request_path(raw_path: str) -> str | None:
    """Decode-independent normalisation of a request path or ``None``.

    Rejects NUL bytes, backslashes and any ``..`` segment.  Empty and ``.``
    segments collapse; the result always starts with ``/`` and never ends
    with ``/`` unless it is the root path.
    """
    if not isinstance(raw_path, str) or not raw_path.startswith("/"):
        return None
    if "\x00" in raw_path or "\\" in raw_path:
        return None
    segments = [part for part in raw_path.split("/") if part not in ("", ".")]
    if any(part == ".." for part in segments):
        return None
    normalized = "/" + "/".join(segments)
    return normalized


def content_type_for(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    return CONTENT_TYPES.get(suffix, DEFAULT_CONTENT_TYPE)


def plan_request(
    state: FaultState,
    raw_path: str,
    method: str,
    specs: Sequence[FaultSpec],
) -> PlannedResponse:
    """Return the deterministic response plan for a request path.

    GET requests to stateful fault routes advance ``state``; HEAD requests see
    the same status without consuming a counter and never carry a body.
    Static files are resolved by the handler (``kind == "static"``).
    """
    method = method.upper()
    path = normalize_request_path(raw_path)
    if path is None:
        return PlannedResponse(
            status=400,
            kind="text",
            body=BAD_REQUEST_BODY,
            headers=(("Content-Type", "text/plain; charset=utf-8"), ("Cache-Control", "no-store")),
            note="ruta rechazada",
        )

    # S15: HTTP 404 for every path under the declared prefix.
    for spec in specs:
        if spec.kind == "http_404" and spec.path_prefix and path.startswith(spec.path_prefix):
            return PlannedResponse(
                status=404,
                kind="text",
                body=NOT_FOUND_BODY,
                headers=(
                    ("Content-Type", "text/plain; charset=utf-8"),
                    ("Cache-Control", "no-store"),
                ),
                note="404 inyectado",
            )

    # S18: first N GET requests to the playlist return 503, then 200.
    for spec in specs:
        if spec.kind == "transient_503" and path == spec.path:
            key = f"{spec.scenario_id}:flaky"
            served = state.get(key)
            if served < spec.failures:
                if method == "GET":
                    state.bump(key)
                headers = [
                    ("Content-Type", "text/plain; charset=utf-8"),
                    ("Cache-Control", "no-store"),
                    ("Retry-After", str(spec.retry_after_seconds)),
                ]
                return PlannedResponse(
                    status=503,
                    kind="text",
                    body=TRANSIENT_503_BODY,
                    headers=tuple(headers),
                    note=f"503 transitorio {served + 1}/{spec.failures}",
                )

    # S19: first GET of the target segment is cut after N bytes.
    for spec in specs:
        if spec.kind == "drop_once_truncated_segment" and path == spec.path:
            key = f"{spec.scenario_id}:drop"
            if method == "GET" and state.get(key) == 0:
                state.bump(key)
                return PlannedResponse(
                    status=200,
                    kind="truncate",
                    file=path.lstrip("/"),
                    headers=(("Content-Type", content_type_for(path)), ("Cache-Control", "no-store")),
                    truncate_after_bytes=spec.truncate_after_bytes,
                    note=f"truncado tras {spec.truncate_after_bytes} bytes",
                )

    # S16: delay every matching media segment before serving it.
    for spec in specs:
        if spec.kind == "stall" and spec.path_prefix and path.startswith(spec.path_prefix):
            suffix = spec.match_suffix
            if suffix is None or path.endswith(suffix):
                return PlannedResponse(
                    status=200,
                    kind="stall",
                    file=path.lstrip("/"),
                    delay_seconds=spec.delay_seconds,
                    note=f"stall {spec.delay_seconds:g}s",
                )

    # Everything else (including S16's playlist and S17's malformed playlist)
    # is a regular static file; the handler answers 404 if it does not exist.
    rel = path.lstrip("/")
    if not rel:
        return PlannedResponse(
            status=404,
            kind="text",
            body=NOT_FOUND_BODY,
            headers=(("Content-Type", "text/plain; charset=utf-8"), ("Cache-Control", "no-store")),
            note="directorio sin índice",
        )
    return PlannedResponse(status=200, kind="static", file=rel, note="estático")


def state_summary(state: FaultState, specs: Sequence[FaultSpec]) -> dict:
    """Human/machine readable snapshot of the stateful fault counters."""
    flaky = next((spec for spec in specs if spec.kind == "transient_503"), None)
    drop = next((spec for spec in specs if spec.kind == "drop_once_truncated_segment"), None)
    stall = next((spec for spec in specs if spec.kind == "stall"), None)
    summary: dict = {"counters": state.summary()}
    if flaky is not None:
        served = state.get(f"{flaky.scenario_id}:flaky")
        summary["flaky_503"] = {
            "path": flaky.path,
            "requests": served,
            "failures": flaky.failures,
            "remaining_failures": max(0, flaky.failures - served),
        }
    if drop is not None:
        served = state.get(f"{drop.scenario_id}:drop")
        summary["drop_once"] = {
            "path": drop.path,
            "requests": served,
            "dropped": served > 0,
            "truncate_after_bytes": drop.truncate_after_bytes,
        }
    if stall is not None:
        summary["stall_seconds"] = stall.delay_seconds
    return summary


# --------------------------------------------------------------------------
# HTTP server
# --------------------------------------------------------------------------


def resolve_static(out_root: Path, rel: str) -> Path | None:
    """Resolve ``rel`` inside ``out_root`` or return ``None`` (no traversal)."""
    if not rel or rel.startswith("/") or "\\" in rel or "\x00" in rel:
        return None
    root = out_root.resolve()
    try:
        candidate = (root / rel).resolve()
        candidate.relative_to(root)
    except (OSError, ValueError):
        return None
    if candidate == root or not candidate.is_file():
        return None
    return candidate


class FixtureRequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "TiviRustStreamsFixture/1.0"
    sys_version = ""

    # -- logging ---------------------------------------------------------
    def log_message(self, fmt: str, *args) -> None:  # noqa: A003 - stdlib API
        # All request logging is done explicitly (with status and note) by
        # _handle so the default noisy handler format is never emitted.
        return None

    def log_request(self, code="-", size="-") -> None:
        return None

    def log_error(self, fmt: str, *args) -> None:
        self.server.log("error: " + (fmt % args))

    # -- HTTP verbs ------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802 - stdlib naming
        self._handle("GET")

    def do_HEAD(self) -> None:  # noqa: N802 - stdlib naming
        self._handle("HEAD")

    def do_POST(self) -> None:  # noqa: N802 - stdlib naming
        self._handle("POST")

    def do_OPTIONS(self) -> None:  # noqa: N802 - stdlib naming
        self._method_not_allowed("OPTIONS")

    def do_PUT(self) -> None:  # noqa: N802 - stdlib naming
        self._method_not_allowed("PUT")

    def do_DELETE(self) -> None:  # noqa: N802 - stdlib naming
        self._method_not_allowed("DELETE")

    def _method_not_allowed(self, method: str, allow: str = "GET, HEAD") -> None:
        self._send_text(
            405,
            METHOD_NOT_ALLOWED_BODY,
            headers=(("Allow", allow), ("Cache-Control", "no-store")),
            head_only=(method == "HEAD"),
        )
        self.server.log(f"{method} {self._safe_target()} -> 405 (método no permitido)")

    # -- request dispatch ------------------------------------------------
    def _safe_target(self) -> str:
        try:
            return urlsplit(self.path).path
        except ValueError:
            return "<ruta inválida>"

    def _handle(self, method: str) -> None:
        try:
            parsed = urlsplit(self.path)
        except ValueError:
            self._send_text(400, BAD_REQUEST_BODY)
            self.server.log(f"{method} <ruta inválida> -> 400")
            return
        raw_path = unquote(parsed.path)
        norm = normalize_request_path(raw_path)
        if norm is None:
            self._send_text(400, BAD_REQUEST_BODY, head_only=(method == "HEAD"))
            self.server.log(f"{method} {parsed.path} -> 400 (ruta rechazada)")
            return

        if norm == "/__health":
            if method not in ("GET", "HEAD"):
                self._method_not_allowed(method, allow="GET, HEAD")
                return
            payload = self._health_payload()
            self._send_json(payload, head_only=(method == "HEAD"))
            self.server.log(f"{method} /__health -> 200")
            return
        if norm == "/__state":
            if method not in ("GET", "HEAD"):
                self._method_not_allowed(method, allow="GET, HEAD")
                return
            payload = state_summary(self.server.state, self.server.specs)
            self._send_json(payload, head_only=(method == "HEAD"))
            self.server.log(f"{method} /__state -> 200")
            return
        if norm == "/__admin/reset":
            if method != "POST":
                self._method_not_allowed(method, allow="POST")
                return
            self.server.state.reset()
            self._send_json({"ok": True, "reset": True, "counters": self.server.state.summary()})
            self.server.log(f"POST /__admin/reset -> 200 (contadores reiniciados)")
            return

        if method not in ("GET", "HEAD"):
            self._method_not_allowed(method, allow="GET, HEAD")
            return

        # Pure decision first; stateful counters advance here.  If the client
        # disappears mid-stall the request still counts as served, which keeps
        # the injection deterministic for the next run.
        plan = plan_request(self.server.state, norm, method, self.server.specs)
        status = self._execute(plan, method)
        if status is not None:
            self.server.log(f"{method} {norm} -> {status} ({plan.note})")

    def _execute(self, plan: PlannedResponse, method: str) -> int | None:
        head_only = method == "HEAD"
        if plan.kind in ("text", "empty"):
            self._send_text(plan.status, plan.body or b"", headers=plan.headers, head_only=head_only)
            return plan.status
        if plan.kind == "static":
            assert plan.file is not None
            return self._send_file(plan.file, head_only=head_only)
        if plan.kind == "stall":
            assert plan.file is not None
            if resolve_static(self.server.out_dir, plan.file) is None:
                return self._send_file(plan.file, head_only=head_only)
            if not self._wait_or_disconnect(plan.delay_seconds):
                self.server.log(f"{method} /{plan.file} -> stall interrumpido (cliente desconectado)")
                self.close_connection = True
                return None
            return self._send_file(plan.file, head_only=head_only)
        if plan.kind == "truncate":
            assert plan.file is not None
            assert plan.truncate_after_bytes is not None
            return self._send_truncated(plan.file, plan.truncate_after_bytes)
        self._send_text(500, b"500 internal fixture error\n")
        return 500

    def _health_payload(self) -> dict:
        server = self.server
        return {
            "ok": True,
            "area": "streams",
            "seed": server.seed,
            "scenarios": server.scenario_count,
            "base_url": f"http://{server.server_address[0]}:{server.server_address[1]}",
            "flaky_failures": server.flaky_failures,
            "stall_seconds": server.stall_seconds,
            "drop_bytes": server.drop_bytes,
            "endpoints": {
                "state": "/__state",
                "reset": "POST /__admin/reset",
            },
        }

    # -- low level writers ----------------------------------------------
    def _safe_write(self, data: bytes) -> bool:
        try:
            self.wfile.write(data)
            return True
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            self.close_connection = True
            return False

    def _send_text(
        self,
        status: int,
        body: bytes,
        *,
        headers: Iterable[tuple[str, str]] = (),
        head_only: bool = False,
    ) -> None:
        self.send_response(status)
        provided = {key.lower() for key, _ in headers}
        if "content-type" not in provided:
            self.send_header("Content-Type", "text/plain; charset=utf-8")
        if "cache-control" not in provided:
            self.send_header("Cache-Control", "no-store")
        for key, value in headers:
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head_only and body:
            self._safe_write(body)
            try:
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                self.close_connection = True

    def _send_json(self, payload: dict, *, status: int = 200, head_only: bool = False) -> None:
        body = (json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        self._send_text(
            status,
            body,
            headers=(("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store")),
            head_only=head_only,
        )

    @staticmethod
    def _parse_range(header: str, size: int) -> tuple[int, int] | None:
        """Parse a single ``bytes=`` range; return inclusive (start, end)."""
        if not header.startswith("bytes="):
            return None
        spec = header[len("bytes="):].strip()
        if "," in spec or "-" not in spec:
            return None
        first, _, last = spec.partition("-")
        try:
            if first == "":
                if last == "":
                    return None
                suffix = int(last)
                if suffix <= 0:
                    return None
                start = max(0, size - suffix)
                end = size - 1
            else:
                start = int(first)
                end = int(last) if last != "" else size - 1
        except ValueError:
            return None
        if start < 0 or end < start:
            return None
        if start >= size:
            return None
        return start, min(end, size - 1)

    def _send_file(self, rel: str, *, head_only: bool = False) -> int:
        path = resolve_static(self.server.out_dir, rel)
        if path is None:
            self._send_text(404, NOT_FOUND_BODY, headers=(("Cache-Control", "no-store"),), head_only=head_only)
            return 404
        try:
            size = path.stat().st_size
        except OSError:
            self._send_text(404, NOT_FOUND_BODY, headers=(("Cache-Control", "no-store"),), head_only=head_only)
            return 404
        content_type = content_type_for(path.name)
        range_header = self.headers.get("Range")
        status = 200
        start, end = 0, size - 1
        if range_header is not None:
            parsed_range = self._parse_range(range_header, size)
            if parsed_range is None:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return 416
            start, end = parsed_range
            status = 206
        length = 0 if size == 0 else end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if head_only or length == 0:
            return status
        remaining = length
        try:
            with path.open("rb") as handle:
                handle.seek(start)
                while remaining > 0:
                    chunk = handle.read(min(CHUNK_SIZE, remaining))
                    if not chunk:
                        break
                    if not self._safe_write(chunk):
                        return None
                    remaining -= len(chunk)
            try:
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                self.close_connection = True
        except OSError:
            self.close_connection = True
            return None
        return status

    def _send_truncated(self, rel: str, truncate_after: int) -> int | None:
        """S19: announce the full length, send a prefix, then close."""
        path = resolve_static(self.server.out_dir, rel)
        if path is None:
            self._send_text(404, NOT_FOUND_BODY)
            return 404
        try:
            size = path.stat().st_size
        except OSError:
            self._send_text(404, NOT_FOUND_BODY)
            return 404
        send_bytes = min(max(0, truncate_after), size)
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", content_type_for(path.name))
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            with path.open("rb") as handle:
                data = handle.read(send_bytes)
            if data and not self._safe_write(data):
                return 200
            try:
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            # Half-close the write side so a client waiting for the declared
            # Content-Length sees an unexpected EOF instead of hanging.
            try:
                self.connection.shutdown(socket.SHUT_WR)
            except OSError:
                pass
        except OSError:
            self.close_connection = True
        return 200

    def _wait_or_disconnect(self, seconds: float) -> bool:
        """Sleep up to ``seconds``; return False if the client went away."""
        deadline = time.monotonic() + max(0.0, seconds)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return True
            try:
                readable, _, _ = select.select([self.connection], [], [], remaining)
            except (OSError, ValueError):
                return False
            if not readable:
                return True
            try:
                peek = self.connection.recv(1, socket.MSG_PEEK)
            except (BlockingIOError, InterruptedError):
                continue
            except OSError:
                return False
            if peek == b"":
                return False
            # Pipelined bytes or unsupported peek: finish the delay normally.
            time.sleep(max(0.0, deadline - time.monotonic()))
            return True


class FixtureServer(ThreadingHTTPServer):
    """Loopback-only HTTP server carrying the fixture configuration."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        *,
        out_dir: Path,
        specs: Sequence[FaultSpec],
        state: FaultState,
        quiet: bool = False,
        seed: int = SEED,
        scenario_count: int = SCENARIO_COUNT,
    ) -> None:
        super().__init__(server_address, FixtureRequestHandler)
        self.out_dir = out_dir
        self.specs = tuple(specs)
        self.state = state
        self.quiet = quiet
        self.seed = seed
        self.scenario_count = scenario_count
        flaky = next((spec for spec in specs if spec.kind == "transient_503"), None)
        stall = next((spec for spec in specs if spec.kind == "stall"), None)
        drop = next((spec for spec in specs if spec.kind == "drop_once_truncated_segment"), None)
        self.flaky_failures = flaky.failures if flaky else 0
        self.stall_seconds = stall.delay_seconds if stall else 0.0
        self.drop_bytes = drop.truncate_after_bytes if drop else 0

    def log(self, message: str) -> None:
        if self.quiet:
            return
        sys.stderr.write(f"[serve] {message}\n")
        sys.stderr.flush()


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def _print_usage_banner(out_dir: Path, host: str, port: int, specs: Sequence[FaultSpec]) -> None:
    print("TiviRust · fixtures de streams (AG-009) — servidor de loopback")
    print(f"Directorio: {out_dir}")
    print(f"Base URL:   http://{host}:{port}/")
    print("Rutas de fallo inyectadas:")
    for spec in specs:
        if spec.kind == "http_404":
            print(f"  {spec.path_prefix}* -> 404")
        elif spec.kind == "stall":
            print(
                f"  {spec.path_prefix}*{spec.match_suffix or ''} -> retardo {spec.delay_seconds:g} s"
            )
        elif spec.kind == "transient_503":
            print(
                f"  GET {spec.path} -> {spec.failures}×503 (Retry-After: {spec.retry_after_seconds}) y después 200; "
                "el resto de rutas de la playlist y los segmentos son estáticos"
            )
        elif spec.kind == "drop_once_truncated_segment":
            print(
                f"  GET {spec.path} -> 1.er intento: 200 con Content-Length completo y solo "
                f"{spec.truncate_after_bytes} bytes; reintentos: 200 completo"
            )
        elif spec.kind == "malformed_playlist":
            print(f"  GET {spec.path} -> 200 con playlist malformada (archivo estático)")
        elif spec.kind == "dns_nxdomain":
            print(f"  {spec.host} -> no lo sirve este servidor; DNS reservado .invalid (escenario S20)")
    print("Control: GET /__health · GET /__state · POST /__admin/reset")
    print("Pulsa Ctrl+C para detener.", flush=True)


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    description = (
        "Servidor local de fixtures de streams (AG-009). Sirve los 26 escenarios generados en "
        "127.0.0.1 y aplica los fallos deterministas de S15-S19. Solo loopback; nunca abre red externa."
    )
    parser = argparse.ArgumentParser(
        description=description,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Ejemplos:\n"
            "  python3 tools/fixtures/streams/serve.py\n"
            "  python3 tools/fixtures/streams/serve.py --port 8766 --quiet\n"
            "  curl -i http://127.0.0.1:8765/hls/live-1080p-avc-aac/index.m3u8\n"
            "  curl -s -X POST http://127.0.0.1:8765/__admin/reset\n"
        ),
    )
    parser.add_argument(
        "--out",
        default=None,
        metavar="DIR",
        help="directorio a servir (por defecto tools/fixtures/out/streams, resuelto desde este script)",
    )
    parser.add_argument("--host", default=DEFAULT_HOST, help="solo se admite 127.0.0.1 (loopback)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="puerto TCP de loopback (por defecto 8765)")
    parser.add_argument(
        "--flaky-failures",
        type=int,
        default=None,
        metavar="N",
        help="número de 503 iniciales en S18 (por defecto, el declarado en scenarios.json: 3)",
    )
    parser.add_argument(
        "--stall-seconds",
        type=float,
        default=None,
        metavar="S",
        help="retardo de S16 en segundos (por defecto, 30)",
    )
    parser.add_argument(
        "--drop-bytes",
        type=int,
        default=None,
        metavar="N",
        help="bytes servidos en el primer intento de S19 (por defecto, 4096)",
    )
    parser.add_argument("--quiet", action="store_true", help="no registrar cada petición en stderr")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.host != DEFAULT_HOST:
        print(
            f"error: --host solo admite {DEFAULT_HOST} (loopback); no se abre ninguna interfaz externa",
            file=sys.stderr,
        )
        return 2
    if not (1 <= args.port <= 65535):
        print("error: --port debe estar entre 1 y 65535", file=sys.stderr)
        return 2
    if args.out is None:
        out_dir = DEFAULT_OUT
    else:
        out_dir = Path(args.out).expanduser()
        if not out_dir.is_absolute():
            out_dir = Path.cwd() / out_dir
    out_dir = out_dir.resolve()
    if not out_dir.is_dir():
        print(
            f"error: no existe el directorio {out_dir}; ejecuta antes "
            "python3 tools/fixtures/streams/generate.py",
            file=sys.stderr,
        )
        return 2
    try:
        specs = load_fault_specs(
            SCENARIOS_PATH,
            flaky_failures=args.flaky_failures,
            stall_seconds=args.stall_seconds,
            drop_bytes=args.drop_bytes,
        )
        scenarios_doc = load_scenarios(SCENARIOS_PATH)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    scenario_count = len(scenarios_doc.get("scenarios", []))
    seed = int(scenarios_doc.get("seed", SEED))
    if not (out_dir / "manifest.json").is_file():
        print(
            f"aviso: {out_dir} no contiene manifest.json; se sirve el directorio tal cual "
            "(¿falta generate.py o es un directorio de recetas largas?)",
            file=sys.stderr,
        )
    state = FaultState()
    try:
        server = FixtureServer(
            (args.host, args.port),
            out_dir=out_dir,
            specs=specs,
            state=state,
            quiet=args.quiet,
            seed=seed,
            scenario_count=scenario_count,
        )
    except OSError as error:
        print(
            f"error: no se pudo abrir http://{args.host}:{args.port}/ ({error}); "
            "¿está el puerto ocupado? Prueba --port OTRO",
            file=sys.stderr,
        )
        return 2
    _print_usage_banner(out_dir, args.host, args.port, specs)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
