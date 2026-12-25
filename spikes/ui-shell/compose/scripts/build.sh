#!/usr/bin/env bash
# Build the Compose for TV spike APK with Gradle 8.9 + JDK 21 + Android SDK 35.
# Writes evidence/build.log and copies the APK to local/wave2-ui/compose/ (ignored by Git).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SPIKE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ROOT="$(git -C "$SPIKE_DIR" rev-parse --show-toplevel)"
EVIDENCE="${TIVIRUST_EVIDENCE_DIR:-$ROOT/local/wave2-ui/evidence}"
APK_OUT="${TIVIRUST_APK_OUT:-$ROOT/local/wave2-ui/compose/tivirust-guide-spike-debug.apk}"
mkdir -p "$EVIDENCE" "$(dirname "$APK_OUT")"

if [ -z "${JAVA_HOME:-}" ]; then
  if [ -x /usr/libexec/java_home ]; then
    JAVA_HOME="$(/usr/libexec/java_home -v 21 2>/dev/null || true)"
  fi
  export JAVA_HOME="${JAVA_HOME:-/Library/Java/JavaVirtualMachines/jdk-21.jdk/Contents/Home}"
fi
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
export ANDROID_SDK_ROOT="${ANDROID_SDK_ROOT:-$ANDROID_HOME}"
# Keep every writable Gradle/AGP artefact under the (ignored) local/ directory.
export GRADLE_USER_HOME="${GRADLE_USER_HOME:-$ROOT/local/wave2-ui/gradle-home}"
export ANDROID_USER_HOME="${ANDROID_USER_HOME:-$GRADLE_USER_HOME/android-user-home}"
mkdir -p "$GRADLE_USER_HOME" "$ANDROID_USER_HOME"

cd "$SPIKE_DIR"
./gradlew --no-daemon :app:assembleDebug 2>&1 | tee "$EVIDENCE/build.log"

APK="$SPIKE_DIR/app/build/outputs/apk/debug/app-debug.apk"
cp "$APK" "$APK_OUT"
{
  echo "== artefacto =="
  echo "fecha_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "git_branch=$(git -C "$ROOT" rev-parse --abbrev-ref HEAD)"
  echo "git_head=$(git -C "$ROOT" rev-parse HEAD)"
  echo "git_status_short:"
  git -C "$ROOT" status --short | sed 's/^/  /'
  echo "apk=$APK_OUT"
  ls -l "$APK_OUT"
  (shasum -a 256 "$APK_OUT" 2>/dev/null || sha256sum "$APK_OUT") | sed 's/^/sha256=/'
  echo "jdk=$("$JAVA_HOME/bin/java" -version 2>&1 | head -1)"
  echo "gradle=8.9 (wrapper; distribution cached in local/wave2-ui/gradle-home/wrapper/dists)"
} | tee "$EVIDENCE/apk-info.txt"
