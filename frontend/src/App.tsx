import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { createTask, getSummary, getTasks, isUnauthorized } from './api'
import type { TaskStatus, TaskSummary } from './types'
import LoginForm from './LoginForm'
import './App.css'

type TaskFilter = 'all' | TaskStatus

type RequestResult<T> =
  | { status: 'error'; message: string }
  | { status: 'ready'; data: T }

type RequestState<T> = { status: 'loading' } | RequestResult<T>

const summaryCards: { key: keyof TaskSummary; label: string }[] = [
  { key: 'total', label: 'Total' },
  { key: 'pending', label: 'Pending' },
  { key: 'in_progress', label: 'In progress' },
  { key: 'done', label: 'Done' },
  { key: 'open', label: 'Open' },
]

const statusLabels: Record<TaskFilter, string> = {
  all: 'All',
  pending: 'Pending',
  in_progress: 'In progress',
  done: 'Done',
}
const filters: TaskFilter[] = ['all', 'pending', 'in_progress', 'done']

function useRequest<T>(
  load: (signal: AbortSignal) => Promise<T>,
  revision: number,
  onUnauthorized: () => void,
): RequestState<T> {
  const [response, setResponse] = useState<{
    load: typeof load
    revision: number
    result: RequestResult<T>
  } | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller

    load(signal)
      .then((data) => {
        if (!signal.aborted) {
          setResponse({ load, revision, result: { status: 'ready', data } })
        }
      })
      .catch((error: unknown) => {
        if (!signal.aborted) {
          if (isUnauthorized(error)) {
            onUnauthorized()
            return
          }
          const message = error instanceof Error ? error.message : 'Request failed.'
          setResponse({ load, revision, result: { status: 'error', message } })
        }
      })

    return () => controller.abort()
  }, [load, onUnauthorized, revision])

  return response?.load === load && response.revision === revision
    ? response.result
    : { status: 'loading' }
}

function TaskForm({
  token,
  onCreated,
  onUnauthorized,
}: {
  token: string
  onCreated: () => void
  onUnauthorized: () => void
}) {
  const [title, setTitle] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const canSubmit = !submitting && title.trim() !== ''

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canSubmit) return
    setSubmitting(true)
    setError('')
    setNotice('')
    try {
      const task = await createTask(token, title)
      setTitle('')
      setNotice(`Task created: ${task.title}.`)
      onCreated()
    } catch (error: unknown) {
      if (isUnauthorized(error)) {
        onUnauthorized()
        return
      }
      setError(error instanceof Error ? error.message : 'Request failed.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section aria-labelledby="create-task-heading">
      <h2 id="create-task-heading">Create task</h2>
      <form className="task-form" aria-labelledby="create-task-heading" onSubmit={handleSubmit}>
        <label htmlFor="task-title">Task title</label>
        <div className="task-form-controls">
          <input
            id="task-title"
            name="title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            readOnly={submitting}
            required
          />
          <button type="submit" disabled={!canSubmit}>
            {submitting ? 'Creating…' : 'Create task'}
          </button>
        </div>
        <p role="status">{notice}</p>
        {error && <p className="request-error" role="alert">Could not create task. {error}</p>}
      </form>
    </section>
  )
}

function TaskResults({
  token,
  filter,
  revision,
  onUnauthorized,
}: {
  token: string
  filter: TaskFilter
  revision: number
  onUnauthorized: () => void
}) {
  const load = useCallback(
    (signal: AbortSignal) => getTasks(token, signal, filter === 'all' ? undefined : filter),
    [filter, token],
  )
  const tasks = useRequest(load, revision, onUnauthorized)
  const empty = tasks.status === 'ready' && tasks.data.length === 0
  const statusMessage = tasks.status === 'loading' ? 'Loading tasks…' : empty ? 'No tasks found.' : ''

  return (
    <>
      <p className={empty ? 'empty-state' : undefined} role="status" aria-atomic="true">
        {statusMessage}
      </p>
      {tasks.status === 'error' && (
        <p className="request-error" role="alert">Could not load tasks. {tasks.message}</p>
      )}
      {tasks.status === 'ready' && !empty && (
        <div className="task-table">
          <table aria-labelledby="tasks-heading">
            <thead>
              <tr>
                <th scope="col">ID</th>
                <th scope="col">Title</th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
              {tasks.data.map((task) => (
                <tr key={task.id}>
                  <td>{task.id}</td>
                  <td>{task.title}</td>
                  <td>{statusLabels[task.status]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}

function Dashboard({ token, onSignOut }: { token: string; onSignOut: () => void }) {
  const [filter, setFilter] = useState<TaskFilter>('all')
  const [revision, setRevision] = useState(0)
  const loadSummary = useCallback((signal: AbortSignal) => getSummary(token, signal), [token])
  const summary = useRequest(loadSummary, revision, onSignOut)

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <h1>Workflow Tracker</h1>
        <button type="button" onClick={onSignOut}>Sign out</button>
      </header>
      <section aria-labelledby="summary-heading">
        <h2 id="summary-heading">Task summary</h2>
        {summary.status === 'loading' && <p role="status">Loading summary…</p>}
        {summary.status === 'error' && (
          <p className="request-error" role="alert">Could not load the summary. {summary.message}</p>
        )}
        {summary.status === 'ready' && (
          <dl className="summary-cards">
            {summaryCards.map(({ key, label }) => (
              <div className="summary-card" key={key}>
                <dt>{label}</dt>
                <dd>{summary.data[key]}</dd>
              </div>
            ))}
          </dl>
        )}
      </section>
      <TaskForm
        token={token}
        onCreated={() => setRevision((current) => current + 1)}
        onUnauthorized={onSignOut}
      />
      <section aria-labelledby="tasks-heading">
        <h2 id="tasks-heading">Tasks</h2>
        <div className="task-filters" role="group" aria-label="Filter tasks by status">
          {filters.map((option) => (
            <button
              key={option}
              type="button"
              aria-pressed={filter === option}
              onClick={() => setFilter(option)}
            >
              {statusLabels[option]}
            </button>
          ))}
        </div>
        <TaskResults
          token={token}
          filter={filter}
          revision={revision}
          onUnauthorized={onSignOut}
        />
      </section>
    </main>
  )
}

function App() {
  const [token, setToken] = useState<string | null>(null)
  const clearAuthentication = useCallback(() => setToken(null), [])
  if (token === null) return <LoginForm onAuthenticated={setToken} />
  return <Dashboard token={token} onSignOut={clearAuthentication} />
}

export default App
