// Who is using the page: solo mode (no sign-in, Admin) or team mode (signed in with a role). One shared state.
import type { SessionInfo } from '@/api'
import { ref } from 'vue'
import { api, setToken } from '@/api'
import { dropPlan } from '@/lib/planKept'

export const session = ref<SessionInfo | null>(null)

export async function refreshSession() {
  session.value = await api.session()
  if (!session.value.signed_in)
    setToken(null)
  return session.value
}

export async function signIn(username: string, password: string) {
  const answer = await api.login(username, password)
  setToken(answer.token)
  return refreshSession()
}

export async function signOut() {
  try {
    await api.logout()
  }
  finally {
    setToken(null)
    // Signing out drops the order Plan an order kept (lib/planKept.ts): the next person to sign in, the same one
    // included, starts from their saved order or the sample.
    dropPlan()
    await refreshSession()
  }
}
