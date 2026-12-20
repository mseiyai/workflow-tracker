# Workflow Tracker

A small-business application for tracking orders, quotations, and deliveries.

Current lesson: add user authentication.

Product requirements: docs/product.md
Current issue: issues/012-user-authentication.md

Planned stack: React/TypeScript, FastAPI, PostgreSQL.

## Run the API and PostgreSQL with Docker Compose

From the project root, copy `.env.example` to `.env` if `.env` does not already
exist. Set `POSTGRES_PASSWORD` in the ignored `.env` to a URL-safe password
because Compose inserts it into the API's database URL. For a fresh database,
you can generate a suitable value with `openssl rand -hex 24`. Keep the same
password when reusing a volume because PostgreSQL applies it during initial
database setup.

Set `AUTH_SECRET_KEY` in the ignored `.env` to a separate random signing secret.
For local development, generate one with `openssl rand -hex 32`. Do not reuse a
database password or commit the signing secret.

`POSTGRES_DB` defaults to `workflow_tracker` for PostgreSQL, the API, and the
seed service. If an existing volume uses a different database name, set
`POSTGRES_DB` to its exact name in `.env`. The API and seed service pass the
name to the driver separately from the URL, so names such as `orders?archive`
work as written. Changing this setting does not rename or create a database
on an initialized volume.

Validate the configuration and build the API image:

```bash
docker compose config --quiet
docker compose build
```

Start both services and wait for their health checks after reviewing the configuration:

```bash
docker compose up -d --wait
docker compose ps
curl --fail --show-error http://127.0.0.1:8001/health
docker compose exec api alembic current
```

Compose waits for PostgreSQL before starting the API container. Its entrypoint
applies Alembic migrations before launching FastAPI. The combined container
serves the dashboard at <http://127.0.0.1:8001> and the API docs at
<http://127.0.0.1:8001/docs>.

```bash
docker compose logs -f api db
docker compose exec api sh
docker compose down  # Stop and retain the database volume
```

To load sample tasks, build the API image as shown above and run the one-shot
seed service. It starts PostgreSQL if needed, waits for it to become healthy,
and applies migrations before seeding. A PostgreSQL advisory lock ensures
that the API and seed service apply migrations one at a time. The command
exits after seeding and leaves any existing tasks alone, so it is safe to run
again.

```bash
docker compose --profile tools run --rm seed
```

Create the first local user from an interactive terminal. The command reads the
password twice without displaying it and stores only an Argon2 hash.

```bash
docker compose exec api python -m backend.create_user owner
```

Sign in, then use the returned access token to verify authenticated persistence:

```bash
read -r -s -p 'Password: ' LOGIN_PASSWORD
printf '%s' "$LOGIN_PASSWORD" | curl --fail --show-error \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode 'username=owner' --data-urlencode 'password@-' \
  http://127.0.0.1:8001/auth/token
unset LOGIN_PASSWORD
export ACCESS_TOKEN='COPY_THE_RETURNED_ACCESS_TOKEN'
curl --fail --show-error -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H 'Content-Type: application/json' --data '{"title":"Compose persistence check"}' \
  http://127.0.0.1:8001/tasks
docker compose down
docker compose up -d --wait
```

Set `TASK_ID` to the returned ID, then verify that the response has the same
ID, title, and status. `docker compose down` retains the `postgres_data`
volume. Avoid `docker compose down -v`, which deletes it.

```bash
curl --fail --show-error -H "Authorization: Bearer $ACCESS_TOKEN" \
  "http://127.0.0.1:8001/tasks/${TASK_ID}"
```

Run the host tests below and `(cd frontend && npm run build)` to verify the
existing backend and dashboard. Finish with `git diff --check`.

## Run the dashboard and API locally

From the project root, create and activate a virtual environment and install the
dependencies. Make sure PostgreSQL is running and the intended database exists.
Set `DATABASE_URL` for your instance, apply the migrations, and start FastAPI.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg:///workflow_tracker
export AUTH_SECRET_KEY="$(openssl rand -hex 32)"
python -m alembic upgrade head
python -m backend.create_user owner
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
`http://localhost:5173` and `http://127.0.0.1:5173`. During development, Vite
proxies the dashboard's relative API requests to `http://127.0.0.1:8001`. To
use a different API origin, copy `frontend/.env.example` to `frontend/.env`,
set `VITE_API_URL`, and restart Vite. Production builds use same-origin API
requests by default.

