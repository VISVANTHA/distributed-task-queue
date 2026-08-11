"""Version detection and validation for FE/BE Python assignments."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
VERSION_CONFIG = ROOT / "version_config.json"
BRANCH_RE = re.compile(r"^Python_FE(\d+\.\d+)_BE(\d+\.\d+)$")


def load_config() -> dict:
    with open(VERSION_CONFIG, encoding="utf-8") as fh:
        return json.load(fh)


def get_git_branch() -> Optional[str]:
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        branch = (result.stdout or "").strip()
        return branch or None
    except Exception:
        return None


def parse_branch(branch: str) -> Optional[Tuple[str, str]]:
    match = BRANCH_RE.match(branch or "")
    if not match:
        return None
    return match.group(1), match.group(2)


def get_expected_versions() -> Dict[str, str]:
    """Return expected FE/BE versions from branch or version_config.json."""
    branch = get_git_branch()
    if branch:
        parsed = parse_branch(branch)
        if parsed:
            fe, be = parsed
            return {"branch": branch, "fe": fe, "be": be}

    cfg = load_config()
    return {
        "branch": cfg.get("branch", cfg.get("default_branch", "unknown")),
        "fe": str(cfg["frontend_python"]),
        "be": str(cfg["backend_python"]),
    }


def python_version_tuple(executable: str) -> Tuple[int, int, int]:
    result = subprocess.run(
        [executable, "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
        capture_output=True,
        text=True,
        check=True,
    )
    parts = result.stdout.strip().split(".")
    return int(parts[0]), int(parts[1]), int(parts[2])


def version_matches(actual: Tuple[int, int, int], expected: str) -> bool:
    major, minor = expected.split(".")
    return actual[0] == int(major) and actual[1] == int(minor)


def find_python(version: str, allow_docker: bool = True) -> Optional[str]:
    """Locate a Python interpreter for the given major.minor version.

    Returns a local executable path, or the sentinel ``docker:<version>`` when
    only an official Docker image can provide that exact version.
    """
    candidates = []

    # py launcher
    try:
        result = subprocess.run(
            ["py", f"-{version}", "-c", "import sys; print(sys.executable)"],
            capture_output=True,
            text=True,
            check=False,
        )
        path = (result.stdout or "").strip()
        if result.returncode == 0 and path and Path(path).exists():
            candidates.append(path)
    except Exception:
        pass

    # Common Windows install locations
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Python"
    for folder in (
        f"Python{version.replace('.', '')}",
        f"Python{version.replace('.', '')}-32",
    ):
        exe = local / folder / "python.exe"
        if exe.exists():
            candidates.append(str(exe))

    for path in candidates:
        try:
            actual = python_version_tuple(path)
            if version_matches(actual, version):
                return path
        except Exception:
            continue

    if allow_docker:
        # Exact version via official image — not a silent upgrade/downgrade.
        try:
            inspect = subprocess.run(
                ["docker", "image", "inspect", f"python:{version}-slim"],
                capture_output=True,
                check=False,
            )
            if inspect.returncode != 0:
                pull = subprocess.run(
                    ["docker", "pull", f"python:{version}-slim"],
                    capture_output=True,
                    check=False,
                )
                if pull.returncode != 0:
                    return None
            return f"docker:{version}"
        except Exception:
            return None
    return None


def is_docker_python(executable: str) -> bool:
    return str(executable).startswith("docker:")


def docker_version_of(executable: str) -> str:
    return str(executable).split(":", 1)[1]


def validate_interpreter(executable: str, expected: str, role: str) -> None:
    if is_docker_python(executable):
        ver = docker_version_of(executable)
        if ver != expected:
            raise SystemExit(
                f"FAIL FAST: {role} Docker Python is {ver} but expected {expected}"
            )
        return
    actual = python_version_tuple(executable)
    if not version_matches(actual, expected):
        raise SystemExit(
            f"FAIL FAST: {role} Python is {actual[0]}.{actual[1]}.{actual[2]} "
            f"but expected {expected}"
        )


def format_version(executable: str) -> str:
    if is_docker_python(executable):
        from scripts.docker_python import docker_python_version

        return docker_python_version(docker_version_of(executable))
    major, minor, patch = python_version_tuple(executable)
    return f"{major}.{minor}.{patch}"


def print_banner(
    expected: Dict[str, str],
    fe_python: Optional[str] = None,
    be_python: Optional[str] = None,
    fe_build: str = "N/A",
    be_build: str = "N/A",
    backend_status: str = "N/A",
    frontend_status: str = "N/A",
    workers_status: str = "N/A",
    frontend_url: str = "N/A",
    backend_url: str = "N/A",
    health_url: str = "N/A",
    version_ok: bool = True,
) -> None:
    fe_display = format_version(fe_python) if fe_python else f"{expected['fe']}.x"
    be_display = format_version(be_python) if be_python else f"{expected['be']}.x"
    print("=" * 45)
    print(" Distributed Task Queue")
    print("=" * 45)
    print()
    print(f"Branch:\n{expected['branch']}")
    print()
    print(f"Frontend Python: {fe_display}")
    print(f"Backend Python:  {be_display}")
    print()
    print(f"Expected Frontend: {expected['fe']}")
    print(f"Expected Backend:  {expected['be']}")
    print()
    print(f"Version Validation: {'PASS' if version_ok else 'FAIL'}")
    print(f"Frontend Build: {fe_build}")
    print(f"Backend Build: {be_build}")
    print()
    print(f"Backend: {backend_status}")
    print(f"Frontend: {frontend_status}")
    print(f"Workers: {workers_status}")
    print()
    print(f"Frontend URL:\n{frontend_url}")
    print()
    print(f"Backend API:\n{backend_url}")
    print()
    print(f"Health:\n{health_url}")
    print("=" * 45)


if __name__ == "__main__":
    exp = get_expected_versions()
    print(json.dumps(exp, indent=2))
    fe = find_python(exp["fe"])
    be = find_python(exp["be"])
    print(f"FE interpreter: {fe}")
    print(f"BE interpreter: {be}")
