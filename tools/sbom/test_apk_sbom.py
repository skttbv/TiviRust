#!/usr/bin/env python3
"""Unit tests for the TiviRust APK/spike SBOM tooling.

Run from the repository root with:
    python3 -m unittest discover -s tools/sbom -p 'test_*.py'

Only the Python standard library is used. No network, no Cargo/Gradle call, no
APK execution: tests read the versioned evidence/inventory/artifact files.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import apk_sbom_lib  # noqa: E402
import generate_apk_sbom  # noqa: E402
import validate_apk_sbom  # noqa: E402

ROOT = TOOLS_DIR.parents[1]
ARTIFACT = ROOT / apk_sbom_lib.DEFAULT_ARTIFACT_RELPATH
ARTIFACTS_INPUT = ROOT / apk_sbom_lib.DEFAULT_ARTIFACTS_RELPATH
INVENTORY_INPUT = ROOT / apk_sbom_lib.DEFAULT_INVENTORY_RELPATH
ROOT_SBOM = ROOT / "docs/compliance/sbom/tivirust-sbom.cdx.json"
ROOT_SBOM_SHA256 = "c680c11a34ad277fbe946ac5b003435657bf1fdd4856a6eafa946c8f84bd0ae6"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _quiet_main(function, argv: list[str]) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = function(argv)
    return code, stdout.getvalue(), stderr.getvalue()


def _run_cli(argv: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True, check=False)


def _inputs() -> dict:
    return apk_sbom_lib.load_inputs(ROOT)


def _document() -> dict:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def _component_by_ref(document: dict, ref: str) -> dict:
    for component in document["components"]:
        if component["bom-ref"] == ref:
            return component
    raise AssertionError(f"component not found: {ref}")


def _props(component: dict) -> dict[str, str]:
    return {entry["name"]: entry["value"] for entry in component["properties"]}


def _assert_invalid(test: unittest.TestCase, document: dict, fragment: str | None = None) -> list[str]:
    errors = validate_apk_sbom.validate_document(document, _inputs())
    test.assertTrue(errors, "expected validation errors, got none")
    if fragment is not None:
        test.assertIn(fragment.lower(), "\n".join(errors).lower())
    return errors


class DeterminismAndCliTests(unittest.TestCase):
    def test_generated_document_is_deterministic(self) -> None:
        first = apk_sbom_lib.build_bom(ROOT)
        second = apk_sbom_lib.build_bom(ROOT)
        self.assertEqual(first, second)
        self.assertEqual(apk_sbom_lib.serialize_bom(first), apk_sbom_lib.serialize_bom(second))
        self.assertEqual(ARTIFACT.read_bytes(), apk_sbom_lib.serialize_bom(first))
        self.assertEqual(len(first["components"]), 12)
        self.assertEqual(len(first["metadata"]["tools"]["components"]), 13)
        self.assertEqual(sum(len(entry["dependsOn"]) for entry in first["dependencies"]), 14)

    def test_generator_check_passes(self) -> None:
        result = _run_cli([sys.executable, "tools/sbom/generate_apk_sbom.py", "--check"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK: APK SBOM is up to date", result.stdout)
        self.assertIn("12 components", result.stdout)

    def test_validator_check_passes(self) -> None:
        result = _run_cli([sys.executable, "tools/sbom/validate_apk_sbom.py", "--check"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK: APK SBOM validation passed (byte-identical to generated output)", result.stdout)

    def test_generator_writes_identical_bytes_twice(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first.cdx.json"
            second = Path(tmp) / "second.cdx.json"
            code, _, err = _quiet_main(generate_apk_sbom.main, ["--output", str(first)])
            self.assertEqual(code, 0, err)
            code, _, err = _quiet_main(generate_apk_sbom.main, ["--output", str(second)])
            self.assertEqual(code, 0, err)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(first.read_bytes(), ARTIFACT.read_bytes())

    def test_generator_check_fails_when_missing_or_tampered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.cdx.json"
            code, _, err = _quiet_main(generate_apk_sbom.main, ["--output", str(missing), "--check"])
            self.assertEqual(code, 1)
            self.assertIn("missing", err)

            tampered = Path(tmp) / "tampered.cdx.json"
            tampered.write_bytes(ARTIFACT.read_bytes().replace(b"CycloneDX", b"CycloneDY", 1))
            code, _, err = _quiet_main(generate_apk_sbom.main, ["--output", str(tampered), "--check"])
            self.assertEqual(code, 1)
            self.assertIn("out of date or not byte-identical", err)

    def test_validator_detects_format_only_difference_only_with_check(self) -> None:
        inputs = _inputs()
        raw = ARTIFACT.read_bytes()
        reformatted = json.dumps(json.loads(raw.decode("utf-8")), ensure_ascii=False, indent=2).encode("utf-8") + b"\n\n"
        self.assertNotEqual(raw, reformatted)
        self.assertEqual(validate_apk_sbom.validate_bytes(reformatted, inputs, check=False), [])
        errors = validate_apk_sbom.validate_bytes(reformatted, inputs, check=True)
        self.assertTrue(errors)
        self.assertIn("not byte-identical", "\n".join(errors))

    def test_validator_detects_tampered_artifact_via_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tampered = Path(tmp) / "tampered.cdx.json"
            document = _document()
            document["components"][0]["hashes"][0]["content"] = "0" * 64
            tampered.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            code, out, err = _quiet_main(validate_apk_sbom.main, ["--artifact", str(tampered)])
            self.assertEqual(code, 1)
            self.assertEqual(out, "")
            self.assertIn("APK SBOM validation failed", err)

    def test_root_workspace_sbom_is_untouched(self) -> None:
        self.assertEqual(_sha256_file(ROOT_SBOM), ROOT_SBOM_SHA256)
        result = _run_cli([sys.executable, "tools/sbom/generate_sbom.py", "--check"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("tivirust-sbom.cdx.json", result.stdout)


class ContentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.document = _document()

    def test_components_match_real_apk_evidence(self) -> None:
        artifacts = json.loads(ARTIFACTS_INPUT.read_text(encoding="utf-8"))
        by_abi = {item["abi"]: item for item in artifacts["artifacts"]}
        for abi in apk_sbom_lib.ABIS:
            component = _component_by_ref(self.document, apk_sbom_lib.ARTIFACT_REFS[abi])
            evidence = by_abi[abi]
            self.assertEqual(component["type"], "file")
            self.assertEqual(component["name"], f"tivirust-packaging-spike-{abi}.apk")
            self.assertEqual(component["hashes"], [{"alg": "SHA-256", "content": evidence["sha256"]}])
            props = _props(component)
            self.assertEqual(props["tivirust:apk:abi"], abi)
            self.assertEqual(props["tivirust:apk:bytes"], str(evidence["bytes"]))
            self.assertEqual(props["tivirust:apk:signing-scheme"], "APK Signature Scheme v2 only")
            self.assertTrue(props["tivirust:apk:evidence"].startswith("local/wave2-ffi/evidence/packaging/"))

    def test_runtime_components_are_the_ones_in_the_apk(self) -> None:
        components = {c["bom-ref"]: c for c in self.document["components"]}
        expected_refs = {
            "spike:tivirust-packaging-android-host",
            "spike:tivirust-packaging-rust-crate",
            "spike:tivirust-packaging-native-arm64-v8a",
            "spike:tivirust-packaging-native-armeabi-v7a",
            "pkg:cargo/tivirust-m3u@0.1.0",
            "pkg:cargo/tivirust-core@0.1.0",
            "pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20",
            "pkg:maven/org.jetbrains/annotations@13.0",
            "spike:rust-std-aarch64-linux-android",
            "spike:rust-std-armv7-linux-androideabi",
        }
        self.assertTrue(expected_refs.issubset(set(components)))
        self.assertEqual(len(components), 12)
        names = " ".join(f"{c['name']} {c['bom-ref']}" for c in self.document["components"]).lower()
        self.assertNotIn("jna", names)
        self.assertNotIn("androidx", names)

        stdlib = components["pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20"]
        self.assertEqual(stdlib["version"], "2.1.20")
        self.assertEqual(stdlib["licenses"], [{"expression": "Apache-2.0"}])
        annotations = components["pkg:maven/org.jetbrains/annotations@13.0"]
        self.assertEqual(annotations["version"], "13.0")
        self.assertEqual(annotations["licenses"], [{"expression": "Apache-2.0"}])
        for ref in ("pkg:cargo/tivirust-m3u@0.1.0", "pkg:cargo/tivirust-core@0.1.0", "spike:tivirust-packaging-rust-crate"):
            self.assertEqual(components[ref]["licenses"], [{"expression": "GPL-3.0-or-later"}])
        native = components["spike:tivirust-packaging-native-arm64-v8a"]
        self.assertEqual(native["hashes"], [{"alg": "SHA-256", "content": "16c3fb07fafb59adf28460488a341968eae49c51653073d2c680ebb87646d5f3"}])
        self.assertIn("tivirust:apk:embedded-in", _props(native))
        rust_std = components["spike:rust-std-aarch64-linux-android"]
        self.assertEqual(rust_std["licenses"], [{"expression": "MIT OR Apache-2.0"}])
        self.assertEqual(rust_std["version"], "1.98.1")

    def test_dex_evidence_is_reflected_in_runtime_properties(self) -> None:
        components = {c["bom-ref"]: c for c in self.document["components"]}
        host = _props(components["spike:tivirust-packaging-android-host"])
        self.assertIn("dev.tivirust.spike.packaging (21 declared classes)", host["tivirust:sbom:runtime:evidence"])
        stdlib = _props(components["pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20"])
        self.assertIn("kotlin (10307 declared classes)", stdlib["tivirust:sbom:runtime:evidence"])
        annotations = _props(components["pkg:maven/org.jetbrains/annotations@13.0"])
        self.assertIn("org.jetbrains.annotations (5 declared classes)", annotations["tivirust:sbom:runtime:evidence"])
        self.assertIn("org.intellij.lang.annotations (18 declared classes)", annotations["tivirust:sbom:runtime:evidence"])

    def test_build_tools_are_pinned_and_build_only(self) -> None:
        tools = self.document["metadata"]["tools"]["components"]
        roles = {_props(tool)["tivirust:sbom:tool:role"]: tool for tool in tools}
        self.assertEqual(set(roles), set(apk_sbom_lib.EXPECTED_TOOLS))
        for role, tool in roles.items():
            self.assertEqual(_props(tool)["tivirust:sbom:scope"], "build-only")
            self.assertEqual(tool["version"], apk_sbom_lib.EXPECTED_TOOLS[role]["version"])
            self.assertTrue(_props(tool)["tivirust:sbom:tool:version-source"])
        self.assertEqual(roles["gradle"]["version"], "8.9")
        self.assertEqual(roles["android-gradle-plugin"]["version"], "8.7.3")
        self.assertEqual(roles["kotlin-gradle-plugin"]["version"], "2.1.20")
        self.assertEqual(roles["jdk"]["version"], "21.0.9")
        self.assertEqual(roles["android-ndk"]["version"], "27.1.12297006")
        self.assertEqual(roles["rustc"]["version"], "1.98.1")
        self.assertEqual(roles["android-build-tools"]["version"], "35.0.0")
        self.assertEqual(roles["jdk"]["licenses"], [{"expression": "LicenseRef-Oracle-JDK-NFTC"}])

        for component in self.document["components"]:
            props = _props(component)
            self.assertEqual(props["tivirust:sbom:scope"] in {"artifact", "runtime"}, True)
        root_props = _props(self.document["metadata"]["component"])
        self.assertEqual(root_props["tivirust:sbom:not-for-release"], "true")

    def test_metadata_properties_and_serial(self) -> None:
        props = {entry["name"]: entry["value"] for entry in self.document["metadata"]["properties"]}
        self.assertEqual(props["tivirust:sbom:profile"], "tivirust-apk-cdx-1.5-subset-v1")
        self.assertEqual(props["tivirust:sbom:reproducibility:byte-identical"], "true")
        self.assertEqual(props["tivirust:sbom:reproducibility:builds"], "run1,run2")
        self.assertEqual(props["tivirust:sbom:artifacts-versioned"], "false")
        self.assertEqual(props["tivirust:sbom:input:apk-artifacts:sha256"], _sha256_file(ARTIFACTS_INPUT))
        self.assertEqual(props["tivirust:sbom:input:apk-inventory:sha256"], _sha256_file(INVENTORY_INPUT))
        serial = self.document["serialNumber"]
        self.assertRegex(serial, r"^urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
        self.assertEqual(serial, apk_sbom_lib.build_serial_number(_inputs()))

    def test_dependency_graph_is_coherent(self) -> None:
        dependencies = {entry["ref"]: entry["dependsOn"] for entry in self.document["dependencies"]}
        self.assertEqual([entry["ref"] for entry in self.document["dependencies"]], sorted(dependencies))
        for entry in self.document["dependencies"]:
            self.assertEqual(entry["dependsOn"], sorted(entry["dependsOn"]))
        self.assertEqual(
            dependencies["spike:tivirust-packaging-app"],
            ["artifact:tivirust-apk:arm64-v8a", "artifact:tivirust-apk:armeabi-v7a"],
        )
        self.assertIn("pkg:cargo/tivirust-core@0.1.0", dependencies["pkg:cargo/tivirust-m3u@0.1.0"])
        self.assertEqual(dependencies["pkg:cargo/tivirust-core@0.1.0"], [])
        self.assertEqual(
            dependencies["pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20"],
            ["pkg:maven/org.jetbrains/annotations@13.0"],
        )
        self.assertIn("spike:tivirust-packaging-native-arm64-v8a", dependencies["artifact:tivirust-apk:arm64-v8a"])
        self.assertNotIn("spike:tivirust-packaging-native-armeabi-v7a", dependencies["artifact:tivirust-apk:arm64-v8a"])
        nodes = set(dependencies) | {"spike:tivirust-packaging-app"}
        for targets in dependencies.values():
            self.assertTrue(set(targets).issubset(nodes))

    def test_no_timestamps_absolute_paths_or_vcs_metadata(self) -> None:
        text = ARTIFACT.read_text(encoding="utf-8")
        self.assertEqual([], apk_sbom_lib.scan_forbidden_content(self.document))
        self.assertNotIn("/Users/", text)
        self.assertNotIn("file://", text)
        self.assertNotIn('"timestamp"', text)
        self.assertNotIn("version-control-info", text)
        self.assertNotRegex(text, r"\b20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d")

    def test_serial_changes_when_inputs_change(self) -> None:
        inputs = _inputs()
        base = apk_sbom_lib.build_serial_number(inputs)
        mutated = copy.deepcopy(inputs)
        mutated["artifacts_sha256"] = "0" * 64
        self.assertNotEqual(base, apk_sbom_lib.build_serial_number(mutated))
        mutated = copy.deepcopy(inputs)
        mutated["inventory_sha256"] = "f" * 64
        self.assertNotEqual(base, apk_sbom_lib.build_serial_number(mutated))


class TamperTests(unittest.TestCase):
    def setUp(self) -> None:
        self.document = _document()

    def test_timestamp_and_vcs_fields_are_rejected(self) -> None:
        tampered = copy.deepcopy(self.document)
        tampered["metadata"]["timestamp"] = "2026-12-25T00:00:00Z"
        _assert_invalid(self, tampered, "timestamp")
        tampered = copy.deepcopy(self.document)
        tampered["metadata"]["commit"] = "deadbeef"
        _assert_invalid(self, tampered, "commit")

    def test_license_tampering_is_rejected(self) -> None:
        tampered = copy.deepcopy(self.document)
        _component_by_ref(tampered, "pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20")["licenses"] = [{"expression": "MIT"}]
        _assert_invalid(self, tampered, "licenses")

    def test_missing_or_extra_component_is_rejected(self) -> None:
        tampered = copy.deepcopy(self.document)
        tampered["components"] = [
            c for c in tampered["components"] if c["bom-ref"] != "pkg:maven/org.jetbrains/annotations@13.0"
        ]
        _assert_invalid(self, tampered, "components")

        extra = copy.deepcopy(self.document)
        jna = copy.deepcopy(_component_by_ref(extra, "pkg:maven/org.jetbrains/annotations@13.0"))
        jna["bom-ref"] = "pkg:maven/net.java.dev.jna/jna@5.14.0"
        jna["name"] = "jna"
        jna["version"] = "5.14.0"
        jna["licenses"] = [{"expression": "LGPL-2.1-or-later"}]
        extra["components"].append(jna)
        extra["components"].sort(key=lambda c: c["bom-ref"])
        _assert_invalid(self, extra, "jna")

    def test_artifact_hash_size_and_abi_tampering_is_rejected(self) -> None:
        tampered = copy.deepcopy(self.document)
        _component_by_ref(tampered, "artifact:tivirust-apk:arm64-v8a")["hashes"] = [{"alg": "SHA-256", "content": "0" * 64}]
        _assert_invalid(self, tampered, "hashes")

        tampered = copy.deepcopy(self.document)
        arm64 = _component_by_ref(tampered, "artifact:tivirust-apk:arm64-v8a")
        for prop in arm64["properties"]:
            if prop["name"] == "tivirust:apk:bytes":
                prop["value"] = "1"
        _assert_invalid(self, tampered, "tivirust:apk:bytes")

        tampered = copy.deepcopy(self.document)
        arm64 = _component_by_ref(tampered, "artifact:tivirust-apk:arm64-v8a")
        for prop in arm64["properties"]:
            if prop["name"] == "tivirust:apk:abi":
                prop["value"] = "armeabi-v7a"
        _assert_invalid(self, tampered, "tivirust:apk:abi")

    def test_swapped_artifact_hashes_are_rejected(self) -> None:
        tampered = copy.deepcopy(self.document)
        arm64 = _component_by_ref(tampered, "artifact:tivirust-apk:arm64-v8a")
        armv7 = _component_by_ref(tampered, "artifact:tivirust-apk:armeabi-v7a")
        arm64["hashes"], armv7["hashes"] = armv7["hashes"], arm64["hashes"]
        _assert_invalid(self, tampered, "hashes")

    def test_serial_tampering_is_rejected(self) -> None:
        tampered = copy.deepcopy(self.document)
        tampered["serialNumber"] = "urn:uuid:00000000-0000-5000-8000-000000000000"
        _assert_invalid(self, tampered, "serialnumber")

    def test_dependency_edge_tampering_is_rejected(self) -> None:
        tampered = copy.deepcopy(self.document)
        for entry in tampered["dependencies"]:
            if entry["ref"] == "artifact:tivirust-apk:arm64-v8a":
                entry["dependsOn"] = list(reversed(entry["dependsOn"]))
        _assert_invalid(self, tampered, "dependsOn")

        tampered = copy.deepcopy(self.document)
        for entry in tampered["dependencies"]:
            if entry["ref"] == "pkg:cargo/tivirust-m3u@0.1.0":
                entry["dependsOn"] = ["pkg:cargo/no-such-crate@0.1.0"]
        _assert_invalid(self, tampered, "unresolved")

        tampered = copy.deepcopy(self.document)
        tampered["dependencies"] = [e for e in tampered["dependencies"] if e["ref"] != "pkg:cargo/tivirust-core@0.1.0"]
        _assert_invalid(self, tampered, "missing dependency entry")

    def test_scope_tampering_is_rejected(self) -> None:
        tampered = copy.deepcopy(self.document)
        for prop in _component_by_ref(tampered, "pkg:maven/org.jetbrains.kotlin/kotlin-stdlib@2.1.20")["properties"]:
            if prop["name"] == "tivirust:sbom:scope":
                prop["value"] = "build-only"
        _assert_invalid(self, tampered, "scope")

        tampered = copy.deepcopy(self.document)
        gradle = next(t for t in tampered["metadata"]["tools"]["components"] if t["name"] == "Gradle")
        for prop in gradle["properties"]:
            if prop["name"] == "tivirust:sbom:scope":
                prop["value"] = "runtime"
        _assert_invalid(self, tampered, "build-only")

    def test_malformed_json_and_duplicate_keys_are_rejected(self) -> None:
        inputs = _inputs()
        self.assertTrue(validate_apk_sbom.validate_bytes(b"{", inputs))
        self.assertTrue(validate_apk_sbom.validate_bytes(b"\xff\xfe", inputs))
        duplicate = ARTIFACT.read_bytes().replace(
            b'  "bomFormat": "CycloneDX",\n',
            b'  "bomFormat": "CycloneDX",\n  "bomFormat": "CycloneDX",\n',
            1,
        )
        self.assertNotEqual(duplicate, ARTIFACT.read_bytes())
        errors = validate_apk_sbom.validate_bytes(duplicate, inputs)
        self.assertTrue(errors)
        self.assertIn("duplicate", "\n".join(errors).lower())


class InputValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.inputs = _inputs()

    def test_real_inputs_validate(self) -> None:
        apk_sbom_lib.validate_inputs(self.inputs)

    def test_artifact_hash_mismatch_in_inputs_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.inputs)
        mutated["artifacts"]["artifacts"][0]["sha256"] = "0" * 64
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

    def test_reproducibility_flag_inconsistency_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.inputs)
        mutated["artifacts"]["builds"][1]["artifacts"]["arm64-v8a"]["sha256"] = "0" * 64
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

        mutated = copy.deepcopy(self.inputs)
        mutated["artifacts"]["reproducibility"]["byte_identical"] = False
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

    def test_dex_and_entry_count_inconsistency_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.inputs)
        mutated["artifacts"]["inspection"]["dex_total_declared_classes"] += 1
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

        mutated = copy.deepcopy(self.inputs)
        mutated["artifacts"]["inspection"]["artifact_entry_counts"]["arm64-v8a"] = 17
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

    def test_vcs_metadata_claim_is_required(self) -> None:
        mutated = copy.deepcopy(self.inputs)
        del mutated["artifacts"]["reproducibility"]["vcs_metadata"]
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

    def test_tool_version_role_and_scope_tampering_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.inputs)
        for tool in mutated["inventory"]["build_tools"]:
            if tool["role"] == "gradle":
                tool["version"] = "8.10"
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

        mutated = copy.deepcopy(self.inputs)
        mutated["inventory"]["build_tools"][0]["role"] = "not-a-tool"
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

        mutated = copy.deepcopy(self.inputs)
        mutated["inventory"]["build_tools"].pop()
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

    def test_runtime_component_tampering_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.inputs)
        for component in mutated["inventory"]["runtime_components"]:
            if component["role"] == "kotlin-stdlib":
                component["license"] = "MIT"
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

        mutated = copy.deepcopy(self.inputs)
        for component in mutated["inventory"]["runtime_components"]:
            if component["role"] == "native-library" and component["abi"] == "arm64-v8a":
                component["artifact_ref"] = "artifact:tivirust-apk:armeabi-v7a"
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

        mutated = copy.deepcopy(self.inputs)
        mutated["inventory"]["runtime_components"] = [
            c for c in mutated["inventory"]["runtime_components"] if c["role"] != "annotations"
        ]
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

    def test_relation_tampering_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.inputs)
        for relation in mutated["inventory"]["relations"]:
            if relation["ref"] == "pkg:cargo/tivirust-m3u@0.1.0":
                relation["dependsOn"] = []
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

        mutated = copy.deepcopy(self.inputs)
        mutated["inventory"]["relations"][0]["dependsOn"].append("pkg:cargo/unknown@0.0.1")
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

        mutated = copy.deepcopy(self.inputs)
        mutated["inventory"]["relations"] = [
            r for r in mutated["inventory"]["relations"] if r["ref"] != "spike:rust-std-aarch64-linux-android"
        ]
        with self.assertRaises(apk_sbom_lib.ApkSbomError):
            apk_sbom_lib.validate_inputs(mutated)

    def test_inventory_change_updates_serial_and_cli_check_fails(self) -> None:
        original = apk_sbom_lib.build_bom(ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            inventory = json.loads(INVENTORY_INPUT.read_text(encoding="utf-8"))
            inventory["build_tools"][0]["description"] = "Build orchestration (test mutation)."
            changed_inventory = Path(tmp) / "apk-spike-inventory.json"
            changed_inventory.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            inputs = apk_sbom_lib.load_inputs(ROOT, inventory_path=changed_inventory)
            apk_sbom_lib.validate_inputs(inputs)
            changed = apk_sbom_lib.assemble_bom(inputs)
            self.assertNotEqual(original["serialNumber"], changed["serialNumber"])
            self.assertNotEqual(apk_sbom_lib.serialize_bom(original), apk_sbom_lib.serialize_bom(changed))
            code, _, err = _quiet_main(
                generate_apk_sbom.main,
                ["--inventory", str(changed_inventory), "--output", str(Path(tmp) / "out.cdx.json"), "--check"],
            )
            self.assertEqual(code, 1)
            self.assertIn("missing", err)

            code, _, err = _quiet_main(
                generate_apk_sbom.main,
                ["--inventory", str(changed_inventory), "--output", str(Path(tmp) / "out.cdx.json")],
            )
            self.assertEqual(code, 0, err)
            result = _run_cli(
                [
                    sys.executable,
                    "tools/sbom/validate_apk_sbom.py",
                    "--inventory",
                    str(changed_inventory),
                    "--artifact",
                    str(Path(tmp) / "out.cdx.json"),
                    "--check",
                ]
            )
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
