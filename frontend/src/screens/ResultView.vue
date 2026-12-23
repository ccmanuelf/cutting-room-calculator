<script setup lang="ts">
import type { Lang, Result } from '@/api'
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import ExportLinks from '@/components/cutting/ExportLinks.vue'
import Fabric from '@/components/cutting/Fabric.vue'
import LayPlan from '@/components/cutting/LayPlan.vue'
import MarkerList from '@/components/cutting/MarkerList.vue'
import MathView from '@/components/cutting/MathView.vue'
import Meters from '@/components/cutting/Meters.vue'
import Minutes from '@/components/cutting/Minutes.vue'
import PlanAnswer from '@/components/cutting/PlanAnswer.vue'
import SettingsUsed from '@/components/cutting/SettingsUsed.vue'
import Tiles from '@/components/cutting/Tiles.vue'
import { api } from '@/api'
import { exactNumber, number, savedBy, when } from '@/lib/format'
import { unitWord } from '@/lib/settingWords'
import { shownUnit, toShown, units } from '@/lib/units'

// A saved result, as the plan screen showed it when it was saved: the same answer, tiles, lay plan, marker list,
// minutes, math and settings, read back from the store in the page's language and units. Saved results never change.
const props = defineProps<{ id: number }>()
const emit = defineEmits<{ loaded: [Result] }>()
const { t, locale } = useI18n()
const view = ref<Result | null>(null)

/** A one-run change's value as the page shows settings: on or off, not set, or the number in the page's units with
 * its unit (a count or a switch takes none). */
function changed(c: { to: unknown, unit: string }) {
  if (typeof c.to === 'boolean')
    return c.to ? t('settings.on') : t('settings.off')
  if (c.to === null || c.to === undefined || c.to === '')
    return t('settings.notSet')
  const value = exactNumber(Number(toShown(Number(c.to), c.unit, units.value)), c.unit)
  const unit = ['count', 'on/off'].includes(c.unit) ? '' : unitWord(shownUnit(c.unit))
  return unit ? `${value} ${unit}` : value
}

watch([() => props.id, locale, units], async () => {
  view.value = await api.result(props.id, locale.value as Lang, units.value === 'metric' ? 'metric' : 'us')
  emit('loaded', view.value)
}, { immediate: true })
</script>

<template>
  <div v-if="view" class="crc" data-testid="saved-result">
    <div class="meta">
      <h2 class="name">{{ view.name }}</h2>
      <p class="muted small">{{ t('cut.savedMeta', { by: savedBy(view.created_by), at: when(view.created_at), profile: view.profile, version: view.settings_version }) }}</p>
      <p v-if="view.one_run_changes.length" class="chip-line" data-testid="one-run-changes">
        {{ t('cut.oneRun.used', { list: view.one_run_changes.map(c => `${c.label}: ${changed(c)}`).join(', ') }) }}
      </p>
      <ExportLinks v-if="view.id !== null && !view.older" :id="view.id" />
    </div>
    <p v-if="view.older" class="older" data-testid="older-result">{{ t('cut.older', { n: number(view.output.order.quantity, 0) }, view.output.order.quantity) }}</p>
    <template v-else>
    <div class="top">
      <div style="grid-area:ans"><PlanAnswer :view="view" :partial-lines="[]" :empty="''" math-id="saved-math" /></div>
      <div style="grid-area:order"><Tiles :view="view" /></div>
      <Meters :view="view" :partial="false" />
    </div>
    <div class="sec">
      <Fabric :view="view" />
      <MarkerList :view="view" />
      <LayPlan :view="view" style="margin-top:16px" />
    </div>
    <Minutes :view="view" />
    <MathView id="saved-math" :steps="view.math" />
    <SettingsUsed :view="view" :guide="false" />
    </template>
  </div>
</template>

<style scoped>
.meta { display: flex; flex-direction: column; gap: 8px; padding-top: 8px; }
.name { font-size: 22px; font-weight: 700; }
.muted { color: var(--muted-foreground); }
.small { font-size: 14px; margin: 0; }
.older { max-width: 60ch; padding: 14px 16px; border: 1px solid var(--border); border-radius: 8px; background: var(--card); }
.chip-line { margin: 0; font-size: 14px; color: var(--muted-foreground); border: 1px solid var(--border-strong); border-radius: 12px; padding: 6px 12px; align-self: flex-start; }
</style>
