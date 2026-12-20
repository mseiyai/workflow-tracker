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
- Run git diff --check.

## Evidence

Not yet verified.

Do not commit.