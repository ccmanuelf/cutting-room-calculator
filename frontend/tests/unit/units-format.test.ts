import { afterEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import { withUnit } from '@/lib/format'
import { parseNumber, toSend } from '@/lib/lines'
import { fromShown, shownUnit, toShown } from '@/lib/units'

afterEach(() => {
  i18n.global.locale.value = 'en'
})

describe('the unit switch', () => {
  it('shows yards as meters and inches as centimeters, by the exact definitions', () => {
    expect(toShown(1, 'yd', 'metric')).toBeCloseTo(0.9144, 12)
    expect(toShown(10, 'in', 'metric')).toBeCloseTo(25.4, 12)
    expect(toShown(2, 'min/yd', 'metric')).toBeCloseTo(2 / 0.9144, 12)
    expect(shownUnit('yd', 'metric')).toBe('m')
    expect(shownUnit('yd', 'imperial')).toBe('yd')
  })

  it('takes typed meters back to yards without loss', () => {
    expect(fromShown(toShown(8, 'yd', 'metric'), 'yd', 'metric')).toBeCloseTo(8, 12)
    expect(fromShown(5, 'count', 'metric')).toBe(5)
  })
})

describe('numbers on screen', () => {
  it('always carry their unit, rounded only for showing', () => {
    expect(withUnit(43800.4, 'pieces/week')).toBe('43,800 pieces per week')
    expect(withUnit(112.788, '$')).toBe('$112.79')
    expect(withUnit(0.02349, '$/piece')).toBe('$0.0235 per piece')
    expect(withUnit(644.444, 'yd')).toBe('644.44 yd')
  })

  it('follow the language switch', () => {
    i18n.global.locale.value = 'es'
    expect(withUnit(43800, 'pieces/week')).toBe('43,800 piezas por semana')
  })
})

describe('order lines sent to the run', () => {
  it('leave empty fields out, so the backend names a missing input instead of guessing it', () => {
    const sent = toSend([{ key: 1, item: 'A', size: '', color: 'Navy', fabric_type: 'Body', quantity: 10, pieces_per_marker: null, marker_length_yd: null, yd_per_piece: 0.5, perimeter_in: null, panels: 1, drill_holes: 0, new_marker: false, allow_grouping: true, overproduction_pct: 3 }], false)
    expect(sent).toEqual([{ item: 'A', color: 'Navy', fabric_type: 'Body', quantity: 10, yd_per_piece: 0.5, panels: 1, drill_holes: 0, new_marker: false, allow_grouping: true }])
  })

  it('send overproduction only from a PowerUser or Admin', () => {
    const line = { key: 1, item: 'A', size: '', color: '', fabric_type: 'Body', quantity: 1, pieces_per_marker: null, marker_length_yd: null, yd_per_piece: 1, perimeter_in: 1, panels: 1, drill_holes: 0, new_marker: false, allow_grouping: true, overproduction_pct: 3 }
    expect(toSend([line], true)[0].overproduction_pct).toBe(3)
  })

  it('read typed numbers with a comma or a point', () => {
    expect(parseNumber('0,45')).toBe(0.45)
    expect(parseNumber(' 8.5 ')).toBe(8.5)
    expect(parseNumber('')).toBeNull()
    expect(parseNumber('abc')).toBeNull()
  })
})
