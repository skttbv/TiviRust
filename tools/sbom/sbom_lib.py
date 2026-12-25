"""Shared model and deterministic serialization for the TiviRust workspace SBOM.

Only the Python standard library is used (tested with Python 3.10, which has
no ``tomllib``). Workspace manifests are read with the strict TOML subset
parser in :mod:`mini_toml`, ``Cargo.lock`` is parsed with the small strict
parser below, and both are hashed as evidence. No Cargo subprocess, network
access or package installation is involved.

The artifact is a documented subset of CycloneDX 1.5 JSON (profile
``tivirust-cdx-1.5-subset-v1``). See ``docs/compliance/sbom/README.md``.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from mini_toml import TomlSubsetError, parse_toml_subset

BOM_FORMAT = "CycloneDX"
SPEC_VERSION = "1.5"
BOM_VERSION = 1
SBOM_PROFILE = "tivirust-cdx-1.5-subset-v1"
GENERATOR_NAME = "tivirust-sbom-generator"
GENERATOR_VERSION = "0.1.0"
PROJECT_LICENSE = "GPL-3.0-or-later"
DEFAULT_ARTIFACT_RELPATH = "docs/compliance/sbom/tivirust-sbom.cdx.json"

ROOT_COMPONENT_TYPE = "application"
ROOT_COMPONENT_REF = "workspace:tivirust"
ROOT_COMPONENT_NAME = "tivirust-workspace"
ROOT_COMPONENT_DESCRIPTION = (
    "TiviRust Cargo workspace root; covers workspace member crates only."
)
TOOL_DESCRIPTION = (
    "Deterministic generator for the TiviRust CycloneDX 1.5 JSON subset "
    "profile (tivirust-cdx-1.5-subset-v1)."
)

PROP_PROFILE = "tivirust:sbom:profile"
PROP_LOCK_SHA256 = "tivirust:sbom:input:cargo-lock:sha256"
PROP_ROOT_MANIFEST_SHA256 = "tivirust:sbom:input:cargo-toml:sha256"
PROP_CRATE_MANIFEST_PATH = "tivirust:sbom:input:crate-cargo-toml:path"
PROP_CRATE_MANIFEST_SHA256 = "tivirust:sbom:input:crate-cargo-toml:sha256"

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SERIAL_RE = re.compile(
    r"^urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
PURL_PART_RE = re.compile(r"^[A-Za-z0-9._+-]+$")
CRATE_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")
LOCK_SUPPORTED_VERSIONS = {3, 4}

ALLOWED_PATH_DEPENDENCY_KEYS = {
    "path",
    "version",
    "package",
    "optional",
    "features",
    "default-features",
    "public",
}
ALLOWED_WORKSPACE_INHERIT_KEYS = {
    "workspace",
    "features",
    "optional",
    "default-features",
    "public",
}
EXTERNAL_DEPENDENCY_KEYS = {"git", "branch", "tag", "rev", "registry"}


class SbomError(RuntimeError):
    """Raised when SBOM inputs are missing, stale or outside the profile."""


@dataclass(frozen=True)
class Component:
    """One workspace crate captured in the SBOM."""

    name: str
    version: str
    license: str
    description: str
    manifest_path: str
    manifest_sha256: str
    dependencies: tuple[str, ...]


@dataclass(frozen=True)
class WorkspaceInputs:
    """Everything needed to assemble the deterministic SBOM for a workspace."""

    lock_sha256: str
    root_manifest_sha256: str
    components: tuple[Component, ...]


def default_root() -> Path:
    """Return the repository root inferred from this file's location."""
    return Path(__file__).resolve().parents[2]


def sha256_bytes(data: bytes) -> str:
    """Return the lowercase hexadecimal SHA-256 digest of ``data``."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """Return the lowercase hexadecimal SHA-256 digest of a file's bytes."""
    return sha256_bytes(path.read_bytes())


