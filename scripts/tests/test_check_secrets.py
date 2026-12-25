#!/usr/bin/env python3
"""Tests offline de scripts/check-secrets.py.

Los tokens sintéticos se construyen en tiempo de ejecución concatenando
fragmentos: el código de los tests no contiene ningún token completo y el
escáner debe pasar limpio sobre este mismo fichero y sobre el repositorio.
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
SCRIPT = REPO_ROOT / "scripts" / "check-secrets.py"
GIT = shutil.which("git")


def _run(root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *extra],
        text=True,
        capture_output=True,
        timeout=120,
    )


def _combined(result: subprocess.CompletedProcess[str]) -> str:
    return result.stdout + result.stderr


def _assignment(key: str, value: str, *, quote: str = '"', sep: str = " = ") -> str:
    """Construye una asignación en runtime para no dejar el literal en el test."""
    return f"{key}{sep}{quote}{value}{quote}\n"


# -- tokens sintéticos (nunca completos en el código fuente) ----------------

def _github_token() -> str:
    return "gh" + "p" + "_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"


def _github_pat() -> str:
    return (
        "github"
        + "_pat_"
        + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
        + "_"
        + "Z9y8X7w6V5u4T3s2R1q0P9o8N7m6L5k4J3"
    )


def _gitlab_token() -> str:
    return "gl" + "pat-" + "A1b2C3d4E5f6G7h8I9j0K1"


def _aws_access_key_id() -> str:
    return "AK" + "IA" + "A1B2C3D4E5F6G7H8"


def _aws_secret_value() -> str:
    return "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8S9t0"


def _slack_token() -> str:
    return "xox" + "b-" + "A1b2C3d4E5f6G7h8I9j0"


def _stripe_key() -> str:
    return "sk" + "_live_" + "A1b2C3d4E5f6G7h8"


def _google_api_key() -> str:
    return "AI" + "za" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r"


def _npm_token() -> str:
    return "np" + "m_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"


def _pypi_token() -> str:
    return "py" + "pi-" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8S9t0U1v2"


def _openai_key() -> str:
    return "sk" + "-proj-" + "A1b2C3d4E5f6G7h8I9j0K1l2"


def _telegram_token() -> str:
    return "123" + "456789:" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r"


def _jwt() -> str:
    return (
        "ey"
        + "J"
        + "hbGciOiJIUzI1NiJ9"
        + "."
        + "eyJzdWIiOiIxMjM0NTY3ODkwIn0"
        + "."
        + "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    )


def _private_key_block() -> str:
    return (
        "-----"
        + "BEGIN RSA PRIVATE KEY"
        + "-----\n"
        + "MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7\n"
        + "-----"
        + "END RSA PRIVATE KEY"
        + "-----\n"
    )


class CheckSecretsTests(unittest.TestCase):
    def _tree(self, files: dict[str, str | bytes]) -> Path:
        root = Path(tempfile.mkdtemp(prefix="tivirust-secrets-"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                path.write_bytes(content)
            else:
                path.write_text(content, encoding="utf-8")
        return root

    def _git_repo(self) -> Path:
        if not GIT:
            self.skipTest("git no está disponible")
        repo = Path(tempfile.mkdtemp(prefix="tivirust-secrets-git-"))
        self.addCleanup(shutil.rmtree, repo, ignore_errors=True)
        env = os.environ.copy()
        env.update(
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
            env.pop(key, None)
        self._git_env = env
        self._git(repo, "init", "-q", "-b", "main")
        return repo

    def _git(self, repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [GIT, *args],
            cwd=str(repo),
            env=self._git_env,
            text=True,
            capture_output=True,
            check=check,
        )

    # -- CLI y errores -------------------------------------------------------

    def test_help_sale_cero_y_documenta_limites(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"], text=True, capture_output=True, timeout=60
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("--root", result.stdout)
        self.assertIn("secret-scan: allow", result.stdout)
        self.assertIn("historial de Git", result.stdout)

    def test_raiz_inexistente_o_fichero_devuelve_2(self) -> None:
        missing = Path(tempfile.gettempdir()) / "tivirust-no-existe-7f3a9b"
        result = _run(missing)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

        file_root = self._tree({"nota.txt": "hola\n"}) / "nota.txt"
        result = _run(file_root)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    # -- positivos de contenido ---------------------------------------------

    def test_tokens_conocidos_se_detectan_y_redactan(self) -> None:
        cases = [
            ("private-key", "private-key", _private_key_block()),
            ("github-token", "github-token", "valor: " + _github_token() + "\n"),
            ("github-token-pat", "github-token", "valor: " + _github_pat() + "\n"),
            ("gitlab-token", "gitlab-token", "valor: " + _gitlab_token() + "\n"),
            ("aws-access-key-id", "aws-access-key-id", "valor: " + _aws_access_key_id() + "\n"),
            ("slack-token", "slack-token", "valor: " + _slack_token() + "\n"),
            ("stripe-live-key", "stripe-live-key", "valor: " + _stripe_key() + "\n"),
            ("google-api-key", "google-api-key", "valor: " + _google_api_key() + "\n"),
            ("npm-token", "npm-token", "valor: " + _npm_token() + "\n"),
            ("pypi-token", "pypi-token", "valor: " + _pypi_token() + "\n"),
            ("openai-key", "openai-key", "valor: " + _openai_key() + "\n"),
            ("telegram-bot-token", "telegram-bot-token", "valor: " + _telegram_token() + "\n"),
            ("jwt", "jwt", "valor: " + _jwt() + "\n"),
            (
                "aws-secret-access-key",
                "aws-secret-access-key",
                "aws" + "_secret" + "_access" + "_key = " + _aws_secret_value() + "\n",
            ),
            (
                "bearer",
                "bearer-token",
                "Authorization: Bearer " + "A1b2C3d4E5f6G7h8I9j0K1" + "\n",
            ),
            (
                "basic",
                "basic-auth",
                "Authorization: Basic " + "A1b2C3d4E5f6G7h8I9j0K1==" + "\n",
            ),
            (
                "url-credentials",
                "url-credentials",
                "url = "
                + "https://"
                + "alice"
                + ":"
                + "s3cr3tP4ss"
                + "@"
                + "headend-7f3a.fixture"
                + "/live\n",
            ),
            (
                "generic-secret-assignment",
                "generic-secret-assignment",
                _assignment("pass" + "word", "Tr0ub4dor&3xyz"),
            ),
        ]
        for name, rule, content in cases:
            with self.subTest(case=name):
                root = self._tree({"leak.txt": content})
                result = _run(root)
                self.assertEqual(result.returncode, 1, msg=f"{name}: {_combined(result)}")
                output = _combined(result)
                self.assertIn(f"[{rule}]", output)
                self.assertIn("leak.txt", output)
                # Nunca se imprime el valor completo.
                for secret in (
                    _github_token(),
                    _github_pat(),
                    _gitlab_token(),
                    _aws_access_key_id(),
                    _aws_secret_value(),
                    _slack_token(),
                    _stripe_key(),
                    _google_api_key(),
                    _npm_token(),
                    _pypi_token(),
                    _openai_key(),
                    _telegram_token(),
                    _jwt(),
                    "A1b2C3d4E5f6G7h8I9j0K1",
                    "s3cr3tP4ss",
                    "Tr0ub4dor&3xyz",
                    "MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7",
                ):
                    self.assertNotIn(secret, output, msg=f"{name} filtró un valor")
                self.assertNotIn("Traceback", output)

    def test_github_fine_grained_y_variantes_de_clave_privada(self) -> None:
        root = self._tree(
            {
                "pat.txt": "token: " + _github_pat() + "\n",
                "openssh.txt": "-----" + "BEGIN OPENSSH PRIVATE KEY" + "-----\nabc\n",
                "pgp.txt": "-----" + "BEGIN PGP PRIVATE KEY BLOCK" + "-----\nabc\n",
                "putty.txt": "PuTTY" + "-User-Key-File-3: ssh-rsa\n",
            }
        )
        result = _run(root)
        self.assertEqual(result.returncode, 1, msg=_combined(result))
        output = _combined(result)
        self.assertIn("pat.txt", output)
        self.assertIn("openssh.txt", output)
        self.assertIn("pgp.txt", output)
        self.assertIn("putty.txt", output)
        self.assertIn("[private-key]", output)

    def test_asignaciones_genericas_en_varios_formatos(self) -> None:
        content = (
            _assignment("pass" + "word", "Tr0ub4dor&3xyz", quote="'")
            + _assignment("api" + "_key", "k9F3xQ7mZ2pL8wR4", sep=": ")
            + "TO" + "KEN=" + "9f8a7b6c5d4e3f2a1b0c" + "\n"
        )
        root = self._tree({"config/app.txt": content})
        result = _run(root)
        self.assertEqual(result.returncode, 1, msg=_combined(result))
        output = _combined(result)
        self.assertEqual(output.count("[generic-secret-assignment]"), 3)
        self.assertIn("config/app.txt:1:", output)
        self.assertIn("config/app.txt:2:", output)
        self.assertIn("config/app.txt:3:", output)
        for value in ("Tr0ub4dor&3xyz", "k9F3xQ7mZ2pL8wR4", "9f8a7b6c5d4e3f2a1b0c"):
            self.assertNotIn(value, output)

    def test_placeholders_y_codigo_no_se_marcan(self) -> None:
        content = "".join(
            [
                _assignment("pass" + "word", "changeme"),
                _assignment("pass" + "word", "your-password"),
                _assignment("api" + "_key", "<tu-api-key>"),
                _assignment("to" + "ken", "synthetic-token-ag009"),
                _assignment("to" + "ken", "demo-2"),
                _assignment("sec" + "ret", "example-secret"),
                _assignment("sec" + "ret", "redacted"),
                _assignment("to" + "ken", "REPLACE_ME", quote=""),
                "to" + "ken = os.environ['APP_TOKEN']\n",
                "pass" + "word = get_password()\n",
                "to" + "ken" + " = " + '"' + "..." + '"' + "\n",
                "Con pass" + "phrase: PBKDF2-HMAC-SHA512, 256.000 iteraciones\n",
                "url = https://usuario:clave@proveedor.invalid/lista\n",
                "url = https://user:pass@host.example\n",
                "url = https://alice:s3cr3tP4ss@example.invalid/live\n",
            ]
        )
        root = self._tree({"docs/ejemplo.md": content})
        result = _run(root)
        self.assertEqual(result.returncode, 0, msg=_combined(result))
        self.assertIn("OK:", result.stdout)

    def test_credenciales_con_subcadenas_de_placeholder_se_detectan(self) -> None:
        """Regresión: `user`, `pass`, `secret`, `token` o `test` dentro del valor no lo ocultan."""
        url_user = "https://user" + "123:abc123xyz@" + "iptv-provider.com/live\n"
        url_pass = "https://admin:" + "SecretPass@" + "iptv-provider.com/playlist.m3u\n"
        url_test = "https://admin:" + "MyTestPass99@" + "iptv-provider.com/live\n"
        content = (
            "url = "
            + url_user
            + "url = "
            + url_pass
            + "url = "
            + url_test
            + _assignment("pass" + "word", "Super" + "Secret" + "123!")
            + _assignment("pass" + "word", "My" + "Token" + "Value99")
        )
        root = self._tree({"config/iptv.txt": content})
        result = _run(root)
        self.assertEqual(result.returncode, 1, msg=_combined(result))
        output = _combined(result)
        self.assertEqual(output.count("[url-credentials]"), 3)
        self.assertEqual(output.count("[generic-secret-assignment]"), 2)
        for value in ("abc123xyz", "SecretPass", "MyTestPass99", "SuperSecret123!", "MyTokenValue99"):
            self.assertNotIn(value, output)

    # -- allowlist -----------------------------------------------------------

    def test_allowlist_en_la_misma_linea_omite_el_hallazgo(self) -> None:
        token = _github_token()
        line = (
            "valor: "
            + token
            + "  # secret-scan: allow -- ejemplo sintético documentado\n"
        )
        root = self._tree({"docs/ejemplo.md": line})
        result = _run(root)
        self.assertEqual(result.returncode, 0, msg=_combined(result))
        self.assertNotIn(token, _combined(result))

    def test_allowlist_en_comentario_anterior_omite_la_linea_siguiente(self) -> None:
        token = _github_token()
        content = (
            "# secret-scan: allow -- bloque sintético permitido\n"
            + "valor: "
            + token
            + "\n"
        )
        root = self._tree({"docs/ejemplo.md": content})
        result = _run(root)
        self.assertEqual(result.returncode, 0, msg=_combined(result))

    def test_allowlist_sin_motivo_no_omite(self) -> None:
        token = _github_token()
        root = self._tree({"docs/ejemplo.md": "valor: " + token + "  # secret-scan: allow\n"})
        result = _run(root)
        self.assertEqual(result.returncode, 1, msg=_combined(result))
        self.assertIn("[github-token]", _combined(result))

    def test_allowlist_no_afecta_a_lineas_no_inmediatas(self) -> None:
        token = _github_token()
        content = (
            "# secret-scan: allow -- solo para la línea siguiente\n"
            "\n"
            "valor: "
            + token
            + "\n"
        )
        root = self._tree({"docs/ejemplo.md": content})
        result = _run(root)
        self.assertEqual(result.returncode, 1, msg=_combined(result))

    def test_mencion_en_prosa_no_actua_como_allowlist(self) -> None:
        token = _github_token()
        content = (
            "Explicación: secret-scan: allow -- no es un comentario\n"
            "valor: "
            + token
            + "\n"
        )
        root = self._tree({"docs/ejemplo.md": content})
        result = _run(root)
        self.assertEqual(result.returncode, 1, msg=_combined(result))

    # -- nombres sensibles, exclusiones y binarios ---------------------------

    def test_nombres_sensibles_se_detectan_y_los_ejemplos_no(self) -> None:
        root = self._tree(
            {
                ".env": "TOKEN=x\n",
                ".env.example": "TOKEN=changeme\n",
                ".env.local": "TOKEN=x\n",
                "id_rsa": "material sintético\n",
                "id_rsa.pub": "ssh-ed25519 AAAA comentario\n",
                "certs/server.pem": "-----" + "BEGIN CERTIFICATE" + "-----\n",
                "config/secrets.json": '{"placeholder": true}\n',
                "spikes/persistence/src/secrets.rs": "pub fn ejemplo() {}\n",
                "src/credentials.rs": "pub fn ejemplo() {}\n",
                "credentials": "sintético\n",
                "notas.txt": "hola\n",
            }
        )
        result = _run(root)
        self.assertEqual(result.returncode, 1, msg=_combined(result))
        output = _combined(result)
        for flagged in (".env:", ".env.local:", "id_rsa:", "certs/server.pem:", "config/secrets.json:", "credentials:"):
            self.assertIn(flagged, output, msg=flagged)
        self.assertEqual(output.count("[sensitive-filename]"), 6)
        self.assertNotIn(".env.example", output)
        self.assertNotIn("id_rsa.pub", output)
        self.assertNotIn("notas.txt", output)
        self.assertNotIn("secrets.rs", output)
        self.assertNotIn("credentials.rs", output)

    def test_directorios_excluidos_binarios_y_ficheros_grandes(self) -> None:
        token = _github_token()
        files: dict[str, str | bytes] = {
            "target/leak.txt": token + "\n",
            "local/leak.txt": token + "\n",
            "node_modules/leak.txt": token + "\n",
            "build/leak.txt": token + "\n",
            ".gradle/leak.txt": token + "\n",
            "fixtures-private/leak.txt": token + "\n",
            "dist/leak.txt": token + "\n",
            "out/leak.txt": token + "\n",
            "data.bin": b"\x00" + token.encode() + b"\n",
            "grande.txt": token + "\n" + ("x" * (2 * 1024 * 1024 + 16)),
            "normal.txt": "hola mundo\n",
        }
        root = self._tree(files)
        result = _run(root)
        self.assertEqual(result.returncode, 0, msg=_combined(result))
        self.assertIn("OK:", result.stdout)
        self.assertIn("binario(s)", result.stdout)
        self.assertIn("fichero(s) grande(s)", result.stdout)

    def test_ficheros_ignorados_no_se_escanean_y_los_nuevos_si(self) -> None:
        repo = self._git_repo()
        token = _github_token()
        (repo / ".gitignore").write_text("ignored.txt\n.env\ntarget/\n", encoding="utf-8")
        (repo / ".env").write_text("TOKEN=x\n", encoding="utf-8")
        (repo / "ignored.txt").write_text("valor: " + token + "\n", encoding="utf-8")
        (repo / "nuevo.txt").write_text("valor: " + token + "\n", encoding="utf-8")
        (repo / "target").mkdir()
        (repo / "target" / "leak.txt").write_text("valor: " + token + "\n", encoding="utf-8")
        self._git(repo, "add", "-f", ".env", ".gitignore", "target/leak.txt")

        result = _run(repo)
        self.assertEqual(result.returncode, 1, msg=_combined(result))
        output = _combined(result)
        self.assertIn("[sensitive-filename]", output)
        self.assertIn(".env", output)
        self.assertIn("nuevo.txt", output)
        self.assertEqual(output.count("[github-token]"), 1)
        self.assertNotIn("ignored.txt", output)
        self.assertNotIn("target/leak.txt", output)

    def test_ficheros_seguimiento_versionado_y_token_positivo(self) -> None:
        repo = self._git_repo()
        token = _github_token()
        (repo / "seguido.txt").write_text("valor: " + token + "\n", encoding="utf-8")
        self._git(repo, "add", "seguido.txt")
        result = _run(repo)
        self.assertEqual(result.returncode, 1, msg=_combined(result))
        self.assertIn("seguido.txt", _combined(result))
        self.assertIn("[github-token]", _combined(result))

    # -- determinismo, repo real y propios tests -----------------------------

    def test_salida_determinista(self) -> None:
        token = _github_token()
        root = self._tree(
            {
                ".env": "TOKEN=x\n",
                "a.txt": "valor: " + token + "\n",
                "b.txt": "pass" + "word = " + '"' + "Tr0ub4dor&3xyz" + '"' + "\n",
            }
        )
        first = _run(root)
        second = _run(root)
        self.assertEqual(first.returncode, 1)
        self.assertEqual(first.returncode, second.returncode)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(first.stderr, second.stderr)

    def test_repositorio_actual_pasa_limpio(self) -> None:
        result = _run(REPO_ROOT)
        self.assertEqual(result.returncode, 0, msg=_combined(result))
        self.assertIn("OK:", result.stdout)

    def test_scripts_y_tests_propios_pasan_limpios(self) -> None:
        result = _run(REPO_ROOT / "scripts")
        self.assertEqual(result.returncode, 0, msg=_combined(result))
        self.assertIn("OK:", result.stdout)


if __name__ == "__main__":
    unittest.main()
