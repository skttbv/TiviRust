#!/usr/bin/env bash
# AG-003 UniFFI spike — clean build of the Rust cdylibs, Kotlin bindings and
# signed per-ABI APKs (arm64-v8a + armeabi-v7a).
#
# Usage:
#   spikes/ffi/uniffi/build.sh [--out DIR] [--no-clean]
#
# Default OUT: spikes/ffi/uniffi/dist/out (gitignored). OUT must be under
# spikes/ffi/uniffi/dist/ or local/wave2-ffi/artifacts/ (the script deletes it
# before building). Requires local/wave2-ffi/env.sh and
# local/wave2-ffi/dev-signing/env.sh; the script sources them if the relevant
# variables are not already set.
#
# What it does (all steps logged under $OUT/logs):
#   1. clean project outputs (rust/target, android build dirs, $OUT);
#   2. cargo build --release --lib for aarch64-linux-android and
#      armv7-linux-androideabi (standalone workspace at rust/);
#   3. copy both cdylibs to rust/target/jniLibs/<abi>/;
#   4. run the crate's own uniffi-bindgen (feature `uniffi-bindgen`) against the
#      arm64-v8a cdylib and emit Kotlin into android/app/build/generated/...;
#   5. Gradle 8.9 :app:assembleRelease (unsigned release, one APK per ABI);
#   6. sign each APK with apksigner (RSA PKCS#1 v1.5, v2 only) because AGP's
#      integrated v2 signing uses RSA-PSS and is not byte-reproducible;
#   7. verify signature/zipalign/APK natives and write hashes, sizes, timings
#      and versions to $OUT/build-meta.txt and $OUT/SHA256SUMS.
#
# Dependency caches (Cargo registry under local/cargo-home, Gradle modules
# under local/gradle-home) are intentionally NOT deleted: "clean" means all
# project build outputs are removed. See README.md.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
cd "$SCRIPT_DIR"

OUT_DIR="$SCRIPT_DIR/dist/out"
CLEAN=1
while [ "$#" -gt 0 ]; do
  case "$1" in
    --out)
      [ "$#" -ge 2 ] || { echo "error: --out needs a directory" >&2; exit 2; }
      OUT_DIR="$2"
      shift 2
      ;;
    --out=*)
      OUT_DIR="${1#--out=}"
      shift
      ;;
    --no-clean)
      CLEAN=0
      shift
      ;;
    -h|--help)
      sed -n '2,34p' "$0"
      exit 0
      ;;
    *)
      echo "error: unknown argument: $1 (try --help)" >&2
      exit 2
      ;;
  esac
done

case "$OUT_DIR" in
  /*) ;;
  *) OUT_DIR="$(pwd)/$OUT_DIR" ;;
esac
# Refuse to rm -rf anything outside the two documented artifact roots.
case "$OUT_DIR" in
  "$SCRIPT_DIR"/dist/*|"$ROOT"/local/wave2-ffi/artifacts/*) ;;
  *)
    echo "error: --out must be under spikes/ffi/uniffi/dist/ or local/wave2-ffi/artifacts/ (got: $OUT_DIR)" >&2
    exit 2
    ;;
esac

# Toolchains and caches live under local/ (shared wave-2 environment).
if [ -z "${ANDROID_HOME:-}" ] || [ -z "${GRADLE_DIST:-}" ] || [ -z "${ANDROID_NDK_HOME:-}" ]; then
  if [ -f "$ROOT/local/wave2-ffi/env.sh" ]; then
    # shellcheck disable=SC1091
    source "$ROOT/local/wave2-ffi/env.sh"
  else
    echo "error: source local/wave2-ffi/env.sh first (ANDROID_HOME/ANDROID_NDK_HOME/GRADLE_DIST unset)" >&2
    exit 1
  fi
fi
if [ -z "${TIVIRUST_DEV_KEYSTORE:-}" ]; then
  if [ -f "$ROOT/local/wave2-ffi/dev-signing/env.sh" ]; then
    # shellcheck disable=SC1091
    source "$ROOT/local/wave2-ffi/dev-signing/env.sh"
  else
    echo "error: source local/wave2-ffi/dev-signing/env.sh first (development signing env unset)" >&2
    exit 1
  fi
fi

APKSIGNER="${APKSIGNER:-$ANDROID_HOME/build-tools/36.0.0/apksigner}"
ZIPALIGN="${ZIPALIGN:-$ANDROID_HOME/build-tools/36.0.0/zipalign}"
[ -x "$APKSIGNER" ] || { echo "error: apksigner not found at $APKSIGNER" >&2; exit 1; }
[ -x "$ZIPALIGN" ] || { echo "error: zipalign not found at $ZIPALIGN" >&2; exit 1; }
[ -n "${GRADLE_DIST:-}" ] && [ -x "$GRADLE_DIST/bin/gradle" ] || { echo "error: GRADLE_DIST is not a Gradle 8.9 install" >&2; exit 1; }

NDK_BIN="$(ls -d "$ANDROID_NDK_HOME"/toolchains/llvm/prebuilt/*/bin 2>/dev/null | head -1 || true)"
[ -n "$NDK_BIN" ] || { echo "error: NDK LLVM toolchain not found under $ANDROID_NDK_HOME" >&2; exit 1; }

