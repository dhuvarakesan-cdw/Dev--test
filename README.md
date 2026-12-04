# Dev Bug Test

## Local development and pilot

Working defaults for ARC-OQ-002 and ARC-OQ-003, pending architecture
approval: Node.js 22.23.5 with npm 10.8.2, and Python 3.13.18. Tool and
library versions are pinned in `frontend/package.json`,
`frontend/package-lock.json`, and `backend/requirements.txt`.

From the repository root, create the backend environment and build the
self-contained frontend:

```sh
python -m venv backend/.venv
. backend/.venv/bin/activate
python -m pip install -r backend/requirements.txt
(cd frontend && npm ci && npm run build)
```

- **Frontend development:** `cd frontend && npm run dev`.
- **Backend preview:** `python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000` from the root. `GET /api/health` works before the frontend is built.
- **Pilot:** Stop the preview first if it is running. From the root, run `python -m uvicorn backend.api.main:pilot_app --host 127.0.0.1 --port 8000 --no-access-log`, then open `http://127.0.0.1:8000`. Use one dedicated browser profile and one active app tab. The pilot serves static files only.

The current artifact is `frontend/dist`; `frontend/dist.previous` is the
working location for a retained build. If the console reports that the
build is unavailable, build or restore `frontend/dist` before proceeding.
To switch to a retained build, stop the server, swap the directories, and
restart at the same URL. Keep the same browser profile and site data.

## Scaffold checks

Run frontend commands from `frontend/`. Activate the backend environment
before running backend checks:

| Area | Check | Command |
| --- | --- | --- |
| Frontend | Build | `npm run build` |
| Frontend | Lint | `npx eslint . -f json -o eslint-report.json` |
| Frontend | Tests (no frontend unit-testable criterion in this scaffold) | `npx jest --coverage --coverageReporters=json-summary --json --outputFile=jest.json` |
| Backend | Lint (from `backend/`) | `ruff check . --output-format=json --output-file=ruff-report.json` |
| Backend | Tests (from repository root) | `python -m pytest backend --json-report --json-report-file=backend/pytest.json --cov=backend --cov-report=json:backend/pytest-coverage.json` |
