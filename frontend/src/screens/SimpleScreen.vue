<script lang="ts">
import type { BaseLine, CutDetails, CutMarker, SampleAbout, SimpleRow } from '@/lib/simple'
import { reactive } from 'vue'

// The order lives here, outside the component, so it stays while the person looks at another tab and comes back,
// and in this browser's storage, per person, so a returning visit shows the last order (docs/SETTLED.md 21; SPEC
// Where data goes). A first visit starts from the sample.
let nextRow = 1
export const newRow = (values: Partial<SimpleRow> = {}): SimpleRow => ({ id: nextRow++, color: '', total: '', split: false, sizes: {}, ...values })
const state = reactive({
  ready: false,
  /** Whose order this is (solo, or the signed-in person): another person signing in on this page gets their own. */
  owner: '',
  profileId: null as number | null,
  base: null as BaseLine | null,
  about: null as SampleAbout | null,
  sampleRow: null as { color: string, total: string } | null,
  sampleHorizon: 1,
  marker: { length: '', perMarker: '' } as CutMarker,
  /** The fabric's name as typed (a label on the order; the owner, Dec 23: "Fabric type, yes but never as a list"). */
  fabric: '',
  /** The cut details as typed (the owner's pick, Jan 1 2027: "Show and edit"): the sample's until changed. */
  details: { perimeter: '', panels: '', drill: '' } as CutDetails,
  rows: [] as SimpleRow[],
  horizon: 1,
  sample: false,
})
</script>

<script setup lang="ts">
import type { Lang, Result, RunBody } from '@/api'
import type { Fill } from '@/screens/PlanScreen.vue'
import type { DetailKey, RowProblem, SizeKey } from '@/lib/simple'
import { IconAlertTriangle, IconChevronDown, IconCircleCheck, IconClockExclamation, IconEraser, IconInfoCircle, IconMathFunction, IconPlus, IconScissors, IconShirt, IconStack2, IconX } from '@tabler/icons-vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerCard from '@/components/calc/AnswerCard.vue'
import CutDetailsLine from '@/components/cutting/CutDetailsLine.vue'
import FormulaLine from '@/components/calc/FormulaLine.vue'
import MathStep from '@/components/calc/MathStep.vue'
import SampleNote from '@/components/calc/SampleNote.vue'
import { api } from '@/api'
import { useUndoNote } from '@/composables/useUndoNote'
import { exactNumber, number } from '@/lib/format'
import { cuttingSetting, longSpreads, setting, tableLength } from '@/lib/result'
import { sampleWord } from '@/lib/sample'
import { session } from '@/lib/session'
import { settingShown } from '@/lib/settingWords'
import { answerFigures, convertLength, detailProblems, fabricProblem, keptOrder, markerProblems, parseCount, readOrder, rowCount, sampleBase, sampleDetails, sampleMarker, simpleBody, simpleFill, SIZE_KEYS, sizesTyped } from '@/lib/simple'
import { shownUnit, toShown, units } from '@/lib/units'

// The simple first screen (the owner, Dec 23: "Looks perfect!!!" on the mock, and "Yes, for every role"): one floor
// question, what is being cut (the marker's length and garments per marker, the owner's "Yes, do that", Dec 23: the
// app lists no styles; and the fabric's name, typed: "Fabric type, yes but never as a list"), the pieces for each color and when the order is due; the sample's marker line and the site's
// settings give the rest. The request is the plan screen's own for the same order (lib/simple.ts), sent to the same live answer, and
// every number below is read from its response and shown with the page's rounding. The full planner is one tap away.
const emit = defineEmits<{ planner: [Fill] }>()
const { t, locale } = useI18n()
const undoNote = useUndoNote()
const canRun = computed(() => !!session.value?.can_run)
const configurator = computed(() => !!session.value?.configurator)

const view = ref<Result | null>(null)
// The request behind the answer shown: "What it uses" lists the line as that run took it.
const lastBody = ref<RunBody | null>(null)
const problem = ref('')
const answerBox = ref<HTMLElement | null>(null)
// "See how it's figured" starts closed.
const howOpen = ref(false)
const barShown = ref(false)
// The server could not be reached when the screen opened: the app's own load message, not a dead screen.
const loadFailed = ref(false)

// ------------------------------------------------------------------ opening
function loadSample() {
  state.marker = sampleMarker(state.base!, units.value)
  state.fabric = state.base!.fabric_type
  state.details = sampleDetails(state.base!, units.value)
  state.rows = [newRow({ ...state.sampleRow! })]
  state.horizon = state.sampleHorizon
  state.sample = true
}

const owner = () => `${session.value?.mode ?? ''}:${session.value?.username ?? ''}`
const storeKey = () => `simple-order:${owner()}`

