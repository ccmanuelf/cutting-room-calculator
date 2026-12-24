import type { App } from 'vue'
import type { PlanDraft } from '@/lib/planKept'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import { i18n } from '@/i18n'
import { blankLine, DEFAULT_CHOICES } from '@/lib/order'
import { convertLengths, dropPlan, keepPlan, keptPlan, planOwner } from '@/lib/planKept'
import { session, signOut } from '@/lib/session'
import { units } from '@/lib/units'
import PlanScreen from '@/screens/PlanScreen.vue'

// Plan an order keeps the order being typed outside its screen (the owner, Dec 24: "keep the order and proceed"), for
// one person at a time, in this page's memory, dropped on sign-out.

function draft(values: Partial<PlanDraft> = {}): PlanDraft {
  return {
    system: 'imperial',
    profileId: 1,
    name: 'Kept order',
    product: 'Tote T-1',
    description: 'Typed, never saved',
    lines: [blankLine({ item: 'Tote bag', color: 'Olive', fabric_type: 'Canvas', quantity: '500', pieces_per_marker: '10', marker_length_yd: '6', perimeter_in: '40' })],
    mode: 'known',
    choices: { ...DEFAULT_CHOICES, ticketing: 'piece', horizon_shifts: 3 },
    sample: false,
    fromGuide: null,
    oneRunSite: { max_plies: '30', marker_making_on: true },
    oneRunPick: '',
    keptFabric: {},
    covered: [],
    ...values,
  }
}

describe('the order kept for Plan an order', () => {
  afterEach(() => dropPlan())

  it('gives the order back to the person who left it, as it was left', () => {
    const left = draft()
    keepPlan('team:ana', left)
    expect(keptPlan('team:ana')).toEqual(left)
    // Asked again, it is still there: coming back to the tab twice shows it twice.
    expect(keptPlan('team:ana')).toEqual(left)
  })

  it('is a copy: later edits on the screen, or on what was given back, never change what is kept', () => {
    const left = draft()
    keepPlan('solo:solo', left)
    left.lines[0].values.item = 'Changed after'
    left.oneRunSite.max_plies = '99'
    const back = keptPlan('solo:solo')!
    expect(back.lines[0].values.item).toBe('Tote bag')
    back.choices.horizon_shifts = 5
    expect(keptPlan('solo:solo')!.choices.horizon_shifts).toBe(3)
    expect(keptPlan('solo:solo')!.oneRunSite).toEqual({ max_plies: '30', marker_making_on: true })
  })

  it('never shows one person\'s order to another, and drops it when someone else asks', () => {
    keepPlan('team:ana', draft())
    expect(keptPlan('team:beto')).toBeNull()
    expect(keptPlan('team:ana')).toBeNull()
    // Solo and team are different people too, the way the quick answer keys its order.
    keepPlan('solo:solo', draft())
    expect(keptPlan('team:solo')).toBeNull()
  })

  it('keeps one order: the newest replaces the one before', () => {
    keepPlan('team:ana', draft({ name: 'First' }))
    keepPlan('team:ana', draft({ name: 'Second' }))
    expect(keptPlan('team:ana')!.name).toBe('Second')
  })

  it('is dropped by dropPlan and by signing out', async () => {
    keepPlan('team:ana', draft())
    dropPlan()
    expect(keptPlan('team:ana')).toBeNull()
    keepPlan('team:ana', draft())
    vi.spyOn(api, 'logout').mockResolvedValue(undefined as never)
    vi.spyOn(api, 'session').mockResolvedValue({ mode: 'team', signed_in: false } as never)
    await signOut()
    expect(keptPlan('team:ana')).toBeNull()
    vi.restoreAllMocks()
  })

  it('keys the order by the mode and the name signed in', () => {
    expect(planOwner({ mode: 'team', username: 'ana' } as never)).toBe('team:ana')
    expect(planOwner({ mode: 'solo', username: 'solo' } as never)).toBe('solo:solo')
    expect(planOwner(null)).toBe(':')
  })

  it('converts the kept lengths when the units changed while away, as the switch does on the screen', () => {
    const lines = [blankLine({ marker_length_yd: '1', perimeter_in: '10', quantity: '500', yd_per_piece: '2', marker: 'M1' })]
    convertLengths(lines, 'known', 'imperial', 'metric')
    expect(lines[0].values.marker_length_yd).toBe('0.9144')
    expect(lines[0].values.perimeter_in).toBe('25.4')
    // Not a length, or a length the mode does not show: as typed.
    expect(lines[0].values.quantity).toBe('500')
    expect(lines[0].values.yd_per_piece).toBe('2')
    expect(lines[0].values.marker).toBe('M1')
    convertLengths(lines, 'known', 'metric', 'imperial')
    expect(lines[0].values.marker_length_yd).toBe('1')
    expect(lines[0].values.perimeter_in).toBe('10')
    // Blank or unreadable stays as typed.
    const odd = [blankLine({ marker_length_yd: '', perimeter_in: 'abc' })]
    convertLengths(odd, 'known', 'imperial', 'metric')
    expect(odd[0].values).toMatchObject({ marker_length_yd: '', perimeter_in: 'abc' })
  })
})

