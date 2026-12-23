<script setup lang="ts">
import type { Lang, Profile, Result, RunBody, RunChoices, SettingsView } from '@/api'
import type { FieldKey, Line, Mode, OneRun, Problem } from '@/lib/order'
import { IconClipboardText, IconDeviceFloppy, IconEraser, IconSettings, IconX } from '@tabler/icons-vue'
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import GuideSwitch from '@/components/calc/GuideSwitch.vue'
import SampleNote from '@/components/calc/SampleNote.vue'
import ExportLinks from '@/components/cutting/ExportLinks.vue'
import Fabric from '@/components/cutting/Fabric.vue'
import Flow from '@/components/cutting/Flow.vue'
import LayPlan from '@/components/cutting/LayPlan.vue'
import MarkerList from '@/components/cutting/MarkerList.vue'
import MathView from '@/components/cutting/MathView.vue'
import Meters from '@/components/cutting/Meters.vue'
import Minutes from '@/components/cutting/Minutes.vue'
import OrderPanel from '@/components/cutting/OrderPanel.vue'
import PlanAnswer from '@/components/cutting/PlanAnswer.vue'
import SettingsUsed from '@/components/cutting/SettingsUsed.vue'
import Tiles from '@/components/cutting/Tiles.vue'
import { api } from '@/api'
import { useGuide } from '@/composables/useGuide'
import { useUndoNote } from '@/composables/useUndoNote'
import { number } from '@/lib/format'
import { orderName, shippedName, storedName } from '@/lib/names'
import { blankLine, checkLine, copyLine, countedLines, DEFAULT_CHOICES, FIELDS, fieldsFor, fromSaved, isBlank, modeOf, readNumber, toSend } from '@/lib/order'
import { guideSettingsDiffer } from '@/lib/result'
import { sampleLine, sampleWord } from '@/lib/sample'
import { session } from '@/lib/session'
import { fabricLabel as settingFabricLabel, siteLabel } from '@/lib/settingWords'
import { fromShown, toShown, units } from '@/lib/units'

/** What the screen can be filled with: a saved result's inputs ("Run again") or a guide example ("Try it"). */
export interface Fill {
  name: string
  product?: string
  description?: string
  lines: RunBody['lines']
  choices: Partial<RunChoices>
  profile_id?: number
  one_run?: OneRun
  /** Set by the guide's "Try it": the example's fabric type, and whether its own maximum plies could not be set. */
  guide?: { fabric: string, pliesSkipped: boolean }
}

// The plan screen in the approved look (the cutting room mock, Dec 19): the answer leads and updates as the person
// types; nothing is saved until they press Save. A new person meets the published sample order with the guide on.
// A line that is not complete yet is left out of the count, and the answer says "at least" until it is.
const props = defineProps<{ fill: Fill | null }>()
const emit = defineEmits<{ filled: [] }>()

const { t, locale } = useI18n()
const guide = useGuide('cutting-room-calculator')
const undoNote = useUndoNote()
const MATH_ID = 'p-math'

const profiles = ref<Profile[]>([])
const profileId = ref<number | null>(null)
const settings = ref<SettingsView | null>(null)
const name = ref('')
// What the numbers are for (Dec 22): optional, read by no calculation (test_product.py), named on the answer and every export.
const product = ref('')
const description = ref('')
const lines = ref<Line[]>([blankLine()])
const mode = ref<Mode>('known')
const choices = reactive<RunChoices>({ ...DEFAULT_CHOICES })
const sample = ref(false)
const fromGuide = ref<Fill['guide'] | null>(null)
const oneRunSite = reactive<Record<string, string>>({})
const oneRunFabrics = reactive<Record<string, Record<string, string | boolean>>>({})
const oneRunPick = ref('')

const view = ref<Result | null>(null)
const problem = ref('')
const saving = ref(false)
const savedId = ref<number | null>(null)

