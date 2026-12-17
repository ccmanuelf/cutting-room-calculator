<script setup lang="ts">
import type { ColDef } from 'ag-grid-community'
import type { ExportKind, Result } from '@/api'
import type { Row } from '@/lib/report'
import { DownloadIcon } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import ChartCanvas from '@/components/shared/ChartCanvas.vue'
import DataGrid from '@/components/shared/DataGrid.vue'
import { download } from '@/api'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { withUnit } from '@/lib/format'
import { bomRows, capacityRows, costRows, cutPlanRows, minuteRows, summaryRows } from '@/lib/report'
import { shownUnit, units } from '@/lib/units'

const props = defineProps<{ result: Result }>()
const { t, locale } = useI18n()

// Recomputed when the language or the unit system changes.
const sections = computed(() => {
  void locale.value
  void units.value
  const out: { key: string, rows: Row[] }[] = [
    { key: 'summary', rows: summaryRows(props.result) },
    { key: 'capacity', rows: capacityRows(props.result) },
    { key: 'bom', rows: bomRows(props.result) },
    { key: 'minutes', rows: minuteRows(props.result) },
  ]
  if (props.result.shows_cost && props.result.output.cost)
    out.push({ key: 'cost', rows: costRows(props.result) })
  return out
})

const plan = computed(() => {
  void units.value
  return cutPlanRows(props.result)
})

const planColumns = computed<ColDef[]>(() => [
  { field: 'spread', headerName: t('result.spread') },
  { field: 'group', headerName: t('result.group') },
  { field: 'plies', headerName: t('result.plies') },
  { field: 'lay', headerName: t('result.lay', { unit: shownUnit('yd') }) },
  { field: 'items', headerName: t('result.items') },
  { field: 'pieces', headerName: t('result.pieces') },
])

const lines = computed(() => props.result.output.lines.map((l: any) => ({ id: l.row, ...l, exact: l.exact ? t('result.yes') : t('result.no') })))
const lineColumns = computed<ColDef[]>(() => [
  { field: 'row', headerName: t('result.rowHeader') },
  { field: 'item', headerName: t('line.item') },
  { field: 'size', headerName: t('line.size') },
  { field: 'color', headerName: t('line.color') },
  { field: 'fabric_type', headerName: t('line.fabricType') },
  { field: 'quantity', headerName: t('result.ordered') },
  { field: 'pieces_cut', headerName: t('result.cut') },
  { field: 'over', headerName: t('result.overShort') },
  { field: 'exact', headerName: t('result.exact') },
])

// Days of cutting by resource: the longest one sets the capacity.
const chart = computed(() => {
  void locale.value
  const c = props.result.output.capacity
  return {
    labels: [t('bottleneck.crew'), t('bottleneck.plotters'), t('bottleneck.tables')],
    data: [c.days_crew ?? 0, c.days_plotter ?? 0, c.days_table ?? 0].map(v => Number(v.toFixed(2))),
  }
})

const notes = computed(() => [
  ...(props.result.output.flags ?? []).map((text: string) => ({ kind: 'flag', text })),
  ...props.result.output.warnings.map((text: string) => ({ kind: 'warning', text })),
])

async function exportAs(kind: ExportKind) {
  try {
    await download(props.result.id, kind)
  }
  catch (err) {
    toast.error(t('result.exportFailed', { reason: err instanceof Error ? err.message : String(err) }))
  }
}

const headline = computed(() => withUnit(props.result.output.capacity.pieces_per_week, 'pieces/week'))
</script>

<template>
  <Card data-testid="result">
    <CardHeader>
      <CardTitle>{{ t('result.title', { name: result.name || t('result.untitled'), id: result.id }) }}</CardTitle>
      <p class="text-body text-muted-foreground">
        {{ t('result.meta', { profile: result.profile, version: result.settings_version, by: result.created_by }) }}
      </p>
    </CardHeader>
    <CardContent class="flex flex-col gap-6">
      <p class="text-heading" data-testid="headline">
        {{ t('result.headline', { value: headline }) }}
      </p>

      <div class="grid grid-cols-1 gap-6 md:grid-cols-2">
        <section v-for="s in sections" :key="s.key" :data-testid="`section-${s.key}`">
          <h3 class="pb-2 text-heading-compact">
            {{ t(`result.sections.${s.key}`) }}
          </h3>
          <table class="w-full text-body">
            <tbody>
              <tr v-for="row in s.rows" :key="row.label" class="border-b border-border">
                <th scope="row" class="py-1 pr-4 text-left font-normal text-muted-foreground">
                  {{ row.label }}
                </th>
                <td class="py-1 text-right tabular-nums">
                  {{ row.value }}
                </td>
              </tr>
            </tbody>
          </table>
        </section>
      </div>

      <section>
        <h3 class="pb-2 text-heading-compact">
          {{ t('result.sections.chart') }}
        </h3>
        <ChartCanvas
          :labels="chart.labels"
          :series="[{ label: t('result.daysOfCutting'), data: chart.data, role: 'main' }]"
          :ariaLabel="t('result.chartLabel')"
          :axis-label="t('units.days')"
        />
      </section>

      <section>
        <h3 class="pb-2 text-heading-compact">
          {{ t('result.sections.cutPlan') }}
        </h3>
        <DataGrid :rows="plan" :columns="planColumns" />
      </section>

      <section>
        <h3 class="pb-2 text-heading-compact">
          {{ t('result.sections.lines') }}
        </h3>
        <DataGrid :rows="lines" :columns="lineColumns" />
      </section>

      <section data-testid="assumptions">
        <h3 class="pb-2 text-heading-compact">
          {{ t('result.sections.assumptions') }}
        </h3>
        <ul class="flex flex-col gap-1 text-body">
          <li v-for="n in notes" :key="n.text" class="flex gap-2">
            <Badge :variant="n.kind === 'warning' ? 'default' : 'outline'">
              {{ t(`result.${n.kind}`) }}
            </Badge>
            <span>{{ n.text }}</span>
          </li>
          <li v-for="d in result.differs_from_default" :key="`d-${d.name}`" class="flex gap-2">
            <Badge variant="outline">
              {{ t('result.differs') }}
            </Badge>
            <span>{{ t('result.differsText', { label: d.label, value: d.value, default: d.default, unit: d.unit }) }}</span>
          </li>
          <li v-for="c in result.one_run_changes" :key="`c-${c.scope}-${c.name}`" class="flex gap-2">
            <Badge variant="outline">
              {{ t('result.oneRun') }}
            </Badge>
            <span>{{ t('result.oneRunText', { label: c.label, from: c.from, to: c.to, unit: c.unit }) }}</span>
          </li>
          <li v-if="!notes.length && !result.differs_from_default.length && !result.one_run_changes.length">
            {{ t('result.noNotes') }}
          </li>
        </ul>
      </section>

      <div class="flex flex-wrap gap-2">
        <Button v-for="kind in (['csv', 'xlsx', 'pdf', 'json'] as const)" :key="kind" @click="exportAs(kind)">
          <DownloadIcon /> {{ t(`result.export.${kind}`) }}
        </Button>
      </div>
    </CardContent>
  </Card>
</template>
