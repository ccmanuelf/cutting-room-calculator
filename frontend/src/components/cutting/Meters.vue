<script setup lang="ts">
import type { Result } from '@/api'
import { IconGauge } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { number, shownParts } from '@/lib/format'
import { longSpreads } from '@/lib/result'

// Where the shift goes: the cutting crew, the support crew (when the site has one), plotters and tables, each against
// its hours in the horizon. The one that sets the pace is marked; past the horizon its bar turns amber and a line says
// how much longer the order takes with the same crews.
const props = defineProps<{ view: Result, partial: boolean }>()
const { t } = useI18n()
const c = computed(() => props.view.output.capacity)

interface Meter { key: string, name: string, used: number, shown?: number, avail: number, shifts: number, pace: boolean, off?: string }
const meters = computed<Meter[]>(() => {
  const x = c.value
  // The crews' hours as the tiles and the people section show them, so they add up to the work hours as shown.
  const [crewShown, supportShown] = x.support_crew > 0 ? shownParts(x.work_hours, x.crew_hours, x.support_hours) : [x.crew_hours, 0]
  const list: Meter[] = [
    { key: 'crew', name: t('cut.meters.crew', { n: x.crew }, x.crew), used: x.crew_hours, shown: crewShown, avail: x.crew_hours_per_shift, shifts: x.shifts_crew, pace: x.bottleneck === 'crew' },
    ...(x.support_crew > 0
      ? [{ key: 'support', name: t('cut.meters.support', { n: x.support_crew }, x.support_crew), used: x.support_hours, shown: supportShown, avail: x.support_hours_per_shift, shifts: x.shifts_support, pace: x.bottleneck === 'support' }]
      : []),
    { key: 'plotters', name: t('cut.meters.plotters', { n: x.plotters }), used: x.plotter_hours, avail: x.plotter_hours_per_shift, shifts: x.shifts_plotter, pace: x.bottleneck === 'plotters' },
  ]
  list.push(x.relaxation_on
    ? { key: 'tables', name: t('cut.meters.tables', { n: x.tables }), used: x.table_hours, avail: x.table_hours_per_shift, shifts: x.shifts_table, pace: x.bottleneck === 'tables' }
    : { key: 'tables', name: t('cut.meters.tables', { n: x.tables }), used: 0, avail: 0, shifts: 0, pace: false, off: t('cut.meters.tablesOff') })
  return list
})
const horizon = computed(() => c.value.horizon_shifts as number)
const past = computed<number>(() => c.value.past_horizon_hours)
const extra = computed<number>(() => c.value.extra_shifts)
const ifFit = computed(() => longSpreads(props.view).length > 0)
const fill = (m: Meter) => Math.min(100, (m.shifts / horizon.value) * 100)
</script>

<template>
  <section class="meters" aria-labelledby="met-h" data-testid="meters">
    <h2 id="met-h" class="hic"><IconGauge class="ic" aria-hidden="true" />{{ ifFit ? t('cut.meters.titleIfFit') : t('cut.meters.title') }}</h2>
    <div
      v-for="m in meters"
      :key="m.key"
      class="mt"
      :class="{ pace: m.pace, over: !m.off && m.used - m.avail * horizon >= 0.005, off: m.off }"
      :data-testid="`meter-${m.key}`"
    >
      <div class="mt-top">
        <span class="mt-name">{{ m.name }}</span>
        <span v-if="m.pace" class="chip pace-chip"><span class="dot" />{{ t('cut.meters.pace') }}</span>
        <span v-if="m.off" class="mt-val">{{ m.off }}</span>
        <span v-else class="mt-val">
          <i18n-t :keypath="horizon > 1 ? 'cut.meters.valueMany' : 'cut.meters.valueOne'" scope="global">
            <template #used><b class="num">{{ number(m.shown ?? m.used, 2) }}</b></template>
            <template #avail>{{ number(m.avail * horizon, 1) }}</template>
            <template #n>{{ horizon }}</template>
            <template #hours><span class="num">{{ number(m.shifts * c.shift_hours, 2) }}</span></template>
          </i18n-t>
        </span>
      </div>
      <div
        class="track"
        :role="m.off ? undefined : 'img'"
        :aria-label="m.off ? undefined : t('cut.meters.aria', { name: m.name, pct: Math.round((m.shifts / horizon) * 100), horizon })"
      >
        <div v-if="!m.off" class="fill" :style="{ transform: `scaleX(${(fill(m) / 100).toFixed(4)})` }" />
      </div>
      <div v-if="m.pace && past > 0" class="fix" data-testid="meter-fix">
        <span>{{ partial ? t('cut.meters.moreAtLeast', { hours: number(past, 1) }) : t('cut.meters.more', { hours: number(past, 1), n: extra }, extra) }}</span>
      </div>
    </div>
  </section>
</template>