const configurator = computed(() => !!session.value?.configurator)
const canRun = computed(() => !!session.value?.can_run)
const fabrics = computed(() => settings.value?.fabric_types.map(f => f.name) ?? [])
const markerMaking = computed(() => Number(settings.value?.settings.marker_making_min?.value ?? 0) > 0 || 'marker_making_min' in oneRunSite)
const toStored = (v: number, unit: string) => fromShown(v, unit, units.value) as number
const toShownUnit = (v: number, unit: string) => toShown(v, unit, units.value) as number

// ------------------------------------------------------------------ opening
async function loadSettings() {
  settings.value = profileId.value ? await api.settings(profileId.value) : null
}

function apply(fill: Partial<Fill>, isSample = false) {
  if (fill.profile_id && profiles.value.some(p => p.id === fill.profile_id))
    profileId.value = fill.profile_id
  name.value = orderName(fill.name)
  product.value = fill.product ?? ''
  description.value = fill.description ?? ''
  const saved = fill.lines ?? []
  mode.value = modeOf(saved)
  lines.value = saved.length ? saved.map(l => fromSaved(l, toShownUnit)) : [blankLine()]
  // A run saved before the horizon was counted in shifts names it horizon_days; it is read once and never sent again,
  // so the stepper's own value is the one the run uses (review finding, Dec 19).
  const { horizon_days: oldHorizon, ...c } = { ...(fill.choices ?? {}) } as Partial<RunChoices> & { horizon_days?: number }
  Object.assign(choices, DEFAULT_CHOICES, c, { horizon_shifts: c.horizon_shifts ?? oldHorizon ?? 1 })
  sample.value = isSample || !!c.sample
  // The sample's own words read in the page's language; the request carries them in English (body()).
  if (sample.value) {
    lines.value = lines.value.map(l => ({ ...l, values: sampleLine(l.values, locale.value) }))
    name.value = sampleWord(name.value, 'name', locale.value)
    product.value = sampleWord(product.value, 'product', locale.value)
    description.value = sampleWord(description.value, 'description', locale.value)
  }
  fromGuide.value = fill.guide ?? null
  for (const key of Object.keys(oneRunSite)) delete oneRunSite[key]
  for (const key of Object.keys(oneRunFabrics)) delete oneRunFabrics[key]
  // The Dec 17 review found "Run again" dropped the one-run changes; they come back with the inputs now.
  for (const [key, value] of Object.entries(fill.one_run?.site ?? {}))
    oneRunSite[key] = value === null ? '' : String(toShownUnit(Number(value), settings.value?.settings[key]?.unit ?? ''))
  for (const [fabric, changes] of Object.entries(fill.one_run?.fabric_types ?? {}))
    oneRunFabrics[fabric] = Object.fromEntries(Object.entries(changes).map(([k, v]) => [k, typeof v === 'boolean' ? v : String(v ?? '')]))
}

async function loadSample(remember = true) {
  const saved = snapshot()
  const hadOwn = !sample.value && lines.value.some(l => !isBlank(l))
  apply(await api.sample(), true)
  if (remember && hadOwn)
    undoNote.show({ text: t('cut.sample.loaded'), undoLabel: t('cut.sample.undo'), undo: () => restore(saved), dropOnEdit: true })
}

onMounted(async () => {
  profiles.value = await api.profiles()
  profileId.value = profiles.value[0]?.id ?? null
  await loadSettings()
  if (props.fill) {
    apply(props.fill)
    emit('filled')
    return
  }
  const last = canRun.value ? await api.lastInputs() : {}
  if (last.lines?.length)
    apply(last as Fill)
  else
    await loadSample(false)
})

