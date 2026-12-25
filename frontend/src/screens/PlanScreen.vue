<script setup lang="ts">
import type { Lang, Profile, Result, RunBody, RunChoices, SettingsView } from '@/api'
import type { KeptOneRun } from '@/lib/oneRunKept'
import type { FieldKey, Line, Mode, OneRun, Problem } from '@/lib/order'
import type { PlanDraft } from '@/lib/planKept'
import type { UndoRequest } from '@/composables/useUndoNote'
import { IconClipboardText, IconDeviceFloppy, IconEraser, IconSettings, IconX } from '@tabler/icons-vue'
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, toRaw, watch } from 'vue'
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
import { shippedName } from '@/lib/names'
import { blankLine, checkLine, copyLine, countedLines, DEFAULT_CHOICES, fieldsFor, formFromFill, isBlank, planBody, readNumber } from '@/lib/order'
import { keptOneRun } from '@/lib/oneRunKept'
import { convertLengths, convertOneRun, keepPlan, keptPlan, planOwner } from '@/lib/planKept'
import { createLive } from '@/lib/liveAnswer'
import { searchNote, wantsSearch } from '@/lib/planSearch'
import { guideSettingsDiffer } from '@/lib/result'
import { session } from '@/lib/session'
import { sampleLine, sampleWord } from '@/lib/sample'
import { siteLabel, unitWord } from '@/lib/settingWords'
import { fromShown, shownUnit, toShown, units } from '@/lib/units'

/** What the screen can be filled with: a saved result's inputs ("Run again") or a guide example ("Try it"). */
export interface Fill {
  name: string
  product?: string
  description?: string
  lines: RunBody['lines']
  choices: Partial<RunChoices>
  profile_id?: number
  one_run?: OneRun
  /** Set by the guide's "Try it": whether the example's own maximum plies could not be set. */
  guide?: { pliesSkipped: boolean }
}

// The plan screen in the approved look (the cutting room mock, Dec 19): the answer leads and updates as the person
// types; nothing is saved until they press Save. A new person meets the published sample order with the guide on.
// A line that is not complete yet is left out of the count, and the answer says "at least" until it is.
// The order being typed is kept outside the screen (lib/planKept.ts, the owner, Dec 24: "keep the order and
// proceed"), so it stays while the person looks at another tab and comes back.
const props = defineProps<{ fill: Fill | null }>()
const emit = defineEmits<{ filled: [] }>()

const { t, locale } = useI18n()
const guide = useGuide('cutting-room-calculator')
const undoNote = useUndoNote()
// The Undo note is the page's (AppShell draws it), but its Undo puts back this screen's order. The note this screen
// showed last, so leaving the tab closes it, without undoing: an Undo pressed after the screen is gone would restore
// nothing (the separate review, Dec 24).
let shownNote: UndoRequest | null = null
function showNote(request: UndoRequest) {
  shownNote = request
  undoNote.show(request)
}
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
// One-run changes to site settings: an on/off setting as true or false, any other as its typed text.
const oneRunSite = reactive<Record<string, string | boolean>>({})
const oneRunPick = ref('')
// A run saved before Dec 23 (lib/oneRunKept.ts): the settings two of its fabric types changed to different values,
// sent as kept; and the fabric types' changes that now cover every line, for the note.
const keptFabric = ref<KeptOneRun['conflicts']>({})
const covered = ref<KeptOneRun['covered']>([])

const view = ref<Result | null>(null)
const problem = ref('')
// The joint ply-height search is running for the answer shown (refresh, below).
const searching = ref(false)
const saving = ref(false)
const savedId = ref<number | null>(null)
// The settings version the saved result was figured on, so a saved order brought back to the tab reads Saved only
// while its answer is still the saved one.
const savedVersion = ref<number | null>(null)

const configurator = computed(() => !!session.value?.configurator)
const canRun = computed(() => !!session.value?.can_run)
const markerMaking = computed(() => Number(settings.value?.settings.marker_making_min?.value ?? 0) > 0 || 'marker_making_min' in oneRunSite)
const toStored = (v: number, unit: string) => fromShown(v, unit, units.value) as number
const toShownUnit = (v: number, unit: string) => toShown(v, unit, units.value) as number
// A setting's stored unit, as the one-run rows and the switch read it.
const unitOf = (key: string) => settings.value?.settings[key]?.unit ?? ''

// ------------------------------------------------------------------ opening
async function loadSettings() {
  settings.value = profileId.value ? await api.settings(profileId.value) : null
}

