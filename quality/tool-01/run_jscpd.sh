#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v npx &>/dev/null; then
    echo "jscpd requires Node.js - install Node.js to enable (npx not found)." >&2
    exit 1
fi
npx --yes jscpd@4.2.5 --format python --min-lines 5 --min-tokens 50 --reporters console,json .
