<script setup lang="ts">
import type { Result } from '@/api'
import { IconAlertTriangle, IconChartBar, IconClockHour4, IconCoin, IconCylinder, IconRulerMeasure } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { number } from '@/lib/format'
import { longSpreads } from '@/lib/result'
import { shownUnit, toShown, units } from '@/lib/units'

// The totals in the tiles: fabric and rolls (for the BOM), capacity at this mix and shifts needed (for capacity
// planning), and cost per piece for PowerUser and Admin. Each figure is the backend's, shown rounded.
const props = defineProps<{ view: Result }>()
const { t } = useI18n()
const o = computed(() => props.view.output)
const c = computed(() => o.value.capacity)
const yd = (v: number) => toShown(v, 'yd', units.value) as number
const lu = computed(() => shownUnit('yd', units.value))
const nGroups = computed(() => o.value.bom.groups.length)
const ifFit = computed(() => longSpreads(props.view).length > 0)
const tiles = computed(() => {
  const list = [
    { key: 'yd', icon: IconRulerMeasure, label: t('cut.tiles.fabric'), value: number(yd(o.value.bom.fabric_yd), 1), unit: lu.value, sub: t('cut.tiles.perPiece', { v: number(yd(o.value.bom.fabric_yd_per_piece), 4), u: lu.value }), tag: 'BOM' },
    { key: 'rolls', icon: IconCylinder, label: t('cut.tiles.rolls'), value: number(o.value.bom.rolls, 0), unit: '', sub: t('cut.tiles.groups', { n: nGroups.value }, nGroups.value), tag: 'BOM' },
    { key: 'pw', icon: IconChartBar, label: t('cut.tiles.capacity'), value: number(c.value.pieces_per_week, 0), unit: t('cut.tiles.pcsWk'), sub: t('cut.tiles.capacitySub', { plies: number(c.value.plies_per_week, 0), ph: number(c.value.pieces_per_hour, 0) }), tag: 'CRP' },
    { key: 'need', icon: IconClockHour4, label: t('cut.tiles.shifts'), value: number(c.value.shifts, 2), unit: t('cut.tiles.shiftUnit', { n: c.value.shifts }, c.value.shifts === 1 ? 1 : 2), sub: t('cut.tiles.shiftsSub', { crew: c.value.crew, support: c.value.support_crew, horizon: t('cut.horizon.count', { n: c.value.horizon_shifts }, c.value.horizon_shifts) }), tag: 'CRP' },
  ]
  if (props.view.shows_cost && o.value.cost)
    list.push({ key: 'cpp', icon: IconCoin, label: t('cut.tiles.cost'), value: `$${number(o.value.cost.per_piece, 4)}`, unit: '', sub: t('cut.tiles.costSub', { labor: number(o.value.cost.labor, 2), marker: number(o.value.cost.marker, 2), total: number(o.value.cost.total, 2) }), tag: 'PowerUser' })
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
