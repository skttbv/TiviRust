#!/usr/bin/env python3
"""Optional verification of the synthetic M3U fixtures with the real parser.

Builds a throwaway Rust harness in the system temporary directory, with path
dependencies on the worktree's ``crates/tivirust-m3u`` and
``crates/tivirust-core``. The harness is compiled with the repository's pinned
Rust toolchain (read from ``rust-toolchain.toml``), using the target directory
and Cargo.lock inside the temporary directory. Nothing inside the repository is
written or modified.

The harness parses every ``.m3u``/``.m3u8`` under ``fixtures/m3u/{valid,invalid}``
with the public ``tivirust_m3u::parse`` API and prints one JSON object per file.
This script compares the real parser output with ``fixtures/m3u/expected.json``:

* valid fixtures: channel order, name, stream_url, epg_id, group and logo_url;
* invalid fixtures: ``M3uErrorKind`` and the 1-based line number.

Exit codes: 0 = match, 1 = mismatch, 2 = toolchain/environment error.
This step is optional and is NOT required by ``generate.py --check``; it can be
run on its own or through ``generate.py --parser-check``.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SOURCES_DIR = Path(__file__).resolve().parent
REPO_ROOT = SOURCES_DIR.parents[2]
M3U_DIR = SOURCES_DIR / "fixtures" / "m3u"
EXPECTED_PATH = M3U_DIR / "expected.json"


class VerificationError(Exception):
    """Mismatch between the real Rust parser and expected.json."""


class EnvironmentError_(Exception):
    """Missing toolchain or harness build failure."""


HARNESS_MAIN_RS = r'''
use std::env;
use std::fs;
use std::path::{Path, PathBuf};

use tivirust_m3u::{M3uErrorKind, parse};

fn json_string(value: &str) -> String {
    let mut out = String::with_capacity(value.len() + 2);
    out.push('"');
    for character in value.chars() {
        match character {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            other if (other as u32) < 0x20 => {
                out.push_str(&format!("\\u{:04x}", other as u32));
            }
            other => out.push(other),
        }
    }
    out.push('"');
    out
}

fn optional(value: Option<&str>) -> String {
    match value {
        Some(text) => json_string(text),
        None => String::from("null"),
    }
}

fn collect_fixtures(dir: &Path, out: &mut Vec<PathBuf>) {
    let Ok(entries) = fs::read_dir(dir) else {
        return;
    };
    for entry in entries.flatten() {
        let path = entry.path();
        if path.is_dir() {
            collect_fixtures(&path, out);
        } else if matches!(
            path.extension().and_then(|extension| extension.to_str()),
            Some("m3u" | "m3u8")
        ) {
            out.push(path);
        }
    }
}

fn error_kind_name(kind: M3uErrorKind) -> &'static str {
    match kind {
        M3uErrorKind::MissingHeader => "MissingHeader",
        M3uErrorKind::ExtInfWithoutUrl => "ExtInfWithoutUrl",
        M3uErrorKind::UrlWithoutExtInf => "UrlWithoutExtInf",
        M3uErrorKind::MalformedExtInf => "MalformedExtInf",
        M3uErrorKind::EmptyName => "EmptyName",
        M3uErrorKind::EmptyPlaylist => "EmptyPlaylist",
        M3uErrorKind::InvalidChannel(_) => "InvalidChannel",
    }
}

fn main() {
    let Some(root_argument) = env::args().nth(1) else {
        eprintln!("usage: harness <fixtures/m3u>");
        std::process::exit(2);
    };
    let root = PathBuf::from(root_argument);
    let mut files: Vec<PathBuf> = Vec::new();
    for subdirectory in ["valid", "invalid"] {
        let mut found: Vec<PathBuf> = Vec::new();
        collect_fixtures(&root.join(subdirectory), &mut found);
        found.sort();
        files.extend(found);
    }

    for path in files {
        let relative = match path.strip_prefix(&root) {
            Ok(stripped) => match stripped.to_str() {
                Some(text) => text.replace('\\', "/"),
                None => continue,
            },
            Err(_) => continue,
        };
        let text = match fs::read_to_string(&path) {
            Ok(text) => text,
            Err(error) => {
                println!(
                    "{{\"file\":{},\"read_error\":{}}}",
                    json_string(&relative),
                    json_string(&error.to_string())
                );
                continue;
            }
        };
        match parse(&text) {
            Ok(playlist) => {
                let channels: Vec<String> = playlist
                    .channels()
                    .iter()
                    .map(|channel| {
                        format!(
                            "{{\"name\":{},\"stream_url\":{},\"epg_id\":{},\"group\":{},\"logo_url\":{}}}",
                            json_string(channel.name()),
                            json_string(channel.stream_url()),
                            optional(channel.epg_id()),
                            optional(channel.group()),
                            optional(channel.logo_url()),
                        )
                    })
                    .collect();
                println!(
                    "{{\"file\":{},\"ok\":true,\"channels\":[{}]}}",
                    json_string(&relative),
                    channels.join(",")
                );
            }
            Err(error) => {
                println!(
                    "{{\"file\":{},\"ok\":false,\"error_kind\":{},\"line\":{}}}",
                    json_string(&relative),
                    json_string(error_kind_name(error.kind())),
                    error.line()
                );
            }
        }
    }
}
'''


def pinned_toolchain() -> str:
    path = REPO_ROOT / "rust-toolchain.toml"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise EnvironmentError_(f"no se puede leer {path}: {exc}") from exc
    match = re.search(r'^\s*channel\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if match is None:
        raise EnvironmentError_(f"no se encuentra 'channel' en {path}")
    return match.group(1)


def rust_environment() -> tuple[dict[str, str], Path, str, str]:
    """Returns (env, cargo_path, sysroot_bin, rustc_version)."""
    toolchain = pinned_toolchain()
    env = dict(os.environ)
    rustup = shutil.which("rustup")
    sysroot: str | None = None
    if rustup is not None:
        probe = subprocess.run(
            [rustup, "run", toolchain, "rustc", "--print", "sysroot"],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode == 0 and probe.stdout.strip():
            sysroot = probe.stdout.strip()
    if sysroot is None:
        rustc = shutil.which("rustc")
        if rustc is None:
            raise EnvironmentError_(
                "no se encuentra rustup ni rustc en PATH; no se puede verificar el parser real"
            )
        probe = subprocess.run(
            [rustc, "--print", "sysroot"],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode != 0 or not probe.stdout.strip():
            raise EnvironmentError_(
                f"rustc --print sysroot falló: {probe.stderr.strip()[:400]}"
            )
        sysroot = probe.stdout.strip()
    bin_dir = Path(sysroot) / "bin"
    cargo = bin_dir / "cargo"
    if not cargo.is_file():
        cargo_which = shutil.which("cargo")
        if cargo_which is None:
            raise EnvironmentError_(
                f"no se encuentra cargo en {bin_dir} ni en PATH"
            )
        cargo = Path(cargo_which)
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
    version = subprocess.run(
        [str(bin_dir / "rustc"), "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    rustc_version = version.stdout.strip() if version.returncode == 0 else f"rustc {toolchain}"
    return env, cargo, bin_dir, rustc_version


def write_harness(tmp_dir: Path) -> tuple[Path, Path]:
    src_dir = tmp_dir / "src"
    src_dir.mkdir(parents=True, exist_ok=True)
    manifest = tmp_dir / "Cargo.toml"
    core_path = REPO_ROOT / "crates" / "tivirust-core"
    m3u_path = REPO_ROOT / "crates" / "tivirust-m3u"
    manifest.write_text(
        "\n".join(
            [
                "[package]",
                'name = "tivirust-m3u-fixture-verifier"',
                'version = "0.0.0"',
                'edition = "2021"',
                'publish = false',
                "",
                "[dependencies]",
                f"tivirust-core = {{ path = {json.dumps(str(core_path))} }}",
                f"tivirust-m3u = {{ path = {json.dumps(str(m3u_path))} }}",
                "",
                "[workspace]",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (src_dir / "main.rs").write_text(HARNESS_MAIN_RS.lstrip(), encoding="utf-8")
    return manifest, src_dir / "main.rs"


def load_expected() -> dict[str, Any]:
    try:
        return json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EnvironmentError_(f"no se puede leer {EXPECTED_PATH}: {exc}") from exc


def run_harness(
    expected: dict[str, Any], keep: bool, verbose: bool
) -> tuple[list[str], dict[str, dict[str, Any]], dict[str, Any]]:
    """Builds and runs the Rust harness; returns (logs, rows, info)."""
    logs: list[str] = []
    env, cargo, bin_dir, rustc_version = rust_environment()
    tmp_dir = Path(tempfile.mkdtemp(prefix="tivirust-m3u-verify-"))
    rows: dict[str, dict[str, Any]] = {}
    info: dict[str, Any] = {
        "rustc_version": rustc_version,
        "tmp_dir": str(tmp_dir),
        "kept": keep,
    }
    try:
        manifest, main_rs = write_harness(tmp_dir)
        run_env = dict(env)
        run_env["CARGO_TARGET_DIR"] = str(tmp_dir / "target")
        run_env["CARGO_NET_OFFLINE"] = "true"
        run_env["CARGO_TERM_COLOR"] = "never"
        command = [
            str(cargo),
            "run",
            "--offline",
            "--quiet",
            "--manifest-path",
            str(manifest),
            "--",
            str(M3U_DIR),
        ]
        completed = subprocess.run(
            command,
            cwd=str(tmp_dir),
            env=run_env,
            capture_output=True,
            text=True,
            check=False,
            timeout=600,
        )
        if verbose and completed.stderr.strip():
            logs.append(completed.stderr.rstrip())
        if completed.returncode != 0:
            raise EnvironmentError_(
                "el harness Rust no compiló o falló "
                f"(exit {completed.returncode}):\n{completed.stderr.strip()[-2000:]}"
            )
        for line in completed.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise EnvironmentError_(
                    f"salida del harness no es JSON: {line[:200]!r} ({exc})"
                ) from exc
            name = row.get("file")
            if not isinstance(name, str) or name in rows:
                raise EnvironmentError_(f"fila del harness inválida o duplicada: {row!r}")
            rows[name] = row
        if keep:
            logs.append(f"[verify] harness temporal conservado en {tmp_dir}")
    finally:
        if not keep:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    expected_files = {entry["file"] for entry in expected["valid"]} | {
        entry["file"] for entry in expected["invalid"]
    }
    missing = sorted(expected_files - set(rows))
    extra = sorted(set(rows) - expected_files)
    if missing or extra:
        raise VerificationError(
            f"el harness no devolvió exactamente los fixtures esperados; "
            f"faltan={missing} sobran={extra}"
        )
    return logs, rows, info


def compare(expected: dict[str, Any], rows: dict[str, dict[str, Any]]) -> dict[str, Any]:
    errors: list[str] = []
    kinds: dict[str, int] = {}

    for entry in expected["valid"]:
        name = entry["file"]
        row = rows[name]
        if not row.get("ok"):
            errors.append(
                f"{name}: se esperaba parse OK, el parser real devolvió "
                f"{row.get('error_kind')} en línea {row.get('line')}"
            )
            continue
        actual = row.get("channels")
        if actual != entry["channels"]:
            errors.append(
                f"{name}: canales del parser real != expected.json\n"
                f"  esperado: {json.dumps(entry['channels'], ensure_ascii=False)}\n"
                f"  obtenido: {json.dumps(actual, ensure_ascii=False)}"
            )

    for entry in expected["invalid"]:
        name = entry["file"]
        row = rows[name]
        expected_error = entry["error"]
        if row.get("ok"):
            errors.append(
                f"{name}: se esperaba {expected_error['kind']} en línea "
                f"{expected_error['line']}, el parser real aceptó el fichero"
            )
            continue
        actual_kind = row.get("error_kind")
        actual_line = row.get("line")
        if actual_kind != expected_error["kind"] or actual_line != expected_error["line"]:
            errors.append(
                f"{name}: esperado {expected_error['kind']} en línea "
                f"{expected_error['line']}, obtenido {actual_kind} en línea {actual_line}"
            )
        kinds[str(actual_kind)] = kinds.get(str(actual_kind), 0) + 1

    if errors:
        raise VerificationError("\n".join(errors))
    return {
        "valid": len(expected["valid"]),
        "invalid": len(expected["invalid"]),
        "channels": sum(len(entry["channels"]) for entry in expected["valid"]),
        "invalid_by_kind": dict(sorted(kinds.items())),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Verifica fixtures/m3u/{valid,invalid} contra el parser Rust real "
            "tivirust-m3u usando un harness temporal fuera del repositorio."
        )
    )
    parser.add_argument(
        "--keep",
        action="store_true",
        help="conserva el directorio temporal del harness (por defecto se borra)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="muestra la salida de error de cargo y detalles del harness",
    )
    args = parser.parse_args(argv)

    try:
        expected = load_expected()
        logs, rows, info = run_harness(expected, keep=args.keep, verbose=args.verbose)
        for line in logs:
            print(line)
        summary = compare(expected, rows)
    except VerificationError as exc:
        for line in str(exc).splitlines():
            print(f"ERROR: {line}", file=sys.stderr)
        return 1
    except EnvironmentError_ as exc:
        for line in str(exc).splitlines():
            print(f"ERROR: {line}", file=sys.stderr)
        return 2
    except subprocess.TimeoutExpired as exc:
        print(f"ERROR: el harness Rust excedió el tiempo límite: {exc}", file=sys.stderr)
        return 2

    print(f"[verify] toolchain: {info['rustc_version']} (la fijada en rust-toolchain.toml)")
    harness_note = (
        f"conservado en {info['tmp_dir']}"
        if info.get("kept")
        else "temporal, eliminado al terminar"
    )
    print(
        "[verify] parser real: tivirust_m3u::parse desde "
        f"{REPO_ROOT / 'crates' / 'tivirust-m3u'} (solo lectura; harness {harness_note})"
    )
    print(
        f"[verify] {summary['valid']}/{summary['valid']} M3U válidos: nombre, URL, "
        f"epg_id, grupo y logo_url coinciden con expected.json ({summary['channels']} canales)"
    )
    print(
        f"[verify] {summary['invalid']}/{summary['invalid']} M3U inválidos: M3uErrorKind "
        f"y línea 1-based coinciden {summary['invalid_by_kind']}"
    )
    print("[verify] OK: el parser Rust real coincide con expected.json; repositorio sin cambios")
    return 0


if __name__ == "__main__":
    sys.exit(main())
