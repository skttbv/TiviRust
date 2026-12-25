#!/usr/bin/env python3
"""Validate the TiviRust APK/spike SBOM (profile ``tivirust-apk-cdx-1.5-subset-v1``).

Usage (from the repository root):
    python3 tools/sbom/validate_apk_sbom.py
    python3 tools/sbom/validate_apk_sbom.py --check

Without ``--check`` it validates JSON, the restricted shape and semantic values
(components, licenses, hashes, graph, serial, forbidden fields) against the two
versioned inputs and the repository cross-checks. With ``--check`` it also
requires the artifact to be byte-identical to fresh generator output.

This validator is independent from the workspace SBOM validator
(``validate_sbom.py``); it never modifies the root SBOM artifact or generator.
Only the Python standard library is used; no network.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from apk_sbom_lib import (
    ABIS,
    APP_ID,
    APP_VERSION,
    APP_VERSION_CODE,
    ARTIFACT_REFS,
    BOM_FORMAT,
    BOM_VERSION,
    EXPECTED_RUNTIME,
    EXPECTED_TOOLS,
    PROJECT_LICENSE,
    ROOT_REF,
    SBOM_PROFILE,
    SPEC_VERSION,
    ApkSbomError,
    _validate_relations,
    assemble_bom,
    build_serial_number,
    default_root,
    display_path,
    load_inputs,
    scan_forbidden_content,
    serialize_bom,
    sha256_bytes,
    validate_inputs,
)

TOP_LEVEL_KEYS = ("bomFormat", "specVersion", "serialNumber", "version", "metadata", "components", "dependencies")
SERIAL_RE = re.compile(r"^urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ApkSbomError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def parse_artifact_bytes(raw: bytes) -> dict[str, Any]:
    """Parse artifact bytes strictly (UTF-8, JSON object, no duplicate keys)."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ApkSbomError(f"artifact is not valid UTF-8: {exc}") from exc
    try:
        document = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except ApkSbomError:
        raise
    except json.JSONDecodeError as exc:
        raise ApkSbomError(f"artifact is not valid JSON: {exc}") from exc
    if not isinstance(document, dict):
        raise ApkSbomError("artifact must be a JSON object")
    return document


