import { afterEach, describe, expect, it, vi } from 'vitest'
import type { App } from 'vue'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import { i18n } from '@/i18n'
import { session } from '@/lib/session'
import PlanScreen from '@/screens/PlanScreen.vue'

// "Run again" on a result an earlier version saved with the blank name stored as "Untitled order" opens the plan
// screen with a blank name field, so it saves blank and shows in the page's language (the owner's Mac sweep, Dec 23).
// A name a person typed comes back as typed. The real screen, mounted with the saved result's inputs as its fill.

const mounted: App[] = []

async function nameField(name: string, locale: 'en' | 'es' = 'en'): Promise<string> {
  i18n.global.locale.value = locale
  session.value = { can_run: true, configurator: false } as never
  vi.spyOn(api, 'profiles').mockResolvedValue([{ id: 1, name: 'Site A' }] as never)
  vi.spyOn(api, 'settings').mockResolvedValue({ settings: {}, fabric_types: [] } as never)
  vi.spyOn(api, 'preview').mockReturnValue(new Promise(() => {}) as never)
  vi.spyOn(api, 'lastInputs').mockResolvedValue({} as never)
  vi.spyOn(api, 'sample').mockResolvedValue({ name: 'Sample order', lines: [], choices: {} } as never)
  const fill = {
    name, profile_id: 1, choices: {},
    lines: [{ item: 'Tee', color: 'Navy', fabric_type: 'Body', quantity: 100, pieces_per_marker: 4, marker_length_yd: 5, perimeter_in: 60 }],
  }
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(PlanScreen as never, { fill }) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  for (let i = 0; i < 10; i++) {
    await new Promise(resolve => setTimeout(resolve))
    await nextTick()
  }
  return (host.querySelector('#run-name') as HTMLInputElement | null)?.value ?? 'no name field'
}

describe('run again on an older saved result', () => {
  afterEach(() => {
    mounted.splice(0).forEach(app => app.unmount())
    vi.restoreAllMocks()
    i18n.global.locale.value = 'en'
    session.value = null
  })

  it('leaves the name field blank for a stored "Untitled order", in either language', async () => {
    expect(await nameField('Untitled order')).toBe('')
    mounted.splice(0).forEach(app => app.unmount())
    expect(await nameField('Untitled order', 'es')).toBe('')
  })

  it('keeps a name a person typed', async () => {
    expect(await nameField('Pedido 12')).toBe('Pedido 12')
  })
})
