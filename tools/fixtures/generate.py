#!/usr/bin/env python3
"""Common entrypoint for the AG-009 synthetic fixtures (issue #19).

Every dataset lives in its own directory and exposes the same small CLI:
``generate.py [--out DIR]`` generates and self-validates, while
``generate.py --check [--out DIR]`` validates an existing output and proves
determinism by regenerating into a temporary directory.

This wrapper runs those area scripts in a fixed order, verifies the headline
counts (26 stream scenarios, 3,000 channels and 50,000 programmes) and writes
a small aggregate manifest next to the generated outputs. It never touches the
network and only uses the Python standard library.

Usage
-----
    python3 tools/fixtures/generate.py                 # all: generate + verify
    python3 tools/fixtures/generate.py all
    python3 tools/fixtures/generate.py generate [AREA ...]
    python3 tools/fixtures/generate.py verify [AREA ...]
    python3 tools/fixtures/generate.py clean [AREA ...]   # solo salidas reconocidas
    python3 tools/fixtures/generate.py list

AREAS: streams, guide, sources (default: all of them).

Options:
    --out-root DIR   Base output directory (default: tools/fixtures/out).
                     Relative paths are resolved from the current directory.
    -h, --help       Show this help.

Generated outputs are ignored by Git (see tools/fixtures/.gitignore).
``clean`` only removes area directories whose ``manifest.json`` matches the
area (and an aggregate manifest with ``area == "all"``); anything else is left
untouched and reported.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

FIXTURES_DIR = Path(__file__).resolve().parent
REPO_ROOT = FIXTURES_DIR.parents[1]
DEFAULT_OUT_ROOT = FIXTURES_DIR / "out"
AREAS = ("streams", "guide", "sources")
AREA_SCRIPTS = {area: FIXTURES_DIR / area / "generate.py" for area in AREAS}
HEADLINE_COUNTS = {
    "streams": {"scenarios": 26},
    "guide": {"channels": 3000, "programmes": 50000},
}
COUNT_ALIASES = {
    "scenarios": ("scenarios", "total_scenarios"),
    "channels": ("channels", "total_channels"),
    "programmes": ("programmes", "programs", "total_programmes", "total_programs"),
}
SUMMARY_KEYS = {
    "streams": ("scenarios", "playable", "error", "recovery"),
    "guide": ("channels", "programmes", "channels_without_epg", "gaps", "long_titles"),
    "sources": (
        "fixtures_m3u_valid",
        "fixtures_m3u_invalid",
        "fixtures_m3u_channels",
        "fixtures_xtream_files",
        "fixtures_xtream_endpoints",
    ),
}


def display_path(path: Path) -> str:
    """Return a repo-relative path when possible, otherwise the path itself."""
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def count_value(counts: dict, key: str):
    for alias in COUNT_ALIASES.get(key, (key,)):
        if alias in counts:
            return counts[alias]
    return None


def load_manifest(area: str, out_root: Path) -> tuple[Path, dict]:
    path = out_root / area / "manifest.json"
    if not path.is_file():
        raise RuntimeError(
            f"missing {display_path(path)}; run generate first "
            f"(python3 tools/fixtures/generate.py generate {area})"
        )
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"cannot read {display_path(path)}: {error}") from error
    if not isinstance(manifest, dict) or not isinstance(manifest.get("counts"), dict):
        raise RuntimeError(f"{display_path(path)} has no counts object")
    return path, manifest


def validate_headline_counts(area: str, manifest: dict) -> None:
    counts = manifest["counts"]
    for key, expected in HEADLINE_COUNTS.get(area, {}).items():
        actual = count_value(counts, key)
        if actual != expected:
            raise RuntimeError(
                f"{area}: expected counts.{key} == {expected}, found {actual!r} "
                f"in manifest counts {sorted(counts)}"
            )


def build_aggregate(out_root: Path) -> dict:
    """Build the deterministic aggregate manifest from the area manifests."""
    areas: dict[str, dict] = {}
    for area in AREAS:
        path, manifest = load_manifest(area, out_root)
        validate_headline_counts(area, manifest)
        areas[area] = {
            "manifest": f"{area}/manifest.json",
            "manifest_sha256": sha256_file(path),
            "seed": manifest.get("seed"),
            "counts": manifest["counts"],
        }
    return {
        "schema": 1,
        "area": "all",
        "generator": "tools/fixtures/generate.py",
        "areas": areas,
        "headline_counts": {
            "stream_scenarios": count_value(areas["streams"]["counts"], "scenarios"),
            "guide_channels": count_value(areas["guide"]["counts"], "channels"),
            "guide_programmes": count_value(areas["guide"]["counts"], "programmes"),
        },
        "note": (
            "Generated outputs are ignored by Git; regenerate with "
            "python3 tools/fixtures/generate.py all."
        ),
    }


def write_aggregate(out_root: Path) -> dict:
    aggregate = build_aggregate(out_root)
    target = out_root / "manifest.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(aggregate, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return aggregate


def run_area(area: str, action: str, out_root: Path) -> bool:
    script = AREA_SCRIPTS[area]
    if not script.is_file():
        print(
            f"error: missing area entrypoint {display_path(script)}",
            file=sys.stderr,
        )
        return False
    out_dir = out_root / area
    command = [sys.executable, str(script), "--out", str(out_dir)]
    if action == "verify":
        command.append("--check")
    print(f"\n==> {area}: {action} -> {display_path(out_dir)}", flush=True)
    result = subprocess.run(command, cwd=REPO_ROOT, check=False)
    if result.returncode != 0:
        print(
            f"error: {area} {action} failed with exit code {result.returncode}",
            file=sys.stderr,
        )
        return False
    return True


def print_summary(out_root: Path, areas: list[str]) -> None:
    print("\n== Summary ==")
    for area in areas:
        try:
            path, manifest = load_manifest(area, out_root)
        except RuntimeError as error:
            print(f"{area}: {error}", file=sys.stderr)
            continue
        counts = manifest["counts"]
        keys = SUMMARY_KEYS.get(area, tuple(sorted(counts)))
        parts = [f"{key}={counts[key]}" for key in keys if key in counts]
        print(f"{area}: {' '.join(parts)} | manifest_sha256={sha256_file(path)}")


def default_areas(selected: list[str]) -> list[str]:
    if not selected:
        return list(AREAS)
    unknown = [area for area in selected if area not in AREAS]
    if unknown:
        raise SystemExit(
            f"error: unknown area(s): {', '.join(unknown)}; choose from {', '.join(AREAS)}"
        )
    # Preserve the canonical order and drop duplicates.
    return [area for area in AREAS if area in set(selected)]


def _read_json_object(path: Path) -> dict | None:
    if not path.is_file() or path.is_symlink():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _is_area_output(target: Path, area: str) -> bool:
    """Only remove directories that carry the matching generated manifest.

    ``streams`` and ``guide`` manifests carry ``area``; the ``sources`` schema-1
    manifest predates that field and is identified by its generator plus its
    ``artifacts`` list (it still must carry a ``counts`` object).
    """
    if not target.is_dir() or target.is_symlink():
        return False
    manifest = _read_json_object(target / "manifest.json")
    if not manifest or not isinstance(manifest.get("counts"), dict):
        return False
    if manifest.get("area") == area:
        return True
    return bool(
        area == "sources"
        and manifest.get("generator") == "tools/fixtures/sources/generate.py"
        and isinstance(manifest.get("artifacts"), list)
    )


def _is_aggregate_output(path: Path) -> bool:
    manifest = _read_json_object(path)
    return bool(
        manifest
        and manifest.get("area") == "all"
        and isinstance(manifest.get("areas"), dict)
    )


def clean(out_root: Path, areas: list[str]) -> int:
    resolved = out_root.resolve()
    protected = {Path("/"), REPO_ROOT.resolve(), FIXTURES_DIR.resolve()}
    if resolved in protected or resolved in REPO_ROOT.resolve().parents:
        print(f"error: refusing to clean protected path {resolved}", file=sys.stderr)
        return 2
    skipped: list[str] = []
    for area in areas:
        target = resolved / area
        if not target.exists():
            continue
        if not _is_area_output(target, area):
            print(
                f"skipping {display_path(target)}: not a recognized {area} fixture "
                "output (no matching manifest.json)",
                file=sys.stderr,
            )
            skipped.append(display_path(target))
            continue
        print(f"removing {display_path(target)}")
        shutil.rmtree(target)
    aggregate = resolved / "manifest.json"
    if aggregate.exists():
        if _is_aggregate_output(aggregate):
            print(f"removing {display_path(aggregate)}")
            aggregate.unlink()
        else:
            print(
                f"skipping {display_path(aggregate)}: not a recognized aggregate "
                "manifest",
                file=sys.stderr,
            )
            skipped.append(display_path(aggregate))
    if skipped:
        print(
            "error: clean only removes directories with a matching generated "
            "manifest; remove the skipped paths manually if they are yours",
            file=sys.stderr,
        )
        return 1
    return 0


def usage() -> str:
    return __doc__ or ""


def parse_argv(argv: list[str]) -> tuple[str, list[str], Path]:
    out_root = DEFAULT_OUT_ROOT
    positional: list[str] = []
    index = 0
    while index < len(argv):
        argument = argv[index]
        if argument in ("-h", "--help"):
            print(usage())
            raise SystemExit(0)
        if argument == "--out-root":
            if index + 1 >= len(argv):
                raise SystemExit("error: --out-root needs a value")
            out_root = Path(argv[index + 1]).expanduser()
            index += 2
            continue
        if argument.startswith("--out-root="):
            out_root = Path(argument.split("=", 1)[1]).expanduser()
            index += 1
            continue
        if argument.startswith("-"):
            raise SystemExit(f"error: unknown option {argument}")
        positional.append(argument)
        index += 1
    command = positional[0] if positional else "all"
    areas = positional[1:]
    if command not in ("all", "generate", "verify", "clean", "list"):
        raise SystemExit(
            f"error: unknown command {command!r}; use all, generate, verify, clean or list"
        )
    if not out_root.is_absolute():
        out_root = (Path.cwd() / out_root).resolve()
    else:
        out_root = out_root.resolve()
    return command, areas, out_root


def main(argv: list[str]) -> int:
    command, raw_areas, out_root = parse_argv(argv)
    selected = default_areas(raw_areas)

    if command == "list":
        for area in AREAS:
            script = display_path(AREA_SCRIPTS[area])
            counts = HEADLINE_COUNTS.get(area)
            suffix = f" (headline counts: {counts})" if counts else ""
            print(f"{area}: {script}{suffix}")
        return 0

    if command == "clean":
        return clean(out_root, selected)

    if command in ("all", "generate"):
        for area in selected:
            if not run_area(area, "generate", out_root):
                return 1
        try:
            for area in selected:
                _, manifest = load_manifest(area, out_root)
                validate_headline_counts(area, manifest)
            if all((out_root / area / "manifest.json").is_file() for area in AREAS):
                write_aggregate(out_root)
        except RuntimeError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        if command == "generate":
            print_summary(out_root, selected)
            return 0

    if command in ("all", "verify"):
        for area in selected:
            if not run_area(area, "verify", out_root):
                return 1
        try:
            for area in selected:
                _, manifest = load_manifest(area, out_root)
                validate_headline_counts(area, manifest)
            if all((out_root / area / "manifest.json").is_file() for area in AREAS):
                aggregate_path = out_root / "manifest.json"
                expected = build_aggregate(out_root)
                expected_bytes = (
                    json.dumps(expected, ensure_ascii=False, indent=2, sort_keys=True)
                    + "\n"
                ).encode("utf-8")
                if not aggregate_path.is_file():
                    print(
                        f"error: missing {display_path(aggregate_path)}; run "
                        "python3 tools/fixtures/generate.py generate",
                        file=sys.stderr,
                    )
                    return 1
                if aggregate_path.read_bytes() != expected_bytes:
                    print(
                        f"error: {display_path(aggregate_path)} is stale; regenerate all areas",
                        file=sys.stderr,
                    )
                    return 1
        except RuntimeError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        print_summary(out_root, selected)
        return 0

    raise SystemExit(f"error: unsupported command {command!r}")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
