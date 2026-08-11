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

from scripts.docker_python import run_in_docker  # noqa: E402
from scripts.version_utils import (  # noqa: E402
    find_python,
    get_expected_versions,
    is_docker_python,
    print_banner,
    validate_interpreter,
)


def run(cmd, cwd=None, env=None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd or str(ROOT), check=True, env=env)


def ensure_venv(python_exe: str, venv_path: Path) -> Path:
    if os.name == "nt":
        py = venv_path / "Scripts" / "python.exe"
    else:
        py = venv_path / "bin" / "python"
    healthy = False
    if py.exists():
        probe = subprocess.run(
            [str(py), "-c", "import sys; print(sys.version)"],
            capture_output=True,
            text=True,
        )
        healthy = probe.returncode == 0
    if venv_path.exists() and not healthy:
        shutil.rmtree(venv_path, ignore_errors=True)
    if not venv_path.exists():
        run([python_exe, "-m", "venv", str(venv_path)])
    return py


def build_package_local(python_exe: str, package_dir: Path) -> None:
    dist = package_dir / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    run([python_exe, "-m", "pip", "install", "--upgrade", "pip", "build", "wheel", "setuptools"])
    run([python_exe, "-m", "build"], cwd=str(package_dir))
    if not list(dist.glob("*")):
        raise SystemExit(f"Build failed: no artifacts in {dist}")


def build_package_docker(version: str, package_rel: str) -> None:
    dist = ROOT / package_rel / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    code = run_in_docker(
        version,
        [
            "-c",
            (
                f"import subprocess,sys; "
                f"subprocess.check_call([sys.executable,'-m','pip','install','--upgrade','pip','build','wheel','setuptools']); "
                f"subprocess.check_call([sys.executable,'-m','build'], cwd='/app/{package_rel}')"
            ),
        ],
    )
    if code != 0 or not list(dist.glob("*")):
        raise SystemExit(f"Docker build failed for {package_rel} with Python {version}")


def run_tests_local(python_exe: str, package_dir: Path) -> None:
    run([python_exe, "-m", "pip", "install", "-e", f"{package_dir}[dev]"])
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        [str(package_dir / "src"), str(ROOT), env.get("PYTHONPATH", "")]
    )
    run([python_exe, "-m", "pytest", "-q"], cwd=str(package_dir), env=env)


def run_tests_docker(version: str, package_rel: str, extra_pip: str = "") -> None:
    pip_extra = f"subprocess.check_call([sys.executable,'-m','pip','install',{extra_pip}]); " if extra_pip else ""
    code = run_in_docker(
        version,
        [
            "-c",
            (
                "import subprocess,sys,os; "
                f"{pip_extra}"
                f"subprocess.check_call([sys.executable,'-m','pip','install','-e',f'/app/{package_rel}[dev]']); "
                f"env=os.environ.copy(); env['PYTHONPATH']='/app/{package_rel}/src:/app'; "
                f"raise SystemExit(subprocess.call([sys.executable,'-m','pytest','-q'], cwd='/app/{package_rel}', env=env))"
            ),
        ],
    )
    if code != 0:
        raise SystemExit(f"Docker tests failed for {package_rel} with Python {version}")


def resolve_runtime(python_ref: str, expected: str, role: str, venv_name: str):
    validate_interpreter(python_ref, expected, role)
    if is_docker_python(python_ref):
        return python_ref, True
    # Per-version venv paths avoid cross-branch contamination and broken stubs
    venv_py = ensure_venv(python_ref, ROOT / ".venvs" / f"{venv_name}-{expected}")
    validate_interpreter(str(venv_py), expected, f"{role} venv")
    return str(venv_py), False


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

    fe_runtime, fe_docker = resolve_runtime(fe_python, expected["fe"], "Frontend", "fe")
    be_runtime, be_docker = resolve_runtime(be_python, expected["be"], "Backend", "be")

    if fe_docker:
        build_package_docker(expected["fe"], "frontend_python")
    else:
        build_package_local(fe_runtime, ROOT / "frontend_python")

    if be_docker:
        build_package_docker(expected["be"], "backend_python")
    else:
        build_package_local(be_runtime, ROOT / "backend_python")

    if not args.skip_tests:
        if fe_docker:
            run_tests_docker(expected["fe"], "frontend_python")
        else:
            run_tests_local(fe_runtime, ROOT / "frontend_python")

        if be_docker:
            run_tests_docker(expected["be"], "backend_python", "'httpx'")
        else:
            run([be_runtime, "-m", "pip", "install", "httpx"])
            run_tests_local(be_runtime, ROOT / "backend_python")

    print_banner(
        expected,
        fe_python=fe_runtime if not fe_docker else fe_python,
        be_python=be_runtime if not be_docker else be_python,
        fe_build="PASS",
        be_build="PASS",
        version_ok=True,
    )

    if not args.skip_e2e:
        run([sys.executable, str(ROOT / "validate_e2e.py")])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
