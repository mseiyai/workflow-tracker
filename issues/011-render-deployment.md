# Issue 011: Deploy Workflow Tracker on Render

Status: ready

## User story

As a business owner, I want to access Workflow Tracker through a
public HTTPS URL from another device.

## Acceptance criteria

- Build React and FastAPI into one Docker image.
- Serve the compiled React application through FastAPI.
- Use same-origin API requests by default.
- Preserve existing task creation and filtering behavior.
- Support Render's PORT environment variable.
- Preserve local development on port 8001.
- Normalize managed PostgreSQL URLs for Psycopg 3.
- Preserve existing database name overrides.
- Preserve the existing migration advisory lock.
- Define infrastructure using render.yaml.
- Use a private PostgreSQL connection.
- Block external database connections.
- Configure /health as the deployment health check.
- Deploy after successful CI checks.
- Add GET /version for deployed commit verification.
- Preserve non-root container execution.
- Document deployment and rollback.
- Preserve all existing API contracts.

## Out of scope

- Authentication
- Real customer information
- Paid infrastructure
- Custom domains
- Destructive migrations
- Changes to the database schema

## Verification

- Backend tests
- Frontend production build
- Docker image build
- Local full-stack container smoke test
- Render Blueprint validation
- GitHub Actions checks
- Public HTTPS verification
- Persistence across restart
- Deployed commit verification

Do not commit.
