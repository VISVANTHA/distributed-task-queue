#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v crosshair &>/dev/null; then
    echo "crosshair requires crosshair-tool — install with pip install crosshair-tool." >&2
    exit 1
fi
crosshair check contract_examples.py
