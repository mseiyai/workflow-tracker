import type { Task, TaskStatus, TaskSummary, TokenResponse } from './types'

type ApiPath = '/tasks' | `/tasks?status=${TaskStatus}` | '/summary'
type CreateTaskRequest = { title: string }

const configuredUrl: string | undefined = import.meta.env.VITE_API_URL
const apiUrl = (configuredUrl?.trim() || '').replace(/\/+$/, '')

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export function isUnauthorized(error: unknown): error is ApiError {
  return error instanceof ApiError && error.status === 401
}

async function getJson<T>(path: ApiPath, token: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(`${apiUrl}${path}`, {
    signal,
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) {
    throw new ApiError(`${path} returned HTTP ${response.status}.`, response.status)
  }
  return (await response.json()) as T
}

export function getTasks(
  token: string,
  signal: AbortSignal,
  status?: TaskStatus,
): Promise<Task[]> {
  return getJson(status ? `/tasks?status=${status}` : '/tasks', token, signal)
}

export function getSummary(token: string, signal: AbortSignal): Promise<TaskSummary> {
  return getJson('/summary', token, signal)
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

export async function login(username: string, password: string): Promise<TokenResponse> {
  const body = new URLSearchParams({ username, password })
  const response = await fetch(`${apiUrl}/auth/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  })
  if (!response.ok) {
    const errorBody: unknown = await response.json().catch(() => null)
    throw new ApiError(
      getErrorDetail(errorBody) || `POST /auth/token returned HTTP ${response.status}.`,
      response.status,
    )
  }
  return (await response.json()) as TokenResponse
}

export async function createTask(token: string, title: string): Promise<Task> {
  const body: CreateTaskRequest = { title }
  const response = await fetch(`${apiUrl}/tasks`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    const errorBody: unknown = await response.json().catch(() => null)
    throw new ApiError(
      getErrorDetail(errorBody) || `POST /tasks returned HTTP ${response.status}.`,
      response.status,
    )
  }
  return (await response.json()) as Task
}
