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
 * 0.36), grouped the reader's way. Floating-point noise past 10 significant digits is dropped. */
export function exactNumber(value: number): string {
  const clean = Number(value.toPrecision(10))
  const digits = (String(clean).split('.')[1] ?? '').length
  return number(clean, Math.min(digits, 10))
}

/** Who saved something, in words: a person's name, or this computer in solo mode, or the starting settings. The
 * stored names "solo" and "seed" are the app's own, never shown as they are. */
export function savedBy(name: string): string {
  const t = i18n.global.t
  if (name === 'solo')
    return t('who.solo')
  if (name === 'seed')
    return t('who.seed')
  return t('who.by', { name })
}

/** The same, as a name alone: a table's "Run by" column. */
export function savedByName(name: string): string {
  const t = i18n.global.t
  return name === 'solo' ? t('who.soloName') : name === 'seed' ? t('who.seedName') : name
}
