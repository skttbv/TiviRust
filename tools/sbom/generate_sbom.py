#!/usr/bin/env python3
"""Generate or check the reproducible TiviRust workspace SBOM.

Usage (from the repository root):
    python3 tools/sbom/generate_sbom.py
    python3 tools/sbom/generate_sbom.py --check

The output is deterministic: the same workspace inputs and generator version
produce byte-identical JSON. No timestamps, local paths or VCS commit
identifiers are embedded. See docs/compliance/sbom/README.md.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from sbom_lib import (
    DEFAULT_ARTIFACT_RELPATH,
    SbomError,
    build_sbom,
    default_root,
    display_path,
    serialize_bom,
)


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate or check the reproducible TiviRust workspace SBOM "
            "(documented CycloneDX 1.5 JSON subset)."
        )
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=default_root(),
        help="Cargo workspace root (default: repository root inferred from this script)",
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
    output = (
        args.output.resolve()
        if args.output is not None
        else (root / DEFAULT_ARTIFACT_RELPATH)
    )
    shown = display_path(output, root)

    try:
        bom = build_sbom(root)
    except SbomError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    expected = serialize_bom(bom)
    digest = hashlib.sha256(expected).hexdigest()
    components = len(bom["components"])
    edges = sum(len(entry["dependsOn"]) for entry in bom["dependencies"])

    if args.check:
        try:
            actual = output.read_bytes()
        except FileNotFoundError:
            print(
                f"error: SBOM artifact is missing: {shown}; "
                "run python3 tools/sbom/generate_sbom.py",
                file=sys.stderr,
            )
            return 1
        except OSError as exc:
            print(f"error: cannot read SBOM artifact {shown}: {exc}", file=sys.stderr)
            return 1
        if actual != expected:
            found_digest = hashlib.sha256(actual).hexdigest()
            print(
                f"error: SBOM artifact is out of date or not byte-identical: {shown}",
                file=sys.stderr,
            )
            print(
                f"       expected sha256 {digest} ({len(expected)} bytes), "
                f"found {found_digest} ({len(actual)} bytes)",
                file=sys.stderr,
            )
            print(
                "       regenerate with: python3 tools/sbom/generate_sbom.py",
                file=sys.stderr,
            )
            return 1
        print(
            f"OK: SBOM is up to date ({shown}; sha256 {digest}; "
            f"{len(expected)} bytes; {components} components; "
            f"{edges} dependency edge(s))."
        )
        return 0

    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(expected)
    except OSError as exc:
        print(f"error: cannot write SBOM artifact {shown}: {exc}", file=sys.stderr)
        return 1

    print(
        f"Wrote {shown} (sha256 {digest}; {len(expected)} bytes; "
        f"{components} components; {edges} dependency edge(s))."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
