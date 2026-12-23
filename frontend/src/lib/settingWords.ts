// The settings' labels, notes and units in the page's language (the owner's D4, Dec 17: translated on the page).
// The words live in the locale files under "words"; the backend's words.py holds the same Spanish for the reports,
// and its test keeps the two equal. A setting the locale does not know (none in the seed file, as test_words.py
// checks) shows the backend's own text.
import type { SettingUsed } from '@/api'
import { i18n } from '@/i18n'
import { exactNumber } from '@/lib/format'
import { shownUnit, toShown, units } from '@/lib/units'

interface Entry { label: string, note?: string }

const { t, te } = i18n.global

function word(path: string, fallback: string): string {
  return te(path) ? t(path) : fallback
}

export const siteLabel = (key: string, entry: Entry) => word(`words.site.${key}.label`, entry.label)
export const siteNote = (key: string, entry: Entry) => (entry.note ? word(`words.site.${key}.note`, entry.note) : '')
export const fabricLabel = (key: string, entry: Entry) => word(`words.fabric.${key}.label`, entry.label)

/** A unit as shown (after the metric switch), with its words in the page's language: "min/stack" reads "min/bulto". */
export function unitWord(shown: string): string {
  const key = shown.replace(/[/ ]/g, '_')
  return shown && te(`words.unit.${key}`) ? t(`words.unit.${key}`) : shown
}

/** A setting as a run used it, in the page's units and words: exact, never rounded (the Dec 17 review found 0.3627
 * shown as 0.36); on or off for a switch; "not set" for a blank. The settings list and the simple screen read it. */
export function settingShown(s: Pick<SettingUsed, 'value' | 'unit' | 'kind'>): string {
  if (typeof s.value === 'boolean' || s.kind === 'bool')
    return s.value ? t('cut.on') : t('cut.off')
  if (s.value === null || s.value === undefined)
    return t('cut.settings.notSet')
  const unit = shownUnit(s.unit, units.value)
  const text = exactNumber(toShown(Number(s.value), s.unit, units.value) as number, s.unit)
  if (unit.startsWith('$/'))
    return `$${text}${unit.slice(1)}`
  return `${text} ${unit === 'count' ? '' : unitWord(unit)}`.trim()
}