# Keep Android tooling state under local/ instead of ~/.android.
export ANDROID_USER_HOME="${ANDROID_USER_HOME:-$ROOT/local/wave2-ffi/android-user-home}"
mkdir -p "$ANDROID_USER_HOME"

# ---------------------------------------------------------------------------
# Targets (NDK API level 24 == minSdk 24).
# ---------------------------------------------------------------------------
RUST_TARGETS=("aarch64-linux-android" "armv7-linux-androideabi")
ABIS=("arm64-v8a" "armeabi-v7a")
LINKERS=("aarch64-linux-android24-clang" "armv7a-linux-androideabi24-clang")

export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER="$NDK_BIN/aarch64-linux-android24-clang"
export CARGO_TARGET_ARMV7_LINUX_ANDROIDEABI_LINKER="$NDK_BIN/armv7a-linux-androideabi24-clang"
# NDK 27 leaves arm64 LOAD segments at 4 KB by default; Android 15+ devices with
# 16 KB pages need 16 KB-aligned ELF segments (JNA's libjnidispatch.so already
# is). Only arm64/x86_64 are affected; 32-bit armv7 stays at 4 KB.
export CARGO_TARGET_AARCH64_LINUX_ANDROID_RUSTFLAGS="-C link-arg=-Wl,-z,max-page-size=16384"
LLVM_READELF="$NDK_BIN/llvm-readelf"
for linker in "${LINKERS[@]}"; do
  [ -x "$NDK_BIN/$linker" ] || { echo "error: NDK linker not found: $NDK_BIN/$linker" >&2; exit 1; }
done

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
if command -v sha256sum >/dev/null 2>&1; then
  sha256_file() { sha256sum "$1" | awk '{print $1}'; }
else
  sha256_file() { shasum -a 256 "$1" | awk '{print $1}'; }
