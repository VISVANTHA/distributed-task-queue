#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v python &>/dev/null && ! command -v python3 &>/dev/null; then
    echo "pydriller requires python3 - install Python to enable." >&2
    exit 1
fi
PYTHON=python3
command -v python3 &>/dev/null || PYTHON=python
$PYTHON -c "import pydriller" 2>/dev/null || {
    echo "pydriller package missing - install with pip install pydriller." >&2
    exit 1
}
$PYTHON run_pydriller.py
