#!/usr/bin/env python3
"""Escaneo básico y determinista de secretos sobre el árbol de trabajo.

Uso (desde la raíz del repositorio):
    python3 scripts/check-secrets.py
    python3 scripts/check-secrets.py --root <ruta>

Revisa ficheros versionados y no ignorados (equivale a
`git ls-files --cached --others --exclude-standard`); si la raíz no es un
repositorio Git, recorre el árbol excluyendo directorios habituales. Excluye
`.git`, `target`, `local`, `node_modules`, `build`, `.gradle`,
`fixtures-private`, `dist`, `out`, `venv`, `.venv` y `__pycache__`, además de
binarios (NUL en los primeros 8 KiB) y ficheros de más de 2 MiB.

Detecta:
- cabeceras de claves privadas (PEM/OpenSSH/PGP y PuTTY);
- tokens con prefijo conocido: GitHub, GitLab, AWS access key ID, Slack,
  Stripe live, Google API key, npm, PyPI, OpenAI/Anthropic, Telegram y JWT;
- credenciales embebidas en URL (`esquema://usuario:clave@host`), cabeceras
  Bearer/Basic y `aws_secret_access_key`;
- asignaciones literales sospechosas (`password = "..."`, `api_key: ...`, etc.);
- ficheros con nombre sensible (`.env`, `id_rsa`, `*.pem`, `*.key`, `*.p12`,
  `*.jks`, `.npmrc`, `.netrc`, `credentials.*`, `secrets.*`, ...).

Allowlist: una línea que contenga `secret-scan: allow -- <motivo>` (o la línea
inmediatamente anterior si es un comentario que empieza por `#`, `//`, `<!--`
o `--`) se omite del análisis de contenido. Los valores que parecen
placeholders (`example`, `synthetic`, `changeme`, `xxxx`, `<...>`, ...) se
ignoran para no marcar ejemplos documentales; los hallazgos nunca imprimen el
valor completo.

Límites: es un escáner de patrones, no sustituye revisión humana ni un
servicio de secret scanning; no revisa el historial de Git, binarios ni
ficheros grandes, y puede tener falsos positivos y negativos.

Códigos de salida: 0 = limpio; 1 = hallazgos; 2 = error de uso o de lectura.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXCLUDED_DIRS = frozenset(
    {
        ".git",
        "target",
        "local",
        "node_modules",
        "build",
        ".gradle",
        "fixtures-private",
        "dist",
        "out",
        "venv",
        ".venv",
        "__pycache__",
    }
)
MAX_FILE_BYTES = 2 * 1024 * 1024
BINARY_SNIFF_BYTES = 8192
ALLOW_MARKER_RE = re.compile(r"secret-scan:\s*allow\s+--\s+\S")
ALLOW_COMMENT_PREFIXES = ("#", "//", "<!--", "--")

# Valores que parecen placeholders documentales: se ignoran para no convertir
# ejemplos sintéticos en ruido. Un secreto real que contenga estas subcadenas
# podría escaparse; por eso el escáner no sustituye revisión humana.
TOKEN_PLACEHOLDER_HINTS = (
    "example",
    "ejemplo",
    "synthetic",
    "sintetic",
    "sintético",
    "fake",
    "dummy",
    "placeholder",
    "changeme",
    "change-me",
    "change_me",
    "redacted",
    "redactado",
    "sample",
    "muestra",
    "notreal",
    "not-real",
    "invalid",
    "demo",
    "test",
    "prueba",
    "xxxx",
    "****",
    "....",
    "…",
    "<",
    ">",
    "${",
    "{{",
    "}}",
)
# Para asignaciones genéricas no se usan nombres de campo (password, token…)
# ni palabras habituales en secretos reales (test, demo) como pistas de
# placeholder: `SuperSecret123!` o `MyTestPass99` deben detectarse. Los
# ejemplos documentales siguen cubiertos por example/synthetic/changeme/…
ASSIGNMENT_PLACEHOLDER_HINTS = tuple(
    hint for hint in TOKEN_PLACEHOLDER_HINTS if hint not in {"demo", "test", "prueba"}
) + (
    "demo_",
    "your",
    "tu_",
    "tus_",
    "my_",
    "mi_",
    "insert",
    "replace",
    "todo",
    "fixme",
    "os.environ",
    "process.env",
    "getenv",
    "secrets.",
    "vars.",
    "env.",
)
PLACEHOLDER_EXACT = frozenset(
    {
        "password",
        "passwd",
        "secret",
        "token",
        "apikey",
        "api_key",
        "none",
        "null",
        "true",
        "false",
        "unset",
        "empty",
        "required",
        "optional",
        "default",
        "string",
        "str",
        "change",
        "placeholder",
        "redacted",
    }
)

# Reglas de alta confianza: (regla, expresión regular, descripción).
TOKEN_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "private-key",
        re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----"),
        "cabecera de clave privada",
    ),
    ("private-key", re.compile(r"PuTTY-User-Key-File-\d+:"), "cabecera de clave privada PuTTY"),
    (
        "github-token",
        re.compile(r"\b(?:(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
        "token de GitHub",
    ),
    ("gitlab-token", re.compile(r"\bgl(?:pat|rt|dt|ptt)-[A-Za-z0-9_-]{20,}\b"), "token de GitLab"),
    (
        "aws-access-key-id",
        re.compile(
            r"\b(?:AKIA|ASIA|ABIA|ACCA|AGPA|AIDA|AIPA|ANPA|ANVA|APKA|AROA|ASCA)[A-Z0-9]{16}\b"
        ),
        "access key ID de AWS",
    ),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "token de Slack"),
    ("slack-token", re.compile(r"\bxapp-[A-Za-z0-9-]{20,}\b"), "token de app de Slack"),
    (
        "slack-webhook",
        re.compile(r"https://hooks\.slack\.com/services/[A-Za-z0-9/]{20,}"),
        "webhook de Slack",
    ),
    ("stripe-live-key", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}\b"), "clave live de Stripe"),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "API key de Google"),
    ("npm-token", re.compile(r"\bnpm_[A-Za-z0-9]{30,}\b"), "token de npm"),
    ("pypi-token", re.compile(r"\bpypi-[A-Za-z0-9_-]{40,}\b"), "token de PyPI"),
    (
        "openai-key",
        re.compile(r"\bsk-(?:ant-|proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b"),
        "clave de API estilo OpenAI/Anthropic",
    ),
    (
        "telegram-bot-token",
        re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),
        "token de bot de Telegram",
    ),
    (
        "jwt",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
        "JWT",
    ),
)

# Reglas contextuales: (regla, regex, descripción, grupo con el secreto).
CONTEXT_RULES: tuple[tuple[str, re.Pattern[str], str, int], ...] = (
    (
        "aws-secret-access-key",
        re.compile(
            r"(?i)\b(?:aws[_-]?)?secret[_-]?access[_-]?key\b[\"']?[ \t]*[:=][ \t]*[\"']?"
            r"([A-Za-z0-9/+=]{40})(?![A-Za-z0-9/+=])"
        ),
        "clave secreta de AWS en asignación",
        1,
    ),
    (
        "bearer-token",
        re.compile(r"(?i)\bBearer[ \t]+([A-Za-z0-9._~+/=-]{20,})"),
        "token Bearer literal",
        1,
    ),
    (
        "basic-auth",
        re.compile(r"(?i)\bAuthorization\b[\"']?[ \t]*[:=][ \t]*[\"']?Basic[ \t]+([A-Za-z0-9+/=]{16,})"),
        "credencial Basic embebida",
        1,
    ),
    (
        "url-credentials",
        re.compile(
            r"\b(?:https?|ftp|s3|rtsp|rtmp|wss?)://([^/\s:@\"'<>]+):([^/\s@\"'<>]+)@([^/\s@\"'<>]+)"
        ),
        "credenciales embebidas en URL",
        0,
    ),
)

# Pistas de placeholder solo para credenciales embebidas en URL. No incluyen
# subcadenas como `user`, `pass`, `secret`, `token`, `test` o `demo`: una
# credencial real como `admin:SecretPass@…` no debe ocultarse.
URL_CREDENTIAL_PLACEHOLDER_HINTS = (
    "example",
    "ejemplo",
    "synthetic",
    "sintetic",
    "sintético",
    "fake",
    "dummy",
    "placeholder",
    "changeme",
    "change-me",
    "change_me",
    "redacted",
    "redactado",
    "sample",
    "muestra",
    "notreal",
    "not-real",
    "xxxx",
    "****",
    "....",
    "…",
    "<",
    ">",
    "${",
    "{{",
    "}}",
)
URL_CREDENTIAL_EXACT_PLACEHOLDERS = frozenset(
    {
        "x",
        "xx",
        "xxx",
        "user",
        "username",
        "usuario",
        "login",
        "pass",
        "password",
        "passwd",
        "clave",
        "secret",
        "token",
    }
)
URL_RESERVED_HOST_SUFFIXES = (".invalid", ".test", ".example", ".localhost")
URL_RESERVED_HOSTS = frozenset({"example.com", "example.org", "example.net", "localhost", "127.0.0.1", "::1"})

SECRET_KEY_NAMES = (
    r"password",
    r"passwd",
    r"pwd",
    r"passphrase",
    r"secret",
    r"secret[_-]?key",
    r"client[_-]?secret",
    r"session[_-]?secret",
    r"token",
    r"auth[_-]?token",
    r"access[_-]?token",
    r"refresh[_-]?token",
    r"bearer[_-]?token",
    r"api[_-]?token",
    r"api[_-]?key",
    r"apikey",
    r"access[_-]?key",
    r"private[_-]?key",
    r"encryption[_-]?key",
    r"db[_-]?password",
    r"database[_-]?password",
)
GENERIC_ASSIGNMENT_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9])(?P<key>" + "|".join(SECRET_KEY_NAMES) + r")(?![A-Za-z0-9])"
    r"[\"']?[ \t]*[:=][ \t]*"
    r"(?:\"(?P<double>[^\"\n]{8,})\"|'(?P<single>[^'\n]{8,})'|`(?P<backtick>[^`\n]{8,})`|"
    r"(?P<bare>[A-Za-z0-9_./+@=-]{12,}))"
)

SENSITIVE_BASENAMES = frozenset(
    {
        ".npmrc",
        ".pypirc",
        ".netrc",
        "_netrc",
        ".git-credentials",
        ".htpasswd",
        ".envrc",
        "id_rsa",
        "id_dsa",
        "id_ecdsa",
        "id_ed25519",
    }
)
SENSITIVE_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".kdbx", ".ppk")
ALLOWED_ENV_SUFFIXES = frozenset({".example", ".sample", ".template", ".dist"})
CREDENTIALS_NAME_RE = re.compile(
    r"^(?:credentials?|secrets?)(?:\.(?:json|ya?ml|toml|ini|cfg|conf|txt|env|csv|xml|properties))?$",
    re.IGNORECASE,
)
SERVICE_ACCOUNT_RE = re.compile(
    r"^(?:service[-_]?account|gcp[-_]?key|firebase[-_]?adminsdk)[A-Za-z0-9._-]*\.json$",
    re.IGNORECASE,
)


class ScanError(RuntimeError):
    """Error de entorno o de lectura que debe terminar con código 2."""


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    column: int
    rule: str
    message: str

    def format(self) -> str:
        if self.line > 0:
            return f"{self.path}:{self.line}:{self.column}: [{self.rule}] {self.message}"
        return f"{self.path}: [{self.rule}] {self.message}"


def _shorten(text: str, limit: int = 100) -> str:
    clean = "".join(ch if ch.isprintable() else "?" for ch in text)
    if len(clean) <= limit:
        return clean
    return clean[: limit - 3] + "..."


def _redact(value: str) -> str:
    """Nunca devuelve el valor completo: solo un prefijo corto y la longitud."""
    value = value.strip()
    prefix = value[:4]
    return f"{prefix}… ({len(value)} caracteres)"


def _has_placeholder_hint(value: str, hints: tuple[str, ...]) -> bool:
    low = value.casefold()
    return any(hint in low for hint in hints)


def _is_placeholder_value(value: str) -> bool:
    stripped = value.strip()
    if len(stripped) < 4:
        return True
    if stripped.casefold() in PLACEHOLDER_EXACT:
        return True
    return _has_placeholder_hint(stripped, ASSIGNMENT_PLACEHOLDER_HINTS)


def _looks_like_path(value: str) -> bool:
    if value.startswith(("/", "./", "../", "~/", "\\\\")):
        return True
    if re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+$", value) and re.search(
        r"\.(?:key|pem|env|json|txt|toml|ya?ml|ini|conf|cfg|log)$", value, re.IGNORECASE
    ):
        return True
    return False


def _looks_like_code(value: str) -> bool:
    if any(ch in value for ch in "()[]{}"):
        return True
    if value.startswith(("$", "%", "@")):
        return True
    low = value.casefold()
    if any(marker in low for marker in ("os.environ", "process.env", "getenv", "secrets.", "vars.", "env.")):
        return True
    return False


def _sensitive_filename_reason(name: str) -> str | None:
    low = name.casefold()
    if low == ".env" or (low.startswith(".env.") and not any(low.endswith(sfx) for sfx in ALLOWED_ENV_SUFFIXES)):
        return "fichero .env con posibles secretos"
    if low in SENSITIVE_BASENAMES:
        return f"nombre de fichero sensible: {name}"
    if low.endswith(SENSITIVE_SUFFIXES):
        return f"material de clave o certificado por extensión: {name}"
    if any(low.endswith(sfx) for sfx in ALLOWED_ENV_SUFFIXES) and low.startswith(".env"):
        return None
    if CREDENTIALS_NAME_RE.match(low):
        return f"fichero de credenciales por nombre: {name}"
    if SERVICE_ACCOUNT_RE.match(low):
        return f"credencial de servicio por nombre: {name}"
    return None


def _git_toplevel(root: Path) -> Path | None:
    try:
        result = subprocess.run(
            ["git", "--no-pager", "-C", str(root), "rev-parse", "--show-toplevel"],
            check=False,
            capture_output=True,
        )
    except (FileNotFoundError, OSError):
        return None
    if result.returncode != 0:
        return None
    text = result.stdout.decode("utf-8", errors="replace").strip()
    if not text:
        return None
    try:
        return Path(text).resolve()
    except OSError:
        return None


def _is_excluded(rel: str) -> bool:
    return any(part in EXCLUDED_DIRS for part in Path(rel).parts)


def _walk_files(root: Path) -> list[str]:
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(name for name in dirnames if name not in EXCLUDED_DIRS)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if path.is_symlink():
                continue
            rel = path.relative_to(root).as_posix()
            if _is_excluded(rel):
                continue
            found.append(rel)
    return sorted(found)


def _git_files(root: Path) -> list[str]:
    try:
        result = subprocess.run(
            [
                "git",
                "--no-pager",
                "-C",
                str(root),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
            ],
            check=False,
            capture_output=True,
        )
    except (FileNotFoundError, OSError):
        return _walk_files(root)
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ScanError(f"git ls-files falló: {detail.splitlines()[0] if detail else 'sin detalle'}")
    names = [os.fsdecode(part) for part in result.stdout.split(b"\0") if part]
    return sorted({name for name in names if not _is_excluded(name)})


def collect_files(root: Path) -> list[str]:
    """Ficheros a escanear, relativos a root, en orden determinista."""
    if _git_toplevel(root) == root:
        return _git_files(root)
    return _walk_files(root)


def _line_is_allowlisted(lines: list[str], index: int) -> bool:
    if ALLOW_MARKER_RE.search(lines[index]):
        return True
    if index > 0:
        previous = lines[index - 1].strip()
        if previous.startswith(ALLOW_COMMENT_PREFIXES) and ALLOW_MARKER_RE.search(previous):
            return True
    return False


def _overlaps(span: tuple[int, int], spans: list[tuple[int, int]]) -> bool:
    start, end = span
    return any(start < other_end and other_start < end for other_start, other_end in spans)


def _token_value_is_placeholder(value: str) -> bool:
    return _has_placeholder_hint(value, TOKEN_PLACEHOLDER_HINTS)


def _url_credentials_are_placeholders(match: re.Match[str]) -> bool:
    user, password, host = match.group(1), match.group(2), match.group(3).casefold()
    for part in (user, password):
        low = part.casefold()
        if len(set(low)) <= 1:
            return True
        if low in URL_CREDENTIAL_EXACT_PLACEHOLDERS:
            return True
        if _has_placeholder_hint(low, URL_CREDENTIAL_PLACEHOLDER_HINTS):
            return True
    if host in URL_RESERVED_HOSTS or host.endswith(URL_RESERVED_HOST_SUFFIXES):
        return True
    return False


def _generic_value_is_suspicious(value: str, quoted: bool, key: str) -> bool:
    stripped = value.strip()
    if not stripped:
        return False
    low = stripped.casefold()
    if low == key.casefold() or low in PLACEHOLDER_EXACT:
        return False
    if _has_placeholder_hint(stripped, ASSIGNMENT_PLACEHOLDER_HINTS):
        return False
    if _looks_like_code(stripped) or _looks_like_path(stripped):
        return False
    if len(set(low)) <= 2:
        return False
    if quoted:
        return len(stripped) >= 8
    # Sin comillas: exigir longitud y que no sea un identificador en minúsculas.
    if len(stripped) < 12:
        return False
    if re.fullmatch(r"[a-z_][a-z0-9_.]*", stripped):
        return False
    # Evita prosa técnica tipo `passphrase: PBKDF2-HMAC-SHA512`: un valor sin
    # comillas debe tener minúsculas, o ser largo con mayúsculas y dígitos.
    if not re.search(r"[a-z]", stripped):
        if not (len(stripped) >= 20 and re.search(r"[A-Z]", stripped) and re.search(r"[0-9]", stripped)):
            return False
    return True


def scan_text(rel: str, text: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if _line_is_allowlisted(lines, index):
            continue
        line_no = index + 1
        claimed: list[tuple[int, int]] = []

        for rule, regex, label in TOKEN_RULES:
            for match in regex.finditer(line):
                value = match.group(0)
                if rule != "private-key" and _token_value_is_placeholder(value):
                    continue
                message = f"{label} detectado ({_redact(value)})" if rule != "private-key" else label
                findings.append(Finding(rel, line_no, match.start() + 1, rule, message))
                claimed.append(match.span())

        for rule, regex, label, group in CONTEXT_RULES:
            for match in regex.finditer(line):
                if _overlaps(match.span(), claimed):
                    continue
                if rule == "url-credentials":
                    if _url_credentials_are_placeholders(match):
                        continue
                    findings.append(
                        Finding(
                            rel,
                            line_no,
                            match.start() + 1,
                            rule,
                            f"{label} (usuario y clave redactados)",
                        )
                    )
                else:
                    secret = match.group(group)
                    if _token_value_is_placeholder(secret):
                        continue
                    findings.append(
                        Finding(rel, line_no, match.start() + 1, rule, f"{label} ({_redact(secret)})")
                    )
                claimed.append(match.span())

        for match in GENERIC_ASSIGNMENT_RE.finditer(line):
            if _overlaps(match.span(), claimed):
                continue
            key = match.group("key")
            if match.group("double") is not None:
                value, quoted = match.group("double"), True
            elif match.group("single") is not None:
                value, quoted = match.group("single"), True
            elif match.group("backtick") is not None:
                value, quoted = match.group("backtick"), True
            else:
                value, quoted = match.group("bare") or "", False
            if not _generic_value_is_suspicious(value, quoted, key):
                continue
            findings.append(
                Finding(
                    rel,
                    line_no,
                    match.start() + 1,
                    "generic-secret-assignment",
                    f"asignación literal sospechosa a «{key}» ({_redact(value)})",
                )
            )
            claimed.append(match.span())
    return findings


def scan_root(root: Path) -> tuple[list[Finding], dict[str, int]]:
    findings: list[Finding] = []
    stats = {"scanned": 0, "binary": 0, "large": 0}
    for rel in collect_files(root):
        path = root / rel
        if path.is_symlink() or not path.is_file():
            continue
        name_reason = _sensitive_filename_reason(path.name)
        if name_reason:
            findings.append(Finding(rel, 0, 0, "sensitive-filename", name_reason))
        try:
            size = path.stat().st_size
        except OSError as exc:
            raise ScanError(f"no se pudo leer {rel}: {exc}") from exc
        if size > MAX_FILE_BYTES:
            stats["large"] += 1
            continue
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise ScanError(f"no se pudo leer {rel}: {exc}") from exc
        if b"\x00" in data[:BINARY_SNIFF_BYTES]:
            stats["binary"] += 1
            continue
        stats["scanned"] += 1
        text = data.decode("utf-8", errors="replace")
        findings.extend(scan_text(rel, text))
    findings.sort(key=lambda item: (item.path, item.line, item.column, item.rule, item.message))
    return findings, stats


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="check-secrets.py",
        description=(
            "Escaneo básico y determinista de secretos sobre ficheros versionados o no "
            "ignorados. No modifica el repositorio."
        ),
        epilog=(
            "Ejemplos:\n"
            "  python3 scripts/check-secrets.py\n"
            "  python3 scripts/check-secrets.py --root /ruta/al/arbol\n\n"
            "Allowlist: `secret-scan: allow -- <motivo>` en la misma línea del hallazgo "
            "o en un comentario (#, //, <!-- o --) de la línea anterior.\n\n"
            "Límites: escáner de patrones; no revisa historial de Git, binarios, ficheros "
            "de más de 2 MiB ni secretos sin prefijo o forma reconocible. No sustituye "
            "revisión humana ni un servicio dedicado. Códigos de salida: 0 = limpio; "
            "1 = hallazgos; 2 = error de uso o de lectura."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--root",
        metavar="PATH",
        default=None,
        help="raíz del árbol a escanear (por defecto: raíz inferida de este script)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    root = Path(args.root).expanduser().resolve() if args.root else ROOT
    if not root.exists():
        print(f"Error: la ruta raíz no existe: {root}", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"Error: la ruta raíz no es un directorio: {root}", file=sys.stderr)
        return 2
    try:
        findings, stats = scan_root(root)
    except ScanError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    omitted = []
    if stats["binary"]:
        omitted.append(f"{stats['binary']} binario(s)")
    if stats["large"]:
        omitted.append(f"{stats['large']} fichero(s) grande(s)")

    if not findings:
        omitted_note = (
            f" ({' y '.join(omitted)} omitido(s) del análisis de contenido)" if omitted else ""
        )
        print(
            f"OK: {stats['scanned']} ficheros escaneados{omitted_note}, sin secretos aparentes."
        )
        return 0

    affected = sorted({finding.path for finding in findings})
    scanned_note = f"{stats['scanned']} ficheros escaneados"
    if omitted:
        scanned_note += f"; {' y '.join(omitted)} omitido(s) del análisis de contenido"
    print(
        f"Secretos aparentes: {len(findings)} hallazgo(s) en {len(affected)} fichero(s) "
        f"({scanned_note}):",
        file=sys.stderr,
    )
    for finding in findings:
        print(f"  {finding.format()}", file=sys.stderr)
    print(
        "Revisa cada hallazgo: elimina el secreto real y rota la credencial si llegó a "
        "publicarse; para ejemplos sintéticos usa un placeholder o añade "
        "`secret-scan: allow -- <motivo>` en la misma línea (ver scripts/README.md).",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
