// The settings' labels, notes and units in the page's language (the owner's D4, Dec 17: translated on the page).
// The words live in the locale files under "words"; the backend's words.py holds the same Spanish for the reports,
// and its test keeps the two equal. A setting the locale does not know (none today) shows the backend's own text.
import { i18n } from '@/i18n'

interface Entry { label: string, note?: string }

const { t, te } = i18n.global

function word(path: string, fallback: string): string {
  return te(path) ? t(path) : fallback
}

export const siteLabel = (key: string, entry: Entry) => word(`words.site.${key}.label`, entry.label)
export const siteNote = (key: string, entry: Entry) => (entry.note ? word(`words.site.${key}.note`, entry.note) : '')
export const fabricLabel = (key: string, entry: Entry) => word(`words.fabric.${key}.label`, entry.label)
export const fabricNote = (key: string, entry: Entry) => (entry.note ? word(`words.fabric.${key}.note`, entry.note) : '')

/** A unit as shown (after the metric switch), with its words in the page's language: "min/stack" reads "min/bulto". */
export function unitWord(shown: string): string {
  const key = shown.replace(/[/ ]/g, '_')
  return shown && te(`words.unit.${key}`) ? t(`words.unit.${key}`) : shown
}
