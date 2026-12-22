import { afterEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import { fabricLabel, siteLabel, siteNote, unitWord } from '@/lib/settingWords'

// The settings read in the page's language (the owner's D4, Dec 17). The backend's test_words.py keeps these words
// equal to the Spanish in the reports.
describe('setting words', () => {
  afterEach(() => {
    i18n.global.locale.value = 'en'
  })

  const crew = { label: 'Support crew', note: 'Bundles, numbers, racks and tickets the stacks.' }

  it('shows the backend label in English and the Spanish one in Spanish', () => {
    expect(siteLabel('support_crew', crew)).toBe('Support crew')
    i18n.global.locale.value = 'es'
    expect(siteLabel('support_crew', crew)).toBe('Cuadrilla de apoyo')
    expect(siteNote('support_crew', crew)).toMatch(/^Hace los bultos/)
    expect(fabricLabel('max_plies', { label: 'Maximum plies' })).toBe('Máximo de capas')
  })

  it('keeps an unknown setting as the backend wrote it, and a setting with no note with none', () => {
    i18n.global.locale.value = 'es'
    expect(siteLabel('a_new_one', { label: 'A new one' })).toBe('A new one')
    expect(siteNote('drill_min_per_hole', { label: 'Drill hole', note: '' })).toBe('')
  })

  it('reads unit words in Spanish and leaves symbols alone', () => {
    i18n.global.locale.value = 'es'
    expect(unitWord('min/stack')).toBe('min/bulto')
    expect(unitWord('people')).toBe('personas')
    expect(unitWord('m/piece')).toBe('m/pieza')
    expect(unitWord('min/yd')).toBe('min/yd')
    expect(unitWord('')).toBe('')
  })
})