/** The last order this person kept in this browser, if any: the sample as it loads (with its due date), or their own. */
function restore() {
  let kept = null
  try {
    kept = keptOrder(JSON.parse(localStorage.getItem(storeKey()) ?? 'null'))
  }
  catch {
    // Storage can be blocked or hold something unreadable; the visit opens on the sample.
  }
  if (!kept || kept.sample) {
    loadSample()
    if (kept)
      state.horizon = kept.horizon
    return
  }
  state.marker = { length: convertLength(kept.marker.length, kept.system, units.value), perMarker: kept.marker.perMarker }
  // An order kept before the screen asked the fabric sent the sample's: it reads as the sample's word in this language.
  state.fabric = kept.fabric ?? sampleWord(state.base!.fabric_type, 'fabric_type', locale.value)
  // An order kept before the card showed the cut details sent the sample's.
  const details = kept.details ?? sampleDetails(state.base!, kept.system)
  state.details = { ...details, perimeter: convertLength(details.perimeter, kept.system, units.value, 'in') }
  state.rows = kept.rows.map(r => newRow(r))
  state.horizon = kept.horizon
  state.sample = false
}

onMounted(async () => {
  if (canRun.value && (!state.ready || state.owner !== owner())) {
    state.ready = false
    loadFailed.value = false
    try {
      const [profiles, sample] = await Promise.all([api.profiles(), api.sample()])
      const line = sample.lines[0]!
      state.profileId = profiles[0]?.id ?? null
      Object.assign(state, sampleBase(sample))
      state.sampleRow = { color: String(line.color ?? ''), total: String(line.quantity ?? '') }
      state.sampleHorizon = sample.choices.horizon_shifts ?? 1
      restore()
      state.owner = owner()
      state.ready = true
    }
    catch {
      loadFailed.value = true
    }
  }
  await nextTick()
  observeAnswer()
})

// Every change is kept for this person's next visit, with the units its length was typed in.
watch(() => [state.marker, state.fabric, state.details, state.rows, state.horizon, state.sample], () => {
  if (!state.ready)
    return
  try {
    localStorage.setItem(storeKey(), JSON.stringify({
      system: units.value,
      marker: state.marker,
      fabric: state.fabric,
      details: state.details,
      rows: state.rows.map(r => ({ color: r.color, total: r.total, split: r.split, sizes: r.sizes })),
      horizon: state.horizon,
      sample: state.sample,
    }))
  }
  catch {
    // Storage can be blocked; the screen still works for this visit.
  }
}, { deep: true })

// ------------------------------------------------------------------ the order
const reading = computed(() => readOrder(state.rows))
const order = computed(() => state.base && state.about
  ? { base: state.base, about: state.about, marker: state.marker, fabric: state.fabric, details: state.details, rows: state.rows, horizon: state.horizon, sample: state.sample }
  : null)
const markerBad = computed(() => markerProblems(state.marker, units.value))
const fabricBad = computed(() => (state.sample ? undefined : fabricProblem(state.fabric)))
const detailsBad = computed(() => detailProblems(state.details, units.value))

/** The sample's own color word, shown in the page's language while the order is still the sample. */
const shownColor = (row: SimpleRow) => (state.sample ? sampleWord(row.color, 'color', locale.value) : row.color)
/** The sample's fabric word ("Body", "Cuerpo"), likewise. */
const shownFabric = computed(() => (state.sample ? sampleWord(state.fabric, 'fabric_type', locale.value) : state.fabric))

/** The first change that makes the order the person's own: the sample's color stays as it reads on the page, the way
 * the planner keeps it once the sample is edited. */
function ownOrder() {
  if (!state.sample)
    return
  for (const row of state.rows)
    row.color = sampleWord(row.color, 'color', locale.value)
  state.fabric = sampleWord(state.fabric, 'fabric_type', locale.value)
  state.sample = false
}

