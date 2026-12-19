"""Action pin checks must reject path traversal and unpinned docker images."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    path = ROOT / "scripts" / "check_workflow_pins.py"
    spec = importlib.util.spec_from_file_location("check_workflow_pins", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load check_workflow_pins")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class WorkflowPinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load()

    def test_parent_directory_local_action_is_rejected(self) -> None:
        errors = self.mod.audit_lines(["      - uses: ./../../outside/action.yml"])
        self.assertEqual(len(errors), 1)
        self.assertIn("path traversal", errors[0])

    def test_in_repo_local_action_is_allowed(self) -> None:
        self.assertEqual(
            self.mod.audit_lines(["      - uses: ./.github/actions/local"]),
            [],
        )

    def test_unpinned_docker_image_is_rejected(self) -> None:
        errors = self.mod.audit_lines(["      - uses: docker://ubuntu:latest"])
        self.assertEqual(len(errors), 1)
        self.assertIn("unpinned docker image", errors[0])

    def test_digest_pinned_docker_image_is_allowed(self) -> None:
        ref = "docker://ghcr.io/org/img:1@sha256:" + ("a" * 64)
        self.assertEqual(self.mod.audit_lines([f"      - uses: {ref}"]), [])

    def test_sha_pinned_action_is_allowed(self) -> None:
        ref = "actions/checkout@" + ("b" * 40)
        self.assertEqual(self.mod.audit_lines([f"      - uses: {ref}"]), [])

    def test_tag_ref_is_rejected(self) -> None:
        errors = self.mod.audit_lines(["      - uses: actions/checkout@v4"])
        self.assertIn("unpinned uses", errors[0])

    def test_pinned_ref_with_parent_directory_is_rejected(self) -> None:
        ref = "org/../evil@" + ("c" * 40)
        errors = self.mod.audit_lines([f"      - uses: {ref}"])
        self.assertIn("path traversal", errors[0])

    def test_empty_uses_continuation_does_not_crash(self) -> None:
        errors = self.mod.audit_lines(["      - uses:", ""])
        self.assertEqual(len(errors), 1)
        self.assertIn("missing uses ref", errors[0])

    def test_repository_workflows_stay_pinned(self) -> None:
        self.assertEqual(self.mod.main(), 0)


if __name__ == "__main__":
    unittest.main()
