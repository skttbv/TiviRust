#!/usr/bin/env bash
# Real measurements of the Compose for TV spike on emulator-5554 (Android 15, arm64-v8a, 1920x1080 @ 320 dpi).
# Everything here was ACTUALLY executed on the emulator; no number is fabricated. No TV hardware.
# Usage: scripts/measure.sh   (after scripts/build.sh && scripts/install.sh; app must be installed)
# `set -e` is deliberately not global: some informational `dumpsys | grep | head` pipelines can
# return non-zero (e.g. SIGPIPE) without meaning a failed measurement. Instead the analyze step and
# the presence of every required artifact are validated at the end, and the script exits non-zero
# if any of them failed or is missing.
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SPIKE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ROOT="$(git -C "$SPIKE_DIR" rev-parse --show-toplevel)"
EVIDENCE="${TIVIRUST_EVIDENCE_DIR:-$ROOT/local/wave2-ui/evidence}"
SHOTS="$EVIDENCE/screenshots"
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
ADB="${ADB:-$ANDROID_HOME/platform-tools/adb}"
SERIAL="${ANDROID_SERIAL:-emulator-5554}"
PKG="org.tivirust.spike.guide"
ACT="$PKG/.MainActivity"
TAG="TiviRustSpike"
LOG="$EVIDENCE/measure-run.txt"

if [ "$SERIAL" != "emulator-5554" ]; then
  echo "Refusing serial '$SERIAL': measurements are only valid on emulator-5554." >&2
  exit 2
