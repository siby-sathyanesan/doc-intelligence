import { api, apiList } from '@/lib/api'

export interface Organisation {
  uuid: string
  name: string
  slug: string
  created_at: string
}

export interface Tag {
  uuid: string
  name: string
  slug: string
  description: string
  created_at: string
}

export interface JoinRequest {
  uuid: string
  status: string
  user_email: string
  organisation_uuid: string
  organisation_name: string
  created_at: string
}

export interface MyOrganisationJoinStatus {
  membership_role: string | null
  request_status: string | null
  request_uuid: string | null
}

type PageParams = { page?: number; per_page?: number }

function pageQuery(params: PageParams = {}): string {
  const q = new URLSearchParams({
    page: String(params.page ?? 1),
    per_page: String(params.per_page ?? 10),
  })
  return q.toString()
}

export function listOrganisations(token: string, params: PageParams = {}) {
  return apiList<Organisation>(`/api/v1/organisations?${pageQuery(params)}`, { token })
}

export function createOrganisation(token: string, body: { name: string }) {
  return api<Organisation>('/api/v1/organisations', { method: 'POST', token, body })
}

export function updateOrganisation(
  token: string,
  organisationUuid: string,
  body: { name: string },
) {
  return api<Organisation>(`/api/v1/organisations/${organisationUuid}`, {
    method: 'PATCH',
    token,
    body,
  })
}

export function deleteOrganisation(token: string, organisationUuid: string) {
  return api<{ deleted: boolean }>(`/api/v1/organisations/${organisationUuid}`, {
    method: 'DELETE',
    token,
  })
}

export function getOrganisation(token: string, organisationUuid: string) {
  return api<Organisation>(`/api/v1/organisations/${organisationUuid}`, { token })
}

export function listTags(token: string, organisationUuid: string, params: PageParams = {}) {
  return apiList<Tag>(
    `/api/v1/organisations/${organisationUuid}/tags?${pageQuery(params)}`,
    { token },
  )
}

export function createTag(
  token: string,
  organisationUuid: string,
  body: { name: string; description?: string },
) {
  return api<Tag>(`/api/v1/organisations/${organisationUuid}/tags`, {
    method: 'POST',
    token,
    body,
  })
}

export function updateTag(
  token: string,
  tagUuid: string,
  body: { name?: string; description?: string },
) {
  return api<Tag>(`/api/v1/tags/${tagUuid}`, { method: 'PATCH', token, body })
}

export function deleteTag(token: string, tagUuid: string) {
  return api<{ deleted: boolean }>(`/api/v1/tags/${tagUuid}`, { method: 'DELETE', token })
}

export function getMyJoinStatus(token: string, organisationUuid: string) {
  return api<MyOrganisationJoinStatus>(
    `/api/v1/organisations/${organisationUuid}/join-requests/me`,
    { token },
  )
}

export function requestJoin(token: string, organisationUuid: string) {
  return api<JoinRequest>(`/api/v1/organisations/${organisationUuid}/join-requests`, {
    method: 'POST',
    token,
  })
}

export function listJoinRequests(
  token: string,
  params: PageParams & { status?: string } = {},
) {
  const q = new URLSearchParams({
    page: String(params.page ?? 1),
    per_page: String(params.per_page ?? 10),
  })
  if (params.status) {
    q.set('status', params.status)
  }
  return apiList<JoinRequest>(`/api/v1/join-requests?${q.toString()}`, { token })
}

export function approveJoinRequest(token: string, requestUuid: string) {
  return api<JoinRequest>(`/api/v1/join-requests/${requestUuid}/approve`, {
    method: 'POST',
    token,
    body: { role: 'member' },
  })
}

export function rejectJoinRequest(token: string, requestUuid: string) {
  return api<JoinRequest>(`/api/v1/join-requests/${requestUuid}/reject`, {
    method: 'POST',
    token,
  })
}