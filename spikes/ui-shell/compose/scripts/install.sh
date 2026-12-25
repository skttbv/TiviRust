#!/usr/bin/env bash
# Install the debug APK on emulator-5554 only (never on another serial) and save evidence/install.txt.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SPIKE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ROOT="$(git -C "$SPIKE_DIR" rev-parse --show-toplevel)"
EVIDENCE="${TIVIRUST_EVIDENCE_DIR:-$ROOT/local/wave2-ui/evidence}"
APK="${TIVIRUST_APK_PATH:-$ROOT/local/wave2-ui/compose/tivirust-guide-spike-debug.apk}"
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
ADB="${ADB:-$ANDROID_HOME/platform-tools/adb}"
SERIAL="${ANDROID_SERIAL:-emulator-5554}"
PACKAGE="org.tivirust.spike.guide"
mkdir -p "$EVIDENCE"

if [ "$SERIAL" != "emulator-5554" ]; then
  echo "Refusing to use serial '$SERIAL': this spike is measured on emulator-5554 only." >&2
  exit 2
fi
if [ ! -f "$APK" ]; then
  echo "APK not found at $APK — run scripts/build.sh first." >&2
  exit 2
fi

{
  echo "== install $(date -u +%Y-%m-%dT%H:%M:%SZ) =="
  echo "serial=$SERIAL"
  "$ADB" -s "$SERIAL" get-state
  "$ADB" -s "$SERIAL" install -r "$APK"
  echo "== installed package =="
  "$ADB" -s "$SERIAL" shell dumpsys package "$PACKAGE" | grep -E 'versionCode=|versionName=|firstInstallTime=|lastUpdateTime=|codePath=' | head -8
} 2>&1 | tee "$EVIDENCE/install.txt"
