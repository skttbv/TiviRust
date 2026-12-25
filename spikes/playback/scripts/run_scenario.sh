#!/usr/bin/env bash
# TiviRust · spike de reproducción Media3 — ejecuta UN escenario en el emulador asignado
# (por defecto emulator-5556), limpia logcat, lanza `am start -W`, espera el `summary`
# y recoge la evidencia JSONL (logcat + fichero interno vía run-as) en un directorio.
#
# Uso:
#   spikes/playback/scripts/run_scenario.sh \
#     --scenario S09 \
#     --url http://127.0.0.1:8765/vod/movie-1080p-avc-aac-movtext.mp4 \
#     --duration-ms 20000 --out local/wave2-playback/media3-notes/smoke/smoke-S09
#
# Opciones: --loop true|false, --run-id ID, --audio-lang spa, --text-lang spa,
# --text-enabled true|false, --heartbeat-ms N, --notes TEXTO, --subtitle-url URL,
# --screenshot-at SEGUNDOS, --server-dir DIR (arranca/para serve.py de loopback),
# --no-reverse, --no-force-stop, --serial SERIAL, --wait-grace SEGUNDOS.
#
# Requiere: adb con el emulador conectado, bash, curl y python3 (para el resumen local).
# No instala el APK ni arranca el servidor salvo que se pase --server-dir.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SPIKE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(cd "$SPIKE_DIR/../.." && pwd)"
LOCAL_DIR="${TIVIRUST_W2_LOCAL:-$REPO_ROOT/local/wave2-playback}"

ADB="${ADB:-adb}"
SERIAL="${SERIAL:-emulator-5556}"
PKG="${PKG:-org.tivirust.spike.playback}"
ACTIVITY="${ACTIVITY:-$PKG/.PlaybackActivity}"
PORT="${PORT:-8765}"

SCENARIO=""
URL=""
DURATION_MS=""
LOOP=""
RUN_ID=""
AUDIO_LANG=""
TEXT_LANG=""
TEXT_ENABLED=""
HEARTBEAT_MS=""
NOTES=""
SUBTITLE_URL=""
OUT_DIR=""
SCREENSHOT_AT=""
SERVER_DIR=""
DO_REVERSE=1
FORCE_STOP=1
WAIT_GRACE=20

usage() {
  sed -n '2,22p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

while [ $# -gt 0 ]; do
  case "$1" in
    --scenario) SCENARIO="${2:-}"; shift 2 ;;
    --url) URL="${2:-}"; shift 2 ;;
    --duration-ms) DURATION_MS="${2:-}"; shift 2 ;;
    --loop) LOOP="${2:-}"; shift 2 ;;
    --run-id) RUN_ID="${2:-}"; shift 2 ;;
    --audio-lang) AUDIO_LANG="${2:-}"; shift 2 ;;
    --text-lang) TEXT_LANG="${2:-}"; shift 2 ;;
    --text-enabled) TEXT_ENABLED="${2:-}"; shift 2 ;;
    --heartbeat-ms) HEARTBEAT_MS="${2:-}"; shift 2 ;;
    --notes) NOTES="${2:-}"; shift 2 ;;
    --subtitle-url) SUBTITLE_URL="${2:-}"; shift 2 ;;
    --out) OUT_DIR="${2:-}"; shift 2 ;;
    --screenshot-at) SCREENSHOT_AT="${2:-}"; shift 2 ;;
    --server-dir) SERVER_DIR="${2:-}"; shift 2 ;;
    --no-reverse) DO_REVERSE=0; shift ;;
    --no-force-stop) FORCE_STOP=0; shift ;;
    --serial) SERIAL="${2:-}"; shift 2 ;;
    --wait-grace) WAIT_GRACE="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Opción desconocida: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [ -z "$SCENARIO" ] || [ -z "$URL" ]; then
  echo "ERROR: --scenario y --url son obligatorios" >&2
  usage >&2
  exit 2
fi
DURATION_MS="${DURATION_MS:-30000}"
LOOP="${LOOP:-false}"
RUN_ID="${RUN_ID:-run-${SCENARIO}-$(date -u +%Y%m%dT%H%M%SZ)}"
OUT_DIR="${OUT_DIR:-$LOCAL_DIR/script-out/$RUN_ID}"

# --- adb y SDK -----------------------------------------------------------------
if ! command -v "$ADB" >/dev/null 2>&1; then
  for candidate in "${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools/adb" \
                   "$HOME/Library/Android/sdk/platform-tools/adb"; do
    if [ -x "$candidate" ]; then ADB="$candidate"; break; fi
  done
fi
if ! command -v "$ADB" >/dev/null 2>&1; then
  echo "ERROR: no se encuentra adb (exporta ANDROID_HOME o ADB=/ruta/adb)" >&2
  exit 1
fi
if ! "$ADB" -s "$SERIAL" get-state 2>/dev/null | grep -q '^device$'; then
  echo "ERROR: el dispositivo $SERIAL no está disponible (adb -s $SERIAL get-state)" >&2
  exit 1
