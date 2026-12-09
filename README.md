# Workflow Tracker

A small-business application for tracking orders, quotations, and deliveries.

Current lesson: persist API tasks in PostgreSQL.

Product requirements: docs/product.md
Current issue: issues/008-api-postgresql.md

Planned stack: React/TypeScript, FastAPI, PostgreSQL.

## Run the dashboard and API locally

From the project root, create and activate a virtual environment and install the
dependencies. Make sure PostgreSQL is running and the intended database exists.
Set `DATABASE_URL` for your instance, apply the migrations, and start FastAPI.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg:///workflow_tracker
python -m alembic upgrade head
python -m backend.seed  # Optional sample tasks for an empty database
fastapi dev backend/app.py --port 8001
```

The frontend requires Node.js 20.19 or later in the 20.x series, or Node.js
22.12 or later. In a second terminal, start Vite from the project root.

```bash
cd frontend
npm ci
npm run dev -- --port 5173 --strictPort
```

Open [the dashboard](http://localhost:5173). The API allows requests from
`http://localhost:5173` and `http://127.0.0.1:5173`. The dashboard uses
`http://localhost:8001` by default. To set a different API URL, copy
`frontend/.env.example` to `frontend/.env`, update `VITE_API_URL`, and restart Vite.

Open [the interactive API docs](http://127.0.0.1:8001/docs) to try these routes:

| Route | Request and response |
| --- | --- |
| `GET /health` | Returns the API health status. |
| `GET /tasks` | Lists tasks in order. Optionally filter with `?status=pending`. |
| `GET /tasks/{task_id}` | Returns one task, or HTTP 404 if it does not exist. |
| `GET /summary` | Returns task counts for the current store. |
| `POST /tasks` | Takes `{"title":"Prepare invoice"}`. Returns the new pending task with HTTP 201. |
| `PATCH /tasks/{task_id}/status` | Takes `{"status":"done"}`. Returns the updated task with HTTP 200, or HTTP 404 if it does not exist. |

The supported statuses are `pending`, `in_progress`, and `done`. Creation
trims surrounding whitespace from the title, which must contain 1–120
characters after trimming. Invalid input and unexpected body fields return
HTTP 422. PostgreSQL generates unique integer task IDs.

The API reads from PostgreSQL. Successful writes are visible to subsequent
requests and survive API restarts. The dashboard displays tasks and counts from
the API.

## Run the task summary

From the project root, run `python3 backend/summary.py`.
From the `backend` directory, run `python3 summary.py`.

Example output for the supplied tasks

```text
Total: 4
Pending: 2
In progress: 1
Done: 1
Open: 3
```

## List tasks by status

From the project root, run `python3 -m backend.tasks` to list all tasks.
Run `python3 -m backend.tasks --status pending` to list only pending tasks.

## Run the tests

Create a dedicated PostgreSQL database named `workflow_tracker_test` before
running integration tests. The suite applies existing Alembic migrations and
deletes all task rows before each integration case. Use this database only for
tests.

```bash
createdb workflow_tracker_test  # Once, if the database does not already exist
export TEST_DATABASE_URL=postgresql+psycopg:///workflow_tracker_test
python -m unittest discover -s tests -p 'test_api*.py' -v
python -m unittest discover -s tests -v
```

Without `TEST_DATABASE_URL`, the API integration tests are skipped and the pure
unit tests still run.

## PostgreSQL schema and seed

Set `DATABASE_URL` in the shell before running Alembic or the seed command.
See `.env.example` for a local Psycopg 3 URL. From the project root, after
reviewing the migration, run the following against your intended database:

```bash
python -m alembic upgrade head
python -m backend.seed
```

The optional seed command imports the JSON fixture into an empty `tasks` table.
`data/tasks.json` also supplies the standalone CLI examples.
