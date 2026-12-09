# Working instructions for Workflow Tracker

## Context
- Read README.md, docs/product.md, and the requested issue before editing.
- Treat repository files as the current project record.
- Do not assume a previous lesson or issue has been completed.

## Workflow
- Check the current directory, branch, and Git status first.
- Preserve existing changes. Do not reset, clean, or overwrite unrelated work.
- Implement only the requested issue.
- Keep changes small and explain assumptions.
- Do not add dependencies or frameworks unless the issue requires them.
- Do not commit, push, or deploy unless explicitly requested.

## Python
- Keep counting logic separate from file reading and printing.
- Resolve project data paths from the script location.
- Do not modify data/tasks.json merely to make checks pass.

## API verification

- Run focused API tests before the complete test suite.
- API endpoints must reuse business logic from existing modules.
- Read-only API work must not modify `data/tasks.json`.

## Verification
Run from the repository root:
- python3 backend/summary.py
- (cd backend && python3 summary.py)
- python3 -m unittest discover -s tests -v, once tests exist
- git diff --check

Report actual commands, results, and any checks not run.
Zero discovered tests does not count as successful verification.

## Issue-driven development
- Work on one explicitly named issue at a time.
- Confirm the current branch and Git status before editing.
- For behavior changes, first add or update a focused test.
- Observe the expected test failure before implementing the behavior.
- Implement the smallest change that satisfies the issue.
- Run the focused tests, then the complete test suite.
- Review the complete diff against the acceptance criteria.
- Do not mark an issue verified without recording observed evidence.
- Do not commit, push, merge, or deploy unless explicitly requested.

## Frontend

- React and TypeScript source belongs under frontend/src/.
- Avoid `any`; define types for API request and response data.
- Keep HTTP requests outside presentation components.
- Every remote-data view must account for loading, error, empty, and success states.
- Do not hard-code task records or summary counts.
- Run `npm run build` after frontend changes.
- Do not add frontend dependencies unless the current issue requires them.

## API writes

- Validate request bodies with explicit Pydantic models.
- Declare response models for API resources.
- Keep HTTP routing separate from storage operations.
- Give mutable API tests independent state.
- Until the database issue, API writes must remain in memory.
- Never write to data/tasks.json from an endpoint.
- Test successful writes, invalid input, missing resources, and unchanged data.
