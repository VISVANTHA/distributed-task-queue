#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v pytest &>/dev/null; then
    echo "testmon requires pytest — install with pip install pytest pytest-testmon." >&2
    exit 1
fi
pytest --testmon test_util_functions.py
