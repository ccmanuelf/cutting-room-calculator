<script setup lang="ts">
import type { Fill } from '@/lib/lines'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppShell from '@/components/shared/AppShell.vue'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { refreshSession, session } from '@/lib/session'
import AccountsScreen from '@/screens/AccountsScreen.vue'
import GuideScreen from '@/screens/GuideScreen.vue'
import PlanScreen from '@/screens/PlanScreen.vue'
import SavedScreen from '@/screens/SavedScreen.vue'
import SettingsScreen from '@/screens/SettingsScreen.vue'
import SignInScreen from '@/screens/SignInScreen.vue'

const { t } = useI18n()
const tab = ref('plan')
const loadError = ref('')
// Set by the guide's "Try it" button, or by a saved result's "Run again": the plan screen fills its form from it.
const fill = ref<Fill | null>(null)

const needsSignIn = computed(() => session.value?.mode === 'team' && !session.value.signed_in)
const isAdmin = computed(() => session.value?.role === 'Admin')

onMounted(async () => {
  try {
    await refreshSession()
  }
  catch {
    loadError.value = t('app.loadError')
  }
})

function openPlan(inputs: Fill) {
  fill.value = { ...inputs }
  tab.value = 'plan'
}
</script>

<template>
  <AppShell>
    <p v-if="loadError" role="alert" class="text-destructive">
      {{ loadError }}
    </p>
    <SignInScreen v-else-if="needsSignIn" />
    <Tabs v-else-if="session" v-model="tab" class="flex flex-col gap-4">
      <!-- Wraps at phone width rather than widening the page. -->
      <TabsList class="max-w-full flex-wrap group-data-horizontal/tabs:h-auto">
        <TabsTrigger value="plan">
          {{ t('tabs.plan') }}
        </TabsTrigger>
        <TabsTrigger value="saved">
          {{ t('tabs.saved') }}
        </TabsTrigger>
        <TabsTrigger value="settings">
          {{ t('tabs.settings') }}
        </TabsTrigger>
        <TabsTrigger value="guide">
          {{ t('tabs.guide') }}
        </TabsTrigger>
        <TabsTrigger v-if="isAdmin" value="accounts">
          {{ t('tabs.accounts') }}
        </TabsTrigger>
      </TabsList>
      <TabsContent value="plan">
        <PlanScreen :fill="fill" @filled="fill = null" />
      </TabsContent>
      <TabsContent value="saved">
        <SavedScreen @rerun="openPlan" />
      </TabsContent>
      <TabsContent value="settings">
        <SettingsScreen />
      </TabsContent>
      <TabsContent value="guide">
        <GuideScreen @try="openPlan" />
      </TabsContent>
      <TabsContent v-if="isAdmin" value="accounts">
        <AccountsScreen />
      </TabsContent>
    </Tabs>
  </AppShell>
</template>