function setColor(row: SimpleRow, value: string) {
  ownOrder()
  row.color = value
  undoNote.edited()
}
function setTotal(row: SimpleRow, value: string) {
  if (state.sample && value.replace(/[,\s]/g, '') !== row.total)
    ownOrder()
  row.total = value
  undoNote.edited()
}
function setSize(row: SimpleRow, key: SizeKey, value: string) {
  ownOrder()
  row.sizes[key] = value
  undoNote.edited()
}
async function toggleSplit(row: SimpleRow) {
  if (row.split && sizesTyped(row)) {
    const q = rowCount(row)
    if ('n' in q)
      row.total = String(q.n)
  }
  if (row.split)
    row.sizes = {}
  row.split = !row.split
  await nextTick()
  document.getElementById(row.split ? `ss-${row.id}-s` : `sq-${row.id}`)?.focus()
}
async function addRow() {
  ownOrder()
  state.rows.push(newRow())
  await nextTick()
  document.getElementById(`sc-${state.rows.at(-1)!.id}`)?.focus()
}
function removeRow(row: SimpleRow) {
  const saved = { rows: state.rows.map(r => ({ ...r, sizes: { ...r.sizes } })), sample: state.sample }
  const at = state.rows.indexOf(row)
  ownOrder()
  state.rows.splice(at, 1)
  undoNote.show({
    text: t('cut.order.removed', { n: at + 1 }),
    undoLabel: t('cut.order.undoRemove', { n: at + 1 }),
    undo: () => {
      state.rows = saved.rows
      state.sample = saved.sample
    },
    after: () => nextTick(() => document.getElementById('s-add')?.focus()),
  })
}
/** What is being cut: a change to the marker makes the order the person's own, as any other edit does. */
function setMarker(key: 'length' | 'perMarker', value: string) {
  if (state.sample && value.trim() !== state.marker[key].trim())
    ownOrder()
  state.marker[key] = value
  undoNote.edited()
}
/** The fabric's name: a change makes the order the person's own, as any other edit does. */
function setFabric(value: string) {
  if (state.sample && value.trim() !== shownFabric.value.trim())
    ownOrder()
  state.fabric = value
  undoNote.edited()
}
/** A cut detail: a change makes the order the person's own, as any other edit does. */
function setDetail(key: DetailKey, value: string) {
  if (state.sample && value.trim() !== state.details[key].trim())
    ownOrder()
  state.details[key] = value
  undoNote.edited()
}
// The cut details open from their line on the answer card; they start closed, and stay open while one has a problem,
// so a value the checks turn down is never hidden with the answer.
const detailsOpen = ref(false)
const detailsShown = computed(() => detailsOpen.value || Object.keys(detailsBad.value).length > 0)
// A problem keeps the fields open until Done, even once it is fixed (a value kept with a problem, or one typed before
// coming back to the tab): otherwise the fields would fold under the caret as the first good key lands.
// Only once the order has loaded: before that the fields are blank, which is no problem of the person's.
watch(detailsBad, (bad) => {
  if (state.ready && Object.keys(bad).length)
    detailsOpen.value = true
}, { immediate: true })
async function toggleDetails() {
  const opening = !detailsShown.value
  detailsOpen.value = opening
  await nextTick()
  if (opening)
    document.getElementById('s-per')?.focus()
  else if (!fig.value)
    // With no answer the line leaves with the fields: the focus goes to the answer card, not to the page's top.
    answerBox.value?.querySelector<HTMLElement>('[data-testid="answer-card"]')?.focus({ preventScroll: true })
}
// Lengths are typed in the chosen system: the switch converts the marker's length and the cut perimeter, as the
// planner converts its fields.
watch(units, (now, before) => {
  state.marker.length = convertLength(state.marker.length, before, now)
  state.details.perimeter = convertLength(state.details.perimeter, before, now, 'in')
})
function setHorizon(n: number) {
  state.horizon = n
}
async function startOwn() {
  ownOrder()
  state.rows = [newRow()]
  await nextTick()
  document.getElementById(`sc-${state.rows[0]!.id}`)?.focus()
}
async function sampleBack() {
  loadSample()
  await nextTick()
  document.getElementById(`sq-${state.rows[0]!.id}`)?.focus()
}
// ------------------------------------------------------------------ the live answer, the planner's own request
let timer: ReturnType<typeof setTimeout> | undefined
let asked = 0
const apiUnits = () => (units.value === 'metric' ? 'metric' : 'us')
watch([order, locale, units, () => state.profileId], () => {
  clearTimeout(timer)
  const body = order.value && state.profileId !== null ? simpleBody(order.value, state.profileId, locale.value, units.value) : null
  if (!canRun.value || !body) {
    asked++
    view.value = null
    lastBody.value = null
    problem.value = ''
    return
  }
  timer = setTimeout(() => refresh(body), 250)
}, { deep: true, immediate: true })
onBeforeUnmount(() => clearTimeout(timer))

async function refresh(body: NonNullable<ReturnType<typeof simpleBody>>) {
  const mine = ++asked
  try {
    const answer = await api.preview(body, locale.value as Lang, apiUnits())
    if (mine !== asked)
      return
    view.value = answer
    lastBody.value = body
    problem.value = ''
  }
  catch (error) {
    if (mine !== asked)
      return
    view.value = null
    lastBody.value = null
    problem.value = error instanceof Error ? error.message : String(error)
  }
}

// ------------------------------------------------------------------ what the answer shows
const fig = computed(() => (view.value ? answerFigures(view.value) : null))
const partial = computed(() => reading.value.skipped.length > 0)
const long = computed(() => (view.value ? longSpreads(view.value) : []))
const due = computed(() => t(`simple.dueBy.d${state.horizon}`))
const lu = computed(() => shownUnit('yd', units.value))
const perUnit = computed(() => shownUnit('in', units.value))
const yd = (v: number) => toShown(v, 'yd', units.value) as number

