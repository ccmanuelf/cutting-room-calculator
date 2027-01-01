// The simple first screen (the owner's approval, Dec 23: "Looks perfect!!!"): one floor question, what is being cut
// (the marker's length, the garments one marker holds and the fabric's name as typed), the pieces for each color, and
// when the order is due.
// Everything else comes from the sample's marker line and the site's settings, the same ones the full planner uses.
// The app lists no styles: it is generic, for whatever the person plans to cut (the owner, Dec 23). This module turns
// the screen's few inputs into the plan screen's own fill, and the request into the one the plan screen sends for that
// fill (lib/order.ts formFromFill and planBody), so the simple answer and the planner's answer come from the same
// request. Nothing here calculates a figure.
import type { OrderLine, Result, RunBody, SampleOrder } from '@/api'
import type { FillInputs, Problem } from '@/lib/order'
import type { System } from '@/lib/units'
import en from '@/locales/en.json'
import es from '@/locales/es.json'
import { blankLine, checkLine, DEFAULT_CHOICES, formFromFill, planBody, readNumber } from '@/lib/order'
import { fromShown, toShown } from '@/lib/units'

/** The parts of the sample's marker line the simple screen does not ask: they go on every color's line as they are. */
export interface BaseLine {
  item: string
  fabric_type: string
  pieces_per_marker: number
  marker_length_yd: number
  perimeter_in: number
  drill_holes: number
  panels: number
}

/** The sample's own name, product and description (in English, as the request carries them). */
export interface SampleAbout { name: string, product: string, description: string }

/** What is being cut: the marker's length as typed, in the page's units (yd, or m under the metric switch), and the
 * garments one marker holds. Both go on every color's line, as its marker length and its pieces per marker. */
export interface CutMarker { length: string, perMarker: string }

/** The item word an order of one's own sends: a generic garment, in the page's language. The sample keeps its own. */
export const OWN_ITEM: Record<'en' | 'es', string> = { en: en.simple.item, es: es.simple.item }
export const ownItem = (lang: string) => OWN_ITEM[lang === 'es' ? 'es' : 'en']

/** The sample's marker line and its words, as the backend gives them (backend/app/sample.py). */
export function sampleBase(sample: SampleOrder): { base: BaseLine, about: SampleAbout } {
  const l = sample.lines[0]!
  return {
    base: { item: String(l.item), fabric_type: String(l.fabric_type), pieces_per_marker: Number(l.pieces_per_marker),
      marker_length_yd: Number(l.marker_length_yd), perimeter_in: Number(l.perimeter_in), drill_holes: Number(l.drill_holes ?? 0),
      panels: Number(l.panels ?? 1) },
    about: { name: sample.name, product: sample.product, description: sample.description },
  }
}

/** The sample's marker as the fields show it in `system`: the length as the planner's marker-length field shows a
 * stored length (lib/order.ts fromSaved). */
export function sampleMarker(base: BaseLine, system: System): CutMarker {
  return { length: String(Number((toShown(base.marker_length_yd, 'yd', system) as number).toFixed(6))), perMarker: String(base.pieces_per_marker) }
}

/** A typed length, from one system to the other, the way the planner converts its fields when the switch moves: yd
 * (the marker) by default, or in (the cut perimeter). */
export function convertLength(text: string, from: System, to: System, unit: 'yd' | 'in' = 'yd'): string {
  const v = readNumber(text)
  if (v === null || Number.isNaN(v))
    return text
  return String(Number((toShown(fromShown(v, unit, from) as number, unit, to) as number).toFixed(6)))
}

/** The cut details of one garment: its cut perimeter as typed, in the page's units (in, or cm under the metric
 * switch), its panels and its drill holes. They start as the sample line's and are shown, and can be changed, on the
 * answer card (the owner's pick, Jan 1 2027: "Show and edit"); they go on every color's line, as the planner's
 * perimeter per piece, panels and drill holes. */
