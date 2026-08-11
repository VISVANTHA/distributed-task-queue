#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v pip-audit &>/dev/null; then
    echo "pip-audit requires pip-audit on PATH - install with pip install pip-audit." >&2
    exit 1
fi
# Exit 0 when vulnerabilities are found (expected for this fixture).
pip-audit -r requirements.txt --format json || true
