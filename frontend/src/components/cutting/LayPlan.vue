<script setup lang="ts">
import type { Result } from '@/api'
import type { Group } from '@/lib/result'
import { IconAlertTriangle, IconCircleCheck, IconStack2 } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { number } from '@/lib/format'
import { cuttingSettings, groups, tableLength } from '@/lib/result'
import { shownUnit, toShown, units } from '@/lib/units'
import Sideways from '@/components/shared/Sideways.vue'

// The lay plan, grouped by fabric and color: each group's spreads drawn on the table, then listed. A spread never
// mixes groups. A spread longer than the table is drawn past it, hatched, and named.
const props = defineProps<{ view: Result }>()
const { t } = useI18n()
const table = computed(() => tableLength(props.view))
const list = computed(() => groups(props.view))
const lu = computed(() => shownUnit('yd', units.value))
const L = (yd: number, places = 2) => number(toShown(yd, 'yd', units.value) as number, places)

function chip(g: Group) {
  const over = g.over_past_splice
  const pct = g.ordered ? (over / g.ordered) * 100 : 0
  const tol = g.ordered ? (g.tolerance / g.ordered) * 100 : 0
  if (over === 0)
    return { ok: true, text: t('cut.lay.exact', { cut: number(g.cut - g.splice, 0), ordered: number(g.ordered, 0) }) }
  // With overproduction off, extra pieces come from the marker's own sizes, not from an allowance (review finding).
  if (!props.view.inputs.choices.overproduction_allowed)
    return { ok: true, text: t('cut.lay.markerOver', { n: number(over, 0), pct: number(pct, 1) }, over) }
  if (over <= g.tolerance + 1e-9)
    return { ok: true, text: t('cut.lay.inside', { n: number(over, 0), pct: number(pct, 1), tol: number(tol, 1) }, over) }
  return { ok: false, text: t('cut.lay.past', { n: number(over, 0), pct: number(pct, 1), tol: number(tol, 1) }, over) }
}

function drawing(g: Group) {
  const maxL = Math.max(table.value, ...g.spreads.map(s => s.lay))
  const pc = (x: number) => `${((x / maxL) * 100).toFixed(2)}%`
  const step = table.value >= 20 ? 5 : 3
  const ticks = [] as { at: number, label: string, cls: string }[]
  for (let y = 0; y <= table.value + 1e-9; y += step)
    ticks.push({ at: y, label: `${L(y, 0)} ${lu.value}`, cls: y === 0 ? 'first' : y / maxL > 0.95 ? 'end' : '' })
  return { bed: pc(table.value), ticks: ticks.map(k => ({ ...k, left: pc(k.at) })), width: (lay: number) => pc(lay), short: (lay: number) => lay / maxL < 0.22 }
}
// One value for every fabric (Dec 23 on); a run saved before then names each fabric type's own.
const named = (fabric: string | null, text: string) => (fabric === null ? text : `${fabric} ${text}`)
const maxPlies = computed(() => cuttingSettings(props.view, 'max_plies')
  .map(({ fabric, setting: s }) => named(fabric, String(s?.value ?? ''))).join(', '))
const endAllow = computed(() => cuttingSettings(props.view, 'end_allowance_in')
  .map(({ fabric, setting: s }) => named(fabric, `${number(toShown(Number(s?.value ?? 0), 'in', units.value) as number, 2)} ${shownUnit('in', units.value)}`))
  .join(', '))
const items = (s: Group['spreads'][number]) => s.items.map(i => [i.item, i.size].filter(Boolean).join(' ')).join(' + ')
</script>

