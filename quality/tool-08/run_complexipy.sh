#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v complexipy &>/dev/null; then
    echo "cognitive-ast requires complexipy — install with pip install complexipy." >&2
    exit 1
fi
complexipy complexity_sample.py