function apply(fill: Partial<Fill>, isSample = false) {
  if (fill.profile_id && profiles.value.some(p => p.id === fill.profile_id))
    profileId.value = fill.profile_id
  const form = formFromFill(fill, toShownUnit, locale.value, isSample)
  name.value = form.name
  product.value = form.product
  description.value = form.description
  mode.value = form.mode
  lines.value = form.lines
  Object.assign(choices, form.choices)
  sample.value = form.sample
  fromGuide.value = fill.guide ?? null
  for (const key of Object.keys(oneRunSite)) delete oneRunSite[key]
  // The Dec 17 review found "Run again" dropped the one-run changes; they come back with the inputs now. A run saved
  // before Dec 23 kept its cutting values by fabric type: the site has one set of them now, so they come back on it and
  // cover every line, which a note says. Where two fabric types gave one setting different values, nothing is picked:
  // they are sent as kept, so the backend refuses them with its own message, until the person sets that setting's row.
  const kept = keptOneRun(fill.one_run)
  for (const [key, value] of Object.entries(kept.site)) {
    oneRunSite[key] = typeof value === 'boolean'
      ? value
      : value === null ? '' : String(toShownUnit(Number(value), settings.value?.settings[key]?.unit ?? ''))
  }
  keptFabric.value = kept.conflicts
  for (const key of new Set(Object.values(kept.conflicts).flatMap(Object.keys))) {
    if (!(key in oneRunSite))
      oneRunSite[key] = startValue(key)
  }
  covered.value = kept.covered
}

// A setting's one-run row starts at the value the site has now.
function startValue(key: string): string | boolean {
  const e = settings.value?.settings[key]
  if (!e)
    return ''
  return typeof e.value === 'boolean' ? e.value : e.value === null ? '' : String(toShownUnit(Number(e.value), e.unit))
}
// A setting the person set (typed, ticked or removed) is theirs: a kept clash of fabric types on it is dropped.
function settled(key: string) {
  keptFabric.value = Object.fromEntries(Object.entries(keptFabric.value)
    .map(([fabric, changes]) => [fabric, Object.fromEntries(Object.entries(changes).filter(([k]) => k !== key))] as const)
    .filter(([, changes]) => Object.keys(changes).length))
  covered.value = covered.value.filter(c => c.name !== key)
}

async function loadSample(remember = true) {
  const saved = snapshot()
  const hadOwn = !sample.value && lines.value.some(l => !isBlank(l))
  apply(await api.sample(), true)
  if (remember && hadOwn)
    showNote({ text: t('cut.sample.loaded'), undoLabel: t('cut.sample.undo'), undo: () => restore(saved), dropOnEdit: true })
}

// ------------------------------------------------------------------ the order kept between tabs
// Whose order this screen holds: the person signed in when it opened.
const owner = planOwner(session.value)
let ready = false
// Kept only while that person is still the one signed in: a sign-out while the screen opens keeps nothing.
const keep = () => {
  if (ready && planOwner(session.value) === owner)
    keepPlan(owner, draft())
}
const draft = (): PlanDraft => ({
  system: units.value,
  profileId: profileId.value,
  name: name.value,
  product: product.value,
  description: description.value,
  lines: lines.value,
  mode: mode.value,
  choices,
  sample: sample.value,
  fromGuide: fromGuide.value ?? null,
  oneRunSite,
  oneRunPick: oneRunPick.value,
  keptFabric: keptFabric.value,
  covered: covered.value,
  saved: savedId.value !== null && savedVersion.value !== null ? { id: savedId.value, version: savedVersion.value } : null,
})
/** The order as this person left it, its lengths in the units the page shows now and, while it is still the sample,
 * the sample's words in the page's language now, as loading the sample gives them. */