<template>
  <section id="p-lay" class="panel" aria-labelledby="lay-h" data-testid="lay-plan">
    <div class="ph">
      <h3 id="lay-h" class="hic"><IconStack2 class="ic" aria-hidden="true" />{{ t('cut.lay.title') }}</h3>
      <span class="muted small">{{ t('cut.lay.lead') }}</span>
    </div>
    <div v-for="g in list" :key="g.name" class="grp" :data-testid="`group-${g.name}`">
      <div class="grp-h">
        <b>{{ g.name }}</b>
        <span class="chip" :class="chip(g).ok ? 'okc' : 'wc'">
          <IconCircleCheck v-if="chip(g).ok" class="ic" aria-hidden="true" /><IconAlertTriangle v-else class="ic" aria-hidden="true" />{{ chip(g).text }}
        </span>
        <span v-if="g.splice" class="chip nc">{{ t('cut.lay.splice', { n: number(g.splice, 0) }, g.splice) }}</span>
        <span v-if="g.spreads.some(s => s.lay > table)" class="chip wc"><IconAlertTriangle class="ic" aria-hidden="true" />{{ t('cut.lay.longCount', { n: g.spreads.filter(s => s.lay > table).length, table: L(table, 0), u: lu }, g.spreads.filter(s => s.lay > table).length) }}</span>
        <span class="muted small" style="margin-left:auto">{{ L(g.fabric_yd, 1) }} {{ lu }} · {{ t('cut.lay.rolls', { n: g.rolls }, g.rolls) }}</span>
      </div>
      <div class="tdraw" role="img" :aria-label="t('cut.lay.drawAria', { n: g.spreads.length, table: L(table, 0), u: lu }, g.spreads.length)">
        <div class="tbed" :style="{ width: drawing(g).bed }" />
        <span v-for="k in drawing(g).ticks" :key="k.at" class="tk" :class="k.cls" :style="{ left: k.left }">{{ k.label }}</span>
        <div v-for="s in g.spreads" :key="s.index" class="trow">
          <div class="tl">
            {{ t('cut.lay.spreadLine', { n: s.index, lay: L(s.lay), u: lu }) }}
            <span v-if="s.lay > table" class="past"><IconAlertTriangle class="ic" aria-hidden="true" />{{ t('cut.lay.pastTable', { by: L(s.lay - table), table: L(table, 0), u: lu }) }}</span>
          </div>
          <div class="tb" :class="{ short: drawing(g).short(s.lay) }" :style="{ 'width': drawing(g).width(s.lay), '--c': 'var(--chart-1)', '--t': 'var(--primary-foreground)' }">
            <span v-if="s.lay > table" class="past-zone" :style="{ width: `${(((s.lay - table) / s.lay) * 100).toFixed(2)}%` }" />
            <span class="cnt" :class="{ out: drawing(g).short(s.lay) }">{{ t('cut.lay.plies', { n: s.plies }, s.plies) }}</span>
          </div>
        </div>
      </div>
      <Sideways>
        <table class="sprs">
          <thead>
            <tr><th>{{ t('cut.lay.spread') }}</th><th>{{ t('cut.lay.marker') }}</th><th>{{ t('cut.lay.pliesCol') }}</th><th>{{ t('cut.lay.lay') }}</th><th>{{ t('cut.lay.pcsPly') }}</th><th>{{ t('cut.lay.pieces') }}</th></tr>
          </thead>
          <tbody>
            <tr v-for="s in g.spreads" :key="s.index" :class="{ long: s.lay > table }">
              <td>{{ s.index }} · {{ items(s) }}</td>
              <td class="num">{{ s.marker }}</td>
              <td class="num">{{ s.plies }}</td>
              <td class="num">{{ L(s.lay) }} {{ lu }}<span v-if="s.lay > table" class="sr">{{ t('cut.lay.longerSr') }}</span></td>
              <td class="num">{{ s.items.reduce((a, i) => a + i.pieces_per_ply, 0) }}</td>
              <td class="num">{{ number(s.pieces, 0) }}</td>
            </tr>
          </tbody>
        </table>
      </Sideways>
    </div>
    <p class="small muted" style="margin:4px 2px 0">{{ t('cut.lay.foot', { end: endAllow, plies: maxPlies }) }}</p>
  </section>
</template>
