// The order as the plan screen edits it: lines of text fields, checked as the person types, and what goes to the
// backend. Lines that are not complete yet are left out of the run, so the answer covers the complete lines and says
// "at least" (visual standard rule 11), the way the approved mock does.
import type { OneRun, OrderLine, RunBody, RunChoices } from '@/api'
import { orderName } from '@/lib/names'
import { sampleLine, sampleWord } from '@/lib/sample'

export type Mode = 'known' | 'estimate'
export type FieldKey = 'item' | 'size' | 'color' | 'fabric_type' | 'quantity' | 'pieces_per_marker' | 'marker_length_yd'
  | 'yd_per_piece' | 'perimeter_in' | 'marker' | 'drill_holes' | 'panels' | 'overproduction_pct'

export interface Field {
  key: FieldKey
  kind: 'text' | 'choice' | 'number'
  /** The stored unit of a length; the page shows it in the chosen system. */
  unit?: 'yd' | 'in' | 'yd/piece'
  whole?: boolean
  required?: boolean
  /** Required unless another line of the same fabric and color names the same marker and gives the length. */
  sharedLength?: boolean
  /** Must be more than 0 (a count of 0 or a length of 0 cannot be planned). */
  positive?: boolean
  min?: number
  /** Shown to PowerUser and Admin only: an item's own overproduction tolerance. */
  power?: boolean
}

export const FIELDS: Record<Mode, Field[]> = {
  known: [
    { key: 'item', kind: 'text', required: true },
    { key: 'size', kind: 'text' },
    { key: 'color', kind: 'text', required: true },
    { key: 'fabric_type', kind: 'choice', required: true },
    { key: 'quantity', kind: 'number', whole: true, required: true, positive: true },
    { key: 'pieces_per_marker', kind: 'number', whole: true, required: true, positive: true },
    { key: 'marker_length_yd', kind: 'number', unit: 'yd', required: true, sharedLength: true, positive: true },
    { key: 'perimeter_in', kind: 'number', unit: 'in', required: true, positive: true },
    { key: 'marker', kind: 'text' },
    { key: 'drill_holes', kind: 'number', whole: true, min: 0 },
    { key: 'panels', kind: 'number', whole: true, min: 1 },
    { key: 'overproduction_pct', kind: 'number', min: 0, power: true },
  ],
  estimate: [
    { key: 'item', kind: 'text', required: true },
    { key: 'size', kind: 'text' },
    { key: 'color', kind: 'text', required: true },
    { key: 'fabric_type', kind: 'choice', required: true },
    { key: 'quantity', kind: 'number', whole: true, required: true, positive: true },
    { key: 'yd_per_piece', kind: 'number', unit: 'yd/piece', required: true, positive: true },
    { key: 'perimeter_in', kind: 'number', unit: 'in', required: true, positive: true },
    { key: 'drill_holes', kind: 'number', whole: true, min: 0 },
    { key: 'panels', kind: 'number', whole: true, min: 1 },
    { key: 'overproduction_pct', kind: 'number', min: 0, power: true },
  ],
}

/** The fields a person sees: an item's own tolerance only for PowerUser and Admin. */
export function fieldsFor(mode: Mode, configurator: boolean): Field[] {
  return FIELDS[mode].filter(f => configurator || !f.power)
}

/** Defaults the page shows as placeholders; the backend uses the same ones. */
export const DEFAULTS: Partial<Record<FieldKey, string>> = { drill_holes: '0', panels: '1' }

export interface Line {
  id: number
  values: Record<FieldKey, string>
  /** Fields the person has typed in: a missing value is named only once it has been touched or a run is asked. */
  touched: Partial<Record<FieldKey, true>>
  /** A pasted value that could not be read stays named on its field until the field is typed in. */
  pasted: Partial<Record<FieldKey, string>>
  /** A new marker to nest (counted only while marker making is on), and whether an estimate line may share spreads. */
  flags: { new_marker: boolean, allow_grouping: boolean }
}

let nextId = 1
const EMPTY: Record<FieldKey, string> = {
  item: '',
  size: '',
  color: '',
  fabric_type: '',
  quantity: '',
  pieces_per_marker: '',
  marker_length_yd: '',
  yd_per_piece: '',
  perimeter_in: '',
  marker: '',
  drill_holes: '',
  panels: '',
  overproduction_pct: '',
}

