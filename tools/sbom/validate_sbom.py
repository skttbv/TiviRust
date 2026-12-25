#!/usr/bin/env python3
"""Validate the reproducible TiviRust workspace SBOM.

Usage (from the repository root):
    python3 tools/sbom/validate_sbom.py
    python3 tools/sbom/validate_sbom.py --check

Without ``--check`` the artifact is parsed and checked against the documented
CycloneDX 1.5 JSON subset, the expected current workspace values (components,
purls, licenses, evidence hashes, dependency graph, deterministic serial
number) and the prohibition on timestamps, VCS metadata and local absolute
paths. With ``--check`` the artifact must additionally be byte-identical to
freshly generated output.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from sbom_lib import (
    BOM_FORMAT,
    BOM_VERSION,
    DEFAULT_ARTIFACT_RELPATH,
    GENERATOR_NAME,
    GENERATOR_VERSION,
    PROJECT_LICENSE,
    ROOT_COMPONENT_DESCRIPTION,
    ROOT_COMPONENT_NAME,
    ROOT_COMPONENT_REF,
    ROOT_COMPONENT_TYPE,
    SBOM_PROFILE,
    SERIAL_RE,
    SPEC_VERSION,
    SbomError,
    assemble_bom,
    default_root,
    display_path,
    load_workspace,
    serialize_bom,
)

TOP_LEVEL_KEYS = (
    "bomFormat",
    "specVersion",
    "serialNumber",
    "version",
    "metadata",
    "components",
    "dependencies",
)
METADATA_KEYS = ("tools", "component", "properties")
FORBIDDEN_KEY_NAMES = {
    "timestamp",
    "generatedat",
    "generated",
    "createdat",
    "created",
    "date",
    "commit",
    "gitcommit",
    "githead",
    "git",
    "revision",
    "vcs",
}
ABSOLUTE_PATH_PATTERNS = (
    re.compile(
        r"(?:^|[\s\"'=(])/(?:Users|home|root|private|tmp|var|opt|mnt|Volumes|"
        r"workspace|builds|runner|srv)/"
    ),
    re.compile(r"^[A-Za-z]:[\\/]"),
    re.compile(r"^\\\\"),
    re.compile(r"^file://", re.IGNORECASE),
    re.compile(r"^~[\\/]"),
    re.compile(r"^/"),
)
TIMESTAMP_PATTERN = re.compile(
    r"\b\d{4}-\d{2}-\d{2}"
    r"(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)?\b"
)
ERROR_VALUE_LIMIT = 120
DIFF_LIMIT = 12


def _short(value: object, limit: int = ERROR_VALUE_LIMIT) -> str:
    try:
        rendered = json.dumps(value, ensure_ascii=False, sort_keys=True)
    except (TypeError, ValueError):
        rendered = repr(value)
    if len(rendered) <= limit:
        return rendered
    return rendered[: limit - 3] + "..."


def _type_name(value: object) -> str:
    return type(value).__name__


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _check_object_keys(
    obj: object,
    allowed: set[str] | tuple[str, ...],
    required: set[str] | tuple[str, ...],
    where: str,
    errors: list[str],
) -> bool:
    if not isinstance(obj, dict):
        errors.append(f"{where}: expected a JSON object, found {_type_name(obj)}")
        return False
    allowed_set = set(allowed)
    required_set = set(required)
    unknown = sorted(set(obj) - allowed_set)
    if unknown:
        rendered: list[str] = []
        for key in unknown:
            if key.casefold() in FORBIDDEN_KEY_NAMES:
                rendered.append(
                    f"{key!r} (timestamps, dates and VCS metadata are forbidden "
                    "in this reproducible artifact)"
                )
            else:
                rendered.append(repr(key))
        errors.append(f"{where}: unexpected key(s): {', '.join(rendered)}")
    missing = [key for key in sorted(required_set) if key not in obj]
    if missing:
        errors.append(
            f"{where}: missing required key(s): "
            + ", ".join(repr(key) for key in missing)
        )
    return not unknown and not missing


def _validate_licenses(value: object, where: str, errors: list[str]) -> None:
    expected = [{"expression": PROJECT_LICENSE}]
    if value != expected:
        errors.append(
            f"{where}: expected exactly one SPDX license expression "
            f"({expected!r}), found {_short(value)}"
        )


def _validate_property_list(
    value: object,
    expected_properties: list[dict],
    where: str,
    errors: list[str],
) -> None:
    if not isinstance(value, list):
        errors.append(f"{where}: expected an array of property objects")
        return
    names: list[str] = []
    expected_names = [item["name"] for item in expected_properties]
    expected_by_name = {item["name"]: item["value"] for item in expected_properties}
    for index, item in enumerate(value):
        item_where = f"{where}[{index}]"
        if not _check_object_keys(item, {"name", "value"}, {"name", "value"}, item_where, errors):
            continue
        name = item.get("name")
        prop_value = item.get("value")
        if not isinstance(name, str) or not name:
            errors.append(f"{item_where}.name: expected a non-empty string")
            continue
        if not isinstance(prop_value, str):
            errors.append(f"{item_where}.value: expected a string for property {name!r}")
            continue
        names.append(name)
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        errors.append(f"{where}: duplicate property name(s): {duplicates!r}")
    if names != expected_names:
        errors.append(
            f"{where}: expected properties in order {expected_names!r}, found {names!r}"
        )
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        prop_value = item.get("value")
        if (
            isinstance(name, str)
            and name in expected_by_name
            and isinstance(prop_value, str)
            and prop_value != expected_by_name[name]
        ):
            errors.append(
                f"{where}[{index}].value: property {name!r} has unexpected value "
                f"{_short(prop_value)}; expected {expected_by_name[name]!r}"
            )


def _validate_tools(tools: object, expected_tools: dict, errors: list[str]) -> None:
    where = "metadata.tools"
    if not _check_object_keys(tools, {"components"}, {"components"}, where, errors):
        return
    assert isinstance(tools, dict)
    components = tools.get("components")
    expected_components = expected_tools["components"]
    if not isinstance(components, list):
        errors.append(f"{where}.components: expected an array")
        return
    if len(components) != len(expected_components):
        errors.append(
            f"{where}.components: expected exactly {len(expected_components)} tool "
            f"component(s), found {len(components)}"
        )
    allowed = {"type", "name", "version", "description"}
    for index, item in enumerate(components):
        item_where = f"{where}.components[{index}]"
        if not _check_object_keys(item, allowed, allowed, item_where, errors):
            continue
        if index >= len(expected_components):
            continue
        expected_item = expected_components[index]
        for field in ("type", "name", "version", "description"):
            if item.get(field) != expected_item[field]:
                errors.append(
                    f"{item_where}.{field}: expected {expected_item[field]!r}, "
                    f"found {item.get(field)!r}"
                )


def _validate_root_component(
    component: object, expected: dict, errors: list[str]
) -> None:
    where = "metadata.component"
    required = {"type", "bom-ref", "name", "description", "licenses"}
    allowed = set(required)
    if "version" in expected:
        allowed.add("version")
    if not _check_object_keys(component, allowed, required, where, errors):
        return
    assert isinstance(component, dict)
    fixed_fields = {
        "type": ROOT_COMPONENT_TYPE,
        "bom-ref": ROOT_COMPONENT_REF,
        "name": ROOT_COMPONENT_NAME,
        "description": ROOT_COMPONENT_DESCRIPTION,
    }
    for field, expected_value in fixed_fields.items():
        if component.get(field) != expected_value:
            errors.append(
                f"{where}.{field}: expected {expected_value!r}, "
                f"found {component.get(field)!r}"
            )
    if "version" in expected:
        if component.get("version") != expected["version"]:
            errors.append(
                f"{where}.version: expected {expected['version']!r}, "
                f"found {component.get('version')!r}"
            )
    _validate_licenses(component.get("licenses"), f"{where}.licenses", errors)


def _validate_components(
    components: list, expected_components: list[dict], errors: list[str]
) -> None:
    expected_by_name = {item["name"]: item for item in expected_components}
    expected_names = [item["name"] for item in expected_components]
    required = {
        "type",
        "bom-ref",
        "name",
        "version",
        "licenses",
        "purl",
        "properties",
    }
    allowed = set(required) | {"description"}
    seen_names: list[str] = []
    seen_refs: list[str] = []
    for index, item in enumerate(components):
        where = f"components[{index}]"
        if not _check_object_keys(item, allowed, required, where, errors):
            continue
        assert isinstance(item, dict)
        name = item.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"{where}.name: expected a non-empty string")
            continue
        seen_names.append(name)
        expected_item = expected_by_name.get(name)
        if expected_item is None:
            errors.append(
                f"{where}.name: unexpected component {name!r}; expected only "
                f"{expected_names!r}"
            )
            continue
        if item.get("type") != "library":
            errors.append(
                f"{where}.type: expected 'library', found {item.get('type')!r}"
            )
        expected_purl = expected_item["purl"]
        if item.get("purl") != expected_purl:
            errors.append(
                f"{where}.purl: expected {expected_purl!r}, found {item.get('purl')!r}"
            )
        if item.get("bom-ref") != expected_purl:
            errors.append(
                f"{where}.bom-ref: expected stable purl {expected_purl!r}, "
                f"found {item.get('bom-ref')!r}"
            )
        if isinstance(item.get("bom-ref"), str):
            seen_refs.append(item["bom-ref"])
        if item.get("version") != expected_item["version"]:
            errors.append(
                f"{where}.version: expected {expected_item['version']!r}, "
                f"found {item.get('version')!r}"
            )
        expected_description = expected_item.get("description")
        if expected_description is not None:
            if item.get("description") != expected_description:
                errors.append(
                    f"{where}.description: expected {expected_description!r}, "
                    f"found {item.get('description')!r}"
                )
        elif "description" in item:
            errors.append(f"{where}.description: unexpected field")
        _validate_licenses(item.get("licenses"), f"{where}.licenses", errors)
        _validate_property_list(
            item.get("properties"),
            expected_item["properties"],
            f"{where}.properties",
            errors,
        )
    duplicate_names = sorted(
        {name for name in seen_names if seen_names.count(name) > 1}
    )
    if duplicate_names:
        errors.append(f"components: duplicate component name(s): {duplicate_names!r}")
    duplicate_refs = sorted(
        {ref for ref in seen_refs if seen_refs.count(ref) > 1}
    )
    if duplicate_refs:
        errors.append(f"components: duplicate bom-ref value(s): {duplicate_refs!r}")
    missing = [name for name in expected_names if name not in seen_names]
    extra = [name for name in seen_names if name not in expected_names]
    if missing:
        errors.append(f"components: missing expected component(s): {missing!r}")
    if extra:
        errors.append(f"components: unexpected component(s): {extra!r}")
    if not missing and not extra and seen_names != expected_names:
        errors.append(
            f"components: expected deterministic order {expected_names!r}, "
            f"found {seen_names!r}"
        )


def _validate_dependencies(
    dependencies: object,
    expected_dependencies: list[dict],
    component_refs: set[str],
    errors: list[str],
) -> None:
    where = "dependencies"
    if not isinstance(dependencies, list):
        errors.append(f"{where}: expected an array")
        return
    expected_map = {
        item["ref"]: item["dependsOn"] for item in expected_dependencies
    }
    found_map: dict[str, list[str]] = {}
    for index, item in enumerate(dependencies):
        item_where = f"{where}[{index}]"
        if not _check_object_keys(
            item, {"ref", "dependsOn"}, {"ref", "dependsOn"}, item_where, errors
        ):
            continue
        assert isinstance(item, dict)
        ref = item.get("ref")
        depends_on = item.get("dependsOn")
        if not isinstance(ref, str) or not ref:
            errors.append(f"{item_where}.ref: expected a non-empty string")
            continue
        if not isinstance(depends_on, list) or not all(
            isinstance(target, str) for target in depends_on
        ):
            errors.append(
                f"{item_where}.dependsOn: expected an array of string component references"
            )
            continue
        if ref in found_map:
            errors.append(f"{item_where}.ref: duplicate dependency entry for {ref!r}")
            continue
        if ref not in component_refs:
            errors.append(f"{item_where}.ref: unknown component reference {ref!r}")
        for target in depends_on:
            if target == ref:
                errors.append(
                    f"{item_where}.dependsOn: {ref!r} must not depend on itself"
                )
            elif target not in component_refs:
                errors.append(
                    f"{item_where}.dependsOn: unknown component reference {target!r} "
                    f"referenced by {ref!r}"
                )
        if len(set(depends_on)) != len(depends_on):
            errors.append(
                f"{item_where}.dependsOn: duplicate references for {ref!r}"
            )
        if depends_on != sorted(depends_on):
            errors.append(
                f"{item_where}.dependsOn: expected lexicographic order "
                f"{sorted(depends_on)!r}, found {depends_on!r}"
            )
        found_map[ref] = list(depends_on)
    for ref in expected_map:
        if ref not in found_map:
            errors.append(f"{where}: missing entry for component {ref!r}")
    for ref in found_map:
        if ref not in expected_map:
            errors.append(f"{where}: unexpected entry for {ref!r}")
    for ref in sorted(set(found_map) & set(expected_map)):
        if found_map[ref] != expected_map[ref]:
            errors.append(
                f"{where}[{ref!r}].dependsOn: expected {expected_map[ref]!r}, "
                f"found {found_map[ref]!r}"
            )


def _diff_json(
    actual: object,
    expected: object,
    path: str = "$",
    limit: int = DIFF_LIMIT,
    diffs: list[str] | None = None,
) -> list[str]:
    if diffs is None:
        diffs = []
    if len(diffs) >= limit:
        return diffs
    if type(actual) is not type(expected):
        diffs.append(
            f"{path}: expected {_short(expected)}, found {_short(actual)}"
        )
        return diffs
    if isinstance(expected, dict):
        for key in sorted(set(actual) | set(expected)):
            if len(diffs) >= limit:
                break
            if key not in actual:
                diffs.append(
                    f"{path}.{key}: missing (expected {_short(expected[key])})"
                )
            elif key not in expected:
                diffs.append(
                    f"{path}.{key}: unexpected field ({_short(actual[key])})"
                )
            else:
                _diff_json(actual[key], expected[key], f"{path}.{key}", limit, diffs)
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            diffs.append(
                f"{path}: expected {len(expected)} item(s), found {len(actual)}"
            )
        for index in range(min(len(actual), len(expected))):
            if len(diffs) >= limit:
                break
            _diff_json(
                actual[index],
                expected[index],
                f"{path}[{index}]",
                limit,
                diffs,
            )
    elif actual != expected:
        diffs.append(f"{path}: expected {_short(expected)}, found {_short(actual)}")
    return diffs


def _check_string_content(value: str, where: str, errors: list[str]) -> None:
    for pattern in ABSOLUTE_PATH_PATTERNS:
        if pattern.search(value):
            errors.append(
                f"{where}: contains a local absolute path or file URI: {_short(value)}"
            )
            break
    if TIMESTAMP_PATTERN.search(value):
        errors.append(
            f"{where}: contains a date or timestamp-like value: {_short(value)}"
        )


def _scan_forbidden_content(value: object, where: str, errors: list[str]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                errors.append(f"{where}: object key is not a string")
                continue
            if key.casefold() in FORBIDDEN_KEY_NAMES:
                errors.append(
                    f"{where}.{key}: forbidden variable field (timestamps, dates "
                    "and VCS metadata are not allowed)"
                )
            else:
                _check_string_content(key, f"{where}.{key} (key)", errors)
            _scan_forbidden_content(item, f"{where}.{key}", errors)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _scan_forbidden_content(item, f"{where}[{index}]", errors)
    elif isinstance(value, str):
        _check_string_content(value, where, errors)


def _validate_document(
    artifact: object,
    expected: dict,
    errors: list[str],
) -> None:
    if not isinstance(artifact, dict):
        errors.append("top-level JSON value must be an object")
        return
    _check_object_keys(artifact, TOP_LEVEL_KEYS, TOP_LEVEL_KEYS, "top-level", errors)

    if artifact.get("bomFormat") != BOM_FORMAT:
        errors.append(
            f"top-level.bomFormat: expected {BOM_FORMAT!r}, "
            f"found {artifact.get('bomFormat')!r}"
        )
    if artifact.get("specVersion") != SPEC_VERSION:
        errors.append(
            f"top-level.specVersion: expected {SPEC_VERSION!r}, "
            f"found {artifact.get('specVersion')!r}"
        )
    version = artifact.get("version")
    if isinstance(version, bool) or version != BOM_VERSION:
        errors.append(
            f"top-level.version: expected integer {BOM_VERSION}, found {_short(version)}"
        )
    serial = artifact.get("serialNumber")
    if not isinstance(serial, str) or not SERIAL_RE.fullmatch(serial):
        errors.append(
            "top-level.serialNumber: expected a lowercase RFC 4122 UUIDv5 URN "
            f"(urn:uuid:...), found {_short(serial)}"
        )
    elif serial != expected["serialNumber"]:
        errors.append(
            "top-level.serialNumber: does not match the deterministic UUIDv5 derived "
            f"from current inputs (found {serial!r}, expected {expected['serialNumber']!r})"
        )

    metadata = artifact.get("metadata")
    if _check_object_keys(metadata, METADATA_KEYS, METADATA_KEYS, "metadata", errors):
        assert isinstance(metadata, dict)
        _validate_tools(metadata.get("tools"), expected["metadata"]["tools"], errors)
        _validate_root_component(
            metadata.get("component"), expected["metadata"]["component"], errors
        )
        _validate_property_list(
            metadata.get("properties"),
            expected["metadata"]["properties"],
            "metadata.properties",
            errors,
        )

    component_refs: set[str] = set()
    components = artifact.get("components")
    if isinstance(components, list):
        for item in components:
            if isinstance(item, dict) and isinstance(item.get("bom-ref"), str):
                component_refs.add(item["bom-ref"])
        _validate_components(components, expected["components"], errors)
    else:
        errors.append("components: expected an array of component objects")

    _validate_dependencies(
        artifact.get("dependencies"),
        expected["dependencies"],
        component_refs,
        errors,
    )

    _scan_forbidden_content(artifact, "$", errors)

    diffs = _diff_json(artifact, expected)
    if diffs:
        errors.append(
            "artifact does not match the SBOM derived from current workspace inputs:"
        )
        errors.extend(diffs)
        if len(diffs) >= DIFF_LIMIT:
            errors.append("(further differences omitted)")


def run_validation(
    root: Path,
    artifact_path: Path,
    check: bool = False,
) -> tuple[list[str], dict]:
    """Validate an artifact and return ``(errors, stats)``."""
    root = root.resolve()
    shown = display_path(artifact_path, root)
    errors: list[str] = []
    stats: dict = {}
    try:
        raw = artifact_path.read_bytes()
    except OSError as exc:
        return [f"cannot read artifact {shown}: {exc}"], stats
    stats["sha256"] = hashlib.sha256(raw).hexdigest()
    stats["bytes"] = len(raw)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [f"artifact is not valid UTF-8: {exc}"], stats
    try:
        artifact = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except (json.JSONDecodeError, ValueError) as exc:
        return [f"artifact is not valid JSON: {exc}"], stats

    try:
        inputs = load_workspace(root)
        expected = assemble_bom(inputs)
    except SbomError as exc:
        return [f"cannot derive expected SBOM from workspace inputs: {exc}"], stats
    stats["components"] = len(expected["components"])
    stats["edges"] = sum(len(item["dependsOn"]) for item in expected["dependencies"])

    _validate_document(artifact, expected, errors)

    if check:
        canonical = serialize_bom(expected)
        if raw != canonical:
            canonical_digest = hashlib.sha256(canonical).hexdigest()
            errors.append(
                "artifact is not byte-identical to generator output "
                f"(expected sha256 {canonical_digest}, {len(canonical)} bytes; "
                f"found {stats['sha256']}, {len(raw)} bytes); regenerate with "
                "python3 tools/sbom/generate_sbom.py"
            )
    return errors, stats


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate the reproducible TiviRust workspace SBOM against the "
            "documented subset profile and current workspace inputs."
        )
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=default_root(),
        help="Cargo workspace root (default: repository root inferred from this script)",
    )
    parser.add_argument(
        "--artifact",
        type=Path,
        default=None,
        help=f"SBOM artifact path (default: <root>/{DEFAULT_ARTIFACT_RELPATH})",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=(
            "Also require the artifact to be byte-identical to freshly generated "
            "output (exits non-zero otherwise)"
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    root = args.root.resolve()
    artifact = (
        args.artifact.resolve()
        if args.artifact is not None
        else (root / DEFAULT_ARTIFACT_RELPATH)
    )
    shown = display_path(artifact, root)
    errors, stats = run_validation(root, artifact, check=args.check)
    if errors:
        print(f"SBOM validation failed for {shown}:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    byte_note = " (byte-identical to generated output)" if args.check else ""
    print(
        f"OK: SBOM validation passed{byte_note} ({shown}; sha256 {stats['sha256']}; "
        f"{stats['bytes']} bytes; {stats['components']} components; "
        f"{stats['edges']} dependency edge(s))."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
