#!/usr/bin/env python3
import os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
script = ROOT / "run_coverage_beniget.sh"
bash = Path(r"C:\Program Files\Git\bin\bash.exe")
if bash.exists():
    raise SystemExit(subprocess.call([str(bash), str(script)], cwd=str(ROOT)))
raise SystemExit(subprocess.call(["bash", str(script)], cwd=str(ROOT)))
