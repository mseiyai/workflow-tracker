# Workflow Tracker

A small-business application for tracking orders, quotations, and deliveries.

Current lesson: expose tasks and their summary through a read-only FastAPI backend.

Product requirements: docs/product.md
Current issue: issues/004-fastapi-read-api.md

Planned stack: React/TypeScript, FastAPI, PostgreSQL.

## Run the API locally

From the project root, create and activate a virtual environment, install the
dependencies, and start the development server.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
fastapi dev backend/app.py
```

Open [the interactive API docs](http://127.0.0.1:8000/docs) to try `GET /health`,
`GET /tasks`, and `GET /summary`. Use `/tasks?status=pending` to filter by status.
The supported statuses are `pending`, `in_progress`, and `done`.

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
