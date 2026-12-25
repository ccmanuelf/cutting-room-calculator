// Display rounding, the same places the exports use (backend/app/exports.py, DECIMALS). Nothing is rounded in the
// calculation; only what is shown.
import { i18n } from '@/i18n'

export const DECIMALS: Record<string, number> = {
  'yd': 2,
  'm': 2,
  'in': 2,
  'cm': 2,
  'min': 2,
  'h': 2,
  'days': 2,
  '$': 2,
  '$/piece': 4,
  'pieces/week': 0,
  'plies/week': 0,
  'pieces/h': 0,
  'plies/h': 1,
  'share': 2,
  'count': 0,
  'people': 0,
  'pieces': 0,
}

export function number(value: number | null | undefined, places = 2): string {
  if (value === null || value === undefined || Number.isNaN(value))
    return '—'
  const locale = i18n.global.locale.value === 'es' ? 'es-MX' : 'en-US'
  return value.toLocaleString(locale, { minimumFractionDigits: places, maximumFractionDigits: places })
}

/** Rounded as a spreadsheet rounds: on the number's first 15 digits, halves away from zero. */
export function halfUp(value: number, places: number): number {
  const f = 10 ** places
  return Math.sign(value) * Math.round(Number((Math.abs(value) * f).toPrecision(15))) / f
}

/**
 * Two parts of a total, shown so they add up to the total as shown (the owner's Mac check, Dec 22: 6.49 + 0.49 read
 * 6.98 beside 6.99). Each part is rounded; when the two miss the rounded total by a hundredth, the part whose rounding
 * moved it furthest the other way takes it. Only what is shown changes. backend/app/exports.py shown_parts() is the
 * same rule for the reports.
 */
export function shownParts(total: number, a: number, b: number, places = 2): [number, number] {
  const ra = halfUp(a, places)
  const rb = halfUp(b, places)
  const gap = halfUp(halfUp(total, places) - ra - rb, places)
  const toA = gap > 0 ? a - ra >= b - rb : a - ra <= b - rb
  return [halfUp(ra + (gap && toA ? gap : 0), places), halfUp(rb + (gap && !toA ? gap : 0), places)]
}

/**
 * The labor and the marker paper where the two show beside the order's cost (the cost tile, the minutes table's labor
 * total, the reports' cost line), adding up to the cost as shown (the owner's Mac sweep, Dec 23: a large order's cost
 * line missed its total by a hundredth). backend/app/exports.py cost_parts() is the same for the reports.
 */
export function costParts(cost: { total: number, labor: number, marker: number }): [number, number] {
  return shownParts(cost.total, cost.labor, cost.marker)
}

/**
 * The cutting and support crews' hours as every place shows them, adding up to the crews' work hours as shown; with no
 * support crew the cutting crew's hours are the work hours. backend/app/exports.py crew_parts() is the same.
 */
export function crewParts(c: { work_hours: number, crew_hours: number, support_hours: number, support_crew: number }): [number, number] {
  return c.support_crew > 0 ? shownParts(c.work_hours, c.crew_hours, c.support_hours) : [c.crew_hours, 0]
}

// Unit names that are words, so they follow the language switch. Symbols (yd, m, min, h, $) stay as they are.
const UNIT_KEYS: Record<string, string> = {
  'pieces/week': 'piecesPerWeek',
  'plies/week': 'pliesPerWeek',
  'pieces/h': 'piecesPerHour',
  'plies/h': 'pliesPerHour',
  'days': 'days',
  'people': 'people',
  'pieces': 'pieces',
  '$/piece': 'perPiece',
  'plies': 'plies',
  'yd/piece': 'ydPerPiece',
  'm/piece': 'mPerPiece',
}

export function unitName(unit: string): string {
  const key = UNIT_KEYS[unit]
  return key ? i18n.global.t(`units.${key}`) : unit
}

/** A number never appears without its unit (conventions note, section 7). */
export function withUnit(value: number | null | undefined, unit: string): string {
  const shown = number(value, DECIMALS[unit] ?? 2)
  if (unit === '$')
    return `$${shown}`
  if (unit === '$/piece')
    return `$${shown} ${unitName(unit)}`
  // A count or a share is named by its row's label ("Spreads", "Share of one week").
  if (unit === 'count' || unit === 'share' || unit === '')
    return shown
  return `${shown} ${unitName(unit)}`
}

export function when(iso: string): string {
  const locale = i18n.global.locale.value === 'es' ? 'es-MX' : 'en-US'
  return new Date(iso).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' })
}

/** A setting as the calculation used it: every digit it has, never rounded (the Dec 17 review found 0.3627 shown as
 * 0.36), grouped the reader's way. Floating-point noise past 10 significant digits is dropped. A year (its unit is
 * "year") is a label, not a quantity, so it takes no thousands separator: 2027, never 2,027 (the owner's Mac recheck,
 * Dec 23). */
export function exactNumber(value: number, unit?: string): string {
  const clean = Number(value.toPrecision(10))
  if (unit === 'year')
    return String(clean)
  const digits = (String(clean).split('.')[1] ?? '').length
  return number(clean, Math.min(digits, 10))
}

/** Who saved something, in words: a person's name, or this computer in solo mode, or the public demo, or the starting
 * settings. The stored names "solo", "app:demo" and "seed" are the app's own, never shown as they are. */
export function savedBy(name: string): string {
  const t = i18n.global.t
  if (name === 'solo')
    return t('who.solo')
  if (name === 'app:demo')
    return t('who.demo')
  if (name === 'seed')
    return t('who.seed')
  // The one version that folded fabric types into one set of cutting values (Dec 23); no user name holds a colon.
  if (name === 'app:fold')
    return t('who.app')
  return t('who.by', { name })
}

/** The same, as a name alone: a table's "Run by" column. */
export function savedByName(name: string): string {
  const t = i18n.global.t
  return name === 'solo' ? t('who.soloName') : name === 'app:demo' ? t('who.demoName') : name === 'seed' ? t('who.seedName') : name === 'app:fold' ? t('who.appName') : name
}
