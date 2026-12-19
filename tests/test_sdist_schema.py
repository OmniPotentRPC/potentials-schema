"""Release archives must embed Potentials.capnp as a regular file."""

from __future__ import annotations

import subprocess
import sys
import tarfile
import tempfile
import textwrap
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _pypa_build_available() -> bool:
    # Import away from the repository so ./build (the meson directory) is not
    # the ``build`` package.
    probe = subprocess.run(
        [sys.executable, "-c", "from build import ProjectBuilder; import hatchling"],
        cwd=tempfile.gettempdir(),
        capture_output=True,
        text=True,
        check=False,
    )
    return probe.returncode == 0


class SdistSchemaTests(unittest.TestCase):
    def test_build_backend_excludes_the_checkout_symlink(self) -> None:
        text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('exclude = ["src/potentials_schema/Potentials.capnp"]', text)
        self.assertIn("[tool.hatch.build.targets.sdist.force-include]", text)
        self.assertIn("[tool.hatch.build.targets.wheel.force-include]", text)
        self.assertIn(
            '"Potentials.capnp" = "src/potentials_schema/Potentials.capnp"',
            text,
        )

    def test_sdist_and_wheel_store_a_regular_schema_copy(self) -> None:
        if not _pypa_build_available():
            self.skipTest("pypa build is not installed")
        schema = (ROOT / "Potentials.capnp").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            script = textwrap.dedent(
                """
                import sys
                from build import ProjectBuilder
                root, dest = sys.argv[1], sys.argv[2]
                builder = ProjectBuilder(root)
                print(builder.build("sdist", dest))
                print(builder.build("wheel", dest))
                """
            )
            proc = subprocess.run(
                [sys.executable, "-c", script, str(ROOT), str(out)],
                cwd=tempfile.gettempdir(),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            built = [Path(line) for line in proc.stdout.splitlines() if line.endswith((".tar.gz", ".whl"))]
            sdist = next(path for path in built if path.suffix == ".gz")
            wheel = next(path for path in built if path.suffix == ".whl")
            with tarfile.open(sdist) as archive:
                members = [
                    member
                    for member in archive.getmembers()
                    if member.name.endswith("Potentials.capnp")
                ]
                self.assertGreaterEqual(len(members), 1)
                for member in members:
                    self.assertFalse(
                        member.issym() or member.islnk(),
                        member.name + " -> " + member.linkname,
                    )
                    extracted = archive.extractfile(member)
                    self.assertIsNotNone(extracted)
                    assert extracted is not None
                    self.assertEqual(extracted.read(), schema)
            with zipfile.ZipFile(wheel) as archive:
                name = "potentials_schema/Potentials.capnp"
                info = archive.getinfo(name)
                mode = (info.external_attr >> 16) & 0o170000
                self.assertNotEqual(mode, 0o120000)
                self.assertEqual(archive.read(name), schema)


if __name__ == "__main__":
    unittest.main()
