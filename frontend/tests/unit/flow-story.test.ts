import type { Result } from '@/api'
import { describe, expect, it } from 'vitest'
import { createApp, h } from 'vue'
import Flow from '@/components/cutting/Flow.vue'
import { i18n } from '@/i18n'

// The guide's story says where the cutting hours come from. With a support crew, the hours come from each crew's own
// minutes, so the story names both, never one total that would not divide into the hours (review finding, Dec 22).
function story(capacity: Record<string, unknown>) {
  const view = {
    output: {
      capacity: { shift_hours: 8, shifts: 0.565, cutting_hours: 4.52, bottleneck: 'crew', ...capacity },
      order: { quantity: 4800, pieces_cut: 4800 },
      counts: { spreads: 2, plies: 80 },
      bom: { fabric_yd: 644.44, rolls: 5, groups: [{}] },
      minutes: { crew: 483.94, marker_making: 0, printing: 32 },
      spreads: [],
    },
    settings_used: [{ scope: 'site', name: 'table_length_yd', value: 12 }],
  } as unknown as Result
  const host = document.createElement('div')
  document.body.append(host)
  createApp({ render: () => h(Flow, { view, lines: 1, guide: true, note: '', mathId: 'm' }) }).use(i18n).mount(host)
  return host.querySelector('.gnote')?.textContent ?? ''
}

describe('the flow story', () => {
  it('names the cutting crew minutes and the support crew minutes apart', () => {
    const text = story({ support_crew: 1, crew_hours: 433.95 / 60, support_hours: 49.99 / 60 })
    expect(text).toContain('434.0 cutting crew minutes, 50.0 support crew minutes and 32.0 plotter minutes, so 4.5 cutting hours')
  })

  it('gives one crew total when there is no support crew', () => {
    const text = story({ support_crew: 0, crew_hours: 483.94 / 60, support_hours: 0, cutting_hours: 5.04 })
    expect(text).toContain('483.9 crew minutes and 32.0 plotter minutes, so 5.0 cutting hours')
  })
})
