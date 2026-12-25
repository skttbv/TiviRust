#!/usr/bin/env bash
# Build the packaging-spike APKs (arm64-v8a + armeabi-v7a) from a clean state.
#
#   spikes/packaging/build.sh [--out DIR]
#
# Steps: clean project outputs -> cargo build (release, per target, offline)
#        -> Gradle :app:assembleRelease (AGP 8.7.3 + Kotlin 2.1.20; UNSIGNED)
#        -> zipalign check (re-align if needed) -> apksigner sign per ABI (RSA,
#           v2 only, deterministic) -> verify signature/ABI content -> SHA-256.
#
# AGP's integrated signing is NOT used: its v2 RSA-PSS signature was random and
# made two clean builds differ. Signing with external `apksigner` keeps the
# whole APK byte-reproducible (see docs/spikes/packaging.md).
#
# Requires `source local/wave2-ffi/env.sh` and the dev signing env (this script
# sources both itself). Writes build outputs only under local/ or the spike
# project's ignored build directories; never prints or copies secrets.
set -euo pipefail

SPIKE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WT="$(cd "$SPIKE_DIR/../.." && pwd)"

# shellcheck source=/dev/null
source "$WT/local/wave2-ffi/env.sh"
# shellcheck source=/dev/null
source "$WT/local/wave2-ffi/dev-signing/env.sh"

OUT_DIR="$WT/local/wave2-ffi/artifacts/packaging"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --out)
      [ "$#" -ge 2 ] || { echo "error: --out needs a directory" >&2; exit 2; }
      OUT_DIR="$2"
      shift 2
      ;;
    -h|--help)
      sed -n '2,18p' "$0"
      exit 0
      ;;
    *)
      echo "error: unknown argument: $1" >&2
      exit 2
      ;;
  esac
