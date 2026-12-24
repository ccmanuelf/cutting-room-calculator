import type { App } from 'vue'
import type { PlanDraft } from '@/lib/planKept'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import { i18n } from '@/i18n'
import { blankLine, DEFAULT_CHOICES } from '@/lib/order'
import { dropPlan, keepPlan, keptPlan } from '@/lib/planKept'
import { useUndoNote } from '@/composables/useUndoNote'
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
// The answer's parts are not drawn: a saved answer here is a stand-in, as in plan-kept.test.ts.
vi.mock('@/components/cutting/Meters.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/Tiles.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/Flow.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/Fabric.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/MarkerList.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/LayPlan.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/Minutes.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/MathView.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/SettingsUsed.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))

const SETTINGS = {
  version: 1,
  settings: {
    max_plies: { value: 32, unit: 'count', label: 'Maximum plies', source: 'default', note: '' },
    width_in: { value: 60, unit: 'in', label: 'Cuttable width', source: 'default', note: '' },
    roll_length_yd: { value: 150, unit: 'yd', label: 'Roll length', source: 'default', note: '' },
    cut_min_per_in: { value: 0.04, unit: 'min/in', label: 'Cutting, per inch of perimeter', source: 'default', note: '' },
    marker_cost_per_yd: { value: 1, unit: '$/yd', label: 'Marker paper and printing', source: 'default', note: '' },
    plan_year: { value: 2027, unit: 'year', label: 'Plan year', source: 'default', note: '' },
  },
}
const LINE = { item: 'Tee', color: 'Navy', fabric_type: 'Body', quantity: 100, pieces_per_marker: 4, marker_length_yd: 5, perimeter_in: 60 }

// A test that waits for several answers in a row (each a quarter second after the last change, then settled).
const LONG = 20000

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

describe('a rate per length, when the units switch moves', () => {
  // Known answers, from the exact factors in lib/units.ts: 0.04 min/in ÷ 2.54 cm/in = 0.015748 min/cm, and
  // 1 $/yd ÷ 0.9144 m/yd = 1.093613 $/m, each rounded to 6 decimals as every converted field is.
  it('shows 0.04 min/in as 0.015748 min/cm and 1 $/yd as 1.093613 $/m, sends about the stored value, and reads the US value back exactly', async () => {
    admin()
    open({ name: 'Run again', profile_id: 1, choices: {}, lines: [LINE], one_run: { site: { cut_min_per_in: 0.04, marker_cost_per_yd: 1 } } })
    await answered()
    expect(field('cut_min_per_in')).toBe('0.04')
    expect(sent()).toEqual({ cut_min_per_in: 0.04, marker_cost_per_yd: 1 })

    units.value = 'metric'
    await answered()
    expect(field('cut_min_per_in')).toBe('0.015748')
    expect(field('marker_cost_per_yd')).toBe('1.093613')
    expect(label('cut_min_per_in')).toBe('Cutting, per inch of perimeter min/cm')
    expect(label('marker_cost_per_yd')).toBe('Marker paper and printing $/m')
    // The request carries the stored units: 0.015748 × 2.54 and 1.093613 × 0.9144, within the 6-decimal rounding.
    expect(sent().cut_min_per_in).toBeCloseTo(0.04, 6)
    expect(sent().marker_cost_per_yd).toBeCloseTo(1, 5)

    units.value = 'imperial'
    await answered()
    expect(field('cut_min_per_in')).toBe('0.04')
    expect(field('marker_cost_per_yd')).toBe('1')
    expect(sent()).toEqual({ cut_min_per_in: 0.04, marker_cost_per_yd: 1 })
  })
})

describe('a one-run row whose unit would only repeat its name', () => {
  it('reads "Plan year", not "Plan year year", in English and in Spanish, and sends the year as typed', async () => {
    admin()
    open({ name: 'Run again', profile_id: 1, choices: {}, lines: [LINE], one_run: { site: { plan_year: 2027, width_in: 60 } } })
    await answered()
    expect(label('plan_year')).toBe('Plan year')
    // A unit that says something more stays.
    expect(label('width_in')).toBe('Cuttable width in')
    expect(sent()).toEqual({ plan_year: 2027, width_in: 60 })

    i18n.global.locale.value = 'es'
    await answered()
    expect(label('plan_year')).toBe(i18n.global.t('words.site.plan_year.label'))
  })
})

describe('Undo after the units switch moved', () => {
  const lengths = () => [1, 2].map(n => document.querySelector<HTMLInputElement>(`[data-testid="line-${n}"] input[id$="marker_length_yd"]`)?.value)
  const sentLengths = () => bodies.at(-1).lines.map((l: any) => l.marker_length_yd)
  const two = { name: 'Run again', profile_id: 1, choices: {}, lines: [LINE, { ...LINE, item: 'Polo', marker_length_yd: 6 }], one_run: { site: { width_in: 60 } } }

  it('brings a removed line back in the units shown now: 4.572 and 5.4864 m on screen, 5 and 6 yd sent', async () => {
    admin()
    open(two)
    await answered()
    expect(lengths()).toEqual(['5', '6'])
    document.querySelector<HTMLButtonElement>('[aria-label="Remove line 2"]')!.click()
    await answered()
    expect(lengths()).toEqual(['5', undefined])

    units.value = 'metric'
    await answered()
    expect(lengths()).toEqual(['4.572', undefined])
    useUndoNote().undo()
    await answered()
    // 5 yd × 0.9144 m/yd = 4.572 m; 6 yd × 0.9144 m/yd = 5.4864 m (exact, lib/units.ts).
    expect(lengths()).toEqual(['4.572', '5.4864'])
    expect(sentLengths()).toEqual([5, 6])
    expect(field('width_in')).toBe('152.4')
    expect(sent()).toEqual({ width_in: 60 })
  }, LONG)

  it('brings back the one-run changes Load sample order replaced, with their kept clash and note, in the units shown now', async () => {
    admin()
    // A run saved before Dec 23: one fabric type's width now covers every line; two fabric types gave maximum plies
    // different values, sent as kept (lib/oneRunKept.ts).
    open({ ...two, one_run: { fabric_types: { Body: { width_in: 60 }, Lining: { max_plies: 20 }, Pocket: { max_plies: 24 } } } })
    await answered()
    expect(field('width_in')).toBe('60')
    expect(document.querySelector('[data-testid="one-run-covered"]')).not.toBeNull()
    const keptClash = { Lining: { max_plies: 20 }, Pocket: { max_plies: 24 } }
    expect(bodies.at(-1).one_run).toEqual({ site: { width_in: 60 }, fabric_types: keptClash })

    document.querySelector<HTMLButtonElement>('[data-testid="load-sample"]')!.click()
    await answered()
    expect(useUndoNote().current.value?.text).toBe('Sample order loaded')
    expect(document.querySelector('#one-width_in')).toBeNull()
    expect(document.querySelector('[data-testid="one-run-covered"]')).toBeNull()

    units.value = 'metric'
    await answered()
    useUndoNote().undo()
    await answered()
    expect(field('width_in')).toBe('152.4')
    expect(lengths()).toEqual(['4.572', '5.4864'])
    expect(document.querySelector('[data-testid="one-run-covered"]')).not.toBeNull()
    expect(bodies.at(-1).one_run).toEqual({ site: { width_in: 60 }, fabric_types: keptClash })
    expect(sentLengths()).toEqual([5, 6])
  }, LONG)
})

describe('a saved order, when the units switch moves', () => {
  it('still reads Saved and keeps its saved state; an edit after makes a new answer', async () => {
    admin()
    const ANSWER = { id: null, output: { order: { quantity: 100 } }, math: [], differs_from_default: [], settings_used: [] }
    vi.spyOn(api, 'preview').mockResolvedValue(ANSWER as never)
    const run = vi.spyOn(api, 'run').mockResolvedValue({ ...ANSWER, id: 7, settings_version: 1 } as never)
    const saveButton = () => document.querySelector<HTMLButtonElement>('[data-testid="save"]')!
    open({ name: 'Run again', profile_id: 1, choices: {}, lines: [LINE], one_run: { site: { width_in: 60 } } })
    await answered()
    saveButton().click()
    await answered()
    expect(saveButton().textContent).toBe('Saved')

    units.value = 'metric'
    await answered()
    // The fields now read metres and centimetres, but the order is the one saved.
    expect(field('width_in')).toBe('152.4')
    expect(saveButton().textContent).toBe('Saved')
    expect(keptPlan('solo:solo')!.saved).toEqual({ id: 7, version: 1 })
    units.value = 'imperial'
    await answered()
    expect(saveButton().textContent).toBe('Saved')
    expect(run).toHaveBeenCalledTimes(1)

    const width = document.querySelector<HTMLInputElement>('#one-width_in')!
    width.value = '58'
    width.dispatchEvent(new Event('input'))
    await answered()
    expect(saveButton().textContent).toBe('Save result')
    expect(keptPlan('solo:solo')!.saved).toBeNull()
  }, LONG)
})
