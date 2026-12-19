"""CMake must refuse a Potentials.capnp symlink that leaves the package."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CMAKE_CONFIG = (
    ROOT
    / "src"
    / "potentials_schema"
    / "lib"
    / "cmake"
    / "potentials-schema"
    / "potentials-schema-config.cmake"
)


def _cmake() -> str | None:
    return shutil.which("cmake")


def _install_config(prefix: Path) -> None:
    dest = prefix / "lib" / "cmake" / "potentials-schema"
    dest.mkdir(parents=True)
    shutil.copy(CMAKE_CONFIG, dest / "potentials-schema-config.cmake")


def _probe(prefix: Path) -> subprocess.CompletedProcess[str]:
    cmake = _cmake()
    if cmake is None:
        raise RuntimeError("cmake missing")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "CMakeLists.txt").write_text(
            "\n".join(
                [
                    "cmake_minimum_required(VERSION 3.24)",
                    "project(p NONE)",
                    "find_package(potentials-schema CONFIG REQUIRED)",
                    'if(NOT EXISTS "${POTENTIALS_SCHEMA_FILE}")',
                    '  message(FATAL_ERROR "missing schema")',
                    "endif()",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        return subprocess.run(
            [
                cmake,
                "-S",
                str(work),
                "-B",
                str(work / "b"),
                f"-DCMAKE_PREFIX_PATH={prefix}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )


class CmakeSchemaGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        if _cmake() is None:
            self.skipTest("cmake is not installed")

    def test_source_checkout_still_configures(self) -> None:
        proc = _probe(ROOT / "src" / "potentials_schema")
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_regular_schema_inside_prefix_configures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp) / "potentials_schema"
            _install_config(prefix)
            (prefix / "Potentials.capnp").write_text("schema\n", encoding="utf-8")
            proc = _probe(prefix)
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_symlink_outside_prefix_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefix = root / "site" / "potentials_schema"
            _install_config(prefix)
            outside = root / "Potentials.capnp"
            outside.write_text("escaped\n", encoding="utf-8")
            (prefix / "Potentials.capnp").symlink_to(outside)
            proc = _probe(prefix)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("escapes the package", proc.stderr)

    def test_source_layout_pointing_at_the_wrong_file_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefix = root / "src" / "potentials_schema"
            _install_config(prefix)
            (root / "Potentials.capnp").write_text("real\n", encoding="utf-8")
            other = root / "other.capnp"
            other.write_text("other\n", encoding="utf-8")
            (prefix / "Potentials.capnp").symlink_to(other)
            proc = _probe(prefix)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("escapes the package", proc.stderr)


if __name__ == "__main__":
    unittest.main()