/** "an 8-hour shift", "a 10-hour shift": the article follows how the number is said. */
function article(shown: string) {
  return /^(8|11|18)(\D|$)/.test(shown) || /^8/.test(shown) ? 'an' : 'a'
}
const second = computed(() => {
  const f = fig.value
  if (!f)
    return ''
  const h = number(f.shiftHours, 0)
  const text = f.shifts <= 1
    ? t('simple.ofShift', { s: number(f.shifts, 2), h, a: article(h) })
    : t('simple.shifts', { s: number(f.shifts, 2), h })
  return partial.value ? `${t('calc.atLeast')} ${text}` : text
})
const linesText = computed(() => {
  const s = reading.value.skipped
  return s.length === 1 ? t('simple.line', { n: s[0] }) : t('simple.lines', { n: s.join(', ') })
})
const verdict = computed(() => {
  const f = fig.value!
  if (long.value.length) {
    const table = number(tableLength(view.value!), 0)
    return { tone: 'warn', icon: IconAlertTriangle, text: long.value.length === 1
      ? t('cut.answer.longOne', { n: long.value[0]!.index, by: number(long.value[0]!.lay - tableLength(view.value!), 2), table })
      : t('cut.answer.longMany', { n: long.value.length, table }) }
  }
  if (partial.value)
    return { tone: 'info', icon: IconInfoCircle, text: t('simple.partial', { lines: linesText.value }) }
  if (f.pastHours > 0)
    return { tone: 'warn', icon: IconClockExclamation, text: t('simple.over', { due: due.value, n: f.extraShifts, x: number(f.pastHours, 1) }, f.extraShifts) }
  return { tone: 'ok', icon: IconCircleCheck, text: t('simple.fits', { due: due.value }) }
})
const label = computed(() => (long.value.length ? t('cut.answer.labelIfFit') : t('simple.label')))
const piecesText = computed(() => {
  const f = fig.value!
  if (f.over > 0)
    return t('simple.moreThan', { n: number(f.piecesCut, 0), o: number(f.over, 0) })
  if (f.over < 0)
    return t('simple.fewerThan', { n: number(f.piecesCut, 0), o: number(-f.over, 0) })
  return t('simple.asOrdered', { n: number(f.piecesCut, 0) })
})
const barText = computed(() => {
  const f = fig.value
  if (!f)
    return ''
  if (partial.value)
    return t('simple.bar.partial')
  return f.pastHours > 0 ? t('simple.bar.over', { x: number(f.pastHours, 1) }) : `${t('simple.bar.fits')} (${due.value})`
})

// "See how it's figured": the settings the run used, as it used them, then the backend's own math steps for what
// this screen shows, each with this order's numbers plugged in.
const uses = computed(() => {
  const v = view.value
  const base = state.base
  const line = lastBody.value?.lines[0]
  if (!v || !base || !line)
    return []
  const plies = cuttingSetting(v, String(line.fabric_type ?? ''), 'max_plies')
  const roll = cuttingSetting(v, String(line.fabric_type ?? ''), 'roll_length_yd')
  const crew = setting(v, 'site', 'crew')
  const support = setting(v, 'site', 'support_crew')
  const list = [
    { key: 'marker', label: t('simple.uMarker'), value: t('simple.uMarkerV', { s: exactNumber(Number(line.pieces_per_marker)), l: `${exactNumber(yd(Number(line.marker_length_yd)))} ${lu.value}` }) },
    { key: 'item', label: t('cut.field.item'), value: sampleWord(String(line.item ?? ''), 'item', locale.value) },
    { key: 'fabric', label: t('simple.fabricName'), value: lastBody.value?.choices.sample ? sampleWord(String(line.fabric_type ?? ''), 'fabric_type', locale.value) : String(line.fabric_type ?? '') },
    { key: 'perimeter', label: t('cut.field.perimeter_in'), value: settingShown({ value: Number(line.perimeter_in), unit: 'in', kind: 'number' }) },
    { key: 'drill', label: t('cut.field.drill_holes'), value: exactNumber(Number(line.drill_holes ?? 0)) },
    { key: 'panels', label: t('cut.field.panels'), value: exactNumber(Number(line.panels ?? 1)) },
    { key: 'plies', label: t('simple.uPlies'), value: plies ? (plies.source === 'sample' ? t('simple.uPliesSample', { n: settingShown(plies) }) : settingShown(plies)) : '' },
    { key: 'roll', label: t('simple.uRoll'), value: roll ? settingShown(roll) : '' },
    { key: 'crew', label: t('simple.uCrew'), value: crew ? t('simple.people', { n: exactNumber(Number(crew.value)) }, Number(crew.value)) : '' },
    { key: 'support', label: t('simple.uSupport'), value: support ? t('simple.people', { n: exactNumber(Number(support.value)) }, Number(support.value)) : '' },
    { key: 'shift', label: t('simple.uShift'), value: settingShown(setting(v, 'site', 'shift_hours') ?? { value: null, unit: '', kind: '' }) },
    { key: 'eff', label: t('simple.uEff'), value: settingShown(setting(v, 'site', 'efficiency_pct') ?? { value: null, unit: '', kind: '' }) },
  ]
  return list.filter(u => u.value)
})
/** The cut details line on the answer card: the perimeter, panels and drill holes the answer used, read from the request
 * behind it, and whether they are still the sample's. */
const detailsText = computed(() => {
  const line = lastBody.value?.lines[0]
  const base = state.base
  if (!line || !base)
    return ''
  const per = Number(line.perimeter_in)
  const panels = Number(line.panels ?? 1)
  const drill = Number(line.drill_holes ?? 0)
  const text = t('simple.details.line', {
    p: `${exactNumber(Number((toShown(per, 'in', units.value) as number).toFixed(6)))} ${perUnit.value}`,
    panels: t('simple.details.panelsN', { n: exactNumber(panels) }, panels),
    drill: t('simple.details.drillN', { n: exactNumber(drill) }, drill),
  })
  const sampleOwn = Math.abs(per - base.perimeter_in) < 1e-9 && panels === base.panels && drill === base.drill_holes
  return sampleOwn ? `${text} ${t('simple.details.fromSample')}` : text
})
const STEPS = ['order', 'layplan', 'minutes', 'hours']
const steps = computed(() => (view.value?.math ?? []).filter(s => STEPS.includes(s.key)))

