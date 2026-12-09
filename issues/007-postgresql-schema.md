# Issue 007: Add the initial PostgreSQL schema

Status: verified

## User story

As the shop manager, I want workflow tasks stored in a relational
database so that they can eventually survive API restarts.

## Acceptance criteria

- [x] Existing backend tests and the frontend build pass.
- [x] PostgreSQL is running and the local connection works.
- [x] SQLAlchemy and Alembic read `DATABASE_URL`.
- [x] Credentials are not committed.
- [x] The initial migration was reviewed before application.
- [x] The database is at Alembic `head`.
- [x] `alembic check` reports no pending changes.
- [x] Required columns, constraints, and the status index exist.
- [x] The seed command imports the four tasks into an empty table.
- [x] Running the seed again does not duplicate rows.
- [x] The timestamp migration was reviewed and applied.
- [x] Existing rows have non-null timestamps.
- [x] FastAPI still uses the existing in-memory store.
- [x] `data/tasks.json` remains unchanged.
- [x] The complete diff and verification evidence are reviewed.

## Out of scope

- Connecting API endpoints to PostgreSQL
- Docker or Docker Compose
- Authentication
- Frontend changes
- Editing data/tasks.json
- Deploying the database

## Evidence

- Backend: `.venv/bin/python -m unittest discover -s tests -v` passed all 34
  tests. The focused seed test covered the empty-table and non-empty-table paths.
- Frontend: `npm run build` passed in `frontend/`.
- Read-only inspection of the local `workflow_tracker` database confirmed
  Alembic revision `ecdbace678a1` at head, following initial revision `0001`.
  `alembic check` reported no new upgrade operations.
- The typed SQLAlchemy 2 model and live table agree. The table has a
  database-generated integer identity primary key, `title VARCHAR(120) NOT NULL`,
  a required status limited to `pending`, `in_progress`, and `done`, and
  `ix_tasks_status`. The timestamp revision adds a required, timezone-aware
  `created_at` with a `now()` default. All four rows have non-null timestamps.
- Fresh PostgreSQL verification (user-reported): `alembic upgrade head`
  reached `ecdbace678a1 (head)`, and `alembic check` reported
  `No new upgrade operations detected.` The first seed run printed
  `Inserted 4 tasks.` The second printed `No tasks inserted.` The row
  comparison passed, with final totals of two pending, one in progress,
  and one done.
- The API still uses the in-memory store. The SHA-1 blob hash of
  `data/tasks.json` matches its pre-implementation value.
- The complete Issue 007 diff was reviewed. The dependency-pin finding was
  resolved, and `git diff HEAD --check` passed.

Do not commit.
