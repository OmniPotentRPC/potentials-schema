#!/usr/bin/env python3
"""Fail if any external GitHub Actions uses: reference is not pinned to a 40-char commit SHA."""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TARGETS = sorted(
    list((ROOT / ".github" / "workflows").glob("*.y*ml"))
    + list((ROOT / ".github" / "actions").glob("**/action.y*ml"))
)
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)\s*(?:#.*)?$")
USES_ONLY_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DOCKER_RE = re.compile(r"^docker://\S+@sha256:[0-9a-f]{64}$")


def _ref_error(ref: str) -> str | None:
    """Return an error for an unpinned, unpinned-docker, or path-escaping ref."""
    ref = ref.strip().strip("'\"")
    if not ref:
        return "missing uses ref"
    normalized = ref.replace("\\", "/")
    if ".." in pathlib.PurePosixPath(normalized).parts:
        return f"path traversal in uses: {ref}"
    if normalized.startswith("./"):
        return None
    if normalized.startswith("docker://"):
        if not DOCKER_RE.fullmatch(normalized):
            return f"unpinned docker image: {ref}"
        return None
    action, sep, rev = normalized.rpartition("@")
    if not sep or not SHA_RE.fullmatch(rev) or not action:
        return f"unpinned uses: {ref}"
    return None


def audit_lines(lines: list[str]) -> list[str]:
    """Return ``line: reason`` errors for ``uses:`` entries in *lines*."""
    errors: list[str] = []
    for idx, line in enumerate(lines, start=1):
        match = USES_RE.match(line)
        if match:
            ref = match.group(1)
        elif USES_ONLY_RE.match(line):
            if idx >= len(lines):
                errors.append(f"{idx}: missing uses ref")
                continue
            nxt = lines[idx].strip()
            if not nxt or nxt.startswith("#"):
                errors.append(f"{idx}: missing uses ref")
                continue
            ref = nxt.split()[0]
        else:
            continue
        reason = _ref_error(ref)
        if reason:
            errors.append(f"{idx}: {reason}")
    return errors


def main() -> int:
    errors: list[str] = []
    for path in TARGETS:
        lines = path.read_text(encoding="utf-8").splitlines()
        for reason in audit_lines(lines):
            errors.append(f"{path.relative_to(ROOT)}:{reason}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(
        f"All external workflow/action refs pinned to 40-char SHAs across {len(TARGETS)} files."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
