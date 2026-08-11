#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v coverage &>/dev/null; then
    echo "coverage-py-beniget requires coverage on PATH — install with pip install coverage pytest beniget." >&2
    exit 1
fi
coverage run -m pytest test_combined_analysis.py
coverage report -m
python -m beniget combined_analysis.py
