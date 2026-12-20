# Issue 012: Authenticate Workflow Tracker users

Status: ready

## User story

As the owner of a small business, I want Workflow Tracker to require
sign-in so that anonymous internet users cannot read or change tasks.

## Acceptance criteria

- Add a users table with id, username, password_hash, and is_active.
- Store normalized lowercase usernames.
- Enforce a named unique constraint on username.
- Hash passwords with Argon2.
- Never store, log, or return plaintext passwords.
- Add POST /auth/token using form-encoded credentials.
- Return a short-lived signed bearer token.
- Include sub, iss, aud, iat, and exp claims.
- Require and validate all mandatory JWT claims.
- Add GET /auth/me.
- Protect task and summary endpoints.
- Keep /health, /version, /auth/token, frontend files, and API docs public.
- Return HTTP 401 with WWW-Authenticate: Bearer for invalid authentication.
- Read the signing secret from AUTH_SECRET_KEY.
- Do not provide an insecure production fallback secret.
- Add a CLI for creating the first user securely.
- Add focused authentication integration tests.
- Preserve existing task rows and schema.
- Update Compose, CI, Render, .env.example, and README.
- Add a React login screen.
- Keep browser tokens in memory only.
- Support optional Render Free first-user provisioning with a locally generated
  Argon2id hash, after migrations and under the startup lock.
- Provision only when the entire users table is empty. Preserve active and
  inactive accounts and fail with redacted errors for invalid configuration.

## Out of scope

- Public registration
- Password reset
- Refresh tokens
- Social login
- Multifactor authentication
- Roles and permissions
- Business ownership
- Tenant isolation
- Token revocation
- Long-lived browser sessions

## Verification

- Review Alembic migration upgrade and downgrade.
- Run focused authentication tests.
- Run the complete backend test suite.
- Verify anonymous access returns 401.
- Verify valid login returns a token.
- Verify authenticated /auth/me excludes password_hash.
- Verify authenticated task requests succeed.
- Verify invalid and expired tokens return 401.
- Build the frontend.
- Build the Docker image.
- Validate Docker Compose.
- Verify the login screen.
- Verify no-op, invalid and partial settings, initial login, idempotence,
  concurrent startup under the migration lock, and preservation of existing data.
- Run git diff --check.

## Render Free first-user provisioning

Run `python -m backend.generate_password_hash` locally in the project virtual
environment. Enter the password twice at the hidden prompts. In the Render web
service's **Environment** settings, set `BOOTSTRAP_USERNAME` and paste the
generated hash into `BOOTSTRAP_PASSWORD_HASH`. Save both settings and deploy a
build containing provisioning. Sign in over HTTPS, remove both variables, save
and deploy again, and verify login still works. The [README](../README.md#provision-the-first-render-user)
has the full procedure.

## Evidence

Local first-user provisioning verification on the authentication feature branch:

- Before implementation, the focused suite showed that configured startups
  ignored provisioning and forwarded the variables to the launch command. The
  hash-generation command was absent. Startup with both variables unset passed.
- After implementation, 11 provisioning tests, 16 authentication tests, 26
  focused API and entrypoint tests, and all 81 backend tests passed against
  disposable PostgreSQL. Coverage includes initial login, concurrent startup,
  retained task data, unchanged active and inactive accounts, and login after
  removing both variables. `alembic check` found no schema drift.
- Frontend production build and all three headless browser tests passed.
  Compose validation and the Docker image build passed. The existing CLI-based
  smoke test and the `--bootstrap` smoke test both passed. A local terminal
  check verified hidden input and confirmation in the hash-generation command.
- Render deployment and account creation were outside local verification.

Do not commit.
