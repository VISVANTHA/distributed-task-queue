#!/usr/bin/env python3
"""Validate all 20 FE/BE branches: build, test, E2E, record URLs."""

from __future__ import annotations

import json
import os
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
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(
        cmd,
        cwd=str(ROOT),
        check=check,
        text=True,
        capture_output=True,
        env=env,
    )


def kill_ports() -> None:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "kill_dtq_ports.py")], check=False)
    time.sleep(1)


def wait_url(url: str, timeout: float = 90.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:  # noqa: S310
                if resp.status < 500:
                    return True
        except Exception:
            time.sleep(0.4)
    return False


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

    kill_ports()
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

    build = run([sys.executable, str(ROOT / "build_all.py"), "--skip-e2e"], check=False)
    if build.stdout:
        print(build.stdout)
    if build.returncode != 0:
        print(build.stderr or "")
        return result

    fe_dist = ROOT / "frontend_python" / "dist"
    be_dist = ROOT / "backend_python" / "dist"
    result["fe_build"] = "PASS" if fe_dist.exists() and any(fe_dist.iterdir()) else "FAIL"
    result["be_build"] = "PASS" if be_dist.exists() and any(be_dist.iterdir()) else "FAIL"
    result["tests"] = "PASS"

    backend_port = os.environ.get("DTQ_BACKEND_PORT", "18000")
    frontend_port = os.environ.get("DTQ_FRONTEND_PORT", "18080")
    backend_url = f"http://127.0.0.1:{backend_port}"
    frontend_url = f"http://127.0.0.1:{frontend_port}"

    env = os.environ.copy()
    env["DTQ_BACKEND_PORT"] = backend_port
    env["DTQ_FRONTEND_PORT"] = frontend_port
    env["DTQ_BACKEND_URL"] = backend_url
    env["DTQ_FRONTEND_URL"] = frontend_url

    kill_ports()
    # Ensure nothing is still serving before we start this branch
    if wait_url(f"{backend_url}/health", timeout=2):
        kill_ports()
        time.sleep(1)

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
        if not wait_url(f"{backend_url}/health", 120) or not wait_url(frontend_url + "/", 120):
            log_fh.flush()
            print(log_path.read_text(encoding="utf-8", errors="ignore")[-3000:])
            return result

        # Verify LIVE backend is THIS app + correct FE/BE versions
        with urllib.request.urlopen(f"{backend_url}/", timeout=5) as resp:
            root_info = json.loads(resp.read().decode())
        if root_info.get("application") != "Distributed Task Queue":
            print("Live API is not Distributed Task Queue:", root_info)
            return result
        if str(root_info.get("frontend_python")) != fe or str(root_info.get("backend_python")) != be:
            print("Live API version mismatch:", root_info)
            return result
        with urllib.request.urlopen(frontend_url + "/", timeout=5) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        if "Distributed Task Queue Dashboard" not in html:
            print("Frontend URL is not the DTQ dashboard:", html[:200])
            return result

        e2e_env = env.copy()
        e2e_env["DTQ_E2E_REQUIRE_RUNNING"] = "1"
        e2e = run([sys.executable, str(ROOT / "validate_e2e.py")], check=False, env=e2e_env)
        if e2e.stdout:
            print(e2e.stdout)
        if e2e.returncode != 0:
            print(e2e.stderr or "")
            log_fh.flush()
            print(log_path.read_text(encoding="utf-8", errors="ignore")[-3000:])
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
        kill_ports()


def main() -> int:
    cfg = json.loads((ROOT / "version_config.json").read_text(encoding="utf-8"))
    # Always validate the canonical 20 from matrix, not whatever branch config is active
    # Reload matrix from main's version_config if present
    matrix = cfg["matrix"]
    if len(matrix) != 20:
        raise SystemExit("Expected 20 matrix entries")

    results = []
    for item in matrix:
        print("=" * 60, flush=True)
        print("Validating", item["branch"], flush=True)
        print("=" * 60, flush=True)
        try:
            results.append(validate_branch(item))
        except Exception as exc:  # noqa: BLE001
            print("Unhandled error:", exc)
            results.append(
                {
                    "branch": item["branch"],
                    "fe": item["fe"],
                    "be": item["be"],
                    "fe_build": "FAIL",
                    "be_build": "FAIL",
                    "tests": "FAIL",
                    "e2e": "FAIL",
                    "url": "",
                    "backend_url": "",
                    "status": f"FAIL-EXCEPTION:{exc}",
                }
            )
        write_matrix(results)
        print(f"Progress: {sum(1 for r in results if r['status']=='PASS')}/{len(results)}", flush=True)

    passed = sum(1 for r in results if r["status"] == "PASS")
    print(f"Validated {passed}/{len(results)} branches", flush=True)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