def _short(value: Any, limit: int = 120) -> str:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _diff(expected: Any, actual: Any, path: str = "$") -> list[str]:
    """Compare two JSON values semantically; return readable differences."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        errors: list[str] = []
        expected_keys = set(expected)
        actual_keys = set(actual)
        for key in sorted(expected_keys - actual_keys):
            errors.append(f"{path}.{key}: missing (expected {_short(expected[key])})")
        for key in sorted(actual_keys - expected_keys):
            errors.append(f"{path}.{key}: unexpected key (found {_short(actual[key])})")
        for key in sorted(expected_keys & actual_keys):
            errors.extend(_diff(expected[key], actual[key], f"{path}.{key}"))
        return errors
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            return [f"{path}: expected {len(expected)} items, found {len(actual)}"]
        errors = []
        for index, (expected_item, actual_item) in enumerate(zip(expected, actual)):
            errors.extend(_diff(expected_item, actual_item, f"{path}[{index}]"))
        return errors
    if expected != actual:
        return [f"{path}: expected {_short(expected)}, found {_short(actual)}"]
    return []


def _property_map(component: dict[str, Any]) -> dict[str, str]:
    properties = component.get("properties", [])
    if not isinstance(properties, list):
        return {}
    result: dict[str, str] = {}
    for entry in properties:
        if isinstance(entry, dict) and isinstance(entry.get("name"), str) and isinstance(entry.get("value"), str):
            result[entry["name"]] = entry["value"]
    return result


def _validate_structure(document: dict[str, Any], inputs: dict[str, Any], errors: list[str]) -> None:
    actual_keys = tuple(document.keys())
    if set(actual_keys) != set(TOP_LEVEL_KEYS):
        errors.append(f"$: expected keys {list(TOP_LEVEL_KEYS)}, found {list(actual_keys)}")
        return
    if tuple(actual_keys) != TOP_LEVEL_KEYS:
        errors.append(f"$: key order must be {list(TOP_LEVEL_KEYS)}")
    if document.get("bomFormat") != BOM_FORMAT:
        errors.append(f"$.bomFormat: expected {BOM_FORMAT!r}")
    if document.get("specVersion") != SPEC_VERSION:
        errors.append(f"$.specVersion: expected {SPEC_VERSION!r}")
    if document.get("version") != BOM_VERSION:
        errors.append(f"$.version: expected {BOM_VERSION}")
    serial = document.get("serialNumber")
    if not isinstance(serial, str) or not SERIAL_RE.fullmatch(serial):
        errors.append("$.serialNumber: expected a lowercase RFC 4122 UUIDv5 urn:uuid")
    else:
        expected_serial = build_serial_number(inputs)
        if serial != expected_serial:
            errors.append(f"$.serialNumber: expected {expected_serial}, found {serial}")

    metadata = document.get("metadata")
    if not isinstance(metadata, dict):
        errors.append("$.metadata: expected an object")
        return
    if tuple(metadata.keys()) != ("tools", "component", "properties"):
        errors.append("$.metadata: keys/order must be tools, component, properties")
    tools = metadata.get("tools")
    tool_components = tools.get("components") if isinstance(tools, dict) else None
    if not isinstance(tool_components, list):
        errors.append("$.metadata.tools.components: expected an array")
    else:
        if len(tool_components) != len(EXPECTED_TOOLS):
            errors.append(
                f"$.metadata.tools.components: expected {len(EXPECTED_TOOLS)} build-only tools, found {len(tool_components)}"
            )
        seen_roles: list[str] = []
        for index, tool in enumerate(tool_components):
            where = f"$.metadata.tools.components[{index}]"
            if not isinstance(tool, dict):
                errors.append(f"{where}: expected an object")
                continue
            allowed = {"type", "name", "version", "description", "licenses", "properties", "purl"}
            unknown = sorted(set(tool) - allowed)
            if unknown:
                errors.append(f"{where}: unexpected keys {unknown}")
            props = _property_map(tool)
            role = props.get("tivirust:sbom:tool:role", "")
            seen_roles.append(role)
            if role not in EXPECTED_TOOLS:
                errors.append(f"{where}: unknown tool role {role!r}")
                continue
            expected = EXPECTED_TOOLS[role]
            for field in ("type", "name", "version"):
                if tool.get(field) != expected[field]:
                    errors.append(f"{where}.{field}: expected {expected[field]!r}")
            if props.get("tivirust:sbom:scope") != "build-only":
                errors.append(f"{where}: build tool must declare tivirust:sbom:scope=build-only")
            if not props.get("tivirust:sbom:tool:version-source"):
                errors.append(f"{where}: missing tivirust:sbom:tool:version-source")
            licenses = tool.get("licenses")
            if licenses != [{"expression": expected["license"]}]:
                errors.append(f"{where}.licenses: expected {expected['license']!r}")
        if seen_roles and seen_roles != list(EXPECTED_TOOLS):
            errors.append(
                f"$.metadata.tools.components: roles/order must be {list(EXPECTED_TOOLS)}, found {seen_roles}"
            )

    root_component = metadata.get("component")
    if not isinstance(root_component, dict):
        errors.append("$.metadata.component: expected an object")
    else:
        if root_component.get("bom-ref") != ROOT_REF:
            errors.append(f"$.metadata.component.bom-ref: expected {ROOT_REF!r}")
        if root_component.get("type") != "application":
            errors.append("$.metadata.component.type: expected application")
        if root_component.get("name") != "tivirust-packaging-spike":
            errors.append("$.metadata.component.name: unexpected value")
        if root_component.get("version") != APP_VERSION:
            errors.append(f"$.metadata.component.version: expected {APP_VERSION!r}")
        if root_component.get("licenses") != [{"expression": PROJECT_LICENSE}]:
            errors.append("$.metadata.component.licenses: expected GPL-3.0-or-later")
        root_props = _property_map(root_component)
        if root_props.get("tivirust:apk:application-id") != APP_ID:
            errors.append("$.metadata.component: missing/wrong tivirust:apk:application-id")
        if root_props.get("tivirust:apk:version-code") != str(APP_VERSION_CODE):
            errors.append("$.metadata.component: missing/wrong tivirust:apk:version-code")
        if root_props.get("tivirust:sbom:not-for-release") != "true":
            errors.append("$.metadata.component: missing tivirust:sbom:not-for-release=true")

    metadata_properties = metadata.get("properties")
    if not isinstance(metadata_properties, list):
        errors.append("$.metadata.properties: expected an array")
    else:
        props = _property_map({"properties": metadata_properties})
        if props.get("tivirust:sbom:profile") != SBOM_PROFILE:
            errors.append(f"$.metadata.properties: tivirust:sbom:profile must be {SBOM_PROFILE!r}")
        if props.get("tivirust:sbom:input:apk-artifacts:sha256") != inputs["artifacts_sha256"]:
            errors.append("$.metadata.properties: apk-artifacts input SHA-256 does not match the versioned evidence file")
        if props.get("tivirust:sbom:input:apk-inventory:sha256") != inputs["inventory_sha256"]:
            errors.append("$.metadata.properties: apk-inventory input SHA-256 does not match the versioned inventory file")

    components = document.get("components")
    if not isinstance(components, list):
        errors.append("$.components: expected an array")
    else:
        expected_count = 2 + sum(int(expected["count"]) for expected in EXPECTED_RUNTIME.values())
        if len(components) != expected_count:
            errors.append(f"$.components: expected {expected_count} components, found {len(components)}")
        refs: list[str] = []
        artifact_by_ref = {ARTIFACT_REFS[abi]: abi for abi in ABIS}
        for index, component in enumerate(components):
            where = f"$.components[{index}]"
            if not isinstance(component, dict):
                errors.append(f"{where}: expected an object")
                continue
            ref = component.get("bom-ref")
            if not isinstance(ref, str) or not ref:
                errors.append(f"{where}: missing bom-ref")
                continue
            refs.append(ref)
            props = _property_map(component)
            if ref in artifact_by_ref:
                abi = artifact_by_ref[ref]
                if component.get("type") != "file":
                    errors.append(f"{where}: artifact component must have type file")
                if props.get("tivirust:apk:abi") != abi:
                    errors.append(f"{where}: tivirust:apk:abi must be {abi}")
                hashes = component.get("hashes")
                expected_hash = next(a["sha256"] for a in inputs["artifacts"]["artifacts"] if a["abi"] == abi)
                if hashes != [{"alg": "SHA-256", "content": expected_hash}]:
                    errors.append(f"{where}.hashes: does not match apk-artifacts.json for {abi}")
                if props.get("tivirust:apk:bytes") != str(
                    next(a["bytes"] for a in inputs["artifacts"]["artifacts"] if a["abi"] == abi)
                ):
                    errors.append(f"{where}: tivirust:apk:bytes does not match apk-artifacts.json for {abi}")
                if props.get("tivirust:sbom:scope") != "artifact":
                    errors.append(f"{where}: artifact scope must be 'artifact'")
            else:
                if component.get("type") != "library":
                    errors.append(f"{where}: runtime component must have type library")
                if props.get("tivirust:sbom:scope") != "runtime":
                    errors.append(f"{where}: runtime component must declare tivirust:sbom:scope=runtime")
                if not props.get("tivirust:sbom:runtime:role"):
                    errors.append(f"{where}: missing tivirust:sbom:runtime:role")
            licenses = component.get("licenses")
            if not isinstance(licenses, list) or len(licenses) != 1 or not isinstance(licenses[0], dict):
                errors.append(f"{where}.licenses: expected a single SPDX expression object")
            elif not isinstance(licenses[0].get("expression"), str) or not licenses[0]["expression"].strip():
                errors.append(f"{where}.licenses: missing SPDX expression")
            if "purl" in component and not isinstance(component["purl"], str):
                errors.append(f"{where}.purl: expected a string")
        if len(refs) != len(set(refs)):
            errors.append("$.components: duplicate bom-ref values")
        if sorted(refs) != refs:
            errors.append("$.components: components must be sorted by bom-ref")

    dependencies = document.get("dependencies")
    if not isinstance(dependencies, list):
        errors.append("$.dependencies: expected an array")
    else:
        node_refs = {ROOT_REF}
        if isinstance(components, list):
            node_refs.update(c.get("bom-ref") for c in components if isinstance(c, dict) and isinstance(c.get("bom-ref"), str))
        seen_refs: list[str] = []
        edges: dict[str, list[str]] = {}
        for index, entry in enumerate(dependencies):
            where = f"$.dependencies[{index}]"
            if not isinstance(entry, dict) or set(entry) != {"ref", "dependsOn"}:
                errors.append(f"{where}: expected exactly ref and dependsOn")
                continue
            ref = entry["ref"]
            depends_on = entry["dependsOn"]
            if not isinstance(ref, str) or ref not in node_refs:
                errors.append(f"{where}.ref: does not resolve to a declared component or the root ({ref!r})")
                continue
            if not isinstance(depends_on, list) or not all(isinstance(item, str) for item in depends_on):
                errors.append(f"{where}.dependsOn: expected an array of strings")
                continue
            if depends_on != sorted(set(depends_on)):
                errors.append(f"{where}.dependsOn: must be sorted and unique")
            for target in depends_on:
                if target not in node_refs:
                    errors.append(f"{where}.dependsOn: unresolved reference {target!r}")
                if target == ref:
                    errors.append(f"{where}: self-dependency")
            seen_refs.append(ref)
            edges[ref] = depends_on
        if len(seen_refs) != len(set(seen_refs)):
            errors.append("$.dependencies: duplicate ref entries")
        if sorted(seen_refs) != seen_refs:
            errors.append("$.dependencies: dependencies must be sorted by ref")
        if set(edges) != node_refs:
            missing = sorted(node_refs - set(edges))
            errors.append(f"$.dependencies: missing dependency entry for {missing}")
        if isinstance(components, list) and not any(errors):
            try:
                expected_edges = _validate_relations(inputs)
            except ApkSbomError as exc:
                errors.append(f"input relations are invalid: {exc}")
            else:
                if edges != expected_edges:
                    errors.append("$.dependencies: graph does not match apk-spike-inventory.json relations")

    for finding in scan_forbidden_content(document):
        errors.append(f"forbidden content: {finding}")


def validate_document(document: dict[str, Any], inputs: dict[str, Any]) -> list[str]:
    """Validate an already parsed BOM document; return a list of errors."""
    errors: list[str] = []
    _validate_structure(document, inputs, errors)
    expected = assemble_bom(inputs)
    diff = _diff(expected, document)
    if diff:
        errors.append(f"BOM differs from the generated output in {len(diff)} place(s):")
        errors.extend(f"  {line}" for line in diff[:12])
        if len(diff) > 12:
            errors.append(f"  ... and {len(diff) - 12} more")
    return errors


def validate_bytes(raw: bytes, inputs: dict[str, Any], *, check: bool = False) -> list[str]:
    """Validate raw artifact bytes; with ``check`` require byte identity to generator output."""
    try:
        document = parse_artifact_bytes(raw)
    except ApkSbomError as exc:
        return [str(exc)]
    errors = validate_document(document, inputs)
    if check:
        expected = serialize_bom(assemble_bom(inputs))
        if raw != expected:
            errors.append(
                "artifact is not byte-identical to generated output "
                f"(expected sha256 {sha256_bytes(expected)}, {len(expected)} bytes; "
                f"found sha256 {sha256_bytes(raw)}, {len(raw)} bytes)"
            )
    return errors


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate the TiviRust APK/spike SBOM (profile "
            "tivirust-apk-cdx-1.5-subset-v1) against its versioned inputs."
        )
    )
    parser.add_argument("--root", type=Path, default=default_root(), help="Repository root (default: inferred)")
    parser.add_argument(
        "--artifact", type=Path, default=None, help="Artifact path (default: <root>/docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json)"
    )
    parser.add_argument("--artifacts", type=Path, default=None, help="Override for apk-artifacts.json")
    parser.add_argument("--inventory", type=Path, default=None, help="Override for apk-spike-inventory.json")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Also require byte-identical equality with freshly generated output",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    root = args.root.resolve()
    artifact_path = args.artifact.resolve() if args.artifact is not None else (root / "docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json")
    shown = display_path(artifact_path, root)

    try:
        inputs = load_inputs(
            root,
            artifacts_path=args.artifacts.resolve() if args.artifacts is not None else None,
            inventory_path=args.inventory.resolve() if args.inventory is not None else None,
        )
        validate_inputs(inputs)
    except ApkSbomError as exc:
        print(f"error: invalid APK SBOM inputs: {exc}", file=sys.stderr)
        return 1

    try:
        raw = artifact_path.read_bytes()
    except OSError as exc:
        print(f"error: cannot read APK SBOM artifact {shown}: {exc}", file=sys.stderr)
        return 1

    errors = validate_bytes(raw, inputs, check=args.check)
    if errors:
        print(f"APK SBOM validation failed ({shown}):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    digest = hashlib.sha256(raw).hexdigest()
    bom = parse_artifact_bytes(raw)
    components = len(bom["components"])
    tools = len(bom["metadata"]["tools"]["components"])
    edges = sum(len(entry["dependsOn"]) for entry in bom["dependencies"])
    suffix = " (byte-identical to generated output)" if args.check else ""
    print(
        f"OK: APK SBOM validation passed{suffix} ({shown}; sha256 {digest}; "
        f"{len(raw)} bytes; {components} components; {tools} build-only tools; "
        f"{edges} dependency edge(s))."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