export function blankLine(values: Partial<Record<FieldKey, string>> = {}): Line {
  return { id: nextId++, values: { ...EMPTY, ...values }, touched: {}, pasted: {}, flags: { new_marker: false, allow_grouping: true } }
}

export function copyLine(line: Line): Line {
  return { id: nextId++, values: { ...line.values }, touched: { ...line.touched }, pasted: { ...line.pasted }, flags: { ...line.flags } }
}

export const DEFAULT_CHOICES: RunChoices = {
  overproduction_allowed: false,
  ticketing: 'stack',
  optimize: 'fewest_spreads',
  horizon_shifts: 1,
  keep_styles_together: true,
  sample: false,
}

/** A line nobody has typed in yet. */
export function isBlank(line: Line): boolean {
  return Object.values(line.values).every(v => v.trim() === '')
}

/** Reads a typed number: a point or a comma for decimals, nothing else. */
export function readNumber(text: string): number | null {
  const v = text.trim()
  if (v === '')
    return null
  if (!/^-?\d+(?:[.,]\d+)?$/.test(v))
    return Number.NaN
  return Number(v.replace(',', '.'))
}

export type Problem = 'needed' | 'notNumber' | 'negative' | 'whole' | 'aboveZero' | 'atLeastOne' | 'notInList' | 'pasted'

export const sameMarker = (a: Line, b: Line) => a.values.marker.trim() !== ''
  && a.values.marker.trim().toLowerCase() === b.values.marker.trim().toLowerCase()
  && a.values.fabric_type === b.values.fabric_type && a.values.color.trim() === b.values.color.trim()

/** What is wrong with each field of a line, if anything. */
export function checkLine(line: Line, mode: Mode, all: Line[], fabrics: string[], configurator = false): Partial<Record<FieldKey, Problem>> {
  const bad: Partial<Record<FieldKey, Problem>> = {}
  for (const f of fieldsFor(mode, configurator)) {
    const raw = line.values[f.key].trim()
    if (line.pasted[f.key]) {
      bad[f.key] = 'pasted'
      continue
    }
    if (raw === '') {
      const coveredByShared = f.sharedLength && all.some(o => o !== line && sameMarker(o, line) && o.values.marker_length_yd.trim() !== '')
      if (f.required && !coveredByShared)
        bad[f.key] = 'needed'
      continue
    }
    if (f.kind === 'choice' && !fabrics.includes(raw)) {
      bad[f.key] = 'notInList'
      continue
    }
    if (f.kind !== 'number')
      continue
    const v = readNumber(raw)
    if (v === null || Number.isNaN(v))
      bad[f.key] = 'notNumber'
    else if (v < 0)
      bad[f.key] = 'negative'
    else if (f.whole && !Number.isInteger(v))
      bad[f.key] = 'whole'
    else if (f.positive && v === 0)
      bad[f.key] = 'aboveZero'
    else if (f.min === 1 && v < 1)
      bad[f.key] = 'atLeastOne'
  }
  return bad
}

/** The line as the backend reads it: numbers as numbers in the stored units, empty fields left out. */
export function toSend(line: Line, mode: Mode, fromShown: (value: number, unit: string) => number, configurator = false): Partial<OrderLine> {
  const out: Record<string, unknown> = {}
  if (line.flags.new_marker)
    out.new_marker = true
  if (mode === 'estimate' && !line.flags.allow_grouping)
    out.allow_grouping = false
  for (const f of fieldsFor(mode, configurator)) {
    const raw = line.values[f.key].trim()
    if (raw === '')
      continue
    if (f.kind === 'number') {
      const v = readNumber(raw)
      out[f.key] = f.unit ? fromShown(v as number, f.unit) : v
    }
    else {
      out[f.key] = raw
    }
  }
  return out as Partial<OrderLine>
}

/** A saved or sample line, back into text fields (lengths shown in the chosen system). */
export function fromSaved(line: Partial<OrderLine>, toShown: (value: number, unit: string) => number): Line {
  const values: Partial<Record<FieldKey, string>> = {}
  for (const f of [...FIELDS.known, ...FIELDS.estimate]) {
    const v = (line as Record<string, unknown>)[f.key]
    if (v === null || v === undefined || v === '')
      continue
    values[f.key] = typeof v === 'number' ? String(Number((f.unit ? toShown(v, f.unit) : v).toFixed(6))) : String(v)
  }
  const out = blankLine(values)
  out.flags = { new_marker: line.new_marker === true, allow_grouping: line.allow_grouping !== false }
  return out
}

