import type { Result } from '@/api'
import { afterEach, describe, expect, it } from 'vitest'
import { createApp, h } from 'vue'
import Meters from '@/components/cutting/Meters.vue'
import { i18n } from '@/i18n'

// A crew meter's spoken label counts the horizon as one or many shifts (the Jan 1 audit: "of 1 shifts").
function labels(horizon: number): string[] {
  const view = {
    inputs: {},
    output: {
      capacity: {
        crew: 2, plotters: 2, tables: 1, shift_hours: 8, horizon_shifts: horizon, horizon_hours: 8 * horizon, shifts: 0.5,
        bottleneck: 'crew', crew_hours: 4, work_hours: 4, crew_hours_per_shift: 12.8, shifts_crew: 0.3125, support_crew: 0,
        plotter_hours: 1, plotter_hours_per_shift: 12.8, shifts_plotter: 0.078, table_hours: 0, table_hours_per_shift: 0,
        relaxation_on: false, past_horizon_hours: 0, extra_shifts: 0,
      },
      spreads: [], markers: [], lines: [], bom: { groups: [] },
    },
    settings_used: [{ scope: 'site', name: 'table_length_yd', value: 30 }],
  } as unknown as Result
  const host = document.createElement('div')
  document.body.append(host)
  createApp({ render: () => h(Meters, { view, partial: false }) }).use(i18n).mount(host)
  return [...host.querySelectorAll('.track[role="img"]')].map(el => el.getAttribute('aria-label') ?? '')
}

afterEach(() => {
  i18n.global.locale.value = 'en'
})

describe('a crew meter\'s spoken label', () => {
  it('says 1 shift for a one-shift horizon, and shifts for more, in English and Spanish', () => {
    expect(labels(1)[0]).toMatch(/of 1 shift$/)
    expect(labels(3)[0]).toMatch(/of 3 shifts$/)
    i18n.global.locale.value = 'es'
    expect(labels(1)[0]).toMatch(/de 1 turno$/)
    expect(labels(3)[0]).toMatch(/de 3 turnos$/)
  })
})
