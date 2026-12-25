#!/usr/bin/env python3
"""TiviRust · spike de reproducción Media3 — runner de referencia básico.

Ejecuta en serie un subconjunto (o todos) de escenarios de `scenarios.json` sobre el
emulador asignado, llamando a `run_scenario.sh` para cada uno, y agrega los summaries en
`matrix-results.json`. No sustituye al runner de la sesión (runner-metrics): es una
herramienta de conveniencia reproducible y un ejemplo mínimo de orquestación.

Uso (desde la raíz del repo):
  python3 spikes/playback/scripts/run_matrix.py \
    --ids S01,S09,S15 \
    --fixtures-dir tools/fixtures/out/streams \
    --out local/wave2-playback/media3-notes/matrix-demo \
    --server-dir tools/fixtures/out/streams \
    --screenshot-at 3

Opciones:
  --ids S01,S09,S15   escenarios a ejecutar (o --all)
  --all               todos los escenarios de scenarios.json (26)
  --fixtures-dir DIR  directorio con scenarios.json (defecto: tools/fixtures/out/streams)
  --out DIR           directorio de salida (defecto: local/wave2-playback/media3-notes/matrix-demo)
  --serial SERIAL     emulador (defecto: emulator-5556)
  --port PORT         puerto de loopback (defecto: 8765)
  --server-dir DIR    arranca/para serve.py con este --out (si no, usa el servidor ya activo)
  --screenshot-at S   segundos tras el lanzamiento para captura (opcional)
  --attach-sidecars   pasa --subtitle-url para sidecars WebVTT/SRT declarados (p. ej. S10)
  --wait-grace S      segundos extra de espera por summary (defecto: 20)

Duraciones (tope del harness), según el runbook de la sesión:
  VOD jugable: max(20000, (clip_s + 15) * 1000)
  live:        clip_s * 1000 + 10000
  S15/S17/S20: 30000 · S16: 75000 · S18/S19: 60000
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]


def utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def health_ok(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/__health", timeout=1.5) as response:
            return response.status == 200
    except Exception:
        return False


def reset_faults(port: int) -> bool:
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/__admin/reset", method="POST", data=b""
        )
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status == 200
    except Exception:
        return False


def duration_for(scenario: dict) -> int:
    sid = scenario["id"]
    if sid == "S16":
        return 75_000
    if sid in ("S18", "S19"):
        return 60_000
    if scenario.get("expected") == "error":
        return 30_000
    clip = int(scenario.get("duration_seconds") or 0)
    if scenario.get("live"):
        return clip * 1000 + 10_000
    return max(20_000, (clip + 15) * 1000)


def sidecar_url(scenario: dict, port: int) -> str | None:
    """Primer sidecar WebVTT/SRT declarado en el escenario (extensión subtitle_url)."""
    subs = scenario.get("subtitles") or []
    ordered = sorted(subs, key=lambda s: 0 if s.get("type") == "webvtt" else 1)
    for sub in ordered:
        if sub.get("delivery") != "sidecar":
            continue
        path = sub.get("path")
        if path:
            return f"http://127.0.0.1:{port}/{path.lstrip('/')}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Runner de referencia de la spike Media3")
    parser.add_argument("--ids", default="", help="IDs separados por comas (p. ej. S01,S09,S15)")
    parser.add_argument("--all", action="store_true", help="todos los escenarios de scenarios.json")
    parser.add_argument(
        "--fixtures-dir",
        default=str(REPO_ROOT / "tools/fixtures/out/streams"),
        help="directorio con scenarios.json y los medios",
    )
    parser.add_argument(
        "--out",
        default=str(REPO_ROOT / "local/wave2-playback/media3-notes/matrix-demo"),
        help="directorio de salida",
    )
    parser.add_argument("--serial", default="emulator-5556")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--server-dir", default="", help="arranca/para serve.py con este --out")
    parser.add_argument("--screenshot-at", type=float, default=None)
    parser.add_argument("--attach-sidecars", action="store_true")
    parser.add_argument("--wait-grace", type=int, default=20)
    args = parser.parse_args()

    if not args.ids and not args.all:
        parser.error("indica --ids S01,S09,... o --all")

    fixtures_dir = pathlib.Path(args.fixtures_dir).expanduser().resolve()
    scenarios_path = fixtures_dir / "scenarios.json"
    if not scenarios_path.exists():
        print(f"ERROR: no existe {scenarios_path}", file=sys.stderr)
        return 2
    scenarios = json.loads(scenarios_path.read_text(encoding="utf-8"))["scenarios"]
    by_id = {scenario["id"]: scenario for scenario in scenarios}

    if args.all:
        selected = [scenario["id"] for scenario in scenarios]
    else:
        selected = [part.strip() for part in args.ids.split(",") if part.strip()]
    unknown = [sid for sid in selected if sid not in by_id]
    if unknown:
        print(f"ERROR: escenarios desconocidos: {', '.join(unknown)}", file=sys.stderr)
        return 2

    out_dir = pathlib.Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    run_scenario = SCRIPT_DIR / "run_scenario.sh"

    server_process: subprocess.Popen | None = None
    server_log = None
    try:
        if args.server_dir:
            server_dir = pathlib.Path(args.server_dir).expanduser().resolve()
            if not server_dir.is_dir():
                print(f"ERROR: --server-dir no existe: {server_dir}", file=sys.stderr)
                return 2
            if health_ok(args.port):
                print(f"ERROR: el puerto {args.port} ya está ocupado; no arranco otro serve.py", file=sys.stderr)
                return 2
            server_log_path = out_dir / "serve.log"
            server_log = open(server_log_path, "w", encoding="utf-8")
            server_process = subprocess.Popen(
                [
                    sys.executable,
                    str(REPO_ROOT / "tools/fixtures/streams/serve.py"),
                    "--out",
                    str(server_dir),
                    "--port",
                    str(args.port),
                    "--quiet",
                ],
                stdout=server_log,
                stderr=subprocess.STDOUT,
            )
            ready = False
            for _ in range(60):
                if health_ok(args.port):
                    ready = True
                    break
                time.sleep(0.25)
            if not ready:
                print(f"ERROR: serve.py no arrancó en :{args.port}", file=sys.stderr)
                return 2
        elif not health_ok(args.port):
            print(
                f"AVISO: no hay servidor en http://127.0.0.1:{args.port}/__health "
                "(pasa --server-dir o arranca serve.py); los escenarios de loopback fallarán",
                file=sys.stderr,
            )

        runs = []
        for index, sid in enumerate(selected):
            scenario = by_id[sid]
            run_id = f"matrix-{sid}-{utc_stamp()}-{index:02d}"
            run_out = out_dir / run_id
            run_out.mkdir(parents=True, exist_ok=True)
            url = scenario["url"]
            if f":{args.port}/" not in url and url.startswith("http://127.0.0.1:8765/"):
                url = url.replace("http://127.0.0.1:8765/", f"http://127.0.0.1:{args.port}/", 1)
            duration_ms = duration_for(scenario)
            if sid in ("S18", "S19"):
                ok = reset_faults(args.port)
                (run_out / "admin-reset.txt").write_text(
                    f"POST /__admin/reset -> {'200' if ok else 'fallo'}\n", encoding="utf-8"
                )
            command = [
                str(run_scenario),
                "--scenario", sid,
                "--url", url,
                "--duration-ms", str(duration_ms),
                "--run-id", run_id,
                "--out", str(run_out),
                "--serial", args.serial,
                "--wait-grace", str(args.wait_grace),
            ]
            if args.screenshot_at is not None:
                command += ["--screenshot-at", str(args.screenshot_at)]
            if args.attach_sidecars:
                sub = sidecar_url(scenario, args.port)
                if sub:
                    command += ["--subtitle-url", sub]

            print(f"[{index + 1}/{len(selected)}] {sid} duration_ms={duration_ms} run_id={run_id}", flush=True)
            proc = subprocess.run(command, capture_output=True, text=True)
            (run_out / "console.txt").write_text(
                (proc.stdout or "") + (proc.stderr or ""), encoding="utf-8"
            )
            result_path = run_out / "result.json"
            result = {}
            if result_path.exists():
                try:
                    result = json.loads(result_path.read_text(encoding="utf-8"))
                except Exception:
                    result = {}
            summary_path = run_out / "summary.json"
            summary = {}
            if summary_path.exists():
                try:
                    summary = json.loads(summary_path.read_text(encoding="utf-8"))
                except Exception:
                    summary = {}

            entry = {
                "id": sid,
                "run_id": run_id,
                "url": url,
                "duration_ms": duration_ms,
                "returncode": proc.returncode,
                "summary_seen_in_logcat": result.get("summary_seen_in_logcat"),
                "has_summary": result.get("has_summary", False),
                "result": summary.get("result"),
                "end_reason": summary.get("end_reason"),
                "state": summary.get("state"),
                "startup_ms": summary.get("startup_ms"),
                "time_to_first_frame_ms": summary.get("time_to_first_frame_ms"),
                "dropped_frames": summary.get("dropped_frames"),
                "loops": summary.get("loops"),
                "max_position_ms": summary.get("max_position_ms"),
                "playback_ended": summary.get("playback_ended"),
                "ended_naturally": summary.get("ended_naturally"),
                "load_error_count": summary.get("load_error_count"),
                "retries": summary.get("retries"),
                "error": summary.get("error"),
                "run_dir": str(run_out),
                "screenshot": str(run_out / "screenshot.png") if (run_out / "screenshot.png").exists() else None,
            }
            runs.append(entry)
            print(
                f"    -> result={entry['result']} end_reason={entry['end_reason']} "
                f"startup={entry['startup_ms']} dropped={entry['dropped_frames']} "
                f"loads={entry['load_error_count']} retries={entry['retries']}",
                flush=True,
            )

        counts: dict[str, int] = {}
        for entry in runs:
            key = str(entry["result"] or "NO_SUMMARY")
            counts[key] = counts.get(key, 0) + 1
        payload = {
            "schema": "tivirust.playback.matrix.v1",
            "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "fixtures_dir": str(fixtures_dir),
            "port": args.port,
            "serial": args.serial,
            "scenarios": selected,
            "counts": counts,
            "runs": runs,
        }
        results_path = out_dir / "matrix-results.json"
        results_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Escrito {results_path} ({len(runs)} ejecuciones; counts={counts})")
        return 0 if all(entry["has_summary"] for entry in runs) else 1
    finally:
        if server_process is not None:
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
            except Exception:
                server_process.kill()
        if server_log is not None:
            server_log.close()


if __name__ == "__main__":
    sys.exit(main())