async function restoreDraft(d: PlanDraft) {
  if (d.system !== units.value) {
    convertLengths(d.lines, d.mode, d.system, units.value)
    convertOneRun(d.oneRunSite, unitOf, d.system, units.value)
  }
  const lang = locale.value
  const word = (text: string, key: 'name' | 'product' | 'description') => (d.sample ? sampleWord(text, key, lang) : text)
  name.value = word(d.name, 'name')
  product.value = word(d.product, 'product')
  description.value = word(d.description, 'description')
  mode.value = d.mode
  lines.value = d.sample ? d.lines.map(l => ({ ...l, values: sampleLine(l.values, lang) })) : d.lines
  Object.assign(choices, d.choices)
  sample.value = d.sample
  fromGuide.value = d.fromGuide
  for (const key of Object.keys(oneRunSite)) delete oneRunSite[key]
  Object.assign(oneRunSite, d.oneRunSite)
  oneRunPick.value = d.oneRunPick
  keptFabric.value = d.keptFabric
  covered.value = d.covered
  // Saved as it was left: the button reads Saved again and a second press saves no copy. The edits above clear the
  // saved state once they settle (the watch below), so it is set after them; and only while the answer figured now is
  // the saved one, on the same profile and settings version (a change in Settings while away makes a new version).
  await nextTick()
  if (d.saved && d.profileId === profileId.value && settings.value?.version === d.saved.version) {
    savedId.value = d.saved.id
    savedVersion.value = d.saved.version
  }
}

// Opening: a fill ("Run again", "Try it", "Open the full planner") replaces the order, as it does while the screen
// shows; else the order this person left on the tab; else the last saved inputs or the sample. Profiles and
// settings are read fresh every time.
onMounted(async () => {
  const left = props.fill ? null : keptPlan(owner)
  profiles.value = await api.profiles()
  profileId.value = left && profiles.value.some(p => p.id === left.profileId) ? left.profileId : profiles.value[0]?.id ?? null
  await loadSettings()
  if (props.fill) {
    apply(props.fill)
    emit('filled')
  }
  else if (left) {
    await restoreDraft(left)
  }
  else {
    const last = canRun.value ? await api.lastInputs() : {}
    if (last.lines?.length)
      apply(last as Fill)
    else
      await loadSample(false)
  }
  ready = true
  keep()
})

watch(profileId, loadSettings)
watch(() => props.fill, (fill) => {
  if (fill) {
    apply(fill)
    emit('filled')
  }
})
// Lengths are typed in the chosen system: switching converts what is in the fields, the order's lines and the one-run
// changes that carry a unit, so nothing changes size.
// The conversion rewrites the fields, but the order is the same order in other units: a saved one stays saved.
// unitsMoved is set only when the conversion changed a field, so the watch that clears the saved state (below) runs
// once for it, reads it and sets it back.
let unitsMoved = false
watch(units, (now, before) => {
  const was = JSON.stringify([lines.value, oneRunSite])
  convertLengths(lines.value, mode.value, before, now)
  convertOneRun(oneRunSite, unitOf, before, now)
  unitsMoved = JSON.stringify([lines.value, oneRunSite]) !== was
})
// After the conversion above, every change is kept for this person. Save keeps the order as it is, as staying on the
// tab does, and keeps that it is saved; Clear and Load sample order keep what they leave.
watch([name, product, description, lines, mode, choices, sample, fromGuide, oneRunSite, oneRunPick, keptFabric, covered, profileId, units, savedId, savedVersion], keep, { deep: true })

