#!/usr/bin/env bash
# AG-003 UniFFI spike — reproducibility check: two clean builds, byte compare.
#
# Usage:
#   spikes/ffi/uniffi/repro.sh
#
# Writes artifacts to local/wave2-ffi/artifacts/uniffi/ (gitignored) unless
# ARTIFACTS_DIR points under spikes/ffi/uniffi/dist/ or
# local/wave2-ffi/artifacts/. Each run is a full clean build (project outputs
# removed; dependency caches kept). Exits non-zero if any artifact differs.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
ART="${ARTIFACTS_DIR:-$ROOT/local/wave2-ffi/artifacts/uniffi}"

case "$ART" in
  /*) ;;
  *) ART="$(pwd)/$ART" ;;
esac
case "$ART" in
  "$SCRIPT_DIR"/dist/*|"$ROOT"/local/wave2-ffi/artifacts/*) ;;
  *)
    echo "error: ARTIFACTS_DIR must be under spikes/ffi/uniffi/dist/ or local/wave2-ffi/artifacts/" >&2
    exit 2
    ;;
esac

if command -v sha256sum >/dev/null 2>&1; then
  sha256_file() { sha256sum "$1" | awk '{print $1}'; }
else
  sha256_file() { shasum -a 256 "$1" | awk '{print $1}'; }
fi
file_bytes() { wc -c < "$1" | tr -d ' '; }
meta_value() { sed -n "s/^$2=//p" "$1" | head -1; }

rm -rf "$ART/build-1" "$ART/build-2" "$ART/build-1.console.log" "$ART/build-2.console.log" "$ART/repro-summary.txt"
mkdir -p "$ART"

for run in 1 2; do
  echo "===== clean build $run/2 ====="
  "$SCRIPT_DIR/build.sh" --out "$ART/build-$run" 2>&1 | tee "$ART/build-$run.console.log"
done

SUMMARY="$ART/repro-summary.txt"
{
  echo "# AG-003 UniFFI spike — reproducibility summary (two clean builds)"
  echo "timestamp_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "artifacts_dir=$ART"
  echo "diag_signature=v2-only RSA-3072 PKCS#1 v1.5 via apksigner 36.0.0 (no AGP integrated signing)"
  echo "diag_rust_strip=debuginfo in Cargo release profile; AGP strips native libs when packaging"
  echo "seconds_total_build1=$(meta_value "$ART/build-1/build-meta.txt" seconds_total)"
  echo "seconds_total_build2=$(meta_value "$ART/build-2/build-meta.txt" seconds_total)"
  echo "seconds_rust_build1=$(meta_value "$ART/build-1/build-meta.txt" seconds_rust_total)"
  echo "seconds_rust_build2=$(meta_value "$ART/build-2/build-meta.txt" seconds_rust_total)"
  echo "seconds_bindgen_build1=$(meta_value "$ART/build-1/build-meta.txt" seconds_bindgen)"
  echo "seconds_bindgen_build2=$(meta_value "$ART/build-2/build-meta.txt" seconds_bindgen)"
  echo "seconds_gradle_build1=$(meta_value "$ART/build-1/build-meta.txt" seconds_gradle)"
  echo "seconds_gradle_build2=$(meta_value "$ART/build-2/build-meta.txt" seconds_gradle)"
} > "$SUMMARY"

status=0
compare() {
  local kind="$1" rel="$2"
  local a="$ART/build-1/$rel" b="$ART/build-2/$rel"
  local ha hb result
  if [ ! -f "$a" ] || [ ! -f "$b" ]; then
    echo "MISSING $kind $rel" | tee -a "$SUMMARY"
    status=1
    return 0
  fi
  ha="$(sha256_file "$a")"
  hb="$(sha256_file "$b")"
  if cmp -s "$a" "$b"; then result="yes"; else result="no"; status=1; fi
  {
    echo "${kind}_sha256_build1=$ha"
    echo "${kind}_sha256_build2=$hb"
    echo "${kind}_bytes=$(file_bytes "$a")"
    echo "${kind}_byte_identical=$result"
  } >> "$SUMMARY"
  printf '  %-28s %-10s bytes=%s\n' "$kind" "$([ "$result" = yes ] && echo IDENTICAL || echo DIFFERS)" "$(file_bytes "$a")"
  if [ "$result" = no ]; then
    echo "    build1 sha256=$ha"
    echo "    build2 sha256=$hb"
    cmp -l "$a" "$b" 2>/dev/null | head -20 > "$ART/diff-$kind.txt" || true
    unzip -l "$a" > "$ART/unzip-$kind-build1.txt" 2>/dev/null || true
    unzip -l "$b" > "$ART/unzip-$kind-build2.txt" 2>/dev/null || true
    diff -u "$ART/unzip-$kind-build1.txt" "$ART/unzip-$kind-build2.txt" > "$ART/unzip-$kind.diff" 2>/dev/null || true
  fi
}

echo
echo "==> byte comparison (build-1 vs build-2)"
for abi in arm64-v8a armeabi-v7a; do
  compare "apk_${abi}" "tivirust-uniffi-spike-0.1.0-${abi}-release.apk"
  compare "unsigned_${abi}" "unsigned/app-${abi}-release-unsigned.apk"
done
compare "generated_kotlin" "generated-kotlin/dev/tivirust/spike/uniffi/bindings/tivirust_uniffi_spike.kt"

if [ "$status" -eq 0 ]; then
  echo "reproducible=yes" >> "$SUMMARY"
  echo
  echo "==> RESULT: all artifacts are byte-identical across the two clean builds"
else
  echo "reproducible=no" >> "$SUMMARY"
  echo
  echo "==> RESULT: differences found; see $ART/repro-summary.txt and diff files" >&2
fi
echo "    summary: $SUMMARY"
exit "$status"
