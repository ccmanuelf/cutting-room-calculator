import type { Result } from '@/api'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { App } from 'vue'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import Meters from '@/components/cutting/Meters.vue'
import Minutes from '@/components/cutting/Minutes.vue'
import Tiles from '@/components/cutting/Tiles.vue'
import { i18n } from '@/i18n'
import { units } from '@/lib/units'
import ResultView from '@/screens/ResultView.vue'

// A saved result's one-run chip and the meters, rendered by the real components (the second review, Dec 23: the
// chip printed a change's raw value, "true" or "null" or a number in yards on a metric page, and the meters showed
// the crews' hours each rounded alone, so they missed the work hours as shown by a hundredth).

const mounted: App[] = []

function mountIn(component: unknown, props: Record<string, unknown>) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(component as never, props) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  return host
}

async function chip(changes: unknown[]): Promise<string> {
  const saved = {
    id: 7, name: 'Order', created_at: '2026-12-23T10:00:00+00:00', created_by: 'solo', profile: 'Site A',
    settings_version: 1, one_run_changes: changes, differs_from_default: [], settings_used: [], inputs: {},
    shows_cost: false, older: true, output: { order: { quantity: 10 } }, math: [],
  } as unknown as Result
  vi.spyOn(api, 'result').mockResolvedValue(saved)
  const host = mountIn(ResultView, { id: 7 })
  for (let i = 0; i < 5 && !host.querySelector('[data-testid="one-run-changes"]'); i++) {
    await new Promise(resolve => setTimeout(resolve))
    await nextTick()
  }
  return host.querySelector('[data-testid="one-run-changes"]')?.textContent ?? ''
}

describe('the one-run chip of a saved result', () => {
  afterEach(() => {
    mounted.splice(0).forEach(app => app.unmount())
    vi.restoreAllMocks()
    units.value = 'imperial'
  })

  it('reads a switch as on or off and a setting left blank as not set', async () => {
    const text = await chip([
      { scope: 'fabric:Body', name: 'relaxation_on', label: 'Body: Relaxation', unit: 'on/off', from: false, to: true },
      { scope: 'site', name: 'marker_making_min', label: 'Marker making', unit: 'min/new marker', from: 5, to: null },
    ])
    expect(text).toContain('Body: Relaxation: On')
    expect(text).toContain('Marker making: Not set')
  })

  it('reads a length in the page\'s units with its unit word, and a count with none', async () => {
    units.value = 'metric'
    const text = await chip([
      { scope: 'fabric:Body', name: 'end_allowance_in', label: 'Body: End allowance', unit: 'in', from: 0.5, to: 1 },
      { scope: 'site', name: 'crew', label: 'Cutting crew', unit: 'count', from: 2, to: 3 },
    ])
    expect(text).toContain('Body: End allowance: 2.54 cm')
    expect(text).toContain('Cutting crew: 3')
    expect(text).not.toContain('Cutting crew: 3 ')
  })
})

describe('the meters', () => {
  it('show the crews\' hours so they add up to the work hours as shown', () => {
    // 6.4949 + 0.4921 = 6.987: each part alone reads 6.49 + 0.49 = 6.98 beside 6.99 worked; the part whose rounding
    // moved it furthest takes the hundredth (lib/format.ts shownParts, the same rule the reports use).
    const capacity = {
      crew: 2, support_crew: 1, plotters: 1, tables: 1, horizon_shifts: 1, shift_hours: 8, bottleneck: 'crew',
      crew_hours: 6.4949, support_hours: 0.4921, work_hours: 6.987, crew_hours_per_shift: 12.8,
      support_hours_per_shift: 6.4, plotter_hours: 1, plotter_hours_per_shift: 6.4, shifts_crew: 0.5,
      shifts_support: 0.1, shifts_plotter: 0.1, relaxation_on: false, past_horizon_hours: 0, extra_shifts: 0,
    }
    const view = {
      output: { capacity, spreads: [], markers: [], lines: [], bom: { groups: [] } },
      settings_used: [{ scope: 'site', name: 'table_length_yd', value: 30 }],
    } as unknown as Result
    const host = mountIn(Meters, { view, partial: false })
    expect(host.querySelector('[data-testid="meter-crew"] .mt-val b')?.textContent).toBe('6.50')
    expect(host.querySelector('[data-testid="meter-support"] .mt-val b')?.textContent).toBe('0.49')
  })
})

describe('the cost tile', () => {
  afterEach(() => {
    mounted.splice(0).forEach(app => app.unmount())
  })

  it('shows the labor and the marker paper so they add up to the order\'s cost as shown', () => {
    // A large order's cost line in the owner's Mac sweep (Dec 23) missed its total by a hundredth; this one reads
    // 87.98 + 25.23 beside 113.20 when each part is rounded alone. The part whose rounding moved it furthest takes the
    // hundredth.
    const capacity = {
      crew: 2, support_crew: 1, plotters: 1, tables: 1, horizon_shifts: 1, shift_hours: 8, bottleneck: 'crew',
      crew_hours: 6.4949, support_hours: 0.4921, work_hours: 6.987, shifts: 0.55, pieces_per_week: 1000,
      plies_per_week: 100, pieces_per_hour: 10,
    }
    const view = {
      shows_cost: true,
      output: { capacity, spreads: [], markers: [], lines: [], counts: { spreads: 1, plies: 40 },
                bom: { groups: [], fabric_yd: 100, fabric_yd_per_piece: 0.1, rolls: 1 },
                cost: { labor: 87.977864, marker: 25.227, total: 113.204864, per_piece: 0.0307 } },
      settings_used: [{ scope: 'site', name: 'table_length_yd', value: 30 }],
    } as unknown as Result
    const host = mountIn(Tiles, { view })
    const sub = host.querySelector('[data-testid="tile-cpp"] .s')?.textContent ?? ''
    expect(sub).toContain('87.98')
    expect(sub).toContain('25.22')
    expect(sub).toContain('113.20')
    expect(host.querySelector('[data-testid="tile-people"] .s')?.textContent).toContain('6.50')
  })
})

describe('the minutes table\'s labor total', () => {
  afterEach(() => {
    mounted.splice(0).forEach(app => app.unmount())
  })

  it('reads the cost line\'s labor, while each activity row is rounded alone (docs/SETTLED.md 49)', () => {
    // 10.004 + 5.004 = 15.008: alone the labor reads 10.00 + 5.00 beside 15.01, so the labor takes the hundredth (10.01,
    // the cost line's and the cost tile's). The two activities read 5.00 each, rounded alone, and miss it by a hundredth.
    const minutes = { spreading: 10, roll_loading: 0, cutting: 10, handling: 0, plotter_handling: 0, printing: 1,
                      marker_making: 0, crew: 20 }
    const view = {
      shows_cost: true,
      output: { minutes, capacity: { support_crew: 0, marker_making_on: false },
                cost: { labor: 10.004, marker: 5.004, total: 15.008, per_piece: 0.15,
                        labor_by_activity: { spreading: 5.002, roll_loading: 0, cutting: 5.002, handling: 0,
                                             plotter_handling: 0, marker_making: 0 } } },
    } as unknown as Result
    const host = mountIn(Minutes, { view })
    const cells = [...host.querySelectorAll('tfoot td')].map(td => td.textContent?.trim())
    expect(cells.at(-1)).toBe('$10.01')
    const rows = [...host.querySelectorAll('tbody tr')].map(tr => tr.querySelectorAll('td')[3]?.textContent?.trim())
    expect(rows.filter(r => r === '$5.00')).toHaveLength(2)
  })
})
