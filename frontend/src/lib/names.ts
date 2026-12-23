// The names the seed file ships inside its settings (site profiles and fabric types) read in the page's language
// while the stored name is still the shipped English one (Dec 23). Display only: the store, the order and every
// request keep the stored name, and a name a person typed stays as typed. backend/app/words.py NAMES holds the same
// Spanish for the reports (backend/tests/test_words.py keeps the two equal).
import { i18n } from '@/i18n'
import es from '@/locales/es.json'

const SPANISH: Record<string, string> = es.names
const STORED: Record<string, string> = Object.fromEntries(Object.entries(SPANISH).map(([en, s]) => [s, en]))

/** A site profile's or fabric type's name as the page shows it. A shipped name stays in English where a person gave
 * another name in the same list (`taken`) its Spanish name, so the two never read alike. */
export function shippedName(name: string, taken: readonly string[] = []): string {
  if (i18n.global.locale.value !== 'es' || !SPANISH[name] || taken.includes(SPANISH[name]))
    return name
  return SPANISH[name]
}

/** The stored name behind a shown one: a guide example written in Spanish names "Cuerpo", the store keeps "Body". */
export function storedName(name: string): string {
  return STORED[name] ?? name
}

/** An order's name as the name field shows it. Earlier versions stored a blank name as "Untitled order"
 * (backend/app/words.py UNTITLED); since Dec 23 a blank name is stored blank, so that shipped name reads blank again
 * and the saved result shows it in the page's language. A name a person typed, other than the shipped
 * "Untitled order", stays as typed. */
export function orderName(name: string | undefined): string {
  return name === 'Untitled order' ? '' : (name ?? '')
}
