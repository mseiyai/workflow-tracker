# Workflow Tracker

A small-business application for tracking orders, quotations, and deliveries.

Current lesson: build a Python command that summarizes example tasks.

Product requirements: docs/product.md
Current issue: issues/001-task-summary.md

Planned stack: React/TypeScript, FastAPI, PostgreSQL.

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
