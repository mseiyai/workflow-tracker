import type { Task, TaskStatus, TaskSummary } from './types'

type ApiPath = '/tasks' | `/tasks?status=${TaskStatus}` | '/summary'
type CreateTaskRequest = { title: string }

const configuredUrl: string | undefined = import.meta.env.VITE_API_URL
const apiUrl = (configuredUrl?.trim() || 'http://localhost:8001').replace(/\/+$/, '')

async function getJson<T>(path: ApiPath, signal: AbortSignal): Promise<T> {
  const response = await fetch(`${apiUrl}${path}`, { signal })
  if (!response.ok) {
    throw new Error(`${path} returned HTTP ${response.status}.`)
  }
  return (await response.json()) as T
}

export function getTasks(signal: AbortSignal, status?: TaskStatus): Promise<Task[]> {
  return getJson(status ? `/tasks?status=${status}` : '/tasks', signal)
}

export function getSummary(signal: AbortSignal): Promise<TaskSummary> {
  return getJson('/summary', signal)
}

function getErrorDetail(body: unknown): string | undefined {
  if (!body || typeof body !== 'object' || !('detail' in body)) return
  if (typeof body.detail === 'string') return body.detail
  if (!Array.isArray(body.detail)) return
  return body.detail
    .map((item: unknown) =>
      item && typeof item === 'object' && 'msg' in item && typeof item.msg === 'string'
        ? item.msg
        : '',
    )
    .filter(Boolean)
    .join(' ')
}

export async function createTask(title: string): Promise<Task> {
  const body: CreateTaskRequest = { title }
  const response = await fetch(`${apiUrl}/tasks`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    const errorBody: unknown = await response.json().catch(() => null)
    throw new Error(getErrorDetail(errorBody) || `POST /tasks returned HTTP ${response.status}.`)
  }
  return (await response.json()) as Task
}
