#!/usr/bin/env python3
"""Create exactly 20 Python_FE*_BE* branches with version-specific pyproject.toml."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "version_config.json"


def run(cmd, check=True):
    print("+", " ".join(cmd))
    return subprocess.run(cmd, cwd=str(ROOT), check=check, text=True, capture_output=True)


def set_requires_python(path: Path, version: str) -> None:
    text = path.read_text(encoding="utf-8")
    new = re.sub(
        r'requires-python\s*=\s*"[^"]+"',
        f'requires-python = "=={version}.*"',
        text,
        count=1,
    )
    path.write_text(new, encoding="utf-8")


def update_version_config(fe: str, be: str, branch: str) -> None:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    cfg["frontend_python"] = fe
    cfg["backend_python"] = be
    cfg["branch"] = branch
    CONFIG.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    status = run(["git", "status", "--porcelain"])
    if status.stdout.strip():
        print("Working tree has uncommitted changes. Commit or stash before creating branches.")
        print(status.stdout)
        return 1

    current = run(["git", "branch", "--show-current"]).stdout.strip()
    print(f"Current branch: {current}")

    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    matrix = cfg["matrix"]
    assert len(matrix) == 20

    base = current
    for item in matrix:
        branch = item["branch"]
        fe = item["fe"]
        be = item["be"]
        if fe == be:
            raise SystemExit(f"Invalid same-version branch: {branch}")

        exists = run(["git", "show-ref", "--verify", f"refs/heads/{branch}"], check=False)
        if exists.returncode == 0:
            print(f"Branch exists, updating: {branch}")
            run(["git", "checkout", branch])
        else:
            print(f"Creating branch: {branch}")
            run(["git", "checkout", "-b", branch, base])

        set_requires_python(ROOT / "frontend_python" / "pyproject.toml", fe)
        set_requires_python(ROOT / "backend_python" / "pyproject.toml", be)
        update_version_config(fe, be, branch)

        run(["git", "add", "frontend_python/pyproject.toml", "backend_python/pyproject.toml", "version_config.json"])
        diff = run(["git", "diff", "--cached", "--stat"])
        if diff.stdout.strip():
            run(["git", "commit", "-m", f"Set FE={fe} BE={be} for {branch}"])
        else:
            print(f"No version changes needed for {branch}")

        # Return to base for next create-from-base? Prefer create each from main base commit
        # After first branch, keep creating from original base to avoid stacking version commits incorrectly.
        # Re-checkout base without losing work (already committed).
        run(["git", "checkout", base])

    # Recreate each branch cleanly from base + one commit if we stacked badly:
    # Simpler approach already: each branch checked out from `base` then modified.
    print("Created/updated 20 version branches.")
    run(["git", "branch", "--list", "Python_FE*"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
