# Issue 006: Create tasks and update their status

Status: verified locally

## User story

As the stationery shop owner, I want to add work and change its status
so that the tracker reflects the shop's current workflow.

## Acceptance criteria

- Add POST /tasks.
- Accept a JSON body containing only title.
- Trim surrounding whitespace from title.
- Reject a blank title or a title longer than 120 characters with HTTP 422.
- Reject unexpected request fields with HTTP 422.
- Assign the next available integer ID.
- Give every new task the pending status.
- Return HTTP 201 and the created task.
- Add PATCH /tasks/{task_id}/status.
- Accept pending, in_progress, or done.
- Return the updated task with HTTP 200.
- Return HTTP 404 when the task ID does not exist.
- Return HTTP 422 for an unsupported status.
- Existing GET /tasks and GET /summary reflect in-memory changes.
- Use explicit Pydantic request and response models.
- Keep mutable storage outside endpoint functions.
- Each API test receives isolated task state.
- Extend CORS to permit GET, POST, and PATCH.
- Preserve all existing API response contracts.
- Update README.md.
- Do not modify data/tasks.json.

## Temporary-storage boundary

- Initialize the in-memory store from data/tasks.json.
- Do not persist writes to the JSON file.
- Restarting the application may reset created and updated tasks.
- PostgreSQL persistence belongs to a later issue.

## Verification

Verified on branch `lesson/006-write-api`, December 9, 2026.

- [x] The focused write tests failed before the write routes were added. POST returned 405 and PATCH returned the router's generic 404.
- [x] POST returned 201 with a server-generated ID, a trimmed title, and `pending`. A concurrent check created 24 tasks with unique IDs.
- [x] Blank or oversized titles, unexpected request fields, and unsupported statuses returned 422.
- [x] PATCH returned 200 for a valid update and 404 for a missing task.
- [x] Task list, filtered list, detail, and summary reads reflected writes. Each API test used an isolated application instance.
- [x] `python -m unittest discover -s tests -p "test_api_write.py" -v` passed 10 tests. The focused read API run passed 9 tests, including CORS preflights for GET, POST, and PATCH from both local Vite origins.
- [x] `python -m unittest discover -s tests -v` passed all 31 tests. `cd frontend && npm run build` passed.
- [x] The browser tests passed with mocked API responses. The React form handled server and network errors, then refreshed the list and summary on success while preserving the selected filter. Separate live POST, PATCH, and GET requests confirmed the API behavior.
- [x] A fresh API process restored the seed and returned 404 for the task created before restart.
- [x] `data/tasks.json` stayed byte-for-byte identical. `git diff -- data/tasks.json` was empty.
- [x] The complete diff was reviewed with no actionable findings. `git diff --check` passed.

Commit created: no.

Do not commit.
