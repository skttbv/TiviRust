#!/usr/bin/env bash
# Clean, repeatable build for the manual-JNI FFI spike (AG-003).
#
# Usage, from the repository root, with the shared local environment loaded:
#
#   source local/wave2-ffi/env.sh
#   source local/wave2-ffi/dev-signing/env.sh
#   ./spikes/ffi/jni/build.sh [run-label]
#
# The script:
#   1. deletes rust/target and the Gradle project build outputs (clean build);
#   2. compiles the Rust cdylib for arm64-v8a and armeabi-v7a with the pinned
#      NDK, copies the .so files to rust/target/jniLibs/<abi>/ and strips them
#      with the NDK llvm-strip;
#   3. runs a clean Gradle release build with the pinned Gradle distribution;
#   4. signs the unsigned release APK with apksigner using the development
#      keystore from the environment (never printed, never versioned);
#   5. writes the APK plus a summary (timings, sizes, SHA-256) under dist/.
#
# It prints no secret values. Everything it writes is gitignored.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
LABEL="${1:-run}"
# The label becomes a directory under dist/runs/ that is removed with rm -rf:
# accept only a single safe path component (no slashes, no "." / "..").
case "$LABEL" in
  ""|"."|".."|*[!A-Za-z0-9._-]*)
    echo "error: run label must match [A-Za-z0-9._-]+ (got: '$LABEL')" >&2
    exit 2
    ;;
esac
ABIS="arm64-v8a armeabi-v7a"
LIB_FILE="libtivirust_jni_spike.so"
CARGO_MANIFEST="$SCRIPT_DIR/rust/Cargo.toml"
GRADLE_PROJECT="$SCRIPT_DIR/android"
DIST_DIR="$SCRIPT_DIR/dist"
RUN_DIR="$DIST_DIR/runs/$LABEL"
case "$RUN_DIR" in
  "$DIST_DIR"/runs/*) ;;
  *) echo "error: run directory escapes $DIST_DIR/runs: $RUN_DIR" >&2; exit 2 ;;
esac

# Fall back to the shared local environment when the caller did not source it.
if [ -z "${ANDROID_NDK_HOME:-}" ] || [ -z "${GRADLE_DIST:-}" ]; then
  if [ -f "$ROOT/local/wave2-ffi/env.sh" ]; then
    # shellcheck disable=SC1091
    . "$ROOT/local/wave2-ffi/env.sh"
  fi
fi
if [ -z "${TIVIRUST_DEV_KEYSTORE:-}" ] && [ -f "$ROOT/local/wave2-ffi/dev-signing/env.sh" ]; then
  # shellcheck disable=SC1091
  . "$ROOT/local/wave2-ffi/dev-signing/env.sh"
fi

: "${ANDROID_NDK_HOME:?ANDROID_NDK_HOME is unset; source local/wave2-ffi/env.sh}"
: "${ANDROID_HOME:?ANDROID_HOME is unset; source local/wave2-ffi/env.sh}"
: "${GRADLE_DIST:?GRADLE_DIST is unset; source local/wave2-ffi/env.sh}"
: "${TIVIRUST_DEV_KEYSTORE:?TIVIRUST_DEV_KEYSTORE is unset; source local/wave2-ffi/dev-signing/env.sh}"
[ -n "${TIVIRUST_DEV_KEYSTORE_PASSWORD:-}" ] || { echo "TIVIRUST_DEV_KEYSTORE_PASSWORD is unset; source local/wave2-ffi/dev-signing/env.sh" >&2; exit 1; }
[ -n "${TIVIRUST_DEV_KEY_ALIAS:-}" ] || { echo "TIVIRUST_DEV_KEY_ALIAS is unset; source local/wave2-ffi/dev-signing/env.sh" >&2; exit 1; }
[ -n "${TIVIRUST_DEV_KEY_PASSWORD:-}" ] || { echo "TIVIRUST_DEV_KEY_PASSWORD is unset; source local/wave2-ffi/dev-signing/env.sh" >&2; exit 1; }

case "$(uname -s)" in
  Darwin) HOST_TAG="darwin-x86_64" ;;
  Linux) HOST_TAG="linux-x86_64" ;;
  *) echo "unsupported host: $(uname -s)" >&2; exit 1 ;;
esac
TOOLCHAIN="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/$HOST_TAG"
[ -d "$TOOLCHAIN" ] || { echo "NDK toolchain not found: $TOOLCHAIN" >&2; exit 1; }

# Pinned host signing/alignment tools (build-tools 36.0.0, as tested by the Lead).
BUILD_TOOLS="$ANDROID_HOME/build-tools/36.0.0"
[ -x "$BUILD_TOOLS/apksigner" ] || { echo "apksigner not found under $BUILD_TOOLS" >&2; exit 1; }
[ -x "$BUILD_TOOLS/zipalign" ] || { echo "zipalign not found under $BUILD_TOOLS" >&2; exit 1; }

now() { python3 -c 'import time; print("%.3f" % time.monotonic())'; }
elapsed() { awk -v a="$1" -v b="$2" 'BEGIN { printf "%.2f", b - a }'; }
file_size() { wc -c < "$1" | tr -d ' '; }
sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  else
    shasum -a 256 "$1" | awk '{print $1}'
  fi
}
rust_target_for() {
  case "$1" in
    arm64-v8a) echo "aarch64-linux-android" ;;
    armeabi-v7a) echo "armv7-linux-androideabi" ;;
    *) echo "unknown ABI: $1" >&2; exit 1 ;;
  esac
}
linker_for() {
  case "$1" in
    arm64-v8a) echo "$TOOLCHAIN/bin/aarch64-linux-android24-clang" ;;
    armeabi-v7a) echo "$TOOLCHAIN/bin/armv7a-linux-androideabi24-clang" ;;
  esac
}
linker_var_for() {
  case "$1" in
    arm64-v8a) echo "CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER" ;;
    armeabi-v7a) echo "CARGO_TARGET_ARMV7_LINUX_ANDROIDEABI_LINKER" ;;
  esac
}

T_TOTAL_START="$(now)"

echo "== clean =="
rm -rf "$SCRIPT_DIR/rust/target" "$GRADLE_PROJECT/build" "$GRADLE_PROJECT/app/build" "$GRADLE_PROJECT/.gradle" "$RUN_DIR"
mkdir -p "$RUN_DIR" "$DIST_DIR"

echo "== versions =="
RUSTC_VERSION="$(rustc --version)"
CARGO_VERSION="$(cargo --version)"
if [ -n "${JAVA_HOME:-}" ] && [ -x "$JAVA_HOME/bin/java" ]; then
  JAVA_VERSION="$("$JAVA_HOME/bin/java" -version 2>&1 | head -n 1)"
else
  JAVA_VERSION="$(java -version 2>&1 | head -n 1)"
fi
GRADLE_VERSION="$("$GRADLE_DIST/bin/gradle" --version | awk '/^Gradle /{print $2}')"
NDK_VERSION="$(awk -F= '/^Pkg.Revision/{gsub(/[[:space:]]/, "", $2); print $2}' "$ANDROID_NDK_HOME/source.properties")"
AGP_KOTLIN="$(grep -E 'com\.android\.application|org\.jetbrains\.kotlin\.android' "$GRADLE_PROJECT/build.gradle.kts" | sed 's/^[[:space:]]*//')"
echo "rustc: $RUSTC_VERSION"
echo "cargo: $CARGO_VERSION"
echo "java: $JAVA_VERSION"
echo "gradle: $GRADLE_VERSION"
echo "ndk: $NDK_VERSION"
echo "android build-tools: 36.0.0 (apksigner, zipalign)"
printf '%s\n' "$AGP_KOTLIN" | sed 's/^/plugin: /'

