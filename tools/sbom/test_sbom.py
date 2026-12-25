#!/usr/bin/env python3
"""Unit tests for the reproducible TiviRust workspace SBOM tooling.

Run from the repository root with:
    python3 -m unittest discover -s tools/sbom -p 'test_*.py'

Only the Python standard library is used; no network access, package
installation, real user data or external Cargo subprocess is involved.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import generate_sbom  # noqa: E402
import mini_toml  # noqa: E402
import sbom_lib  # noqa: E402
import validate_sbom  # noqa: E402

ROOT = TOOLS_DIR.parents[1]
ARTIFACT = ROOT / sbom_lib.DEFAULT_ARTIFACT_RELPATH
GENERATOR_SCRIPT = TOOLS_DIR / "generate_sbom.py"
VALIDATOR_SCRIPT = TOOLS_DIR / "validate_sbom.py"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_cli(argv: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        argv,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


def _quiet_main(function, argv: list[str]) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = function(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class SbomGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.inputs = sbom_lib.load_workspace(ROOT)
        cls.bom = sbom_lib.assemble_bom(cls.inputs)
        cls.canonical = sbom_lib.serialize_bom(cls.bom)
        cls.bom_properties = {
            item["name"]: item["value"]
            for item in cls.bom["metadata"]["properties"]
        }
        cls.components_by_name = {
            item["name"]: item for item in cls.bom["components"]
        }

    def test_versioned_artifact_matches_generated_bytes(self) -> None:
        self.assertTrue(ARTIFACT.is_file(), f"missing artifact: {ARTIFACT}")
        self.assertEqual(ARTIFACT.read_bytes(), self.canonical)
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            hashlib.sha256(self.canonical).hexdigest(),
        )

    def test_two_consecutive_generations_are_byte_identical(self) -> None:
        first = sbom_lib.build_sbom(ROOT)
        second = sbom_lib.build_sbom(ROOT)
        self.assertEqual(first, second)
        self.assertEqual(
            sbom_lib.serialize_bom(first),
            sbom_lib.serialize_bom(second),
        )
        self.assertEqual(first["serialNumber"], second["serialNumber"])
        self.assertEqual(first["serialNumber"], self.bom["serialNumber"])
        self.assertRegex(first["serialNumber"], sbom_lib.SERIAL_RE)
        self.assertEqual(uuid.UUID(first["serialNumber"].split(":")[-1]).version, 5)

    def test_artifact_contains_no_timestamp_head_or_local_path(self) -> None:
        rendered = self.canonical.decode("utf-8")
        self.assertNotIn(str(ROOT), rendered)
        self.assertNotIn("timestamp", rendered.casefold())
        self.assertNotIn("commit", rendered.casefold())
        self.assertNotIn("/Users/", rendered)
        self.assertNotIn("/home/", rendered)
        self.assertFalse(rendered.startswith("/"))

    def test_expected_components_licenses_purls_and_edges(self) -> None:
        names = [item["name"] for item in self.bom["components"]]
        self.assertEqual(names, ["tivirust-core", "tivirust-m3u"])
        for name in names:
            component = self.components_by_name[name]
            self.assertEqual(component["type"], "library")
            self.assertEqual(component["version"], "0.1.0")
            self.assertEqual(
                component["purl"], f"pkg:cargo/{name}@0.1.0"
            )
            self.assertEqual(component["bom-ref"], component["purl"])
            self.assertEqual(
                component["licenses"], [{"expression": "GPL-3.0-or-later"}]
            )
        core_ref = "pkg:cargo/tivirust-core@0.1.0"
        m3u_ref = "pkg:cargo/tivirust-m3u@0.1.0"
        self.assertEqual(
            self.bom["dependencies"],
            [
                {"ref": core_ref, "dependsOn": []},
                {"ref": m3u_ref, "dependsOn": [core_ref]},
            ],
        )

    def test_metadata_root_tool_and_profile(self) -> None:
        metadata = self.bom["metadata"]
        root = metadata["component"]
        self.assertEqual(root["type"], "application")
        self.assertEqual(root["bom-ref"], "workspace:tivirust")
        self.assertEqual(root["name"], "tivirust-workspace")
        self.assertEqual(root["version"], "0.1.0")
        self.assertEqual(
            root["licenses"], [{"expression": "GPL-3.0-or-later"}]
        )
        tools = metadata["tools"]["components"]
        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0]["name"], "tivirust-sbom-generator")
        self.assertEqual(tools[0]["version"], "0.1.0")
        self.assertEqual(tools[0]["type"], "application")
        self.assertEqual(
            self.bom_properties["tivirust:sbom:profile"],
            "tivirust-cdx-1.5-subset-v1",
        )
        self.assertEqual(self.bom["bomFormat"], "CycloneDX")
        self.assertEqual(self.bom["specVersion"], "1.5")
        self.assertEqual(self.bom["version"], 1)

    def test_evidence_hashes_and_relative_manifest_paths(self) -> None:
        self.assertEqual(
            self.bom_properties["tivirust:sbom:input:cargo-lock:sha256"],
            _sha256_file(ROOT / "Cargo.lock"),
        )
        self.assertEqual(
            self.bom_properties["tivirust:sbom:input:cargo-toml:sha256"],
            _sha256_file(ROOT / "Cargo.toml"),
        )
        for name, component in self.components_by_name.items():
            props = {item["name"]: item["value"] for item in component["properties"]}
            relative = props["tivirust:sbom:input:crate-cargo-toml:path"]
            self.assertEqual(relative, f"crates/{name}/Cargo.toml")
            self.assertFalse(relative.startswith("/"))
            self.assertNotIn("..", relative.split("/"))
            self.assertEqual(
                props["tivirust:sbom:input:crate-cargo-toml:sha256"],
                _sha256_file(ROOT / relative),
            )

    def test_validate_accepts_versioned_artifact(self) -> None:
        errors, stats = validate_sbom.run_validation(ROOT, ARTIFACT, check=True)
        self.assertEqual(errors, [])
        self.assertEqual(stats["components"], 2)
        self.assertEqual(stats["edges"], 1)
        self.assertEqual(
            stats["sha256"], hashlib.sha256(ARTIFACT.read_bytes()).hexdigest()
        )

    def test_cli_check_commands_succeed(self) -> None:
        generate = _run_cli(
            [sys.executable, str(GENERATOR_SCRIPT), "--check"]
        )
        self.assertEqual(generate.returncode, 0, generate.stderr)
        self.assertIn("OK: SBOM is up to date", generate.stdout)
        validate = _run_cli(
            [sys.executable, str(VALIDATOR_SCRIPT), "--check"]
        )
        self.assertEqual(validate.returncode, 0, validate.stderr)
        self.assertIn("OK: SBOM validation passed", validate.stdout)


class LockfileParserTests(unittest.TestCase):
    def test_current_cargo_lock(self) -> None:
        parsed = sbom_lib.parse_cargo_lock(
            (ROOT / "Cargo.lock").read_text(encoding="utf-8")
        )
        self.assertEqual(parsed["version"], 4)
        self.assertEqual(
            [(p["name"], p["version"]) for p in parsed["packages"]],
            [("tivirust-core", "0.1.0"), ("tivirust-m3u", "0.1.0")],
        )
        by_name = {p["name"]: p for p in parsed["packages"]}
        self.assertEqual(by_name["tivirust-core"]["dependencies"], [])
        self.assertEqual(by_name["tivirust-m3u"]["dependencies"], ["tivirust-core"])

    def test_parser_handles_comments_multiline_arrays_and_fields(self) -> None:
        text = "\n".join(
            [
                "# generated file",
                "version = 4",
                "",
                "[[package]]",
                'name = "alpha"  # inline comment',
                'version = "1.0.0"',
                "",
                "[[package]]",
                'name = "beta"',
                'version = "2.0.0"',
                'source = "registry+https://example.invalid/index"',
                'checksum = "abc123"',
                "dependencies = [",
                ' "alpha",',
                ' "gamma 3.0.0 (registry+https://example.invalid/index)",',
                "]",
                "",
            ]
        )
        parsed = sbom_lib.parse_cargo_lock(text)
        self.assertEqual(parsed["version"], 4)
        self.assertEqual([p["name"] for p in parsed["packages"]], ["alpha", "beta"])
        beta = parsed["packages"][1]
        self.assertEqual(beta["source"], "registry+https://example.invalid/index")
        self.assertEqual(beta["checksum"], "abc123")
        self.assertEqual(
            beta["dependencies"],
            ["alpha", "gamma 3.0.0 (registry+https://example.invalid/index)"],
        )

    def test_parser_rejects_unsupported_or_malformed_input(self) -> None:
        bad_inputs = {
            "empty": "",
            "missing version": '[[package]]\nname = "alpha"\nversion = "1.0.0"\n',
            "unsupported lock version": "version = 9\n[[package]]\n"
            'name = "alpha"\nversion = "1.0.0"\n',
            "unsupported table": '[metadata]\nname = "alpha"\n',
            "unsupported key": 'version = 4\n[[package]]\nname = "alpha"\n'
            'version = "1.0.0"\nunknown = "x"\n',
            "duplicate key": 'version = 4\n[[package]]\nname = "alpha"\n'
            'name = "beta"\nversion = "1.0.0"\n',
            "unterminated array": 'version = 4\n[[package]]\nname = "alpha"\n'
            'version = "1.0.0"\ndependencies = [\n"beta",\n',
            "non-string dependency": 'version = 4\n[[package]]\nname = "alpha"\n'
            'version = "1.0.0"\ndependencies = [1]\n',
            "missing version field": 'version = 4\n[[package]]\nname = "alpha"\n',
            "unknown top-level key": 'version = 4\nfoo = "bar"\n',
        }
        for label, text in bad_inputs.items():
            with self.subTest(label=label):
                with self.assertRaises(sbom_lib.SbomError):
                    sbom_lib.parse_cargo_lock(text)

    def test_resolve_workspace_graph_accepts_matching_lock(self) -> None:
        packages = [
            {"name": "tivirust-core", "version": "0.1.0", "dependencies": []},
            {
                "name": "tivirust-m3u",
                "version": "0.1.0",
                "dependencies": ["tivirust-core"],
            },
        ]
        edges = sbom_lib.resolve_workspace_graph(
            packages, {"tivirust-core": "0.1.0", "tivirust-m3u": "0.1.0"}
        )
        self.assertEqual(
            edges,
            {"tivirust-core": (), "tivirust-m3u": ("tivirust-core",)},
        )

    def test_resolve_workspace_graph_rejects_external_and_mismatches(self) -> None:
        versions = {"tivirust-core": "0.1.0", "tivirust-m3u": "0.1.0"}
        base = [
            {"name": "tivirust-core", "version": "0.1.0", "dependencies": []},
            {
                "name": "tivirust-m3u",
                "version": "0.1.0",
                "dependencies": ["tivirust-core"],
            },
        ]
        external = copy.deepcopy(base) + [
            {
                "name": "serde",
                "version": "1.0.0",
                "source": "registry+https://example.invalid/index",
                "dependencies": [],
            }
        ]
        with self.assertRaises(sbom_lib.SbomError) as context:
            sbom_lib.resolve_workspace_graph(external, versions)
        self.assertIn("serde", str(context.exception))
        self.assertIn("not workspace members", str(context.exception))

        wrong_version = copy.deepcopy(base)
        wrong_version[1]["version"] = "0.2.0"
        with self.assertRaises(sbom_lib.SbomError):
            sbom_lib.resolve_workspace_graph(wrong_version, versions)

        missing_member = [copy.deepcopy(base[0])]
        with self.assertRaises(sbom_lib.SbomError) as context:
            sbom_lib.resolve_workspace_graph(missing_member, versions)
        self.assertIn("missing workspace package", str(context.exception))

        dangling = copy.deepcopy(base)
        dangling[1]["dependencies"] = ["ghost"]
        with self.assertRaises(sbom_lib.SbomError):
            sbom_lib.resolve_workspace_graph(dangling, versions)


class MiniTomlTests(unittest.TestCase):
    def test_current_manifests_parse(self) -> None:
        root_data = mini_toml.parse_toml_subset(
            (ROOT / "Cargo.toml").read_text(encoding="utf-8"), "Cargo.toml"
        )
        self.assertEqual(
            root_data["workspace"]["members"],
            ["crates/tivirust-core", "crates/tivirust-m3u"],
        )
        core = mini_toml.parse_toml_subset(
            (ROOT / "crates/tivirust-core/Cargo.toml").read_text(encoding="utf-8"),
            "crates/tivirust-core/Cargo.toml",
        )
        self.assertEqual(core["package"]["name"], "tivirust-core")
        self.assertEqual(core["package"]["version"], {"workspace": True})
        self.assertEqual(
            core["package"]["description"],
            "I/O-free domain types shared by the TiviRust IPTV player.",
        )
        m3u = mini_toml.parse_toml_subset(
            (ROOT / "crates/tivirust-m3u/Cargo.toml").read_text(encoding="utf-8"),
            "crates/tivirust-m3u/Cargo.toml",
        )
        self.assertEqual(m3u["dependencies"]["tivirust-core"], {"workspace": True})

    def test_supported_constructs(self) -> None:
        text = "\n".join(
            [
                "# top comment",
                'title = "demo \\"quoted\\" value"',
                "literal = 'raw # not a comment'",
                "enabled = true",
                "disabled = false",
                "count = 42",
                "",
                "[table]",
                'plain = "value" # trailing comment',
                'nested.key = "dotted"',
                "",
                "[table.inline]",
                'spec = { path = "../foo", version = "1.2.3", features = ["a", "b"] }',
                "members = [",
                '  "one", # comment in array',
                "  'two',",
                "]",
                "",
                "[[bin]]",
                'name = "first"',
                "[[bin]]",
                'name = "second"',
                "",
                '["quoted key"]',
                "value = 1",
                "",
            ]
        )
        data = mini_toml.parse_toml_subset(text, "synthetic.toml")
        self.assertEqual(data["title"], 'demo "quoted" value')
        self.assertEqual(data["literal"], "raw # not a comment")
        self.assertIs(data["enabled"], True)
        self.assertIs(data["disabled"], False)
        self.assertEqual(data["count"], 42)
        self.assertEqual(data["table"]["plain"], "value")
        self.assertEqual(data["table"]["nested"], {"key": "dotted"})
        self.assertEqual(
            data["table"]["inline"]["spec"],
            {"path": "../foo", "version": "1.2.3", "features": ["a", "b"]},
        )
        self.assertEqual(data["table"]["inline"]["members"], ["one", "two"])
        self.assertEqual(data["bin"], [{"name": "first"}, {"name": "second"}])
        self.assertEqual(data["quoted key"], {"value": 1})

    def test_rejects_unsupported_and_malformed_toml(self) -> None:
        bad_inputs = {
            "unterminated string": 'key = "value\n',
            "unterminated literal": "key = 'value\n",
            "unterminated array": 'key = [\n  "a",\n',
            "unterminated inline table": 'key = { path = "x"\n',
            "missing equals": 'key "value"\n',
            "missing value": "key =\n",
            "trailing garbage": 'key = "value" trailing\n',
            "duplicate key": 'key = "a"\nkey = "b"\n',
            "duplicate table": "[a]\nx = 1\n[a]\ny = 2\n",
            "multiline basic string": 'key = """line\n"""\n',
            "multiline literal string": "key = '''line\n'''\n",
            "float value": "key = 1.5\n",
            "bad escape": 'key = "\\q"\n',
            "newline in string": 'key = "a\nb"\n',
            "bad table header": "[a\n",
            "array of tables conflict": "a = 1\n[[a]]\nx = 2\n",
            "unsupported value": "key = @nope\n",
        }
        for label, text in bad_inputs.items():
            with self.subTest(label=label):
                with self.assertRaises(mini_toml.TomlSubsetError):
                    mini_toml.parse_toml_subset(text, "synthetic.toml")


class WorkspaceLoadingTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = Path(self._tmp.name)

    def _base_files(self) -> dict[str, str]:
        return {
            "Cargo.toml": (
                "[workspace]\n"
                'members = ["crates/alpha", "crates/beta"]\n'
                'resolver = "3"\n'
                "\n"
                "[workspace.package]\n"
                'version = "0.2.0"\n'
                'license = "GPL-3.0-or-later"\n'
                "\n"
                "[workspace.dependencies]\n"
                'alpha = { path = "crates/alpha", version = "0.2.0" }\n'
            ),
            "crates/alpha/Cargo.toml": (
                "[package]\n"
                'name = "alpha"\n'
                "version.workspace = true\n"
                "license.workspace = true\n"
                'description = "Synthetic alpha crate."\n'
                "publish = false\n"
            ),
            "crates/beta/Cargo.toml": (
                "[package]\n"
                'name = "beta"\n'
                "version.workspace = true\n"
                "license.workspace = true\n"
                "publish = false\n"
                "\n"
                "[dependencies]\n"
                "alpha.workspace = true\n"
            ),
            "Cargo.lock": (
                "version = 4\n"
                "\n"
                "[[package]]\n"
                'name = "alpha"\n'
                'version = "0.2.0"\n'
                "\n"
                "[[package]]\n"
                'name = "beta"\n'
                'version = "0.2.0"\n'
                "dependencies = [\n"
                ' "alpha",\n'
                "]\n"
            ),
        }

    def _write_workspace(self, files: dict[str, str], name: str = "workspace") -> Path:
        root = self.tmpdir / name
        for relative, content in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return root

    def _load_files(self, files: dict[str, str], name: str) -> object:
        root = self._write_workspace(files, name)
        return sbom_lib.load_workspace(root)

    def test_loads_synthetic_workspace_and_validates_generated_bom(self) -> None:
        root = self._write_workspace(self._base_files())
        lock_before = (root / "Cargo.lock").read_bytes()
        inputs = sbom_lib.load_workspace(root)
        self.assertEqual([item.name for item in inputs.components], ["alpha", "beta"])
        alpha, beta = inputs.components
        self.assertEqual(alpha.version, "0.2.0")
        self.assertEqual(beta.version, "0.2.0")
        self.assertEqual(alpha.license, "GPL-3.0-or-later")
        self.assertEqual(alpha.description, "Synthetic alpha crate.")
        self.assertEqual(beta.description, "")
        self.assertEqual(alpha.dependencies, ())
        self.assertEqual(beta.dependencies, ("alpha",))
        self.assertEqual(alpha.manifest_path, "crates/alpha/Cargo.toml")
        self.assertEqual(
            alpha.manifest_sha256,
            _sha256_file(root / "crates/alpha/Cargo.toml"),
        )
        self.assertEqual(beta.manifest_sha256, _sha256_file(root / "crates/beta/Cargo.toml"))
        self.assertEqual(inputs.lock_sha256, _sha256_file(root / "Cargo.lock"))
        self.assertEqual(
            inputs.root_manifest_sha256, _sha256_file(root / "Cargo.toml")
        )
        self.assertEqual((root / "Cargo.lock").read_bytes(), lock_before)

        bom = sbom_lib.assemble_bom(inputs)
        self.assertEqual(bom["metadata"]["component"]["version"], "0.2.0")
        self.assertNotIn("description", bom["components"][1])
        rendered = sbom_lib.serialize_bom(bom)
        self.assertNotIn(str(root).encode(), rendered)
        self.assertEqual(rendered, sbom_lib.serialize_bom(sbom_lib.build_sbom(root)))

        artifact = root / "synthetic-sbom.cdx.json"
        artifact.write_bytes(rendered)
        errors, stats = validate_sbom.run_validation(root, artifact, check=True)
        self.assertEqual(errors, [])
        self.assertEqual(stats["components"], 2)
        self.assertEqual(stats["edges"], 1)

    def test_inline_path_and_renamed_dependencies(self) -> None:
        files = self._base_files()
        files["crates/beta/Cargo.toml"] = (
            "[package]\n"
            'name = "beta"\n'
            "version.workspace = true\n"
            "license.workspace = true\n"
            "\n"
            "[dependencies]\n"
            'alpha_alias = { package = "alpha", path = "../alpha", version = "0.2.0" }\n'
        )
        inputs = self._load_files(files, "renamed-dep")
        self.assertEqual(inputs.components[1].dependencies, ("alpha",))

    def test_manifest_dependency_errors_fail_closed(self) -> None:
        base_beta = self._base_files()["crates/beta/Cargo.toml"]
        cases = {
            "external-string": (
                base_beta + 'serde = "1.0"\n',
                ("external", "serde"),
            ),
            "external-inline": (
                base_beta + 'serde = { version = "1.0" }\n',
                ("external", "serde"),
            ),
            "unknown-workspace-dep": (
                base_beta + "ghost.workspace = true\n",
                ("[workspace.dependencies]", "ghost"),
            ),
            "path-outside-workspace": (
                base_beta + 'ghost = { path = "../ghost" }\n',
                ("does not resolve to a workspace member", "ghost"),
            ),
            "dev-dependencies": (
                base_beta + '[dev-dependencies]\nalpha = { path = "../alpha" }\n',
                ("[dev-dependencies]",),
            ),
            "target-dependencies": (
                base_beta
                + "[target.'cfg(unix)'.dependencies]\n"
                + 'alpha = { path = "../alpha" }\n',
                ("[target.*]",),
            ),
        }
        for label, (beta_manifest, fragments) in cases.items():
            with self.subTest(label=label):
                files = self._base_files()
                files["crates/beta/Cargo.toml"] = beta_manifest
                with self.assertRaises(sbom_lib.SbomError) as context:
                    self._load_files(files, f"dep-{label}")
                message = str(context.exception)
                for fragment in fragments:
                    self.assertIn(fragment, message)

    def test_unused_external_workspace_dependency_fails_closed(self) -> None:
        files = self._base_files()
        files["Cargo.toml"] = files["Cargo.toml"] + 'serde = "1.0"\n'
        with self.assertRaises(sbom_lib.SbomError) as context:
            self._load_files(files, "unused-workspace-dep")
        message = str(context.exception)
        self.assertIn("serde", message)
        self.assertIn("external", message)

    def test_lockfile_mismatches_fail_closed(self) -> None:
        base_lock = self._base_files()["Cargo.lock"]
        cases = {
            "external-package": (
                base_lock
                + "\n[[package]]\n"
                + 'name = "serde"\n'
                + 'version = "1.0.0"\n'
                + 'source = "registry+https://example.invalid/index"\n',
                ("not workspace members", "serde"),
            ),
            "edge-mismatch": (
                base_lock.replace(' "alpha",\n', ""),
                ("do not match workspace manifests",),
            ),
            "version-mismatch": (
                base_lock.replace(
                    'name = "beta"\nversion = "0.2.0"',
                    'name = "beta"\nversion = "0.3.0"',
                ),
                ("does not match the manifest version",),
            ),
            "missing-member": (
                base_lock.replace(
                    '[[package]]\nname = "alpha"\nversion = "0.2.0"\n\n', ""
                ),
                ("missing workspace package", "alpha"),
            ),
        }
        for label, (lock_text, fragments) in cases.items():
            with self.subTest(label=label):
                files = self._base_files()
                files["Cargo.lock"] = lock_text
                with self.assertRaises(sbom_lib.SbomError) as context:
                    self._load_files(files, f"lock-{label}")
                message = str(context.exception)
                for fragment in fragments:
                    self.assertIn(fragment, message)

    def test_manifest_structure_errors_fail_closed(self) -> None:
        cases = {
            "missing-license": (
                {
                    "crates/beta/Cargo.toml": self._base_files()[
                        "crates/beta/Cargo.toml"
                    ].replace("license.workspace = true\n", "")
                },
                ("license",),
            ),
            "missing-version": (
                {
                    "crates/beta/Cargo.toml": self._base_files()[
                        "crates/beta/Cargo.toml"
                    ].replace("version.workspace = true\n", "")
                },
                ("version",),
            ),
            "root-package": (
                {
                    "Cargo.toml": self._base_files()["Cargo.toml"]
                    + '\n[package]\nname = "root"\nversion = "0.1.0"\n'
                },
                ("root [package]",),
            ),
            "member-glob": (
                {
                    "Cargo.toml": self._base_files()["Cargo.toml"].replace(
                        '["crates/alpha", "crates/beta"]', '["crates/*"]'
                    )
                },
                ("pattern",),
            ),
            "missing-member-manifest": (
                {
                    "Cargo.toml": self._base_files()["Cargo.toml"].replace(
                        '["crates/alpha", "crates/beta"]',
                        '["crates/alpha", "crates/beta", "crates/gamma"]',
                    )
                },
                ("has no Cargo.toml",),
            ),
            "malformed-manifest": (
                {
                    "crates/beta/Cargo.toml": (
                        '[package]\nname = "beta"\nversion = "0.2.0"\n'
                        'license = "GPL-3.0-or-later"\n'
                        "[dependencies\n"
                    )
                },
                ("crates/beta/Cargo.toml",),
            ),
            "no-workspace-table": (
                {"Cargo.toml": 'root_key = "value"\n'},
                ("no [workspace] table",),
            ),
        }
        for label, (replacements, fragments) in cases.items():
            with self.subTest(label=label):
                files = self._base_files()
                files.update(replacements)
                with self.assertRaises(sbom_lib.SbomError) as context:
                    self._load_files(files, f"manifest-{label}")
                message = str(context.exception)
                for fragment in fragments:
                    self.assertIn(fragment, message)

    def test_missing_lockfile_and_mixed_licenses_fail_closed(self) -> None:
        files = self._base_files()
        root = self._write_workspace(files, "no-lock")
        (root / "Cargo.lock").unlink()
        with self.assertRaises(sbom_lib.SbomError) as context:
            sbom_lib.load_workspace(root)
        self.assertIn("missing lockfile", str(context.exception))

        mixed_files = self._base_files()
        mixed_files["crates/beta/Cargo.toml"] = mixed_files[
            "crates/beta/Cargo.toml"
        ].replace("license.workspace = true", 'license = "MIT"')
        mixed_root = self._write_workspace(mixed_files, "mixed-licenses")
        with self.assertRaises(sbom_lib.SbomError) as context:
            sbom_lib.build_sbom(mixed_root)
        self.assertIn("single shared license expression", str(context.exception))


class ValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bom = sbom_lib.build_sbom(ROOT)

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = Path(self._tmp.name)

    def _write_json(self, name: str, payload: object) -> Path:
        path = self.tmpdir / name
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return path

    def _assert_tamper_rejected(
        self, mutator, expected_fragment: str | None = None
    ) -> list[str]:
        tampered = copy.deepcopy(self.bom)
        mutator(tampered)
        path = self._write_json("tampered.cdx.json", tampered)
        errors, _ = validate_sbom.run_validation(ROOT, path, check=False)
        self.assertTrue(errors, "tampered artifact unexpectedly passed validation")
        if expected_fragment is not None:
            joined = "\n".join(errors)
            self.assertIn(expected_fragment, joined)
        return errors

    def test_valid_artifact_passes_without_check(self) -> None:
        errors, stats = validate_sbom.run_validation(ROOT, ARTIFACT, check=False)
        self.assertEqual(errors, [])
        self.assertEqual(stats["components"], 2)
        self.assertEqual(stats["edges"], 1)

    def test_timestamps_are_rejected(self) -> None:
        self._assert_tamper_rejected(
            lambda bom: bom.__setitem__("timestamp", "2026-01-01T00:00:00Z"),
            "timestamp",
        )
        self._assert_tamper_rejected(
            lambda bom: bom["metadata"].__setitem__(
                "timestamp", "2026-01-01T00:00:00Z"
            ),
            "unexpected key",
        )

    def test_vcs_metadata_is_rejected(self) -> None:
        self._assert_tamper_rejected(
            lambda bom: bom["metadata"].__setitem__("commit", "deadbeef"),
            "commit",
        )
        self._assert_tamper_rejected(
            lambda bom: bom.__setitem__("gitHead", "deadbeef"),
            "gitHead",
        )

    def test_wrong_license_is_rejected(self) -> None:
        def mutate(bom: dict) -> None:
            bom["components"][0]["licenses"] = [{"expression": "MIT"}]

        errors = self._assert_tamper_rejected(mutate)
        self.assertTrue(
            any("SPDX license expression" in error for error in errors), errors
        )

    def test_component_and_version_tampering_is_rejected(self) -> None:
        self._assert_tamper_rejected(
            lambda bom: bom.__setitem__("version", 2),
            "top-level.version",
        )
        self._assert_tamper_rejected(
            lambda bom: bom["components"].pop(0),
            "missing expected component",
        )

        def add_component(bom: dict) -> None:
            extra = copy.deepcopy(bom["components"][0])
            extra["name"] = "tivirust-evil"
            extra["bom-ref"] = "pkg:cargo/tivirust-evil@0.1.0"
            extra["purl"] = "pkg:cargo/tivirust-evil@0.1.0"
            bom["components"].append(extra)

        self._assert_tamper_rejected(add_component, "unexpected component")

        def wrong_purl(bom: dict) -> None:
            bom["components"][1]["purl"] = "pkg:cargo/other@0.1.0"

        self._assert_tamper_rejected(wrong_purl, "purl")

    def test_wrong_evidence_hash_is_rejected(self) -> None:
        def mutate(bom: dict) -> None:
            for item in bom["metadata"]["properties"]:
                if item["name"] == "tivirust:sbom:input:cargo-lock:sha256":
                    item["value"] = "0" * 64

        self._assert_tamper_rejected(mutate, "unexpected value")

        def mutate_manifest(bom: dict) -> None:
            for item in bom["components"][0]["properties"]:
                if item["name"] == "tivirust:sbom:input:crate-cargo-toml:sha256":
                    item["value"] = "f" * 64

        self._assert_tamper_rejected(mutate_manifest, "unexpected value")

    def test_local_absolute_path_is_rejected(self) -> None:
        def mutate(bom: dict) -> None:
            bom["components"][0]["description"] = "Leaked manifest under /tmp/sbom-leak"

        errors = self._assert_tamper_rejected(mutate)
        self.assertTrue(
            any("local absolute path" in error for error in errors), errors
        )

        def mutate_property(bom: dict) -> None:
            bom["components"][0]["properties"][0]["value"] = (
                "crates/../private/Cargo.toml"
            )

        self._assert_tamper_rejected(mutate_property)

    def test_serial_number_must_be_deterministic_uuidv5(self) -> None:
        self._assert_tamper_rejected(
            lambda bom: bom.__setitem__(
                "serialNumber", "urn:uuid:00000000-0000-5000-8000-000000000000"
            ),
            "serialNumber",
        )
        self._assert_tamper_rejected(
            lambda bom: bom.__setitem__("serialNumber", "urn:uuid:not-a-uuid"),
            "serialNumber",
        )

    def test_dependency_graph_tampering_is_rejected(self) -> None:
        def add_dangling(bom: dict) -> None:
            bom["dependencies"][0]["dependsOn"] = ["pkg:cargo/ghost@0.1.0"]

        self._assert_tamper_rejected(add_dangling, "unknown component reference")

        def add_edge(bom: dict) -> None:
            bom["dependencies"][0]["dependsOn"] = [
                "pkg:cargo/tivirust-m3u@0.1.0"
            ]

        self._assert_tamper_rejected(add_edge)

        def remove_edge(bom: dict) -> None:
            bom["dependencies"][1]["dependsOn"] = []

        self._assert_tamper_rejected(remove_edge)

    def test_invalid_json_and_duplicate_keys_are_rejected(self) -> None:
        invalid = self.tmpdir / "invalid.json"
        invalid.write_text("{not json\n", encoding="utf-8")
        errors, _ = validate_sbom.run_validation(ROOT, invalid, check=False)
        self.assertTrue(any("not valid JSON" in error for error in errors), errors)

        duplicate = self.tmpdir / "duplicate.json"
        duplicate.write_text(
            '{"bomFormat": "CycloneDX", "bomFormat": "CycloneDX"}\n',
            encoding="utf-8",
        )
        errors, _ = validate_sbom.run_validation(ROOT, duplicate, check=False)
        self.assertTrue(
            any("duplicate JSON object key" in error for error in errors), errors
        )

        binary = self.tmpdir / "binary.json"
        binary.write_bytes(b"\xff\xfe\x00")
        errors, _ = validate_sbom.run_validation(ROOT, binary, check=False)
        self.assertTrue(any("not valid UTF-8" in error for error in errors), errors)

    def test_missing_artifact_is_reported(self) -> None:
        errors, _ = validate_sbom.run_validation(
            ROOT, self.tmpdir / "missing.json", check=False
        )
        self.assertTrue(any("cannot read artifact" in error for error in errors), errors)

    def test_check_mode_requires_canonical_bytes(self) -> None:
        reformatted = self.tmpdir / "reformatted.cdx.json"
        reformatted.write_text(
            json.dumps(self.bom, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            + "\n",
            encoding="utf-8",
        )
        errors, _ = validate_sbom.run_validation(ROOT, reformatted, check=False)
        self.assertEqual(errors, [], "semantic validation should accept reformatted JSON")
        errors, _ = validate_sbom.run_validation(ROOT, reformatted, check=True)
        self.assertTrue(
            any("not byte-identical" in error for error in errors), errors
        )
        code, _, stderr = _quiet_main(
            validate_sbom.main, ["--artifact", str(reformatted), "--check"]
        )
        self.assertEqual(code, 1)
        self.assertIn("not byte-identical", stderr)
        code, _, _ = _quiet_main(
            validate_sbom.main, ["--artifact", str(reformatted)]
        )
        self.assertEqual(code, 0)

        code, _, stderr = _quiet_main(
            generate_sbom.main, ["--check", "--output", str(reformatted)]
        )
        self.assertEqual(code, 1)
        self.assertIn("out of date", stderr)

    def test_generate_creates_directories_and_is_deterministic(self) -> None:
        target = self.tmpdir / "nested" / "dir" / "sbom.json"
        code, stdout, stderr = _quiet_main(
            generate_sbom.main, ["--output", str(target)]
        )
        self.assertEqual(code, 0, stderr)
        self.assertIn("Wrote", stdout)
        first = target.read_bytes()
        self.assertEqual(first, sbom_lib.serialize_bom(self.bom))
        code, _, stderr = _quiet_main(
            generate_sbom.main, ["--output", str(target)]
        )
        self.assertEqual(code, 0, stderr)
        self.assertEqual(target.read_bytes(), first)
        code, stdout, stderr = _quiet_main(
            generate_sbom.main, ["--check", "--output", str(target)]
        )
        self.assertEqual(code, 0, stderr)
        self.assertIn("OK: SBOM is up to date", stdout)


if __name__ == "__main__":
    unittest.main()