Open [the interactive API docs](http://127.0.0.1:8001/docs) to try these routes:

| Route | Request and response |
| --- | --- |
| `GET /health` | Returns the API health status. |
| `GET /version` | Returns the first 12 characters of the deployed commit, or `local`. |
| `POST /auth/token` | Accepts form-encoded username and password and returns a 30-minute bearer token. |
| `GET /auth/me` | Returns the authenticated user's public fields. |
| `GET /tasks` | Lists tasks in order. Optionally filter with `?status=pending`. |
| `GET /tasks/{task_id}` | Returns one task, or HTTP 404 if it does not exist. |
| `GET /summary` | Returns task counts for the current store. |
| `POST /tasks` | Takes `{"title":"Prepare invoice"}`. Returns the new pending task with HTTP 201. |
| `PATCH /tasks/{task_id}/status` | Takes `{"status":"done"}`. Returns the updated task with HTTP 200, or HTTP 404 if it does not exist. |

Task and summary routes require `Authorization: Bearer TOKEN`. Health, version,
login, API documentation, and frontend files remain public. Browser tokens are
held in memory only and disappear on sign-out, a protected HTTP 401 response,
refresh, or tab closure.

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
deletes all task and user rows before each integration case. Use this database only for
tests.

```bash
createdb workflow_tracker_test  # Once, if the database does not already exist
export TEST_DATABASE_URL=postgresql+psycopg:///workflow_tracker_test
export AUTH_SECRET_KEY=test-only-auth-secret-key-with-at-least-32-characters
python -m unittest discover -s tests -p 'test_auth*.py' -v
python -m unittest discover -s tests -p 'test_bootstrap_user.py' -v
python -m unittest discover -s tests -p 'test_api*.py' -v
python -m unittest discover -s tests -v
(cd frontend && npm run build)
(cd frontend && npm run test:browser)
```

Without `TEST_DATABASE_URL`, the API integration tests are skipped and the pure
unit tests still run. Frontend browser tests require Chrome or Chromium; set
`BROWSER` to its executable if it is not discoverable on `PATH`.

## PostgreSQL schema and seed

Set `DATABASE_URL` in the shell before running Alembic or the seed command.
See `.env.example` for a local Psycopg 3 URL. From the project root, after
reviewing the migration, run the following against your intended database:

```bash
python -m alembic upgrade head
python -m backend.seed
python -m backend.create_user owner
```

The optional seed command imports the JSON fixture into an empty `tasks` table.
`data/tasks.json` also supplies the standalone CLI examples.

## Deploy on Render

The root `render.yaml` Blueprint defines a free Docker web service and a free
PostgreSQL 17 database in Frankfurt. The database permits private-network
connections only. Render injects its private connection string as
`DATABASE_URL`; the application normalizes that URL for Psycopg 3. Do not add a
public database IP allow rule or commit database credentials.

Before creating or updating a Blueprint, verify the branch locally and wait for
all GitHub Actions checks to pass:

```bash
render blueprints validate render.yaml
docker build --tag workflow-tracker:render .
git status --short
```

After merging to `main`, create the Blueprint from that branch in an authorized
Render workspace. The web service tracks `main`, where GitHub Actions runs on
every push. The checks include starting the built image with a temporary
PostgreSQL database and fetching the dashboard, a compiled asset, and an API
response. To run the same check locally, build the image with the command above
and run `bash tests/smoke_image.sh workflow-tracker:render`.
Run it again with `--bootstrap` to verify first-user provisioning on a fresh,
disposable database.

Render automatically deploys commits after their CI checks pass. The service
applies Alembic migrations under the existing PostgreSQL advisory lock, binds to
Render's `PORT`, and uses `/health` as its health check. No manual seed is
required. The Blueprint generates `AUTH_SECRET_KEY`; it is never stored in the
repository.

After deployment, replace the example URL and verify HTTPS, the dashboard, the
API, and the deployed commit:

```bash
export APP_URL=https://workflow-tracker-example.onrender.com
curl --fail --show-error "$APP_URL/"
curl --fail --show-error "$APP_URL/health"
curl --fail --show-error "$APP_URL/version"
curl --fail --show-error -H "Authorization: Bearer $ACCESS_TOKEN" "$APP_URL/tasks"
curl --fail --show-error -H "Authorization: Bearer $ACCESS_TOKEN" "$APP_URL/summary"
git rev-parse --short=12 HEAD
```

Create a non-sensitive test task, record its returned ID, restart the web
service without replacing the database, and fetch that task again to verify
persistence. Confirm that `/version` matches the intended commit before using
the deployment.

### Provision the first Render user

Render's free web service has no interactive shell. Provision the initial user
from the service's environment after a build containing this feature is ready.
Generate the hash in a private local terminal from the repository root with the
project virtual environment active and its requirements installed:

```bash
python -m backend.generate_password_hash
```

Enter and confirm a strong, unique password at the hidden prompts. Copy the
complete Argon2id hash that the command prints and treat it as a secret. Keep
the hash and password out of Git, `render.yaml`, shared terminal output, and
deployment logs.

1. In the Render Dashboard, select the `workflow-tracker` **web service**, open
   **Environment**, and edit **Environment Variables**.
2. Add `BOOTSTRAP_USERNAME` with the desired username. Add
   `BOOTSTRAP_PASSWORD_HASH` with the complete hash as the literal value,
   including every dollar sign. Leave it unquoted and keep the plaintext
   password on your local side.
3. Save both changes together with **Save and deploy** to use the existing build
   containing this feature. Startup applies migrations, then creates the account
   if the entire users table is empty. A populated table, including one with
   only inactive users, is left untouched. Invalid or incomplete settings stop
   startup with a redacted error.
4. Once healthy, open the dashboard over HTTPS and sign in with the username
   and original password. Remove **both** bootstrap variables, save with
   **Save and deploy**, and verify that the same account still signs in.
   Delete the variables rather than leaving empty values. Leaving a valid pair
   configured could provision that identity again if the users table is later
   emptied or the database is replaced.

Keep both services on their Free plans and use the existing private database
connection. See [Render's environment settings](https://render.com/docs/configure-environment-variables)
and [Free service limitations](https://render.com/docs/free).

Local verification used disposable PostgreSQL databases. The provisioning tests
covered concurrent startup, account and task preservation, and redacted
configuration and database errors. Both container smoke modes passed, including
first login on a freshly migrated database with `--bootstrap`.

### Deployment limitations

- Authentication does not yet provide roles, per-user task ownership, tenant
  isolation, token revocation, refresh tokens, or password reset.
- [Render Free Postgres](https://render.com/docs/free#free-postgres) becomes
  inaccessible 30 days after creation. Render deletes the database and its
  data 14 days later unless the database is upgraded to a paid plan. The free
  plan has no managed backups. Export any test data you want to keep before
  the database expires.
- `/health` reports process health; task reads are the database connectivity check.
- Migrations run during container startup, so a migration failure prevents the
  new web instance from becoming healthy.
- The Blueprint intentionally provides no custom domain or public database access.

### Rollback

In the Render Dashboard, open the service's **Deploys** page and select
**Rollback** on a known-good deploy. The [free web service plan](https://render.com/docs/free#free-web-services)
supports rollback to the two most recent previous deploys. If the known-good
deploy is older, revert the offending change on the linked branch and deploy
the revert after its CI checks pass.

Do not delete or recreate the PostgreSQL resource, and do not run an Alembic
downgrade unless a separately reviewed migration rollback requires it. After
the prior commit becomes healthy, check `/version`, read an existing task, and
exercise task creation and filtering. If the previous image cannot start with
the current schema, stop and prepare a forward-compatible fix instead of
performing a destructive database change.

A [Dashboard rollback](https://render.com/docs/rollbacks#reenabling-automatic-deploys)
disables automatic deploys. Once the underlying issue is resolved, open the
service's **Settings** page and set **Auto-Deploy** back to
**After CI Checks Pass**.