function openPlanner() {
  if (!order.value || state.profileId === null)
    return
  const fill = simpleFill(order.value, state.profileId, locale.value, units.value)
  emit('planner', { ...fill, name: fill.name ?? '', lines: fill.lines ?? [], choices: fill.choices ?? {} })
}

const problemOf = (row: SimpleRow): RowProblem | undefined => reading.value.problems[row.id]
const rowName = (row: SimpleRow, i: number) => shownColor(row).trim() || t('simple.line', { n: i + 1 })

// The answer follows the person down a phone's page: a bar at the bottom while the card is still below the screen.
let observer: IntersectionObserver | undefined
function observeAnswer() {
  if (typeof IntersectionObserver !== 'function' || !answerBox.value)
    return
  observer = new IntersectionObserver(([entry]) => {
    barShown.value = !entry!.isIntersecting && entry!.boundingClientRect.top > 0
  })
  observer.observe(answerBox.value)
}
onBeforeUnmount(() => observer?.disconnect())
function toAnswer() {
  answerBox.value?.scrollIntoView({ block: 'start' })
  answerBox.value?.querySelector<HTMLElement>('[data-testid="answer-card"]')?.focus({ preventScroll: true })
}
</script>

<template>
  <div class="crc simple" data-testid="simple">
    <p v-if="!canRun" class="wrap reader" data-testid="reader-note">{{ t('cut.readerNote') }}</p>
    <p v-else-if="loadFailed" role="alert" class="wrap reader text-destructive" data-testid="load-error">{{ t('app.loadError') }}</p>
    <div v-else class="wrap qwrap">
      <h2 id="simple-ask" class="ask">{{ t('simple.ask') }}</h2>
      <fieldset class="cutline" data-testid="simple-cutting">
        <legend class="cutlegend"><IconShirt class="ic" aria-hidden="true" />{{ t('simple.cutHead') }}</legend>
        <div class="cutf">
          <label class="fl" for="s-mlen">{{ t('simple.markerLength') }} ({{ lu }})</label>
          <input
            id="s-mlen"
            class="qin num"
            inputmode="decimal"
            autocomplete="off"
            data-testid="marker-length"
            :value="state.marker.length"
            :aria-invalid="!!markerBad.length"
            :aria-describedby="markerBad.length ? 's-mlen-msg' : undefined"
            @input="setMarker('length', ($event.target as HTMLInputElement).value)"
          >
          <span v-if="markerBad.length" id="s-mlen-msg" class="rowmsg" role="status" data-testid="marker-length-msg">{{ t(`cut.problem.${markerBad.length}`) }}</span>
        </div>
        <div class="cutf">
          <label class="fl" for="s-pm">{{ t('simple.perMarker') }}</label>
          <input
            id="s-pm"
            class="qin num"
            inputmode="numeric"
            autocomplete="off"
            data-testid="per-marker"
            :value="state.marker.perMarker"
            :aria-invalid="!!markerBad.perMarker"
            :aria-describedby="markerBad.perMarker ? 's-pm-msg' : undefined"
            @input="setMarker('perMarker', ($event.target as HTMLInputElement).value)"
          >
          <span v-if="markerBad.perMarker" id="s-pm-msg" class="rowmsg" role="status" data-testid="per-marker-msg">{{ t(`cut.problem.${markerBad.perMarker}`) }}</span>
        </div>
        <div class="cutf">
          <label class="fl" for="s-fab">{{ t('simple.fabricName') }}</label>
          <input
            id="s-fab"
            class="qin"
            autocomplete="off"
            data-testid="fabric-name"
            :value="shownFabric"
            :aria-invalid="!!fabricBad"
            :aria-describedby="fabricBad ? 's-fab-msg' : undefined"
            @input="setFabric(($event.target as HTMLInputElement).value)"
          >
          <span v-if="fabricBad" id="s-fab-msg" class="rowmsg" role="status" data-testid="fabric-name-msg">{{ t(`cut.problem.${fabricBad}`) }}</span>
        </div>
      </fieldset>

      <div class="sgrid">
        <section class="panel spanel" aria-labelledby="simple-ask" data-testid="simple-order">
          <div class="block">
            <p class="qstep"><span class="qn">1</span><span>{{ t('simple.piecesHead') }}</span></p>
            <p class="help">{{ t('simple.piecesHelp') }}</p>
            <div v-for="(row, i) in state.rows" :key="row.id" class="srow" :data-testid="`srow-${i + 1}`">
              <div>
                <label class="fl" :for="`sc-${row.id}`">{{ t('simple.color') }}<span class="sr-only">{{ t('simple.ofLine', { n: i + 1 }) }}</span></label>
                <input
                  :id="`sc-${row.id}`"
                  class="qin"
                  :value="shownColor(row)"
                  autocomplete="off"
                  :aria-invalid="problemOf(row) === 'needColor'"
                  :aria-describedby="problemOf(row) === 'needColor' ? `sm-${row.id}` : undefined"
                  @input="setColor(row, ($event.target as HTMLInputElement).value)"
                >
              </div>
              <div>
                <label class="fl" :for="`sq-${row.id}`">{{ t('simple.pieces') }}<span class="sr-only">{{ t('simple.ofLine', { n: i + 1 }) }}</span></label>
                <input
                  :id="`sq-${row.id}`"
                  class="qin num"
                  inputmode="numeric"
                  autocomplete="off"
                  :value="row.split && sizesTyped(row) ? ('n' in rowCount(row) ? (rowCount(row) as { n: number }).n : '') : row.total"
                  :readonly="row.split"
                  :aria-invalid="problemOf(row) === 'needWhole'"
                  :aria-describedby="problemOf(row) === 'needWhole' ? `sm-${row.id}` : undefined"
                  @input="setTotal(row, ($event.target as HTMLInputElement).value)"
                >
              </div>
              <button
                type="button"
                class="ibtn sdel"
                :style="state.rows.length === 1 ? 'visibility:hidden' : ''"
                :disabled="state.rows.length === 1"
                :aria-label="t('simple.remove', { c: rowName(row, i) })"
                @click="removeRow(row)"
              >
                <IconX class="ic" aria-hidden="true" />
              </button>
              <template v-if="row.split">
                <p v-if="!sizesTyped(row) && 'n' in rowCount(row)" class="keep">{{ t('simple.keepTotal', { n: number((rowCount(row) as { n: number }).n, 0) }) }}</p>
                <fieldset class="sizes">
                  <legend class="sr-only">{{ t('simple.sizesFor', { c: rowName(row, i) }) }}</legend>
                  <div v-for="k in SIZE_KEYS" :key="k">
                    <label class="fl" :for="`ss-${row.id}-${k}`">{{ t(`simple.sizes.${k}`) }}</label>
                    <input
                      :id="`ss-${row.id}-${k}`"
                      class="qin num"
                      inputmode="numeric"
                      autocomplete="off"
                      :value="row.sizes[k] ?? ''"
                      :aria-invalid="'bad' in parseCount(row.sizes[k])"
                      :aria-describedby="'bad' in parseCount(row.sizes[k]) ? `sm-${row.id}` : undefined"
                      @input="setSize(row, k, ($event.target as HTMLInputElement).value)"
                    >
                  </div>
                </fieldset>
              </template>
              <div class="rowfoot">
                <button type="button" class="link" :data-testid="`split-${i + 1}`" @click="toggleSplit(row)">{{ row.split ? t('simple.unsplit') : t('simple.split') }}</button>
                <span :id="`sm-${row.id}`" class="rowmsg" role="status" :data-testid="`srow-msg-${i + 1}`">{{ problemOf(row) ? t(`simple.${problemOf(row)}`) : '' }}</span>
              </div>
            </div>
            <button id="s-add" type="button" class="obtn sadd" data-testid="add-color" @click="addRow">
              <IconPlus class="ic" aria-hidden="true" />{{ t('simple.addColor') }}
            </button>
          </div>
          <div class="block">
            <p id="s-due-h" class="qstep"><span class="qn">2</span><span>{{ t('simple.dueHead') }}</span></p>
            <p class="help">{{ t('simple.dueHelp') }}</p>
            <div class="due" role="group" aria-labelledby="s-due-h">
              <button v-for="n in 5" :key="n" type="button" :aria-pressed="state.horizon === n" :data-testid="`due-${n}`" @click="setHorizon(n)">
                <b>{{ t(`simple.due.d${n}`) }}</b><span>{{ t('simple.dueShifts', { n }, n) }}</span>
              </button>
            </div>
          </div>
        </section>

        <div ref="answerBox" class="sans">
          <AnswerCard
            :label="label"
            :value="fig ? number(fig.hours, 1) : null"
            :unit="t('simple.unit')"
            :second="second"
            :empty="t('cut.answer.empty')"
            :at-least="partial"
            :at-least-label="t('simple.labelAtLeast')"
            :tone="fig && (fig.pastHours > 0 || long.length) ? 'warning' : 'normal'"
          >
            <template #icon><IconScissors class="ic" aria-hidden="true" /></template>
            <template #empty>
              <p v-if="!state.sample" class="sample">
                <button type="button" class="link" data-testid="sample-back" @click="sampleBack">{{ t('simple.sampleBack') }}</button>
              </p>
            </template>
            <template v-if="fig">
              <div class="stiles">
                <div class="stile" data-testid="simple-spreads">
                  <span>{{ fig.pliesPerSpread !== null ? t('simple.tSpreads') : t('simple.tSpreadsMix') }}</span>
                  <b class="num" data-testid="simple-spreads-value">{{ fig.pliesPerSpread !== null ? `${number(fig.spreads, 0)} × ${number(fig.pliesPerSpread, 0)}` : t('simple.spreadsN', { n: number(fig.spreads, 0) }, fig.spreads) }}</b>
                  <small v-if="fig.pliesPerSpread === null">{{ t('simple.pliesAll', { n: number(fig.plies, 0) }) }}</small>
                </div>
                <div class="stile" data-testid="simple-fabric">
                  <span>{{ t('simple.fabric') }}</span>
                  <b class="num" data-testid="simple-fabric-value">{{ number(yd(fig.fabricYd), 1) }} {{ lu }}</b>
                  <small data-testid="simple-rolls">{{ t('cut.count.rolls', { n: number(fig.rolls, 0) }, fig.rolls) }}</small>
                </div>
              </div>
              <p class="verdict" :class="verdict.tone" data-testid="simple-verdict">
                <component :is="verdict.icon" class="ic" aria-hidden="true" /><span>{{ verdict.text }}</span>
              </p>
              <ul class="facts">
                <li><span>{{ t('simple.cut') }}</span><b class="num" data-testid="simple-pieces">{{ piecesText }}</b></li>
              </ul>
            </template>
            <template #actions>
              <div v-if="state.ready && (fig || detailsShown)" class="tail">
                <CutDetailsLine
                  :text="fig ? detailsText : ''"
                  :details="state.details"
                  :problems="detailsBad"
                  :open="detailsShown"
                  :per-unit="perUnit"
                  @toggle="toggleDetails"
                  @set="setDetail"
                />
                <template v-if="fig">
                  <div class="sample">
                    <template v-if="state.sample">
                      <SampleNote :sample="true" :source="t('cut.sample.source')" />
                      <button type="button" class="link" data-testid="start-own" @click="startOwn"><IconEraser class="ic" aria-hidden="true" />{{ t('cut.order.startOwn') }}</button>
                    </template>
                    <button v-else type="button" class="link" data-testid="sample-back" @click="sampleBack">{{ t('simple.sampleBack') }}</button>
                  </div>
                  <button type="button" class="obtn howbtn" :aria-expanded="howOpen" aria-controls="simple-how" data-testid="simple-how-toggle" @click="howOpen = !howOpen">
                    <span class="hic"><IconMathFunction class="ic" aria-hidden="true" />{{ howOpen ? t('simple.hide') : t('simple.how') }}</span>
                    <IconChevronDown class="ic chev" :class="{ up: howOpen }" aria-hidden="true" />
                  </button>
                  <div v-show="howOpen" id="simple-how" class="qhow" data-testid="simple-how">
                    <h3>{{ t('simple.uses') }}</h3>
                    <dl class="uses">
                      <template v-for="u in uses" :key="u.key">
                        <dt>{{ u.label }}</dt><dd class="num" :data-testid="`uses-${u.key}`">{{ u.value }}</dd>
                      </template>
                    </dl>
                    <p class="note">{{ t('simple.usesNote') }}</p>
                    <h3>{{ t('simple.steps') }}</h3>
                    <p class="note">{{ t('calc.mathRead') }}</p>
                    <MathStep v-for="(step, i) in steps" :key="step.key" :index="i + 1" :title="step.title" :result="step.result">
                      <FormulaLine v-for="f in step.formulas" :key="f.code" :formula="f" />
                    </MathStep>
                    <p class="note">{{ t(`simple.pace.${fig.bottleneck}`) }}</p>
                    <button type="button" class="obtn planner" data-testid="open-planner" @click="openPlanner">
                      <IconStack2 class="ic" aria-hidden="true" /><span>{{ configurator ? t('simple.plannerCost') : t('simple.planner') }}</span>
                    </button>
                  </div>
                </template>
              </div>
            </template>
          </AnswerCard>
          <p v-if="problem" role="alert" class="problem" data-testid="problem">{{ problem }}</p>
        </div>
      </div>
      <button v-if="fig" type="button" class="sbar" :class="{ show: barShown }" :aria-hidden="!barShown" :tabindex="barShown ? 0 : -1" data-testid="simple-bar" @click="toAnswer">
        <b class="num">{{ partial ? `${t('calc.atLeast')} ` : '' }}{{ number(fig.hours, 1) }}</b><span>{{ t('simple.unit') }} · {{ barText }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.reader { padding-top: 20px; color: var(--muted-foreground); }
.qwrap { padding-top: 26px; padding-bottom: 40px; }
.ask { font: 800 clamp(28px, 4.2cqi, 42px)/1.08 var(--font-display); letter-spacing: -0.01em; margin: 0 0 6px; max-width: 22ch; }
.cutline { display: flex; flex-wrap: wrap; align-items: flex-start; gap: 8px 12px; margin: 0 0 16px; padding: 0; border: 0; min-width: 0; }
.cutlegend { float: left; display: inline-flex; align-items: center; gap: 6px; width: 100%; padding: 0; margin: 0; font: 700 16px/1.3 var(--font-display); color: var(--muted-foreground); }
.cutlegend .ic { color: var(--subtle-foreground); }
.cutf { flex: 1 1 140px; max-width: 220px; min-width: 0; display: grid; }
.cutf .rowmsg { font-size: 14px; margin-top: 4px; }
.link { display: inline-flex; align-items: center; gap: 6px; border: 0; background: none; padding: 0 4px; min-height: 44px; min-width: 44px; color: var(--primary); font-weight: 600; cursor: pointer; text-decoration: underline; text-underline-offset: 3px; font-size: 15px; }
.sgrid { display: grid; gap: 20px; grid-template-columns: minmax(0, 1fr); }
@container app (min-width: 880px) {
  .sgrid { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); align-items: start; }
  .sans { position: sticky; top: 16px; }
  .sbar { display: none !important; }
}
.spanel { padding: 18px 18px 20px; }
.qstep { display: flex; align-items: center; gap: 8px; font: 700 18px/1.3 var(--font-display); margin: 0 0 4px; }
.qstep .qn { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: var(--secondary); border: 1px solid var(--border-strong); font: 700 14px/1 var(--font-sans); }
.help { margin: 0 0 12px; font-size: 15px; color: var(--subtle-foreground); }
.block + .block { margin-top: 22px; padding-top: 18px; border-top: 1px solid var(--border); }
.srow { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr) 44px; gap: 8px; align-items: end; padding: 10px 0; border-bottom: 1px solid var(--border); }
.srow:first-of-type { padding-top: 0; }
.fl { display: block; font-size: 14px; font-weight: 600; color: var(--muted-foreground); margin-bottom: 4px; }
.qin { width: 100%; min-height: 46px; border: 1px solid var(--input); background: var(--card); color: var(--foreground); border-radius: var(--radius-md); padding: 0 12px; font-size: 17px; }
.qin.num { text-align: right; font-variant-numeric: tabular-nums; }
.qin[aria-invalid="true"] { border-color: var(--warning); background: var(--warning-soft); }
.qin[readonly] { background: var(--secondary); border-color: var(--border-strong); }
.srow .sdel { width: 44px; height: 46px; }
.keep { grid-column: 1 / -1; margin: 2px 0 0; font-size: 14px; color: var(--muted-foreground); }
.sizes { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 6px; margin: 2px 0 0; padding: 0; border: 0; }
.sizes .fl { text-align: center; margin-bottom: 2px; }
.sizes .qin { text-align: center; padding: 0 4px; }
.rowfoot { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: 6px 14px; align-items: center; font-size: 14px; }
.rowfoot .link { font-size: 14px; }
.rowmsg { color: var(--warning); font-weight: 600; }
.sadd { margin-top: 12px; font-size: 15px; }
.due { display: flex; flex-wrap: wrap; gap: 8px; }
.due button { display: grid; text-align: left; border: 1px solid var(--input); background: var(--card); color: var(--foreground); border-radius: var(--radius-md); min-height: 52px; min-width: 92px; padding: 6px 14px; cursor: pointer; }
.due button b { font-size: 16px; }
.due button span { font-size: 14px; color: var(--subtle-foreground); }
.due button[aria-pressed="true"] { background: var(--foreground); color: var(--background); border-color: var(--foreground); }
.due button[aria-pressed="true"] span { color: var(--background); }
.stiles { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 8px; margin: 0 0 12px; }
.stile { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 8px 12px; }
.stile span { display: block; font-size: 14px; font-weight: 600; color: var(--muted-foreground); }
.stile b { display: block; white-space: nowrap; font: 800 clamp(20px, 5.6cqi, 26px)/1.15 var(--font-display); letter-spacing: -0.01em; font-variant-numeric: tabular-nums; }
.stile small { font-size: 14px; color: var(--subtle-foreground); }
.verdict { display: flex; gap: 10px; align-items: flex-start; border-radius: 12px; padding: 10px 12px; font-size: 17px; line-height: 1.35; font-weight: 600; margin: 0; background: var(--success-soft); color: var(--success); text-wrap: pretty; }
.verdict .ic { margin-top: 2px; flex: none; }
.verdict.warn { background: var(--card); color: var(--warning); border: 1px solid var(--warning-line); }
.verdict.info { background: var(--card); color: var(--muted-foreground); border: 1px solid var(--border-strong); }
.facts { list-style: none; padding: 0; margin: 14px 0 0; display: grid; gap: 8px; }
.facts li { display: flex; gap: 10px; align-items: baseline; justify-content: space-between; border-top: 1px solid var(--border-strong); padding-top: 8px; font-size: 16px; }
.facts li span { color: var(--muted-foreground); }
.facts li b { font-weight: 700; text-align: right; }
.tail { width: 100%; }
.sample { margin: 14px 0 0; font-size: 14px; color: var(--subtle-foreground); border-top: 1px dashed var(--border-strong); padding-top: 10px; }
.sample :deep(.snote) { margin: 0; }
.howbtn { margin-top: 14px; width: 100%; justify-content: space-between; border-color: var(--primary); color: var(--primary); font-size: 15px; }
.chev { transition: transform var(--duration-base); }
.chev.up { transform: rotate(180deg); }
.qhow { margin-top: 14px; }
.qhow h3 { font: 700 16px/1.3 var(--font-display); margin: 16px 0 6px; }
.qhow h3:first-child { margin-top: 0; }
.uses { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 12px; font-size: 15px; margin: 0; }
.uses dt { color: var(--muted-foreground); }
.uses dd { margin: 0; text-align: right; font-weight: 600; }
.note { font-size: 14px; color: var(--subtle-foreground); margin: 8px 0; }
.planner { margin-top: 12px; white-space: normal; text-align: left; height: auto; padding-block: 8px; }
.problem { margin: 12px 0 0; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--warning-line); background: var(--warning-soft); color: var(--foreground); font-size: 15px; }
.sbar { position: fixed; left: 0; right: 0; bottom: 0; z-index: 5; display: none; align-items: center; gap: 10px; width: 100%; min-height: 48px; padding: 10px 20px calc(10px + env(safe-area-inset-bottom)); background: var(--answer); color: var(--foreground); border: 0; border-top: 1px solid var(--border-strong); box-shadow: var(--shadow-pop); font-size: 15px; cursor: pointer; text-align: left; }
.sbar b { flex: none; font: 800 22px/1 var(--font-display); }
.sbar span { line-height: 1.3; }
.sbar.show { display: flex; }
</style>
