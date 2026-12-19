"""Package version must move when the schema gains fields past a release tag."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import potentials_schema as ps

ROOT = Path(__file__).resolve().parents[1]


def _version_tuple(text: str) -> tuple[int, int, int]:
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", text)
    if match is None:
        raise AssertionError("no version in: " + text)
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


class VersionIdentityTests(unittest.TestCase):
    def test_version_fields_agree_and_follow_the_cp2k_schema(self) -> None:
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        meson = (ROOT / "meson.build").read_text(encoding="utf-8")
        pc = (
            ROOT / "src" / "potentials_schema" / "lib" / "pkgconfig" / "potentials-schema.pc"
        ).read_text(encoding="utf-8")
        schema = (ROOT / "Potentials.capnp").read_text(encoding="utf-8")
        versions = {
            "pyproject": _version_tuple(pyproject.split("[project]", 1)[1]),
            "meson": _version_tuple(meson.split("version:", 1)[1]),
            "package": _version_tuple(ps.__version__),
            "pkgconfig": _version_tuple(pc.split("Version:", 1)[1]),
        }
        self.assertEqual(len(set(versions.values())), 1, versions)
        # v1.16.0 was tagged and released without CP2KParams. HEAD has that
        # struct, so the version string cannot stay 1.16.0.
        self.assertIn("struct CP2KParams", schema)
        self.assertIn("cp2k      @17 :CP2KParams;", schema)
        self.assertGreater(versions["package"], (1, 16, 0))
        self.assertIn(f"@0x{ps.SCHEMA_ID:x};", schema)


if __name__ == "__main__":
    unittest.main()
