import type { Result } from '@/api'
import { describe, expect, it } from 'vitest'
import { createApp, h } from 'vue'
import PlanAnswer from '@/components/cutting/PlanAnswer.vue'
import { i18n } from '@/i18n'

// The answer reads the hours past the horizon and the extra shifts from the engine, the same figures the PDF and XLSX
// show (CLAUDE.md: a figure two features show comes from one calculation). The page works nothing out itself here.
function render(capacity: Record<string, unknown>, inputs: Record<string, unknown> = {}) {
  const view = {
    inputs,
    output: { capacity, spreads: [], markers: [], lines: [], bom: { groups: [] } },
    settings_used: [{ scope: 'site', name: 'table_length_yd', value: 30 }],
  } as unknown as Result
  const host = document.createElement('div')
  document.body.append(host)
  createApp({ render: () => h(PlanAnswer, { view, partialLines: [], empty: '', mathId: 'm' }) }).use(i18n).mount(host)
  return host
}

const base = {
  crew: 2, plotters: 2, tables: 1, shift_hours: 8, horizon_shifts: 1, horizon_hours: 8, shifts: 1.5,
  bottleneck: 'crew', crew_hours: 12, work_hours: 12, crew_hours_per_shift: 12.8, plotter_hours: 1, plotter_hours_per_shift: 12.8,
  table_hours: 0, table_hours_per_shift: 0,
}

describe('the answer past the planning horizon', () => {
  it('shows the engine\'s hours past the horizon and extra shifts', () => {
    const host = render({ ...base, cutting_hours: 11.6, past_horizon_hours: 3.5, extra_shifts: 1 }) // figures as the engine gave them
    expect(host.querySelector('[data-testid="past-horizon"]')?.textContent).toContain('3.5 h past the 8 h horizon')
    expect(host.querySelector('[data-testid="answer-chip"]')?.textContent).toContain('about 1 more shift')
  })

  it('says the order fits when the engine finds nothing past the horizon', () => {
    const host = render({ ...base, cutting_hours: 8.0000000001, past_horizon_hours: 0, extra_shifts: 0 })
    expect(host.querySelector('[data-testid="past-horizon"]')).toBeNull()
    expect(host.querySelector('[data-testid="answer-chip"]')?.textContent).toContain('Fits in')
  })
})

describe('the crew that sets the pace', () => {
  it('names the support crew and its own hours when it runs out first', () => {
    const host = render({ ...base, bottleneck: 'support', support_crew: 1, support_hours: 9.25, work_hours: 21.25, support_hours_per_shift: 6.4, cutting_hours: 11.6, past_horizon_hours: 3.6, extra_shifts: 1 })
    expect(host.querySelector('[data-testid="answer-why"]')?.textContent).toContain('Set by the support crew: 9.25 h of work against 6.4 h a shift')
  })

  it('names the cutting crew with its own hours', () => {
    const host = render({ ...base, support_crew: 1, support_hours: 1, work_hours: 13, support_hours_per_shift: 6.4, cutting_hours: 7.5, past_horizon_hours: 0, extra_shifts: 0 })
    expect(host.querySelector('[data-testid="answer-why"]')?.textContent).toContain('Set by the cutting crew: 12.00 h of work against 12.8 h a shift')
  })

  it('reads the crew\'s hours as the tiles and meters show them (the owner\'s Mac sweep, Dec 23: 6.49 beside 6.50)', () => {
    // 6.4949 + 0.4921 = 6.987 worked: alone the crew reads 6.49, as a part of 6.99 it reads 6.50 (lib/format.ts crewParts).
    const host = render({ ...base, crew_hours: 6.4949, support_crew: 1, support_hours: 0.4921, work_hours: 6.987, support_hours_per_shift: 6.4, cutting_hours: 4.1, past_horizon_hours: 0, extra_shifts: 0 })
    expect(host.querySelector('[data-testid="answer-why"]')?.textContent).toContain('Set by the cutting crew: 6.50 h of work')
  })
})

describe('what the numbers are for', () => {
  it('names the product and description the order gives', () => {
    const host = render({ ...base, cutting_hours: 7.5, past_horizon_hours: 0, extra_shifts: 0 }, { product: ' Polo P-200 ', description: 'Navy jersey' })
    expect(host.querySelector('[data-testid="answer-product"]')?.textContent).toBe('Product: Polo P-200 · Navy jersey')
  })

  it('says the order names no product when it gives none', () => {
    const host = render({ ...base, cutting_hours: 7.5, past_horizon_hours: 0, extra_shifts: 0 })
    expect(host.querySelector('[data-testid="answer-product"]')?.textContent).toBe('The order names no product')
  })
})
