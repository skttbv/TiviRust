#!/usr/bin/env python3
"""Comprobaciones ligeras de documentación y gobernanza de TiviRust.

No es un linter de Markdown completo: valida lo que más fácilmente rompen los
agentes al editar docs:

- que existan los documentos obligatorios;
- que los enlaces relativos del repositorio resuelvan;
- que no se hayan colado rutas locales absolutas;
- que el índice de ADR apunte a los ADR existentes.

Uso: python3 scripts/check-docs.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED = [
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
    "LICENSE",
    "DCO",
    ".github/copilot-instructions.md",
    ".github/ISSUE_TEMPLATE/agent_task.yml",
    ".cursor/rules/00-agents.mdc",
    "docs/product-brief.md",
    "docs/architecture.md",
    "docs/roadmap.md",
    "docs/clean-room.md",
    "docs/development.md",
    "docs/visual-spec.md",
    "docs/agents/README.md",
    "docs/agents/workflow.md",
    "docs/agents/roles.md",
    "docs/agents/backlog.md",
    "docs/agents/status.md",
    "docs/agents/task-template.md",
    "docs/agents/handoff-template.md",
    "docs/adr/README.md",
    "docs/adr/template.md",
    "docs/adr/0001-rust-first-android-host.md",
    "docs/adr/0002-ui-shell-spike.md",
    "docs/adr/0003-license.md",
    "docs/adr/0004-visual-parity-and-open-assets.md",
]

AGENTS_KEYWORDS = [
    "clean-room",
    "GPL-3.0-or-later",
    "Definition of Done",
    "Para y pregunta",
    "docs/agents/workflow.md",
]

LOCAL_PATH_PATTERNS = [
    re.compile(r"/Users/[A-Za-z0-9._-]+/"),
    re.compile(r"/home/[A-Za-z0-9._-]+/"),
    re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+\\"),
]

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def tracked_markdown_files() -> list[Path]:
    """Markdown versionados o no ignorados, para incluir cambios sin commit."""
    try:
        result = subprocess.run(
            [
                "git",
                "-C",
                str(ROOT),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
                "--",
                "*.md",
            ],
            check=True,
            capture_output=True,
        )
        names = [n for n in result.stdout.decode("utf-8").split("\0") if n]
        return sorted({ROOT / n for n in names if (ROOT / n).is_file()})
    except (OSError, subprocess.CalledProcessError):
        ignored = {".git", "target", "node_modules", "build", ".gradle", "local", "fixtures-private"}
        files = []
        for path in ROOT.rglob("*.md"):
            if not any(part in ignored for part in path.relative_to(ROOT).parts):
                files.append(path)
        return sorted(files)


def strip_fenced_code(text: str) -> str:
    """Evita revisar enlaces dentro de bloques de código cercados."""
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.lstrip()
        if fence is None and (stripped.startswith("```") or stripped.startswith("~~~")):
            fence = stripped[:3]
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        out.append(line)
    return "\n".join(out)


def check_links(path: Path, errors: list[str]) -> int:
    rel = path.relative_to(ROOT)
    text = strip_fenced_code(path.read_text(encoding="utf-8"))
    count = 0
    for match in LINK_RE.finditer(text):
        target = match.group(1).strip("<>")
        if not target or target.startswith(("#", "http://", "https://", "mailto:", "tel:")):
            continue
        target_path = target.split("#", 1)[0].strip()
        if not target_path:
            continue
        target_path = urllib.parse.unquote(target_path)
        if target_path.startswith("/"):
            errors.append(f"{rel}: enlace con ruta absoluta: {target}")
            continue
        destination = (path.parent / target_path).resolve()
        try:
            destination.relative_to(ROOT)
        except ValueError:
            errors.append(f"{rel}: enlace sale del repositorio: {target}")
            continue
        count += 1
        if not destination.exists():
            errors.append(f"{rel}: enlace roto: {target}")
    return count


def main() -> int:
    errors: list[str] = []
    for name in REQUIRED:
        if not (ROOT / name).is_file():
            errors.append(f"Falta un fichero obligatorio: {name}")

    agents = ROOT / "AGENTS.md"
    if agents.is_file():
        content = agents.read_text(encoding="utf-8")
        for keyword in AGENTS_KEYWORDS:
            if keyword not in content:
                errors.append(f"AGENTS.md no contiene la regla/sección obligatoria: {keyword}")

    adr_index = ROOT / "docs/adr/README.md"
    if adr_index.is_file():
        index_text = adr_index.read_text(encoding="utf-8")
        for adr in sorted((ROOT / "docs/adr").glob("0*.md")):
            if adr.name not in index_text:
                errors.append(f"docs/adr/README.md no enlaza {adr.name}")

    markdown = tracked_markdown_files()
    links = 0
    for path in markdown:
        if "INFORME_" in path.name or "docs/internal" in path.as_posix():
            continue
        links += check_links(path, errors)
        text = path.read_text(encoding="utf-8")
        for pattern in LOCAL_PATH_PATTERNS:
            if pattern.search(text):
                errors.append(f"{path.relative_to(ROOT)}: contiene una ruta local absoluta")

    if errors:
        print("Documentación con errores:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    print(f"OK: {len(markdown)} ficheros Markdown, {links} enlaces relativos y {len(REQUIRED)} ficheros obligatorios.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
