<script setup lang="ts">
import type { Fill } from '@/screens/PlanScreen.vue'
import { IconRuler2 } from '@tabler/icons-vue'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppShell from '@/components/shared/AppShell.vue'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { refreshSession, session, signOut } from '@/lib/session'
import { units } from '@/lib/units'
import AccountsScreen from '@/screens/AccountsScreen.vue'
import GuideScreen from '@/screens/GuideScreen.vue'
import PlanScreen from '@/screens/PlanScreen.vue'
import SavedScreen from '@/screens/SavedScreen.vue'
import SettingsScreen from '@/screens/SettingsScreen.vue'
import SimpleScreen from '@/screens/SimpleScreen.vue'
import SignInScreen from '@/screens/SignInScreen.vue'

const { t } = useI18n()
// The simple first screen opens first, for every role (the owner, Dec 23: "Yes, for every role"); the full planner is
// its own tab, one tap away.
const tab = ref('simple')
const loadError = ref('')
// Set by the guide's "Try it" button, a saved result's "Run again" or the simple screen's "Open the full planner": the
// plan screen fills its form from it.
const fill = ref<Fill | null>(null)

const needsSignIn = computed(() => session.value?.mode === 'team' && !session.value.signed_in)
// The public demo has no accounts or team mode (its visitors are PowerUsers, so Accounts stays hidden anyway).
const isAdmin = computed(() => session.value?.role === 'Admin' && !session.value.demo)
const demo = computed(() => !!session.value?.demo)
const metric = computed(() => units.value === 'metric')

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
  <AppShell :subtitle="t('app.subtitle')">
    <template #controls>
      <div class="seg" role="group" :aria-label="t('shell.units')">
        <button type="button" :aria-pressed="!metric" :aria-label="`yd · in, ${t('shell.imperial')}`" @click="units = 'imperial'">
          <IconRuler2 class="ic @max-[700px]:hidden" aria-hidden="true" /><span class="@max-[700px]:hidden">yd · in</span><span class="@min-[701px]:hidden">yd</span>
        </button>
        <button type="button" :aria-pressed="metric" :aria-label="`m · cm, ${t('shell.metric')}`" @click="units = 'metric'">
          <span class="@max-[700px]:hidden">m · cm</span><span class="@min-[701px]:hidden">m</span>
        </button>
      </div>
    </template>
    <p v-if="demo" class="shell-wrap demo-line" data-testid="demo-line">
      {{ t('app.demo') }}
    </p>
    <p v-if="demo" class="shell-wrap demo-server-line" data-testid="demo-server-line">
      {{ t('app.demoServer') }}
    </p>
    <p v-if="loadError" role="alert" class="shell-wrap pt-5 text-destructive">
      {{ loadError }}
    </p>
    <SignInScreen v-else-if="needsSignIn" class="shell-wrap pt-5" />
    <Tabs v-else-if="session" v-model="tab">
      <div class="shell-wrap tabbar">
        <!-- Wraps at phone width rather than widening the page. -->
        <TabsList class="max-w-full flex-wrap justify-start group-data-horizontal/tabs:h-auto">
          <TabsTrigger value="simple">{{ t('tabs.simple') }}</TabsTrigger>
          <TabsTrigger value="plan">{{ t('tabs.plan') }}</TabsTrigger>
          <TabsTrigger value="saved">{{ t('tabs.saved') }}</TabsTrigger>
          <TabsTrigger value="settings">{{ t('tabs.settings') }}</TabsTrigger>
          <TabsTrigger value="guide">{{ t('tabs.guide') }}</TabsTrigger>
          <TabsTrigger v-if="isAdmin" value="accounts">{{ t('tabs.accounts') }}</TabsTrigger>
        </TabsList>
        <span class="who" data-testid="signed-in-as">
          {{ demo ? t('shell.demo', { role: t(`roles.${session.role}`) }) : session.mode === 'solo' ? t('shell.solo') : t('shell.signedInAs', { name: session.username, role: t(`roles.${session.role}`) }) }}
        </span>
        <button v-if="session.mode === 'team' && session.signed_in" type="button" class="obtn" @click="signOut">{{ t('shell.signOut') }}</button>
      </div>
      <TabsContent value="simple">
        <SimpleScreen @planner="openPlan" />
      </TabsContent>
      <TabsContent value="plan">
        <PlanScreen :fill="fill" @filled="fill = null" />
      </TabsContent>
      <TabsContent value="saved">
        <div class="shell-wrap pt-5"><SavedScreen @rerun="openPlan" /></div>
      </TabsContent>
      <TabsContent value="settings">
        <div class="shell-wrap pt-5"><SettingsScreen /></div>
      </TabsContent>
      <TabsContent value="guide">
        <div class="shell-wrap pt-5"><GuideScreen @try="openPlan" /></div>
      </TabsContent>
      <TabsContent v-if="isAdmin" value="accounts">
        <div class="shell-wrap pt-5"><AccountsScreen /></div>
      </TabsContent>
    </Tabs>
    <template #footer>
      {{ t('app.footer') }}
    </template>
  </AppShell>
</template>

<style scoped>
.tabbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; padding-top: 14px; }
.demo-line { padding-top: 14px; font-size: 14px; font-weight: 600; color: var(--foreground); }
.demo-server-line { padding-top: 2px; font-size: 14px; color: var(--muted-foreground); }
.who { margin-left: auto; font-size: 14px; color: var(--muted-foreground); }
</style>