watch(profileId, loadSettings)
watch(() => props.fill, (fill) => {
  if (fill) {
    apply(fill)
    emit('filled')
  }
})
// Lengths are typed in the chosen system: switching converts what is in the fields, so nothing changes size.
watch(units, (now, before) => {
  for (const line of lines.value) {
    for (const f of FIELDS[mode.value]) {
      const v = readNumber(line.values[f.key])
      if (f.unit && v !== null && !Number.isNaN(v))
        line.values[f.key] = String(Number((toShown(fromShown(v, f.unit, before) as number, f.unit, now) as number).toFixed(6)))
    }
  }
})

// ------------------------------------------------------------------ checking the order
const checked = computed<Record<number, Partial<Record<FieldKey, Problem>>>>(() => Object.fromEntries(
  lines.value.map(l => [l.id, checkLine(l, mode.value, lines.value, fabrics.value, configurator.value)]),
))
const complete = (l: Line) => Object.keys(checked.value[l.id] ?? {}).length === 0
const counted = computed(() => countedLines(lines.value, complete))
// A line whose shared marker's length sits on a line not complete yet waits too, and its length field says so.
const problems = computed<Record<number, Partial<Record<FieldKey, Problem>>>>(() => Object.fromEntries(
  lines.value.map(l => [l.id, !isBlank(l) && complete(l) && !counted.value.includes(l)
    ? { ...checked.value[l.id], marker_length_yd: 'needed' as Problem }
    : checked.value[l.id]]),
))
const partialLines = computed(() => lines.value.map((l, i) => (!isBlank(l) && !counted.value.includes(l) ? i + 1 : 0)).filter(Boolean))
const allBlank = computed(() => lines.value.every(isBlank))

function oneRun(): OneRun | undefined {
  if (!configurator.value)
    return undefined
  const site = Object.fromEntries(Object.entries(oneRunSite).filter(([, v]) => v.trim() !== '').map(([k, v]) => [
    k,
    toStored(readNumber(v) as number, settings.value?.settings[k]?.unit ?? ''),
  ]))
  const fab = Object.fromEntries(Object.entries(oneRunFabrics).map(([f, changes]) => [f, Object.fromEntries(Object.entries(changes)
    .filter(([, v]) => v !== '').map(([k, v]) => [k, typeof v === 'boolean' ? v : toStored(readNumber(v) as number, fabricUnit(f, k))]))]))
  return Object.keys(site).length || Object.keys(fab).length ? { site, fabric_types: fab } : undefined
}
function fabricUnit(fabric: string, key: string) {
  const entry = settings.value?.fabric_types.find(f => f.name === fabric)?.[key]
  return typeof entry === 'object' ? entry.unit : ''
}
function body(only: Line[]): RunBody {
  // While the order is still the sample, its words go in English in every language, so a saved sample reads the same
  // on an English page and in the hand-off file (the second review, Dec 23).
  const en = (text: string, key: 'name' | 'product' | 'description') => (sample.value ? sampleWord(text, key, 'en') : text)
  return {
    profile_id: profileId.value!,
    name: en(name.value, 'name'),
    product: en(product.value, 'product'),
    description: en(description.value, 'description'),
    // Each line carries the page's own line number, so the backend's rows and messages name the line the person sees.
    lines: only.map(l => ({ ...(sample.value ? sampleLine(toSend(l, mode.value, toStored, configurator.value), 'en') : toSend(l, mode.value, toStored, configurator.value)), line_no: lines.value.indexOf(l) + 1 })),
    choices: { ...choices, sample: sample.value },
    one_run: oneRun(),
  }
}

// ------------------------------------------------------------------ the live answer
let timer: ReturnType<typeof setTimeout> | undefined
let asked = 0
// A saved result stays saved while only the language or the units change; any change to what is planned starts a
// new, unsaved answer, and Save works again.
watch([lines, mode, choices, oneRunSite, oneRunFabrics, profileId, product, description], () => {
  savedId.value = null
}, { deep: true })
watch([lines, mode, choices, oneRunSite, oneRunFabrics, locale, units, profileId, product, description], () => {
  clearTimeout(timer)
  if (!canRun.value || !profileId.value || !counted.value.length) {
    asked++
    view.value = null
    problem.value = ''
    return
  }
  timer = setTimeout(refresh, 250)
}, { deep: true })
onBeforeUnmount(() => clearTimeout(timer))