echo "== rust (clean targets for: $ABIS) =="
T_RUST_START="$(now)"
RUST_REPORT=""
for abi in $ABIS; do
  target="$(rust_target_for "$abi")"
  linker="$(linker_for "$abi")"
  linker_var="$(linker_var_for "$abi")"
  t0="$(now)"
  # NDK 27 still links 4 KB-aligned LOAD segments by default. For arm64 we
  # request 16 KB alignment so the library can load on Android 15 devices
  # with 16 KB pages (the emulator itself uses 4 KB pages).
  if [ "$abi" = "arm64-v8a" ]; then
    env "$linker_var=$linker" \
      CARGO_TARGET_AARCH64_LINUX_ANDROID_RUSTFLAGS="-C link-arg=-Wl,-z,max-page-size=16384" \
      cargo build --release --locked --manifest-path "$CARGO_MANIFEST" --target "$target"
  else
    env "$linker_var=$linker" cargo build --release --locked --manifest-path "$CARGO_MANIFEST" --target "$target"
  fi
  t1="$(now)"
  cargo_seconds="$(elapsed "$t0" "$t1")"
  built="$SCRIPT_DIR/rust/target/$target/release/$LIB_FILE"
  [ -f "$built" ] || { echo "missing Rust artifact: $built" >&2; exit 1; }
  out_dir="$SCRIPT_DIR/rust/target/jniLibs/$abi"
  mkdir -p "$out_dir"
  unstripped_bytes="$(file_size "$built")"
  cp "$built" "$out_dir/$LIB_FILE"
  "$TOOLCHAIN/bin/llvm-strip" --strip-unneeded "$out_dir/$LIB_FILE"
  stripped_bytes="$(file_size "$out_dir/$LIB_FILE")"
  line="abi=$abi target=$target cargo_seconds=$cargo_seconds unstripped_bytes=$unstripped_bytes stripped_bytes=$stripped_bytes sha256=$(sha256 "$out_dir/$LIB_FILE")"
  RUST_REPORT="${RUST_REPORT}${line}
