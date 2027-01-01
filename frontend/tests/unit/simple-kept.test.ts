import { describe, expect, it } from 'vitest'
import { keptOrder } from '@/lib/simple'

// The quick answer keeps its last order in this browser, per person (docs/SETTLED.md 21: "A returning visit shows the
// last order"; SPEC Where data goes). What the browser holds is read back only when it is an order this screen kept;
// anything else opens the visit on the sample.

const OWN = {
  system: 'metric',
  marker: { length: '6.5', perMarker: '6' },
  fabric: 'Denim',
  details: { perimeter: '304.8', panels: '2', drill: '' },
  rows: [
    { color: 'Navy', total: '600', split: false, sizes: {} },
    { color: 'Red', total: '', split: true, sizes: { s: '100', l: '250' } },
  ],
  horizon: 3,
  sample: false,
}

describe('the last order kept in this browser', () => {
  it('reads back an order the screen kept, as it was left', () => {
    expect(keptOrder(JSON.parse(JSON.stringify(OWN)))).toEqual(OWN)
    expect(keptOrder({ ...OWN, sample: true, horizon: 1 })).toEqual({ ...OWN, sample: true, horizon: 1 })
    // The fabric's name is kept as typed, accents, spaces and blank included.
    for (const fabric of ['Mezclilla ñ', '  Felpa  ', ''])
      expect(keptOrder({ ...OWN, fabric })).toEqual({ ...OWN, fabric })
  })

  it('reads an order kept before the screen asked the fabric, with no fabric (the screen gives it the sample\'s)', () => {
    const older: Partial<typeof OWN> = { ...OWN }
    delete older.fabric
    expect(keptOrder(older)).toEqual(older)
    expect(keptOrder(older)).not.toHaveProperty('fabric')
  })

  it('reads an order kept before the card showed the cut details, with none (the screen gives it the sample\'s)', () => {
    const older: Partial<typeof OWN> = { ...OWN }
    delete older.details
    expect(keptOrder(older)).toEqual(older)
    expect(keptOrder(older)).not.toHaveProperty('details')
  })

  it('reads anything else as no order, so the visit opens on the sample', () => {
    const bad: unknown[] = [
      null,
      'order',
      [],
      { ...OWN, system: 'yd' },
      { ...OWN, horizon: 0 },
      { ...OWN, horizon: 6 },
      { ...OWN, horizon: 2.5 },
      { ...OWN, sample: 'no' },
      { ...OWN, marker: { length: 6.5, perMarker: '6' } },
      { ...OWN, marker: null },
      { ...OWN, rows: [] },
      { ...OWN, rows: Array.from({ length: 51 }, () => OWN.rows[0]) },
      { ...OWN, rows: [{ ...OWN.rows[0], color: 7 }] },
      { ...OWN, rows: [{ ...OWN.rows[0], split: 'yes' }] },
      { ...OWN, rows: [{ ...OWN.rows[0], sizes: { xs: '4' } }] },
      { ...OWN, rows: [{ ...OWN.rows[0], sizes: { s: 4 } }] },
      { ...OWN, rows: [{ ...OWN.rows[0], sizes: [] }] },
      { ...OWN, rows: [{ ...OWN.rows[0], total: 'x'.repeat(201) }] },
      { ...OWN, fabric: 7 },
      { ...OWN, fabric: null },
      { ...OWN, fabric: 'x'.repeat(201) },
      { ...OWN, details: null },
      { ...OWN, details: [] },
      { ...OWN, details: { perimeter: 120, panels: '1', drill: '0' } },
      { ...OWN, details: { perimeter: '120', panels: '1' } },
      { ...OWN, details: { ...OWN.details, drill: 'x'.repeat(201) } },
    ]
    for (const raw of bad)
      expect(keptOrder(raw), JSON.stringify(raw)).toBeNull()
  })
})