export interface CutDetails { perimeter: string, panels: string, drill: string }
export type DetailKey = keyof CutDetails
/** Each detail's field on the planner's order line. */
export const DETAIL_FIELD = { perimeter: 'perimeter_in', panels: 'panels', drill: 'drill_holes' } as const

/** The sample's cut details as the fields show them in `system`, the way the planner's fields show a stored value. */
export function sampleDetails(base: BaseLine, system: System): CutDetails {
  return { perimeter: String(Number((toShown(base.perimeter_in, 'in', system) as number).toFixed(6))), panels: String(base.panels), drill: String(base.drill_holes) }
}

/** The cut details as the planner's fields hold them once "Open the full planner" fills them: a readable number is
 * rounded to 6 decimals in the page's units, as plannerMarker does for the marker; anything else stays as typed. */
export function plannerDetails(details: CutDetails, system: System): CutDetails {
  const shown = (text: string, roundTrip: (v: number) => number) => {
    const v = readNumber(text)
    return v === null || Number.isNaN(v) ? text : String(Number(roundTrip(v).toFixed(6)))
  }
  return {
    perimeter: shown(details.perimeter, v => toShown(fromShown(v, 'in', system) as number, 'in', system) as number),
    panels: shown(details.panels, v => v),
    drill: shown(details.drill, v => v),
  }
}

/** What is wrong with the cut details, if anything: the plan screen's own checks for its perimeter, panels and drill
 * holes fields (lib/order.ts checkLine), on the details as the planner would hold them, so a blank perimeter, a value
 * that is not a number, a negative one, panels or holes that are not whole, a perimeter of 0 or panels under 1 leave
 * the answer out exactly where the planner's would. Blank panels or drill holes are fine there (1 and 0). */
export function detailProblems(details: CutDetails, system: System): Partial<Record<DetailKey, Problem>> {
  const held = plannerDetails(details, system)
  const line = blankLine({ perimeter_in: held.perimeter, panels: held.panels, drill_holes: held.drill })
  const bad = checkLine(line, 'known', [line])
  const out: Partial<Record<DetailKey, Problem>> = {}
  for (const key of ['perimeter', 'panels', 'drill'] as const) {
    const problem = bad[DETAIL_FIELD[key]]
    if (problem)
      out[key] = problem
  }
  return out
}

/** The cut details for an order line, in stored units (in). A blank panels or drill holes field is left out, as the
 * planner leaves it out, so the backend's defaults apply (1 and 0). A value the checks turn down goes as typed, so the
 * planner, opened on it, shows it and turns it down too. */
export function detailsLine(details: CutDetails, system: System): Partial<OrderLine> {
  const held = plannerDetails(details, system)
  const bad = detailProblems(details, system)
  const out: Record<string, unknown> = {}
  for (const key of ['perimeter', 'panels', 'drill'] as const) {
    const text = held[key].trim()
    if (text === '')
      continue
    if (bad[key]) {
      out[DETAIL_FIELD[key]] = text
      continue
    }
    const v = readNumber(text) as number
    out[DETAIL_FIELD[key]] = key === 'perimeter' ? fromShown(v, 'in', system) as number : v
  }
  return out as Partial<OrderLine>
}

export type MarkerKey = 'length' | 'perMarker'

/** What is wrong with the fabric's name, if anything: the plan screen's own check for its fabric field (lib/order.ts
 * checkLine), so a blank name, or one of spaces only, leaves the answer out with the planner's word. The name is a
 * label on the order (the owner, Dec 23: "Fabric type, yes but never as a list"): it never changes a figure. */
export function fabricProblem(fabric: string): Problem | undefined {
  const line = blankLine({ fabric_type: fabric })
  return checkLine(line, 'known', [line]).fabric_type
}