"
  echo "[rust] $line"
done
T_RUST_END="$(now)"
RUST_SECONDS="$(elapsed "$T_RUST_START" "$T_RUST_END")"
echo "[rust] stage_seconds=$RUST_SECONDS"

echo "== gradle (:app:assembleRelease, unsigned) =="
T_GRADLE_START="$(now)"
"$GRADLE_DIST/bin/gradle" -p "$GRADLE_PROJECT" :app:assembleRelease --no-daemon --no-build-cache --console=plain
T_GRADLE_END="$(now)"
GRADLE_SECONDS="$(elapsed "$T_GRADLE_START" "$T_GRADLE_END")"
echo "[gradle] assembleRelease_seconds=$GRADLE_SECONDS"

UNSIGNED_APK="$GRADLE_PROJECT/app/build/outputs/apk/release/app-release-unsigned.apk"
[ -f "$UNSIGNED_APK" ] || { echo "unsigned APK not found at $UNSIGNED_APK" >&2; exit 1; }
UNSIGNED_SHA="$(sha256 "$UNSIGNED_APK")"
UNSIGNED_BYTES="$(file_size "$UNSIGNED_APK")"
cp "$UNSIGNED_APK" "$RUN_DIR/app-release-unsigned.apk"

echo "== sign (apksigner 36.0.0, dev keystore from environment, v2 only) =="
SIGNED_APK="$DIST_DIR/app-release.apk"
T_SIGN_START="$(now)"
"$BUILD_TOOLS/apksigner" sign \
  --ks "$TIVIRUST_DEV_KEYSTORE" \
  --ks-type PKCS12 \
  --ks-key-alias "$TIVIRUST_DEV_KEY_ALIAS" \
  --ks-pass env:TIVIRUST_DEV_KEYSTORE_PASSWORD \
  --key-pass env:TIVIRUST_DEV_KEY_PASSWORD \
  --min-sdk-version 24 \
  --v1-signing-enabled false \
  --v2-signing-enabled true \
  --v3-signing-enabled false \
  --v4-signing-enabled false \
  --out "$SIGNED_APK" "$UNSIGNED_APK"
T_SIGN_END="$(now)"
SIGN_SECONDS="$(elapsed "$T_SIGN_START" "$T_SIGN_END")"

"$BUILD_TOOLS/apksigner" verify --verbose --print-certs "$SIGNED_APK" > "$RUN_DIR/apksigner-verify.txt" 2>&1
"$BUILD_TOOLS/zipalign" -c -P 16 4 "$SIGNED_APK" > "$RUN_DIR/zipalign-check.txt" 2>&1
echo "zipalign -c -P 16 4: OK" >> "$RUN_DIR/zipalign-check.txt"
cp "$SIGNED_APK" "$RUN_DIR/app-release.apk"
APK_SHA="$(sha256 "$SIGNED_APK")"
APK_BYTES="$(file_size "$SIGNED_APK")"
APK_SO_LIST="$(unzip -l "$SIGNED_APK" | awk '/lib\/.*\.so$/ {printf "    %s bytes  %s\n", $1, $4}')"

T_TOTAL_END="$(now)"
TOTAL_SECONDS="$(elapsed "$T_TOTAL_START" "$T_TOTAL_END")"

{
  echo "JNI spike clean build"
  echo "label: $LABEL"
  echo "finished_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo
  echo "versions:"
  echo "  rustc: $RUSTC_VERSION"
  echo "  cargo: $CARGO_VERSION"
  echo "  java: $JAVA_VERSION"
  echo "  gradle: $GRADLE_VERSION"
  echo "  ndk: $NDK_VERSION"
  echo "  android build-tools: 36.0.0 (apksigner, zipalign)"
  printf '%s\n' "$AGP_KOTLIN" | sed 's/^/  plugin: /'
  echo
  echo "timings_seconds:"
  echo "  rust_stage: $RUST_SECONDS"
  echo "  gradle_assembleRelease: $GRADLE_SECONDS"
  echo "  apksigner_sign: $SIGN_SECONDS"
  echo "  total_script: $TOTAL_SECONDS"
  echo
  echo "rust_artifacts:"
  printf '%s' "$RUST_REPORT" | sed 's/^/  /'
  echo
  echo "apk:"
  echo "  unsigned_sha256: $UNSIGNED_SHA"
  echo "  unsigned_bytes: $UNSIGNED_BYTES"
  echo "  sha256sum: $APK_SHA  app-release.apk"
  echo "  signed_bytes: $APK_BYTES"
  echo "  native_libs_in_apk_uncompressed_bytes:"
  printf '%s\n' "$APK_SO_LIST"
} > "$RUN_DIR/summary.txt"

echo
echo "== summary =="
cat "$RUN_DIR/summary.txt"
