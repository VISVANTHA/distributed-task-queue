#!/usr/bin/env python3
"""Validate all 20 FE/BE branches: build, test, E2E, record URLs."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.version_utils import find_python, get_expected_versions  # noqa: E402

MATRIX_PATH = ROOT / "VALIDATION_MATRIX.md"
RESULTS_PATH = ROOT / "validation_results.json"


def run(cmd, check=True, env=None):
    print("+", " ".join(cmd))
    return subprocess.run(
        cmd,
        cwd=str(ROOT),
        check=check,
        text=True,
        capture_output=True,
        env=env,
    )


def wait_url(url: str, timeout: float = 40.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:  # noqa: S310
                if resp.status < 500:
                    return True
        except Exception:
            time.sleep(0.3)
    return False


def validate_branch(item: dict) -> dict:
    branch = item["branch"]
    fe = item["fe"]
    be = item["be"]
    result = {
        "branch": branch,
        "fe": fe,
        "be": be,
        "fe_build": "FAIL",
        "be_build": "FAIL",
        "tests": "FAIL",
        "e2e": "FAIL",
        "url": "",
        "backend_url": "",
        "status": "FAIL",
    }

    run(["git", "checkout", branch])
    current = run(["git", "branch", "--show-current"]).stdout.strip()
    if current != branch:
        result["status"] = "FAIL-BRANCH-MISMATCH"
        return result

    expected = get_expected_versions()
    if expected["fe"] != fe or expected["be"] != be:
        result["status"] = "FAIL-VERSION-MISMATCH"
        return result

    fe_py = find_python(fe)
    be_py = find_python(be)
    if not fe_py or not be_py:
        result["status"] = "FAIL-INTERPRETER-MISSING"
        return result

    # Recreate venvs only when interpreter major.minor does not match assignment
    for name, expected_ver in ((".venv-fe", fe), (".venv-be", be)):
        path = ROOT / name
        py = path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        reuse = False
        if py.exists():
            try:
                out = subprocess.run(
                    [str(py), "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"],
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout.strip()
                reuse = out == expected_ver
            except Exception:
                reuse = False
        if path.exists() and not reuse:
            shutil.rmtree(path, ignore_errors=True)

    # Ensure ports are free before build/e2e
    subprocess.run(
        [sys.executable, "-c",
         "import subprocess,sys;\n"
         "subprocess.run(['docker','rm','-f','dtq-backend-run','dtq-frontend-run'], capture_output=True)"],
        check=False,
    )

    build = run([sys.executable, str(ROOT / "build_all.py"), "--skip-e2e"], check=False)
    print(build.stdout)
    if build.returncode != 0:
        print(build.stderr)
        return result

    fe_dist = ROOT / "frontend_python" / "dist"
    be_dist = ROOT / "backend_python" / "dist"
    result["fe_build"] = "PASS" if fe_dist.exists() and any(fe_dist.iterdir()) else "FAIL"
    result["be_build"] = "PASS" if be_dist.exists() and any(be_dist.iterdir()) else "FAIL"
    result["tests"] = "PASS" if build.returncode == 0 else "FAIL"

    backend_port = "8000"
    frontend_port = "8080"
    backend_url = f"http://127.0.0.1:{backend_port}"
    frontend_url = f"http://127.0.0.1:{frontend_port}"

    env = os.environ.copy()
    env["DTQ_BACKEND_PORT"] = backend_port
    env["DTQ_FRONTEND_PORT"] = frontend_port
    env["DTQ_BACKEND_URL"] = backend_url
    env["DTQ_FRONTEND_URL"] = frontend_url

    log_path = ROOT / f".validate-{branch}.log"
    log_fh = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "run_distributed_queue.py")],
        cwd=str(ROOT),
        env=env,
        stdout=log_fh,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        if not wait_url(f"{backend_url}/health") or not wait_url(frontend_url + "/"):
            log_fh.flush()
            print(log_path.read_text(encoding="utf-8", errors="ignore")[-2000:])
            return result

        e2e = run(
            [sys.executable, str(ROOT / "validate_e2e.py")],
            check=False,
            env=env,
        )
        print(e2e.stdout)
        if e2e.returncode != 0:
            print(e2e.stderr)
            log_fh.flush()
            print(log_path.read_text(encoding="utf-8", errors="ignore")[-2000:])
            return result

        result["e2e"] = "PASS"
        result["url"] = frontend_url + "/"
        result["backend_url"] = backend_url + "/"
        if result["fe_build"] == "PASS" and result["be_build"] == "PASS" and result["tests"] == "PASS":
            result["status"] = "PASS"
        return result
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
        try:
            log_fh.close()
        except Exception:
            pass
        subprocess.run(["docker", "rm", "-f", "dtq-backend-run", "dtq-frontend-run"], capture_output=True)


def write_matrix(results):
    lines = [
        "# Validation Matrix",
        "",
        "| # | Branch | FE Version | BE Version | FE Build | BE Build | Tests | E2E | URL | Status |",
        "| -- | --- | ---: | ---: | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, row in enumerate(results, 1):
        lines.append(
            f"| {idx} | {row['branch']} | {row['fe']} | {row['be']} | {row['fe_build']} | "
            f"{row['be_build']} | {row['tests']} | {row['e2e']} | {row.get('url','')} | {row['status']} |"
        )
    MATRIX_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    RESULTS_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")


def main() -> int:
    cfg = json.loads((ROOT / "version_config.json").read_text(encoding="utf-8"))
    results = []
    for item in cfg["matrix"]:
        print("=" * 60)
        print("Validating", item["branch"])
        print("=" * 60)
        results.append(validate_branch(item))
        write_matrix(results)

    passed = sum(1 for r in results if r["status"] == "PASS")
    print(f"Validated {passed}/{len(results)} branches")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
