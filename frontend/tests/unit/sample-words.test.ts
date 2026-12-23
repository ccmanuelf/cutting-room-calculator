import { describe, expect, it } from 'vitest'
import { sampleLine, sampleWord } from '@/lib/sample'

// The sample's own words show in the page's language and go to the backend in English, so a saved sample reads the
// same in either language (the second review, Dec 23: the Spanish page sent "Sudadera / Jaspeado").
describe('the sample order\'s words', () => {
  it('show in the page\'s language', () => {
    expect(sampleLine({ item: 'Sweatshirt', color: 'Heather', size: '' }, 'es')).toEqual({ item: 'Sudadera', color: 'Jaspeado', size: '' })
    expect(sampleWord('Sample order', 'name', 'es')).toBe('Orden de muestra')
  })

  it('go to the backend in English from either language', () => {
    expect(sampleLine({ item: 'Sudadera', color: 'Jaspeado' }, 'en')).toEqual({ item: 'Sweatshirt', color: 'Heather' })
    expect(sampleLine({ item: 'Sweatshirt', color: 'Heather' }, 'en')).toEqual({ item: 'Sweatshirt', color: 'Heather' })
    expect(sampleWord('Sudadera de cuello redondo, estilo S-100', 'product', 'en')).toBe('Crew-neck sweatshirt, style S-100')
  })

  it('leave any other word as typed', () => {
    expect(sampleLine({ item: 'Polo', color: 'Navy' }, 'es')).toEqual({ item: 'Polo', color: 'Navy' })
    expect(sampleWord('Sudadera', 'color', 'en')).toBe('Sudadera')
  })
})
