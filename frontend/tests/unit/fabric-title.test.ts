import type { App } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import { i18n } from '@/i18n'
import { session } from '@/lib/session'
import PlanScreen from '@/screens/PlanScreen.vue'

// A fabric is a label as typed (settled 44 and 57): the order line's title on the Spanish page read a typed "Lining"
// as "Forro" (the separate review, Dec 23). The real plan screen, mounted with an order of one's own.

const mounted: App[] = []

async function titles(fabrics: string[]): Promise<string[]> {
  i18n.global.locale.value = 'es'
  session.value = { can_run: true, configurator: false } as never
  vi.spyOn(api, 'profiles').mockResolvedValue([{ id: 1, name: 'Site A' }] as never)
  vi.spyOn(api, 'settings').mockResolvedValue({ settings: {} } as never)
  vi.spyOn(api, 'preview').mockReturnValue(new Promise(() => {}) as never)
  vi.spyOn(api, 'lastInputs').mockResolvedValue({} as never)
  vi.spyOn(api, 'sample').mockResolvedValue({ name: 'Sample order', lines: [], choices: {} } as never)
  const lines = fabrics.map(fabric_type => ({ item: 'Tee', color: 'Navy', fabric_type, quantity: 100, pieces_per_marker: 4, marker_length_yd: 5, perimeter_in: 60 }))
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(PlanScreen as never, { fill: { name: 'Mine', profile_id: 1, choices: {}, lines } }) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  for (let i = 0; i < 10; i++) {
    await new Promise(resolve => setTimeout(resolve))
    await nextTick()
  }
  return [...host.querySelectorAll('[data-testid^="line-"] .lh .muted')].map(el => el.textContent ?? '')
}

describe('an order line\'s title', () => {
  afterEach(() => {
    mounted.splice(0).forEach(app => app.unmount())
    vi.restoreAllMocks()
    i18n.global.locale.value = 'en'
    session.value = null
  })

  it('names a typed fabric as typed on the Spanish page', async () => {
    expect(await titles(['Lining', 'Body'])).toEqual(['Tee · Navy · Lining', 'Tee · Navy · Body'])
  })
})
