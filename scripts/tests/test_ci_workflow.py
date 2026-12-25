#!/usr/bin/env python3
"""Tests offline de los invariantes del workflow .github/workflows/ci.yml.

No hay YAML en la biblioteca estándar de Python: se comprueban de forma
textual los nombres de jobs/checks, el pin de actions/checkout, los permisos,
los comandos y el bloque shell del resolver DCO (con `bash -n` y ejecuciones
reales contra un repositorio Git temporal).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "ci.yml"
CHECKOUT_SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"
BASH = shutil.which("bash")
GIT = shutil.which("git")


def _workflow_text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _job_blocks(text: str) -> dict[str, str]:
    """Separa el bloque de cada job de primer nivel bajo `jobs:`."""
    jobs_start = text.index("\njobs:\n")
    jobs_text = text[jobs_start + len("\njobs:\n") :]
    blocks: dict[str, str] = {}
    current: str | None = None
    lines: list[str] = []
    for line in jobs_text.splitlines():
        match = re.match(r"^  ([a-z][a-z0-9_-]*):\s*$", line)
        if match:
            if current is not None:
                blocks[current] = "\n".join(lines)
            current = match.group(1)
            lines = [line]
        elif current is not None:
            lines.append(line)
    if current is not None:
        blocks[current] = "\n".join(lines)
    return blocks


def _step_run_block(job_text: str, step_name: str) -> str:
    """Extrae el bloque `run: |` de un step concreto de un job."""
    marker = f"      - name: {step_name}\n"
    start = job_text.index(marker)
    tail = job_text[start + len(marker) :]
    after_run = tail.split("        run: |\n", 1)[1]
    lines: list[str] = []
    for line in after_run.splitlines():
        if line.startswith("          "):
            lines.append(line[10:])
        elif line.strip() == "":
            lines.append("")
        else:
            break
    return "\n".join(lines).rstrip("\n") + "\n"


class CiWorkflowTests(unittest.TestCase):
    def test_estructura_jobs_y_nombres_de_checks(self) -> None:
        text = _workflow_text()
        self.assertIn("name: CI\n", text)
        self.assertIn("  pull_request:\n", text)
        self.assertIn("  workflow_dispatch:\n", text)
        self.assertRegex(text, r"push:\n    branches: \[main\]\n")
        blocks = _job_blocks(text)
        self.assertEqual(set(blocks), {"rust", "dco", "secrets", "sbom"})
        self.assertIn("name: Calidad y documentación", blocks["rust"])
        self.assertIn("name: DCO", blocks["dco"])
        self.assertIn("name: Secret scanning", blocks["secrets"])
        self.assertIn("name: SBOM", blocks["sbom"])

    def test_permisos_minimos_y_sin_disparadores_peligrosos(self) -> None:
        text = _workflow_text()
        self.assertIn("permissions:\n  contents: read\n", text)
        self.assertNotIn("pull_request_target", text)
        self.assertNotIn("contents: write", text)
        self.assertNotRegex(text, r"\bsecrets\.[A-Z_]+")
        self.assertNotIn("${{ secrets", text)
        self.assertRegex(text, r"workflow_dispatch:\n    inputs:\n      base:\n")
        self.assertIn("      head:\n", text)

    def test_checkout_pin_por_sha_en_todos_los_jobs(self) -> None:
        blocks = _job_blocks(_workflow_text())
        for name, block in blocks.items():
            with self.subTest(job=name):
                uses = [line.strip() for line in block.splitlines() if "uses:" in line]
                self.assertTrue(uses, msg=f"{name} no declara actions/checkout")
                for line in uses:
                    self.assertIn(f"actions/checkout@{CHECKOUT_SHA}", line)
                    self.assertIn("# v7.0.1", line)
                    self.assertNotRegex(line, r"@(v\d+|main|master)\b")
                self.assertIn("persist-credentials: false", block)

    def test_jobs_ejecutan_scripts_y_tests_correctos(self) -> None:
        blocks = _job_blocks(_workflow_text())
        self.assertIn("fetch-depth: 0", blocks["dco"])
        self.assertIn("scripts/check-dco.py", blocks["dco"])
        # El gate de CI exige también Signed-off-by a los merge commits.
        self.assertIn("--include-merges", blocks["dco"])
        self.assertIn("fetch-depth: 0", blocks["secrets"])
        self.assertIn("python3 scripts/check-secrets.py", blocks["secrets"])
        self.assertIn(
            "python3 -m unittest discover -s scripts/tests -p 'test_*.py'",
            blocks["secrets"],
        )
        self.assertIn("python3 tools/sbom/validate_sbom.py --check", blocks["sbom"])
        self.assertIn(
            "python3 -m unittest discover -s tools/sbom -p 'test_*.py'",
            blocks["sbom"],
        )
        self.assertIn("python3 tools/sbom/generate_apk_sbom.py --check", blocks["sbom"])
        self.assertIn("python3 tools/sbom/validate_apk_sbom.py --check", blocks["sbom"])
        for line in blocks["sbom"].splitlines():
            if "generate_sbom.py" in line:
                self.assertTrue(line.lstrip().startswith("#"), msg=f"comando no esperado: {line}")
        # El job rust existente conserva sus pasos.
        self.assertIn("python3 scripts/check-docs.py", blocks["rust"])
        self.assertIn("./scripts/check.sh", blocks["rust"])

    @unittest.skipUnless(BASH, "bash no está disponible")
    def test_bloque_shell_del_resolver_tiene_sintaxis_valida(self) -> None:
        blocks = _job_blocks(_workflow_text())
        script = _step_run_block(blocks["dco"], "Resolver rango de commits")
        result = subprocess.run([BASH, "-n"], input=script, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, msg=result.stderr)

    @unittest.skipUnless(BASH and GIT, "bash y git son necesarios")
    def test_resolver_dco_simula_pull_request_push_y_dispatch(self) -> None:
        blocks = _job_blocks(_workflow_text())
        script = _step_run_block(blocks["dco"], "Resolver rango de commits")
        git_env = os.environ.copy()
        git_env.update(
            {
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_AUTHOR_NAME": "Dev Sintético",
                "GIT_AUTHOR_EMAIL": "dev@example.invalid",
                "GIT_COMMITTER_NAME": "Dev Sintético",
                "GIT_COMMITTER_EMAIL": "dev@example.invalid",
                "LC_ALL": "C",
            }
        )
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            git_env.pop(key, None)

        def git(repo: Path, *args: str) -> str:
            result = subprocess.run(
                [GIT, *args],
                cwd=str(repo),
                env=git_env,
                text=True,
                capture_output=True,
                check=True,
            )
            return result.stdout.strip()

        def make_commit(repo: Path, name: str) -> str:
            path = repo / name
            path.write_text(f"{name}\n", encoding="utf-8")
            git(repo, "add", name)
            git(repo, "commit", "-q", "-m", f"feat: {name}")
            return git(repo, "rev-parse", "HEAD")

        with tempfile.TemporaryDirectory(prefix="tivirust-ci-resolver-") as tmp:
            base_tmp = Path(tmp)
            repo = base_tmp / "repo"
            repo.mkdir()
            git(repo, "init", "-q", "-b", "main")
            base_sha = make_commit(repo, "a.txt")
            git(repo, "update-ref", "refs/remotes/origin/main", base_sha)
            git(repo, "checkout", "-q", "-b", "feature")
            head_sha = make_commit(repo, "b.txt")
            git(repo, "checkout", "-q", "main")
            main_sha = make_commit(repo, "c.txt")
            git(repo, "update-ref", "refs/remotes/origin/main", main_sha)
            feature_tip = git(repo, "rev-parse", "feature")
            script_path = base_tmp / "resolver.sh"
            script_path.write_text(script, encoding="utf-8")

            def run_resolver(extra: dict[str, str], cwd: Path | None = None) -> tuple[int, dict[str, str], str]:
                output_file = base_tmp / "github-output.txt"
                if output_file.exists():
                    output_file.unlink()
                env = os.environ.copy()
                env.update(
                    {
                        "EVENT_NAME": "",
                        "PR_BASE": "",
                        "PR_HEAD": "",
                        "PUSH_BEFORE": "",
                        "PUSH_AFTER": "",
                        "DISPATCH_BASE": "",
                        "DISPATCH_HEAD": "",
                        "DISPATCH_SHA": "",
                        "DEFAULT_BRANCH": "main",
                        "GITHUB_OUTPUT": str(output_file),
                    }
                )
                env.update(extra)
                proc = subprocess.run(
                    [BASH, str(script_path)],
                    cwd=str(cwd or repo),
                    env=env,
                    text=True,
                    capture_output=True,
                )
                outputs: dict[str, str] = {}
                if output_file.exists():
                    for line in output_file.read_text(encoding="utf-8").splitlines():
                        if "=" in line:
                            key, value = line.split("=", 1)
                            outputs[key] = value
                return proc.returncode, outputs, proc.stdout + proc.stderr

            # pull_request: base.sha..head.sha
            rc, out, log = run_resolver({"EVENT_NAME": "pull_request", "PR_BASE": main_sha, "PR_HEAD": feature_tip})
            self.assertEqual(rc, 0, msg=log)
            self.assertEqual(out, {"base": main_sha, "head": feature_tip})

            # push normal: before..after
            rc, out, log = run_resolver({"EVENT_NAME": "push", "PUSH_BEFORE": base_sha, "PUSH_AFTER": main_sha})
            self.assertEqual(rc, 0, msg=log)
            self.assertEqual(out, {"base": base_sha, "head": main_sha})

            # push con before todo ceros: se propaga; check-dco.py aplica el fallback
            zeros = "0" * 40
            rc, out, log = run_resolver({"EVENT_NAME": "push", "PUSH_BEFORE": zeros, "PUSH_AFTER": main_sha})
            self.assertEqual(rc, 0, msg=log)
            self.assertEqual(out, {"base": zeros, "head": main_sha})

            # workflow_dispatch sin inputs: merge-base con origin/main y head=github.sha
            rc, out, log = run_resolver(
                {"EVENT_NAME": "workflow_dispatch", "DISPATCH_SHA": feature_tip, "GITHUB_SHA": feature_tip}
            )
            self.assertEqual(rc, 0, msg=log)
            self.assertEqual(out, {"base": base_sha, "head": feature_tip})

            # workflow_dispatch con inputs explícitos
            rc, out, log = run_resolver(
                {
                    "EVENT_NAME": "workflow_dispatch",
                    "DISPATCH_BASE": base_sha,
                    "DISPATCH_HEAD": feature_tip,
                    "DISPATCH_SHA": main_sha,
                }
            )
            self.assertEqual(rc, 0, msg=log)
            self.assertEqual(out, {"base": base_sha, "head": feature_tip})

            # workflow_dispatch en main: rango vacío
            rc, out, log = run_resolver(
                {"EVENT_NAME": "workflow_dispatch", "DISPATCH_SHA": main_sha, "GITHUB_SHA": main_sha}
            )
            self.assertEqual(rc, 0, msg=log)
            self.assertEqual(out, {"base": main_sha, "head": main_sha})

            # workflow_dispatch sin origin/main: base vacía => check-dco.py revisa todo el historial
            bare = base_tmp / "sin-remoto"
            bare.mkdir()
            git(bare, "init", "-q", "-b", "main")
            bare_sha = make_commit(bare, "x.txt")
            rc, out, log = run_resolver(
                {"EVENT_NAME": "workflow_dispatch", "DISPATCH_SHA": bare_sha, "GITHUB_SHA": bare_sha},
                cwd=bare,
            )
            self.assertEqual(rc, 0, msg=log)
            self.assertEqual(out, {"base": "", "head": bare_sha})

            # evento desconocido => error 2
            rc, _out, log = run_resolver({"EVENT_NAME": "schedule"})
            self.assertEqual(rc, 2, msg=log)
            self.assertIn("no soportado", log)

            # pull_request sin datos => error 2
            rc, _out, log = run_resolver({"EVENT_NAME": "pull_request"})
            self.assertEqual(rc, 2, msg=log)


if __name__ == "__main__":
    unittest.main()
