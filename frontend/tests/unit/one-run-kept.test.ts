import type { App } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import { i18n } from '@/i18n'
import { keptOneRun } from '@/lib/oneRunKept'
import { session } from '@/lib/session'
import PlanScreen from '@/screens/PlanScreen.vue'

// "Run again" on a run saved before Dec 23, which kept its one-run cutting values by fabric type (the separate review,
// Dec 23): the page flattened them into the one set, the last fabric winning, so the backend never refused two that
// disagree (AC32). Now a change that agrees applies to the one set with a note that it covers every line, and two that
// disagree are sent as kept, so the backend refuses them with its own message, until the person sets that setting.

describe('the one-run changes an older run kept', () => {
  it('applies a fabric type\'s change to the one set and says it now covers every line', () => {
    const kept = keptOneRun({ site: { crew: 3 }, fabric_types: { Body: { max_plies: 20, overproduction_pct: null }, Main: { max_plies: 20 } } })
    expect(kept).toEqual({ site: { crew: 3, max_plies: 20 }, conflicts: {}, covered: [{ name: 'max_plies', fabrics: ['Body', 'Main'] }] })
  })

  it('keeps two fabric types that disagree as they were, for the backend to refuse', () => {
    const kept = keptOneRun({ fabric_types: { Body: { max_plies: 20, width_in: 58 }, Main: { max_plies: 30 } } })
    expect(kept.conflicts).toEqual({ Body: { max_plies: 20 }, Main: { max_plies: 30 } })
    expect(kept.site).toEqual({ width_in: 58 })
    expect(kept.covered).toEqual([{ name: 'width_in', fabrics: ['Body'] }])
  })

  it('lets the run\'s own site change win, as the backend does, and reads a run with none as nothing', () => {
    expect(keptOneRun({ site: { max_plies: 25 }, fabric_types: { Body: { max_plies: 20 } } }))
      .toEqual({ site: { max_plies: 25 }, conflicts: {}, covered: [] })
    expect(keptOneRun(undefined)).toEqual({ site: {}, conflicts: {}, covered: [] })
  })
})

const mounted: App[] = []
const SETTINGS = {
  settings: {
    max_plies: { value: 32, unit: 'count', label: 'Maximum plies', source: 'default', note: '' },
    width_in: { value: 60, unit: 'in', label: 'Cuttable width', source: 'default', note: '' },
  },
}
const LINE = { item: 'Tee', color: 'Navy', fabric_type: 'Body', quantity: 100, pieces_per_marker: 4, marker_length_yd: 5, perimeter_in: 60 }
const REFUSED = 'One-run changes for two fabric types give Maximum plies different values; the site has one set of cutting values'

async function settle() {
  for (let i = 0; i < 20; i++) {
    await new Promise(resolve => setTimeout(resolve, 30))
    await nextTick()
  }
}

async function runAgain(oneRun: object) {
  session.value = { can_run: true, configurator: true } as never
  vi.spyOn(api, 'profiles').mockResolvedValue([{ id: 1, name: 'Site A' }] as never)
  vi.spyOn(api, 'settings').mockResolvedValue(SETTINGS as never)
  vi.spyOn(api, 'lastInputs').mockResolvedValue({} as never)
  vi.spyOn(api, 'sample').mockResolvedValue({ name: 'Sample order', lines: [], choices: {} } as never)
  const bodies: any[] = []
  vi.spyOn(api, 'preview').mockImplementation((async (body: any) => {
    bodies.push(body)
    if (body.one_run?.fabric_types)
      throw new Error(REFUSED)
    return new Promise(() => {})
  }) as never)
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(PlanScreen as never, { fill: { name: 'Old run', profile_id: 1, choices: {}, lines: [LINE], one_run: oneRun } }) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  await settle()
  return { host, bodies }
}

describe('run again with them', () => {
  afterEach(() => {
    mounted.splice(0).forEach(app => app.unmount())
    vi.restoreAllMocks()
    session.value = null
    i18n.global.locale.value = 'en'
    document.body.innerHTML = ''
  })

  it('sends two fabric types that disagree as kept and shows the backend\'s refusal, until the person sets the value', async () => {
    const { host, bodies } = await runAgain({ fabric_types: { Body: { max_plies: 20 }, Main: { max_plies: 30 } } })
    expect(bodies.at(-1).one_run).toEqual({ fabric_types: { Body: { max_plies: 20 }, Main: { max_plies: 30 } } })
    expect(host.querySelector('[data-testid="problem"]')?.textContent).toBe(REFUSED)
    // The setting has its row, at the site's value, for the person to set.
    const row = host.querySelector('#one-max_plies') as HTMLInputElement
    expect(row.value).toBe('32')
    row.value = '24'
    row.dispatchEvent(new Event('input'))
    await settle()
    // The next answer is asked with the person's value on the one set and no kept fabric types.
    expect(bodies.at(-1).one_run).toEqual({ site: { max_plies: 24 } })
  })

  it('applies a change that agrees to the one set and says it now covers every line', async () => {
    const { host, bodies } = await runAgain({ fabric_types: { Body: { max_plies: 20 } } })
    expect(bodies.at(-1).one_run).toEqual({ site: { max_plies: 20 } })
    expect(host.querySelector('[data-testid="one-run-covered"]')?.textContent)
      .toBe('Saved for fabric type Body only, and now on every line, since the site has one set of cutting values: Maximum plies')
    expect(host.querySelector('[data-testid="problem"]')).toBeNull()
  })

  it('names the older run\'s fabric type as that run did, in Spanish too', async () => {
    i18n.global.locale.value = 'es'
    const { host } = await runAgain({ fabric_types: { Body: { max_plies: 20 } } })
    expect(host.querySelector('[data-testid="one-run-covered"]')?.textContent)
      .toBe('Guardado solo para el tipo de tela Cuerpo, y ahora en todas las líneas, porque la planta tiene un solo juego de valores de corte: Máximo de capas')
  })
})
