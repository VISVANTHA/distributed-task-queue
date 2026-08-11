# Distributed Task Queue

A fully buildable, browser-accessible distributed task queue with:

- HTML/CSS/JavaScript frontend dashboard
- Python frontend package (CLI + Python dashboard + web server)
- Python backend package (API + queue manager + workers + task processor + scheduler)
- Shared quality validation layer (`quality/tool-01` … `quality/tool-14`)
- Exactly **20** frontend/backend Python version combination branches

## Architecture

```text
User → HTML Dashboard → Frontend Python → Backend API
  → Queue Manager → Workers → Task Processor → Result
  → Frontend Dashboard
  → Shared quality/tool-01 … tool-14
```

See [ARCHITECTURE.txt](ARCHITECTURE.txt) for details.

## Version Branch Matrix

| #  | Branch               | Frontend | Backend |
| -- | -------------------- | -------- | ------- |
| 1  | Python_FE3.9_BE3.10  | 3.9      | 3.10    |
| 2  | Python_FE3.9_BE3.11  | 3.9      | 3.11    |
| 3  | Python_FE3.9_BE3.12  | 3.9      | 3.12    |
| 4  | Python_FE3.9_BE3.13  | 3.9      | 3.13    |
| 5  | Python_FE3.10_BE3.9  | 3.10     | 3.9     |
| 6  | Python_FE3.10_BE3.11 | 3.10     | 3.11    |
| 7  | Python_FE3.10_BE3.12 | 3.10     | 3.12    |
| 8  | Python_FE3.10_BE3.13 | 3.10     | 3.13    |
| 9  | Python_FE3.11_BE3.9  | 3.11     | 3.9     |
| 10 | Python_FE3.11_BE3.10 | 3.11     | 3.10    |
| 11 | Python_FE3.11_BE3.12 | 3.11     | 3.12    |
| 12 | Python_FE3.11_BE3.13 | 3.11     | 3.13    |
| 13 | Python_FE3.12_BE3.9  | 3.12     | 3.9     |
| 14 | Python_FE3.12_BE3.10 | 3.12     | 3.10    |
| 15 | Python_FE3.12_BE3.11 | 3.12     | 3.11    |
| 16 | Python_FE3.12_BE3.13 | 3.12     | 3.13    |
| 17 | Python_FE3.13_BE3.9  | 3.13     | 3.9     |
| 18 | Python_FE3.13_BE3.10 | 3.13     | 3.10    |
| 19 | Python_FE3.13_BE3.11 | 3.13     | 3.11    |
| 20 | Python_FE3.13_BE3.12 | 3.13     | 3.12    |

Frontend and backend versions are **always different**. Same-version branches are forbidden.

Branch naming: `Python_FE<FE>_BE<BE>`

## Runtime Version Validation

Startup validates assigned interpreters and fails fast on mismatch.

## Frontend Build

Use the branch-assigned frontend Python interpreter:

```bash
cd frontend_python
py -3.9 -m build
```

Replace `3.9` with the branch FE version.

## Backend Build

Use the branch-assigned backend Python interpreter:

```bash
cd backend_python
py -3.10 -m build
```

Replace `3.10` with the branch BE version.

## Root Build

```bash
python build_all.py
```

This validates FE/BE versions, builds both packages, runs tests, and can run E2E.

## Run

```bash
python run_distributed_queue.py
```

Default local URLs (verified at runtime):

- Frontend dashboard: `http://127.0.0.1:18080/`
- Backend API: `http://127.0.0.1:18000/`
- Health: `http://127.0.0.1:18000/health`

Ports `18000`/`18080` are used by default to avoid collisions with other local apps on `8000`/`8080`. Override with `DTQ_BACKEND_PORT` / `DTQ_FRONTEND_PORT`.

## API Endpoints

| Method | Path | Description |
| ------ | ---- | ----------- |
| GET | `/` | Application info + FE/BE versions |
| GET | `/health` | Health check |
| GET | `/tasks` | List tasks |
| POST | `/tasks` | Submit task |
| GET | `/tasks/{task_id}` | Task details |
| GET | `/queue/status` | Queue statistics |
| GET | `/workers` | Worker status |
| GET | `/activity` | Activity log |

## Quality Layer

Shared only under `quality/`:

- `tool-01` … `tool-14`

Do **not** create duplicate quality tools under `frontend_python/` or `backend_python/`.

## Tests

```bash
# Frontend tests with FE Python
py -3.9 -m pytest frontend_python/tests

# Backend tests with BE Python
py -3.10 -m pytest backend_python/tests
```

## E2E Validation

```bash
python validate_e2e.py
```

Validate all 20 branches:

```bash
python scripts/validate_all_branches.py
```

## Docker

```bash
docker compose up --build
```

Docker is optional and must not replace assigned FE/BE interpreter validation for local branch validation.