fi
file_bytes() { wc -c < "$1" | tr -d ' '; }
now_ts() { python3 -c 'import time; print("{:.3f}".format(time.time()))'; }
elapsed_s() { awk -v a="$1" -v b="$2" 'BEGIN { printf "%.2f", (b - a) }'; }
crate_version() {
  awk -v name="$1" '
    $0 == "name = \"" name "\"" { getline; gsub(/"/, "", $3); print $3; exit }
  ' "$SCRIPT_DIR/rust/Cargo.lock"
}
record() { printf '%s\n' "$*" >> "$OUT_DIR/build-meta.txt"; }

# Capture all versions before touching outputs (and before replacing build-meta).
export OUT_DIR
TIMESTAMP_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
GIT_COMMIT="$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo unknown)"
GIT_BRANCH="$(git -C "$ROOT" branch --show-current 2>/dev/null || echo unknown)"
RUSTC_VERSION="$(rustc --version 2>&1 | head -1)"
CARGO_VERSION="$(cargo --version 2>&1 | head -1)"
JAVA_VERSION="$(java -version 2>&1 | head -1)"
GRADLE_VERSION="$("$GRADLE_DIST/bin/gradle" --version 2>/dev/null | awk '/^Gradle /{print $2; exit}')"
NDK_VERSION="$(awk -F' = ' '/^Pkg.Revision/{print $2; exit}' "$ANDROID_NDK_HOME/source.properties" 2>/dev/null || true)"
AGP_VERSION="$(sed -n 's/.*id("com.android.application") version "\([^"]*\)".*/\1/p' "$SCRIPT_DIR/android/build.gradle.kts")"
KOTLIN_VERSION="$(sed -n 's/.*id("org.jetbrains.kotlin.android") version "\([^"]*\)".*/\1/p' "$SCRIPT_DIR/android/build.gradle.kts")"
UNIFFI_VERSION="$(crate_version uniffi)"
UNIFFI_BINDGEN_VERSION="$(crate_version uniffi_bindgen)"
JNA_VERSION="$(sed -n 's/.*net.java.dev.jna:jna:\([0-9.]*\)@aar.*/\1/p' "$SCRIPT_DIR/android/app/build.gradle.kts")"

# ---------------------------------------------------------------------------
# Clean project outputs (never the shared dependency caches).
# ---------------------------------------------------------------------------
if [ "$CLEAN" -eq 1 ]; then
  rm -rf "$SCRIPT_DIR/rust/target" \
         "$SCRIPT_DIR/android/app/build" \
         "$SCRIPT_DIR/android/build" \
         "$SCRIPT_DIR/android/.gradle"
fi
rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR/unsigned" "$OUT_DIR/logs" "$OUT_DIR/generated-kotlin"

BUILD_START="$(now_ts)"
LOG_DIR="$OUT_DIR/logs"

fail_with_log() {
  local log="$1" label="$2"
  echo "    FAILED: $label — last 80 lines of $log:" >&2
  tail -n 80 "$log" >&2
  exit 1
}

record "# AG-003 UniFFI spike — build metadata (local artifact, not versioned)"
record "timestamp_utc=$TIMESTAMP_UTC"
record "out_label=$(basename "$OUT_DIR")"
record "git_commit=$GIT_COMMIT"
record "git_branch=$GIT_BRANCH"
record "host=$(uname -sm)"
record "rustc=$RUSTC_VERSION"
record "cargo=$CARGO_VERSION"
record "jdk=$JAVA_VERSION"
record "gradle=$GRADLE_VERSION"
record "agp=$AGP_VERSION"
record "kotlin=$KOTLIN_VERSION"
record "ndk=$NDK_VERSION"
record "uniffi=$UNIFFI_VERSION"
record "uniffi_bindgen=$UNIFFI_BINDGEN_VERSION"
record "jna=$JNA_VERSION"
record "android_deps_plugins=com.android.application $AGP_VERSION; org.jetbrains.kotlin.android $KOTLIN_VERSION"
record "rust_profile=release (strip=debuginfo, lto=true, codegen-units=1; AGP strips native libs at packaging)"
record "arm64_linker_flag=-C link-arg=-Wl,-z,max-page-size=16384 (16 KB ELF pages)"
record "rust_targets=${RUST_TARGETS[*]}"
record "abis=${ABIS[*]}"
record "cargo_lock_sha256=$(sha256_file "$SCRIPT_DIR/rust/Cargo.lock")"

echo "AG-003 UniFFI spike — clean build"
echo "  out: $OUT_DIR"
echo "  Rust: $RUSTC_VERSION | $CARGO_VERSION"
echo "  UniFFI: $UNIFFI_VERSION | JNA: $JNA_VERSION | Gradle: $GRADLE_VERSION | AGP: $AGP_VERSION | Kotlin: $KOTLIN_VERSION"
echo "  NDK: $NDK_VERSION | JDK: $JAVA_VERSION"

# ---------------------------------------------------------------------------
# 1. Rust cdylibs for both ABIs.
# ---------------------------------------------------------------------------
RUST_SECONDS_TOTAL=0
for i in 0 1 2; do
  [ "$i" -lt "${#RUST_TARGETS[@]}" ] || break
  target="${RUST_TARGETS[$i]}"
  abi="${ABIS[$i]}"
  log="$LOG_DIR/rust-$abi.log"
  echo "==> cargo build --release --lib --target $target"
  t0="$(now_ts)"
  if ! cargo build --locked --manifest-path "$SCRIPT_DIR/rust/Cargo.toml" --release --lib --target "$target" >"$log" 2>&1; then
    fail_with_log "$log" "cargo build ($abi)"
  fi
  t1="$(now_ts)"
  seconds="$(elapsed_s "$t0" "$t1")"
  RUST_SECONDS_TOTAL="$(awk -v a="$RUST_SECONDS_TOTAL" -v b="$seconds" 'BEGIN { printf "%.2f", a + b }')"
  record "seconds_rust_$abi=$seconds"

  so_rel="rust/target/$target/release/libtivirust_uniffi_spike.so"
  [ -f "$SCRIPT_DIR/$so_rel" ] || { echo "error: missing $so_rel" >&2; exit 1; }
  mkdir -p "$SCRIPT_DIR/rust/target/jniLibs/$abi"
  cp "$SCRIPT_DIR/$so_rel" "$SCRIPT_DIR/rust/target/jniLibs/$abi/libtivirust_uniffi_spike.so"
  # Debug ELF info for the evidence log (unpacked cdylib, before AGP strips it).
  record "rust_cdylib_${abi}_bytes=$(file_bytes "$SCRIPT_DIR/$so_rel")"
  record "rust_cdylib_${abi}_sha256=$(sha256_file "$SCRIPT_DIR/$so_rel")"
  if [ -x "$LLVM_READELF" ]; then
    load_align="$("$LLVM_READELF" -l "$SCRIPT_DIR/$so_rel" | awk '$1=="LOAD"{print $NF; exit}')"
    record "rust_cdylib_${abi}_load_align=$load_align"
    if [ "$abi" = "arm64-v8a" ] && [ "$load_align" != "0x4000" ]; then
      echo "error: arm64 cdylib LOAD align is $load_align (expected 0x4000 for 16 KB pages)" >&2
      exit 1
    fi
  fi
  echo "    ok (${seconds}s; $(file_bytes "$SCRIPT_DIR/$so_rel") bytes, unstripped of symbols)"
done
record "seconds_rust_total=$RUST_SECONDS_TOTAL"

# ---------------------------------------------------------------------------
# 2. Kotlin bindings from the arm64-v8a cdylib (library mode; metadata is
#    ABI-independent, so one generation feeds both per-ABI APKs).
# ---------------------------------------------------------------------------
GENERATED_ROOT="$SCRIPT_DIR/android/app/build/generated/uniffi/main/kotlin"
GENERATED_REL="dev/tivirust/spike/uniffi/bindings/tivirust_uniffi_spike.kt"
GENERATED_FILE="$GENERATED_ROOT/$GENERATED_REL"
BINDGEN_LOG="$LOG_DIR/bindgen.log"
echo "==> uniffi-bindgen generate (Kotlin, library mode)"
t0="$(now_ts)"
if ! ( cd "$SCRIPT_DIR/rust" && cargo run --quiet --locked --features uniffi-bindgen --bin uniffi-bindgen -- \
        generate "target/aarch64-linux-android/release/libtivirust_uniffi_spike.so" \
        --language kotlin --out-dir "$GENERATED_ROOT" --no-format ) >"$BINDGEN_LOG" 2>&1; then
  fail_with_log "$BINDGEN_LOG" "uniffi-bindgen"
fi
t1="$(now_ts)"
BINDGEN_SECONDS="$(elapsed_s "$t0" "$t1")"
[ -f "$GENERATED_FILE" ] || { echo "error: uniffi-bindgen did not write $GENERATED_REL" >&2; tail -n 40 "$BINDGEN_LOG" >&2; exit 1; }
mkdir -p "$OUT_DIR/generated-kotlin/$(dirname "$GENERATED_REL")"
cp "$GENERATED_FILE" "$OUT_DIR/generated-kotlin/$GENERATED_REL"
GENERATED_LINES="$(wc -l < "$GENERATED_FILE" | tr -d ' ')"
GENERATED_BYTES="$(file_bytes "$GENERATED_FILE")"
record "seconds_bindgen=$BINDGEN_SECONDS"
record "generated_kotlin_file=$GENERATED_REL"
record "generated_kotlin_lines=$GENERATED_LINES"
record "generated_kotlin_bytes=$GENERATED_BYTES"
record "generated_kotlin_sha256=$(sha256_file "$GENERATED_FILE")"
record "bindgen_klint=disabled (--no-format; ktlint is not installed)"
echo "    ok (${BINDGEN_SECONDS}s; $GENERATED_LINES lines, $GENERATED_BYTES bytes)"

# ---------------------------------------------------------------------------
# 3. Gradle: unsigned release APKs, one per ABI.
# ---------------------------------------------------------------------------
GRADLE_LOG="$LOG_DIR/gradle.log"
echo "==> gradle :app:assembleRelease (unsigned, one APK per ABI)"
t0="$(now_ts)"
if ! ( cd "$SCRIPT_DIR/android" && "$GRADLE_DIST/bin/gradle" --no-daemon --console=plain :app:assembleRelease ) >"$GRADLE_LOG" 2>&1; then
  fail_with_log "$GRADLE_LOG" "gradle assembleRelease"
fi
t1="$(now_ts)"
GRADLE_SECONDS="$(elapsed_s "$t0" "$t1")"
record "seconds_gradle=$GRADLE_SECONDS"
echo "    ok (${GRADLE_SECONDS}s; log: $GRADLE_LOG)"

# ---------------------------------------------------------------------------
# 4. Sign with apksigner (deterministic RSA PKCS#1 v1.5, v2 only) + verify.
# ---------------------------------------------------------------------------
SIGN_SECONDS_TOTAL=0
for i in 0 1 2; do
  [ "$i" -lt "${#ABIS[@]}" ] || break
  abi="${ABIS[$i]}"
  unsigned_src="$SCRIPT_DIR/android/app/build/outputs/apk/release/app-$abi-release-unsigned.apk"
  [ -f "$unsigned_src" ] || { echo "error: missing Gradle output $unsigned_src" >&2; exit 1; }
  unsigned_dst="$OUT_DIR/unsigned/app-$abi-release-unsigned.apk"
  signed_dst="$OUT_DIR/tivirust-uniffi-spike-0.1.0-$abi-release.apk"
  cp "$unsigned_src" "$unsigned_dst"

  echo "==> apksigner sign ($abi, v2 only, RSA PKCS#1 v1.5)"
  t0="$(now_ts)"
  if ! "$APKSIGNER" sign \
        --ks "$TIVIRUST_DEV_KEYSTORE" \
        --ks-type PKCS12 \
        --ks-key-alias "$TIVIRUST_DEV_KEY_ALIAS" \
        --ks-pass "env:TIVIRUST_DEV_KEYSTORE_PASSWORD" \
        --key-pass "env:TIVIRUST_DEV_KEY_PASSWORD" \
        --min-sdk-version 24 \
        --v1-signing-enabled false \
        --v2-signing-enabled true \
        --v3-signing-enabled false \
        --v4-signing-enabled false \
        --out "$signed_dst" "$unsigned_dst" >"$LOG_DIR/apksigner-sign-$abi.log" 2>&1; then
    fail_with_log "$LOG_DIR/apksigner-sign-$abi.log" "apksigner sign ($abi)"
  fi
  t1="$(now_ts)"
  sign_seconds="$(elapsed_s "$t0" "$t1")"
  SIGN_SECONDS_TOTAL="$(awk -v a="$SIGN_SECONDS_TOTAL" -v b="$sign_seconds" 'BEGIN { printf "%.2f", a + b }')"
  record "seconds_sign_$abi=$sign_seconds"

  if ! "$APKSIGNER" verify --verbose --print-certs "$signed_dst" >"$LOG_DIR/apksigner-verify-$abi.log" 2>&1; then
    fail_with_log "$LOG_DIR/apksigner-verify-$abi.log" "apksigner verify ($abi)"
  fi
  if ! "$ZIPALIGN" -c -P 16 4 "$signed_dst" >"$LOG_DIR/zipalign-$abi.log" 2>&1; then
    fail_with_log "$LOG_DIR/zipalign-$abi.log" "zipalign -c -P 16 4 ($abi)"
  fi

  # Sanity-check the APK: exactly the two expected native libs, only this ABI.
  unzip -l "$signed_dst" >"$LOG_DIR/unzip-$abi.log"
  grep -q "lib/$abi/libtivirust_uniffi_spike.so" "$LOG_DIR/unzip-$abi.log" || { echo "error: Rust .so missing from $abi APK" >&2; exit 1; }
  grep -q "lib/$abi/libjnidispatch.so" "$LOG_DIR/unzip-$abi.log" || { echo "error: JNA libjnidispatch.so missing from $abi APK" >&2; exit 1; }
  if grep -qE 'lib/(x86|x86_64|armeabi/|mips)' "$LOG_DIR/unzip-$abi.log"; then
    echo "error: unexpected ABI native library in $abi APK" >&2
    grep -E 'lib/' "$LOG_DIR/unzip-$abi.log" >&2
    exit 1
  fi
  native_so_count="$(grep -c '\.so$' "$LOG_DIR/unzip-$abi.log" || true)"
  [ "$native_so_count" = "2" ] || { echo "error: expected 2 .so files in $abi APK, found $native_so_count" >&2; exit 1; }

  signed_bytes="$(file_bytes "$signed_dst")"
  signed_sha="$(sha256_file "$signed_dst")"
  unsigned_sha="$(sha256_file "$unsigned_dst")"
  rust_so_apk_bytes="$(unzip -l "$signed_dst" | awk -v p="lib/$abi/libtivirust_uniffi_spike.so" '$4==p {print $1}')"
  jna_so_apk_bytes="$(unzip -l "$signed_dst" | awk -v p="lib/$abi/libjnidispatch.so" '$4==p {print $1}')"
  dex_bytes="$(unzip -l "$signed_dst" | awk '$4=="classes.dex" {print $1}')"
  record "apk_${abi}_file=tivirust-uniffi-spike-0.1.0-$abi-release.apk"
  record "apk_${abi}_bytes=$signed_bytes"
  record "apk_${abi}_sha256=$signed_sha"
  record "apk_${abi}_unsigned_bytes=$(file_bytes "$unsigned_dst")"
  record "apk_${abi}_unsigned_sha256=$unsigned_sha"
  record "apk_${abi}_rust_so_bytes=$rust_so_apk_bytes"
  record "apk_${abi}_jna_so_bytes=$jna_so_apk_bytes"
  record "apk_${abi}_classes_dex_bytes=$dex_bytes"
  record "apk_${abi}_native_libs=$(unzip -l "$signed_dst" | awk '/\.so$/ {print $4}' | paste -sd, -)"
  record "apk_${abi}_zipalign_16k=PASS"
  record "apk_${abi}_signature=PASS (v2 only, RSA 3072 PKCS#1 v1.5, dev cert)"
  echo "    ok: $signed_bytes bytes, sha256=$signed_sha"
done
record "seconds_sign_total=$SIGN_SECONDS_TOTAL"

BUILD_END="$(now_ts)"
TOTAL_SECONDS="$(elapsed_s "$BUILD_START" "$BUILD_END")"
record "seconds_total=$TOTAL_SECONDS"

# ---------------------------------------------------------------------------
# 5. Checksums for all artifacts + human-readable summary.
# ---------------------------------------------------------------------------
(
  cd "$OUT_DIR"
  : > SHA256SUMS
  for f in tivirust-uniffi-spike-0.1.0-*-release.apk unsigned/*.apk generated-kotlin/dev/tivirust/spike/uniffi/bindings/tivirust_uniffi_spike.kt; do
    [ -f "$f" ] && printf '%s  %s\n' "$(sha256_file "$f")" "$f" >> SHA256SUMS
  done
)

echo
echo "==> Build complete in ${TOTAL_SECONDS}s"
echo "    artifacts: $OUT_DIR"
for i in 0 1 2; do
  [ "$i" -lt "${#ABIS[@]}" ] || break
  abi="${ABIS[$i]}"
  apk="$OUT_DIR/tivirust-uniffi-spike-0.1.0-$abi-release.apk"
  printf '    %-12s %10s bytes  sha256=%s\n' "$abi" "$(file_bytes "$apk")" "$(sha256_file "$apk")"
done
echo "    metadata:  $OUT_DIR/build-meta.txt"
echo "    checksums: $OUT_DIR/SHA256SUMS"
echo "    logs:      $OUT_DIR/logs/"
