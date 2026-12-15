import { ApiError, api, type ApiErrorItem } from '@/lib/api'

export interface OrganisationMembership {
  uuid: string
  name: string
  role: string
}

export interface User {
  uuid: string
  email: string
  full_name: string
  role: string
  email_verified: boolean
  organisations: OrganisationMembership[]
  default_organisation_uuid: string | null
  created_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
}

export function fieldMessage(error: ApiError, field: string): string | undefined {
  return error.errors.find((e: ApiErrorItem) => e.field === field)?.message
}

export function register(body: { email: string; password: string; full_name: string }) {
  return api<User>('/api/v1/auth/register', { method: 'POST', body })
}

export function verifyEmail(token: string) {
  return api<{ verified: boolean }>('/api/v1/auth/verify-email', {
    method: 'POST',
    body: { token },
  })
}

export function resendVerification(email: string) {
  return api<{ sent: boolean }>('/api/v1/auth/resend-verification', {
    method: 'POST',
    body: { email },
  })
}

export function login(body: { email: string; password: string }) {
  return api<TokenResponse>('/api/v1/auth/login', { method: 'POST', body })
}

export function getMe(token: string) {
  return api<User>('/api/v1/auth/me', { token })
}

export function setDefaultOrganisation(token: string, organisationUuid: string) {
  return api<User>('/api/v1/auth/me/default-organisation', {
    method: 'PATCH',
    token,
    body: { organisation_uuid: organisationUuid },
  })
}