// ------------------------------------------------------------------ checking the order
const checked = computed<Record<number, Partial<Record<FieldKey, Problem>>>>(() => Object.fromEntries(
  lines.value.map(l => [l.id, checkLine(l, mode.value, lines.value, configurator.value)]),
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
  const clashing = new Set(Object.values(keptFabric.value).flatMap(Object.keys))
  const site = Object.fromEntries(Object.entries(oneRunSite).filter(([k, v]) => !clashing.has(k) && (typeof v === 'boolean' || v.trim() !== '')).map(([k, v]) => [
    k,
    typeof v === 'boolean' ? v : toStored(readNumber(v) as number, settings.value?.settings[k]?.unit ?? ''),
  ]))
  const out: OneRun = {}
  if (Object.keys(site).length)
    out.site = site
  if (clashing.size)
    out.fabric_types = keptFabric.value
  return Object.keys(out).length ? out : undefined
}
function body(only: Line[]): RunBody {
  return planBody({
    profileId: profileId.value!,
    name: name.value,
    product: product.value,
    description: description.value,
    lines: lines.value,
    mode: mode.value,
    choices,
    sample: sample.value,
    configurator: configurator.value,
    oneRun: oneRun(),
  }, only, toStored)
}

// ------------------------------------------------------------------ the live answer
let timer: ReturnType<typeof setTimeout> | undefined
// The open page's own name, so the server stops a search an edit on this page has replaced (api.preview).
const liveId = Math.random().toString(36).slice(2, 12)
const searchFailed = ref(false)
const live = createLive<Result>({
  show: (answer) => {
    view.value = answer
    problem.value = ''
    searchFailed.value = false
  },
  fail: (message) => {
    view.value = null
    problem.value = message
  },
  searching: (on) => {
    searching.value = on
  },
  searchFailed: () => {
    searchFailed.value = true
  },
})
// A saved result stays saved while only the language or the units change; any change to what is planned starts a
// new, unsaved answer, and Save works again. A units switch rewrites the lengths in the fields (the watch on units,
// above), which is not a change to what is planned (the separate review of pull request 20, Dec 24).
watch([lines, mode, choices, oneRunSite, keptFabric, profileId, product, description], () => {
  if (unitsMoved) {
    unitsMoved = false
    return
  }
  savedId.value = null
  savedVersion.value = null
}, { deep: true })
watch([lines, mode, choices, oneRunSite, keptFabric, locale, units, profileId, product, description], () => {
  clearTimeout(timer)
  live.edit()
  searchFailed.value = false
  if (!canRun.value || !profileId.value || !counted.value.length) {
    view.value = null
    problem.value = ''
    return
  }
  timer = setTimeout(refresh, 250)
}, { deep: true })
onBeforeUnmount(() => {
  clearTimeout(timer)
  // This screen's Undo note closes with it, without undoing; another screen's note is left alone.
  if (shownNote && toRaw(undoNote.current.value) === shownNote)
    undoNote.close(false)
  shownNote = null
})

const apiUnits = () => (units.value === 'metric' ? 'metric' : 'us')
// The quick plan shows at once; when an estimate group could still do better, the page asks again for the joint
// ply-height search and shows its plan in place of the quick one (owner's decision, Dec 19: up to 30 s, quick first).
async function refresh() {
  const sent = body(counted.value)
  const lang = locale.value as Lang
  await live.run(
    () => api.preview(sent, lang, apiUnits(), 'quick', liveId),
    () => api.preview(sent, lang, apiUnits(), 'full', liveId),
    answer => wantsSearch(answer.output.plan_search),
  )
}
const searchLine = computed(() => {
  const note = view.value && !partialLines.value.length
    ? searchNote(view.value.output.plan_search, searching.value, searchFailed.value)
    : null
  if (!note)
    return ''
  return note.key === 'cut.search.fewer' ? t(note.key, { n: note.n }, note.n) : t(note.key)
})

async function save() {
  if (partialLines.value.length || !counted.value.length || saving.value || savedId.value !== null)
    return
  saving.value = true
  try {
    const result = await api.run(body(counted.value), locale.value as Lang, apiUnits())
    live.edit()
    view.value = result
    savedId.value = result.id
    savedVersion.value = result.settings_version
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
  showNote({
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
  showNote({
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

// What Undo puts back: the order and its one-run changes as they were, and the units their lengths were typed in, so
// an Undo after a units switch brings them back in the units shown now (the separate review of pull request 20).
const snapshot = () => ({
  system: units.value,
  lines: lines.value.map(copyLineKeepId),
  mode: mode.value,
  sample: sample.value,
  name: name.value,
  product: product.value,
  description: description.value,
  choices: { ...choices },
  oneRunSite: { ...oneRunSite },
  oneRunPick: oneRunPick.value,
  keptFabric: JSON.parse(JSON.stringify(keptFabric.value)) as KeptOneRun['conflicts'],
  covered: covered.value.map(c => ({ ...c, fabrics: [...c.fabrics] })),
})
function copyLineKeepId(l: Line): Line {
  return { id: l.id, values: { ...l.values }, touched: { ...l.touched }, pasted: { ...l.pasted }, flags: { ...l.flags } }
}
function restore(saved: ReturnType<typeof snapshot>) {
  const back = saved.lines.map(copyLineKeepId)
  const oneRunBack = { ...saved.oneRunSite }
  if (saved.system !== units.value) {
    convertLengths(back, saved.mode, saved.system, units.value)
    convertOneRun(oneRunBack, unitOf, saved.system, units.value)
  }
  lines.value = back
  mode.value = saved.mode
  sample.value = saved.sample
  name.value = saved.name
  product.value = saved.product
  description.value = saved.description
  Object.assign(choices, saved.choices)
  for (const key of Object.keys(oneRunSite)) delete oneRunSite[key]
  Object.assign(oneRunSite, oneRunBack)
  oneRunPick.value = saved.oneRunPick
  keptFabric.value = saved.keptFabric
  covered.value = saved.covered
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
    showNote({ text: t('cut.order.cleared'), undoLabel: t('cut.order.undoClear'), undo: () => restore(saved), dropOnEdit: true })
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
// shipped defaults: every setting but rates and costs, less what the example sets for its own run
// (lib/result.ts guideSettingsDiffer).
const guideNote = computed(() => {
  const g = fromGuide.value
  if (!g)
    return ''
  if (g.pliesSkipped)
    return t('cut.guideIn.ownPlies')
  return guideSettingsDiffer(view.value?.differs_from_default ?? [], Object.keys(oneRunSite)) ? t('cut.guideIn.differs') : ''
})

// ------------------------------------------------------------------ one-run settings (PowerUser and Admin)
const settingOptions = computed(() => {
  const s = settings.value
  if (!s)
    return []
  return Object.entries(s.settings).filter(([k]) => !(k in oneRunSite)).map(([k, e]) => ({ value: `site:${k}`, label: siteLabel(k, e) }))
})
function addOverride() {
  const pick = oneRunPick.value || settingOptions.value[0]?.value
  if (!pick)
    return
  const key = pick.slice('site:'.length)
  const e = settings.value!.settings[key]
  oneRunSite[key] = typeof e.value === 'boolean' ? e.value : e.value === null ? '' : String(toShownUnit(Number(e.value), e.unit))
  oneRunPick.value = ''
  edited()
}
function removeSite(key: string) {
  delete oneRunSite[key]
  settled(key)
  edited()
}
const coveredNote = computed(() => covered.value.length
  ? t('cut.oneRun.covered', {
      fabrics: [...new Set(covered.value.flatMap(c => c.fabrics))].map(f => shippedName(f)).join(', '),
      settings: covered.value.map(c => oneRunLabel(c.name)).join(', '),
    })
  : '')
const oneRunLabel = (key: string) => {
  const entry = settings.value?.settings[key]
  return entry ? siteLabel(key, entry) : key
}
// The unit a one-run row's value is typed in, in the page's units and words, as the order's lines show theirs; none
// for a count or an on/off setting.
// Nor where the unit only repeats the label (the separate review of pull request 20: "Plan year year"): a year, or a
// unit word the label already holds as a word of its own.
const oneRunUnit = (key: string) => {
  const unit = unitOf(key)
  if (!unit || unit === 'count' || unit === 'on/off' || unit === 'year' || typeof oneRunSite[key] === 'boolean')
    return ''
  const shown = unitWord(shownUnit(unit, units.value))
  return oneRunLabel(key).toLocaleLowerCase().split(/[\s,()]+/).includes(shown.toLocaleLowerCase()) ? '' : shown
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
          <p v-if="searchLine" role="status" class="search-note" data-testid="plan-search">{{ searchLine }}</p>
          <p v-if="problem" role="alert" class="problem" data-testid="problem">{{ problem }}</p>
        </div>
        <OrderPanel
          :lines="lines"
          :mode="mode"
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
              <p v-if="coveredNote" class="legend" data-testid="one-run-covered">{{ coveredNote }}</p>
              <div v-for="(value, key) in oneRunSite" :key="`s-${key}`" class="orow">
                <div class="f">
                  <!-- The space before the unit is in the expression, as on the order's lines (OrderPanel.vue). -->
                  <label :for="`one-${key}`">{{ oneRunLabel(String(key)) }}<span v-if="oneRunUnit(String(key))" class="u">{{ ` ${oneRunUnit(String(key))}` }}</span></label>
                  <input v-if="typeof value === 'boolean'" :id="`one-${key}`" v-model="oneRunSite[key]" type="checkbox" class="box" @change="settled(String(key)); edited()">
                  <input v-else :id="`one-${key}`" v-model="oneRunSite[key]" inputmode="decimal" @input="settled(String(key)); edited()">
                </div>
                <button type="button" class="ibtn" :aria-label="t('cut.oneRun.remove', { name: oneRunLabel(String(key)) })" @click="removeSite(String(key))"><IconX class="ic" aria-hidden="true" /></button>
              </div>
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
.search-note { margin: 12px 0 0; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--border); background: var(--card); color: var(--foreground); font-size: 15px; }
.problem { margin: 12px 0 0; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--warning-line); background: var(--warning-soft); color: var(--foreground); font-size: 15px; }
.one { display: flex; flex-direction: column; gap: 6px; border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px 14px; margin-top: 14px; }
.one legend { padding: 0 6px; font-size: 15px; font-weight: 700; }
.orow { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: end; margin-bottom: 8px; }
.box { width: 20px !important; height: 20px !important; }
.save-name { margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--border); }
</style>
