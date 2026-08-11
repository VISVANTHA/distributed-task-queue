#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if ! command -v bandit &>/dev/null; then
    echo "semgrep-bandit requires bandit on PATH - install with pip install bandit." >&2
    exit 1
fi
if ! command -v semgrep &>/dev/null; then
    echo "semgrep-bandit requires semgrep on PATH - install with pip install semgrep." >&2
    exit 1
fi
bandit -r sast_fixture.py -f json || true
semgrep --config auto sast_fixture.py --json || true