fi
mkdir -p "$SHOTS"
: > "$LOG"
log() { echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG"; }
adbs() { "$ADB" -s "$SERIAL" "$@"; }
key() { adbs shell input keyevent "$1" >/dev/null 2>&1; sleep "${2:-0.32}"; }
rep() { local k="$1" n="$2" d="${3:-0.26}"; local i; for ((i=0;i<n;i++)); do adbs shell input keyevent "$k" >/dev/null 2>&1; sleep "$d"; done; }
shot() { adbs exec-out screencap -p > "$SHOTS/$1" 2>/dev/null; log "screenshot $1"; }
mark() { adbs shell log -p i -t "$TAG" "PHASE $1" >/dev/null 2>&1; sleep 0.25; }
dump_tag() { adbs logcat -d -v time -s "$TAG:I" > "$EVIDENCE/$1" 2>/dev/null; }

if ! adbs get-state 2>/dev/null | grep -q device; then
  echo "emulator-5554 is not available/ready." >&2
  exit 2
fi
log "measurement start; device=$(adbs shell getprop ro.product.model | tr -d '\r') android=$(adbs shell getprop ro.build.version.release | tr -d '\r') sdk=$(adbs shell getprop ro.build.version.sdk | tr -d '\r') abi=$(adbs shell getprop ro.product.cpu.abi | tr -d '\r')"

# ---------------------------------------------------------------- device / build info
{
  echo "== device (emulator, NOT a TV) =="
  date -u +%Y-%m-%dT%H:%M:%SZ
  echo "-- adb devices --"
  "$ADB" devices -l
  echo "-- getprop --"
  for p in ro.product.manufacturer ro.product.model ro.product.device ro.product.name ro.build.version.release ro.build.version.sdk ro.build.version.codename ro.build.version.security_patch ro.build.type ro.build.tags ro.build.fingerprint ro.product.cpu.abi ro.product.cpu.abilist ro.build.characteristics ro.kernel.qemu ro.boot.qemu; do
    echo "$p=$(adbs shell getprop "$p" | tr -d '\r')"
  done
  echo "-- wm size --"; adbs shell wm size
  echo "-- wm density --"; adbs shell wm density
  echo "-- display --"; adbs shell dumpsys display 2>/dev/null | grep -E 'mBaseDisplayInfo|DisplayDeviceInfo|real [0-9]+x[0-9]+' | head -6
  echo "-- font/animator scales --"
  echo "font_scale=$(adbs shell settings get system font_scale | tr -d '\r')"
  echo "animator_duration_scale=$(adbs shell settings get global animator_duration_scale | tr -d '\r')"
  echo "-- installed package (before measurement) --"
  adbs shell dumpsys package "$PKG" | grep -E 'versionCode=|versionName=|firstInstallTime=|lastUpdateTime=|codePath=|primaryCpuAbi=' | head -8
  echo "-- prototype git/build --"
  echo "git_branch=$(git -C "$ROOT" rev-parse --abbrev-ref HEAD)"
  echo "git_head=$(git -C "$ROOT" rev-parse HEAD)"
  echo "apk_sha256=$(shasum -a 256 "$ROOT/local/wave2-ui/compose/tivirust-guide-spike-debug.apk" 2>/dev/null | awk '{print $1}')"
  echo "apk_bytes=$(wc -c < "$ROOT/local/wave2-ui/compose/tivirust-guide-spike-debug.apk" 2>/dev/null | tr -d ' ')"
  echo "reference_app_installed=$(adbs shell pm list packages ar.tvplayer.tv | tr -d '\r')"
  echo "reference_app_running=$(adbs shell pidof ar.tvplayer.tv | tr -d '\r')"
} > "$EVIDENCE/device-info.txt" 2>&1
log "device-info.txt written"

# ---------------------------------------------------------------- cold launch (#1, after fresh install)
mark "launch_cold"
log "cold launch #1"
{ echo "== cold launch #1: force-stop + am start -W $(date -u +%Y-%m-%dT%H:%M:%SZ) =="; } > "$EVIDENCE/launch-cold.txt"
adbs shell am force-stop "$PKG" >/dev/null 2>&1
adbs shell input keyevent 3 >/dev/null 2>&1
sleep 2
adbs logcat -c >/dev/null 2>&1
adbs shell am start -W -n "$ACT" 2>&1 | tee -a "$EVIDENCE/launch-cold.txt"
sleep 3
dump_tag "logcat-cold.txt"
shot "01-guia-inicial.png"

# idle memory / CPU (right after cold start, before tour)
adbs shell dumpsys meminfo "$PKG" > "$EVIDENCE/meminfo-idle.txt" 2>&1
{ echo "== top -b -n 1 (idle, cold launch) =="; adbs shell top -b -n 1 2>&1 | grep -E 'Tasks:|Mem:|Swap:|%cpu|PID +USER|org.tivirust.spike.guide'; } > "$EVIDENCE/top-idle.txt"
log "idle meminfo/top captured"

# gfxinfo reset before the D-pad tour
adbs shell dumpsys gfxinfo "$PKG" reset > "$EVIDENCE/gfxinfo-reset.txt" 2>&1
adbs logcat -c >/dev/null 2>&1
sleep 0.4

# ---------------------------------------------------------------- D-pad tour (controller: own focus model)
mark "vertical"
log "tour: vertical rows"
rep 20 4 0.28            # DOWN x4: cells rows 5..8, minimal vertical scroll
shot "02-guia-scroll-canales.png"
rep 19 2 0.28            # UP x2 -> channel row 6
mark "timeline"
log "tour: timeline"
rep 22 2 0.28            # RIGHT x2 -> future cells, horizontal minimal scroll
shot "03-guia-timeline-derecha.png"
rep 21 3 0.28            # LEFT x3 -> first cell, then channel cell (G)
shot "04-guia-foco-canal.png"
key 20 0.28; key 19 0.28 # DOWN/UP on channel cells (same column)
key 21 0.3               # LEFT -> groups (R2)
mark "groups"
log "tour: groups"
key 20 0.32              # DOWN -> focus Cine Demo (selection still on Todos los canales)
shot "05-grupo-foco.png"
rep 20 9 0.26            # DOWN x9 -> group index 12, column scrolls
shot "06-grupos-scroll.png"
rep 19 9 0.26            # UP x9 -> back to Cine Demo
key 23 0.75              # OK -> select Cine Demo, focus first channel's current cell, timeline reset
shot "07-grupo-seleccionado.png"
mark "settings"
log "tour: settings"
key 21 0.28; key 21 0.28; key 21 0.28   # cell -> channel -> group -> rail
key 20 0.28; key 20 0.28                # rail -> settings icon
key 23 0.9                              # open settings sheet
shot "08-ajustes.png"
key 22 0.8                              # RIGHT: margins -> Amplios (instant)
shot "09-ajustes-margenes-amplios.png"
sleep 3.9
key 4 0.7                               # Back: close sheet, focus returns to rail Ajustes
key 19 0.28; key 19 0.28; key 23 0.8    # rail Guía -> OK: restore grid focus (5 rows, wide margins)
shot "10-guia-margenes-amplios.png"
# reopen settings (grid -> group -> rail -> settings)
key 21 0.28; key 21 0.28; key 21 0.28; key 20 0.28; key 20 0.28; key 23 0.8
key 22 0.35                             # margins -> Normal
key 20 0.3; key 22 0.35                 # motion -> Activado
key 20 0.3; key 22 0.6                  # hour -> 12 h
sleep 3.9
shot "11-ajustes-12h-movimiento-reducido.png"
key 20 0.3; key 22 0.35                 # show no-EPG -> Desactivado
key 20 0.3; key 22 0.6                  # preview -> Desactivado
sleep 3.9
shot "12-ajustes-guia-sin-epg-preview-off.png"
key 20 0.6                              # focus Licencias (footer/version should be revealed)
shot "13-ajustes-licencias-pie.png"
key 23 0.9                              # OK -> Licenses sheet
shot "14-licencias.png"
rep 20 4 0.3                            # scroll licenses
shot "15-licencias-scroll.png"
key 4 0.7                               # Back -> Settings, focus Licencias
key 4 0.8                               # Back -> close Settings, focus rail Ajustes
key 19 0.28; key 19 0.28; key 23 0.9    # rail Guía -> grid (12 h, no-EPG hidden, preview off)
shot "16-guia-12h-sin-epg-preview-off.png"
# restore defaults: grid -> rail -> settings; motion off, 24h, showNoEpg on, preview on
key 21 0.28; key 21 0.28; key 21 0.28; key 20 0.28; key 20 0.28; key 23 0.8
key 20 0.3; key 22 0.3                  # motion -> Desactivado
key 20 0.3; key 22 0.35                 # hour -> 24 h
key 20 0.3; key 22 0.35                 # no-EPG -> Activado
key 20 0.3; key 22 0.65                 # preview -> Activado
key 4 0.7; key 19 0.28; key 19 0.28; key 23 0.9  # close -> rail -> guide
mark "detail"
log "tour: detail"
key 82 0.95                             # MENU -> detail sheet (focus: Ver ahora)
shot "17-detalle.png"
key 20 0.32; key 23 0.75                # DOWN -> Añadir a favoritos, OK -> toggles
shot "18-detalle-favorito.png"
key 19 0.32; key 23 0.8                 # UP -> Ver ahora, OK -> tune + close + restore focus
shot "19-guia-ver-ahora-toast.png"
sleep 3.9
key 82 0.9; key 4 0.7                   # MENU -> detail; Back -> close + restore focus
adbs shell input keyevent --longpress 23 >/dev/null 2>&1; sleep 0.95   # long-press OK -> detail
shot "20-detalle-longpress.png"
key 4 0.7                               # Back -> close
mark "search"
log "tour: search"
key 21 0.28; key 21 0.28; key 21 0.28   # grid -> channel -> group -> rail
key 19 0.28; key 23 1.3                 # rail Buscar -> OK -> search (IME may open)
shot "21-buscar-campo.png"
key 20 1.0                              # DOWN -> first channel result (IME hides)
shot "22-buscar-resultados-canales.png"
rep 20 2 0.3                            # third channel result
rep 19 3 0.3                            # UP -> field (IME opens for editing)
adbs shell input keyevent 123 >/dev/null 2>&1; sleep 0.3             # MOVE_END
adbs shell input keyevent 67 67 67 67 67 67 67 67 67 67 67 67 67 >/dev/null 2>&1; sleep 3.2
adbs shell "input text 'Programa de ejemplo 0012'" >/dev/null 2>&1; sleep 1.4
key 20 1.2                              # DOWN -> first programme result (IME hides)
shot "23-buscar-programas.png"
key 23 0.95                             # OK -> detail of the programme result
shot "24-detalle-desde-buscar.png"
key 4 0.8                               # Back -> search, focus restored to the result
shot "25-buscar-back-restaura-foco.png"
key 4 0.8                               # Back at search root -> guide, focus restored to rail Buscar
mark "sources"
log "tour: sources"
key 20 0.3; key 20 0.3; key 23 0.9      # rail Buscar -> Guía -> Fuentes -> OK
shot "26-fuentes.png"
key 23 0.55                             # OK on source row -> read-only toast
shot "27-fuentes-toast.png"
sleep 3.9
key 4 0.75                              # Back -> guide, focus rail Fuentes
log "tour end"

# ---------------------------------------------------------------- post-tour gfxinfo, meminfo, top, logcat
adbs shell dumpsys gfxinfo "$PKG" > "$EVIDENCE/gfxinfo-tour.txt" 2>&1
adbs shell dumpsys meminfo "$PKG" > "$EVIDENCE/meminfo-after.txt" 2>&1
{ echo "== top -b -n 1 (after D-pad tour) =="; adbs shell top -b -n 1 2>&1 | grep -E 'Tasks:|Mem:|Swap:|%cpu|PID +USER|org.tivirust.spike.guide'; } > "$EVIDENCE/top-after.txt"
{
  echo "=================================================================="
  echo "dumpsys meminfo $PKG — emulator-5554; idle (cold launch) + after D-pad tour"
  echo "=================================================================="
  echo; echo "########## IDLE ##########"; cat "$EVIDENCE/meminfo-idle.txt"
  echo; echo "########## AFTER TOUR ##########"; cat "$EVIDENCE/meminfo-after.txt"
} > "$EVIDENCE/meminfo.txt"
{
  echo "top -b -n 1 (toybox) — emulator-5554; idle + after D-pad tour; filtered to header + app row"
  echo; cat "$EVIDENCE/top-idle.txt"; echo; cat "$EVIDENCE/top-after.txt"
} > "$EVIDENCE/top.txt"
dump_tag "logcat-tour.txt"
log "tour gfxinfo/meminfo/top/logcat captured"

# ---------------------------------------------------------------- warm launch (HOME + am start -W)
log "warm launch"
adbs shell input keyevent 3 >/dev/null 2>&1
sleep 2.5
{ echo "== warm launch: HOME + am start -W $(date -u +%Y-%m-%dT%H:%M:%SZ) =="; } > "$EVIDENCE/launch-warm.txt"
adbs shell am start -W -n "$ACT" 2>&1 | tee -a "$EVIDENCE/launch-warm.txt"
sleep 1.5
shot "28-warm-restaurado.png"

# ---------------------------------------------------------------- Back at root of the guide exits the app
log "back root exit test"
key 19 0.3                              # rail Fuentes -> Guía icon
key 23 0.8                              # OK -> grid focus (restored by ID)
key 4 1.3                               # Back at grid root -> leave the app
{
  echo "== Back at guide root: focus was on a grid cell; Back must exit the app =="
  adbs shell dumpsys activity activities 2>&1 | grep -E 'mResumedActivity|topResumedActivity|ResumedActivity' | head -5
  echo "-- window focus --"
  adbs shell dumpsys window 2>&1 | grep -E 'mCurrentFocus|mFocusedApp' | head -4
} > "$EVIDENCE/back-root.txt" 2>&1
dump_tag "logcat-after-back-root.txt"
shot "29-tras-back-raiz.png"

# ---------------------------------------------------------------- second cold launch (fresh process, fresh state)
log "cold launch #2"
adbs shell am force-stop "$PKG" >/dev/null 2>&1
sleep 1.5
{ echo "== cold launch #2: force-stop + am start -W $(date -u +%Y-%m-%dT%H:%M:%SZ) =="; } > "$EVIDENCE/launch-cold-2.txt"
adbs shell am start -W -n "$ACT" 2>&1 | tee -a "$EVIDENCE/launch-cold-2.txt"
sleep 3

# ---------------------------------------------------------------- dedicated scroll stress (gfxinfo reset/after)
adbs shell dumpsys gfxinfo "$PKG" reset > "$EVIDENCE/gfxinfo-scroll-reset.txt" 2>&1
adbs logcat -c >/dev/null 2>&1
sleep 0.4
mark "scroll_stress"
rep 20 30 0.17                          # 30 DOWN (rows 5..34, vertical scroll)
rep 19 10 0.19                          # 10 UP
shot "30-guia-scroll-stress.png"
adbs shell dumpsys gfxinfo "$PKG" > "$EVIDENCE/gfxinfo-scroll.txt" 2>&1
dump_tag "logcat-scroll.txt"
log "scroll stress captured"

# ---------------------------------------------------------------- final cold launch, leave the prototype in the foreground
log "final cold launch"
adbs shell am force-stop "$PKG" >/dev/null 2>&1
sleep 1.5
{ echo "== final cold launch: force-stop + am start -W $(date -u +%Y-%m-%dT%H:%M:%SZ) =="; } > "$EVIDENCE/launch-cold-final.txt"
adbs shell am start -W -n "$ACT" 2>&1 | tee -a "$EVIDENCE/launch-cold-final.txt"
sleep 3
shot "00-guia-final.png"
{
  echo "== final state: prototype in foreground, TiviMate still installed =="
  adbs shell dumpsys activity activities 2>&1 | grep -E 'mResumedActivity|topResumedActivity' | head -3
  adbs shell dumpsys window 2>&1 | grep -E 'mCurrentFocus' | head -2
  echo "ar.tvplayer.tv installed: $(adbs shell pm list packages ar.tvplayer.tv | tr -d '\r')"
  echo "org.tivirust.spike.guide installed: $(adbs shell pm list packages org.tivirust.spike.guide | tr -d '\r')"
  echo "process: $(adbs shell pidof org.tivirust.spike.guide | tr -d '\r')"
} > "$EVIDENCE/final-state.txt" 2>&1

# ---------------------------------------------------------------- perf stats + logcat-perf
{
  echo "##################################################################"
  echo "# TiviRustSpike logcat — tour (cold #1 + D-pad tour)              #"
  echo "##################################################################"
  cat "$EVIDENCE/logcat-tour.txt" 2>/dev/null
  echo
  echo "##################################################################"
  echo "# TiviRustSpike logcat — dedicated scroll stress                  #"
  echo "##################################################################"
  cat "$EVIDENCE/logcat-scroll.txt" 2>/dev/null
} > "$EVIDENCE/logcat-perf.txt"
if ! python3 "$SCRIPT_DIR/analyze_perf.py" "$EVIDENCE/logcat-cold.txt" "$EVIDENCE/logcat-tour.txt" "$EVIDENCE/logcat-scroll.txt" > "$EVIDENCE/perf-probe-stats.txt" 2>&1; then
  echo "ERROR: analyze_perf.py failed; see $EVIDENCE/perf-probe-stats.txt" >&2
  exit 1
fi
log "perf-probe-stats.txt written"

# Final gate: do not report DONE if a required artifact is missing/empty or the probe has no data.
missing=0
for f in launch-cold.txt launch-cold-final.txt launch-warm.txt gfxinfo-tour.txt gfxinfo-scroll.txt meminfo.txt top.txt perf-probe-stats.txt measure-run.txt; do
  if [ ! -s "$EVIDENCE/$f" ]; then echo "ERROR: missing or empty artifact $EVIDENCE/$f" >&2; missing=1; fi
done
if ! grep -q 'TODAS: n=' "$EVIDENCE/perf-probe-stats.txt"; then
  echo "ERROR: perf-probe-stats.txt has no PerfProbe samples" >&2
  missing=1
fi
if [ "$missing" -ne 0 ]; then exit 1; fi
log "measurement DONE"