def display_path(path: Path, root: Path) -> str:
    """Render a path relative to the workspace root when possible."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def package_purl(name: str, version: str) -> str:
    """Build the canonical Cargo package URL used for this profile."""
    if not PURL_PART_RE.fullmatch(name) or not PURL_PART_RE.fullmatch(version):
        raise SbomError(
            f"cannot build a canonical Cargo purl for {name!r}@{version!r}; "
            "extend purl encoding in the generator"
        )
    return f"pkg:cargo/{name}@{version}"


def _parse_manifest(text: str, source: str) -> dict:
    """Parse a Cargo.toml with the strict TOML subset parser."""
    try:
        return parse_toml_subset(text, source)
    except TomlSubsetError as exc:
        raise SbomError(str(exc)) from exc


def _read_text_file(path: Path, root: Path) -> tuple[bytes, str]:
    shown = display_path(path, root)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise SbomError(f"cannot read {shown}: {exc}") from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SbomError(f"{shown} is not valid UTF-8: {exc}") from exc
    return raw, text


def _resolve_required_field(
    package: dict,
    field: str,
    workspace_package: dict,
    manifest_rel: str,
    package_name: str,
) -> str:
    if field not in package:
        raise SbomError(
            f"{manifest_rel}: package {package_name!r} does not define {field!r} "
            "(directly or inherited from [workspace.package])"
        )
    raw = package[field]
    if isinstance(raw, str):
        value = raw.strip()
        if not value:
            raise SbomError(
                f"{manifest_rel}: package {package_name!r} has an empty {field!r}"
            )
        return value
    if isinstance(raw, dict) and raw.get("workspace") is True and set(raw) == {"workspace"}:
        if field not in workspace_package:
            raise SbomError(
                f"{manifest_rel}: package {package_name!r} inherits {field!r} from "
                "[workspace.package], but the workspace manifest does not define it"
            )
        inherited = workspace_package[field]
        if not isinstance(inherited, str) or not inherited.strip():
            raise SbomError(
                f"Cargo.toml: [workspace.package] {field!r} must be a non-empty string "
                f"to be inherited by {package_name!r}"
            )
        return inherited.strip()
    raise SbomError(
        f"{manifest_rel}: unsupported value for package.{field} of {package_name!r}; "
        "expected a string or { workspace = true }"
    )


def _resolve_optional_field(
    package: dict,
    field: str,
    workspace_package: dict,
    manifest_rel: str,
    package_name: str,
) -> str:
    if field not in package:
        return ""
    raw = package[field]
    if isinstance(raw, str):
        return raw
    if isinstance(raw, dict) and raw.get("workspace") is True and set(raw) == {"workspace"}:
        if field not in workspace_package:
            raise SbomError(
                f"{manifest_rel}: package {package_name!r} inherits {field!r} from "
                "[workspace.package], but the workspace manifest does not define it"
            )
        inherited = workspace_package[field]
        if not isinstance(inherited, str):
            raise SbomError(
                f"Cargo.toml: [workspace.package] {field!r} must be a string to be "
                f"inherited by {package_name!r}"
            )
        return inherited
    raise SbomError(
        f"{manifest_rel}: unsupported value for package.{field} of {package_name!r}; "
        "expected a string or { workspace = true }"
    )


def _external_dependency_message(
    manifest_rel: str, package_name: str, dependency: str
) -> str:
    return (
        f"{manifest_rel}: workspace package {package_name!r} declares external or "
        f"non-workspace dependency {dependency!r}; this SBOM profile covers workspace "
        "members only. Extend the generator and the dependency/notice documentation "
        "before updating the SBOM"
    )


def _resolve_member_dependencies(
    *,
    package_name: str,
    manifest_rel: str,
    manifest_dir: Path,
    raw_dependencies: dict,
    workspace_dependencies: dict,
    workspace_root: Path,
    member_dirs: dict[Path, str],
) -> tuple[str, ...]:
    targets: list[str] = []
    for dependency_key, dependency_value in raw_dependencies.items():
        if not isinstance(dependency_key, str) or not dependency_key:
            raise SbomError(
                f"{manifest_rel}: invalid dependency key in [dependencies] of {package_name!r}"
            )
        if isinstance(dependency_value, str):
            raise SbomError(
                _external_dependency_message(manifest_rel, package_name, dependency_key)
            )
        if not isinstance(dependency_value, dict):
            raise SbomError(
                f"{manifest_rel}: unsupported dependency definition for "
                f"{dependency_key!r} in {package_name!r}"
            )
        if dependency_value.get("workspace") is True:
            unexpected = set(dependency_value) - ALLOWED_WORKSPACE_INHERIT_KEYS
            if unexpected & EXTERNAL_DEPENDENCY_KEYS:
                raise SbomError(
                    _external_dependency_message(
                        manifest_rel, package_name, dependency_key
                    )
                )
            if unexpected:
                raise SbomError(
                    f"{manifest_rel}: unsupported key(s) {sorted(unexpected)!r} in "
                    f"inherited dependency {dependency_key!r} of {package_name!r}"
                )
            if dependency_key not in workspace_dependencies:
                raise SbomError(
                    f"{manifest_rel}: dependency {dependency_key!r} of {package_name!r} "
                    "inherits from [workspace.dependencies], but it is not defined in "
                    "the workspace manifest"
                )
            workspace_entry = workspace_dependencies[dependency_key]
            if isinstance(workspace_entry, str):
                raise SbomError(
                    _external_dependency_message(
                        manifest_rel, package_name, dependency_key
                    )
                )
            if not isinstance(workspace_entry, dict):
                raise SbomError(
                    "Cargo.toml: unsupported [workspace.dependencies] entry "
                    f"{dependency_key!r}"
                )
            dependency_spec = workspace_entry
            base_dir = workspace_root
        else:
            dependency_spec = dependency_value
            base_dir = manifest_dir
        if set(dependency_spec) & EXTERNAL_DEPENDENCY_KEYS:
            raise SbomError(
                _external_dependency_message(manifest_rel, package_name, dependency_key)
            )
        if "workspace" in dependency_spec:
            if dependency_spec.get("workspace") is not True:
                raise SbomError(
                    f"{manifest_rel}: unsupported value for 'workspace' in dependency "
                    f"{dependency_key!r} of {package_name!r}"
                )
            raise SbomError(
                f"Cargo.toml: [workspace.dependencies] entry {dependency_key!r} must be "
                "a path dependency, not workspace = true"
            )
        unknown_keys = set(dependency_spec) - ALLOWED_PATH_DEPENDENCY_KEYS
        if unknown_keys:
            raise SbomError(
                f"{manifest_rel}: unsupported key(s) {sorted(unknown_keys)!r} in "
                f"dependency {dependency_key!r} of {package_name!r}"
            )
        path_value = dependency_spec.get("path")
        if not isinstance(path_value, str) or not path_value.strip():
            raise SbomError(
                _external_dependency_message(manifest_rel, package_name, dependency_key)
            )
        dependency_path = Path(path_value)
        if dependency_path.is_absolute():
            raise SbomError(
                f"{manifest_rel}: dependency {dependency_key!r} of {package_name!r} "
                "uses an absolute path; only relative workspace paths are supported"
            )
        dependency_dir = (base_dir / dependency_path).resolve()
        target_name = member_dirs.get(dependency_dir)
        if target_name is None:
            raise SbomError(
                f"{manifest_rel}: dependency {dependency_key!r} of {package_name!r} does "
                "not resolve to a workspace member; this SBOM profile covers workspace "
                "members only"
            )
        package_override = dependency_spec.get("package")
        if package_override is not None:
            if not isinstance(package_override, str) or package_override != target_name:
                raise SbomError(
                    f"{manifest_rel}: dependency {dependency_key!r} of {package_name!r} "
                    f"declares package={package_override!r}, but its path resolves to "
                    f"{target_name!r}"
                )
        elif dependency_key != target_name:
            raise SbomError(
                f"{manifest_rel}: dependency key {dependency_key!r} of {package_name!r} "
                f"does not match workspace package {target_name!r}; use package = ... "
                "for renames"
            )
        targets.append(target_name)
    if len(set(targets)) != len(targets):
        raise SbomError(
            f"{manifest_rel}: package {package_name!r} declares a duplicate workspace dependency"
        )
    return tuple(sorted(targets))


def _strip_comment(line: str) -> str:
    """Remove a TOML comment outside a quoted string and trim whitespace."""
    output: list[str] = []
    in_string = False
    escaped = False
    for char in line:
        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
            output.append(char)
        elif char == "#":
            break
        else:
            output.append(char)
    return "".join(output).strip()


def _parse_quoted(text: str, index: int) -> tuple[str, int]:
    """Parse one double-quoted string in Cargo.lock and return (value, next index)."""
    if index >= len(text) or text[index] != '"':
        raise SbomError(f"expected a quoted string in Cargo.lock: {text!r}")
    start = index
    index += 1
    escaped = False
    while index < len(text):
        char = text[index]
        if escaped:
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == '"':
            token = text[start : index + 1]
            try:
                return json.loads(token), index + 1
            except json.JSONDecodeError as exc:
                raise SbomError(
                    f"unsupported string escape in Cargo.lock: {token!r}"
                ) from exc
        index += 1
    raise SbomError("unterminated string in Cargo.lock")


def _parse_lock_value(value_text: str) -> object:
    """Parse a scalar or string-array value from Cargo.lock."""
    value_text = value_text.strip()
    if not value_text:
        raise SbomError("missing value in Cargo.lock")
    if value_text.startswith('"'):
        parsed, end = _parse_quoted(value_text, 0)
        if value_text[end:].strip():
            raise SbomError(
                f"trailing characters after string in Cargo.lock: {value_text!r}"
            )
        return parsed
    if value_text.startswith("["):
        items: list[str] = []
        index = 1
        length = len(value_text)
        while True:
            while index < length and value_text[index] in " \t\r\n,":
                index += 1
            if index >= length:
                raise SbomError("unterminated array in Cargo.lock")
            if value_text[index] == "]":
                trailing = value_text[index + 1 :].strip()
                if trailing:
                    raise SbomError(
                        f"trailing characters after array in Cargo.lock: {value_text!r}"
                    )
                return items
            if value_text[index] != '"':
                raise SbomError(
                    f"only string arrays are supported in Cargo.lock: {value_text!r}"
                )
            item, index = _parse_quoted(value_text, index)
            items.append(item)
    if re.fullmatch(r"[0-9]+", value_text):
        return int(value_text)
    raise SbomError(f"unsupported value syntax in Cargo.lock: {value_text!r}")


def _value_is_complete(value_text: str) -> bool:
    """Return True when a Cargo.lock value has closed brackets and strings."""
    stripped = value_text.strip()
    if not stripped.startswith("["):
        return True
    depth = 0
    in_string = False
    escaped = False
    for char in stripped:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth < 0:
                raise SbomError("unbalanced ']' in a Cargo.lock array")
    return depth == 0 and not in_string


def _finish_lock_package(raw: dict) -> dict:
    name = raw.get("name")
    version = raw.get("version")
    if not isinstance(name, str) or not name:
        raise SbomError("Cargo.lock package is missing a string 'name'")
    if not isinstance(version, str) or not version:
        raise SbomError(f"Cargo.lock package {name!r} is missing a string 'version'")
    dependencies = raw.get("dependencies", [])
    if not isinstance(dependencies, list) or not all(
        isinstance(item, str) for item in dependencies
    ):
        raise SbomError(f"Cargo.lock dependencies for {name!r} must be an array of strings")
    package: dict = {
        "name": name,
        "version": version,
        "dependencies": list(dependencies),
    }
    if "source" in raw:
        package["source"] = raw["source"]
    if "checksum" in raw:
        package["checksum"] = raw["checksum"]
    return package


def parse_cargo_lock(text: str) -> dict:
    """Parse the Cargo.lock subset needed for the SBOM, failing closed."""
    lines: list[str] = []
    for raw_line in text.splitlines():
        stripped = _strip_comment(raw_line)
        if stripped:
            lines.append(stripped)
    if not lines:
        raise SbomError("Cargo.lock is empty")
    lock_version: int | None = None
    packages: list[dict] = []
    current: dict | None = None
    index = 0
    while index < len(lines):
        line = lines[index]
        if line == "[[package]]":
            if current is not None:
                packages.append(_finish_lock_package(current))
            current = {}
            index += 1
            continue
        if line.startswith("["):
            raise SbomError(f"unsupported table header in Cargo.lock: {line!r}")
        match = re.match(r"^([A-Za-z0-9_-]+)\s*=\s*(.+)$", line)
        if not match:
            raise SbomError(f"unrecognized line in Cargo.lock: {line!r}")
        key, value_text = match.group(1), match.group(2)
        while not _value_is_complete(value_text):
            index += 1
            if index >= len(lines):
                raise SbomError(f"unterminated array for Cargo.lock key {key!r}")
            value_text += " " + lines[index]
        value = _parse_lock_value(value_text)
        if current is None:
            if key != "version":
                raise SbomError(f"unexpected top-level key in Cargo.lock: {key!r}")
            if lock_version is not None:
                raise SbomError("duplicate top-level key in Cargo.lock: 'version'")
            if not isinstance(value, int):
                raise SbomError("Cargo.lock top-level 'version' must be an integer")
            lock_version = value
        else:
            if key in current:
                raise SbomError(f"duplicate key {key!r} in a Cargo.lock package")
            if key == "dependencies":
                if not isinstance(value, list) or not all(
                    isinstance(item, str) for item in value
                ):
                    raise SbomError(
                        "Cargo.lock 'dependencies' must be an array of strings"
                    )
                current[key] = list(value)
            elif key in {"name", "version", "source", "checksum"}:
                if not isinstance(value, str):
                    raise SbomError(
                        f"Cargo.lock package key {key!r} must be a string"
                    )
                current[key] = value
            else:
                raise SbomError(f"unsupported key in Cargo.lock package: {key!r}")
        index += 1
    if current is not None:
        packages.append(_finish_lock_package(current))
    if lock_version is None:
        raise SbomError("Cargo.lock has no top-level 'version'")
    if lock_version not in LOCK_SUPPORTED_VERSIONS:
        raise SbomError(f"unsupported Cargo.lock format version: {lock_version}")
    if not packages:
        raise SbomError("Cargo.lock contains no [[package]] entries")
    return {"version": lock_version, "packages": packages}


def resolve_workspace_graph(
    lock_packages: list[dict],
    workspace_versions: dict[str, str],
) -> dict[str, tuple[str, ...]]:
    """Validate that Cargo.lock only describes workspace members and return edges.

    ``workspace_versions`` maps workspace package names to manifest versions.
    The function fails closed when Cargo.lock contains non-workspace packages,
    mismatched versions, duplicate names or dangling dependencies.
    """
    by_name: dict[str, list[dict]] = {}
    for package in lock_packages:
        by_name.setdefault(package["name"], []).append(package)
    external = sorted(
        name
        for name, entries in by_name.items()
        if name not in workspace_versions
        or any(entry.get("source") is not None for entry in entries)
    )
    if external:
        raise SbomError(
            "Cargo.lock contains packages that are not workspace members: "
            + ", ".join(external)
            + "; this SBOM profile covers workspace members only. Extend the "
            "generator and the dependency/notice documentation before updating the SBOM"
        )
    missing = sorted(name for name in workspace_versions if name not in by_name)
    if missing:
        raise SbomError(
            "Cargo.lock is missing workspace package(s): " + ", ".join(missing)
        )
    edges: dict[str, tuple[str, ...]] = {}
    for name in sorted(workspace_versions):
        entries = by_name[name]
        if len(entries) != 1:
            raise SbomError(
                f"Cargo.lock lists {name!r} more than once with different versions"
            )
        entry = entries[0]
        if entry["version"] != workspace_versions[name]:
            raise SbomError(
                f"Cargo.lock version for {name!r} ({entry['version']}) does not match "
                f"the manifest version ({workspace_versions[name]}); update Cargo.lock"
            )
        targets: list[str] = []
        for raw_dependency in entry["dependencies"]:
            parts = raw_dependency.split()
            if not parts:
                raise SbomError(
                    f"empty dependency entry in Cargo.lock for {name!r}"
                )
            dep_name = parts[0]
            if dep_name == name:
                raise SbomError(f"Cargo.lock lists {name!r} as depending on itself")
            if dep_name not in workspace_versions:
                raise SbomError(
                    f"Cargo.lock lists dependency {raw_dependency!r} of {name!r} "
                    "that is not a workspace member"
                )
            target_entries = by_name.get(dep_name, [])
            if len(target_entries) != 1:
                raise SbomError(
                    f"Cargo.lock dependency {raw_dependency!r} of {name!r} cannot be resolved"
                )
            target_version = target_entries[0]["version"]
            if len(parts) >= 2 and parts[1] != target_version:
                raise SbomError(
                    f"Cargo.lock dependency tuple {raw_dependency!r} of {name!r} does "
                    f"not match {dep_name!r} version {target_version!r}"
                )
            if len(parts) > 3:
                raise SbomError(
                    f"unsupported Cargo.lock dependency tuple: {raw_dependency!r}"
                )
            targets.append(dep_name)
        if len(set(targets)) != len(targets):
            raise SbomError(f"Cargo.lock lists duplicate dependencies for {name!r}")
        edges[name] = tuple(sorted(targets))
    return edges


def load_workspace(root: Path) -> WorkspaceInputs:
    """Read and cross-check workspace manifests and Cargo.lock."""
    root = root.resolve()
    if not root.is_dir():
        raise SbomError(f"workspace root is not a directory: {root}")
    root_manifest = root / "Cargo.toml"
    lock_path = root / "Cargo.lock"
    if not root_manifest.is_file():
        raise SbomError("missing workspace manifest: Cargo.toml")
    if not lock_path.is_file():
        raise SbomError("missing lockfile: Cargo.lock")

    root_bytes, root_text = _read_text_file(root_manifest, root)
    root_data = _parse_manifest(root_text, "Cargo.toml")
    if "package" in root_data:
        raise SbomError(
            "Cargo.toml defines a root [package]; this SBOM profile expects a "
            "virtual workspace with explicit members"
        )
    for unsupported in ("patch", "replace"):
        if root_data.get(unsupported):
            raise SbomError(
                f"unsupported top-level table [{unsupported}] in Cargo.toml for this "
                "SBOM profile; extend the generator before updating the SBOM"
            )
    workspace = root_data.get("workspace")
    if not isinstance(workspace, dict):
        raise SbomError("Cargo.toml has no [workspace] table")
    for unsupported in ("patch", "replace"):
        if workspace.get(unsupported):
            raise SbomError(
                f"unsupported [workspace.{unsupported}] table in Cargo.toml for this "
                "SBOM profile; extend the generator before updating the SBOM"
            )
    if workspace.get("exclude"):
        raise SbomError(
            "[workspace.exclude] is not supported by this SBOM profile; list workspace "
            "members explicitly"
        )
    members = workspace.get("members")
    if not isinstance(members, list) or not members:
        raise SbomError(
            "Cargo.toml: [workspace] members must be a non-empty array of crate directories"
        )
    workspace_package = workspace.get("package", {})
    if not isinstance(workspace_package, dict):
        raise SbomError("Cargo.toml: [workspace.package] must be a table")
    workspace_dependencies = workspace.get("dependencies", {})
    if not isinstance(workspace_dependencies, dict):
        raise SbomError("Cargo.toml: [workspace.dependencies] must be a table")

    raw_members: dict[str, dict] = {}
    member_dirs: dict[Path, str] = {}
    for entry in members:
        if not isinstance(entry, str) or not entry.strip():
            raise SbomError("Cargo.toml: workspace members must be non-empty strings")
        if any(char in entry for char in "*?["):
            raise SbomError(
                f"Cargo.toml: workspace member pattern {entry!r} is not supported; "
                "list each crate directory explicitly"
            )
        member_path = Path(entry)
        if member_path.is_absolute():
            raise SbomError(
                f"Cargo.toml: workspace member path must be relative to the workspace "
                f"root: {entry!r}"
            )
        member_dir = (root / member_path).resolve()
        try:
            member_dir.relative_to(root)
        except ValueError as exc:
            raise SbomError(
                f"Cargo.toml: workspace member path escapes the workspace root: {entry!r}"
            ) from exc
        if member_dir == root:
            raise SbomError(
                "Cargo.toml: the workspace root itself cannot be a member in this profile"
            )
        if member_dir in member_dirs:
            raise SbomError(
                f"Cargo.toml: workspace member directory is listed more than once: {entry!r}"
            )
        manifest = member_dir / "Cargo.toml"
        if not manifest.is_file():
            raise SbomError(
                f"workspace member {entry!r} has no Cargo.toml manifest"
            )
        manifest_rel = manifest.relative_to(root).as_posix()
        manifest_bytes, manifest_text = _read_text_file(manifest, root)
        crate_data = _parse_manifest(manifest_text, manifest_rel)
        for table_key in ("dev-dependencies", "build-dependencies"):
            table_value = crate_data.get(table_key)
            if table_value:
                raise SbomError(
                    f"{manifest_rel}: [{table_key}] is not supported by this SBOM "
                    "profile; extend the generator before updating the SBOM"
                )
        target_tables = crate_data.get("target")
        if target_tables:
            raise SbomError(
                f"{manifest_rel}: [target.*] dependency tables are not supported by "
                "this SBOM profile; extend the generator before updating the SBOM"
            )
        package = crate_data.get("package")
        if not isinstance(package, dict):
            raise SbomError(f"{manifest_rel}: missing [package] table")
        name = package.get("name")
        if not isinstance(name, str) or not CRATE_NAME_RE.fullmatch(name):
            raise SbomError(
                f"{manifest_rel}: [package] name must be a non-empty crate name"
            )
        if name in raw_members:
            raise SbomError(
                f"duplicate workspace package name in manifests: {name!r}"
            )
        version = _resolve_required_field(
            package, "version", workspace_package, manifest_rel, name
        )
        license_expression = _resolve_required_field(
            package, "license", workspace_package, manifest_rel, name
        )
        description = _resolve_optional_field(
            package, "description", workspace_package, manifest_rel, name
        )
        raw_dependencies = crate_data.get("dependencies", {})
        if not isinstance(raw_dependencies, dict):
            raise SbomError(
                f"{manifest_rel}: [dependencies] of {name!r} must be a table"
            )
        raw_members[name] = {
            "name": name,
            "version": version,
            "license": license_expression,
            "description": description,
            "manifest_rel": manifest_rel,
            "manifest_sha256": sha256_bytes(manifest_bytes),
            "manifest_dir": member_dir,
            "raw_dependencies": raw_dependencies,
        }
        member_dirs[member_dir] = name

    if not raw_members:
        raise SbomError("Cargo.toml: workspace has no member packages")

    # Validate every [workspace.dependencies] entry, including entries that no
    # member inherits yet: an unused external dependency would otherwise be
    # silently ignored although the profile claims to cover workspace members only.
    if workspace_dependencies:
        _resolve_member_dependencies(
            package_name="<workspace>",
            manifest_rel="Cargo.toml",
            manifest_dir=root,
            raw_dependencies={
                key: {"workspace": True} for key in workspace_dependencies
            },
            workspace_dependencies=workspace_dependencies,
            workspace_root=root,
            member_dirs=member_dirs,
        )

    declared_edges: dict[str, tuple[str, ...]] = {}
    for name in sorted(raw_members):
        member = raw_members[name]
        declared_edges[name] = _resolve_member_dependencies(
            package_name=name,
            manifest_rel=member["manifest_rel"],
            manifest_dir=member["manifest_dir"],
            raw_dependencies=member["raw_dependencies"],
            workspace_dependencies=workspace_dependencies,
            workspace_root=root,
            member_dirs=member_dirs,
        )

    lock_bytes, lock_text = _read_text_file(lock_path, root)
    lock = parse_cargo_lock(lock_text)
    workspace_versions = {
        name: raw_members[name]["version"] for name in raw_members
    }
    lock_edges = resolve_workspace_graph(lock["packages"], workspace_versions)
    if lock_edges != declared_edges:
        mismatched = sorted(
            name
            for name in set(lock_edges) | set(declared_edges)
            if lock_edges.get(name, ()) != declared_edges.get(name, ())
        )
        detail = "; ".join(
            f"{name}: Cargo.lock {list(lock_edges.get(name, ()))} vs manifests "
            f"{list(declared_edges.get(name, ()))}"
            for name in mismatched
        )
        raise SbomError(
            f"Cargo.lock dependency edges do not match workspace manifests ({detail}); "
            "update Cargo.lock and regenerate the SBOM"
        )

    components = tuple(
        Component(
            name=name,
            version=raw_members[name]["version"],
            license=raw_members[name]["license"],
            description=raw_members[name]["description"],
            manifest_path=raw_members[name]["manifest_rel"],
            manifest_sha256=raw_members[name]["manifest_sha256"],
            dependencies=lock_edges[name],
        )
        for name in sorted(raw_members)
    )
    return WorkspaceInputs(
        lock_sha256=sha256_bytes(lock_bytes),
        root_manifest_sha256=sha256_bytes(root_bytes),
        components=components,
    )


def build_serial_number(inputs: WorkspaceInputs) -> str:
    """Derive a deterministic RFC 4122 UUIDv5 URN from the workspace inputs."""
    lines = [
        f"profile={SBOM_PROFILE}",
        f"generator={GENERATOR_NAME}@{GENERATOR_VERSION}",
        f"cargo-lock:sha256={inputs.lock_sha256}",
        f"cargo-toml:sha256={inputs.root_manifest_sha256}",
    ]
    for component in inputs.components:
        lines.append(
            "component="
            + "|".join(
                [
                    component.name,
                    component.version,
                    component.license,
                    component.manifest_path,
                    component.manifest_sha256,
                ]
            )
        )
    for component in inputs.components:
        for dependency in component.dependencies:
            lines.append(f"edge={component.name}->{dependency}")
    seed = "\n".join(lines)
    return "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "tivirust-sbom:" + seed))


def assemble_bom(inputs: WorkspaceInputs) -> dict:
    """Assemble the CycloneDX 1.5 JSON subset document in deterministic order."""
    if not inputs.components:
        raise SbomError("cannot assemble an SBOM without workspace components")
    licenses = sorted({component.license for component in inputs.components})
    if len(licenses) != 1:
        raise SbomError(
            "workspace packages do not declare a single shared license expression ("
            + ", ".join(licenses)
            + "); extend the SBOM profile before updating the SBOM"
        )
    project_license = licenses[0]
    versions = sorted({component.version for component in inputs.components})

    root_component: dict = {
        "type": ROOT_COMPONENT_TYPE,
        "bom-ref": ROOT_COMPONENT_REF,
        "name": ROOT_COMPONENT_NAME,
    }
    if len(versions) == 1:
        root_component["version"] = versions[0]
    root_component["description"] = ROOT_COMPONENT_DESCRIPTION
    root_component["licenses"] = [{"expression": project_license}]

    components: list[dict] = []
    refs: dict[str, str] = {}
    for component in inputs.components:
        ref = package_purl(component.name, component.version)
        refs[component.name] = ref
        entry: dict = {
            "type": "library",
            "bom-ref": ref,
            "name": component.name,
            "version": component.version,
        }
        if component.description:
            entry["description"] = component.description
        entry["licenses"] = [{"expression": component.license}]
        entry["purl"] = ref
        entry["properties"] = [
            {"name": PROP_CRATE_MANIFEST_PATH, "value": component.manifest_path},
            {"name": PROP_CRATE_MANIFEST_SHA256, "value": component.manifest_sha256},
        ]
        components.append(entry)

    dependencies = [
        {
            "ref": refs[component.name],
            "dependsOn": [refs[name] for name in component.dependencies],
        }
        for component in inputs.components
    ]

    return {
        "bomFormat": BOM_FORMAT,
        "specVersion": SPEC_VERSION,
        "serialNumber": build_serial_number(inputs),
        "version": BOM_VERSION,
        "metadata": {
            "tools": {
                "components": [
                    {
                        "type": "application",
                        "name": GENERATOR_NAME,
                        "version": GENERATOR_VERSION,
                        "description": TOOL_DESCRIPTION,
                    }
                ]
            },
            "component": root_component,
            "properties": [
                {"name": PROP_PROFILE, "value": SBOM_PROFILE},
                {"name": PROP_LOCK_SHA256, "value": inputs.lock_sha256},
                {"name": PROP_ROOT_MANIFEST_SHA256, "value": inputs.root_manifest_sha256},
            ],
        },
        "components": components,
        "dependencies": dependencies,
    }


def build_sbom(root: Path) -> dict:
    """Load the workspace inputs and return the expected SBOM document."""
    return assemble_bom(load_workspace(root))


def serialize_bom(bom: dict) -> bytes:
    """Serialize an SBOM deterministically as UTF-8 JSON with a final LF."""
    text = json.dumps(bom, ensure_ascii=False, indent=2, allow_nan=False)
    return (text + "\n").encode("utf-8")
