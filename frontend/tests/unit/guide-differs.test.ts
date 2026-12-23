import type { Differs } from '@/api'
import { describe, expect, it } from 'vitest'
import { guideSettingsDiffer } from '@/lib/result'

// "Try it" says when the person's settings are not the guide's, and only then (the second review, Dec 23: the note
// showed when the only difference was the example's fabric's maximum plies, which the example sets for its own run).
const differ = (name: string, cost = false): Differs => ({ name, label: name, unit: '', default: 1, value: 2, cost })

describe('a guide example on other settings', () => {
  it('ignores a setting the example sets for its own run', () => {
    expect(guideSettingsDiffer([differ('Body.max_plies')], 'Body', ['Body.max_plies'])).toBe(false)
  })

  it('says so for any other site setting or a setting of the example\'s fabric', () => {
    expect(guideSettingsDiffer([differ('Body.max_plies'), differ('crew')], 'Body', ['Body.max_plies'])).toBe(true)
    expect(guideSettingsDiffer([differ('Body.end_allowance_in')], 'Body', ['Body.max_plies'])).toBe(true)
  })

  it('leaves out rates and costs and the other fabric types', () => {
    expect(guideSettingsDiffer([differ('rate_cutting', true), differ('Lining.max_plies')], 'Body', [])).toBe(false)
  })
})
