<script setup lang="ts">
import type { Result } from '@/api'
import { IconAlertTriangle, IconChartBar, IconClockHour4, IconCoin, IconListDetails, IconRulerMeasure, IconUsers } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { costParts, crewParts, number } from '@/lib/format'
import { longSpreads } from '@/lib/result'
import { shownUnit, toShown, units } from '@/lib/units'

// The totals in the tiles, in the order a cutting room plans (the owner, Dec 22): does it fit the shift (shifts and
// capacity at this mix), the fabric to issue, the markers to request, the people, then cost per piece for PowerUser
// and Admin. Each figure is the backend's, shown rounded.
const props = defineProps<{ view: Result }>()
const { t } = useI18n()
const o = computed(() => props.view.output)
const c = computed(() => o.value.capacity)
const yd = (v: number) => toShown(v, 'yd', units.value) as number
const lu = computed(() => shownUnit('yd', units.value))
const nGroups = computed(() => o.value.bom.groups.length)
const ifFit = computed(() => longSpreads(props.view).length > 0)
// The two crews' hours, shown so they add up to the tile's total as shown.
function peopleSub() {
  const [crew, support] = crewParts(c.value)
  return t('cut.tiles.peopleSub', { crew: number(crew, 2), support: number(support, 2) })
}
const tiles = computed(() => {
  const markers = o.value.markers.length
  const list = [
    { key: 'need', icon: IconClockHour4, label: t('cut.tiles.shifts'), value: number(c.value.shifts, 2), unit: t('cut.tiles.shiftUnit', { n: c.value.shifts }, c.value.shifts === 1 ? 1 : 2), sub: t('cut.tiles.shiftsSub', { crew: c.value.crew, support: c.value.support_crew, horizon: t('cut.horizon.count', { n: c.value.horizon_shifts }, c.value.horizon_shifts) }), tag: 'CRP' },
    { key: 'pw', icon: IconChartBar, label: t('cut.tiles.capacity'), value: number(c.value.pieces_per_week, 0), unit: t('cut.tiles.pcsWk'), sub: t('cut.tiles.capacitySub', { plies: number(c.value.plies_per_week, 0), ph: number(c.value.pieces_per_hour, 0) }), tag: 'CRP' },
    { key: 'yd', icon: IconRulerMeasure, label: t('cut.tiles.fabric'), value: number(yd(o.value.bom.fabric_yd), 1), unit: lu.value, sub: t('cut.tiles.fabricSub', { v: number(yd(o.value.bom.fabric_yd_per_piece), 4), u: lu.value, rolls: t('cut.count.rolls', { n: number(o.value.bom.rolls, 0) }, o.value.bom.rolls), groups: t('cut.tiles.groups', { n: nGroups.value }, nGroups.value) }), tag: 'BOM' },
    { key: 'markers', icon: IconListDetails, label: t('cut.tiles.markers'), value: number(markers, 0), unit: '', sub: t('cut.tiles.markersSub', { spreads: t('cut.count.spreads', { n: number(o.value.counts.spreads, 0) }, o.value.counts.spreads), plies: t('cut.count.plies', { n: number(o.value.counts.plies, 0) }, o.value.counts.plies) }), tag: 'BOM' },
    { key: 'people', icon: IconUsers, label: t('cut.tiles.people'), value: number(c.value.work_hours, 2), unit: 'h', sub: c.value.support_crew > 0 ? peopleSub() : t('cut.tiles.peopleOne', { crew: number(c.value.crew_hours, 2) }), tag: 'CRP' },
  ]
  if (props.view.shows_cost && o.value.cost) {
    // Labor and marker paper shown so they add up to the order's cost as shown.
    const [labor, marker] = costParts(o.value.cost)
    list.push({ key: 'cpp', icon: IconCoin, label: t('cut.tiles.cost'), value: `$${number(o.value.cost.per_piece, 4)}`, unit: '', sub: t('cut.tiles.costSub', { labor: number(labor, 2), marker: number(marker, 2), total: number(o.value.cost.total, 2) }), tag: t('roles.PowerUser') })
  }
  return list
})
</script>

<template>
  <div class="tiles" :class="{ chk: ifFit }" data-testid="tiles">
    <div v-for="tile in tiles" :key="tile.key" class="tile" :data-testid="`tile-${tile.key}`">
      <div class="k"><component :is="tile.icon" class="ic" aria-hidden="true" />{{ tile.label }}<span class="tag">{{ tile.tag }}</span></div>
      <div class="v num">{{ tile.value }}<template v-if="tile.unit"> <small>{{ tile.unit }}</small></template></div>
      <div class="s">{{ tile.sub }}</div>
      <div v-if="ifFit" class="iff"><IconAlertTriangle class="ic" aria-hidden="true" />{{ t('cut.ifFit') }}</div>
    </div>
  </div>
</template>
