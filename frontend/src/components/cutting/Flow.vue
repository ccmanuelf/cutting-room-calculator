<script setup lang="ts">
import type { Result } from '@/api'
import { IconClipboardList, IconClockHour4, IconCompass, IconRoute, IconScissors, IconStack2 } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { reveal } from '@/lib/folds'
import { number } from '@/lib/format'
import { crewMinutes, longSpreads } from '@/lib/result'
import { shownUnit, toShown, units } from '@/lib/units'

// How the answer was made: four steps, each feeding the next, each a link to its part of the page. A link opens a folded
// part before the page moves to it (lib/folds.ts).
const props = defineProps<{ view: Result, lines: number, guide: boolean, note: string, mathId: string }>()
const { t } = useI18n()
const o = computed(() => props.view.output)
const c = computed(() => o.value.capacity)
const lu = computed(() => shownUnit('yd', units.value))
const yd = computed(() => number(toShown(o.value.bom.fabric_yd, 'yd', units.value) as number, 1))
const by = computed(() => t(`cut.pace.${c.value.bottleneck}`))
const ifFit = computed(() => longSpreads(props.view).length > 0)
const shiftsText = computed(() => c.value.shifts <= 1
  ? t('cut.answer.ofShift', { shifts: number(c.value.shifts, 2), shift: number(c.value.shift_hours, 0) })
  : t('cut.answer.shifts', { shifts: number(c.value.shifts, 2), shift: number(c.value.shift_hours, 0) }))
// A count with its word, one or many ("1 roll", "2 rolls").
const count = (word: string, n: number) => t(`cut.count.${word}`, { n: number(n, 0) }, n)
const steps = computed(() => [
  { href: '#p-order', icon: IconClipboardList, title: t('cut.flow.order'), main: t('cut.flow.pieces', { n: number(o.value.order.quantity, 0) }), sub: t('cut.flow.orderSub', { lines: count('lines', props.lines), groups: count('groups', o.value.bom.groups.length) }) },
  { href: '#p-lay', icon: IconStack2, title: t('cut.flow.layplan'), main: t('cut.flow.spreads', { spreads: count('spreads', o.value.counts.spreads), plies: count('plies', o.value.counts.plies) }), sub: t('cut.flow.layplanSub', { yd: yd.value, u: lu.value, rolls: count('rolls', o.value.bom.rolls), cut: number(o.value.order.pieces_cut, 0) }) },
  { href: '#p-min', icon: IconClockHour4, title: t('cut.flow.minutes'), main: t('cut.flow.crewMin', { n: number(crewMinutes(props.view), 1) }), sub: t('cut.flow.plotterMin', { n: number(o.value.minutes.printing, 1) }) },
  { href: '#answer-label', icon: IconScissors, title: t('cut.flow.hours'), main: ifFit.value ? t('cut.flow.hoursIfFit', { n: number(c.value.cutting_hours, 1) }) : t('cut.flow.hoursN', { n: number(c.value.cutting_hours, 1) }), sub: t('cut.flow.hoursSub', { shifts: shiftsText.value, by: by.value }) },
])
// With a support crew the hours come from each crew's own minutes, so the story names both (review finding, Dec 22).
const story = computed(() => t(c.value.support_crew > 0 ? 'cut.flow.storySupport' : 'cut.flow.story', {
  pieces: number(o.value.order.quantity, 0),
  lines: count('lines', props.lines),
  spreads: count('spreads', o.value.counts.spreads),
  plies: count('plies', o.value.counts.plies),
  yd: yd.value,
  u: lu.value,
  rolls: count('rolls', o.value.bom.rolls),
  crew: number(c.value.support_crew > 0 ? c.value.crew_hours * 60 : crewMinutes(props.view), 1),
  support: number(c.value.support_hours * 60, 1),
  plotter: number(o.value.minutes.printing, 1),
  hours: number(c.value.cutting_hours, 1),
  by: by.value,
}))
</script>

<template>
  <section class="sec" aria-labelledby="flow-h" data-testid="flow">
    <div class="sec-h">
      <h2 id="flow-h" class="hic"><IconRoute class="ic" aria-hidden="true" />{{ t('cut.flow.title') }}</h2>
      <p>{{ t('cut.flow.lead') }} <a :href="`#${mathId}`" class="to-math" @click="reveal(mathId)">{{ t('cut.flow.toMath') }}</a></p>
    </div>
    <p v-if="guide" class="gnote"><IconCompass class="ic" aria-hidden="true" /><span>{{ note }} {{ story }}</span></p>
    <nav class="flow" :aria-label="t('cut.flow.aria')">
      <a v-for="(s, i) in steps" :key="i" class="step" :class="{ final: i === 3 }" :href="s.href" @click="reveal(s.href.slice(1))">
        <div class="n">{{ t('cut.flow.step', { n: i + 1 }) }}</div>
        <div class="t hic"><component :is="s.icon" class="ic" aria-hidden="true" />{{ s.title }}</div>
        <div class="m num">{{ s.main }}</div>
        <div class="d num">{{ s.sub }}</div>
      </a>
    </nav>
  </section>
</template>
