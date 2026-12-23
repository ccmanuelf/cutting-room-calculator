// The simple first screen (the owner's approval, Dec 23: "Looks perfect!!!"): one floor question, the pieces for each
// color, and when the order is due. Everything else comes from the style's marker and the site's settings, the same
// ones the full planner uses. This module turns the screen's few inputs into the plan screen's own fill, and the
// request into the one the plan screen sends for that fill (lib/order.ts formFromFill and planBody), so the simple
// answer and the planner's answer come from the same request. Nothing here calculates a figure.
import type { OrderLine, Result, RunBody } from '@/api'
import type { FillInputs } from '@/lib/order'
import { DEFAULT_CHOICES, formFromFill, planBody } from '@/lib/order'
import { orderName } from '@/lib/names'
import { sampleWord } from '@/lib/sample'

/** The marker data a style carries: one known marker, as engineering saved it in the full planner. */
export interface StyleMarker {
  item: string
  fabric_type: string
  pieces_per_marker: number
  marker_length_yd: number
  perimeter_in: number
  drill_holes: number
  panels: number
}

export interface Style {
  /** The sample's style, or a saved order's (its result number). */
  source: 'sample' | number
  /** What the style is called: the order's product or style, or else its name; blank when the order had neither. */
  name: string
  marker: StyleMarker
  /** The sample's own name, product and description (in English, as the request carries them). */
  about?: { name: string, product: string, description: string }
}

export const SIZE_KEYS = ['s', 'm', 'l', 'xl', 'xxl'] as const
export type SizeKey = typeof SIZE_KEYS[number]

/** One color of the order: a total, or the total split by size (the sizes add up into the style's one marker). */
export interface SimpleRow {
  id: number
  color: string
  total: string
  split: boolean
  sizes: Partial<Record<SizeKey, string>>
}

export interface SimpleOrder {
  style: Style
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

/** A row as an order line of the plan screen: the style's marker, the row's color and its pieces. A row with nothing
 * in it is a blank line there too, and a row that is not complete is a line the planner also leaves out. */
export function orderLine(style: Style, row: SimpleRow): Partial<OrderLine> {
  const q = rowCount(row)
  const color = row.color.trim()
  if (!color && 'blank' in q)
    return {}
  return { ...style.marker, ...(color ? { color } : {}), ...('n' in q ? { quantity: q.n } : {}) }
}

/** The order as the plan screen's fill: what "Open the full planner" opens, and what the request is built from. */
export function simpleFill(order: SimpleOrder, profileId: number): FillInputs & { profile_id: number } {
  const about = order.sample && order.style.about
    ? order.style.about
    : { name: '', product: order.style.name, description: '' }
  return {
    profile_id: profileId,
    ...about,
    lines: order.rows.map(row => orderLine(order.style, row)),
    choices: { ...DEFAULT_CHOICES, horizon_shifts: order.horizon, sample: order.sample },
  }
}

const same = (value: number) => value

/** The request for the simple answer: the plan screen's own request for the same fill and the same complete lines
 * (lib/order.ts planBody), in stored units whatever the page shows. Null while no row is complete. */
export function simpleBody(order: SimpleOrder, profileId: number, lang: string): RunBody | null {
  const { counted } = readOrder(order.rows)
  if (!counted.length)
    return null
  const form = formFromFill(simpleFill(order, profileId), same, lang)
  return planBody({ ...form, profileId, configurator: false }, counted.map(i => form.lines[i]), same)
}

// ------------------------------------------------------------------ styles

/** One known marker's data from a saved line, or null for a line that has none (an estimate line, or a line that
 * leaves its length to another line of a shared marker). */
export function markerOf(line: Partial<OrderLine>): StyleMarker | null {
  const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : null)
  const item = typeof line.item === 'string' ? line.item.trim() : ''
  const fabric = typeof line.fabric_type === 'string' ? line.fabric_type : ''
  const perMarker = num(line.pieces_per_marker)
  const length = num(line.marker_length_yd)
  const perimeter = num(line.perimeter_in)
  if (!item || !fabric || !perMarker || !length || !perimeter || num(line.yd_per_piece) !== null)
    return null
  return { item, fabric_type: fabric, pieces_per_marker: perMarker, marker_length_yd: length, perimeter_in: perimeter,
    drill_holes: num(line.drill_holes) ?? 0, panels: num(line.panels) ?? 1 }
}

export const markerKey = (m: StyleMarker) => JSON.stringify([m.item, m.fabric_type, m.pieces_per_marker,
  m.marker_length_yd, m.perimeter_in, m.drill_holes, m.panels])

/** A saved order as a style, when every line it counted shares one known marker. */
export function styleOf(result: Pick<Result, 'id' | 'name' | 'inputs'>): Style | null {
  const lines = result.inputs?.lines ?? []
  const markers = lines.map(markerOf)
  if (!markers.length || markers.some(m => m === null))
    return null
  const keys = new Set(markers.map(m => markerKey(m!)))
  if (keys.size !== 1 || result.id === null)
    return null
  return { source: result.id, name: (result.inputs.product ?? '').trim() || orderName(result.name).trim(), marker: markers[0]! }
}

/** The styles to pick from: the sample's first, then each saved order's, newest first, each marker once. */
export function styleList(sample: Style, results: Pick<Result, 'id' | 'name' | 'inputs'>[]): Style[] {
  const seen = new Set([markerKey(sample.marker)])
  const out = [sample]
  for (const r of [...results].sort((a, b) => Number(b.id) - Number(a.id))) {
    const style = styleOf(r)
    if (!style || seen.has(markerKey(style.marker)))
      continue
    seen.add(markerKey(style.marker))
    out.push(style)
  }
  return out
}

/** A style's name as the page shows it: the sample's in the page's language, a saved order's as typed, or its number. */
export function styleName(style: Style, lang: string, unnamed: (n: number) => string): string {
  if (style.source === 'sample')
    return sampleWord(style.name, 'product', lang)
  return style.name || unnamed(style.source)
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
