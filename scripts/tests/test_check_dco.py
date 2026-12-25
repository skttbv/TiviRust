#!/usr/bin/env python3
"""Tests offline de scripts/check-dco.py con repositorios Git temporales.

No usan red, no tocan el repositorio real (salvo la comprobación final de solo
lectura de su historial) y construyen los commits en directorios temporales.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "check-dco.py"
GIT = shutil.which("git")
ZERO_SHA = "0" * 40
SIGNOFF = "Dev Sintético <dev@example.invalid>"


def _git_env() -> dict[str, str]:
    env = os.environ.copy()
    env.update(
        {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Dev Sintético",
            "GIT_AUTHOR_EMAIL": "dev@example.invalid",
            "GIT_COMMITTER_NAME": "Dev Sintético",
            "GIT_COMMITTER_EMAIL": "dev@example.invalid",
            "GIT_AUTHOR_DATE": "2026-01-02T03:04:05+0000",
            "GIT_COMMITTER_DATE": "2026-01-02T03:04:05+0000",
            "LC_ALL": "C",
        }
    )
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(key, None)
    return env


def _run_dco(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        text=True,
        capture_output=True,
        timeout=60,
    )


@unittest.skipUnless(GIT, "git no está disponible")
class CheckDcoTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="tivirust-dco-")
        self.addCleanup(self._tmp.cleanup)
        self.base_tmp = Path(self._tmp.name)
        self.repo = self.base_tmp / "repo"
        self.repo.mkdir()
        self.env = _git_env()
        self.counter = 0
        self._git("init", "-q", "-b", "main")
        self._git("config", "commit.gpgsign", "false")
        self._git("config", "tag.gpgsign", "false")

    # -- utilidades de repositorio temporal ---------------------------------

    def _git(self, *args: str, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [GIT, *args],
            cwd=str(cwd or self.repo),
            env=self.env,
            text=True,
            capture_output=True,
            check=check,
        )

    def _commit(self, message: str, *, allow_empty: bool = False) -> str:
        self.counter += 1
        if not allow_empty:
            name = f"file-{self.counter}.txt"
            (self.repo / name).write_text(f"contenido sintético {self.counter}\n", encoding="utf-8")
            self._git("add", name)
        msg_file = self.base_tmp / f"msg-{self.counter}.txt"
        msg_file.write_text(message, encoding="utf-8")
        args = ["commit", "-q", "--cleanup=verbatim", "-F", str(msg_file)]
        if allow_empty:
            args.append("--allow-empty")
        self._git(*args)
        return self._git("rev-parse", "HEAD").stdout.strip()

    def _signed(self, subject: str, *, extra: str = "") -> str:
        body = ""
        if extra:
            body = f"\n{extra}"
        return self._commit(f"{subject}\n{body}\nSigned-off-by: {SIGNOFF}\n")

    def _merge(self, branch: str, message: str) -> str:
        self._git("merge", "--no-ff", "--no-commit", branch)
        msg_file = self.base_tmp / f"merge-msg-{self.counter}.txt"
        self.counter += 1
        msg_file.write_text(message, encoding="utf-8")
        self._git("commit", "-q", "--cleanup=verbatim", "-F", str(msg_file))
        return self._git("rev-parse", "HEAD").stdout.strip()

    def _combined(self, result: subprocess.CompletedProcess[str]) -> str:
        return result.stdout + result.stderr

    # -- CLI y errores -------------------------------------------------------

    def test_help_sale_cero_y_documenta_opciones(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"], text=True, capture_output=True, timeout=60
        )
        self.assertEqual(result.returncode, 0)
        for token in ("--base", "--head", "--root", "--include-merges", "--verbose"):
            self.assertIn(token, result.stdout)

    def test_revision_invalida_devuelve_2_sin_traceback(self) -> None:
        self._signed("feat: base")
        for args in (
            ("--base", "no-existe", "--head", "HEAD"),
            ("--base", "HEAD", "--head", "tampoco-existe"),
            ("--base", "HEAD", "--head", ZERO_SHA),
            ("--base", "", "--head", "HEAD"),
            ("--base", "--help", "--head", "HEAD"),
        ):
            with self.subTest(args=args):
                result = _run_dco(self.repo, *args)
                self.assertEqual(result.returncode, 2, msg=self._combined(result))
                self.assertNotIn("Traceback", result.stderr)

    def test_directorio_sin_git_devuelve_2(self) -> None:
        empty = self.base_tmp / "no-es-repo"
        empty.mkdir()
        result = _run_dco(empty, "--head", "HEAD")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    # -- casos DCO -----------------------------------------------------------

    def test_commits_firmados_pasan_y_verbose_los_lista(self) -> None:
        self._signed("feat: primer cambio", extra="Assisted-by: Agente Sintético")
        head = self._signed("fix: segundo cambio")
        result = _run_dco(self.repo, "--head", head, "--verbose")
        self.assertEqual(result.returncode, 0, msg=self._combined(result))
        self.assertIn("OK: 2 commits sin merge", result.stdout)
        self.assertIn("con Signed-off-by válido", result.stdout)
        self.assertIn("ok ", result.stdout)
        self.assertIn("primer cambio", result.stdout)
        self.assertIn("segundo cambio", result.stdout)

        # Un rango base..head excluye la base: solo se comprueba lo posterior.
        first = self._git("rev-list", "--max-parents=0", "HEAD").stdout.strip()
        ranged = _run_dco(self.repo, "--base", first, "--head", head)
        self.assertEqual(ranged.returncode, 0, msg=self._combined(ranged))
        self.assertIn("OK: 1 commits sin merge", ranged.stdout)

    def test_commit_sin_firma_falla_y_se_diagnostica_por_commit(self) -> None:
        base = self._signed("feat: base firmada")
        bad = self._commit("fix: cambio sin firma\n\nCuerpo normal.\n")
        head = self._signed("feat: último firmado")
        result = _run_dco(self.repo, "--base", base, "--head", head)
        self.assertEqual(result.returncode, 1, msg=self._combined(result))
        self.assertIn(bad[:12], result.stderr)
        self.assertIn("cambio sin firma", result.stderr)
        self.assertIn("sin trailer Signed-off-by", result.stderr)
        # Solo se diagnostica el commit infractor, no los firmados.
        self.assertEqual(result.stderr.count("motivo:"), 1)
        self.assertNotIn("base firmada", result.stderr)
        self.assertNotIn("último firmado", result.stderr)

    def test_signoff_mal_formado_falla(self) -> None:
        base = self._signed("feat: base")
        cases = {
            "sin-correo": f"Signed-off-by: {SIGNOFF.split(' <')[0]}",
            "sin-nombre": "Signed-off-by: <dev@example.invalid>",
            "sin-cierre": "Signed-off-by: Dev Sintético <dev@example.invalid",
            "sin-arroba": "Signed-off-by: Dev Sintético <dev.example.invalid>",
            "sin-espacio-tras-dos-puntos": "Signed-off-by:Dev Sintético <dev@example.invalid>",
            "vacio": "Signed-off-by:",
        }
        for name, trailer in cases.items():
            with self.subTest(case=name):
                # Repo limpio por subtest para aislar el diagnóstico.
                tmp = Path(tempfile.mkdtemp(prefix="tivirust-dco-mal-", dir=str(self.base_tmp)))
                repo = tmp / "repo"
                repo.mkdir()
                self._git("init", "-q", "-b", "main", cwd=repo)
                self._git("config", "commit.gpgsign", "false", cwd=repo)
                (repo / "a.txt").write_text("a\n", encoding="utf-8")
                self._git("add", "a.txt", cwd=repo)
                msg = tmp / "msg.txt"
                msg.write_text(f"feat: {name}\n\n{trailer}\n", encoding="utf-8")
                self._git("commit", "-q", "--cleanup=verbatim", "-F", str(msg), cwd=repo)
                result = _run_dco(repo, "--head", "HEAD")
                self.assertEqual(result.returncode, 1, msg=self._combined(result))
                self.assertIn("mal formado", result.stderr, msg=name)
                self.assertNotIn("Traceback", result.stderr)

    def test_signoff_solo_en_cuerpo_o_mezclado_con_prosa_falla(self) -> None:
        base = self._signed("feat: base")
        inline = self._commit(
            "docs: explicar la firma\n\nRecuerda que Signed-off-by: "
            f"{SIGNOFF} es obligatorio en cada commit.\n"
        )
        mixed = self._commit(
            "docs: firma mezclada con prosa\n\n"
            f"Texto final del cuerpo.\nSigned-off-by: {SIGNOFF}\n"
        )
        before_prose = self._commit(
            "docs: firma antes de prosa final\n\n"
            f"Signed-off-by: {SIGNOFF}\n\nEste párrafo final no es un trailer.\n"
        )
        result = _run_dco(self.repo, "--base", base, "--head", "HEAD")
        self.assertEqual(result.returncode, 1, msg=self._combined(result))
        for sha in (inline, mixed, before_prose):
            self.assertIn(sha[:12], result.stderr)
        self.assertIn("solo en el cuerpo", result.stderr)
        self.assertEqual(result.stderr.count("motivo:"), 3)

    def test_varios_trailers_validos_y_signoff_en_cualquier_posicion(self) -> None:
        base = self._commit(
            "feat: commit raíz firmado\n\n"
            "Assisted-by: Agente Sintético\n"
            "Co-authored-by: Otra Persona <otra@example.invalid>\n"
            f"Signed-off-by: {SIGNOFF}\n"
        )
        head = self._commit(
            "feat: firma antes de otro trailer\n\n"
            f"Signed-off-by: {SIGNOFF}\n"
            "Refs: #123\n"
        )
        result = _run_dco(self.repo, "--base", base, "--head", head)
        self.assertEqual(result.returncode, 0, msg=self._combined(result))
        self.assertIn("OK: 1 commits sin merge", result.stdout)

    def test_signoff_valido_mas_otro_mal_formado_falla_estricto(self) -> None:
        self._commit(
            "feat: firma duplicada\n\n"
            f"Signed-off-by: {SIGNOFF}\n"
            "Signed-off-by: Dev sin correo\n"
        )
        result = _run_dco(self.repo, "--head", "HEAD")
        self.assertEqual(result.returncode, 1)
        self.assertIn("mal formado", result.stderr)

    def test_commit_apellido_unicode_y_nombre_compuesto_pasan(self) -> None:
        self._commit(
            "feat: unicode\n\nSigned-off-by: José Á. Núñez <jose@example.invalid>\n"
        )
        result = _run_dco(self.repo, "--head", "HEAD")
        self.assertEqual(result.returncode, 0, msg=self._combined(result))

    def test_rango_vacio_pasa(self) -> None:
        head = self._signed("feat: único commit")
        result = _run_dco(self.repo, "--base", head, "--head", head)
        self.assertEqual(result.returncode, 0, msg=self._combined(result))
        self.assertIn("0 commits sin merge", result.stdout)
        self.assertIn("rango vacío", result.stdout)

    def test_merge_commit_sin_firma_se_excluye_por_defecto(self) -> None:
        base = self._signed("feat: base")
        self._git("checkout", "-q", "-b", "feature")
        self._signed("feat: trabajo en rama")
        self._git("checkout", "-q", "main")
        self._signed("feat: trabajo en main")
        merge = self._merge(
            "feature",
            "merge: integrar feature\n\nSigned-off-by: " + SIGNOFF + "\n",
        )
        self.assertEqual(merge, self._git("rev-parse", "HEAD").stdout.strip())

        excluded = _run_dco(self.repo, "--base", base, "--head", "HEAD")
        self.assertEqual(excluded.returncode, 0, msg=self._combined(excluded))
        self.assertIn("2 commits sin merge", excluded.stdout)
        self.assertIn("1 merge commit(s) excluido(s)", excluded.stdout)

        included = _run_dco(self.repo, "--base", base, "--head", "HEAD", "--include-merges")
        self.assertEqual(included.returncode, 0, msg=self._combined(included))
        self.assertIn("3 commits verificados (incluidos merge commits)", included.stdout)

    def test_merge_commit_sin_firma_falla_con_include_merges(self) -> None:
        base = self._signed("feat: base")
        self._git("checkout", "-q", "-b", "feature")
        self._signed("feat: trabajo en rama")
        self._git("checkout", "-q", "main")
        self._signed("feat: trabajo en main")
        merge = self._merge("feature", "merge: integrar feature sin firma\n")

        default = _run_dco(self.repo, "--base", base, "--head", "HEAD")
        self.assertEqual(default.returncode, 0, msg=self._combined(default))

        strict = _run_dco(self.repo, "--base", base, "--head", "HEAD", "--include-merges")
        self.assertEqual(strict.returncode, 1, msg=self._combined(strict))
        self.assertIn(merge[:12], strict.stderr)
        self.assertIn("integrar feature sin firma", strict.stderr)
        self.assertIn("sin trailer Signed-off-by", strict.stderr)

    def test_base_todo_ceros_revisa_todo_el_historial(self) -> None:
        unsigned_root = self._commit("feat: raíz sin firma\n")
        self._signed("feat: commit posterior firmado")
        result = _run_dco(self.repo, "--base", ZERO_SHA, "--head", "HEAD")
        self.assertEqual(result.returncode, 1, msg=self._combined(result))
        self.assertIn(unsigned_root[:12], result.stderr)
        self.assertIn("todo el historial alcanzable desde HEAD", result.stderr)

        clean = Path(tempfile.mkdtemp(prefix="tivirust-dco-zero-", dir=str(self.base_tmp)))
        repo = clean / "repo"
        repo.mkdir()
        self._git("init", "-q", "-b", "main", cwd=repo)
        self._git("config", "commit.gpgsign", "false", cwd=repo)
        (repo / "a.txt").write_text("a\n", encoding="utf-8")
        self._git("add", "a.txt", cwd=repo)
        msg = clean / "msg.txt"
        msg.write_text(f"feat: raíz firmada\n\nSigned-off-by: {SIGNOFF}\n", encoding="utf-8")
        self._git("commit", "-q", "--cleanup=verbatim", "-F", str(msg), cwd=repo)
        ok = _run_dco(repo, "--base", ZERO_SHA, "--head", "HEAD")
        self.assertEqual(ok.returncode, 0, msg=self._combined(ok))
        self.assertIn("1 commits sin merge", ok.stdout)
        self.assertIn("todo el historial alcanzable desde HEAD", ok.stdout)

    def test_sin_base_es_equivalente_a_base_ceros(self) -> None:
        self._signed("feat: commit firmado")
        omitted = _run_dco(self.repo, "--head", "HEAD")
        zeros = _run_dco(self.repo, "--base", ZERO_SHA, "--head", "HEAD")
        self.assertEqual(omitted.returncode, 0, msg=self._combined(omitted))
        self.assertEqual(zeros.returncode, 0, msg=self._combined(zeros))
        self.assertIn("todo el historial alcanzable desde HEAD", omitted.stdout)

    def test_head_por_defecto_es_head(self) -> None:
        base = self._signed("feat: base")
        self._signed("feat: siguiente")
        result = _run_dco(self.repo, "--base", base)
        self.assertEqual(result.returncode, 0, msg=self._combined(result))
        self.assertIn("OK: 1 commits sin merge", result.stdout)

    def test_no_modifica_el_repositorio(self) -> None:
        base = self._signed("feat: base")
        self._signed("feat: siguiente")
        before = self._git("status", "--porcelain").stdout
        head_before = self._git("rev-parse", "HEAD").stdout
        _run_dco(self.repo, "--base", base, "--head", "HEAD")
        self.assertEqual(before, self._git("status", "--porcelain").stdout)
        self.assertEqual(head_before, self._git("rev-parse", "HEAD").stdout)

    def test_repositorio_actual_cumple_dco(self) -> None:
        probe = subprocess.run(
            [GIT, "-C", str(REPO_ROOT), "rev-parse", "--is-inside-work-tree"],
            text=True,
            capture_output=True,
        )
        if probe.returncode != 0 or probe.stdout.strip() != "true":
            self.skipTest("el árbol de tests no está dentro de un repositorio Git")
        shallow = subprocess.run(
            [GIT, "-C", str(REPO_ROOT), "rev-parse", "--is-shallow-repository"],
            text=True,
            capture_output=True,
        )
        if shallow.stdout.strip() == "true":
            self.skipTest("clon superficial: el job DCO usa fetch-depth: 0")
        result = _run_dco(REPO_ROOT, "--head", "HEAD")
        self.assertEqual(result.returncode, 0, msg=self._combined(result))
        self.assertIn("OK:", result.stdout)


if __name__ == "__main__":
    unittest.main()
