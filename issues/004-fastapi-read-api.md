# Issue 004: Expose tasks through a read-only HTTP API

Status: verified locally

## User story

As the shop owner, I want the workflow tracker's task list and summary
available over HTTP so that a browser dashboard can consume them later.

## Acceptance criteria

- Create `backend/app.py` containing a FastAPI application.
- `GET /health` returns HTTP 200 and `{"status": "ok"}`.
- `GET /tasks` returns all tasks in their existing order.
- `GET /tasks?status=<status>` reuses the existing filtering function.
- Valid statuses are `pending`, `in_progress`, and `done`.
- An unsupported status produces HTTP 422.
- `GET /tasks/{task_id}` accepts an integer task ID and returns HTTP 200
  with the matching task object.
- A missing task ID match returns HTTP 404 and `{"detail": "Task not found"}`.
- `GET /summary` reuses the existing summary function.
- Add API tests in `tests/test_api.py`.
- Record Python dependencies in `requirements.txt`.
- Document local startup and `/docs` in `README.md`.
- All existing tests continue to pass.
- `data/tasks.json` is not modified.

## Out of scope

- Creating, editing, or deleting tasks
- Authentication
- CORS configuration
- React
- PostgreSQL
- Docker
- Deployment

## Verification

Issue 004 status: Implemented and verified in the working tree.
Branch: feature/004-fastapi-read-api
Focused test command and result: python -m unittest discover -s tests -p "test_api.py" -v — 7 passed.
Full test command and result: python -m unittest discover -s tests -v — 19 passed.
Manual endpoints checked: Earlier live checks returned 200 for /health, /tasks, /tasks?status=pending, /summary, and /docs, and 422 for /tasks?status=cancelled. /tasks/{task_id} was verified by automated tests.
Data-file verification: data/tasks.json matches HEAD and its SHA-256 was identical before and after testing.
Outstanding findings: No actionable code findings. The P2 and P3 fixes are unstaged, and tests/test_requirements.py is untracked.
Commit created: no

## Evidence

Not yet verified.
