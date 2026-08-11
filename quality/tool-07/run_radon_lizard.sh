#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
# lizard works on Python 3.10 source from any host. radon may be unavailable.
if ! command -v lizard &>/dev/null; then
    echo "radon-lizard requires lizard on PATH - install with pip install lizard." >&2
    exit 1
fi
lizard complexity_sample.py
if command -v radon &>/dev/null; then
    radon cc complexity_sample.py -s
fi
