# Workflow Tracker

A small-business application for tracking orders, quotations, and deliveries.

Current lesson: display tasks and their summary in a read-only dashboard.

Product requirements: docs/product.md
Current issue: issues/005-react-dashboard.md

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

Open [the interactive API docs](http://127.0.0.1:8001/docs) to try `GET /health`,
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
