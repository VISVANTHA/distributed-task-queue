#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! python -c "import beniget" &>/dev/null; then
    echo "beniget requires beniget on PATH — install with pip install beniget." >&2
    exit 1
fi
python -m beniget def_use_analysis.py
