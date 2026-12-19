"""Schema path must not follow a symlink out of the installed package."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import potentials_schema as ps

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "potentials_schema"


class SchemaPathTests(unittest.TestCase):
    def test_source_checkout_uses_repo_schema(self) -> None:
        path = ps.schema_path()
        self.assertTrue(path.is_file())
        self.assertEqual(path.resolve(), (ROOT / "Potentials.capnp").resolve())
        self.assertEqual(path.parent, PACKAGE)
        self.assertEqual(Path(ps.get_include()), PACKAGE)

    def test_regular_file_inside_foreign_package_is_used(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "opt" / "potentials_schema"
            pkg.mkdir(parents=True)
            schema = pkg / "Potentials.capnp"
            schema.write_text("file id stays put\n", encoding="utf-8")
            found = ps.resolve_schema_file(pkg)
            self.assertEqual(found.resolve(), schema.resolve())

    def test_source_layout_symlink_to_repo_schema_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "src" / "potentials_schema"
            pkg.mkdir(parents=True)
            dev = root / "Potentials.capnp"
            dev.write_text("dev schema\n", encoding="utf-8")
            link = pkg / "Potentials.capnp"
            link.symlink_to("../../Potentials.capnp")
            found = ps.resolve_schema_file(pkg)
            self.assertEqual(found.resolve(), dev.resolve())

    def test_source_layout_symlink_to_a_different_file_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "src" / "potentials_schema"
            pkg.mkdir(parents=True)
            (root / "Potentials.capnp").write_text("real\n", encoding="utf-8")
            (root / "other.capnp").write_text("other\n", encoding="utf-8")
            (pkg / "Potentials.capnp").symlink_to("../../other.capnp")
            with self.assertRaises(ps.SchemaPathError):
                ps.resolve_schema_file(pkg)

    def test_copied_install_refuses_parent_directory_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / "site" / "potentials_schema"
            shutil.copytree(PACKAGE, dest, symlinks=True)
            outside = root / "Potentials.capnp"
            outside.write_text("@0x1111111111111111;\n", encoding="utf-8")
            self.assertEqual((dest / "Potentials.capnp").resolve(), outside.resolve())
            env = os.environ.copy()
            env["PYTHONPATH"] = str(root / "site")
            proc = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    "import potentials_schema as ps; print(ps.schema_path().resolve())",
                ],
                cwd=root,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("escapes the package", proc.stderr)
            self.assertNotIn(str(outside), proc.stdout)

    def test_dangling_symlink_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "potentials_schema"
            pkg.mkdir()
            (pkg / "Potentials.capnp").symlink_to("missing.capnp")
            with self.assertRaises(ps.SchemaPathError):
                ps.resolve_schema_file(pkg)

    def test_missing_schema_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "potentials_schema"
            pkg.mkdir()
            with self.assertRaises(ps.SchemaPathError):
                ps.resolve_schema_file(pkg)


if __name__ == "__main__":
    unittest.main()