/** The marker as the planner's marker fields show it once "Open the full planner" fills them (lib/order.ts
 * fromSaved): a readable number is rounded to 6 decimals in the page's units, as the planner rounds a length it is
 * given (a typed 8.1234567 yd reads 8.123457 there); anything else stays as typed, for the checks to name. The simple
 * screen sends what the planner would send, so it reads the marker this way too (review finding, Dec 23). */
export function plannerMarker(marker: CutMarker, system: System): CutMarker {
  const shown = (text: string, roundTrip: (v: number) => number) => {
    const v = readNumber(text)
    return v === null || Number.isNaN(v) ? text : String(Number(roundTrip(v).toFixed(6)))
  }
  return {
    length: shown(marker.length, v => toShown(fromShown(v, 'yd', system) as number, 'yd', system) as number),
    perMarker: shown(marker.perMarker, v => v),
  }
}

/** What is wrong with the two marker fields, if anything: the plan screen's own checks for its marker-length and
 * pieces-per-marker fields (lib/order.ts checkLine), on the marker as the planner would hold it (plannerMarker), so a
 * blank, 0, negative or unreadable value, or garments per marker that are not a whole number, leave the answer out
 * exactly where the planner's would. */
export function markerProblems(marker: CutMarker, system: System): Partial<Record<MarkerKey, Problem>> {
  const held = plannerMarker(marker, system)
  const line = blankLine({ marker_length_yd: held.length, pieces_per_marker: held.perMarker })
  const bad = checkLine(line, 'known', [line])
  const out: Partial<Record<MarkerKey, Problem>> = {}
  if (bad.marker_length_yd)
    out.length = bad.marker_length_yd
  if (bad.pieces_per_marker)
    out.perMarker = bad.pieces_per_marker
  return out
}

/** The marker in stored units (yd), as the planner holds it, or null while a field has a problem. */
export function markerStored(marker: CutMarker, system: System): { marker_length_yd: number, pieces_per_marker: number } | null {
  if (Object.keys(markerProblems(marker, system)).length)
    return null
  const held = plannerMarker(marker, system)
  return { marker_length_yd: fromShown(readNumber(held.length) as number, 'yd', system) as number, pieces_per_marker: readNumber(held.perMarker) as number }
}

export const SIZE_KEYS = ['s', 'm', 'l', 'xl', 'xxl'] as const
export type SizeKey = typeof SIZE_KEYS[number]

/** One color of the order: a total, or the total split by size (the sizes add up into the order's one marker). */
export interface SimpleRow {
  id: number
  color: string
  total: string
  split: boolean
  sizes: Partial<Record<SizeKey, string>>
}

export interface SimpleOrder {
  base: BaseLine
  about: SampleAbout
  marker: CutMarker
  /** The fabric's name as typed, on every color's line; while the order is the sample, the sample's own. */
  fabric: string
  /** The cut details as typed, on every color's line; they start as the sample's. */
  details: CutDetails
  rows: SimpleRow[]
  /** When the order is due, in cutting shifts: 1 (today) to 5 (in 5 days), one cutting shift a day. */
  horizon: number
  /** The sample as it loaded, untouched: it keeps its own published maximum plies (backend/app/sample.py). */
  sample: boolean
}

export type Count = { n: number } | { blank: true } | { bad: 'needWhole' }

/** A count as typed: digits, with commas or spaces between groups. */
export function parseCount(raw: string | undefined): Count {
  const s = String(raw ?? '').replace(/[,\s]/g, '')
  if (s === '')
    return { blank: true }
  if (!/^\d+$/.test(s))
    return { bad: 'needWhole' }
  return { n: Number(s) }
}

export function sizesTyped(row: SimpleRow): boolean {
  return SIZE_KEYS.some(k => String(row.sizes[k] ?? '').trim() !== '')
}

/** The row's pieces: its total, or the sum of its sizes once any size is typed. */
export function rowCount(row: SimpleRow): Count {
  if (!row.split || !sizesTyped(row))
    return parseCount(row.total)
  let sum = 0
  for (const k of SIZE_KEYS) {
    const p = parseCount(row.sizes[k])
    if ('bad' in p)
      return p
    if ('n' in p)
      sum += p.n
  }
  return { n: sum }
}

