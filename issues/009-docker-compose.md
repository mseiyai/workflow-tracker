# Issue 009: Run the API and PostgreSQL with Docker Compose

Status: ready

## User story

As the Workflow Tracker developer, I want one reproducible command to
start the API and database so that development does not depend on
manually configured host services.

## Acceptance criteria

- [x] Build the FastAPI image from `python:3.13-slim`.
- [x] Install dependencies before copying application source.
- [x] Run the API and seed processes as the non-root `appuser`.
- [x] Exclude `.env`, `.git`, virtual environments, caches, and frontend dependencies from the image.
- [x] Define `api` and `db` services without source bind mounts.
- [x] Use `postgres:17-alpine` and mount a named volume at `/var/lib/postgresql/data`.
- [x] Keep PostgreSQL's port unpublished and bind the API to `127.0.0.1:8001`.
- [x] Require `POSTGRES_PASSWORD` from the ignored `.env` or local environment.
- [x] Keep credentials out of Git and the image.
- [x] Connect the API and seed service to `db:5432`.
- [x] Share the database name across services and preserve literal names containing `?` or `=`.
- [x] Wait for PostgreSQL's `pg_isready` check before starting the API or seed service.
- [x] Serialize Alembic upgrades and complete them before FastAPI or seeding starts.
- [x] Handle shutdown signals during migrations and run the final command as PID 1.
- [x] Verify `GET /health` with a Python standard-library health check.
- [x] Reuse the API image for a one-shot `seed` service in the `tools` profile.
- [x] Run `python -m backend.seed` without starting FastAPI or publishing ports.
- [x] Repeat seeding without changing existing tasks.
- [x] Verify that the local React dashboard works with the containerized API.
- [x] Verify that a task written through the rebuilt API survives replacement of both containers.
- [x] Verify that a task survives `docker compose down` followed by `docker compose up`.
- [x] Preserve the named volume and avoid `docker compose down -v`.
- [x] Keep test migrations on the validated test database even with an inherited override.
- [x] Existing backend tests and the frontend build still pass.
- [x] Document start, stop, logs, shell, seed, and verification commands.
- [x] Do not modify `data/tasks.json`.

## Out of scope

- Publishing images
- GitHub Actions
- Kubernetes
- Production deployment
- Containerizing the React frontend
- Changing the API contract

## Verification

- docker compose config --quiet
- docker compose build
- docker compose up -d
- docker compose ps
- curl http://127.0.0.1:8001/health
- docker compose exec api alembic current
- Persistence check after docker compose down/up
- Existing backend tests
- npm run build
- git diff --check

## Evidence

- Compose validated with and without the `tools` profile. The API image built,
  and the running API used that image as `appuser`. PostgreSQL was reachable
  at `db:5432` without a host port mapping.
- Both services became healthy. `GET /health` returned `{"status":"ok"}`,
  and `alembic current` reported `ecdbace678a1 (head)`.
- Two one-shot seed runs both reported `No tasks inserted.` against the
  populated database. Neither run started FastAPI.
- Task `7` survived forced replacement of both containers and was returned
  with the same title and status. The named volume stayed mounted throughout.
- The developer confirmed that the local React dashboard worked with the
  containerized API and that a created task survived `docker compose down`
  followed by `docker compose up`.
- All 44 host backend tests and the frontend build passed. The deployment
  review found no password in tracked files or the API image environment.
  Alembic revisions and `data/tasks.json` matched Lesson 8.

## Completion checkpoint

- [x] Compose configuration validates.
- [x] The API image builds successfully.
- [x] The API runs as a non-root user.
- [x] PostgreSQL is reachable through `db`, with no published database port.
- [x] Both services become healthy.
- [x] Migrations finish before FastAPI starts.
- [x] The container database reaches `ecdbace678a1` at head.
- [x] Seeding is repeatable without duplicate tasks.
- [x] The local React dashboard works with the containerized API.
- [x] A created task survives API replacement.
- [x] The task also survives `docker compose down` followed by `up`.
- [x] The optional seed service works without starting another API.
- [x] Host backend tests and the frontend build pass.
- [x] Secrets remain ignored, untracked, and outside the image.
- [x] The JSON fixture and migrations remain unchanged.
- [x] The complete diff is reviewed and evidence is recorded.

Do not commit.