const apiUnits = () => (units.value === 'metric' ? 'metric' : 'us')
async function refresh() {
  const mine = ++asked
  try {
    const answer = await api.preview(body(counted.value), locale.value as Lang, apiUnits())
    if (mine !== asked)
      return
    view.value = answer
    problem.value = ''
  }
  catch (error) {
    if (mine !== asked)
      return
    view.value = null
    problem.value = error instanceof Error ? error.message : String(error)
  }
}

async function save() {
  if (partialLines.value.length || !counted.value.length || saving.value || savedId.value !== null)
    return
  saving.value = true
  try {
    const result = await api.run(body(counted.value), locale.value as Lang, apiUnits())
    asked++
    view.value = result
    savedId.value = result.id
    toast.success(t('cut.saved', { id: result.id }))
  }
  catch (error) {
    problem.value = error instanceof Error ? error.message : String(error)
  }
  finally {
    saving.value = false
  }
}

// ------------------------------------------------------------------ editing (rules 14, 15, 17)
function edited() {
  sample.value = false
  fromGuide.value = null
  undoNote.edited()
}
function onEdit(id: number, key: FieldKey, value: string) {
  const line = lines.value.find(l => l.id === id)!
  line.values[key] = value
  line.touched[key] = true
  delete line.pasted[key]
  edited()
}
async function addLine() {
  lines.value.push(blankLine({ fabric_type: lines.value.at(-1)?.values.fabric_type ?? '' }))
  edited()
}
function copy(id: number) {
  const at = lines.value.findIndex(l => l.id === id)
  lines.value.splice(at + 1, 0, copyLine(lines.value[at]))
  edited()
}
function remove(id: number) {
  const saved = snapshot()
  const at = lines.value.findIndex(l => l.id === id)
  lines.value.splice(at, 1)
  edited()
  undoNote.show({
    text: t('cut.order.removed', { n: at + 1 }),
    undoLabel: t('cut.order.undoRemove', { n: at + 1 }),
    undo: () => restore(saved),
    after: () => nextTick(() => document.getElementById('order-h')?.focus()),
  })
}
function onPaste(startId: number, key: FieldKey, rows: { values: Record<string, string | number>, problems: Record<string, { code: string, raw: string }> }[]) {
  const saved = snapshot()
  let at = lines.value.findIndex(l => l.id === startId)
  let flagged = 0
  for (const row of rows) {
    if (at >= lines.value.length)
      lines.value.push(blankLine())
    const line = lines.value[at]
    for (const [k, v] of Object.entries(row.values)) {
      line.values[k as FieldKey] = String(v)
      line.touched[k as FieldKey] = true
    }
    for (const [k, p] of Object.entries(row.problems)) {
      line.pasted[k as FieldKey] = t(`calc.paste.${p.code}`, { raw: p.raw })
      flagged++
    }
    at++
  }
  void key
  edited()
  undoNote.show({
    text: [t('cut.order.pasted', { n: rows.length }, rows.length), flagged ? t('cut.order.pastedFlagged', { n: flagged }, flagged) : ''].filter(Boolean).join(' '),
    undoLabel: t('cut.order.undoPaste'),
    undo: () => restore(saved),
    keepFocus: true,
    dropOnEdit: true,
  })
}
function onFlag(id: number, flag: 'new_marker' | 'allow_grouping', value: boolean) {
  lines.value.find(l => l.id === id)!.flags[flag] = value
  edited()
}
function setMode(next: Mode) {
  if (next !== mode.value) {
    mode.value = next
    edited()
  }
}
function setChoice<K extends keyof RunChoices>(key: K, value: RunChoices[K]) {
  choices[key] = value
  if (key !== 'horizon_shifts')
    sample.value = false
}

