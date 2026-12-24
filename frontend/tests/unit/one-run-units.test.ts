import type { App } from 'vue'
import type { PlanDraft } from '@/lib/planKept'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import { i18n } from '@/i18n'
import { blankLine, DEFAULT_CHOICES } from '@/lib/order'
import { dropPlan, keepPlan, keptPlan } from '@/lib/planKept'
import { session } from '@/lib/session'
import { units } from '@/lib/units'
import PlanScreen from '@/screens/PlanScreen.vue'

// A one-run change that carries a unit follows the units switch, as the order's lengths do (the separate review of
// pull request 19, Dec 24): a cuttable width of 60 in stayed "60" after the switch to metric and was then sent as
// 60 cm, width_in 23.622, a wrong figure. Known answer: 60 in × 2.54 cm/in = 152.4 cm, exact by the definition of the
// international inch (lib/units.ts); a value without a length unit (maximum plies, a count) is left as typed.

vi.mock('@/components/cutting/PlanAnswer.vue', async () => {
  const { defineComponent, h } = await import('vue')
  return { default: defineComponent({ props: ['view'], setup: (_, { slots }) => () => h('div', [slots.note?.(), slots.actions?.()]) }) }
})

const SETTINGS = {
  version: 1,
  settings: {
    max_plies: { value: 32, unit: 'count', label: 'Maximum plies', source: 'default', note: '' },
    width_in: { value: 60, unit: 'in', label: 'Cuttable width', source: 'default', note: '' },
    roll_length_yd: { value: 150, unit: 'yd', label: 'Roll length', source: 'default', note: '' },
  },
}
const LINE = { item: 'Tee', color: 'Navy', fabric_type: 'Body', quantity: 100, pieces_per_marker: 4, marker_length_yd: 5, perimeter_in: 60 }

const mounted: App[] = []
let bodies: any[] = []

async function settle() {
  for (let i = 0; i < 20; i++) {
    await new Promise(resolve => setTimeout(resolve, 30))
    await nextTick()
  }
}

function admin() {
  session.value = { mode: 'solo', username: 'solo', can_run: true, configurator: true } as never
  vi.spyOn(api, 'profiles').mockResolvedValue([{ id: 1, name: 'Site A' }] as never)
  vi.spyOn(api, 'settings').mockResolvedValue(SETTINGS as never)
  vi.spyOn(api, 'lastInputs').mockResolvedValue({} as never)
  vi.spyOn(api, 'sample').mockResolvedValue({ name: 'Sample order', lines: [], choices: {} } as never)
  bodies = []
  vi.spyOn(api, 'preview').mockImplementation((async (body: any) => {
    bodies.push(body)
    return new Promise(() => {})
  }) as never)
}

function open(fill: object | null = null) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(PlanScreen as never, { fill }) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  return host
}

function leave() {
  mounted.splice(0).forEach(app => app.unmount())
  document.body.innerHTML = ''
}

const field = (key: string) => document.querySelector<HTMLInputElement>(`#one-${key}`)!.value
const label = (key: string) => document.querySelector<HTMLLabelElement>(`label[for="one-${key}"]`)!.textContent!.trim()
const sent = () => bodies.at(-1).one_run.site

// The answer is asked a quarter second after the last change.
async function answered() {
  await settle()
  await new Promise(resolve => setTimeout(resolve, 300))
  await settle()
}

afterEach(() => {
  leave()
  vi.restoreAllMocks()
  dropPlan()
  session.value = null
  units.value = 'imperial'
  i18n.global.locale.value = 'en'
})

describe('a one-run change with a unit, when the units switch moves', () => {
  it('shows 60 in as 152.4 cm, sends width_in 60 both ways, and reads 60 in again back in US units', async () => {
    admin()
    open({ name: 'Run again', profile_id: 1, choices: {}, lines: [LINE], one_run: { site: { width_in: 60, max_plies: 30, roll_length_yd: 150 } } })
    await answered()
    expect(field('width_in')).toBe('60')
    expect(sent()).toEqual({ width_in: 60, max_plies: 30, roll_length_yd: 150 })

    units.value = 'metric'
    await answered()
    expect(field('width_in')).toBe('152.4')
    // 150 yd × 0.9144 m/yd = 137.16 m
    expect(field('roll_length_yd')).toBe('137.16')
    // A count has no unit to convert or show.
    expect(field('max_plies')).toBe('30')
    expect(sent()).toEqual({ width_in: 60, max_plies: 30, roll_length_yd: 150 })
    expect(label('width_in')).toBe('Cuttable width cm')
    expect(label('roll_length_yd')).toBe('Roll length m')
    expect(label('max_plies')).toBe('Maximum plies')

    units.value = 'imperial'
    await answered()
    expect(field('width_in')).toBe('60')
    expect(field('roll_length_yd')).toBe('150')
    expect(label('width_in')).toBe('Cuttable width in')
    expect(sent()).toEqual({ width_in: 60, max_plies: 30, roll_length_yd: 150 })
  })

  it('names the unit in Spanish too', async () => {
    i18n.global.locale.value = 'es'
    units.value = 'metric'
    admin()
    open({ name: 'Run again', profile_id: 1, choices: {}, lines: [LINE], one_run: { site: { width_in: 60 } } })
    await answered()
    expect(field('width_in')).toBe('152.4')
    expect(label('width_in')).toBe(`${i18n.global.t('words.site.width_in.label')} cm`)
    expect(sent()).toEqual({ width_in: 60 })
  })
})

describe('a kept order\'s one-run change, when the units switch moved while away', () => {
  function kept(values: Partial<PlanDraft> = {}): PlanDraft {
    return {
      system: 'imperial',
      profileId: 1,
      name: 'Kept order',
      product: '',
      description: '',
      lines: [blankLine({ item: 'Tee', color: 'Navy', fabric_type: 'Body', quantity: '100', pieces_per_marker: '4', marker_length_yd: '5', perimeter_in: '60' })],
      mode: 'known',
      choices: { ...DEFAULT_CHOICES },
      sample: false,
      fromGuide: null,
      oneRunSite: { width_in: '60', max_plies: '30' },
      oneRunPick: '',
      keptFabric: {},
      covered: [],
      saved: null,
      ...values,
    }
  }

  it('comes back as 152.4 cm, sends width_in 60, and reads 60 in again when the switch moves back while away', async () => {
    admin()
    keepPlan('solo:solo', kept())
    units.value = 'metric'
    open()
    await answered()
    expect(field('width_in')).toBe('152.4')
    expect(field('max_plies')).toBe('30')
    expect(sent()).toEqual({ width_in: 60, max_plies: 30 })
    expect(label('width_in')).toBe('Cuttable width cm')
    expect(keptPlan('solo:solo')).toMatchObject({ system: 'metric', oneRunSite: { width_in: '152.4', max_plies: '30' } })
    leave()

    units.value = 'imperial'
    open()
    await answered()
    expect(field('width_in')).toBe('60')
    expect(label('width_in')).toBe('Cuttable width in')
    expect(sent()).toEqual({ width_in: 60, max_plies: 30 })
  })

  it('leaves a blank or unreadable value as typed, as the lines do', async () => {
    admin()
    keepPlan('solo:solo', kept({ oneRunSite: { width_in: '', roll_length_yd: 'abc' } }))
    units.value = 'metric'
    open()
    await settle()
    expect(field('width_in')).toBe('')
    expect(field('roll_length_yd')).toBe('abc')
  })
})
