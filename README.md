# Workflow Tracker

A small-business application for tracking orders, quotations, and deliveries.

Current lesson: create tasks and update their status through the API.

Product requirements: docs/product.md
Current issue: issues/006-task-write-api.md

Planned stack: React/TypeScript, FastAPI, PostgreSQL.

## Run the dashboard and API locally

From the project root, create and activate a virtual environment, install the
dependencies, and start the FastAPI development server.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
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
HTTP 422. New IDs start one above the highest existing ID, or at 1 for an
empty store.

The API loads `data/tasks.json` into memory at startup. API reads reflect
successful writes immediately, and restarting the API resets the data to
the JSON seed. The dashboard displays tasks and counts from the API.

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

From the project root, run `python3 -m unittest discover -s tests -v`.

## PostgreSQL schema and seed

Set `DATABASE_URL` in the shell before running Alembic or the seed command.
See `.env.example` for a local Psycopg 3 URL. From the project root, after
reviewing the migration, run the following against your intended database:

```bash
python -m alembic upgrade head
python -m backend.seed
```

The seed command imports the JSON fixture into an empty `tasks` table.
FastAPI still uses the in-memory store.
