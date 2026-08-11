#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v cosmic-ray &>/dev/null; then
    echo "cosmic-ray requires cosmic-ray on PATH — install with pip install cosmic-ray." >&2
    exit 1
fi
cosmic-ray exec cosmic-ray.toml
