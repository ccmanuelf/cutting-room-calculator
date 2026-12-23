import { afterEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import { exactNumber, withUnit } from '@/lib/format'
import { blankLine, checkLine, countedLines, parseNumber, toSend } from '@/lib/order'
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
  const same = (v: number) => v
  it('leave empty fields out, so the backend names a missing input instead of guessing it', () => {
    const line = blankLine({ item: 'A', color: 'Navy', fabric_type: 'Body', quantity: '10', yd_per_piece: '0,5', perimeter_in: '' })
    expect(toSend(line, 'estimate', same)).toEqual({ item: 'A', color: 'Navy', fabric_type: 'Body', quantity: 10, yd_per_piece: 0.5 })
  })

  it('send an item\'s own overproduction only from a PowerUser or Admin', () => {
    const line = blankLine({ item: 'A', color: 'Navy', fabric_type: 'Body', quantity: '1', yd_per_piece: '1', perimeter_in: '1', overproduction_pct: '3' })
    expect(toSend(line, 'estimate', same, true).overproduction_pct).toBe(3)
    expect(toSend(line, 'estimate', same, false).overproduction_pct).toBeUndefined()
  })

  it('send lengths in yards and inches whatever the page shows', () => {
    const line = blankLine({ item: 'A', color: 'Navy', fabric_type: 'Body', quantity: '1', pieces_per_marker: '2', marker_length_yd: '0.9144', perimeter_in: '25.4' })
    const sent = toSend(line, 'known', (v, unit) => fromShown(v, unit, 'metric') as number)
    expect(sent.marker_length_yd).toBeCloseTo(1, 12)
    expect(sent.perimeter_in).toBeCloseTo(10, 12)
  })

  it('let a line on a shared marker leave its length to the line that gives it', () => {
    const first = blankLine({ item: 'A', size: 'S', color: 'Navy', fabric_type: 'Body', quantity: '100', pieces_per_marker: '2', marker_length_yd: '6', perimeter_in: '60', marker: 'M1' })
    const second = blankLine({ item: 'A', size: 'M', color: 'Navy', fabric_type: 'Body', quantity: '50', pieces_per_marker: '1', perimeter_in: '60', marker: 'm1' })
    expect(checkLine(second, 'known', [first, second])).toEqual({})
    const alone = blankLine({ ...second.values, marker: '' })
    expect(checkLine(alone, 'known', [first, alone])).toEqual({ marker_length_yd: 'needed' })
  })

  it('name what is wrong with a typed value', () => {
    const line = blankLine({ item: 'A', color: 'Navy', fabric_type: 'Silk', quantity: '1.5', pieces_per_marker: '0', marker_length_yd: '-1', perimeter_in: 'x', panels: '0' })
    // A fabric is a name typed on the order (Dec 23): any name is fine, none is "not in the list".
    expect(checkLine(line, 'known', [line])).toEqual({ quantity: 'whole', pieces_per_marker: 'aboveZero', marker_length_yd: 'negative', perimeter_in: 'notNumber', panels: 'atLeastOne' })
  })

  it('read typed numbers with a comma or a point', () => {
    expect(parseNumber('0,45')).toBe(0.45)
    expect(parseNumber(' 8.5 ')).toBe(8.5)
    expect(parseNumber('')).toBeNull()
    expect(parseNumber('abc')).toBeNull()
  })
})

describe('read-only settings', () => {
  it('show the exact value, never rounded (the Dec 17 review found 0.3627 shown as 0.36)', () => {
    expect(exactNumber(0.3627)).toBe('0.3627')
    expect(exactNumber(2)).toBe('2')
  })
})

describe('the lines a run takes', () => {
  const ok = () => true
  it('take a line on a shared marker only while the line giving its length is taken too', () => {
    const giver = blankLine({ item: 'A', size: 'S', color: 'Navy', fabric_type: 'Body', quantity: '100', pieces_per_marker: '2', marker_length_yd: '6', perimeter_in: '60', marker: 'M1' })
    const taker = blankLine({ item: 'A', size: 'M', color: 'Navy', fabric_type: 'Body', quantity: '50', pieces_per_marker: '1', perimeter_in: '60', marker: 'M1' })
    expect(countedLines([giver, taker], ok)).toEqual([giver, taker])
    // The giver is not complete yet: the taker waits with it, instead of reaching the backend without a length
    expect(countedLines([giver, taker], l => l !== giver)).toEqual([])
  })
})