done
case "$OUT_DIR" in
  /*) ;;
  *) OUT_DIR="$WT/$OUT_DIR" ;;
esac
# Refuse to write anywhere outside this worktree's local/ directory.
case "$OUT_DIR" in
  "$WT/local/"*) ;;
  *) echo "error: output must stay under local/ inside the worktree: $OUT_DIR" >&2; exit 2 ;;
esac

RUST_DIR="$SPIKE_DIR/rust"
ANDROID_DIR="$SPIKE_DIR/android"
JNI_DIR="$ANDROID_DIR/app/src/main/jniLibs"
APK_OUT_DIR="$ANDROID_DIR/app/build/outputs/apk/release"
BUILD_TOOLS_DIR="${ANDROID_BUILD_TOOLS_DIR:-$ANDROID_HOME/build-tools/35.0.0}"
APKSIGNER="$BUILD_TOOLS_DIR/apksigner"

for tool in "$JAVA_HOME/bin/java" "$APKSIGNER" "$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/darwin-x86_64/bin/aarch64-linux-android24-clang"; do
  [ -x "$tool" ] || { echo "error: missing required tool: $tool" >&2; exit 1; }
done
[ -n "${GRADLE_DIST:-}" ] && [ -x "$GRADLE_DIST/bin/gradle" ] || {
  echo "error: GRADLE_DIST is not an executable Gradle 8.9 distribution" >&2; exit 1
}

# Fixed, documented build environment knobs (see README / docs/spikes/packaging.md).
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798156800}" # 2026-12-25T00:00:00Z
export TZ=UTC
export LC_ALL=C
export LANG=C
export CARGO_INCREMENTAL=0
NDK_BIN="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/darwin-x86_64/bin"
export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER="$NDK_BIN/aarch64-linux-android24-clang"
export CARGO_TARGET_ARMV7_LINUX_ANDROIDEABI_LINKER="$NDK_BIN/armv7a-linux-androideabi24-clang"
# Remap absolute host paths out of the Rust objects (determinism + no local paths).
export RUSTFLAGS="--remap-path-prefix=$WT=/tivirust --remap-path-prefix=$CARGO_HOME=/cargo-home --remap-path-prefix=$RUSTUP_HOME=/rustup-home --remap-path-prefix=$ANDROID_NDK_HOME=/ndk --remap-path-prefix=$ANDROID_HOME=/android-sdk"

sha256_file() { sha256sum "$1" | awk '{print $1}'; }
file_bytes() { wc -c < "$1" | tr -d ' '; }
now() { date +%s; }
say() { printf '[%s] %s\n' "$(date -u +%H:%M:%S)" "$*"; }

say "Packaging spike build"
say "worktree=$WT"
say "out=$OUT_DIR"
say "SOURCE_DATE_EPOCH=$SOURCE_DATE_EPOCH"
say "tools: rustc=$(rustc --version 2>/dev/null | awk '{print $2}') java=$("$JAVA_HOME/bin/java" -version 2>&1 | awk -F'"' 'NR==1{print $2}') gradle=$("$GRADLE_DIST/bin/gradle" --version 2>/dev/null | awk -F'Gradle ' '/^Gradle /{print $2}')"
say "build-tools=$BUILD_TOOLS_DIR"

T0="$(now)"
STARTED_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

say "clean: rust/target, android/.gradle, android/build, android/app/build, android/.kotlin, jniLibs, out"
rm -rf "$RUST_DIR/target" "$ANDROID_DIR/.gradle" "$ANDROID_DIR/build" "$ANDROID_DIR/app/build" \
  "$ANDROID_DIR/.kotlin" "$JNI_DIR" "$ANDROID_DIR/app/.cxx" "$OUT_DIR"
mkdir -p "$OUT_DIR/unsigned"
: > "$OUT_DIR/unsigned/SHA256SUMS"

# --- Rust: real tivirust-m3u parser behind a tiny JNI cdylib, one per ABI ----
RUST_T0="$(now)"
build_rust_target() {
  local target="$1" abi="$2"
  local t_start t_end so
  t_start="$(now)"
  say "cargo build --release --offline --locked --target $target"
  ( cd "$RUST_DIR" && cargo build --release --offline --locked --target "$target" )
  t_end="$(now)"
  so="$RUST_DIR/target/$target/release/libtivirust_packaging_spike.so"
  [ -f "$so" ] || { echo "error: missing Rust library $so" >&2; exit 1; }
  mkdir -p "$JNI_DIR/$abi"
  cp "$so" "$JNI_DIR/$abi/libtivirust_packaging_spike.so"
  printf 'rust %s: %ss, so sha256=%s, %s bytes\n' "$target" "$((t_end - t_start))" "$(sha256_file "$so")" "$(file_bytes "$so")"
}

build_rust_target "aarch64-linux-android" "arm64-v8a"
build_rust_target "armv7-linux-androideabi" "armeabi-v7a"
RUST_T1="$(now)"
say "Rust phase: $((RUST_T1 - RUST_T0))s (both targets, clean)"

# --- Gradle / AGP: Kotlin host, splits per ABI, UNSIGNED output --------------
GRADLE_T0="$(now)"
say "gradle :app:assembleRelease (unsigned)"
( cd "$ANDROID_DIR" && "$GRADLE_DIST/bin/gradle" --no-daemon --console=plain --stacktrace :app:assembleRelease ) \
  2>&1 | tee "$OUT_DIR/gradle-build.log"
GRADLE_T1="$(now)"
say "Gradle phase: $((GRADLE_T1 - GRADLE_T0))s"

# --- Align (if needed) and sign each APK with external apksigner ------------
# v2 only: minSdk 24 (Android 7+) supports APK Signature Scheme v2; v1 (JAR)
# is unnecessary and v3 is only for key rotation. RSA PKCS#1 v1.5 under v2 is
# deterministic; AGP's built-in signing was not.
declare -a EXPECTED=( "arm64-v8a" "armeabi-v7a" )
for abi in "${EXPECTED[@]}"; do
  unsigned_src="$APK_OUT_DIR/app-$abi-release-unsigned.apk"
  unsigned_copy="$OUT_DIR/unsigned/tivirust-packaging-spike-$abi-unsigned.apk"
  dst="$OUT_DIR/tivirust-packaging-spike-$abi.apk"
  [ -f "$unsigned_src" ] || { echo "error: expected unsigned split APK not found: $unsigned_src" >&2; ls -la "$APK_OUT_DIR" >&2 || true; exit 1; }
  cp "$unsigned_src" "$unsigned_copy"
  printf '%s  %s\n' "$(sha256_file "$unsigned_copy")" "$(basename "$unsigned_copy")" >> "$OUT_DIR/unsigned/SHA256SUMS"

  # The APK must contain native libraries for exactly this ABI (no universal APK).
  # (No bash-4 `mapfile`: macOS ships bash 3.2.)
  lib_entries="$(unzip -Z1 "$unsigned_copy" | grep '^lib/' | sort)"
  expected_entry="lib/$abi/libtivirust_packaging_spike.so"
  if [ "$lib_entries" != "$expected_entry" ]; then
    echo "error: $unsigned_copy does not contain exactly $expected_entry:" >&2
    printf '%s\n' "$lib_entries" | sed 's/^/  /' >&2
    exit 1
  fi

  aligned="$unsigned_copy"
  if ! "$BUILD_TOOLS_DIR/zipalign" -c -P 16 4 "$unsigned_copy" > "$OUT_DIR/zipalign-unsigned-$abi.txt" 2>&1; then
    say "zipalign: AGP output for $abi is not 16 KiB aligned; re-aligning unsigned APK"
    aligned="$OUT_DIR/unsigned/tivirust-packaging-spike-$abi-aligned.apk"
    "$BUILD_TOOLS_DIR/zipalign" -p -f 4 "$unsigned_copy" "$aligned"
  fi

  rm -f "$dst"
  "$APKSIGNER" sign \
    --ks "$TIVIRUST_DEV_KEYSTORE" --ks-type PKCS12 \
    --ks-key-alias "$TIVIRUST_DEV_KEY_ALIAS" \
    --ks-pass "env:TIVIRUST_DEV_KEYSTORE_PASSWORD" \
    --key-pass "env:TIVIRUST_DEV_KEY_PASSWORD" \
    --min-sdk-version 24 \
    --v1-signing-enabled false --v2-signing-enabled true \
    --v3-signing-enabled false --v4-signing-enabled false \
    --out "$dst" "$aligned"

  "$APKSIGNER" verify --verbose --print-certs "$dst" > "$OUT_DIR/verify-$abi.txt" 2>&1 || {
    echo "error: apksigner verification failed for $dst" >&2
    cat "$OUT_DIR/verify-$abi.txt" >&2
    exit 1
  }
  "$BUILD_TOOLS_DIR/zipalign" -c -P 16 4 "$dst" > "$OUT_DIR/zipalign-$abi.txt" 2>&1 || {
    echo "error: zipalign check failed for $dst" >&2
    cat "$OUT_DIR/zipalign-$abi.txt" >&2
    exit 1
  }
  printf '%s  %s\n' "$(sha256_file "$dst")" "$(basename "$dst")"
done > "$OUT_DIR/SHA256SUMS"

T1="$(now)"

{
  echo "label=${PACKAGING_BUILD_LABEL:-unlabelled}"
  echo "started_utc=$STARTED_UTC"
  echo "finished_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "total_seconds=$((T1 - T0))"
  echo "rust_seconds=$((RUST_T1 - RUST_T0))"
  echo "gradle_seconds=$((GRADLE_T1 - GRADLE_T0))"
  echo "source_date_epoch=$SOURCE_DATE_EPOCH"
  echo "min_sdk=24"
  echo "signing=v2-only (RSA PKCS#1 v1.5 via external apksigner; v1=false v3=false v4=false)"
  echo "build_tools=$(basename "$BUILD_TOOLS_DIR")"
  for abi in "${EXPECTED[@]}"; do
    apk="$OUT_DIR/tivirust-packaging-spike-$abi.apk"
    unsigned="$OUT_DIR/unsigned/tivirust-packaging-spike-$abi-unsigned.apk"
    echo "apk_${abi}_bytes=$(file_bytes "$apk")"
    echo "apk_${abi}_sha256=$(sha256_file "$apk")"
    echo "unsigned_${abi}_bytes=$(file_bytes "$unsigned")"
    echo "unsigned_${abi}_sha256=$(sha256_file "$unsigned")"
  done
} > "$OUT_DIR/build-info.txt"

say "Total: $((T1 - T0))s (Rust $((RUST_T1 - RUST_T0))s, Gradle $((GRADLE_T1 - GRADLE_T0))s)"
cat "$OUT_DIR/SHA256SUMS"
say "done: $OUT_DIR"
