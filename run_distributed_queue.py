#!/usr/bin/env python3
"""Start backend (with workers) and frontend dashboard using assigned Python versions."""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from scripts.version_utils import (  # noqa: E402
    find_python,
    get_expected_versions,
    print_banner,
    validate_interpreter,
)


def wait_url(url: str, timeout: float = 30.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:  # noqa: S310
                if 200 <= resp.status < 500:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def ensure_venv(python_exe: str, venv_path: Path) -> Path:
    if not venv_path.exists():
        subprocess.run([python_exe, "-m", "venv", str(venv_path)], check=True)
    if os.name == "nt":
        py = venv_path / "Scripts" / "python.exe"
    else:
        py = venv_path / "bin" / "python"
    return py


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true", help="Build packages before start")
    parser.add_argument("--no-frontend", action="store_true")
    parser.add_argument("--no-backend", action="store_true")
    args = parser.parse_args()

    expected = get_expected_versions()
    fe_python = find_python(expected["fe"])
    be_python = find_python(expected["be"])
    if not fe_python or not be_python:
        print_banner(expected, version_ok=False)
        raise SystemExit("FAIL FAST: required Python interpreters not found")

    validate_interpreter(fe_python, expected["fe"], "Frontend")
    validate_interpreter(be_python, expected["be"], "Backend")

    fe_venv = ensure_venv(fe_python, ROOT / ".venv-fe")
    be_venv = ensure_venv(be_python, ROOT / ".venv-be")

    # Install runtime deps
    subprocess.run(
        [str(fe_venv), "-m", "pip", "install", "-e", str(ROOT / "frontend_python")],
        check=True,
    )
    subprocess.run(
        [str(be_venv), "-m", "pip", "install", "-e", str(ROOT / "backend_python")],
        check=True,
    )

    fe_build = "PASS" if (ROOT / "frontend_python" / "dist").exists() and any(
        (ROOT / "frontend_python" / "dist").iterdir()
    ) else "SKIP"
    be_build = "PASS" if (ROOT / "backend_python" / "dist").exists() and any(
        (ROOT / "backend_python" / "dist").iterdir()
    ) else "SKIP"

    if args.build:
        subprocess.run([sys.executable, str(ROOT / "build_all.py"), "--skip-e2e", "--skip-tests"], check=False)
        fe_build = "PASS" if (ROOT / "frontend_python" / "dist").exists() else "FAIL"
        be_build = "PASS" if (ROOT / "backend_python" / "dist").exists() else "FAIL"

    backend_host = os.environ.get("DTQ_BACKEND_HOST", "127.0.0.1")
    backend_port = os.environ.get("DTQ_BACKEND_PORT", "8000")
    frontend_host = os.environ.get("DTQ_FRONTEND_HOST", "127.0.0.1")
    frontend_port = os.environ.get("DTQ_FRONTEND_PORT", "8080")
    backend_url = f"http://{backend_host}:{backend_port}/"
    frontend_url = f"http://{frontend_host}:{frontend_port}/"
    health_url = f"http://{backend_host}:{backend_port}/health"

    procs = []
    env = os.environ.copy()
    env["DTQ_BACKEND_URL"] = backend_url.rstrip("/")
    env["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT / "backend_python" / "src"), str(ROOT / "frontend_python" / "src"), str(ROOT)]
    )

    try:
        if not args.no_backend:
            be_proc = subprocess.Popen(
                [
                    str(be_venv),
                    "-m",
                    "uvicorn",
                    "backend.api:app",
                    "--host",
                    backend_host,
                    "--port",
                    str(backend_port),
                ],
                cwd=str(ROOT),
                env=env,
            )
            procs.append(be_proc)

        if not args.no_frontend:
            fe_proc = subprocess.Popen(
                [str(fe_venv), "-m", "frontend.web_server"],
                cwd=str(ROOT),
                env=env,
            )
            procs.append(fe_proc)

        backend_ok = True if args.no_backend else wait_url(health_url, 40)
        frontend_ok = True if args.no_frontend else wait_url(frontend_url, 40)

        print_banner(
            expected,
            fe_python=str(fe_venv),
            be_python=str(be_venv),
            fe_build=fe_build,
            be_build=be_build,
            backend_status="RUNNING" if backend_ok else "FAILED",
            frontend_status="RUNNING" if frontend_ok else "FAILED",
            workers_status="ONLINE" if backend_ok else "OFFLINE",
            frontend_url=frontend_url if frontend_ok else "N/A",
            backend_url=backend_url if backend_ok else "N/A",
            health_url=health_url if backend_ok else "N/A",
            version_ok=True,
        )

        if not backend_ok or not frontend_ok:
            raise SystemExit(1)

        # Keep running until interrupted
        while True:
            for proc in procs:
                if proc.poll() is not None:
                    raise SystemExit(proc.returncode or 1)
            time.sleep(0.5)
    except KeyboardInterrupt:
        return 0
    finally:
        for proc in procs:
            if proc.poll() is None:
                if os.name == "nt":
                    proc.terminate()
                else:
                    proc.send_signal(signal.SIGTERM)
                try:
                    proc.wait(timeout=5)
                except Exception:
                    proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
