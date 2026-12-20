export type TaskStatus = 'pending' | 'in_progress' | 'done'

export interface Task {
  id: number
  title: string
  status: TaskStatus
}

export interface TaskSummary {
  total: number
  pending: number
  in_progress: number
  done: number
  open: number
}

export interface TokenResponse {
  access_token: string
  token_type: 'bearer'
}
