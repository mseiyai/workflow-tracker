# Issue 003: Filter tasks by status

Status: verified locally

## User story
As a stationery shop owner, I want to list tasks by status so that
I can focus on pending, active, or completed work.

## Acceptance criteria
- Create backend/tasks.py.
- Provide filter_tasks(tasks, status=None).
- Supported statuses are pending, in_progress, and done.
- With no status, return all tasks in their original order.
- With a status, return only matching tasks in their original order.
- Return a new list and do not modify the input.
- Raise ValueError when filter_tasks receives an unsupported status.
- Provide a command-line option named --status.
- With no option, print all tasks.
- Print each task as: ID | STATUS | TITLE
- Reject unsupported command-line statuses.
- Read data/tasks.json relative to the project, not the current terminal directory.
- Add focused tests in tests/test_tasks.py.
- Update README.md with usage examples.

## Boundaries
- Use only the Python standard library.
- Do not change data/tasks.json.
- Do not alter the existing summary behavior.
- Do not add FastAPI, a database, or external dependencies.
- Do not commit.

## Verification
- python3 -m unittest discover -s tests -p "test_tasks.py" -v
- python3 -m unittest discover -s tests -v
- python3 -m backend.tasks
- python3 -m backend.tasks --status pending
- python3 -m backend.tasks --status cancelled
- git diff --check

## Evidence

- Branch: lesson/003-status-filter
- Focused tests: <python3 -m unittest discover -s tests -p "test_tasks.py" -v 8 tests pass>
- Complete suite: <python3 -m unittest 11 tests pass>
- CLI: all tasks and pending filtering observed
- Invalid status: rejected with exit code 2
- Data file: unchanged
- Diff check: passed
- Review: <no findings>
- Commit: not created