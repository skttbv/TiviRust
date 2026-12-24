#!/usr/bin/env python3
"""Comprobaciones ligeras de documentación y gobernanza de TiviRust.

No es un linter de Markdown completo: valida lo que más fácilmente rompen los
agentes al editar docs:

- que existan los documentos obligatorios;
- que la guía de referencia TiviMate conserve las reglas clave;
- que las plantillas sigan pidiendo referencia TiviMate y no vuelvan frases obsoletas;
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
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".cursor/rules/00-agents.mdc",
    "docs/product-brief.md",
    "docs/architecture.md",
    "docs/roadmap.md",
    "docs/clean-room.md",
    "docs/development.md",
    "docs/tivimate-reference.md",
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
    "docs/adr/0005-tivimate-as-primary-reference.md",
]

AGENTS_KEYWORDS = [
    "clean-room",
    "referencia principal",
    "apk",
    "gpl-3.0-or-later",
    "definition of done",
    "para y pregunta",
    "docs/agents/workflow.md",
    "docs/tivimate-reference.md",
]

REFERENCE_KEYWORDS = [
    "referencia principal",
    "apk",
    "decompil",
    "paridad",
]

REFERENCE_POLICY_FILES = [
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/ISSUE_TEMPLATE/agent_task.yml",
    "docs/agents/task-template.md",
    "docs/agents/handoff-template.md",
]

OBSOLETE_REFERENCE_PATTERNS = [
    (re.compile(r"contexto\s+limpio", re.IGNORECASE), "Contexto limpio"),
    (re.compile(r"no\s+la\s+extraiga\s+del\s+apk", re.IGNORECASE), "no la extraiga del APK"),
    (
        re.compile(r"no\s+enlaces\s+a\s+material\s+de\s+tivimate", re.IGNORECASE),
        "no enlaces a material de TiviMate",
    ),
    (
        re.compile(r"no\s+requiere\s+material\s+propietario", re.IGNORECASE),
        "no requiere material propietario",
    ),
    (re.compile(r"sin\s+examinar\s+c[oó]digo", re.IGNORECASE), "sin examinar código"),
    (
        re.compile(r"^\s*(?:\d+\.\s*)?\*\*clean-room\s+absoluto\.?\*\*", re.IGNORECASE | re.MULTILINE),
        "clean-room absoluto",
    ),
    (re.compile(r"prohibido\s+acceder\s+al\s+repo", re.IGNORECASE), "prohibido acceder al repo"),
    (
        re.compile(
            r"no\s+leas\s+(?:`?tivimatemod`?|\bapks?\b|(?:los\s+)?decompilados?\b)",
            re.IGNORECASE,
        ),
        "no leas TivimateMod/APKs/decompilados",
    ),
    (
        re.compile(r"no\s+leas\s+ni\s+copies[^\n]*tivimate", re.IGNORECASE),
        "no leas ni copies material de TiviMate",
    ),
    (
        re.compile(r"no\s+leas,\s*copies\s+ni\s+traduzcas", re.IGNORECASE),
        "no leas, copies ni traduzcas",
    ),
    (
        re.compile(
            r"no\s+es\s+un\s+port,\s*una\s+traducci[oó]n\s+ni\s+una\s+obra\s+derivada",
            re.IGNORECASE,
        ),
        "no es un port, una traducción ni una obra derivada",
    ),
    (
        re.compile(
            r"nada\s+de\s+leer\s+informes\s+internos\s+ni\s+material\s+de\s+reversing",
            re.IGNORECASE,
        ),
        "nada de leer informes internos ni material de reversing",
    ),
    (
        re.compile(r"no\s+le\s+pases\s+dumps\s+de\s+tivimate,\s*smali", re.IGNORECASE),
        "no le pases dumps de TiviMate, smali",
    ),
    (
        re.compile(
            r"no\s+incluye\s+c[oó]digo,\s*recursos,\s*textos\s+ni\s+capturas\s+de\s+otro\s+cliente",
            re.IGNORECASE,
        ),
        "no incluye código, recursos, textos ni capturas de otro cliente",
    ),
]

HISTORICAL_FILES = {"CHANGELOG.md", "docs/agents/status.md"}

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


def tracked_support_files() -> list[Path]:
    """Plantillas, workflows y reglas de herramientas, versionados o nuevos."""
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
                ".github",
                ".cursor",
            ],
            check=True,
            capture_output=True,
        )
        names = [n for n in result.stdout.decode("utf-8").split("\0") if n]
        files = {ROOT / n for n in names}
    except (OSError, subprocess.CalledProcessError):
        files = {path for root in (ROOT / ".github", ROOT / ".cursor") for path in root.rglob("*")}
    return sorted(
        path
        for path in files
        if path.is_file() and path.suffix in {".yml", ".yaml", ".mdc"}
    )


def contains_casefold(text: str, needle: str) -> bool:
    return needle.casefold() in text.casefold()


def is_historical(path: Path) -> bool:
    rel = path.relative_to(ROOT).as_posix()
    return rel in HISTORICAL_FILES or rel.startswith("docs/adr/")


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
        if "INFORME_" in target_path or "docs/internal" in target_path:
            errors.append(f"{rel}: enlaza material interno: {target}")
            continue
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
            if not contains_casefold(content, keyword):
                errors.append(f"AGENTS.md no contiene la regla/sección obligatoria: {keyword}")

    reference = ROOT / "docs/tivimate-reference.md"
    if reference.is_file():
        content = reference.read_text(encoding="utf-8")
        for keyword in REFERENCE_KEYWORDS:
            if not contains_casefold(content, keyword):
                errors.append(f"docs/tivimate-reference.md no contiene la regla/sección obligatoria: {keyword}")

    for name in REFERENCE_POLICY_FILES:
        path = ROOT / name
        if path.is_file():
            content = path.read_text(encoding="utf-8")
            if not all(contains_casefold(content, keyword) for keyword in ("tivimate", "paridad")):
                errors.append(f"{name}: falta la referencia/paridad de TiviMate")

    adr_index = ROOT / "docs/adr/README.md"
    if adr_index.is_file():
        index_text = adr_index.read_text(encoding="utf-8")
        for adr in sorted((ROOT / "docs/adr").glob("0*.md")):
            if adr.name not in index_text:
                errors.append(f"docs/adr/README.md no enlaza {adr.name}")

    markdown = tracked_markdown_files()
    support = tracked_support_files()
    links = 0
    for path in markdown:
        if "INFORME_" in path.name or "docs/internal" in path.as_posix():
            continue
        links += check_links(path, errors)
        text = path.read_text(encoding="utf-8")
        for pattern in LOCAL_PATH_PATTERNS:
            if pattern.search(text):
                errors.append(f"{path.relative_to(ROOT)}: contiene una ruta local absoluta")

    for path in support:
        text = path.read_text(encoding="utf-8")
        for pattern in LOCAL_PATH_PATTERNS:
            if pattern.search(text):
                errors.append(f"{path.relative_to(ROOT)}: contiene una ruta local absoluta")

    for path in [*markdown, *support]:
        if "INFORME_" in path.name or "docs/internal" in path.as_posix():
            continue
        if is_historical(path):
            continue
        text = path.read_text(encoding="utf-8")
        for pattern, label in OBSOLETE_REFERENCE_PATTERNS:
            if pattern.search(text):
                errors.append(
                    f"{path.relative_to(ROOT)}: conserva una frase obsoleta sobre la referencia: «{label}»"
                )

    if errors:
        print("Documentación con errores:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    print(
        f"OK: {len(markdown)} ficheros Markdown, {links} enlaces relativos, "
        f"{len(support)} ficheros de automatización y {len(REQUIRED)} ficheros obligatorios."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
