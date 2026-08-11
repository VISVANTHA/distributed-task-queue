#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v pytest &>/dev/null; then
    echo "pymcdc requires pytest on PATH — install with pip install pytest." >&2
    exit 1
fi
pytest test_mcdc_decision.py -v
