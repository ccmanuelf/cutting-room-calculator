<script setup lang="ts">
import type { Result, SettingUsed } from '@/api'
import { IconCompass, IconInfoCircle, IconLock, IconSettings } from '@tabler/icons-vue'
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import FoldButton from '@/components/calc/FoldButton.vue'
import { useFolds } from '@/lib/folds'
import { exactNumber } from '@/lib/format'
import { unitWord } from '@/lib/settingWords'
import { shownUnit, toShown, units } from '@/lib/units'

// Settings this run used, exact: the values the calculation took, never rounded for display (the Dec 17 review found
// 0.3627 shown as 0.36). A value changed for this run only, or kept by the published sample, is marked. The list starts
// folded under the answer (lib/folds.ts); its heading, who may change it, how many values are estimates and the
// guide's note stay in view. It opens by itself when this run changed a setting for this run only, so that mark is in
// view (S4, AC8).
const props = defineProps<{ view: Result, guide: boolean }>()
const { t } = useI18n()
const fold = useFolds(() => ['p-set'])
const power = computed(() => props.view.shows_cost)

function shown(s: SettingUsed): string {
  if (typeof s.value === 'boolean' || s.kind === 'bool')
    return s.value ? t('cut.on') : t('cut.off')
  if (s.value === null || s.value === undefined)
    return t('cut.settings.notSet')
  const unit = shownUnit(s.unit, units.value)
  const text = exactNumber(toShown(Number(s.value), s.unit, units.value) as number, s.unit)
  if (unit.startsWith('$/'))
    return `$${text}${unit.slice(1)}`
  return `${text} ${unit === 'count' ? '' : unitWord(unit)}`.trim()
}
const rows = computed(() => props.view.settings_used.filter(s => !s.cost || power.value))
// The published sample keeps its own setting as a one-run value marked "sample"; that one leaves the list folded.
watch(() => rows.value.some(s => s.one_run && s.source !== 'sample'), (changed) => {
  if (changed)
    fold['p-set'] = true
}, { immediate: true })
// The estimate marks are flags the reader needs, so their count stays in the heading while the list is folded.
const estimates = computed(() => rows.value.filter(s => s.estimate && !s.one_run && s.source !== 'sample').length)
function mark(s: SettingUsed) {
  if (s.source === 'sample')
    return t('cut.settings.sample')
  if (s.one_run)
    return t('cut.settings.oneRun')
  return s.estimate ? t('cut.settings.estimate') : ''
}
</script>

<template>
  <section id="p-set" class="panel sec" :class="{ folded: !fold['p-set'] && !guide }" aria-labelledby="set-h" style="margin-top:28px" data-testid="settings-used">
    <div class="ph">
      <h3 id="set-h" class="hic"><IconSettings class="ic" aria-hidden="true" />{{ t('cut.settings.title') }}</h3>
      <span class="lock">
        <IconInfoCircle v-if="power" class="ic" aria-hidden="true" /><IconLock v-else class="ic" aria-hidden="true" />
        {{ power ? t('cut.settings.power') : t('cut.settings.readOnly') }}
      </span>
      <span v-if="estimates" class="muted small" data-testid="estimate-count">{{ t('cut.settings.estimates', { n: estimates }, estimates) }}</span>
      <FoldButton v-model:open="fold['p-set']" controls="p-set-body" :name="t('cut.settings.title')" />
    </div>
    <p v-if="guide" class="gnote"><IconCompass class="ic" aria-hidden="true" /><span>{{ power ? t('cut.settings.guidePower') : t('cut.settings.guideCreator') }}</span></p>
    <div v-show="fold['p-set']" id="p-set-body" class="sets">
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