export type RowProblem = 'needColor' | 'needWhole'

export interface Reading {
  /** The rows the answer counts, by their place in the order (0-based). */
  counted: number[]
  /** Rows with something in them that the answer leaves out until they are complete, numbered as the page shows them. */
  skipped: number[]
  problems: Record<number, RowProblem>
}

/** Which rows count. A row with nothing in it is simply not filled in yet; one with a color or pieces but not both
 * (or pieces that are not a whole number, or 0) waits, and the answer says "at least" until it is complete. */
export function readOrder(rows: SimpleRow[]): Reading {
  const out: Reading = { counted: [], skipped: [], problems: {} }
  rows.forEach((row, i) => {
    const q = rowCount(row)
    const color = row.color.trim()
    if ('bad' in q) {
      out.problems[row.id] = q.bad
      out.skipped.push(i + 1)
    }
    else if ('blank' in q || q.n === 0) {
      if (color || !('blank' in q))
        out.skipped.push(i + 1)
    }
    else if (!color) {
      out.problems[row.id] = 'needColor'
      out.skipped.push(i + 1)
    }
    else {
      out.counted.push(i)
    }
  })
  return out
}

/** A row as an order line of the plan screen: this order's marker, fabric, item and cut details, the row's color and
 * its pieces. A row with nothing in it is a blank line there too, and a row that is not complete is a line
 * the planner also leaves out. */
export function orderLine(order: SimpleOrder, row: SimpleRow, lang: string, system: System): Partial<OrderLine> {
  const q = rowCount(row)
  const color = row.color.trim()
  if (!color && 'blank' in q)
    return {}
  const b = order.base
  const fabric = order.sample ? b.fabric_type : order.fabric.trim()
  return {
    item: order.sample ? b.item : ownItem(lang),
    ...(fabric ? { fabric_type: fabric } : {}),
    ...detailsLine(order.details, system),
    ...(markerStored(order.marker, system) ?? {}),
    ...(color ? { color } : {}),
    ...('n' in q ? { quantity: q.n } : {}),
  }
}

/** The order as the plan screen's fill, in stored units: what "Open the full planner" opens, and what the request is
 * built from. An order of one's own carries no name, product or description; the sample carries its own. */
export function simpleFill(order: SimpleOrder, profileId: number, lang: string, system: System): FillInputs & { profile_id: number } {
  const about = order.sample ? order.about : { name: '', product: '', description: '' }
  return {
    profile_id: profileId,
    ...about,
    lines: order.rows.map(row => orderLine(order, row, lang, system)),
    choices: { ...DEFAULT_CHOICES, horizon_shifts: order.horizon, sample: order.sample },
  }
}

/** The request for the simple answer: the plan screen's own request (lib/order.ts planBody) for the form "Open the full
 * planner" opens (formFromFill of the same fill, shown in the page's units), for the same complete lines. Null while
 * the marker or the fabric's name has a problem or no row is complete. */
export function simpleBody(order: SimpleOrder, profileId: number, lang: string, system: System): RunBody | null {
  const { counted } = readOrder(order.rows)
  if (!counted.length || Object.keys(markerProblems(order.marker, system)).length || Object.keys(detailProblems(order.details, system)).length
    || (!order.sample && fabricProblem(order.fabric)))
    return null
  const form = formFromFill(simpleFill(order, profileId, lang, system), (v, u) => toShown(v, u, system) as number, lang)
  return planBody({ ...form, profileId, configurator: false }, counted.map(i => form.lines[i]!), (v, u) => fromShown(v, u, system) as number)
}

// ------------------------------------------------------------------ the answer, read from the response

