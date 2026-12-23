import type { Differs } from '@/api'
import { describe, expect, it } from 'vitest'
import { guideSettingsDiffer } from '@/lib/result'

// "Try it" says when the person's settings are not the guide's, and only then (the second review, Dec 23: the note
// showed when the only difference was the example's maximum plies, which the example sets for its own run). Since
// Dec 23 the cutting values are one set among the site's settings, so a difference names no fabric.
const differ = (name: string, cost = false): Differs => ({ name, label: name, unit: '', default: 1, value: 2, cost })

describe('a guide example on other settings', () => {
  it('ignores a setting the example sets for its own run', () => {
    expect(guideSettingsDiffer([differ('max_plies')], ['max_plies'])).toBe(false)
  })

  it('says so for any other setting, a cutting value included', () => {
    expect(guideSettingsDiffer([differ('max_plies'), differ('crew')], ['max_plies'])).toBe(true)
    expect(guideSettingsDiffer([differ('end_allowance_in')], ['max_plies'])).toBe(true)
  })

  it('leaves out rates and costs', () => {
    expect(guideSettingsDiffer([differ('rate_cutting', true)], [])).toBe(false)
  })
})
