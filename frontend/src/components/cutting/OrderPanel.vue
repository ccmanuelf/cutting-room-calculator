<script setup lang="ts">
import type { FieldKey, Line, Mode, Problem } from '@/lib/order'
import type { PasteField } from '@/lib/paste'
import { IconClipboardList, IconCopy, IconMinus, IconPlus, IconTags, IconTicket, IconX } from '@tabler/icons-vue'
import { computed, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import GuideHint from '@/components/calc/GuideHint.vue'
import { shippedName } from '@/lib/names'
import { DEFAULTS, fieldsFor } from '@/lib/order'
import { isRowPaste, readRows } from '@/lib/paste'
import { unitWord } from '@/lib/settingWords'
import { shownUnit, units } from '@/lib/units'

// The order: one card per line, with its fields; Enter on the last field adds a line, rows pasted from a spreadsheet
// fill lines from the field you are in, and a line can be copied or removed (removing offers Undo). Under the lines,
// the run choices: markers known or estimated, ticketing, the planning horizon and the lay plan's preferences.
const props = defineProps<{
  lines: Line[]
  mode: Mode
  fabrics: string[]
  problems: Record<number, Partial<Record<FieldKey, Problem>>>
  configurator: boolean
  /** Marker making is on: a line can be marked as a new marker to nest. */
  markerMaking: boolean
  /** Field the guide points at: its line and key. */
  next: { id: number, key: FieldKey } | null
  guide: boolean
  hint: string
  summary: string
  ticketing: 'stack' | 'piece'
  horizon: number
  keepStyles: boolean
  optimize: 'fewest_spreads' | 'shortest_lay'
  overAllowed: boolean
}>()
const emit = defineEmits<{
  edit: [id: number, key: FieldKey, value: string]
  flag: [id: number, flag: 'new_marker' | 'allow_grouping', value: boolean]
  add: []
  copy: [id: number]
  remove: [id: number]
  paste: [startId: number, key: FieldKey, rows: { values: Record<string, string | number>, problems: Record<string, { code: string, raw: string }> }[]]
  mode: [Mode]
  ticketing: ['stack' | 'piece']
  horizon: [number]
  keepStyles: [boolean]
  optimize: ['fewest_spreads' | 'shortest_lay']
  overAllowed: [boolean]
}>()

const { t } = useI18n()
const fields = computed(() => fieldsFor(props.mode, props.configurator))
const fid = (line: Line, key: FieldKey) => `f-${line.id}-${key}`
const unitOf = (unit?: string) => (unit ? unitWord(shownUnit(unit, units.value)) : '')

function message(line: Line, key: FieldKey): string {
  const p = props.problems[line.id]?.[key]
  if (!p)
    return ''
  // A missing value is named once the field was touched, so a new line does not open full of warnings.
  if (p === 'needed' && !line.touched[key])
    return ''
  if (p === 'pasted')
    return line.pasted[key] ?? ''
  return t(`cut.problem.${p}`)
}
const isNext = (line: Line, key: FieldKey) => props.guide && props.next?.id === line.id && props.next.key === key
function described(line: Line, key: FieldKey) {
  const ids = [message(line, key) ? `${fid(line, key)}-m` : '', isNext(line, key) ? 'order-guide' : ''].filter(Boolean)
  return ids.length ? ids.join(' ') : undefined
}
const lineBad = (line: Line) => fields.value.some(f => message(line, f.key))
const title = (line: Line) => [line.values.item, line.values.size, line.values.color, shippedName(String(line.values.fabric_type ?? ''), props.fabrics)].filter(Boolean).join(' · ')

async function onEnter(event: KeyboardEvent, line: Line, key: FieldKey) {
  const last = fields.value.at(-1)!.key
  if (event.isComposing || line !== props.lines.at(-1) || key !== last)
    return
  event.preventDefault()
  emit('add')
  await nextTick()
  document.getElementById(fid(props.lines.at(-1)!, fields.value[0].key))?.focus()
}

const pasteFields = computed<PasteField[]>(() => fields.value.map(f => ({
  key: f.key,
  kind: f.kind === 'choice' ? 'choice' : f.kind,
  options: f.kind === 'choice' ? props.fabrics : undefined,
  shown: f.kind === 'choice' ? (o: string) => shippedName(o, props.fabrics) : undefined,
  decimals: f.kind === 'number' && !f.whole,
  names: [t(`cut.field.${f.key}`).toLowerCase(), ...(t(`cut.paste.${f.key}`).toLowerCase().split(';'))],
})))
function onPaste(event: ClipboardEvent, line: Line, key: FieldKey) {
  const text = event.clipboardData?.getData('text') ?? ''
  if (!isRowPaste(text))
    return
  event.preventDefault()
  const pasted = readRows(text, pasteFields.value, key)
  if (pasted.rows.length)
    emit('paste', line.id, key, pasted.rows)
}
</script>

<template>
  <section id="p-order" class="panel" aria-labelledby="order-h" data-testid="order">
    <div class="ph">
      <h3 id="order-h" class="hic"><IconClipboardList class="ic" aria-hidden="true" />{{ t('cut.order.title') }}</h3>
      <span v-if="summary" id="order-sum" class="muted small">{{ summary }}</span>
      <button type="button" class="obtn sp" data-testid="add-line" @click="emit('add')"><IconPlus class="ic" aria-hidden="true" />{{ t('cut.order.add') }}</button>
    </div>
    <div class="seg mode" role="group" :aria-label="t('cut.order.modeLabel')">
      <button type="button" :aria-pressed="mode === 'known'" data-testid="mode-known" @click="emit('mode', 'known')">{{ t('cut.order.known') }}</button>
      <button type="button" :aria-pressed="mode === 'estimate'" data-testid="mode-estimate" @click="emit('mode', 'estimate')">{{ t('cut.order.estimate') }}</button>
    </div>
    <GuideHint v-if="guide" id="order-guide" :text="hint" />
    <p class="legend"><i>*</i> {{ t('cut.order.legend') }}</p>
    <div>
      <div v-for="(line, n) in lines" :key="line.id" class="line" :class="{ bad: lineBad(line) }" :data-testid="`line-${n + 1}`">
        <div class="lh">
          <b>{{ t('cut.order.line', { n: n + 1 }) }}</b><span class="muted small">{{ title(line) }}</span>
          <button type="button" class="ibtn dup" :aria-label="t('cut.order.copy', { n: n + 1 })" @click="emit('copy', line.id)"><IconCopy class="ic" aria-hidden="true" /></button>
          <button v-if="lines.length > 1" type="button" class="ibtn x" :aria-label="t('cut.order.remove', { n: n + 1 })" @click="emit('remove', line.id)"><IconX class="ic" aria-hidden="true" /></button>
        </div>
        <div class="fields">
          <div v-for="f in fields" :key="f.key" class="f" :class="{ miss: message(line, f.key), next: isNext(line, f.key) }" :data-f="f.key">
            <label :for="fid(line, f.key)">
              {{ t(`cut.field.${f.key}`) }}<template v-if="f.unit"> <span class="u">{{ unitOf(f.unit) }}</span></template><i v-if="f.required" aria-hidden="true">*</i>
            </label>
            <select
              v-if="f.kind === 'choice'"
              :id="fid(line, f.key)"
              :value="line.values[f.key]"
              :aria-required="f.required ? 'true' : undefined"
              :aria-invalid="message(line, f.key) ? 'true' : 'false'"
              :aria-describedby="described(line, f.key)"
              @change="emit('edit', line.id, f.key, ($event.target as HTMLSelectElement).value)"
              @paste="onPaste($event, line, f.key)"
            >
              <option value="">{{ t('cut.order.choose') }}</option>
              <option v-for="o in fabrics" :key="o" :value="o">{{ shippedName(o, fabrics) }}</option>
            </select>
            <input
              v-else
              :id="fid(line, f.key)"
              :value="line.values[f.key]"
              :inputmode="f.kind === 'number' ? (f.whole ? 'numeric' : 'decimal') : undefined"
              :class="{ numf: f.kind === 'number' }"
              :placeholder="DEFAULTS[f.key] !== undefined ? t('cut.order.default', { v: DEFAULTS[f.key] }) : (f.key === 'marker' ? t('cut.order.markerHint') : undefined)"
              :aria-required="f.required ? 'true' : undefined"
              :aria-invalid="message(line, f.key) ? 'true' : 'false'"
              :aria-describedby="described(line, f.key)"
              @input="emit('edit', line.id, f.key, ($event.target as HTMLInputElement).value)"
              @keydown.enter="onEnter($event, line, f.key)"
              @paste="onPaste($event, line, f.key)"
            >
            <div v-if="message(line, f.key)" :id="`${fid(line, f.key)}-m`" class="msg">{{ message(line, f.key) }}</div>
          </div>
        </div>
        <div v-if="markerMaking || mode === 'estimate'" class="flags">
          <label v-if="markerMaking" class="check"><input type="checkbox" :checked="line.flags.new_marker" @change="emit('flag', line.id, 'new_marker', ($event.target as HTMLInputElement).checked)">{{ t('cut.order.newMarker') }}</label>
          <label v-if="mode === 'estimate'" class="check"><input type="checkbox" :checked="line.flags.allow_grouping" @change="emit('flag', line.id, 'allow_grouping', ($event.target as HTMLInputElement).checked)">{{ t('cut.order.allowGrouping') }}</label>
        </div>
      </div>
    </div>
    <slot name="note" />
    <div class="runs">
      <div>
        <div id="tk-l" class="lab">{{ t('cut.order.ticketing') }}</div>
        <div class="seg" role="group" aria-labelledby="tk-l">
          <button type="button" :aria-pressed="ticketing === 'stack'" @click="emit('ticketing', 'stack')"><IconTicket class="ic" aria-hidden="true" />{{ t('cut.order.perStack') }}</button>
          <button type="button" :aria-pressed="ticketing === 'piece'" @click="emit('ticketing', 'piece')"><IconTags class="ic" aria-hidden="true" />{{ t('cut.order.perPiece') }}</button>
        </div>
      </div>
      <div>
        <div id="hz-l" class="lab">{{ t('cut.order.horizon') }}</div>
        <div class="stepper" role="group" aria-labelledby="hz-l">
          <button type="button" :disabled="horizon <= 1" :aria-label="t('cut.order.lessShift')" data-testid="horizon-minus" @click="emit('horizon', horizon - 1)"><IconMinus class="ic" aria-hidden="true" /></button>
          <output class="num" data-testid="horizon">{{ t('cut.horizon.count', { n: horizon }, horizon) }}</output>
          <button type="button" :disabled="horizon >= 5" :aria-label="t('cut.order.moreShift')" data-testid="horizon-plus" @click="emit('horizon', horizon + 1)"><IconPlus class="ic" aria-hidden="true" /></button>
        </div>
      </div>
      <!-- The tie-break and keeping a style family together shape estimated markers only (review finding, Dec 19). -->
      <div v-if="mode === 'estimate'">
        <div id="opt-l" class="lab">{{ t('cut.order.optimize') }}</div>
        <div class="seg" role="group" aria-labelledby="opt-l">
          <button type="button" :aria-pressed="optimize === 'fewest_spreads'" @click="emit('optimize', 'fewest_spreads')">{{ t('cut.order.fewest') }}</button>
          <button type="button" :aria-pressed="optimize === 'shortest_lay'" @click="emit('optimize', 'shortest_lay')">{{ t('cut.order.shortest') }}</button>
        </div>
        <p class="small muted" data-testid="optimize-help">{{ optimize === 'shortest_lay' ? t('cut.order.shortestHelp') : t('cut.order.fewestHelp') }}</p>
      </div>
      <div class="checks">
        <label v-if="mode === 'estimate'" class="check"><input type="checkbox" :checked="keepStyles" data-testid="keep-styles" @change="emit('keepStyles', ($event.target as HTMLInputElement).checked)">{{ t('cut.order.keepStyles') }}</label>
        <label class="check"><input type="checkbox" :checked="overAllowed" @change="emit('overAllowed', ($event.target as HTMLInputElement).checked)">{{ t('cut.order.overAllowed') }}</label>
      </div>
    </div>
  </section>
</template>

<style scoped>
.mode { margin-bottom: 12px; }
.numf { text-align: right; }
.flags { display: flex; flex-wrap: wrap; gap: 0 18px; margin-top: 6px; }
.checks { display: flex; flex-direction: column; gap: 2px; grid-column: 1 / -1; }
.check { display: inline-flex; align-items: center; gap: 8px; font-size: 15px; min-height: 44px; }
.check input { width: 18px; height: 18px; }
</style>
