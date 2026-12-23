// The sample order's own words (its item, color, name, product and description) in the page's language (Dec 23).
// Display only: while the order is still the sample, the request carries the English, so a saved run of the sample
// reads the same on an English page, in its reports and in the hand-off file; the backend shows it in Spanish on the
// Spanish page (backend/app/words.py sample_word). backend/tests/test_words.py keeps these words equal to the backend's.
import en from '@/locales/en.json'
import es from '@/locales/es.json'

export type SampleKey = 'item' | 'color' | 'name' | 'product' | 'description'
const WORDS: Record<'en' | 'es', Record<SampleKey, string>> = { en: en.cut.sample, es: es.cut.sample }

/** One of the sample's words in `lang`, from the same word in any language; any other text as it is. */
export function sampleWord(text: string, key: SampleKey, lang: string): string {
  const known = Object.values(WORDS).some(words => words[key] === text)
  return known ? WORDS[lang === 'es' ? 'es' : 'en'][key] : text
}

/** An order line's item and color in `lang` when they are the sample's. */
export function sampleLine<T extends Record<string, unknown>>(values: T, lang: string): T {
  const out: Record<string, unknown> = { ...values }
  for (const key of ['item', 'color'] as const) {
    if (typeof out[key] === 'string')
      out[key] = sampleWord(out[key] as string, key, lang)
  }
  return out as T
}
