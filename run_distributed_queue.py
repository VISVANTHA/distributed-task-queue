#!/usr/bin/env python3
"""Start backend (with workers) and frontend dashboard using assigned Python versions."""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.request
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
    import shutil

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
        subprocess.run([python_exe, "-m", "venv", str(venv_path)], check=True)
    return py


def stop_container(name: str) -> None:
    subprocess.run(["docker", "rm", "-f", name], capture_output=True)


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

    fe_docker = is_docker_python(fe_python)
    be_docker = is_docker_python(be_python)

    fe_venv = (
        fe_python
        if fe_docker
        else ensure_venv(fe_python, ROOT / ".venvs" / f"fe-{expected['fe']}")
    )
    be_venv = (
        be_python
        if be_docker
        else ensure_venv(be_python, ROOT / ".venvs" / f"be-{expected['be']}")
    )

    if not fe_docker:
        subprocess.run(
            [str(fe_venv), "-m", "pip", "install", "-e", str(ROOT / "frontend_python")],
            check=True,
        )
    if not be_docker:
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
        subprocess.run(
            [sys.executable, str(ROOT / "build_all.py"), "--skip-e2e", "--skip-tests"],
            check=False,
        )
        fe_build = "PASS" if (ROOT / "frontend_python" / "dist").exists() else "FAIL"
        be_build = "PASS" if (ROOT / "backend_python" / "dist").exists() else "FAIL"

    backend_host = os.environ.get("DTQ_BACKEND_HOST", "127.0.0.1")
    backend_port = os.environ.get("DTQ_BACKEND_PORT", "8000")
    frontend_host = os.environ.get("DTQ_FRONTEND_HOST", "127.0.0.1")
    frontend_port = os.environ.get("DTQ_FRONTEND_PORT", "8080")
    # Host-facing URLs always use loopback for local verification
    backend_url = f"http://127.0.0.1:{backend_port}/"
    frontend_url = f"http://127.0.0.1:{frontend_port}/"
    health_url = f"http://127.0.0.1:{backend_port}/health"

    procs = []
    container_names = []
    env = os.environ.copy()
    env["DTQ_BACKEND_URL"] = backend_url.rstrip("/")
    env["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT / "backend_python" / "src"), str(ROOT / "frontend_python" / "src"), str(ROOT)]
    )

    try:
        if not args.no_backend:
            if be_docker:
                name = "dtq-backend-run"
                stop_container(name)
                # Phase 1: install deps (blocking) so health checks are not raced
                install_code = run_in_docker(
                    expected["be"],
                    [
                        "-c",
                        "import subprocess,sys; "
                        "subprocess.check_call([sys.executable,'-m','pip','install','-e','/app/backend_python'])",
                    ],
                )
                if install_code != 0:
                    raise SystemExit("Failed to install backend deps in Docker")
                # Phase 2: start server
                code = run_in_docker(
                    expected["be"],
                    [
                        "-c",
                        (
                            "import os,subprocess,sys; "
                            "os.environ['DTQ_BACKEND_HOST']='0.0.0.0'; "
                            f"os.environ['DTQ_BACKEND_PORT']='{backend_port}'; "
                            "raise SystemExit(subprocess.call(["
                            "sys.executable,'-m','uvicorn','backend.api:app',"
                            "'--host','0.0.0.0','--port',os.environ['DTQ_BACKEND_PORT']]))"
                        ),
                    ],
                    ports=[f"{backend_port}:{backend_port}"],
                    detach=True,
                    name=name,
                )
                if code != 0:
                    raise SystemExit("Failed to start backend container")
                container_names.append(name)
            else:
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
            if fe_docker:
                name = "dtq-frontend-run"
                stop_container(name)
                install_code = run_in_docker(
                    expected["fe"],
                    [
                        "-c",
                        "import subprocess,sys; "
                        "subprocess.check_call([sys.executable,'-m','pip','install','-e','/app/frontend_python'])",
                    ],
                )
                if install_code != 0:
                    raise SystemExit("Failed to install frontend deps in Docker")
                code = run_in_docker(
                    expected["fe"],
                    [
                        "-c",
                        (
                            "import os,subprocess,sys; "
                            f"os.environ['DTQ_BACKEND_URL']='http://host.docker.internal:{backend_port}'; "
                            "os.environ['DTQ_FRONTEND_HOST']='0.0.0.0'; "
                            f"os.environ['DTQ_FRONTEND_PORT']='{frontend_port}'; "
                            "raise SystemExit(subprocess.call([sys.executable,'-m','frontend.web_server']))"
                        ),
                    ],
                    ports=[f"{frontend_port}:{frontend_port}"],
                    detach=True,
                    name=name,
                )
                if code != 0:
                    raise SystemExit("Failed to start frontend container")
                container_names.append(name)
            else:
                fe_proc = subprocess.Popen(
                    [str(fe_venv), "-m", "frontend.web_server"],
                    cwd=str(ROOT),
                    env=env,
                )
                procs.append(fe_proc)

        backend_ok = True if args.no_backend else wait_url(health_url, 60)
        frontend_ok = True if args.no_frontend else wait_url(frontend_url, 60)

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

        while True:
            for proc in procs:
                if proc.poll() is not None:
                    raise SystemExit(proc.returncode or 1)
            for name in container_names:
                inspect = subprocess.run(
                    ["docker", "inspect", "-f", "{{.State.Running}}", name],
                    capture_output=True,
                    text=True,
                )
                if inspect.returncode != 0 or inspect.stdout.strip() != "true":
                    raise SystemExit(1)
            time.sleep(0.5)
    except KeyboardInterrupt:
        return 0
    finally:
        for proc in procs:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except Exception:
                    proc.kill()
        for name in container_names:
            stop_container(name)


if __name__ == "__main__":
    raise SystemExit(main())
