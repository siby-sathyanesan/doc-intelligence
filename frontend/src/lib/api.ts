export interface ApiErrorItem {
  message: string
  field?: string | null
}

export interface PaginationMeta {
  total_items_count: number
  result_items_count: number
  per_page: number
  current_page: number
  total_pages: number
}

export interface ApiMeta {
  request: {
    method: string
    endpoint: string
    status_code: number
    duration: number
  }
  timestamp: string
  pagination?: PaginationMeta
}

export interface ApiEnvelope<T> {
  success: boolean
  data: T
  meta: ApiMeta
  errors: ApiErrorItem[]
}

export class ApiError extends Error {
  readonly errors: ApiErrorItem[]
  readonly status: number

  constructor(errors: ApiErrorItem[], status: number) {
    super(errors[0]?.message ?? 'Request failed')
    this.name = 'ApiError'
    this.errors = errors
    this.status = status
  }
}

type ApiOptions = {
  method?: string
  body?: unknown
  token?: string
  signal?: AbortSignal
}

function apiBaseUrl(): string {
  const url = import.meta.env.VITE_API_BASE_URL
  if (!url) {
    throw new Error('VITE_API_BASE_URL is not set')
  }
  return url.replace(/\/$/, '')
}

async function fetchEnvelope<T>(
  path: string,
  options: ApiOptions = {},
): Promise<ApiEnvelope<T>> {
  const headers = new Headers({ Accept: 'application/json' })
  if (options.body !== undefined) {
    headers.set('Content-Type', 'application/json')
  }
  if (options.token) {
    headers.set('Authorization', `Bearer ${options.token}`)
  }

  const response = await fetch(`${apiBaseUrl()}${path}`, {
    method: options.method ?? 'GET',
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    signal: options.signal,
  })

  let envelope: ApiEnvelope<T>
  try {
    envelope = (await response.json()) as ApiEnvelope<T>
  } catch {
    throw new ApiError([{ message: response.statusText || 'Request failed' }], response.status)
  }

  if (!response.ok || !envelope.success) {
    throw new ApiError(envelope.errors ?? [], response.status)
  }
  return envelope
}

export async function api<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const envelope = await fetchEnvelope<T>(path, options)
  return envelope.data
}

export interface ApiListResult<T> {
  items: T[]
  pagination: PaginationMeta
}

export async function apiList<T>(path: string, options: ApiOptions = {}): Promise<ApiListResult<T>> {
  const envelope = await fetchEnvelope<T[]>(path, options)
  const pagination = envelope.meta.pagination
  if (!pagination) {
    throw new ApiError([{ message: 'Missing pagination meta' }], 500)
  }
  return { items: envelope.data, pagination }
}
