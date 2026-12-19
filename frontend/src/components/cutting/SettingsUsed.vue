<script setup lang="ts">
import type { Result, SettingUsed } from '@/api'
import { IconCompass, IconInfoCircle, IconLock, IconSettings } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { exactNumber } from '@/lib/format'
import { shownUnit, toShown, units } from '@/lib/units'

// Settings this run used, exact: the values the calculation took, never rounded for display (the Dec 17 review found
// 0.3627 shown as 0.36). A value changed for this run only, or kept by the published sample, is marked.
const props = defineProps<{ view: Result, guide: boolean }>()
const { t } = useI18n()
const power = computed(() => props.view.shows_cost)

function shown(s: SettingUsed): string {
  if (typeof s.value === 'boolean' || s.kind === 'bool')
    return s.value ? t('cut.on') : t('cut.off')
  if (s.value === null || s.value === undefined)
    return t('cut.settings.notSet')
  const unit = shownUnit(s.unit, units.value)
  const text = exactNumber(toShown(Number(s.value), s.unit, units.value) as number)
  if (unit.startsWith('$/'))
    return `$${text}${unit.slice(1)}`
  return `${text} ${unit === 'count' ? '' : unit}`.trim()
}
const rows = computed(() => props.view.settings_used.filter(s => !s.cost || power.value))
function mark(s: SettingUsed) {
  if (s.source === 'sample')
    return t('cut.settings.sample')
  if (s.one_run)
    return t('cut.settings.oneRun')
  return s.estimate ? t('cut.settings.estimate') : ''
}
</script>

<template>
  <section id="p-set" class="panel sec" aria-labelledby="set-h" style="margin-top:28px" data-testid="settings-used">
    <div class="ph">
      <h3 id="set-h" class="hic"><IconSettings class="ic" aria-hidden="true" />{{ t('cut.settings.title') }}</h3>
      <span class="lock">
        <IconInfoCircle v-if="power" class="ic" aria-hidden="true" /><IconLock v-else class="ic" aria-hidden="true" />
        {{ power ? t('cut.settings.power') : t('cut.settings.readOnly') }}
      </span>
    </div>
    <p v-if="guide" class="gnote"><IconCompass class="ic" aria-hidden="true" /><span>{{ power ? t('cut.settings.guidePower') : t('cut.settings.guideCreator') }}</span></p>
    <div class="sets">
      <div v-for="s in rows" :key="`${s.scope}-${s.name}`" class="set" :class="{ chg: s.one_run || s.source === 'sample' }" :data-testid="`set-${s.scope}-${s.name}`">
        <span>{{ s.label }}<template v-if="mark(s)"> <small class="mark">{{ mark(s) }}</small></template></span>
        <b class="num">{{ shown(s) }}</b>
      </div>
    </div>
  </section>
</template>

<style scoped>
.mark { font-size: 12px; color: var(--subtle-foreground); }
</style>
