import { afterEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'

// Counts read as one or many in both languages (the coordinator's review of the samples, Dec 19: "1 turnos").
afterEach(() => {
  i18n.global.locale.value = 'en'
})

describe('a count of one', () => {
  const t = i18n.global.t
  it('is singular in English and Spanish, and plural otherwise', () => {
    expect(t('cut.count.rolls', { n: '1' }, 1)).toBe('1 roll')
    expect(t('cut.count.rolls', { n: '11' }, 11)).toBe('11 rolls')
    expect(t('cut.lay.plies', { n: 1 }, 1)).toBe('1 ply')
    i18n.global.locale.value = 'es'
    expect(t('cut.horizon.adj', { n: 1 }, 1)).toBe('un horizonte de 1 turno')
    expect(t('cut.horizon.adj', { n: 3 }, 3)).toBe('un horizonte de 3 turnos')
    expect(t('cut.count.spreads', { n: '1' }, 1)).toBe('1 tendido')
    expect(t('cut.lay.splice', { n: '1' }, 1)).toBe('1 pieza para empalmes')
  })
})
