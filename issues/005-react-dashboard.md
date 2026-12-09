# Issue 005: Display the workflow dashboard

Status: verified locally

## User story

As the stationery shop owner, I want a browser dashboard showing task
totals and current work so that I can understand the workload at a glance.

## Acceptance criteria

- Create a React and TypeScript application in frontend/.
- Use the Vite react-ts template.
- Display the title "Workflow Tracker".
- Fetch summary data from GET /summary.
- Fetch tasks from GET /tasks.
- Define TypeScript types for Task, TaskStatus, and TaskSummary.
- Keep HTTP request functions in frontend/src/api.ts.
- Display cards for Total, Pending, In progress, Done, and Open.
- Display task ID, title, and status in a table.
- Show a loading message while requests are running.
- Show a visible error message if either request fails.
- Show an empty-state message if there are no tasks.
- Read VITE_API_URL, falling back to http://localhost:8001.
- Allow only the local Vite origins in FastAPI CORS configuration.
- Preserve all existing API contracts and backend tests.
- Update README.md with frontend and full-stack startup instructions.
- npm run build succeeds.
- data/tasks.json is unchanged.

## Out of scope

- Creating or editing tasks
- Authentication
- Routing
- State-management libraries
- Frontend testing frameworks
- PostgreSQL
- Docker
- Deployment

## Verification

- [x] The frontend build succeeds.
- [x] All backend tests pass.
- [x] The dashboard displays the correct title and five summary cards.
- [x] Summary values and task rows match the API.
- [x] Loading, error, empty, and success states are accounted for.
- [x] Reloading with the backend stopped produces a visible error. Reloading
  after the backend restarts restores the dashboard.
- [x] CORS allows the intended local frontend origins.
- [x] Filter controls send the correct API requests.
- [x] Summary cards remain unchanged by task filtering.
- [x] `data/tasks.json` remains unchanged.
- [x] Generated dependencies, build output, and secrets are not tracked.
- [x] The complete diff was reviewed and observed evidence is recorded below.

### Observed results

- Issue 005 was implemented and verified on `lesson/005-react-dashboard` with
  Node.js `v24.22.3`.
- Frontend build (`npm run build` from `frontend/`) and lint passed.
- The focused API run passed 8 tests. The full backend suite
  (`python -m unittest discover -s tests -v`) passed all 20 tests.
- The dashboard was checked at `http://localhost:5173` and
  `http://127.0.0.1:5173`. The task table matched `GET /tasks`, and the summary
  cards matched `GET /summary`.
- Delayed responses showed the loading state. Failures from either endpoint
  showed a visible error. Empty results displayed “No tasks found.”
- A headless browser showed both request errors when reloaded with a separate
  local API process stopped. After the process restarted, another reload
  restored the “Workflow Tracker” title, five summary cards, and task rows.
- All four filters sent the expected requests. The **All** option used `GET /tasks`.
  Pending, In progress, and Done sent `status=pending`, `status=in_progress`,
  and `status=done`, respectively. A delayed older response did not overwrite
  the newer selection, and the summary remained unfiltered.
- Both local Vite origins received the expected CORS allow-origin header.
  The tested unapproved origins received no allow-origin header.
- `data/tasks.json` was unchanged, and `git diff --check` passed.
- The proposed Git files contained no `node_modules`, `dist`, or secret files.
  The only environment file listed was `frontend/.env.example`, which contains
  the localhost API URL.
- Review findings were resolved. The README documents the Node.js requirement.
  The [P3] browser regression test failed before the fix and passed afterward,
  confirming that the same status region announces loading and empty results
  while focus stays on the filter button.
- No commit was created.

Do not commit.
