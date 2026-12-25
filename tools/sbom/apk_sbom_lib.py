#!/usr/bin/env python3
"""Shared model and deterministic assembly for the TiviRust APK/spike SBOM.

Profile ``tivirust-apk-cdx-1.5-subset-v1`` is a documented, deliberately
restricted CycloneDX 1.5 JSON subset for the packaging spike APKs. It is
separate from the workspace profile (``tivirust-cdx-1.5-subset-v1``): the root
SBOM generator, validator, artifact and tests are not modified by this module.

Inputs (versioned, deterministic):

* ``docs/compliance/sbom/apk-artifacts.json`` - measured facts of the real
  clean builds (names, ABIs, sizes, SHA-256, native-library/DEX hashes,
  signature, reproducibility, DEX package inventory). APKs themselves are not
  versioned in Git.
* ``docs/compliance/sbom/apk-spike-inventory.json`` - declared runtime
  components, build-only tools and dependency relations for the spike.

The generator reads those two files, cross-checks them against the repository
manifests/Gradle pins, and emits a canonical JSON document with a UUIDv5
``serialNumber`` derived from the inputs and no timestamps. Only the Python
standard library is used; no network, no Cargo/Gradle invocation.

Output: ``docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json``.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from pathlib import Path
from typing import Any

import mini_toml
from sbom_lib import SbomError, parse_cargo_lock

BOM_FORMAT = "CycloneDX"
SPEC_VERSION = "1.5"
BOM_VERSION = 1
SBOM_PROFILE = "tivirust-apk-cdx-1.5-subset-v1"
GENERATOR_NAME = "tivirust-apk-sbom-generator"
GENERATOR_VERSION = "0.1.0"
PROJECT_LICENSE = "GPL-3.0-or-later"

DEFAULT_ARTIFACTS_RELPATH = "docs/compliance/sbom/apk-artifacts.json"
DEFAULT_INVENTORY_RELPATH = "docs/compliance/sbom/apk-spike-inventory.json"
DEFAULT_ARTIFACT_RELPATH = "docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json"

APP_ID = "dev.tivirust.spike.packaging"
APP_VERSION = "0.1.0-spike"
APP_VERSION_CODE = 1
ROOT_REF = "spike:tivirust-packaging-app"

ABIS = ("arm64-v8a", "armeabi-v7a")
APK_NAMES = {abi: f"tivirust-packaging-spike-{abi}.apk" for abi in ABIS}
ARTIFACT_REFS = {abi: f"artifact:tivirust-apk:{abi}" for abi in ABIS}
NATIVE_SO = "libtivirust_packaging_spike.so"
NATIVE_PATHS = {abi: f"lib/{abi}/{NATIVE_SO}" for abi in ABIS}
RUST_TARGETS = {
    "arm64-v8a": "aarch64-linux-android",
    "armeabi-v7a": "armv7-linux-androideabi",
}
RUST_STD_REFS = {
    "arm64-v8a": "spike:rust-std-aarch64-linux-android",
    "armeabi-v7a": "spike:rust-std-armv7-linux-androideabi",
}

EXPECTED_CERT_SHA256 = "c74b554d946060653fc6aa2e28d126ad608e3467599c01587737e3d7a4168b5a"
EXPECTED_DEX_PACKAGES = (
    "dev.tivirust.spike.packaging",
    "kotlin",
    "org.jetbrains.annotations",
    "org.intellij.lang.annotations",
)
EXPECTED_TOOLS_OBSERVED = {
    "app_metadata.androidGradlePluginVersion": "8.7.3",
    "kotlin_tooling_metadata.buildSystemVersion": "8.9",
    "kotlin_tooling_metadata.buildPluginVersion": "2.1.20",
}

# role -> expected facts. ``count`` 2 means one per ABI. ``purl`` is the
# expected purl AND bom-ref when present.
EXPECTED_RUNTIME: dict[str, dict[str, Any]] = {
    "kotlin-host": {
        "ref": "spike:tivirust-packaging-android-host",
        "name": "tivirust-packaging-spike-android-host",
        "type": "library",
        "version": "0.1.0-spike",
        "license": "GPL-3.0-or-later",
        "bundling": "dex",
        "count": 1,
        "source_path": "spikes/packaging/android",
    },
    "rust-crate": {
        "ref": "spike:tivirust-packaging-rust-crate",
        "name": "tivirust-packaging-spike",
        "type": "library",
        "version": "0.1.0",
        "license": "GPL-3.0-or-later",
        "bundling": "native-static",
        "count": 1,
        "source_path": "spikes/packaging/rust",
    },
    "native-library": {
        "refs": {
            "arm64-v8a": "spike:tivirust-packaging-native-arm64-v8a",
            "armeabi-v7a": "spike:tivirust-packaging-native-armeabi-v7a",
        },
        "name": "libtivirust_packaging_spike.so",
        "type": "library",
        "version": "0.1.0",
        "license": "GPL-3.0-or-later",
        "bundling": "native",
        "count": 2,
    },
    "rust-parser": {
        "ref": "pkg:cargo/tivirust-m3u@0.1.0",
        "name": "tivirust-m3u",
        "type": "library",
        "version": "0.1.0",
        "license": "GPL-3.0-or-later",
        "bundling": "native-static",
        "count": 1,
        "purl": "pkg:cargo/tivirust-m3u@0.1.0",
        "source_path": "crates/tivirust-m3u",
    },
    "rust-core": {
        "ref": "pkg:cargo/tivirust-core@0.1.0",
        "name": "tivirust-core",
        "type": "library",
        "version": "0.1.0",
        "license": "GPL-3.0-or-later",
        "bundling": "native-static",
        "count": 1,
        "purl": "pkg:cargo/tivirust-core@0.1.0",
        "source_path": "crates/tivirust-core",
    },
    "kotlin-stdlib": {
        "ref": "pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20",
        "name": "kotlin-stdlib",
        "type": "library",
        "version": "2.1.20",
        "license": "Apache-2.0",
        "bundling": "dex",
        "count": 1,
        "purl": "pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20",
    },
    "annotations": {
        "ref": "pkg:maven/org.jetbrains/annotations@13.0",
        "name": "annotations",
        "type": "library",
        "version": "13.0",
        "license": "Apache-2.0",
        "bundling": "dex",
        "count": 1,
        "purl": "pkg:maven/org.jetbrains/annotations@13.0",
    },
    "rust-std": {
        "refs": {
            "arm64-v8a": "spike:rust-std-aarch64-linux-android",
            "armeabi-v7a": "spike:rust-std-armv7-linux-androideabi",
        },
        "name": "rust-std",
        "type": "library",
        "version": "1.98.1",
        "license": "MIT OR Apache-2.0",
        "bundling": "native-static",
        "count": 2,
    },
}

# role -> expected tool facts. Order in the inventory must match this order.
EXPECTED_TOOLS: dict[str, dict[str, str]] = {
    "gradle": {"type": "application", "name": "Gradle", "version": "8.9", "license": "Apache-2.0"},
    "android-gradle-plugin": {
        "type": "library",
        "name": "Android Gradle Plugin (AGP)",
        "version": "8.7.3",
        "license": "Apache-2.0",
    },
    "kotlin-gradle-plugin": {
        "type": "library",
        "name": "Kotlin Gradle Plugin",
        "version": "2.1.20",
        "license": "Apache-2.0",
    },
    "jdk": {"type": "application", "name": "Oracle JDK", "version": "21.0.9", "license": "LicenseRef-Oracle-JDK-NFTC"},
    "android-ndk": {
        "type": "application",
        "name": "Android NDK",
        "version": "27.1.12297006",
        "license": "Apache-2.0",
    },
    "rustc": {"type": "application", "name": "rustc", "version": "1.98.1", "license": "MIT OR Apache-2.0"},
    "cargo": {"type": "application", "name": "cargo", "version": "1.98.1", "license": "MIT OR Apache-2.0"},
    "rust-target-aarch64-linux-android": {
        "type": "library",
        "name": "Rust standard library target (aarch64-linux-android)",
        "version": "1.98.1",
        "license": "MIT OR Apache-2.0",
    },
    "rust-target-armv7-linux-androideabi": {
        "type": "library",
        "name": "Rust standard library target (armv7-linux-androideabi)",
        "version": "1.98.1",
        "license": "MIT OR Apache-2.0",
    },
    "android-platform": {
        "type": "library",
        "name": "Android SDK Platform 35",
        "version": "35",
        "license": "LicenseRef-Android-SDK",
    },
    "android-build-tools": {
        "type": "application",
        "name": "Android SDK Build-Tools",
        "version": "35.0.0",
        "license": "LicenseRef-Android-SDK",
    },
    "apksigner": {
        "type": "application",
        "name": "apksigner",
        "version": "0.9",
        "license": "LicenseRef-Android-SDK",
    },
    "zipalign": {
        "type": "application",
        "name": "zipalign",
        "version": "35.0.0",
        "license": "LicenseRef-Android-SDK",
    },
}

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
REF_RE = re.compile(r"^[A-Za-z0-9._:@/+~-]+$")
PURL_RE = re.compile(r"^pkg:[a-z]+/[A-Za-z0-9._+@/-]+$")
FORBIDDEN_STRING_PATTERNS = (
    (re.compile(r"/Users/[A-Za-z0-9._-]+/"), "absolute local user path"),
    (re.compile(r"/home/[A-Za-z0-9._-]+/"), "absolute local user path"),
    (re.compile(r"[A-Za-z]:\\\\Users\\\\[A-Za-z0-9._-]+\\\\"), "absolute local user path"),
    (re.compile(r"file://"), "file:// URI"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"), "ISO timestamp"),
)
FORBIDDEN_KEYS = {
    "timestamp",
    "commit",
    "gitHead",
    "revision",
    "lifecycles",
    "annotations",
    "signature",
    "vulnerabilities",
    "services",
    "compositions",
}


class ApkSbomError(RuntimeError):
    """Raised when APK SBOM inputs or artifacts are invalid or inconsistent."""


def default_root() -> Path:
    """Repository root inferred from this script's location."""
    return Path(__file__).resolve().parent.parent.parent


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def display_path(path: Path, root: Path) -> str:
    """Return a repository-relative POSIX path when possible, else the path."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ApkSbomError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _load_json_object(path: Path, label: str) -> tuple[dict[str, Any], bytes]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ApkSbomError(f"cannot read {label} ({path}): {exc}") from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ApkSbomError(f"{label} is not valid UTF-8: {exc}") from exc
    try:
        value = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except ApkSbomError:
        raise
    except json.JSONDecodeError as exc:
        raise ApkSbomError(f"{label} is not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ApkSbomError(f"{label} must be a JSON object")
    return value, raw


def _fail(message: str) -> None:
    raise ApkSbomError(message)


def _require(condition: bool, message: str) -> None:
    if not condition:
        _fail(message)


def _require_str(value: Any, where: str, *, allow_empty: bool = False) -> str:
    _require(isinstance(value, str), f"{where}: expected a string")
    if not allow_empty:
        _require(value.strip() != "", f"{where}: must not be empty")
    return value


def _require_int(value: Any, where: str, *, minimum: int = 0) -> int:
    _require(isinstance(value, int) and not isinstance(value, bool), f"{where}: expected an integer")
    _require(value >= minimum, f"{where}: must be >= {minimum}")
    return value


def _require_bool(value: Any, where: str) -> bool:
    _require(isinstance(value, bool), f"{where}: expected a boolean")
    return value


def _require_sha256(value: Any, where: str) -> str:
    text = _require_str(value, where)
    _require(bool(SHA256_RE.fullmatch(text)), f"{where}: expected a lowercase SHA-256 hex digest")
    return text


def _require_keys(obj: Any, expected: tuple[str, ...], where: str) -> dict[str, Any]:
    _require(isinstance(obj, dict), f"{where}: expected an object")
    actual = tuple(obj.keys())
    _require(
        actual == expected,
        f"{where}: keys/order must be {list(expected)}, found {list(actual)}",
    )
    return obj


def _require_keys_set(obj: Any, required: tuple[str, ...], optional: tuple[str, ...], where: str) -> dict[str, Any]:
    _require(isinstance(obj, dict), f"{where}: expected an object")
    missing = sorted(set(required) - set(obj))
    unknown = sorted(set(obj) - set(required) - set(optional))
    _require(not missing, f"{where}: missing keys {missing}")
    _require(not unknown, f"{where}: unexpected keys {unknown}")
    return obj


def _require_sorted_unique_strings(value: Any, where: str) -> list[str]:
    _require(isinstance(value, list), f"{where}: expected an array")
    for index, item in enumerate(value):
        _require_str(item, f"{where}[{index}]")
    _require(value == sorted(set(value)), f"{where}: must be sorted and unique")
    return value


def _check_relative_path(value: Any, where: str) -> str:
    text = _require_str(value, where)
    _require(not text.startswith("/"), f"{where}: must be a repository-relative path")
    _require("\\" not in text, f"{where}: must use POSIX separators")
    _require(".." not in text.split("/"), f"{where}: must not contain '..'")
    return text


def load_inputs(
    root: Path,
    artifacts_path: Path | None = None,
    inventory_path: Path | None = None,
) -> dict[str, Any]:
    """Load the two versioned inputs for the APK SBOM (optional path overrides)."""
    if artifacts_path is None:
        artifacts_path = root / DEFAULT_ARTIFACTS_RELPATH
    if inventory_path is None:
        inventory_path = root / DEFAULT_INVENTORY_RELPATH
    artifacts, artifacts_raw = _load_json_object(artifacts_path, "apk-artifacts.json")
    inventory, inventory_raw = _load_json_object(inventory_path, "apk-spike-inventory.json")
    return {
        "root": root,
        "artifacts": artifacts,
        "inventory": inventory,
        "artifacts_raw": artifacts_raw,
        "inventory_raw": inventory_raw,
        "artifacts_sha256": sha256_bytes(artifacts_raw),
        "inventory_sha256": sha256_bytes(inventory_raw),
    }


def _validate_artifacts(inputs: dict[str, Any]) -> None:
    artifacts = inputs["artifacts"]
    _require_keys(
        artifacts,
        (
            "schema",
            "profile",
            "spike",
            "artifact_selection",
            "reproducibility",
            "builds",
            "artifacts",
            "inspection",
        ),
        "apk-artifacts",
    )
    _require(artifacts["schema"] == "tivirust-apk-artifacts-v1", "apk-artifacts.schema: unexpected value")
    _require(artifacts["profile"] == SBOM_PROFILE, "apk-artifacts.profile: unexpected value")

    spike = _require_keys_set(
        artifacts["spike"], ("applicationId", "versionName", "versionCode", "license"), (), "apk-artifacts.spike"
    )
    _require(spike["applicationId"] == APP_ID, "apk-artifacts.spike.applicationId: unexpected value")
    _require(spike["versionName"] == APP_VERSION, "apk-artifacts.spike.versionName: unexpected value")
    _require(spike["versionCode"] == APP_VERSION_CODE, "apk-artifacts.spike.versionCode: unexpected value")
    _require(spike["license"] == PROJECT_LICENSE, "apk-artifacts.spike.license: unexpected value")

    selection = _require_keys_set(
        artifacts["artifact_selection"],
        ("policy", "versioned", "source", "evidence"),
        (),
        "apk-artifacts.artifact_selection",
    )
    _require(selection["versioned"] is False, "apk-artifacts.artifact_selection.versioned must be false")
    _require(selection["source"] == "spikes/packaging/build.sh", "apk-artifacts.artifact_selection.source: unexpected value")
    _check_relative_path(selection["evidence"], "apk-artifacts.artifact_selection.evidence")
    _require_str(selection["policy"], "apk-artifacts.artifact_selection.policy")

    repro = _require_keys_set(
        artifacts["reproducibility"],
        (
            "byte_identical",
            "builds_compared",
            "signed_apk_identical",
            "unsigned_apk_identical",
            "zip_timestamp",
            "vcs_metadata",
            "scope",
            "signing_notes",
            "evidence",
        ),
        (),
        "apk-artifacts.reproducibility",
    )
    byte_identical = _require_bool(repro["byte_identical"], "apk-artifacts.reproducibility.byte_identical")
    _require(repro["builds_compared"] == ["run1", "run2"], "apk-artifacts.reproducibility.builds_compared must be [run1, run2]")
    signed_identical = _require_bool(repro["signed_apk_identical"], "apk-artifacts.reproducibility.signed_apk_identical")
    unsigned_identical = _require_bool(repro["unsigned_apk_identical"], "apk-artifacts.reproducibility.unsigned_apk_identical")
    _require(byte_identical == (signed_identical and unsigned_identical), "apk-artifacts.reproducibility flags are inconsistent")
    _require(byte_identical is True, "apk-artifacts.reproducibility.byte_identical must be true for this snapshot")
    _require_str(repro["zip_timestamp"], "apk-artifacts.reproducibility.zip_timestamp")
    _require_str(repro["vcs_metadata"], "apk-artifacts.reproducibility.vcs_metadata")
    _require_str(repro["scope"], "apk-artifacts.reproducibility.scope")
    _require_str(repro["signing_notes"], "apk-artifacts.reproducibility.signing_notes")
    _check_relative_path(repro["evidence"], "apk-artifacts.reproducibility.evidence")

    builds = artifacts["builds"]
    _require(isinstance(builds, list) and len(builds) == 2, "apk-artifacts.builds: expected exactly 2 builds")
    _require([b.get("id") for b in builds] == ["run1", "run2"], "apk-artifacts.builds: ids must be run1, run2")
    build_by_id: dict[str, dict[str, Any]] = {}
    for build in builds:
        where = f"apk-artifacts.builds[{build.get('id')}]"
        _require_keys_set(build, ("id", "started_utc", "finished_utc", "seconds", "artifacts", "unsigned"), (), where)
        started = _require_str(build["started_utc"], f"{where}.started_utc")
        finished = _require_str(build["finished_utc"], f"{where}.finished_utc")
        _require(started <= finished, f"{where}: started_utc must not be after finished_utc")
        seconds = _require_keys_set(build["seconds"], ("total", "rust", "gradle"), (), f"{where}.seconds")
        total = _require_int(seconds["total"], f"{where}.seconds.total", minimum=1)
        rust = _require_int(seconds["rust"], f"{where}.seconds.rust", minimum=0)
        gradle = _require_int(seconds["gradle"], f"{where}.seconds.gradle", minimum=0)
        _require(total >= rust + gradle, f"{where}.seconds: total must be >= rust + gradle")
        for field in ("artifacts", "unsigned"):
            entries = _require_keys_set(build[field], ABIS, (), f"{where}.{field}")
            for abi in ABIS:
                entry = _require_keys_set(entries[abi], ("bytes", "sha256"), (), f"{where}.{field}.{abi}")
                _require_int(entry["bytes"], f"{where}.{field}.{abi}.bytes", minimum=1)
                _require_sha256(entry["sha256"], f"{where}.{field}.{abi}.sha256")
        build_by_id[build["id"]] = build

    for field in ("artifacts", "unsigned"):
        for abi in ABIS:
            a = build_by_id["run1"][field][abi]
            b = build_by_id["run2"][field][abi]
            same = a == b
            expected_same = byte_identical if field == "artifacts" else unsigned_identical
            _require(
                same == expected_same,
                f"apk-artifacts.reproducibility: {field}.{abi} equality does not match the declared flags",
            )

    artifact_list = artifacts["artifacts"]
    _require(isinstance(artifact_list, list) and len(artifact_list) == 2, "apk-artifacts.artifacts: expected 2 artifacts")
    _require([a.get("abi") for a in artifact_list] == list(ABIS), "apk-artifacts.artifacts: order must be arm64-v8a, armeabi-v7a")
    inspection = artifacts["inspection"]
    _require_keys(
        inspection,
        (
            "dex_packages",
            "dex_total_declared_classes",
            "dex_identical_across_abis",
            "classes_dex",
            "artifact_entry_counts",
            "manifest",
            "native_libraries",
            "tools_observed_in_apk",
        ),
        "apk-artifacts.inspection",
    )
    _require(inspection["dex_identical_across_abis"] is True, "apk-artifacts.inspection.dex_identical_across_abis must be true")
    dex_packages = inspection["dex_packages"]
    _require(isinstance(dex_packages, dict), "apk-artifacts.inspection.dex_packages: expected an object")
    _require(
        list(dex_packages.keys()) == list(EXPECTED_DEX_PACKAGES),
        f"apk-artifacts.inspection.dex_packages: expected packages {list(EXPECTED_DEX_PACKAGES)}",
    )
    declared_total = 0
    for package, counts in dex_packages.items():
        where = f"apk-artifacts.inspection.dex_packages[{package}]"
        _require_keys_set(counts, ("declared_classes", "methods", "bytes"), (), where)
        declared_total += _require_int(counts["declared_classes"], f"{where}.declared_classes", minimum=1)
        _require_int(counts["methods"], f"{where}.methods", minimum=1)
        _require_int(counts["bytes"], f"{where}.bytes", minimum=1)
    _require(
        inspection["dex_total_declared_classes"] == declared_total,
        "apk-artifacts.inspection.dex_total_declared_classes: must equal the sum of dex_packages",
    )
    _require(_require_int(inspection["dex_total_declared_classes"], "apk-artifacts.inspection.dex_total_declared_classes", minimum=1) > 0, "empty DEX evidence")

    classes_dex = _require_keys_set(
        inspection["classes_dex"], ("path", "bytes", "sha256"), (), "apk-artifacts.inspection.classes_dex"
    )
    _require(classes_dex["path"] == "classes.dex", "apk-artifacts.inspection.classes_dex.path must be classes.dex")
    _require_int(classes_dex["bytes"], "apk-artifacts.inspection.classes_dex.bytes", minimum=1)
    _require_sha256(classes_dex["sha256"], "apk-artifacts.inspection.classes_dex.sha256")

    entry_counts = _require_keys_set(
        inspection["artifact_entry_counts"], ABIS, (), "apk-artifacts.inspection.artifact_entry_counts"
    )
    for abi in ABIS:
        _require_int(entry_counts[abi], f"apk-artifacts.inspection.artifact_entry_counts.{abi}", minimum=1)

    manifest = _require_keys_set(
        inspection["manifest"],
        ("package", "versionCode", "versionName", "minSdk", "targetSdk", "compileSdk", "permissions"),
        (),
        "apk-artifacts.inspection.manifest",
    )
    _require(manifest["package"] == APP_ID, "apk-artifacts.inspection.manifest.package: unexpected value")
    _require(manifest["versionCode"] == APP_VERSION_CODE, "apk-artifacts.inspection.manifest.versionCode: unexpected value")
    _require(manifest["versionName"] == APP_VERSION, "apk-artifacts.inspection.manifest.versionName: unexpected value")
    _require(manifest["minSdk"] == 24, "apk-artifacts.inspection.manifest.minSdk: expected 24")
    _require(manifest["targetSdk"] == 35, "apk-artifacts.inspection.manifest.targetSdk: expected 35")
    _require(manifest["compileSdk"] == 35, "apk-artifacts.inspection.manifest.compileSdk: expected 35")
    _require(manifest["permissions"] == [], "apk-artifacts.inspection.manifest.permissions: expected []")

    native_libs = _require_keys_set(
        inspection["native_libraries"], ABIS, (), "apk-artifacts.inspection.native_libraries"
    )
    for abi in ABIS:
        where = f"apk-artifacts.inspection.native_libraries.{abi}"
        lib = _require_keys_set(native_libs[abi], ("path", "bytes", "sha256"), (), where)
        _require(lib["path"] == NATIVE_PATHS[abi], f"{where}.path: expected {NATIVE_PATHS[abi]}")
        _require_int(lib["bytes"], f"{where}.bytes", minimum=1)
        _require_sha256(lib["sha256"], f"{where}.sha256")

    tools_observed = inspection["tools_observed_in_apk"]
    _require(isinstance(tools_observed, dict) and tools_observed == EXPECTED_TOOLS_OBSERVED, "apk-artifacts.inspection.tools_observed_in_apk: unexpected values")

    for artifact in artifact_list:
        abi = artifact["abi"]
        where = f"apk-artifacts.artifacts[{abi}]"
        _require_keys_set(
            artifact,
            (
                "bom_ref",
                "name",
                "abi",
                "bytes",
                "sha256",
                "selected_build",
                "signature",
                "native_library",
                "classes_dex",
                "entry_count",
                "evidence",
            ),
            (),
            where,
        )
        _require(artifact["bom_ref"] == ARTIFACT_REFS[abi], f"{where}.bom_ref: expected {ARTIFACT_REFS[abi]}")
        _require(artifact["name"] == APK_NAMES[abi], f"{where}.name: expected {APK_NAMES[abi]}")
        _require_str(artifact["selected_build"], f"{where}.selected_build")
        _require(artifact["selected_build"] in build_by_id, f"{where}.selected_build: unknown build")
        selected = build_by_id[artifact["selected_build"]]["artifacts"][abi]
        _require_int(artifact["bytes"], f"{where}.bytes", minimum=1)
        _require_sha256(artifact["sha256"], f"{where}.sha256")
        _require(artifact["bytes"] == selected["bytes"] and artifact["sha256"] == selected["sha256"], f"{where}: does not match selected build")
        sig = _require_keys_set(
            artifact["signature"],
            ("scheme", "key_algorithm", "key_bits", "v1", "v2", "v3", "v4", "certificate_sha256"),
            (),
            f"{where}.signature",
        )
        _require(sig["scheme"] == "APK Signature Scheme v2 only", f"{where}.signature.scheme: unexpected value")
        _require(sig["key_algorithm"] == "RSA", f"{where}.signature.key_algorithm: expected RSA")
        _require(sig["key_bits"] == 3072, f"{where}.signature.key_bits: expected 3072")
        _require((sig["v1"], sig["v2"], sig["v3"], sig["v4"]) == (False, True, False, False), f"{where}.signature: expected v2-only scheme")
        _require(sig["certificate_sha256"] == EXPECTED_CERT_SHA256, f"{where}.signature.certificate_sha256: unexpected value")
        _require(artifact["native_library"] == native_libs[abi], f"{where}.native_library: must match inspection.native_libraries.{abi}")
        _require(artifact["classes_dex"] == classes_dex, f"{where}.classes_dex: must match inspection.classes_dex")
        _require(artifact["entry_count"] == entry_counts[abi], f"{where}.entry_count: must match inspection.artifact_entry_counts.{abi}")
        _check_relative_path(artifact["evidence"], f"{where}.evidence")


def _validate_project_cross_checks(inputs: dict[str, Any]) -> None:
    """Anchor the declared components/versions to real repository files."""
    root = inputs["root"]
    expected_workspace_version = "0.1.0"
    expected_workspace_license = PROJECT_LICENSE

    root_manifest = root / "Cargo.toml"
    try:
        root_data = mini_toml.parse_toml_subset(root_manifest.read_text(encoding="utf-8"), "Cargo.toml")
    except (OSError, mini_toml.TomlSubsetError) as exc:
        raise ApkSbomError(f"cannot read root Cargo.toml for cross-checks: {exc}") from exc
    workspace_package = root_data.get("workspace", {}).get("package", {})
    _require(
        workspace_package.get("version") == expected_workspace_version,
        "root Cargo.toml [workspace.package].version does not match the inventory (0.1.0)",
    )
    _require(
        workspace_package.get("license") == expected_workspace_license,
        "root Cargo.toml [workspace.package].license does not match GPL-3.0-or-later",
    )

    for name, path in (("tivirust-m3u", "crates/tivirust-m3u/Cargo.toml"), ("tivirust-core", "crates/tivirust-core/Cargo.toml")):
        manifest_path = root / path
        try:
            data = mini_toml.parse_toml_subset(manifest_path.read_text(encoding="utf-8"), path)
        except (OSError, mini_toml.TomlSubsetError) as exc:
            raise ApkSbomError(f"cannot read {path} for cross-checks: {exc}") from exc
        package = data.get("package", {})
        _require(package.get("name") == name, f"{path}: package.name must be {name}")
        _require(package.get("version") == {"workspace": True}, f"{path}: version must inherit from the workspace")
        _require(package.get("license") == {"workspace": True}, f"{path}: license must inherit from the workspace")

    spike_manifest = root / "spikes/packaging/rust/Cargo.toml"
    try:
        spike_data = mini_toml.parse_toml_subset(spike_manifest.read_text(encoding="utf-8"), "spikes/packaging/rust/Cargo.toml")
    except (OSError, mini_toml.TomlSubsetError) as exc:
        raise ApkSbomError(f"cannot read spikes/packaging/rust/Cargo.toml: {exc}") from exc
    spike_package = spike_data.get("package", {})
    _require(spike_package.get("name") == "tivirust-packaging-spike", "spike Cargo.toml: unexpected package.name")
    _require(spike_package.get("version") == "0.1.0", "spike Cargo.toml: unexpected package.version")
    _require(spike_package.get("license") == PROJECT_LICENSE, "spike Cargo.toml: unexpected package.license")
    spike_deps = spike_data.get("dependencies", {})
    _require(
        spike_deps.get("tivirust-m3u", {}).get("path") == "../../../crates/tivirust-m3u",
        "spike Cargo.toml: tivirust-m3u must be a path dependency to crates/tivirust-m3u",
    )
    _require(set(spike_deps) == {"tivirust-m3u"}, "spike Cargo.toml: only the local tivirust-m3u dependency is expected")

    lock_path = root / "spikes/packaging/rust/Cargo.lock"
    try:
        lock = parse_cargo_lock(lock_path.read_text(encoding="utf-8"))
    except (OSError, SbomError) as exc:
        raise ApkSbomError(f"cannot parse spikes/packaging/rust/Cargo.lock: {exc}") from exc
    packages = {entry["name"]: entry for entry in lock["packages"]}
    _require(
        set(packages) == {"tivirust-core", "tivirust-m3u", "tivirust-packaging-spike"},
        f"spike Cargo.lock: expected exactly the three local packages, found {sorted(packages)}",
    )
    for name in packages:
        _require("source" not in packages[name], f"spike Cargo.lock: external package {name} is not covered by this profile")
    _require(packages["tivirust-core"]["dependencies"] == [], "spike Cargo.lock: tivirust-core must have no dependencies")
    _require(packages["tivirust-core"]["version"] == "0.1.0", "spike Cargo.lock: unexpected tivirust-core version")
    _require(packages["tivirust-m3u"]["dependencies"] == ["tivirust-core"], "spike Cargo.lock: tivirust-m3u must depend on tivirust-core")
    _require(packages["tivirust-m3u"]["version"] == "0.1.0", "spike Cargo.lock: unexpected tivirust-m3u version")
    _require(packages["tivirust-packaging-spike"]["dependencies"] == ["tivirust-m3u"], "spike Cargo.lock: spike must depend on tivirust-m3u")
    _require(packages["tivirust-packaging-spike"]["version"] == "0.1.0", "spike Cargo.lock: unexpected spike version")

    gradle_root = root / "spikes/packaging/android/build.gradle.kts"
    gradle_app = root / "spikes/packaging/android/app/build.gradle.kts"
    try:
        root_gradle_text = gradle_root.read_text(encoding="utf-8")
        app_gradle_text = gradle_app.read_text(encoding="utf-8")
    except OSError as exc:
        raise ApkSbomError(f"cannot read Gradle build scripts for cross-checks: {exc}") from exc
    for pattern, label in (
        (r'id\("com\.android\.application"\)\s+version\s+"8\.7\.3"', "AGP 8.7.3 pin"),
        (r'id\("org\.jetbrains\.kotlin\.android"\)\s+version\s+"2\.1\.20"', "Kotlin 2.1.20 pin"),
    ):
        _require(re.search(pattern, root_gradle_text) is not None, f"build.gradle.kts: missing {label}")
    for pattern, label in (
        (r"compileSdk\s*=\s*35", "compileSdk = 35"),
        (r"minSdk\s*=\s*24", "minSdk = 24"),
        (r"targetSdk\s*=\s*35", "targetSdk = 35"),
        (r'buildToolsVersion\s*=\s*"35\.0\.0"', "buildToolsVersion = 35.0.0"),
        (r'Kotlin-stdlib:2\.1\.20|kotlin-stdlib:2\.1\.20', "kotlin-stdlib:2.1.20"),
        (r'applicationId\s*=\s*"dev\.tivirust\.spike\.packaging"', "applicationId"),
        (r"isMinifyEnabled\s*=\s*false", "isMinifyEnabled = false"),
    ):
        _require(re.search(pattern, app_gradle_text) is not None, f"app/build.gradle.kts: missing {label}")
    _require(
        (root / "spikes/packaging/build.sh").is_file(),
        "spikes/packaging/build.sh is missing",
    )


def _validate_runtime_components(inputs: dict[str, Any]) -> None:
    inventory = inputs["inventory"]
    root = inputs["root"]
    components = inventory["runtime_components"]
    _require(isinstance(components, list) and components, "apk-inventory.runtime_components: expected a non-empty array")

    by_role: dict[str, list[dict[str, Any]]] = {}
    seen_refs: set[str] = set()
    for index, component in enumerate(components):
        where = f"apk-inventory.runtime_components[{index}]"
        _require_keys_set(
            component,
            ("bom_ref", "role", "type", "name", "version", "description", "license", "bundling", "evidence"),
            ("abi", "purl", "source_path", "source", "artifact_ref"),
            where,
        )
        bom_ref = _require_str(component["bom_ref"], f"{where}.bom_ref")
        _require(bool(REF_RE.fullmatch(bom_ref)), f"{where}.bom_ref: invalid characters")
        _require(bom_ref not in seen_refs, f"{where}.bom_ref: duplicate {bom_ref}")
        seen_refs.add(bom_ref)
        role = _require_str(component["role"], f"{where}.role")
        _require(role in EXPECTED_RUNTIME, f"{where}.role: unknown role {role!r}")
        by_role.setdefault(role, []).append(component)
        expected = EXPECTED_RUNTIME[role]
        for field in ("type", "name", "version", "license", "bundling"):
            _require(component[field] == expected[field], f"{where}.{field}: expected {expected[field]!r}")
        _require_str(component["description"], f"{where}.description")
        _require_str(component["evidence"], f"{where}.evidence")
        if "purl" in expected:
            _require(component.get("purl") == expected["purl"], f"{where}.purl: expected {expected['purl']!r}")
            _require(bom_ref == expected["purl"], f"{where}.bom_ref: expected {expected['purl']!r}")
        else:
            _require("purl" not in component, f"{where}.purl: not expected for role {role}")
        if "purl" in component:
            _require(bool(PURL_RE.fullmatch(component["purl"])), f"{where}.purl: invalid purl")
        if "source_path" in expected:
            _require(component.get("source_path") == expected["source_path"], f"{where}.source_path: expected {expected['source_path']!r}")
            _require((root / expected["source_path"]).is_dir(), f"{where}.source_path: {expected['source_path']} does not exist")
        else:
            _require("source_path" not in component, f"{where}.source_path: not expected for role {role}")
        if "refs" in expected:
            abi = _require_str(component.get("abi", ""), f"{where}.abi")
            _require(abi in ABIS, f"{where}.abi: expected one of {list(ABIS)}")
            _require(bom_ref == expected["refs"][abi], f"{where}.bom_ref: expected {expected['refs'][abi]!r} for {abi}")
            if role == "native-library":
                _require(component.get("artifact_ref") == ARTIFACT_REFS[abi], f"{where}.artifact_ref: expected {ARTIFACT_REFS[abi]!r}")
            else:
                _require("artifact_ref" not in component, f"{where}.artifact_ref: not expected for role {role}")
        else:
            _require("abi" not in component, f"{where}.abi: not expected for role {role}")
            _require("artifact_ref" not in component, f"{where}.artifact_ref: not expected for role {role}")
            if "ref" in expected:
                _require(bom_ref == expected["ref"], f"{where}.bom_ref: expected {expected['ref']!r}")

    for role, expected in EXPECTED_RUNTIME.items():
        found = by_role.get(role, [])
        _require(len(found) == expected["count"], f"apk-inventory.runtime_components: role {role} must appear {expected['count']} time(s)")
        if expected["count"] == 2:
            _require(sorted(c["abi"] for c in found) == sorted(ABIS), f"apk-inventory.runtime_components: role {role} must cover both ABIs")


def _validate_build_tools(inputs: dict[str, Any]) -> None:
    inventory = inputs["inventory"]
    tools = inventory["build_tools"]
    _require(isinstance(tools, list), "apk-inventory.build_tools: expected an array")
    _require(len(tools) == len(EXPECTED_TOOLS), f"apk-inventory.build_tools: expected {len(EXPECTED_TOOLS)} tools")
    roles = []
    for index, tool in enumerate(tools):
        where = f"apk-inventory.build_tools[{index}]"
        _require_keys_set(
            tool,
            ("role", "type", "name", "version", "description", "license", "version_source"),
            ("purl",),
            where,
        )
        role = _require_str(tool["role"], f"{where}.role")
        roles.append(role)
        _require(role in EXPECTED_TOOLS, f"{where}.role: unknown role {role!r}")
        expected = EXPECTED_TOOLS[role]
        for field in ("type", "name", "version", "license"):
            _require(tool[field] == expected[field], f"{where}.{field}: expected {expected[field]!r}")
        _require_str(tool["description"], f"{where}.description")
        _require_str(tool["version_source"], f"{where}.version_source")
        if "purl" in tool:
            _require(bool(PURL_RE.fullmatch(tool["purl"])), f"{where}.purl: invalid purl")
    _require(
        roles == list(EXPECTED_TOOLS),
        f"apk-inventory.build_tools: roles/order must be {list(EXPECTED_TOOLS)}",
    )


def _expected_edges() -> dict[str, list[str]]:
    edges: dict[str, list[str]] = {
        ROOT_REF: [ARTIFACT_REFS[abi] for abi in ABIS],
        "spike:tivirust-packaging-android-host": [EXPECTED_RUNTIME["kotlin-stdlib"]["ref"]],
        "spike:tivirust-packaging-rust-crate": [EXPECTED_RUNTIME["rust-parser"]["ref"]],
        "pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20": [EXPECTED_RUNTIME["annotations"]["ref"]],
        "pkg:maven/org.jetbrains/annotations@13.0": [],
        "pkg:cargo/tivirust-m3u@0.1.0": [EXPECTED_RUNTIME["rust-core"]["ref"]],
        "pkg:cargo/tivirust-core@0.1.0": [],
    }
    for abi in ABIS:
        edges[ARTIFACT_REFS[abi]] = [
            EXPECTED_RUNTIME["kotlin-host"]["ref"],
            EXPECTED_RUNTIME["native-library"]["refs"][abi],
        ]
        edges[EXPECTED_RUNTIME["native-library"]["refs"][abi]] = [
            EXPECTED_RUNTIME["rust-crate"]["ref"],
            RUST_STD_REFS[abi],
        ]
        edges[RUST_STD_REFS[abi]] = []
    return {ref: sorted(targets) for ref, targets in edges.items()}


def _validate_relations(inputs: dict[str, Any]) -> dict[str, list[str]]:
    inventory = inputs["inventory"]
    relations = inventory["relations"]
    _require(isinstance(relations, list), "apk-inventory.relations: expected an array")
    edges: dict[str, list[str]] = {}
    for index, relation in enumerate(relations):
        where = f"apk-inventory.relations[{index}]"
        _require_keys_set(relation, ("ref", "dependsOn"), (), where)
        ref = _require_str(relation["ref"], f"{where}.ref")
        _require(ref not in edges, f"{where}.ref: duplicate relation for {ref}")
        depends_on = _require_sorted_unique_strings(relation["dependsOn"], f"{where}.dependsOn")
        _require(ref not in depends_on, f"{where}: self-dependency")
        edges[ref] = depends_on

    expected = _expected_edges()
    _require(
        set(edges) == set(expected),
        f"apk-inventory.relations: refs must be exactly {sorted(expected)}; found {sorted(edges)}",
    )
    for ref, targets in expected.items():
        _require(edges[ref] == targets, f"apk-inventory.relations[{ref}]: expected dependsOn {targets}, found {edges[ref]}")
    # Reachability from the root, to catch coherent-but-disconnected graphs.
    reachable: set[str] = set()
    pending = [ROOT_REF]
    while pending:
        current = pending.pop()
        if current in reachable:
            continue
        reachable.add(current)
        pending.extend(edges[current])
    _require(reachable == set(edges), "apk-inventory.relations: not every component is reachable from the root")
    return edges


def validate_inputs(inputs: dict[str, Any]) -> None:
    """Validate both inputs and the repository cross-checks; raises ApkSbomError."""
    _validate_artifacts(inputs)
    _validate_project_cross_checks(inputs)

    inventory = inputs["inventory"]
    _require_keys(
        inventory,
        ("schema", "profile", "root_component", "runtime_components", "build_tools", "relations"),
        "apk-inventory",
    )
    _require(inventory["schema"] == "tivirust-apk-spike-inventory-v1", "apk-inventory.schema: unexpected value")
    _require(inventory["profile"] == SBOM_PROFILE, "apk-inventory.profile: unexpected value")

    root_component = _require_keys_set(
        inventory["root_component"],
        ("bom_ref", "type", "name", "version", "description", "license"),
        (),
        "apk-inventory.root_component",
    )
    _require(root_component["bom_ref"] == ROOT_REF, "apk-inventory.root_component.bom_ref: unexpected value")
    _require(root_component["type"] == "application", "apk-inventory.root_component.type: expected application")
    _require(root_component["name"] == "tivirust-packaging-spike", "apk-inventory.root_component.name: unexpected value")
    _require(root_component["version"] == APP_VERSION, "apk-inventory.root_component.version: unexpected value")
    _require(root_component["license"] == PROJECT_LICENSE, "apk-inventory.root_component.license: unexpected value")
    _require_str(root_component["description"], "apk-inventory.root_component.description")

    _validate_runtime_components(inputs)
    _validate_build_tools(inputs)
    _validate_relations(inputs)


def build_serial_number(inputs: dict[str, Any]) -> str:
    """Deterministic UUIDv5 derived from profile, generator and input bytes."""
    seed = "\n".join(
        (
            SBOM_PROFILE,
            f"{GENERATOR_NAME} {GENERATOR_VERSION}",
            f"apk-artifacts:{inputs['artifacts_sha256']}",
            f"apk-inventory:{inputs['inventory_sha256']}",
        )
    )
    return f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, seed)}"


def _properties(pairs: list[tuple[str, str]]) -> list[dict[str, str]]:
    return [{"name": name, "value": value} for name, value in pairs]


def _artifact_component(artifact: dict[str, Any]) -> dict[str, Any]:
    abi = artifact["abi"]
    signature = artifact["signature"]
    return {
        "type": "file",
        "bom-ref": artifact["bom_ref"],
        "name": artifact["name"],
        "version": APP_VERSION,
        "description": (
            f"Signed {abi} packaging-spike APK (development key, {signature['scheme']}); "
            "synthetic data only; not versioned in Git and not a release."
        ),
        "licenses": [{"expression": PROJECT_LICENSE}],
        "hashes": [{"alg": "SHA-256", "content": artifact["sha256"]}],
        "properties": _properties(
            [
                ("tivirust:sbom:scope", "artifact"),
                ("tivirust:apk:abi", abi),
                ("tivirust:apk:bytes", str(artifact["bytes"])),
                ("tivirust:apk:selected-build", artifact["selected_build"]),
                ("tivirust:apk:signing-scheme", signature["scheme"]),
                ("tivirust:apk:signing-certificate-sha256", signature["certificate_sha256"]),
                ("tivirust:apk:evidence", artifact["evidence"]),
                ("tivirust:sbom:not-for-release", "true"),
            ]
        ),
    }


def _runtime_component(component: dict[str, Any], artifacts: dict[str, dict[str, Any]]) -> dict[str, Any]:
    role = component["role"]
    properties: list[tuple[str, str]] = [
        ("tivirust:sbom:scope", "runtime"),
        ("tivirust:sbom:runtime:role", role),
        ("tivirust:sbom:runtime:bundling", component["bundling"]),
        ("tivirust:sbom:runtime:evidence", component["evidence"]),
    ]
    if "abi" in component:
        properties.append(("tivirust:apk:abi", component["abi"]))
    if "source_path" in component:
        properties.append(("tivirust:sbom:source-path", component["source_path"]))
    if "source" in component:
        properties.append(("tivirust:sbom:source", component["source"]))
    if role == "native-library":
        abi = component["abi"]
        native = artifacts[abi]["native_library"]
        properties.extend(
            [
                ("tivirust:apk:embedded-in", ARTIFACT_REFS[abi]),
                ("tivirust:apk:native-library-bytes", str(native["bytes"])),
            ]
        )
        hashes: list[dict[str, str]] | None = [{"alg": "SHA-256", "content": native["sha256"]}]
    else:
        hashes = None
    output: dict[str, Any] = {
        "type": component["type"],
        "bom-ref": component["bom_ref"],
        "name": component["name"],
        "version": component["version"],
        "description": component["description"],
        "licenses": [{"expression": component["license"]}],
    }
    if "purl" in component:
        output["purl"] = component["purl"]
    if hashes is not None:
        output["hashes"] = hashes
    output["properties"] = _properties(properties)
    return output


def _tool_component(tool: dict[str, Any]) -> dict[str, Any]:
    properties = [
        ("tivirust:sbom:scope", "build-only"),
        ("tivirust:sbom:tool:role", tool["role"]),
        ("tivirust:sbom:tool:version-source", tool["version_source"]),
    ]
    output: dict[str, Any] = {
        "type": tool["type"],
        "name": tool["name"],
        "version": tool["version"],
        "description": tool["description"],
        "licenses": [{"expression": tool["license"]}],
    }
    if "purl" in tool:
        output["purl"] = tool["purl"]
    output["properties"] = _properties(properties)
    return output


def assemble_bom(inputs: dict[str, Any]) -> dict[str, Any]:
    """Assemble the deterministic APK SBOM document from validated inputs."""
    artifacts = inputs["artifacts"]
    inventory = inputs["inventory"]
    artifacts_by_abi = {artifact["abi"]: artifact for artifact in artifacts["artifacts"]}

    components: list[dict[str, Any]] = [
        _artifact_component(artifact) for artifact in artifacts["artifacts"]
    ]
    components.extend(_runtime_component(component, artifacts_by_abi) for component in inventory["runtime_components"])
    components.sort(key=lambda component: component["bom-ref"])

    edges = _expected_edges()
    dependencies = [
        {"ref": ref, "dependsOn": edges[ref]} for ref in sorted(edges)
    ]

    root_component = inventory["root_component"]
    metadata_root = {
        "type": root_component["type"],
        "bom-ref": root_component["bom_ref"],
        "name": root_component["name"],
        "version": root_component["version"],
        "description": root_component["description"],
        "licenses": [{"expression": root_component["license"]}],
        "properties": _properties(
            [
                ("tivirust:sbom:scope", "spike"),
                ("tivirust:sbom:spike", "true"),
                ("tivirust:sbom:not-for-release", "true"),
                ("tivirust:apk:application-id", APP_ID),
                ("tivirust:apk:version-code", str(APP_VERSION_CODE)),
            ]
        ),
    }

    reproducibility = artifacts["reproducibility"]
    metadata_properties = _properties(
        [
            ("tivirust:sbom:profile", SBOM_PROFILE),
            ("tivirust:sbom:scope", "spike-apk"),
            ("tivirust:sbom:input:apk-artifacts:sha256", inputs["artifacts_sha256"]),
            ("tivirust:sbom:input:apk-inventory:sha256", inputs["inventory_sha256"]),
            ("tivirust:sbom:reproducibility:byte-identical", str(reproducibility["byte_identical"]).lower()),
            ("tivirust:sbom:reproducibility:builds", ",".join(reproducibility["builds_compared"])),
            ("tivirust:sbom:artifacts-versioned", str(artifacts["artifact_selection"]["versioned"]).lower()),
            ("tivirust:sbom:not-for-release", "true"),
        ]
    )

    bom: dict[str, Any] = {
        "bomFormat": BOM_FORMAT,
        "specVersion": SPEC_VERSION,
        "serialNumber": build_serial_number(inputs),
        "version": BOM_VERSION,
        "metadata": {
            "tools": {"components": [_tool_component(tool) for tool in inventory["build_tools"]]},
            "component": metadata_root,
            "properties": metadata_properties,
        },
        "components": components,
        "dependencies": dependencies,
    }
    return bom


def build_bom(
    root: Path,
    artifacts_path: Path | None = None,
    inventory_path: Path | None = None,
) -> dict[str, Any]:
    """Load inputs from ``root`` (or overrides), validate them and return the expected BOM."""
    inputs = load_inputs(root, artifacts_path, inventory_path)
    validate_inputs(inputs)
    return assemble_bom(inputs)


def serialize_bom(bom: dict[str, Any]) -> bytes:
    """Serialize an APK SBOM deterministically as UTF-8 JSON with a final LF."""
    text = json.dumps(bom, ensure_ascii=False, indent=2, allow_nan=False)
    return (text + "\n").encode("utf-8")


def scan_forbidden_content(document: Any) -> list[str]:
    """Return human-readable findings for forbidden fields/strings in a BOM."""
    findings: list[str] = []

    def walk(value: Any, where: str) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                if key in FORBIDDEN_KEYS:
                    findings.append(f"{where}: forbidden key {key!r}")
                walk(item, f"{where}.{key}")
        elif isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, f"{where}[{index}]")
        elif isinstance(value, str):
            for pattern, label in FORBIDDEN_STRING_PATTERNS:
                if pattern.search(value):
                    findings.append(f"{where}: {label}: {value!r}")

    walk(document, "$")
    return findings
