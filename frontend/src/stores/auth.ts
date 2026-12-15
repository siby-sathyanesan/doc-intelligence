import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getMe, type User } from '@/api/auth'

const TOKEN_KEY = 'doc_intelligence_access_token'

function readToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

function writeToken(token: string | null) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(readToken())
  const user = ref<User | null>(null)

  function setSession(accessToken: string, me: User) {
    token.value = accessToken
    user.value = me
    writeToken(accessToken)
  }

  function logout() {
    token.value = null
    user.value = null
    writeToken(null)
  }

  async function loadUser() {
    const t = token.value
    if (!t) {
      user.value = null
      return
    }
    try {
      user.value = await getMe(t)
    } catch {
      logout()
    }
  }

  const isAuthenticated = () => Boolean(token.value)

  return { token, user, setSession, logout, loadUser, isAuthenticated }
})