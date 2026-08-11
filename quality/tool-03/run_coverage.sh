#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v coverage &>/dev/null; then
    echo "coverage requires coverage on PATH — install with pip install coverage pytest." >&2
    exit 1
fi
coverage run -m pytest test_calculator.py
coverage report -m
