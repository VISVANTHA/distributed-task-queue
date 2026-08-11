# pylint — Python 3.10

Lint fixture for pylint on Python 3.10 source only (branch-root layout).

- `lint_violations.py` — intentional violations (unused vars, missing docstrings, camelCase names, bare except).
- `run_pylint.sh` — runs pylint with `--py-version=3.10`.
- `trigger.yaml` — language_version: "3.10".

Run:
```
bash run_pylint.sh
```
