#!/usr/bin/env python3
"""Run a Python command inside an official python:<version>-slim container.

Used when a required local interpreter (e.g. 3.13) is unavailable.
The container Python version is the assigned FE/BE version — not a silent upgrade.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parent.parent


def ensure_image(version: str) -> None:
    image = f"python:{version}-slim"
    subprocess.run(["docker", "image", "inspect", image], check=False, capture_output=True)
    result = subprocess.run(["docker", "image", "inspect", image], capture_output=True)
    if result.returncode != 0:
        subprocess.run(["docker", "pull", image], check=True)


def run_in_docker(
    version: str,
    args: List[str],
    ports: Optional[List[str]] = None,
    detach: bool = False,
    name: Optional[str] = None,
) -> int:
    ensure_image(version)
    image = f"python:{version}-slim"
    docker_args = [
        "docker",
        "run",
        "--rm",
        "--add-host=host.docker.internal:host-gateway",
        "-v",
        f"{str(ROOT)}:/app",
        "-w",
        "/app",
        "-e",
        "PYTHONPATH=/app/backend_python/src:/app/frontend_python/src:/app",
        "-e",
        f"DTQ_BACKEND_URL={os.environ.get('DTQ_BACKEND_URL', 'http://host.docker.internal:18000')}",
        "-e",
        f"DTQ_BACKEND_HOST={os.environ.get('DTQ_BACKEND_HOST', '0.0.0.0')}",
        "-e",
        f"DTQ_BACKEND_PORT={os.environ.get('DTQ_BACKEND_PORT', '18000')}",
        "-e",
        f"DTQ_FRONTEND_HOST={os.environ.get('DTQ_FRONTEND_HOST', '0.0.0.0')}",
        "-e",
        f"DTQ_FRONTEND_PORT={os.environ.get('DTQ_FRONTEND_PORT', '18080')}",
    ]
    if detach:
        docker_args.append("-d")
    if name:
        docker_args.extend(["--name", name])
    for mapping in ports or []:
        docker_args.extend(["-p", mapping])
    docker_args.extend([image, "python", *args])
    print("+", " ".join(docker_args))
    return subprocess.call(docker_args)


def docker_python_version(version: str) -> str:
    ensure_image(version)
    result = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            f"python:{version}-slim",
            "python",
            "-c",
            "import sys; print('.'.join(map(str, sys.version_info[:3])))",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--publish", action="append", default=[])
    parser.add_argument("py_args", nargs=argparse.REMAINDER)
    ns = parser.parse_args()
    args = ns.py_args
    if args and args[0] == "--":
        args = args[1:]
    return run_in_docker(ns.version, args, ns.publish)


if __name__ == "__main__":
    raise SystemExit(main())
