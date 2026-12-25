#!/usr/bin/env python3
"""Generate or check the reproducible TiviRust APK/spike SBOM.

Usage (from the repository root):
    python3 tools/sbom/generate_apk_sbom.py
    python3 tools/sbom/generate_apk_sbom.py --check

Profile: ``tivirust-apk-cdx-1.5-subset-v1``, a documented CycloneDX 1.5 JSON
subset specific to the packaging-spike APKs. Separate from the root workspace
SBOM (``tivirust-sbom.cdx.json`` / ``generate_sbom.py``), which is untouched.

Inputs (versioned, deterministic):
    docs/compliance/sbom/apk-artifacts.json
    docs/compliance/sbom/apk-spike-inventory.json

Output:
    docs/compliance/sbom/tivirust-apk-spike-sbom.cdx.json

No network, no Cargo/Gradle invocation; only Python's standard library.
See docs/compliance/sbom/APK-SBOM.md and docs/spikes/packaging.md.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from apk_sbom_lib import (
    DEFAULT_ARTIFACT_RELPATH,
    ApkSbomError,
    build_bom,
    default_root,
    display_path,
    serialize_bom,
)


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate or check the reproducible TiviRust APK/spike SBOM "
            "(documented CycloneDX 1.5 JSON subset, profile "
            "tivirust-apk-cdx-1.5-subset-v1)."
        )
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=default_root(),
        help="Repository root (default: inferred from this script)",
    )
    parser.add_argument(
        "--artifacts",
        type=Path,
        default=None,
        help="Override for <root>/docs/compliance/sbom/apk-artifacts.json",
    )
    parser.add_argument(
        "--inventory",
        type=Path,
        default=None,
        help="Override for <root>/docs/compliance/sbom/apk-spike-inventory.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help=f"Artifact path (default: <root>/{DEFAULT_ARTIFACT_RELPATH})",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=(
            "Do not write: fail with a non-zero exit code unless the artifact is "
            "byte-identical to freshly generated output"
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    root = args.root.resolve()
    output = args.output.resolve() if args.output is not None else (root / DEFAULT_ARTIFACT_RELPATH)
    shown = display_path(output, root)

    try:
        bom = build_bom(
            root,
            artifacts_path=args.artifacts.resolve() if args.artifacts is not None else None,
            inventory_path=args.inventory.resolve() if args.inventory is not None else None,
        )
    except ApkSbomError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    expected = serialize_bom(bom)
    digest = hashlib.sha256(expected).hexdigest()
    components = len(bom["components"])
    tools = len(bom["metadata"]["tools"]["components"])
    edges = sum(len(entry["dependsOn"]) for entry in bom["dependencies"])

    if args.check:
        try:
            actual = output.read_bytes()
        except FileNotFoundError:
            print(
                f"error: APK SBOM artifact is missing: {shown}; "
                "run python3 tools/sbom/generate_apk_sbom.py",
                file=sys.stderr,
            )
            return 1
        except OSError as exc:
            print(f"error: cannot read APK SBOM artifact {shown}: {exc}", file=sys.stderr)
            return 1
        if actual != expected:
            found_digest = hashlib.sha256(actual).hexdigest()
            print(
                f"error: APK SBOM artifact is out of date or not byte-identical: {shown}",
                file=sys.stderr,
            )
            print(
                f"       expected sha256 {digest} ({len(expected)} bytes), "
                f"found {found_digest} ({len(actual)} bytes)",
                file=sys.stderr,
            )
            print(
                "       regenerate with: python3 tools/sbom/generate_apk_sbom.py",
                file=sys.stderr,
            )
            return 1
        print(
            f"OK: APK SBOM is up to date ({shown}; sha256 {digest}; "
            f"{len(expected)} bytes; {components} components; {tools} build-only tools; "
            f"{edges} dependency edge(s))."
        )
        return 0

    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(expected)
    except OSError as exc:
        print(f"error: cannot write APK SBOM artifact {shown}: {exc}", file=sys.stderr)
        return 1

    print(
        f"Wrote {shown} (sha256 {digest}; {len(expected)} bytes; "
        f"{components} components; {tools} build-only tools; "
        f"{edges} dependency edge(s))."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