const snapshot = () => ({
  lines: lines.value.map(copyLineKeepId),
  mode: mode.value,
  sample: sample.value,
  name: name.value,
  product: product.value,
  description: description.value,
  choices: { ...choices },
})
function copyLineKeepId(l: Line): Line {
  return { id: l.id, values: { ...l.values }, touched: { ...l.touched }, pasted: { ...l.pasted }, flags: { ...l.flags } }
}
function restore(saved: ReturnType<typeof snapshot>) {
  lines.value = saved.lines
  mode.value = saved.mode
  sample.value = saved.sample
  name.value = saved.name
  product.value = saved.product
  description.value = saved.description
  Object.assign(choices, saved.choices)
}

// Starting one's own order from the sample clears at once (the sample can be loaded back); clearing one's own order
// asks first, in the bar itself, and "Keep editing" takes the focus.
function startOwn() {
  const saved = snapshot()
  const wasSample = sample.value
  lines.value = [blankLine()]
  name.value = ''
  product.value = ''
  description.value = ''
  sample.value = false
  Object.assign(choices, { ...DEFAULT_CHOICES, horizon_shifts: choices.horizon_shifts })
  if (!wasSample)
    undoNote.show({ text: t('cut.order.cleared'), undoLabel: t('cut.order.undoClear'), undo: () => restore(saved), dropOnEdit: true })
  nextTick(() => document.getElementById(`f-${lines.value[0].id}-item`)?.focus())
}
const asking = ref(false)
const clearButton = ref<HTMLButtonElement | null>(null)
const keepButton = ref<HTMLButtonElement | null>(null)
async function askClear() {
  asking.value = true
  await nextTick()
  keepButton.value?.focus()
}
async function keepEditing() {
  asking.value = false
  await nextTick()
  clearButton.value?.focus()
}
function confirmClear() {
  asking.value = false
  startOwn()
}
function questionLeft(event: FocusEvent) {
  if (!(event.currentTarget as HTMLElement).contains(event.relatedTarget as Node | null))
    asking.value = false
}

// ------------------------------------------------------------------ the guide (rule 13)
const next = computed<{ id: number, key: FieldKey } | null>(() => {
  for (const line of lines.value) {
    const bad = problems.value[line.id] ?? {}
    const first = fieldsFor(mode.value, configurator.value).find(f => bad[f.key])
    if (first)
      return { id: line.id, key: first.key }
  }
  return null
})
const hint = computed(() => {
  if (sample.value)
    return t('cut.guide.sample')
  if (next.value)
    return t(`cut.guide.field.${next.value.key}`)
  return problem.value ? t('cut.guide.fix') : t('cut.guide.done')
})

const summary = computed(() => (view.value && !partialLines.value.length
  ? t('cut.order.summary', { n: number(view.value.output.order.quantity, 0), lines: counted.value.length }, counted.value.length)
  : ''))
const emptyText = computed(() => (allBlank.value ? t('cut.answer.empty') : t('cut.answer.incomplete')))
const emptyDetail = computed(() => {
  if (allBlank.value || !partialLines.value.length || view.value)
    return ''
  const n = partialLines.value[0]
  const line = lines.value[n - 1]
  const key = fieldsFor(mode.value, configurator.value).find(f => (problems.value[line.id] ?? {})[f.key])!.key
  return t('cut.answer.goTo', { n, field: t(`cut.field.${key}`) })
})
const sampleSource = computed(() => t('cut.sample.source'))