/** The figures the simple answer shows, picked from the backend's response; none is calculated here. */
export function answerFigures(view: Result) {
  const o = view.output
  const plies = new Set<number>(o.spreads.map((s: { plies: number }) => s.plies))
  return {
    hours: o.capacity.cutting_hours as number,
    shifts: o.capacity.shifts as number,
    shiftHours: o.capacity.shift_hours as number,
    pastHours: o.capacity.past_horizon_hours as number,
    extraShifts: o.capacity.extra_shifts as number,
    bottleneck: o.capacity.bottleneck as string,
    spreads: o.counts.spreads as number,
    plies: o.counts.plies as number,
    /** Plies per spread when every spread has the same number, else null. */
    pliesPerSpread: plies.size === 1 ? [...plies][0]! : null,
    fabricYd: o.bom.fabric_yd as number,
    rolls: o.bom.rolls as number,
    piecesCut: o.order.pieces_cut as number,
    over: o.order.over as number,
  }
}

// ------------------------------------------------------------------ the last order, kept in this browser

/** What the simple screen keeps in this browser for a person's next visit: the order as they left it, with the units
 * its marker length was typed in. */
export interface KeptOrder {
  system: System
  marker: CutMarker
  /** The fabric's name as typed. An order kept before the screen asked it carries none: it sent the sample's. */
  fabric?: string
  /** The cut details as typed, in `system`. An order kept before the card showed them carries none: it sent the
   * sample's. */
  details?: CutDetails
  rows: Omit<SimpleRow, 'id'>[]
  horizon: number
  sample: boolean
}

const KEPT_TEXT = 200
const KEPT_ROWS = 50

function keptDetails(raw: unknown): boolean {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw))
    return false
  const d = raw as Record<string, unknown>
  return (['perimeter', 'panels', 'drill'] as const).every(k => typeof d[k] === 'string' && (d[k] as string).length <= KEPT_TEXT)
}

/** A kept order read back, or null when what the browser holds is not one (another version's shape, a value edited by
 * hand): the visit then opens on the sample. */
export function keptOrder(raw: unknown): KeptOrder | null {
  if (!raw || typeof raw !== 'object')
    return null
  const o = raw as Record<string, unknown>
  const text = (v: unknown): v is string => typeof v === 'string' && v.length <= KEPT_TEXT
  const marker = o.marker as Record<string, unknown> | undefined
  if ((o.system !== 'imperial' && o.system !== 'metric') || typeof o.sample !== 'boolean'
    || typeof o.horizon !== 'number' || !Number.isInteger(o.horizon) || o.horizon < 1 || o.horizon > 5
    || !marker || typeof marker !== 'object' || !text(marker.length) || !text(marker.perMarker)
    || (o.fabric !== undefined && !text(o.fabric))
    || (o.details !== undefined && !keptDetails(o.details))
    || !Array.isArray(o.rows) || o.rows.length < 1 || o.rows.length > KEPT_ROWS)
    return null
  const rows: Omit<SimpleRow, 'id'>[] = []
  for (const r of o.rows as unknown[]) {
    if (!r || typeof r !== 'object')
      return null
    const row = r as Record<string, unknown>
    const sizes = row.sizes as Record<string, unknown> | undefined
    if (!text(row.color) || !text(row.total) || typeof row.split !== 'boolean' || !sizes || typeof sizes !== 'object'
      || Array.isArray(sizes) || Object.entries(sizes).some(([k, v]) => !(SIZE_KEYS as readonly string[]).includes(k) || !text(v)))
      return null
    rows.push({ color: row.color, total: row.total, split: row.split, sizes: { ...sizes } as Partial<Record<SizeKey, string>> })
  }
  const details = o.details as CutDetails | undefined
  return { system: o.system, marker: { length: marker.length, perMarker: marker.perMarker }, ...(o.fabric !== undefined ? { fabric: o.fabric as string } : {}),
    ...(details ? { details: { perimeter: details.perimeter, panels: details.panels, drill: details.drill } } : {}), rows, horizon: o.horizon, sample: o.sample }
}
