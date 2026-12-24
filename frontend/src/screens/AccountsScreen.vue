<script setup lang="ts">
import type { Role, User } from '@/api'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import Field from '@/components/shared/Field.vue'
import { api, setToken } from '@/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { refreshSession, session, signIn } from '@/lib/session'
import Sideways from '@/components/shared/Sideways.vue'

const { t } = useI18n()
const users = ref<User[]>([])
const roles = computed<Role[]>(() => session.value?.roles ?? ['Reader', 'Creator', 'PowerUser', 'Admin'])
const team = computed(() => session.value?.mode === 'team')
const adminName = ref('')
const adminPassword = ref('')
const newName = ref('')
const newPassword = ref('')
const newRole = ref<Role>('Creator')
const error = ref('')

async function loadUsers() {
  users.value = team.value ? await api.users() : []
}
onMounted(loadUsers)

async function attempt(action: () => Promise<unknown>, done?: string) {
  error.value = ''
  try {
    await action()
    if (done)
      toast.success(done)
  }
  catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  }
}

function toTeam() {
  return attempt(async () => {
    await api.setMode({ mode: 'team', admin: { username: adminName.value, password: adminPassword.value } })
    setToken(null)
    await signIn(adminName.value, adminPassword.value)
    adminPassword.value = ''
    await loadUsers()
  }, t('accounts.teamOn'))
}

function toSolo() {
  return attempt(async () => {
    await api.setMode({ mode: 'solo' })
    setToken(null)
    await refreshSession()
    users.value = []
  }, t('accounts.soloOn'))
}

function addUser() {
  return attempt(async () => {
    await api.addUser({ username: newName.value, password: newPassword.value, role: newRole.value })
    newName.value = ''
    newPassword.value = ''
    await loadUsers()
  }, t('accounts.added'))
}

function change(user: User, body: Partial<{ role: Role, active: boolean, password: string }>) {
  return attempt(async () => {
    await api.changeUser(user.id, body)
    await loadUsers()
  }, t('accounts.changed', { name: user.username }))
}

function resetPassword(user: User) {
  const password = window.prompt(t('accounts.newPasswordFor', { name: user.username }))
  if (password)
    return change(user, { password })
}

const selectClass = 'h-8 rounded-md border border-input bg-card px-2 text-body'
</script>

<template>
  <div class="flex flex-col gap-4">
    <Card>
      <CardHeader>
        <CardTitle>{{ t('accounts.mode') }}</CardTitle>
      </CardHeader>
      <CardContent class="flex flex-col gap-3">
        <p class="text-body" data-testid="mode-now">
          {{ team ? t('accounts.teamNow') : t('accounts.soloNow') }}
        </p>
        <div v-if="!team" class="flex flex-wrap items-end gap-3">
          <Field v-slot="{ id }" :label="t('accounts.adminName')">
            <Input :id="id" v-model="adminName" autocomplete="username" />
          </Field>
          <Field v-slot="{ id }" :label="t('signIn.password')">
            <Input :id="id" v-model="adminPassword" type="password" autocomplete="new-password" />
          </Field>
          <Button variant="primary" @click="toTeam">
            {{ t('accounts.turnTeamOn') }}
          </Button>
        </div>
        <div v-else>
          <Button @click="toSolo">
            {{ t('accounts.turnSoloOn') }}
          </Button>
        </div>
      </CardContent>
    </Card>

    <Card v-if="team">
      <CardHeader>
        <CardTitle>{{ t('accounts.people') }}</CardTitle>
      </CardHeader>
      <CardContent class="flex flex-col gap-4">
        <Sideways>
          <table class="w-full text-body" data-testid="users">
            <thead>
              <tr class="text-left text-muted-foreground">
                <th class="p-1">
                  {{ t('signIn.username') }}
                </th>
                <th class="p-1">
                  {{ t('accounts.role') }}
                </th>
                <th class="p-1">
                  {{ t('accounts.active') }}
                </th>
                <th class="p-1">
                  <span class="sr-only">{{ t('accounts.password') }}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="u in users" :key="u.id" class="border-b border-border">
                <td class="p-1">
                  {{ u.username }}
                </td>
                <td class="p-1">
                  <select :value="u.role" :class="selectClass" :aria-label="t('accounts.roleOf', { name: u.username })" @change="e => change(u, { role: (e.target as HTMLSelectElement).value as Role })">
                    <option v-for="r in roles" :key="r" :value="r">
                      {{ t(`roles.${r}`) }}
                    </option>
                  </select>
                </td>
                <td class="p-1">
                  <!-- At phone width the label makes the whole 44 px square the target (the owner's sweep at 360 px, Dec 23). -->
                  <label class="inline-flex cursor-pointer items-center justify-center @max-[700px]:min-h-11 @max-[700px]:min-w-11">
                    <input type="checkbox" class="size-4" :checked="u.active" :aria-label="t('accounts.activeOf', { name: u.username })" @change="change(u, { active: !u.active })">
                  </label>
                </td>
                <td class="p-1">
                  <Button variant="ghost" size="sm" class="@max-[700px]:text-sm" @click="resetPassword(u)">
                    {{ t('accounts.setPassword') }}
                  </Button>
                </td>
              </tr>
            </tbody>
          </table>
        </Sideways>
        <div class="flex flex-wrap items-end gap-3">
          <Field v-slot="{ id }" :label="t('signIn.username')">
            <Input :id="id" v-model="newName" autocomplete="off" />
          </Field>
          <Field v-slot="{ id }" :label="t('signIn.password')">
            <Input :id="id" v-model="newPassword" type="password" autocomplete="new-password" />
          </Field>
          <Field v-slot="{ id }" :label="t('accounts.role')">
            <select :id="id" v-model="newRole" :class="selectClass">
              <option v-for="r in roles" :key="r" :value="r">
                {{ t(`roles.${r}`) }}
              </option>
            </select>
          </Field>
          <Button variant="primary" @click="addUser">
            {{ t('accounts.add') }}
          </Button>
        </div>
      </CardContent>
    </Card>
    <p v-if="error" role="alert" class="text-body text-destructive">
      {{ error }}
    </p>
  </div>
</template>
