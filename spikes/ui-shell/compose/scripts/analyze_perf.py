#!/usr/bin/env python3
"""Aggregate the PerfProbe lines emitted by the prototype (tag TiviRustSpike).

Input: one or more `adb logcat -v time -s TiviRustSpike:I` dumps.
Each line looks like:
  ... I TiviRustSpike: perf key=DPAD_DOWN target=cell_4_57 inputAgeMs=1 frameDelayMs=12 frameLatencyMs=13 ...
Phase markers come from `log -p i -t TiviRustSpike "PHASE <name>"`.

Metrics:
  frameLatencyMs = key event timestamp -> first Choreographer frame callback on the main thread
                   (approximates input -> first frame; excludes display scan-out).
  frameDelayMs   = frameLatencyMs - inputAgeMs (dispatch -> first frame callback).
  inputAgeMs     = event timestamp -> dispatch inside the app (injected on the emulator; not remote latency).
Nothing here is measured on a physical TV or remote.
"""
import re
import sys
import statistics
from pathlib import Path

PERF_RE = re.compile(
    r"perf key=(\S+) target=(\S+) inputAgeMs=(\d+) frameDelayMs=(\d+) frameLatencyMs=(\d+)"
)
PHASE_RE = re.compile(r"PHASE (\S+)")
ONCREATE_RE = re.compile(r"app onCreate genMs=(\d+) totalInitMs=(\d+) channels=(\d+) programs=(\d+) .*anchorMs=(\d+)")
SEARCH_RE = re.compile(r"search query=(\d+) chars channels=(\d+) programs=(\d+)")


def pct(sorted_vals, p):
    """Nearest-rank percentile (p in 0..100)."""
    if not sorted_vals:
        return None
    k = max(0, min(len(sorted_vals) - 1, int((p / 100.0) * len(sorted_vals) + 0.999999) - 1))
    return sorted_vals[k]


def summarize(values):
    if not values:
        return "n=0"
    s = sorted(values)
    return (
        f"n={len(s)} min={s[0]} p50={statistics.median(s):.0f} p95={pct(s, 95)} max={s[-1]} "
        f"mean={statistics.mean(s):.1f}"
    )


def main():
    files = sys.argv[1:]
    if not files:
        print("usage: analyze_perf.py <logcat-file> [...]", file=sys.stderr)
        return 2
    phase = "(no phase)"
    phases = {}
    all_lat, all_delay, all_age = [], [], []
    by_key = {}
    onCreate = []
    searches = []
    for name in files:
        p = Path(name)
        if not p.exists():
            continue
        for line in p.read_text(errors="replace").splitlines():
            m = PHASE_RE.search(line)
            if m:
                phase = m.group(1)
                phases.setdefault(phase, {"lat": [], "delay": [], "age": [], "keys": {}})
                continue
            m = PERF_RE.search(line)
            if m:
                key, target, age, delay, lat = m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), int(m.group(5))
                phases.setdefault(phase, {"lat": [], "delay": [], "age": [], "keys": {}})
                phases[phase]["lat"].append(lat)
                phases[phase]["delay"].append(delay)
                phases[phase]["age"].append(age)
                phases[phase]["keys"][key] = phases[phase]["keys"].get(key, 0) + 1
                all_lat.append(lat)
                all_delay.append(delay)
                all_age.append(age)
                by_key.setdefault(key, []).append(lat)
                continue
            m = ONCREATE_RE.search(line)
            if m:
                onCreate.append(m.groups())
                continue
            m = SEARCH_RE.search(line)
            if m:
                searches.append(m.groups())

    print("PerfProbe — latencia event→primer frame (Choreographer), emulator-5554; NO incluye scan-out ni TV real")
    print("=" * 100)
    print("Fuentes:" + "".join(f"\n  - {f}" for f in files))
    print()
    print("frameLatencyMs (event timestamp → primer callback de Choreographer en el hilo principal)")
    print(f"  TODAS: {summarize(all_lat)}")
    print(f"  frameDelayMs (dispatch → frame): {summarize(all_delay)}")
    print(f"  inputAgeMs (timestamp → dispatch): {summarize(all_age)}")
    print()
    print("Por fase (frameLatencyMs):")
    print(f"  {'fase':<16} {'n':>4}  {'p50':>5}  {'p95':>5}  {'max':>5}  {'media':>6}  teclas")
    for name, d in phases.items():
        s = sorted(d["lat"])
        if not s:
            print(f"  {name:<16} {'0':>4}")
            continue
        keys = " ".join(f"{k}={v}" for k, v in sorted(d["keys"].items()))
        print(
            f"  {name:<16} {len(s):>4}  {statistics.median(s):>5.0f}  {pct(s, 95):>5}  {s[-1]:>5}  {statistics.mean(s):>6.1f}  {keys}"
        )
    print()
    print("Por tecla (frameLatencyMs, todas las fases):")
    for k, vals in sorted(by_key.items()):
        print(f"  {k:<10} {summarize(vals)}")
    print()
    print("OnCreate (generación de datos sintéticos):")
    for g in onCreate:
        print(f"  genMs={g[0]} totalInitMs={g[1]} channels={g[2]} programs={g[3]} anchorMs={g[4]}")
    if searches:
        print()
        print("Búsquedas observadas (query chars, canales, programas):")
        for g in searches:
            print(f"  query={g[0]} chars → channels={g[1]} programs={g[2]}")
    print()
    print("Límites: valores cuantizados por vsync del emulador; incluye dispatch de entrada inyectada por adb;")
    print("no mide latencia de mando físico, ni tiempo de scan-out/pantalla, ni TV real. Ver README.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
