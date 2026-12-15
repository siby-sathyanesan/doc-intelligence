import { api, apiList, ApiError, type ApiListResult } from '@/lib/api'

export interface DocumentConstraints {
  max_upload_bytes: number
  allowed_extensions: string[]
}

export interface Document {
  uuid: string
  name: string
  filename: string
  content_type: string
  size_bytes: number
  status: string
  summary: string | null
  metadata: Record<string, unknown> | null
  error: string | null
  tags: { uuid: string; name: string; slug: string }[]
  created_at: string
}

export interface PresignResult {
  document_uuid: string
  upload_url: string
  headers: Record<string, string>
}

export function getDocumentConstraints(token: string) {
  return api<DocumentConstraints>('/api/v1/documents/constraints', { token })
}

export function presignDocument(
  token: string,
  body: {
    name: string
    filename: string
    content_type: string
    size_bytes: number
  },
) {
  return api<PresignResult>('/api/v1/documents/presign', {
    token,
    method: 'POST',
    body,
  })
}

export function completeDocument(
  token: string,
  body: {
    document_uuid: string
    name: string
    filename: string
    content_type: string
    size_bytes: number
  },
) {
  return api<Document>('/api/v1/documents/complete', {
    token,
    method: 'POST',
    body,
  })
}

export function listDocuments(
  token: string,
  params: { page?: number; per_page?: number } = {},
) {
  const search = new URLSearchParams()
  if (params.page) search.set('page', String(params.page))
  if (params.per_page) search.set('per_page', String(params.per_page))
  const query = search.toString()
  const path = query ? `/api/v1/documents?${query}` : '/api/v1/documents'
  return apiList<Document>(path, { token })
}

export function getDocument(token: string, documentUuid: string) {
  return api<Document>(`/api/v1/documents/${documentUuid}`, { token })
}

export function uploadToPresignedUrl(
  url: string,
  file: File,
  headers: Record<string, string>,
  onProgress: (percent: number) => void,
): Promise<void> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('PUT', url)
    for (const [key, value] of Object.entries(headers)) {
      xhr.setRequestHeader(key, value)
    }
    xhr.upload.onprogress = (event) => {
      if (!event.lengthComputable) return
      onProgress(Math.round((event.loaded / event.total) * 100))
    }
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve()
        return
      }
      reject(new ApiError([{ message: 'Upload to storage failed' }], xhr.status))
    }
    xhr.onerror = () => {
      reject(new ApiError([{ message: 'Upload to storage failed' }], 0))
    }
    xhr.send(file)
  })
}

export type { ApiListResult }