// The screen itself: an edit survives the screen being taken off the page and opened again, with settings read fresh.
describe('Plan an order opened again', () => {
  const mounted: App[] = []
  afterEach(() => {
    mounted.splice(0).forEach(app => app.unmount())
    vi.restoreAllMocks()
    dropPlan()
    session.value = null
    units.value = 'imperial'
    document.body.innerHTML = ''
  })

  async function settle() {
    for (let i = 0; i < 10; i++) {
      await new Promise(resolve => setTimeout(resolve, 20))
      await nextTick()
    }
  }
  function open() {
    const host = document.createElement('div')
    document.body.append(host)
    const app = createApp({ render: () => h(PlanScreen as never, { fill: null }) }).use(i18n)
    app.mount(host)
    mounted.push(app)
    return { host, app }
  }

  it('shows the order as it was left, reads the settings again and does not load the last saved order', async () => {
    session.value = { mode: 'solo', username: 'solo', can_run: true, configurator: false } as never
    vi.spyOn(api, 'profiles').mockResolvedValue([{ id: 1, name: 'Site A' }] as never)
    const settings = vi.spyOn(api, 'settings').mockResolvedValue({ settings: {} } as never)
    const last = vi.spyOn(api, 'lastInputs').mockResolvedValue({ name: 'Saved', lines: [{ item: 'Saved item', color: 'Red', fabric_type: 'Body', quantity: 10, pieces_per_marker: 2, marker_length_yd: 3, perimeter_in: 20 }], choices: {} } as never)
    vi.spyOn(api, 'preview').mockImplementation((() => new Promise(() => {})) as never)

    const first = open()
    await settle()
    const item = () => document.querySelector<HTMLInputElement>('[data-testid="line-1"] input')!
    expect(item().value).toBe('Saved item')
    item().value = 'Typed, not saved'
    item().dispatchEvent(new Event('input'))
    await settle()
    first.app.unmount()
    mounted.splice(0)
    document.body.innerHTML = ''
    const settingsReads = settings.mock.calls.length
    const lastReads = last.mock.calls.length

    // Units changed while the screen was away: the kept lengths follow, as on the screen.
    units.value = 'metric'
    open()
    await settle()
    expect(item().value).toBe('Typed, not saved')
    expect(document.querySelector<HTMLInputElement>('[data-testid="line-1"] input[id$="marker_length_yd"]')!.value).toBe('2.7432')
    expect(settings.mock.calls.length).toBeGreaterThan(settingsReads)
    expect(last.mock.calls.length).toBe(lastReads)
  })

  it('opens another person\'s screen on their own start, not on the order kept for someone else', async () => {
    vi.spyOn(api, 'profiles').mockResolvedValue([{ id: 1, name: 'Site A' }] as never)
    vi.spyOn(api, 'settings').mockResolvedValue({ settings: {} } as never)
    vi.spyOn(api, 'lastInputs').mockResolvedValue({ name: 'Saved', lines: [{ item: 'Saved item', color: 'Red', fabric_type: 'Body', quantity: 10, pieces_per_marker: 2, marker_length_yd: 3, perimeter_in: 20 }], choices: {} } as never)
    vi.spyOn(api, 'preview').mockImplementation((() => new Promise(() => {})) as never)
    keepPlan('team:ana', draft())
    session.value = { mode: 'team', username: 'beto', signed_in: true, can_run: true, configurator: false } as never
    open()
    await settle()
    expect(document.querySelector<HTMLInputElement>('[data-testid="line-1"] input')!.value).toBe('Saved item')
    expect(keptPlan('team:ana')).toBeNull()
  })
})
