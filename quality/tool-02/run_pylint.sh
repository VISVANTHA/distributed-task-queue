#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v pylint &>/dev/null; then
    echo "pylint requires pylint on PATH - install with pip install pylint." >&2
    exit 1
fi
# Scan Python 3.10 target source with pylint --py-version=3.10
pylint lint_violations.py --py-version=3.10 --output-format=json || true
