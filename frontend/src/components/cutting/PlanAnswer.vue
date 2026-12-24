<script setup lang="ts">
import type { Result } from '@/api'
import { IconAlertTriangle, IconCircleCheck, IconClockExclamation, IconMathFunction, IconPencilExclamation, IconScissors } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerCard from '@/components/calc/AnswerCard.vue'
import TickBar from '@/components/calc/TickBar.vue'
import { reveal } from '@/lib/folds'
import { crewParts, number } from '@/lib/format'
import { longSpreads, subjectLine, tableLength } from '@/lib/result'

// The answer: cutting hours for the order with the crews as they are (crews are fixed, Dec 19), shifts under it, the
// tick bar against the horizon, the resource that sets the pace, and one chip that says whether it fits. While a line
// is not complete, the hours cover the complete lines and say "at least".
const props = defineProps<{
  view: Result | null
  /** Lines left out because they are not complete yet: their numbers, 1-based. */
  partialLines: number[]
  empty: string
  emptyDetail?: string
  mathId?: string
}>()

const { t } = useI18n()
const cap = computed(() => props.view?.output.capacity)
const partial = computed(() => props.partialLines.length > 0)
const long = computed(() => (props.view ? longSpreads(props.view) : []))
const hours = computed(() => cap.value?.cutting_hours ?? 0)
const horizonHours = computed(() => cap.value?.horizon_hours ?? 0)
// Past the horizon: the engine's own figures, the ones the exports show (one calculation, review finding Dec 19).
const pastHours = computed<number>(() => cap.value?.past_horizon_hours ?? 0)
const extraShifts = computed<number>(() => cap.value?.extra_shifts ?? 0)
const over = computed(() => pastHours.value > 0)
const linesText = computed(() => props.partialLines.length === 1
  ? t('cut.answer.lineNotCounted', { n: props.partialLines[0] })
  : t('cut.answer.linesNotCounted', { n: props.partialLines.join(', ') }))

const second = computed(() => {
  if (!cap.value)
    return ''
  const shifts = cap.value.shifts
  const text = shifts <= 1
    ? t('cut.answer.ofShift', { shifts: number(shifts, 2), shift: number(cap.value.shift_hours, 0) })
    : t('cut.answer.shifts', { shifts: number(shifts, 2), shift: number(cap.value.shift_hours, 0) })
  return partial.value ? `${t('calc.atLeast')} ${text}` : text
})
const byWhom = computed(() => t(`cut.pace.${cap.value?.bottleneck ?? 'crew'}`))
const why = computed(() => {
  const c = cap.value
  if (!c)
    return null
  // The crews' hours as the tiles and meters show them (crewParts), so one figure reads the same on the page.
  const [crew, support] = crewParts(c)
  const hours: Record<string, [number, number]> = {
    crew: [crew, c.crew_hours_per_shift],
    support: [support, c.support_hours_per_shift],
    plotters: [c.plotter_hours, c.plotter_hours_per_shift],
    tables: [c.table_hours, c.table_hours_per_shift],
  }
  const [used, avail] = hours[c.bottleneck]
  return { by: byWhom.value, used: number(used, 2), avail: number(avail, 1) }
})
const horizonText = computed(() => t('cut.horizon.adj', { n: cap.value?.horizon_shifts ?? 1 }, cap.value?.horizon_shifts ?? 1))
const tableYd = computed(() => (props.view ? number(tableLength(props.view), 0) : ''))
const chip = computed(() => {
  if (long.value.length)
    return { tone: 'warn', icon: IconAlertTriangle, text: long.value.length === 1
      ? t('cut.answer.longOne', { n: long.value[0].index, by: number(long.value[0].lay - tableLength(props.view!), 2), table: tableYd.value })
      : t('cut.answer.longMany', { n: long.value.length, table: tableYd.value }) }
  if (partial.value && !over.value)
    return { tone: 'info', icon: IconPencilExclamation, text: t('cut.answer.partial', { lines: linesText.value }) }
  if (over.value) {
    const more = partial.value
      ? t('cut.answer.moreAtLeast', { hours: number(pastHours.value, 1) })
      : t('cut.answer.more', { hours: number(pastHours.value, 1), n: extraShifts.value }, extraShifts.value)
    return { tone: 'warn', icon: IconClockExclamation, text: t('cut.answer.over', { horizon: horizonText.value, more }) }
  }
  return { tone: 'ok', icon: IconCircleCheck, text: t('cut.answer.fits', { horizon: horizonText.value }) }
})
const label = computed(() => (long.value.length ? t('cut.answer.labelIfFit') : t('cut.answer.label')))
</script>

