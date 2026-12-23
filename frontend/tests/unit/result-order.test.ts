import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import { i18n } from '@/i18n'
import ResultView from '@/screens/ResultView.vue'

// A saved result shows the markers to request before their lay plan, as the plan screen, the exports and the guide do
// (the owner's Mac sweep, Dec 23; docs/SETTLED.md 47). The screen is the real one; each section is a stand-in that
// names itself, so the test reads the order ResultView puts them in. The plan screen's order is checked in e2e.
const { stub } = vi.hoisted(() => ({
  stub: async (name: string) => {
    const { defineComponent, h } = await import('vue')
    return { default: defineComponent({ render: () => h('div', { 'data-testid': name }) }) }
  },
}))
vi.mock('@/components/cutting/Fabric.vue', () => stub('fabric'))
vi.mock('@/components/cutting/MarkerList.vue', () => stub('marker-list'))
vi.mock('@/components/cutting/LayPlan.vue', () => stub('lay-plan'))
vi.mock('@/components/cutting/PlanAnswer.vue', () => stub('answer'))
vi.mock('@/components/cutting/Tiles.vue', () => stub('tiles'))
vi.mock('@/components/cutting/Meters.vue', () => stub('meters'))
vi.mock('@/components/cutting/Minutes.vue', () => stub('minutes'))
vi.mock('@/components/cutting/MathView.vue', () => stub('math'))
vi.mock('@/components/cutting/SettingsUsed.vue', () => stub('settings-used'))
vi.mock('@/components/cutting/ExportLinks.vue', () => stub('exports'))

describe('a saved result\'s sections', () => {
  afterEach(() => vi.restoreAllMocks())

  it('show the fabric, then the marker list, then its lay plan', async () => {
    vi.spyOn(api, 'result').mockResolvedValue({
      id: 3, name: 'Order', created_at: '2026-12-23T10:00:00+00:00', created_by: 'solo', profile: 'Site A',
      settings_version: 1, one_run_changes: [], older: false, output: {}, math: [],
    } as never)
    const host = document.createElement('div')
    document.body.append(host)
    const app = createApp({ render: () => h(ResultView, { id: 3 }) }).use(i18n)
    app.mount(host)
    for (let i = 0; i < 5 && !host.querySelector('[data-testid="lay-plan"]'); i++) {
      await new Promise(resolve => setTimeout(resolve))
      await nextTick()
    }
    const order = [...host.querySelectorAll('[data-testid="fabric"], [data-testid="marker-list"], [data-testid="lay-plan"]')]
      .map(e => e.getAttribute('data-testid'))
    app.unmount()
    expect(order).toEqual(['fabric', 'marker-list', 'lay-plan'])
  })
})
