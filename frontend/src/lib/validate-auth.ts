export function normalizeEmail(value: string): string | null {
  const email = value.trim().toLowerCase()
  if ((email.match(/@/g) ?? []).length !== 1) return null
  const [local, domain] = email.split('@')
  if (!local || !domain || !domain.includes('.')) return null
  return email
}

export function validateFullName(value: string): string | null {
  const name = value.trim()
  return name.length > 0 && name.length <= 200 ? name : null
}

export function validatePassword(value: string): string | null {
  if (value.length < 8 || value.length > 128) return null
  return value
}