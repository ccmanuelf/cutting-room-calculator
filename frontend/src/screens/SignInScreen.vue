<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppLogo from '@/components/shared/AppLogo.vue'
import Field from '@/components/shared/Field.vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { signIn } from '@/lib/session'

const { t } = useI18n()
const username = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await signIn(username.value, password.value)
  }
  catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  }
  finally {
    busy.value = false
  }
}
</script>

<template>
  <Card class="mx-auto mt-12 max-w-sm">
    <CardContent>
      <form class="flex flex-col gap-4" @submit.prevent="submit">
        <div class="flex items-center gap-3">
          <AppLogo :size="40" />
          <h2 class="text-heading-compact">
            {{ t('signIn.title') }}
          </h2>
        </div>
        <p class="text-body text-muted-foreground">
          {{ t('signIn.why') }}
        </p>
        <Field v-slot="{ id }" :label="t('signIn.username')">
          <Input :id="id" v-model="username" autocomplete="username" required />
        </Field>
        <Field v-slot="{ id }" :label="t('signIn.password')">
          <Input :id="id" v-model="password" type="password" autocomplete="current-password" required />
        </Field>
        <p v-if="error" role="alert" class="text-body text-destructive">
          {{ error }}
        </p>
        <Button variant="primary" type="submit" :disabled="busy">
          {{ t('signIn.submit') }}
        </Button>
      </form>
    </CardContent>
  </Card>
</template>
