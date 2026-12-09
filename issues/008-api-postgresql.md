# Issue 008: Persist the task API in PostgreSQL

Status: verified locally

## User story

As the stationery shop manager, I want task changes to survive API
restarts so that the workflow tracker remains reliable.

## Acceptance criteria

- [x] Replace runtime use of the in-memory TaskStore with PostgreSQL.
- [x] Preserve GET /tasks and its status filter.
- [x] Preserve GET /tasks/{task_id} through TaskRepository.get.
- [x] Preserve GET /summary.
- [x] Preserve POST /tasks and its 201 response.
- [x] Preserve PATCH /tasks/{task_id}/status.
- [x] Preserve existing 404 and 422 behavior.
- [x] Do not load data/tasks.json during normal API startup.
- [x] Add a TaskRepository that owns SQLAlchemy task queries.
- [x] Give each database-backed HTTP request a separate SQLAlchemy Session.
- [x] Commit successful create and update operations.
- [x] Return database-generated task IDs.
- [x] PostgreSQL data survives creating a new application instance.
- [x] Integration tests use workflow_tracker_test, never the development database.
- [x] Reset task rows before each integration test.
- [x] Apply Alembic migrations to the test database before running tests.
- [x] Existing pure unit tests and the frontend build still pass.
- [x] No schema change or new Alembic revision is required.
- [x] Do not modify data/tasks.json.

## Out of scope

- Docker and Docker Compose
- Authentication or users
- Pagination
- Deleting tasks
- Changing API response shapes
- Frontend redesign
- Deployment

## Verification

- alembic check
- python -m unittest discover -s tests -v
- npm run build
- Manual restart-persistence check
- git diff --check
- git diff -- data/tasks.json

## Evidence

- Read-only queries confirmed that `workflow_tracker` and
  `workflow_tracker_test` are both at Alembic head `ecdbace678a1`.
- With `TEST_DATABASE_URL` pointing to `workflow_tracker_test`, the focused API
  suite passed 25 tests and the full backend suite passed 41 tests.
- Integration tests covered existing, missing, and out-of-range task IDs,
  status filtering and updates, NUL-title validation, and POST/PATCH
  persistence across application instances. Tests used generated IDs.
- A live API process backed by `workflow_tracker_test` returned HTTP 201 on
  POST. After restarting the process, GET returned HTTP 200 with the same task.
- Read-only review checks confirmed the task-detail response and exact 404
  body. Default app startup and health passed with JSON loading disabled.
- `alembic check` reported no new upgrade operations. The frontend
  `npm run build` and both summary CLI invocations passed.
- `git diff HEAD --check` passed. The schema and migrations had no diff, and
  `data/tasks.json` matched `HEAD` byte for byte.

## Completion checkpoint

- [x] Development and test databases have the required migrations.
- [x] Cleanup is restricted to `workflow_tracker_test`.
- [x] Each database-backed request receives its own session.
- [x] SQL queries live in the repository.
- [x] Successful writes commit. POST returns the database-generated ID.
- [x] Existing API shapes, validation, filtering, and error responses are preserved.
- [x] List, detail, and summary endpoints reflect writes.
- [x] Integration tests use isolated fixtures and generated IDs.
- [x] A created task survives a new app instance and a process restart.
- [x] Normal API startup does not load `data/tasks.json`.
- [x] The backend suite and frontend build pass.
- [x] No migration or JSON fixture change was introduced.
- [x] The complete diff is reviewed and evidence is recorded.

**Next lesson:** Containerize FastAPI and PostgreSQL with Docker Compose.

Do not commit.
