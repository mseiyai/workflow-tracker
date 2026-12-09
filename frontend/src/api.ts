import type { Task, TaskStatus, TaskSummary } from './types'

type ApiPath = '/tasks' | `/tasks?status=${TaskStatus}` | '/summary'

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
