#!/usr/bin/env python3
"""Verifica el trailer `Signed-off-by` (DCO 1.1) en los commits de un rango Git.

Uso (desde la raíz del repositorio):
    python3 scripts/check-dco.py --base <rev> --head <rev>
    python3 scripts/check-dco.py --head HEAD
    python3 scripts/check-dco.py --base 0000000000000000000000000000000000000000 --head <rev>

Revisa los commits alcanzables desde --head y no desde --base (`base..head`).
Si se omite --base o es todo ceros (p. ej. `github.event.before` al crear una
rama), revisa todo el historial alcanzable desde --head. Un rango vacío es
válido. Los merge commits se excluyen por defecto porque no son aportaciones
nuevas; `--include-merges` los exige también.

Cada commit debe incluir al menos un trailer `Signed-off-by: Nombre <correo>`
en el bloque de trailers final (el último párrafo del mensaje, formado solo
por líneas `Token: valor` y continuaciones), con el formato que añade
`git commit -s`. El script no valida identidad legal, autoría ni firma
criptográfica, y nunca modifica el repositorio.

Códigos de salida: 0 = todo correcto (incluido rango vacío); 1 = hay commits
sin firma válida; 2 = error de uso, de Git o revisión no resoluble.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ZERO_RE = re.compile(r"^0+$")
SHA_RE = re.compile(r"^[0-9a-fA-F]{40,64}$")
TRAILER_LINE_RE = re.compile(r"^([A-Za-z][A-Za-z0-9-]*):[ \t]+(.*)$")
CONTINUATION_RE = re.compile(r"^[ \t]+\S")
SIGNOFF_TEXT_HINT_RE = re.compile(r"(?i)\bSigned-off-by[ \t]*:")
# `Nombre Apellido <usuario@dominio>`: nombre no vacío sin <>, correo con una @.
SIGNOFF_VALUE_RE = re.compile(r"^(\S(?:[^<>\n]*\S)?)[ \t]+<([^@\s<>\n]+@[^@\s<>\n]+)>$")

LOG_FORMAT = "%H%x1f%P%x1f%s%x1f%B"


class GitError(RuntimeError):
    """Error de entorno o de Git que debe terminar con código 2."""


@dataclass(frozen=True)
class Commit:
    sha: str
    parents: tuple[str, ...]
    subject: str
    body: str

    @property
    def is_merge(self) -> bool:
        return len(self.parents) > 1


def _shorten(text: str, limit: int = 100) -> str:
    clean = "".join(ch if ch.isprintable() else "?" for ch in " ".join(text.split()))
    if len(clean) <= limit:
        return clean
    return clean[: limit - 3] + "..."


def _is_zero_revision(revision: str) -> bool:
    return bool(revision) and bool(ZERO_RE.fullmatch(revision))


def _git(root: Path, args: list[str]) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", "--no-pager", "-C", str(root), *args],
            check=False,
            capture_output=True,
        )
    except FileNotFoundError as exc:
        raise GitError("no se encuentra el ejecutable `git` en PATH") from exc
    except OSError as exc:
        raise GitError(f"no se pudo ejecutar git: {exc}") from exc


def _first_line(data: bytes) -> str:
    text = data.decode("utf-8", errors="replace").strip()
    return text.splitlines()[0] if text else ""


def _ensure_repository(root: Path) -> None:
    if not root.exists():
        raise GitError(f"la ruta raíz no existe: {root}")
    if not root.is_dir():
        raise GitError(f"la ruta raíz no es un directorio: {root}")
    result = _git(root, ["rev-parse", "--is-inside-work-tree"])
    if result.returncode != 0:
        detail = _first_line(result.stderr)
        suffix = f" ({detail})" if detail else ""
        raise GitError(f"{root} no es un repositorio Git{suffix}")
    if result.stdout.decode("utf-8", errors="replace").strip() != "true":
        raise GitError(f"{root} no es un árbol de trabajo Git")


def _resolve_commit(root: Path, label: str, revision: str) -> str:
    if not revision or revision.startswith("-") or "\x00" in revision:
        raise GitError(f"revisión {label} inválida: {revision!r}")
    result = _git(root, ["rev-parse", "--verify", f"{revision}^{{commit}}"])
    if result.returncode != 0:
        detail = _first_line(result.stderr)
        suffix = f" ({detail})" if detail else ""
        raise GitError(f"no se pudo resolver {label} «{revision}» a un commit{suffix}")
    sha = result.stdout.decode("utf-8", errors="replace").strip().splitlines()
    if not sha or not SHA_RE.fullmatch(sha[0].strip()):
        raise GitError(f"{label} «{revision}» no resuelve a un commit válido")
    return sha[0].strip().lower()


def _list_commits(root: Path, base_sha: str | None, head_sha: str) -> list[Commit]:
    revision = head_sha if base_sha is None else f"{base_sha}..{head_sha}"
    result = _git(
        root,
        [
            "log",
            "--reverse",
            "-z",
            "--encoding=UTF-8",
            f"--format={LOG_FORMAT}",
            revision,
        ],
    )
    if result.returncode != 0:
        detail = _first_line(result.stderr)
        suffix = f": {detail}" if detail else ""
        raise GitError(f"no se pudo leer el historial de commits{suffix}")
    commits: list[Commit] = []
    for record in result.stdout.decode("utf-8", errors="replace").split("\0"):
        if not record.strip():
            continue
        parts = record.split("\x1f", 3)
        if len(parts) != 4:
            raise GitError("salida inesperada de `git log`: no se pudo separar el commit")
        sha, parents, subject, body = parts
        sha = sha.strip()
        if not SHA_RE.fullmatch(sha):
            raise GitError("salida inesperada de `git log`: identificador de commit inválido")
        commits.append(
            Commit(
                sha=sha.lower(),
                parents=tuple(parents.split()),
                subject=" ".join(subject.split()),
                body=body,
            )
        )
    return commits


def _trailer_block(message: str) -> tuple[list[tuple[str, str, str]], bool]:
    """Devuelve (trailers, es_bloque_valido) del último párrafo del mensaje.

    Un bloque de trailers válido es el último párrafo (tras una línea en
    blanco) y está formado solo por líneas `Token: valor` y continuaciones
    indentadas. Una firma mezclada con prosa no cuenta como trailer.
    """
    text = message.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        return [], False
    last_blank = -1
    for index in range(len(lines) - 1, -1, -1):
        if lines[index] == "":
            last_blank = index
            break
    if last_blank < 0:
        # Sin línea en blanco: todo es asunto/cuerpo, no hay bloque de trailers.
        return [], False
    block = lines[last_blank + 1 :]
    if not block:
        return [], False
    trailers: list[tuple[str, str, str]] = []
    for line in block:
        match = TRAILER_LINE_RE.match(line)
        if match:
            trailers.append((match.group(1), match.group(2).strip(), line))
        elif CONTINUATION_RE.match(line) and trailers:
            continue
        else:
            return [], False
    return trailers, True


def check_message(message: str) -> list[str]:
    """Devuelve los motivos por los que el mensaje no cumple el DCO (vacío = OK)."""
    trailers, _is_block = _trailer_block(message)
    reasons: list[str] = []
    valid_signoffs = 0
    found_signoff_token = False
    for token, value, raw in trailers:
        if token.casefold() != "signed-off-by":
            continue
        found_signoff_token = True
        if SIGNOFF_VALUE_RE.match(value):
            valid_signoffs += 1
        else:
            reasons.append(f"trailer Signed-off-by mal formado: {_shorten(raw)}")
    if found_signoff_token:
        # Estricto: un trailer Signed-off-by mal formado invalida el commit
        # aunque exista otro válido; el diagnóstico explica cuál falla.
        return [] if valid_signoffs and not reasons else reasons
    return _signoff_outside_trailer_reasons(message)


def _signoff_outside_trailer_reasons(message: str) -> list[str]:
    """Diagnóstico cuando el bloque de trailers final no contiene la firma."""
    malformed: list[str] = []
    outside: list[str] = []
    for match in re.finditer(r"(?im)^[ \t]*(Signed-off-by[^\n]*)$", message):
        line = match.group(1).rstrip()
        trailer_match = re.match(r"^Signed-off-by:[ \t]+(.*)$", line, re.IGNORECASE)
        if trailer_match and SIGNOFF_VALUE_RE.match(trailer_match.group(1).strip()):
            outside.append(line)
        else:
            malformed.append(line)
    reasons = [f"trailer Signed-off-by mal formado: {_shorten(line)}" for line in malformed]
    if outside:
        reasons.append("Signed-off-by aparece solo en el cuerpo o fuera del bloque de trailers final")
    if reasons:
        return reasons
    if SIGNOFF_TEXT_HINT_RE.search(message):
        return ["Signed-off-by solo en el cuerpo (no es un trailer del bloque final)"]
    return ["sin trailer Signed-off-by"]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="check-dco.py",
        description=(
            "Verifica el trailer `Signed-off-by` (DCO 1.1) en los commits de un "
            "rango Git. No modifica el repositorio."
        ),
        epilog=(
            "Ejemplos:\n"
            "  python3 scripts/check-dco.py --base origin/main --head HEAD\n"
            "  python3 scripts/check-dco.py --head HEAD          # todo el historial alcanzable\n"
            "  python3 scripts/check-dco.py --base 0000000000000000000000000000000000000000 --head HEAD\n"
            "  python3 scripts/check-dco.py --base origin/main --head HEAD --include-merges --verbose\n\n"
            "Códigos de salida: 0 = DCO correcto (también rango vacío); 1 = commits sin firma "
            "válida; 2 = error de uso, de Git o revisión no resoluble.\n\n"
            "Semántica: `--base` es exclusivo y `--head` inclusivo (`base..head`). Si "
            "`--base` se omite o es todo ceros, revisa todo el historial alcanzable desde "
            "`--head`. Los merge commits se excluyen por defecto."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--base",
        metavar="REV",
        default=None,
        help=(
            "revisión base exclusiva (SHA, rama, tag o expresión Git). Omitida o todo "
            "ceros = sin base: todo el historial alcanzable desde --head"
        ),
    )
    parser.add_argument(
        "--head",
        metavar="REV",
        default="HEAD",
        help="revisión cabeza inclusiva (por defecto: HEAD)",
    )
    parser.add_argument(
        "--root",
        metavar="PATH",
        default=None,
        help="repositorio Git a comprobar (por defecto: raíz inferida de este script)",
    )
    parser.add_argument(
        "--include-merges",
        action="store_true",
        help="exigir también Signed-off-by a los merge commits (por defecto se excluyen)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="listar también los commits que pasan la comprobación",
    )
    return parser


def run(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser().resolve() if args.root else ROOT
    raw_base: str | None = args.base
    raw_head: str = args.head
    if raw_base == "":
        print("Error: --base no puede estar vacío; omítelo para revisar todo el historial.", file=sys.stderr)
        return 2
    if not raw_head or _is_zero_revision(raw_head):
        print("Error: --head debe ser un commit válido (no vacío ni todo ceros).", file=sys.stderr)
        return 2
    base_is_zero = raw_base is not None and _is_zero_revision(raw_base)

    try:
        _ensure_repository(root)
        head_sha = _resolve_commit(root, "la cabeza (--head)", raw_head)
        base_sha: str | None = None
        if raw_base is not None and not base_is_zero:
            base_sha = _resolve_commit(root, "la base (--base)", raw_base)
        commits = _list_commits(root, base_sha, head_sha)
    except GitError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if base_sha is None:
        scope = f"todo el historial alcanzable desde {raw_head}"
    else:
        scope = f"{raw_base}..{raw_head}"

    checked = 0
    skipped_merges = 0
    failures: list[tuple[Commit, list[str]]] = []
    for commit in commits:
        if commit.is_merge and not args.include_merges:
            skipped_merges += 1
            continue
        checked += 1
        reasons = check_message(commit.body)
        if reasons:
            failures.append((commit, reasons))
        elif args.verbose:
            print(f"  ok {commit.sha[:12]} {_shorten(commit.subject, 90)}")

    if failures:
        print(
            f"DCO: {len(failures)} de {checked} commit(s) con Signed-off-by inválido o ausente en {scope}:",
            file=sys.stderr,
        )
        for commit, reasons in failures:
            print(f"  - {commit.sha[:12]} {_shorten(commit.subject, 90)}", file=sys.stderr)
            for reason in reasons:
                print(f"    motivo: {reason}", file=sys.stderr)
        print(
            "Firma cada commit con `git commit -s` o reescribe la rama con "
            "`git rebase --signoff <base>` antes de compartirla; consulta DCO y "
            "scripts/README.md. No se ha modificado el repositorio.",
            file=sys.stderr,
        )
        return 1

    unit = "commits verificados (incluidos merge commits)" if args.include_merges else "commits sin merge"
    merge_note = ""
    if not args.include_merges and skipped_merges:
        merge_note = f" ({skipped_merges} merge commit(s) excluido(s))"
    if checked == 0:
        print(f"OK: 0 {unit} en {scope} (rango vacío){merge_note}.")
    else:
        print(f"OK: {checked} {unit} con Signed-off-by válido en {scope}{merge_note}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
