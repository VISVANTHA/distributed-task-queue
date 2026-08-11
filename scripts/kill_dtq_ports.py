#!/usr/bin/env python3
"""Force-free DTQ ports and stop related containers/processes."""

from __future__ import annotations

import subprocess
import sys


def main() -> int:
    subprocess.run(
        ["docker", "rm", "-f", "dtq-backend-run", "dtq-frontend-run"],
        capture_output=True,
    )
    if sys.platform.startswith("win"):
        ps = r"""
$ports = 8000,8080,18000,18080
foreach ($p in $ports) {
  Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue |
    ForEach-Object {
      try { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue } catch {}
    }
}
Get-CimInstance Win32_Process |
  Where-Object {
    $_.CommandLine -and (
      $_.CommandLine -match 'uvicorn' -or
      $_.CommandLine -match 'frontend\.web_server' -or
      $_.CommandLine -match 'run_distributed_queue'
    )
  } |
  ForEach-Object {
    try { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } catch {}
  }
"""
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