export function modeOf(lines: Partial<OrderLine>[]): Mode {
  return lines.some(l => l.yd_per_piece !== undefined && l.yd_per_piece !== null && l.pieces_per_marker == null) ? 'estimate' : 'known'
}

/** Reads a number typed in a settings field: empty is "not set", a comma is a decimal point. */
export function parseNumber(text: string | number): number | null {
  if (typeof text === 'number')
    return Number.isFinite(text) ? text : null
  const v = readNumber(text)
  return v === null || Number.isNaN(v) ? null : v
}

export type { OneRun }

/** The lines the run takes: complete ones, and a line that leaves its marker length to a shared marker only while a
 * line giving that length is taken too (review finding, Dec 19: otherwise the backend named the wrong row). */
export function countedLines(lines: Line[], complete: (line: Line) => boolean): Line[] {
  const done = lines.filter(l => !isBlank(l) && complete(l))
  const gives = (l: Line) => l.values.marker_length_yd.trim() !== ''
  return done.filter(l => gives(l) || l.values.yd_per_piece.trim() !== '' || done.some(o => o !== l && gives(o) && sameMarker(o, l)))
}

/** What the plan screen can be filled with: the parts of a saved result's inputs ("Run again"), a guide example
 * ("Try it") or the simple screen's order ("Open the full planner") that become its form. */
export interface FillInputs {
  name?: string
  product?: string
  description?: string
  lines?: Partial<OrderLine>[]
  choices?: Partial<RunChoices>
}

/** The plan screen's form as the planner holds it, before the person edits it. */
export interface PlanForm {
  name: string
  product: string
  description: string
  lines: Line[]
  mode: Mode
  choices: RunChoices
  sample: boolean
}

/** A fill, into the plan screen's form (PlanScreen.vue apply). The sample's own words read in the page's language;
 * the request carries them in English (planBody). */
export function formFromFill(fill: FillInputs, toShown: (value: number, unit: string) => number, lang: string, isSample = false): PlanForm {
  const saved = fill.lines ?? []
  // A run saved before the horizon was counted in shifts names it horizon_days; it is read once and never sent again,
  // so the stepper's own value is the one the run uses (review finding, Dec 19).
  const { horizon_days: oldHorizon, ...c } = { ...(fill.choices ?? {}) } as Partial<RunChoices> & { horizon_days?: number }
  const form: PlanForm = {
    name: orderName(fill.name),
    product: fill.product ?? '',
    description: fill.description ?? '',
    lines: saved.length ? saved.map(l => fromSaved(l, toShown)) : [blankLine()],
    mode: modeOf(saved),
    choices: { ...DEFAULT_CHOICES, ...c, horizon_shifts: c.horizon_shifts ?? oldHorizon ?? 1 },
    sample: isSample || !!c.sample,
  }
  if (form.sample) {
    form.lines = form.lines.map(l => ({ ...l, values: sampleLine(l.values, lang) }))
    form.name = sampleWord(form.name, 'name', lang)
    form.product = sampleWord(form.product, 'product', lang)
    form.description = sampleWord(form.description, 'description', lang)
  }
  return form
}

/** The request the plan screen sends for the lines it counts (`only`): the live answer, Save, and the simple screen
 * through the same function, so the two send the same body for the same order. */
export function planBody(form: Omit<PlanForm, 'choices'> & { choices: RunChoices, profileId: number, configurator: boolean, oneRun?: OneRun }, only: Line[], toStored: (value: number, unit: string) => number): RunBody {
  // While the order is still the sample, its words go in English in every language, so a saved sample reads the same
  // on an English page and in the hand-off file (the second review, Dec 23).
  const en = (text: string, key: 'name' | 'product' | 'description') => (form.sample ? sampleWord(text, key, 'en') : text)
  return {
    profile_id: form.profileId,
    name: en(form.name, 'name'),
    product: en(form.product, 'product'),
    description: en(form.description, 'description'),
    // Each line carries the page's own line number, so the backend's rows and messages name the line the person sees.
    lines: only.map(l => ({ ...(form.sample ? sampleLine(toSend(l, form.mode, toStored, form.configurator), 'en') : toSend(l, form.mode, toStored, form.configurator)), line_no: form.lines.indexOf(l) + 1 })),
    choices: { ...form.choices, sample: form.sample },
    one_run: form.oneRun,
  }
}