// A guide example opened with "Try it" on settings that are not the guide's: said plainly, so a different number is
// never read as the guide's (the Dec 22 review, C16). The settings that differ are the run's own list against the
// shipped defaults: every site setting but rates and costs, and the example's fabric type, less what the example
// sets for its own run (lib/result.ts guideSettingsDiffer).
const guideNote = computed(() => {
  const g = fromGuide.value
  if (!g)
    return ''
  if (settings.value && !fabrics.value.includes(g.fabric))
    return t('cut.guideIn.noFabric', { fabric: shippedName(g.fabric, fabrics.value) })
  if (g.pliesSkipped)
    return t('cut.guideIn.ownPlies')
  const overridden = [...Object.keys(oneRunSite), ...Object.entries(oneRunFabrics).flatMap(([f, c]) => Object.keys(c).map(k => `${f}.${k}`))]
  return guideSettingsDiffer(view.value?.differs_from_default ?? [], g.fabric, overridden) ? t('cut.guideIn.differs') : ''
})

// ------------------------------------------------------------------ one-run settings (PowerUser and Admin)
const settingOptions = computed(() => {
  const s = settings.value
  if (!s)
    return []
  const site = Object.entries(s.settings).filter(([k]) => !(k in oneRunSite)).map(([k, e]) => ({ value: `site:${k}`, label: siteLabel(k, e) }))
  const fab = s.fabric_types.flatMap(f => Object.entries(f).filter(([k]) => k !== 'name' && !(oneRunFabrics[f.name] && k in oneRunFabrics[f.name]))
    .map(([k, e]) => ({ value: `fabric:${f.name}:${k}`, label: `${shippedName(f.name, fabrics.value)}: ${settingFabricLabel(k, e as { label: string })}` })))
  return [...site, ...fab]
})
function addOverride() {
  const pick = oneRunPick.value || settingOptions.value[0]?.value
  if (!pick)
    return
  const [scope, a, b] = pick.split(':')
  if (scope === 'site') {
    const e = settings.value!.settings[a]
    oneRunSite[a] = e.value === null ? '' : String(toShownUnit(Number(e.value), e.unit))
  }
  else {
    const entry = settings.value!.fabric_types.find(f => f.name === a)![b] as { value: number | boolean | null, unit: string }
    oneRunFabrics[a] ??= {}
    oneRunFabrics[a][b] = typeof entry.value === 'boolean' ? entry.value : String(entry.value === null ? '' : toShownUnit(entry.value, entry.unit))
  }
  oneRunPick.value = ''
  edited()
}
function removeSite(key: string) {
  delete oneRunSite[key]
  edited()
}
function removeFabric(fabric: string, key: string) {
  delete oneRunFabrics[fabric][key]
  if (!Object.keys(oneRunFabrics[fabric]).length)
    delete oneRunFabrics[fabric]
  edited()
}
const oneRunLabel = (key: string) => {
  const entry = settings.value?.settings[key]
  return entry ? siteLabel(key, entry) : key
}
const fabricLabel = (fabric: string, key: string) => {
  const entry = settings.value?.fabric_types.find(f => f.name === fabric)?.[key]
  return `${shippedName(fabric, fabrics.value)}: ${typeof entry === 'object' ? settingFabricLabel(key, entry) : key}`
}
</script>

