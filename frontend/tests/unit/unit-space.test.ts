import type { Result } from '@/api'
import { afterEach, describe, expect, it } from 'vitest'
import type { App } from 'vue'
import { createApp, h, nextTick } from 'vue'
import SettingsUsed from '@/components/cutting/SettingsUsed.vue'
import Tiles from '@/components/cutting/Tiles.vue'
import { i18n } from '@/i18n'

// Vue drops a space typed before a tag at the start of a block (`{{ value }}<template v-if> <small>`), so a tile read
// "100.0yd" and a setting "Spreading speedEstimated". Pull request 15 found it in an order field's label; these are
// the full planner's tiles and its settings list, mounted as the real components with the real words.

const mounted: App[] = []

async function mountIn(component: unknown, props: Record<string, unknown>) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(component as never, props) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  await nextTick()
  return host
}

afterEach(() => {
  mounted.splice(0).forEach(app => app.unmount())
  i18n.global.locale.value = 'en'
})

describe('a tile\'s value and its unit', () => {
  const capacity = {
    crew: 2, support_crew: 0, horizon_shifts: 1, shifts: 1, pieces_per_week: 1000, plies_per_week: 100,
    pieces_per_hour: 10, work_hours: 6.99, crew_hours: 6.99,
  }
  const view = {
    shows_cost: false,
    output: { capacity, spreads: [], markers: [{}, {}], lines: [], counts: { spreads: 2, plies: 40 },
              bom: { groups: [], fabric_yd: 100, fabric_yd_per_piece: 0.1, rolls: 1 } },
    settings_used: [{ scope: 'site', name: 'table_length_yd', value: 30 }],
  } as unknown as Result
  const value = (host: HTMLElement, key: string) => host.querySelector(`[data-testid="tile-${key}"] .v`)?.textContent

  it('reads with a space between them, in English and Spanish, and a tile with no unit has no trailing space', async () => {
    const en = await mountIn(Tiles, { view })
    expect(value(en, 'yd')).toBe('100.0 yd')
    expect(value(en, 'pw')).toBe('1,000 pieces a week')
    expect(value(en, 'people')).toBe('6.99 h')
    expect(value(en, 'need')).toBe('1.00 shift')
    expect(value(en, 'markers')).toBe('2')
    i18n.global.locale.value = 'es'
    await nextTick()
    expect(value(en, 'yd')).toMatch(/^100[.,]0 yd$/)
    expect(value(en, 'people')).toMatch(/^6[.,]99 h$/)
  })
})

describe('a setting\'s name and its mark', () => {
  function setting(name: string, extra: Record<string, unknown>) {
    return { scope: 'site', name, label: name, value: 1, unit: 'count', source: 'default', note: '', estimate: false,
             cost: false, kind: 'number', one_run: false, ...extra }
  }

  it('reads with a space between them, and a setting with no mark reads its name alone', async () => {
    const view = {
      shows_cost: false,
      settings_used: [setting('speed', { estimate: true }), setting('crew', { one_run: true }), setting('tables', {})],
    } as unknown as Result
    const host = await mountIn(SettingsUsed, { view, guide: false })
    const name = (key: string) => host.querySelector(`[data-testid="set-site-${key}"] span`)?.textContent
    expect(name('speed')).toBe(`speed ${i18n.global.t('cut.settings.estimate')}`)
    expect(name('crew')).toBe(`crew ${i18n.global.t('cut.settings.oneRun')}`)
    expect(name('tables')).toBe('tables')
  })
})
