import type { BaseLine, SampleAbout } from '@/lib/simple'
import { describe, expect, it } from 'vitest'
import enGuide from '@/guide/en.md?raw'
import esGuide from '@/guide/es.md?raw'
import { parseGuide } from '@/guide/parse'
import en from '@/locales/en.json'
import es from '@/locales/es.json'
import { sampleDetails, simpleBody } from '@/lib/simple'

// The guide's quick-answer example, read from the guide's own text, becomes the request the quick answer sends
// (lib/simple.ts). backend/tests/test_guide_quick.py sends this same request and checks the guide's figures against
// the calculator's; the browser test simple.spec.ts types the example on the real screen. Changing the guide's
// inputs, or how the screen builds its request, fails here.

const BASE: BaseLine = { item: 'Sweatshirt', fabric_type: 'Body', pieces_per_marker: 8, marker_length_yd: 8.749, perimeter_in: 120, drill_holes: 0, panels: 1 }
const ABOUT: SampleAbout = { name: 'Sample order', product: 'Crew-neck sweatshirt, style S-100', description: 'Made-up product for the published sample order' }

describe.each([['en', enGuide, en], ['es', esGuide, es]] as const)('the guide\'s quick example (%s)', (lang, guide, words) => {
  const quick = parseGuide(guide).filter(b => b.kind === 'quick')
  const s = words.simple
  const input = (label: string) => quick[0]!.inputs.find(([l]) => l === label)?.[1]

  it('is one example, with the inputs the screen asks for', () => {
    expect(quick).toHaveLength(1)
    expect(quick[0]!.inputs.map(([l]) => l)).toEqual([s.markerLength, s.perMarker, s.fabricName, s.color, s.pieces, s.dueHead])
    expect(quick[0]!.expects.map(([l]) => l)).toEqual([s.label, s.tSpreads, s.fabric, s.cut])
  })

  it('names a fabric other than the sample\'s (test_guide_quick.py checks it gives the figures the sample\'s does)', () => {
    expect(input(s.fabricName)).toBeTruthy()
    expect([en.cut.sample.fabric_type, es.cut.sample.fabric_type]).not.toContain(input(s.fabricName))
  })

  it('becomes the request backend/tests/test_guide_quick.py sends', () => {
    const length = input(s.markerLength)!
    expect(length).toMatch(/ yd$/)
    const marker = { length: length.replace(/ yd$/, ''), perMarker: input(s.perMarker)! }
    const horizon = Object.values(s.due).indexOf(input(s.dueHead)!) + 1
    const body = simpleBody({ base: BASE, about: ABOUT, marker, fabric: input(s.fabricName)!, details: sampleDetails(BASE, 'imperial'), rows: [{ id: 1, color: input(s.color)!, total: input(s.pieces)!, split: false, sizes: {} }], horizon, sample: false }, 1, lang, 'imperial')
    expect(body).toEqual({
      profile_id: 1,
      name: '',
      product: '',
      description: '',
      lines: [{ item: s.item, fabric_type: input(s.fabricName), pieces_per_marker: 8, marker_length_yd: 8.749, perimeter_in: 120, drill_holes: 0, panels: 1, color: input(s.color), quantity: 600, line_no: 1 }],
      choices: { overproduction_allowed: false, ticketing: 'stack', optimize: 'fewest_spreads', horizon_shifts: 2, keep_styles_together: true, sample: false },
      one_run: undefined,
    })
  })
})
