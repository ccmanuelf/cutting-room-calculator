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
import { useUndoNote } from '@/composables/useUndoNote'
import PlanScreen from '@/screens/PlanScreen.vue'

// The answer's own pieces are drawn by their own tests; here they stand empty, so a made-up answer can reach the
// screen and its Save button (the answer slot's actions) is the real one.
vi.mock('@/components/cutting/PlanAnswer.vue', async () => {
  const { defineComponent, h } = await import('vue')
  return { default: defineComponent({ props: ['view'], setup: (_, { slots }) => () => h('div', [slots.note?.(), slots.actions?.()]) }) }
})
vi.mock('@/components/cutting/Meters.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/Tiles.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/Flow.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/Fabric.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/MarkerList.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/LayPlan.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/Minutes.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/MathView.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/components/cutting/SettingsUsed.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))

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
    saved: null,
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
    i18n.global.locale.value = 'en'
    useUndoNote().close(false)
    document.body.innerHTML = ''
  })
  function leave() {
    mounted.splice(0).forEach(app => app.unmount())
    document.body.innerHTML = ''
  }
  const SAVED_INPUTS = { name: 'Saved', lines: [{ item: 'Saved item', color: 'Red', fabric_type: 'Body', quantity: 10, pieces_per_marker: 2, marker_length_yd: 3, perimeter_in: 20 }, { item: 'Second item', color: 'Blue', fabric_type: 'Body', quantity: 10, pieces_per_marker: 2, marker_length_yd: 3, perimeter_in: 20 }], choices: {} }
  function solo(settings: { version: number } = { version: 3 }) {
    session.value = { mode: 'solo', username: 'solo', can_run: true, configurator: false } as never
    vi.spyOn(api, 'profiles').mockResolvedValue([{ id: 1, name: 'Site A' }] as never)
    const read = vi.spyOn(api, 'settings').mockResolvedValue({ ...settings, settings: {} } as never)
    vi.spyOn(api, 'lastInputs').mockResolvedValue(SAVED_INPUTS as never)
    return read
  }
  const item = (n = 1) => document.querySelector<HTMLInputElement>(`[data-testid="line-${n}"] input`)!

  async function settle() {
    for (let i = 0; i < 10; i++) {
      await new Promise(resolve => setTimeout(resolve, 20))
      await nextTick()
    }
  }
  function open(fill: object | null = null, onFilled?: () => void) {
    const host = document.createElement('div')
    document.body.append(host)
    const app = createApp({ render: () => h(PlanScreen as never, { fill, onFilled }) }).use(i18n)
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

  it('closes its Undo note, without undoing, when the screen is taken off the page; another screen\'s note stays', async () => {
    solo()
    vi.spyOn(api, 'preview').mockImplementation((() => new Promise(() => {})) as never)
    const note = useUndoNote()
    open()
    await settle()
    expect(item(2).value).toBe('Second item')
    document.querySelector<HTMLButtonElement>('[aria-label="Remove line 2"]')!.click()
    await settle()
    expect(note.current.value?.text).toBe('Line 2 removed')
    leave()
    // The note is gone with the screen, so no Undo is left that would restore nothing.
    expect(note.current.value).toBeNull()
    open()
    await settle()
    expect(document.querySelector('[data-testid="line-2"]')).toBeNull()
    expect(item().value).toBe('Saved item')
    // A note some other screen showed is not the planner's to close.
    const other = { text: 'Quick answer note', undoLabel: 'Undo', undo: () => {} }
    note.show(other)
    leave()
    expect(note.current.value?.text).toBe('Quick answer note')
  })

  it('brings a kept sample back in the language the page reads now', async () => {
    session.value = { mode: 'solo', username: 'solo', can_run: true, configurator: false } as never
    vi.spyOn(api, 'profiles').mockResolvedValue([{ id: 1, name: 'Site A' }] as never)
    vi.spyOn(api, 'settings').mockResolvedValue({ version: 1, settings: {} } as never)
    vi.spyOn(api, 'lastInputs').mockResolvedValue({} as never)
    vi.spyOn(api, 'sample').mockResolvedValue({
      name: 'Sample order',
      product: 'Crew-neck sweatshirt, style S-100',
      description: 'Made-up product for the published sample order',
      lines: [{ item: 'Sweatshirt', color: 'Heather', fabric_type: 'Body', quantity: 600, pieces_per_marker: 8, marker_length_yd: 8.749, perimeter_in: 400 }],
      choices: {},
    } as never)
    vi.spyOn(api, 'preview').mockImplementation((() => new Promise(() => {})) as never)
    open()
    await settle()
    const field = (key: string) => document.querySelector<HTMLInputElement>(`[data-testid="line-1"] input[id$="${key}"]`)!.value
    expect(field('item')).toBe('Sweatshirt')
    expect(keptPlan('solo:solo')!.sample).toBe(true)
    leave()

    i18n.global.locale.value = 'es'
    open()
    await settle()
    expect(field('item')).toBe('Sudadera')
    expect(field('color')).toBe('Jaspeado')
    expect(field('fabric_type')).toBe('Cuerpo')
    const kept = keptPlan('solo:solo')!
    expect(kept).toMatchObject({ sample: true, name: 'Orden de muestra', product: 'Sudadera de cuello redondo, estilo S-100', description: 'Producto inventado para la orden de muestra publicada' })
    // Still the sample: it stays the sample, and back in English it reads English again.
    leave()
    i18n.global.locale.value = 'en'
    open()
    await settle()
    expect(field('item')).toBe('Sweatshirt')
    expect(keptPlan('solo:solo')).toMatchObject({ sample: true, name: 'Sample order' })
  })

  it('opens a fill (Try it, Run again) in place of the order kept for this person', async () => {
    solo()
    vi.spyOn(api, 'preview').mockImplementation((() => new Promise(() => {})) as never)
    keepPlan('solo:solo', draft())
    const filled = vi.fn()
    open({ name: 'Guide example', lines: [{ item: 'Guide item', color: 'Navy', fabric_type: 'Body', quantity: 100, pieces_per_marker: 4, marker_length_yd: 5, perimeter_in: 60 }], choices: {}, guide: { pliesSkipped: false } }, filled)
    await settle()
    expect(item().value).toBe('Guide item')
    expect(filled).toHaveBeenCalledTimes(1)
    // The fill is now the order kept, and the order kept before it is gone.
    expect(keptPlan('solo:solo')).toMatchObject({ name: 'Guide example', fromGuide: { pliesSkipped: false } })
    expect(keptPlan('solo:solo')!.lines.map(l => l.values.item)).toEqual(['Guide item'])
  })

  describe('a saved order brought back', () => {
    const ANSWER = { id: null, output: { order: { quantity: 20 } }, math: [], differs_from_default: [], settings_used: [] }
    function answering() {
      vi.spyOn(api, 'preview').mockResolvedValue(ANSWER as never)
      return vi.spyOn(api, 'run').mockResolvedValue({ ...ANSWER, id: 7, settings_version: 3 } as never)
    }
    const saveButton = () => document.querySelector<HTMLButtonElement>('[data-testid="save"]')!
    // The answer is asked a quarter second after the last edit.
    async function answered() {
      await settle()
      await new Promise(resolve => setTimeout(resolve, 300))
      await settle()
    }
    async function saveAndLeave() {
      open()
      await answered()
      saveButton().click()
      await answered()
      expect(saveButton().textContent).toBe('Saved')
      leave()
    }

    it('still reads Saved, and a second press saves no copy', async () => {
      solo()
      const run = answering()
      await saveAndLeave()
      expect(run).toHaveBeenCalledTimes(1)
      expect(keptPlan('solo:solo')!.saved).toEqual({ id: 7, version: 3 })
      open()
      await answered()
      expect(saveButton().textContent).toBe('Saved')
      expect(saveButton().disabled).toBe(true)
      // Its downloads are the saved result's, as before the trip.
      expect(document.querySelector('[data-testid="exports"]')).not.toBeNull()
      saveButton().click()
      await answered()
      expect(run).toHaveBeenCalledTimes(1)
      // An edit after coming back makes a new answer, and Save works again.
      item().value = 'Edited after'
      item().dispatchEvent(new Event('input'))
      await answered()
      expect(saveButton().textContent).toBe('Save result')
      expect(keptPlan('solo:solo')!.saved).toBeNull()
      saveButton().click()
      await answered()
      expect(run).toHaveBeenCalledTimes(2)
    })

    it('reads Save result again when Settings saved a new version meanwhile', async () => {
      const read = solo()
      const run = answering()
      await saveAndLeave()
      read.mockResolvedValue({ version: 4, settings: {} } as never)
      open()
      await answered()
      expect(saveButton().textContent).toBe('Save result')
      expect(saveButton().disabled).toBe(false)
      saveButton().click()
      await answered()
      expect(run).toHaveBeenCalledTimes(2)
    })

    it('reads Save result again when the order was edited before leaving', async () => {
      solo()
      answering()
      await saveAndLeave()
      open()
      await answered()
      item().value = 'Edited'
      item().dispatchEvent(new Event('input'))
      await answered()
      leave()
      open()
      await answered()
      expect(item().value).toBe('Edited')
      expect(saveButton().textContent).toBe('Save result')
    })
  })
})