<template>
  <div class="crc" :data-guide="guide.isOn.value ? 'on' : 'off'">
    <div v-if="canRun" class="wrap gbar" :class="{ asking }">
      <GuideSwitch :on="guide.isOn.value" @toggle="guide.toggle" />
      <button v-if="sample" type="button" class="obtn" data-testid="start-own" @click="startOwn">
        <IconEraser class="ic" aria-hidden="true" />{{ t('cut.order.startOwn') }}
      </button>
      <template v-else>
        <button type="button" class="obtn" data-testid="load-sample" @click="loadSample()">
          <IconClipboardText class="ic" aria-hidden="true" />{{ t('cut.order.loadSample') }}
        </button>
        <button v-if="!allBlank && !asking" ref="clearButton" type="button" class="obtn" data-testid="clear-order" @click="askClear">
          <IconEraser class="ic" aria-hidden="true" />{{ t('cut.order.clear') }}
        </button>
        <span
          v-if="asking"
          class="conf"
          role="alertdialog"
          aria-labelledby="clear-q"
          data-testid="clear-question"
          @focusout="questionLeft"
          @keydown.escape="keepEditing"
        >
          <span id="clear-q">{{ t('cut.order.clearQuestion', { n: lines.length }, lines.length) }}</span>
          <button type="button" class="obtn danger" data-testid="clear-yes" @click="confirmClear">{{ t('cut.order.clear') }}</button>
          <button ref="keepButton" type="button" class="obtn" data-testid="clear-keep" @click="keepEditing">{{ t('cut.order.keepEditing') }}</button>
        </span>
      </template>
      <label class="pick">
        <span>{{ t('cut.order.profile') }}</span>
        <select v-model="profileId" data-testid="profile">
          <option v-for="p in profiles" :key="p.id" :value="p.id">{{ shippedName(p.name, profiles.map(q => q.name)) }}</option>
        </select>
      </label>
    </div>

    <p v-if="!canRun" class="wrap reader" data-testid="reader-note">{{ t('cut.readerNote') }}</p>

    <template v-else>
      <div class="wrap top">
        <div style="grid-area:ans">
          <PlanAnswer :view="view" :partial-lines="partialLines" :empty="emptyText" :empty-detail="emptyDetail" :math-id="MATH_ID">
            <template #note><SampleNote :sample="sample" :source="sampleSource" /></template>
            <template #actions>
              <button v-if="view" type="button" class="obtn" :disabled="saving || partialLines.length > 0 || savedId !== null" data-testid="save" @click="save">
                <IconDeviceFloppy class="ic" aria-hidden="true" />{{ savedId !== null ? t('cut.savedButton') : t('cut.save') }}
              </button>
              <ExportLinks v-if="savedId !== null" :id="savedId" />
            </template>
          </PlanAnswer>
          <p v-if="guideNote" class="problem" data-testid="guide-differs">{{ guideNote }}</p>
          <p v-if="problem" role="alert" class="problem" data-testid="problem">{{ problem }}</p>
        </div>
        <OrderPanel
          :lines="lines"
          :mode="mode"
          :fabrics="fabrics"
          :problems="problems"
          :configurator="configurator"
          :marker-making="markerMaking"
          :next="next"
          :guide="guide.isOn.value"
          :hint="hint"
          :summary="summary"
          :ticketing="choices.ticketing"
          :horizon="choices.horizon_shifts"
          :keep-styles="choices.keep_styles_together"
          :optimize="choices.optimize"
          :over-allowed="choices.overproduction_allowed"
          @edit="onEdit"
          @flag="onFlag"
          @add="addLine"
          @copy="copy"
          @remove="remove"
          @paste="onPaste"
          @mode="setMode"
          @ticketing="v => setChoice('ticketing', v)"
          @horizon="v => setChoice('horizon_shifts', v)"
          @keep-styles="v => setChoice('keep_styles_together', v)"
          @optimize="v => setChoice('optimize', v)"
          @over-allowed="v => setChoice('overproduction_allowed', v)"
        >
          <template #note>
            <fieldset v-if="configurator" class="one" data-testid="one-run">
              <legend class="hic"><IconSettings class="ic" aria-hidden="true" />{{ t('cut.oneRun.title') }}</legend>
              <p class="legend">{{ t('cut.oneRun.lead') }}</p>
              <div v-for="(value, key) in oneRunSite" :key="`s-${key}`" class="orow">
                <div class="f">
                  <label :for="`one-${key}`">{{ oneRunLabel(String(key)) }}</label>
                  <input :id="`one-${key}`" v-model="oneRunSite[key]" inputmode="decimal" @input="edited">
                </div>
                <button type="button" class="ibtn" :aria-label="t('cut.oneRun.remove', { name: oneRunLabel(String(key)) })" @click="removeSite(String(key))"><IconX class="ic" aria-hidden="true" /></button>
              </div>
              <template v-for="(changes, fabric) in oneRunFabrics" :key="`f-${fabric}`">
                <div v-for="(value, key) in changes" :key="`${fabric}-${key}`" class="orow">
                  <div class="f">
                    <label :for="`one-${fabric}-${key}`">{{ fabricLabel(String(fabric), String(key)) }}</label>
                    <input v-if="typeof value === 'boolean'" :id="`one-${fabric}-${key}`" v-model="changes[key]" type="checkbox" class="box" @change="edited">
                    <input v-else :id="`one-${fabric}-${key}`" v-model="changes[key]" inputmode="decimal" @input="edited">
                  </div>
                  <button type="button" class="ibtn" :aria-label="t('cut.oneRun.remove', { name: fabricLabel(String(fabric), String(key)) })" @click="removeFabric(String(fabric), String(key))"><IconX class="ic" aria-hidden="true" /></button>
                </div>
              </template>
              <div class="orow">
                <div class="f">
                  <label for="one-pick">{{ t('cut.oneRun.pick') }}</label>
                  <select id="one-pick" v-model="oneRunPick">
                    <option v-for="o in settingOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
                  </select>
                </div>
                <button type="button" class="obtn" @click="addOverride">{{ t('cut.oneRun.add') }}</button>
              </div>
            </fieldset>
            <div class="f save-name">
              <label for="run-name">{{ t('cut.order.name') }}</label>
              <input id="run-name" v-model="name" maxlength="120">
            </div>
            <div class="f">
              <label for="run-product">{{ t('cut.order.product') }}</label>
              <input id="run-product" v-model="product" maxlength="120" :placeholder="t('cut.order.productHint')">
            </div>
            <div class="f">
              <label for="run-description">{{ t('cut.order.description') }}</label>
              <input id="run-description" v-model="description" maxlength="240">
            </div>
          </template>
        </OrderPanel>
        <Meters v-if="view" :view="view" :partial="partialLines.length > 0" />
      </div>

      <template v-if="view && !partialLines.length">
        <div class="wrap tiles-wrap"><Tiles :view="view" /></div>
        <div class="wrap">
          <Flow :view="view" :lines="counted.length" :guide="guide.isOn.value" :note="sample ? `${t('calc.sample.label')} ${sampleSource}` : t('calc.sample.own')" :math-id="MATH_ID" />
          <!-- The order a cutting room plans in (the owner, Dec 22): the answer and tiles say whether it fits the
               shift; then the fabric to issue, the markers to request, the people, and the math and settings. -->
          <div class="sec">
            <Fabric :view="view" />
            <MarkerList :view="view" />
            <LayPlan :view="view" style="margin-top:16px" />
          </div>
          <Minutes :view="view" />
          <MathView :id="MATH_ID" :steps="view.math" />
          <SettingsUsed :view="view" :guide="guide.isOn.value" />
        </div>
      </template>
      <div v-else-if="view" class="wrap tiles-wrap">
        <p class="restnote" data-testid="rest-note">{{ t('cut.answer.restNote') }}</p>
      </div>
    </template>
  </div>
</template>

<style scoped>
.pick { display: inline-flex; align-items: center; gap: 8px; font-size: 14px; color: var(--muted-foreground); margin-left: auto; }
.pick select { height: 40px; border: 1px solid var(--input); border-radius: 9px; background: var(--card); padding: 0 8px; font-size: 15px; color: var(--foreground); }
.reader { padding-top: 20px; color: var(--muted-foreground); }
.problem { margin: 12px 0 0; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--warning-line); background: var(--warning-soft); color: var(--foreground); font-size: 15px; }
.one { display: flex; flex-direction: column; gap: 6px; border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px 14px; margin-top: 14px; }
.one legend { padding: 0 6px; font-size: 15px; font-weight: 700; }
.orow { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: end; margin-bottom: 8px; }
.box { width: 20px !important; height: 20px !important; }
.save-name { margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--border); }
</style>
