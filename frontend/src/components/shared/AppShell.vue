<script setup lang="ts">
import { MoonIcon, SunIcon } from '@lucide/vue'
import { watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'
import StatusChip from '@/components/shared/StatusChip.vue'
import { Button } from '@/components/ui/button'
import { Toaster } from '@/components/ui/sonner'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { TooltipProvider } from '@/components/ui/tooltip'
import { useApiHealth } from '@/composables/useApiHealth'
import { useTheme } from '@/composables/useTheme'
import { language } from '@/i18n'
import { session, signOut } from '@/lib/session'
import { units } from '@/lib/units'

const { t } = useI18n()
const { isDark, toggle } = useTheme()
const health = useApiHealth()

watchEffect(() => {
  document.title = t('app.title')
})
</script>

<template>
  <div class="flex min-h-dvh flex-col">
    <!-- At phone width the title and the status share the first row and the controls take a row of their own. -->
    <header class="flex min-h-12 flex-wrap items-center gap-x-4 gap-y-2 border-b border-border bg-card px-4 py-2">
      <h1 class="min-w-0 flex-1 text-heading-compact">{{ t('app.title') }}</h1>
      <!-- Always present, so a screen reader announces the words when they arrive: a live region that appears
           already filled is often skipped. -->
      <div role="status" class="flex">
        <StatusChip
          v-if="health !== 'checking'"
          data-testid="api-status"
          :tone="health === 'connected' ? 'success' : 'danger'"
          :label="t(health === 'connected' ? 'shell.apiConnected' : 'shell.apiUnreachable')"
        />
      </div>
      <div class="flex w-full flex-wrap items-center justify-end gap-2 sm:w-auto">
        <span v-if="session?.mode === 'team' && session.signed_in" class="text-body text-muted-foreground" data-testid="signed-in-as">
          {{ t('shell.signedInAs', { name: session.username, role: t(`roles.${session.role}`) }) }}
        </span>
        <Button v-if="session?.mode === 'team' && session.signed_in" variant="ghost" size="sm" @click="signOut">
          {{ t('shell.signOut') }}
        </Button>
        <ToggleGroup
          v-model="units"
          type="single"
          variant="outline"
          size="sm"
          :aria-label="t('shell.units')"
        >
          <ToggleGroupItem value="imperial" :aria-label="t('shell.imperial')">
            yd · in
          </ToggleGroupItem>
          <ToggleGroupItem value="metric" :aria-label="t('shell.metric')">
            m · cm
          </ToggleGroupItem>
        </ToggleGroup>
        <ToggleGroup
          v-model="language"
          type="single"
          variant="outline"
          size="sm"
          :aria-label="t('shell.language')"
        >
          <ToggleGroupItem value="en" :aria-label="t('shell.english')">
            EN
          </ToggleGroupItem>
          <ToggleGroupItem value="es" :aria-label="t('shell.spanish')">
            ES
          </ToggleGroupItem>
        </ToggleGroup>
        <Button
          variant="ghost"
          size="icon"
          :aria-label="t(isDark ? 'shell.toLight' : 'shell.toDark')"
          @click="toggle"
        >
          <SunIcon v-if="isDark" />
          <MoonIcon v-else />
        </Button>
      </div>
    </header>
    <main class="flex-1 p-4">
      <TooltipProvider>
        <slot />
      </TooltipProvider>
    </main>
    <Toaster :theme="isDark ? 'dark' : 'light'" />
  </div>
</template>