fi

mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd)"

# --- limpieza al salir ---------------------------------------------------------
SERVER_PID=""
SHOT_PID=""
cleanup() {
  if [ -n "$SHOT_PID" ]; then wait "$SHOT_PID" 2>/dev/null || true; fi
  if [ -n "$SERVER_PID" ]; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT

# --- servidor de loopback opcional (propio, se para al terminar) ----------------
if [ -n "$SERVER_DIR" ]; then
  if [ ! -d "$SERVER_DIR" ]; then
    echo "ERROR: --server-dir no existe: $SERVER_DIR" >&2
    exit 1
  fi
  SERVER_DIR="$(cd "$SERVER_DIR" && pwd)"
  if curl -fsS --max-time 2 "http://127.0.0.1:$PORT/__health" >/dev/null 2>&1; then
    echo "ERROR: el puerto $PORT ya está ocupado; no arranco otro serve.py" >&2
    exit 1
  fi
  python3 "$REPO_ROOT/tools/fixtures/streams/serve.py" --out "$SERVER_DIR" --port "$PORT" --quiet \
    >"$OUT_DIR/serve.log" 2>&1 &
  SERVER_PID=$!
  ready=0
  for _ in $(seq 1 40); do
    if curl -fsS --max-time 1 "http://127.0.0.1:$PORT/__health" >/dev/null 2>&1; then ready=1; break; fi
    sleep 0.25
  done
  if [ "$ready" -ne 1 ]; then
    echo "ERROR: serve.py no arrancó en el puerto $PORT; log: $OUT_DIR/serve.log" >&2
    cat "$OUT_DIR/serve.log" >&2 || true
    exit 1
  fi
elif ! echo "$URL" | grep -q '\.invalid'; then
  if ! curl -fsS --max-time 2 "http://127.0.0.1:$PORT/__health" >/dev/null 2>&1; then
    echo "AVISO: http://127.0.0.1:$PORT/__health no responde; ¿está corriendo serve.py?" >&2
  fi
fi

# --- adb reverse + pantalla despierta -------------------------------------------
if [ "$DO_REVERSE" -eq 1 ]; then
  "$ADB" -s "$SERIAL" reverse "tcp:$PORT" "tcp:$PORT" >/dev/null
  if ! "$ADB" -s "$SERIAL" reverse --list 2>/dev/null | grep -q "tcp:$PORT tcp:$PORT"; then
    echo "ERROR: adb reverse tcp:$PORT tcp:$PORT no aparece en reverse --list" >&2
    exit 1
  fi
fi
"$ADB" -s "$SERIAL" reverse --list > "$OUT_DIR/reverse.txt" 2>&1 || true
"$ADB" -s "$SERIAL" shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true
"$ADB" -s "$SERIAL" shell wm dismiss-keyguard >/dev/null 2>&1 || true

# --- logcat limpio y app reiniciada ---------------------------------------------
"$ADB" -s "$SERIAL" logcat -c
if [ "$FORCE_STOP" -eq 1 ]; then
  "$ADB" -s "$SERIAL" shell am force-stop "$PKG" >/dev/null 2>&1 || true
  sleep 0.3
fi

# --- am start -W con el contrato de extras --------------------------------------
shell_quote() {
  printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"
}

AM_CMD="am start -W -n $(shell_quote "$ACTIVITY") --es scenario $(shell_quote "$SCENARIO") --es url $(shell_quote "$URL") --es run_id $(shell_quote "$RUN_ID") --el duration_ms $(shell_quote "$DURATION_MS") --ez loop $(shell_quote "$LOOP")"
if [ -n "$AUDIO_LANG" ]; then AM_CMD="$AM_CMD --es audio_lang $(shell_quote "$AUDIO_LANG")"; fi
if [ -n "$TEXT_LANG" ]; then AM_CMD="$AM_CMD --es text_lang $(shell_quote "$TEXT_LANG")"; fi
if [ -n "$TEXT_ENABLED" ]; then AM_CMD="$AM_CMD --ez text_enabled $(shell_quote "$TEXT_ENABLED")"; fi
if [ -n "$HEARTBEAT_MS" ]; then AM_CMD="$AM_CMD --el heartbeat_ms $(shell_quote "$HEARTBEAT_MS")"; fi
if [ -n "$NOTES" ]; then AM_CMD="$AM_CMD --es notes $(shell_quote "$NOTES")"; fi
if [ -n "$SUBTITLE_URL" ]; then AM_CMD="$AM_CMD --es subtitle_url $(shell_quote "$SUBTITLE_URL")"; fi

{
  echo "scenario=$SCENARIO"
  echo "url=$URL"
  echo "run_id=$RUN_ID"
  echo "duration_ms=$DURATION_MS"
  echo "loop=$LOOP"
  echo "audio_lang=$AUDIO_LANG"
  echo "text_lang=$TEXT_LANG"
  echo "text_enabled=$TEXT_ENABLED"
  echo "heartbeat_ms=$HEARTBEAT_MS"
  echo "subtitle_url=$SUBTITLE_URL"
  echo "serial=$SERIAL"
  echo "package=$PKG"
  echo "activity=$ACTIVITY"
  echo "adb_command=$ADB -s $SERIAL shell $AM_CMD"
  echo "started_at_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$OUT_DIR/command.txt"

"$ADB" -s "$SERIAL" shell "$AM_CMD" > "$OUT_DIR/am_start.txt" 2>&1 || true

# --- captura opcional a los N segundos del lanzamiento --------------------------
if [ -n "$SCREENSHOT_AT" ]; then
  (
    sleep "$SCREENSHOT_AT"
    "$ADB" -s "$SERIAL" exec-out screencap -p > "$OUT_DIR/screenshot.png" 2>/dev/null || true
  ) &
  SHOT_PID=$!
fi

# --- esperar el summary por logcat ---------------------------------------------
DEADLINE=$(( $(date +%s) + DURATION_MS / 1000 + WAIT_GRACE ))
summary_seen=0
while [ "$(date +%s)" -le "$DEADLINE" ]; do
  if "$ADB" -s "$SERIAL" logcat -d -s TiviRustPlayback:I 2>/dev/null \
      | grep -F 'TIVIRUST_EVIDENCE ' \
      | grep -F "\"run_id\":\"$RUN_ID\"" \
      | grep -F '"event":"summary"' >/dev/null 2>&1; then
    summary_seen=1
    break
  fi
  sleep 1
done
sleep 1

# --- recogida -------------------------------------------------------------------
"$ADB" -s "$SERIAL" logcat -d -v threadtime -s TiviRustPlayback:I > "$OUT_DIR/logcat.txt" 2>/dev/null || true
grep -F 'TIVIRUST_EVIDENCE ' "$OUT_DIR/logcat.txt" 2>/dev/null \
  | sed 's/^.*TIVIRUST_EVIDENCE //' > "$OUT_DIR/raw.jsonl" || true

if "$ADB" -s "$SERIAL" exec-out run-as "$PKG" cat "files/runs/$RUN_ID.jsonl" \
    > "$OUT_DIR/app_files.jsonl" 2>"$OUT_DIR/run-as.err"; then
  :
else
  rm -f "$OUT_DIR/app_files.jsonl"
fi
if "$ADB" -s "$SERIAL" exec-out run-as "$PKG" cat "files/runs/$RUN_ID.summary.json" \
    > "$OUT_DIR/summary.json" 2>/dev/null; then
  :
else
  rm -f "$OUT_DIR/summary.json"
fi

if [ -n "$SHOT_PID" ]; then
  wait "$SHOT_PID" 2>/dev/null || true
  SHOT_PID=""
fi

# --- resumen local (python3) ----------------------------------------------------
python3 - "$OUT_DIR" "$SCENARIO" "$RUN_ID" "$summary_seen" <<'PY'
import json
import pathlib
import sys

out = pathlib.Path(sys.argv[1])
scenario = sys.argv[2]
run_id = sys.argv[3]
summary_seen = sys.argv[4] == "1"

def load_jsonl(name):
    events, bad = [], 0
    path = out / name
    if not path.exists():
        return events, bad
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            bad += 1
    return events, bad

raw_events, raw_bad = load_jsonl("raw.jsonl")
app_events, app_bad = load_jsonl("app_files.jsonl")
summary = next((e for e in reversed(raw_events) if e.get("event") == "summary"), None)
if summary is None:
    summary = next((e for e in reversed(app_events) if e.get("event") == "summary"), None)
if summary is None:
    summary_path = out / "summary.json"
    if summary_path.exists() and summary_path.stat().st_size > 0:
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except Exception:
            summary = None
if summary is not None:
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

result = {
    "scenario": scenario,
    "run_id": run_id,
    "summary_seen_in_logcat": summary_seen,
    "raw_event_count": len(raw_events),
    "raw_bad_lines": raw_bad,
    "app_file_event_count": len(app_events),
    "app_file_bad_lines": app_bad,
    "has_summary": summary is not None,
    "screenshot": (out / "screenshot.png").exists() and (out / "screenshot.png").stat().st_size > 0,
    "raw_matches_app_file_count": len(raw_events) == len(app_events) if app_events else None,
    "result": summary.get("result") if summary else None,
    "end_reason": summary.get("end_reason") if summary else None,
    "startup_ms": summary.get("startup_ms") if summary else None,
    "time_to_first_frame_ms": summary.get("time_to_first_frame_ms") if summary else None,
    "dropped_frames": summary.get("dropped_frames") if summary else None,
    "loops": summary.get("loops") if summary else None,
    "load_error_count": summary.get("load_error_count") if summary else None,
    "max_position_ms": summary.get("max_position_ms") if summary else None,
    "state": summary.get("state") if summary else None,
}
(out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
sys.exit(0 if summary is not None else 3)
PY
