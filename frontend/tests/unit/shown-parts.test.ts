import { describe, expect, it } from 'vitest'
import { costParts, crewParts, halfUp, shownParts } from '@/lib/format'

// The crew hours tile's parts add up to its total as shown (the owner's Mac check, Dec 22). The same cases as
// backend/tests/test_face.py, so the page and the reports show the same parts.
const CASES: [number, number, number, number, number][] = [
  [6.9861, 6.4936, 0.4925, 6.5, 0.49],
  [2.012, 1.006, 1.006, 1.0, 1.01],
  [2.0, 1.005, 0.995, 1.0, 1.0],
  [7.2325, 7.2325, 0, 7.23, 0],
  [8.07, 7.23, 0.84, 7.23, 0.84],
  [10.996, 5.498, 5.498, 5.5, 5.5],
  [0.0149, 0.0074, 0.0075, 0, 0.01],
]

describe('shown parts', () => {
  it.each(CASES)('total %f = %f + %f reads as parts that add up', (total, a, b, wantA, wantB) => {
    const [sa, sb] = shownParts(total, a, b)
    expect([sa, sb]).toEqual([wantA, wantB])
    expect(halfUp(sa + sb, 2)).toBe(halfUp(total, 2))
  })

  it('rounds halves away from zero, as a spreadsheet does', () => {
    expect(halfUp(0.125, 2)).toBe(0.13)
    expect(halfUp(1.005, 2)).toBe(1.01)
  })

  it('shows the labor and the marker paper so they add up to the order\'s cost as shown', () => {
    // 87.977864 + 25.227 = 113.204864: alone they read 87.98 + 25.23 = 113.21 beside 113.20 (the owner's Mac sweep,
    // Dec 23, on a large order). backend/tests/test_shown_numbers.py runs the same order through the reports.
    const [labor, marker] = costParts({ total: 113.204864, labor: 87.977864, marker: 25.227 })
    expect([labor, marker]).toEqual([87.98, 25.22])
    expect(halfUp(labor + marker, 2)).toBe(113.2)
  })

  it('gives the cutting crew the work hours when there is no support crew', () => {
    expect(crewParts({ work_hours: 7.2325, crew_hours: 7.2325, support_hours: 0, support_crew: 0 })).toEqual([7.2325, 0])
    expect(crewParts({ work_hours: 6.9861, crew_hours: 6.4936, support_hours: 0.4925, support_crew: 1 })).toEqual([6.5, 0.49])
  })
})
