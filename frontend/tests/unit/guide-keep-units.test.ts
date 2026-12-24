import { describe, expect, it } from 'vitest'
import enGuide from '@/guide/en.md?raw'
import esGuide from '@/guide/es.md?raw'
import { keepUnits, parseGuide } from '@/guide/parse'

// The guide's example boxes draw each number with its unit on one line (keepUnits); the text itself must not change,
// because it is the tested text (backend/tests/test_guide.py).

describe('keepUnits', () => {
  it('keeps a number with the word right after it', () => {
    expect(keepUnits('660.3 yd, 5 rollos')).toEqual([
      { text: '660.3 yd,', keep: true },
      { text: ' ', keep: false },
      { text: '5 rollos', keep: true },
    ])
    expect(keepUnits('3 × 25')).toEqual([{ text: '3 ×', keep: true }, { text: ' 25', keep: false }])
    expect(keepUnits('4 800 pieces')).toEqual([{ text: '4 800 pieces', keep: true }])
    expect(keepUnits('Línea 1, Artículo')).toEqual([{ text: 'Línea ', keep: false }, { text: '1, Artículo', keep: true }])
    expect(keepUnits('10 %')).toEqual([{ text: '10 %', keep: true }])
  })

  it('leaves text with no number, or a number last, as it is', () => {
    expect(keepUnits('Marino')).toEqual([{ text: 'Marino', keep: false }])
    expect(keepUnits('48846')).toEqual([{ text: '48846', keep: false }])
    expect(keepUnits('Producto M1 de prueba')).toEqual([{ text: 'Producto M1 de prueba', keep: false }])
  })

  for (const [lang, text] of [['en', enGuide], ['es', esGuide]]) {
    it(`joins back to every label and value of the ${lang} guide's boxes exactly`, () => {
      const cells = parseGuide(text).flatMap(b => b.kind === 'example' || b.kind === 'quick' ? [...b.inputs, ...b.expects].flat() : [])
      expect(cells.length).toBeGreaterThan(20)
      for (const cell of cells)
        expect(keepUnits(cell).map(p => p.text).join('')).toBe(cell)
    })
  }
})