<template>
  <AnswerCard
    :label="label"
    :value="view ? number(hours, 1) : null"
    :unit="t('cut.answer.unit')"
    :second="second"
    :empty="empty"
    :at-least="partial"
    :at-least-label="t('cut.answer.labelAtLeast')"
    :tone="over || long.length ? 'warning' : 'normal'"
  >
    <template #icon><IconScissors class="ic" aria-hidden="true" /></template>
    <template #note><slot name="note" /></template>
    <template #empty>
      <p v-if="emptyDetail" class="small muted" data-testid="answer-empty-detail">{{ emptyDetail }}</p>
      <slot name="empty" />
    </template>
    <template #meter>
      <TickBar :used="hours" :horizon="horizonHours" />
      <p v-if="over" class="tk-cap" data-testid="past-horizon">
        {{ partial ? t('cut.answer.capAtLeast', { hours: number(pastHours, 1), cap: number(horizonHours, 0) }) : t('cut.answer.cap', { hours: number(pastHours, 1), cap: number(horizonHours, 0) }) }}
      </p>
    </template>
    <p v-if="why" class="ans-why" data-testid="answer-why">
      <i18n-t keypath="cut.answer.why" scope="global">
        <template #by><b>{{ why.by }}</b></template>
        <template #used><b class="num">{{ why.used }}</b></template>
        <template #avail><b class="num">{{ why.avail }}</b></template>
      </i18n-t>
    </p>
    <p v-if="view" class="small muted ans-product" data-testid="answer-product">{{ subjectLine(view, t) }}</p>
    <a v-if="mathId && !partial" class="hbtn see-math" :href="`#${mathId}`" @click="reveal(mathId)"><IconMathFunction class="ic" aria-hidden="true" />{{ t('calc.seeTheMath') }}</a>
    <span class="chip hchip" :class="{ warn: chip.tone === 'warn', info: chip.tone === 'info' }" data-testid="answer-chip">
      <component :is="chip.icon" class="ic" aria-hidden="true" /><span>{{ chip.text }}</span>
    </span>
    <template #actions><slot name="actions" /></template>
  </AnswerCard>
</template>

<style scoped>
.tk-cap { margin: 0 0 12px; font-size: 14px; color: var(--warning); font-weight: 600; }
.ans-product { margin: 8px 0 0; overflow-wrap: anywhere; }
.ans-why { font-size: 16px; line-height: 1.45; color: var(--foreground); margin: 0; }
.see-math { margin-top: 12px; margin-right: 8px; text-decoration: none; display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--primary); background: var(--card); color: var(--primary); border-radius: 9px; min-height: 40px; padding: 0 12px; font-weight: 600; font-size: 14px; }
/* A 44 px target at phone width (the owner's sweep at 360 px, Dec 23). */
@container (max-width: 700px) { .see-math { min-height: 44px; } }
.see-math:hover { background: var(--primary-soft); }
.chip { display: inline-flex; align-items: flex-start; gap: 6px; border-radius: 12px; padding: 6px 12px 6px 9px; font-size: 14px; font-weight: 600; line-height: 1.3; margin-top: 12px; border: 1px solid transparent; background: var(--success-soft); color: var(--success); }
.chip :deep(svg) { margin-top: 2px; }
.chip.warn { background: var(--card); color: var(--warning); border-color: var(--warning-line); }
.chip.info { background: var(--card); color: var(--muted-foreground); border-color: var(--border-strong); }
.small { font-size: 14px; }
.muted { color: var(--muted-foreground); }
</style>
