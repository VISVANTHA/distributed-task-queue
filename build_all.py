#!/usr/bin/env python3
"""Root build: validate versions, build FE/BE, run tests, optional E2E."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from scripts.version_utils import (  # noqa: E402
    find_python,
    get_expected_versions,
    print_banner,
    validate_interpreter,
    version_matches,
    python_version_tuple,
)


def run(cmd, cwd=None, env=None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd or str(ROOT), check=True, env=env)


def ensure_venv(python_exe: str, venv_path: Path) -> Path:
    if not venv_path.exists():
        run([python_exe, "-m", "venv", str(venv_path)])
    if os.name == "nt":
        return venv_path / "Scripts" / "python.exe"
    return venv_path / "bin" / "python"


def build_package(python_exe: str, package_dir: Path) -> None:
    dist = package_dir / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    run([python_exe, "-m", "pip", "install", "--upgrade", "pip", "build", "wheel", "setuptools"])
    run([python_exe, "-m", "build"], cwd=str(package_dir))
    artifacts = list(dist.glob("*"))
    if not artifacts:
        raise SystemExit(f"Build failed: no artifacts in {dist}")


def run_tests(python_exe: str, package_dir: Path, extra_path: str) -> None:
    run([python_exe, "-m", "pip", "install", "-e", f"{package_dir}[dev]"])
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        [str(package_dir / "src"), str(ROOT), env.get("PYTHONPATH", "")]
    )
    run([python_exe, "-m", "pytest", "-q"], cwd=str(package_dir), env=env)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-e2e", action="store_true")
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args()

    expected = get_expected_versions()
    fe_python = find_python(expected["fe"])
    be_python = find_python(expected["be"])
    if not fe_python:
        raise SystemExit(f"FAIL FAST: Frontend Python {expected['fe']} not found")
    if not be_python:
        raise SystemExit(f"FAIL FAST: Backend Python {expected['be']} not found")

    validate_interpreter(fe_python, expected["fe"], "Frontend")
    validate_interpreter(be_python, expected["be"], "Backend")

    fe_venv_py = ensure_venv(fe_python, ROOT / ".venv-fe")
    be_venv_py = ensure_venv(be_python, ROOT / ".venv-be")
    validate_interpreter(str(fe_venv_py), expected["fe"], "Frontend venv")
    validate_interpreter(str(be_venv_py), expected["be"], "Backend venv")

    build_package(str(fe_venv_py), ROOT / "frontend_python")
    build_package(str(be_venv_py), ROOT / "backend_python")

    if not args.skip_tests:
        run_tests(str(fe_venv_py), ROOT / "frontend_python", str(ROOT))
        run([str(be_venv_py), "-m", "pip", "install", "httpx"])
        run_tests(str(be_venv_py), ROOT / "backend_python", str(ROOT))

    print_banner(
        expected,
        fe_python=str(fe_venv_py),
        be_python=str(be_venv_py),
        fe_build="PASS",
        be_build="PASS",
        version_ok=True,
    )

    if not args.skip_e2e:
        run([sys.executable, str(ROOT / "validate_e2e.py")])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
