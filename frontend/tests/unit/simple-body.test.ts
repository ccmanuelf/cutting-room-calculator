import type { RunBody } from '@/api'
import type { BaseLine, CutMarker, SampleAbout, SimpleOrder, SimpleRow } from '@/lib/simple'
import type { System } from '@/lib/units'
import { describe, expect, it } from 'vitest'
import { checkLine, countedLines, formFromFill, isBlank, planBody } from '@/lib/order'
import { convertLength, markerProblems, readOrder, sampleMarker, simpleBody, simpleFill, SIZE_KEYS } from '@/lib/simple'
import { fromShown, toShown } from '@/lib/units'

// The simple screen sends the full planner's own request for the same order (the builder brief, Dec 23: "the body the
// simple screen sends equals the body the full planner sends for the same order"). The planner's side is the form
// "Open the full planner" opens, untouched: the fill becomes its form the way PlanScreen.vue's apply does it
// (formFromFill, lengths shown in the page's units and rounded as its fields show them), its own field checks decide
// which lines are complete (checkLine and countedLines, as its computed values do), and planBody makes the request,
// turning shown lengths back into yards (toStored). Nothing is typed again on the planner's side (review finding,
// Dec 23: a marker typed with more than 6 decimals was not the same order there).

const FABRICS = ['Body', 'Main', 'Lining', 'Vinyl or upholstery']

function plannerBody(order: SimpleOrder, lang: string, configurator: boolean, system: System): { body: RunBody | null, partial: number[] } {
  const fill = simpleFill(order, 7, lang, system)
  const form = formFromFill(fill, (v, u) => toShown(v, u, system) as number, lang)
  const complete = (l: typeof form.lines[number]) => Object.keys(checkLine(l, form.mode, form.lines, FABRICS, configurator)).length === 0
  const counted = countedLines(form.lines, complete)
  const partial = form.lines.map((l, i) => (!isBlank(l) && !counted.includes(l) ? i + 1 : 0)).filter(Boolean)
  const body = counted.length ? planBody({ ...form, profileId: fill.profile_id, configurator }, counted, (v, u) => fromShown(v, u, system) as number) : null
  return { body, partial }
}

// A small seeded generator, so every run checks the same orders and a failure can be repeated.
function generator(seed: number) {
  let a = seed >>> 0
  const next = () => {
    a = (a + 0x6D2B79F5) >>> 0
    let x = Math.imul(a ^ (a >>> 15), 1 | a)
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296
  }
  const int = (lo: number, hi: number) => lo + Math.floor(next() * (hi - lo + 1))
  const pick = <T>(list: readonly T[]) => list[int(0, list.length - 1)]!
  return { next, int, pick }
}

const BASE: BaseLine = { item: 'Sweatshirt', fabric_type: 'Body', pieces_per_marker: 8, marker_length_yd: 8.749, perimeter_in: 120, drill_holes: 0, panels: 1 }
const ABOUT: SampleAbout = { name: 'Sample order', product: 'Crew-neck sweatshirt, style S-100', description: 'Made-up product for the published sample order' }
const SAMPLE_MARKER: CutMarker = { length: '8.749', perMarker: '8' }
const sampleRows = (): SimpleRow[] => [{ id: 1, color: 'Heather', total: '1378', split: false, sizes: {} }]
const own = (rows: SimpleRow[], marker: CutMarker = SAMPLE_MARKER, horizon = 1): SimpleOrder => ({ base: BASE, about: ABOUT, marker, rows, horizon, sample: false })

function randomMarker(g: ReturnType<typeof generator>, system: System): CutMarker {
  // Lengths with up to 9 decimals, a comma for decimals, spaces, and the values the planner's checks turn down: blank,
  // 0, negative and unreadable; garments per marker whole, or not.
  const length = g.next() < 0.8
    ? String(Number((g.next() * 30 + 0.05).toFixed(g.int(0, 9))))
    : g.pick(['', ' ', '0', '0.0', '-2', 'abc', '8,5', ' 7.25 ', '12.', '1e3'])
  const perMarker = g.next() < 0.8
    ? String(g.int(1, 80))
    : g.pick(['', '0', '-1', '2.5', 'x', ' 12 ', '1,000', '3,0'])
  return { length: system === 'metric' && g.next() < 0.2 ? sampleMarker(BASE, 'metric').length : length, perMarker }
}

function randomOrder(g: ReturnType<typeof generator>, n: number, system: System): SimpleOrder {
  // The sample as it loads, untouched, with any due date, its marker shown in the page's units: it keeps its own
  // 40 maximum plies.
  if (n % 10 === 0)
    return { base: BASE, about: ABOUT, marker: sampleMarker(BASE, system), rows: sampleRows(), horizon: g.int(1, 5), sample: true }
  const marker = n % 4 === 0 ? sampleMarker(BASE, system) : randomMarker(g, system)
  const count = () => g.pick(['', '0', '1', '7', '1378', '1,378', ' 250 ', '12.5', 'abc', '-3', '999999', '1000000', '1000001', String(g.int(1, 50000)), String(g.int(1, 200))])
  const rows: SimpleRow[] = Array.from({ length: g.int(1, 6) }, (_, i) => {
    const split = g.next() < 0.3
    const sizes = split && g.next() < 0.7
      ? Object.fromEntries(SIZE_KEYS.filter(() => g.next() < 0.6).map(k => [k, g.pick(['', '0', '12', '300', '7.5', String(g.int(1, 4000))])]))
      : {}
    return { id: i + 1, color: g.pick(['', '  ', 'Navy', 'Heather', 'Red', 'Jaspeado', 'Black ', 'Navy']), total: count(), split, sizes }
  })
  return { base: BASE, about: ABOUT, marker, rows, horizon: g.int(1, 5), sample: false }
}

describe('the simple screen sends the full planner\'s request', () => {
  it('for 600 generated orders, small, large and incomplete, with varied markers in yards and meters, in both languages and for every role', () => {
    const g = generator(20261223)
    let compared = 0
    let withBody = 0
    let metricWithBody = 0
    let markerTurnedDown = 0
    let differ = 0
    for (let n = 0; n < 600; n++) {
      const system: System = n % 3 === 1 ? 'metric' : 'imperial'
      const order = randomOrder(g, n, system)
      const markerBad = Object.keys(markerProblems(order.marker, system)).length > 0
      for (const lang of ['en', 'es']) {
        for (const configurator of [false, true]) {
          const planner = plannerBody(order, lang, configurator, system)
          const simple = simpleBody(order, 7, lang, system)
          compared++
          if (simple)
            withBody++
          if (simple && system === 'metric')
            metricWithBody++
          if (markerBad)
            markerTurnedDown++
          if (JSON.stringify(simple) !== JSON.stringify(planner.body))
            differ++
          expect(simple, `order ${n}, ${lang}, ${system}`).toEqual(planner.body)
          // The lines the answer leaves out ("at least") are the lines the planner leaves out; a marker the planner's
          // checks turn down leaves the whole answer out on both.
          if (!markerBad)
            expect(readOrder(order.rows).skipped, `order ${n}, ${lang}, ${system}`).toEqual(planner.partial)
        }
      }
    }
    expect(differ).toBe(0)
    expect(compared).toBe(2400)
    expect(withBody).toBeGreaterThan(800)
    expect(metricWithBody).toBeGreaterThan(200)
    expect(markerTurnedDown).toBeGreaterThan(200)
  })

  it('sends the sample as the sample, in English, with its due date', () => {
    const body = simpleBody({ base: BASE, about: ABOUT, marker: SAMPLE_MARKER, rows: sampleRows(), horizon: 3, sample: true }, 1, 'es', 'imperial')
    expect(body).toEqual({
      profile_id: 1,
      name: 'Sample order',
      product: 'Crew-neck sweatshirt, style S-100',
      description: 'Made-up product for the published sample order',
      lines: [{ item: 'Sweatshirt', color: 'Heather', fabric_type: 'Body', quantity: 1378, pieces_per_marker: 8, marker_length_yd: 8.749, perimeter_in: 120, drill_holes: 0, panels: 1, line_no: 1 }],
      choices: { overproduction_allowed: false, ticketing: 'stack', optimize: 'fewest_spreads', horizon_shifts: 3, keep_styles_together: true, sample: true },
      one_run: undefined,
    })
  })

  it('shows the sample\'s marker in meters as the planner does, and sends it back as the sample (backend/app/sample.py: within 1e-6)', () => {
    expect(sampleMarker(BASE, 'imperial')).toEqual({ length: '8.749', perMarker: '8' })
    const metric = sampleMarker(BASE, 'metric')
    expect(metric).toEqual({ length: '8.000086', perMarker: '8' })
    expect(convertLength(metric.length, 'metric', 'imperial')).toBe('8.749')
    const line = simpleBody({ base: BASE, about: ABOUT, marker: metric, rows: sampleRows(), horizon: 1, sample: true }, 1, 'en', 'metric')!.lines[0]!
    expect(Math.abs(Number(line.marker_length_yd) - 8.749)).toBeLessThan(1e-6 * 8.749)
    expect(Math.abs(Number(line.perimeter_in) - 120)).toBeLessThan(1e-6 * 120)
  })

  it('puts the typed marker on every color, with a generic item and no style, in the page\'s units', () => {
    const rows: SimpleRow[] = [
      { id: 1, color: 'Navy', total: '600', split: false, sizes: {} },
      { id: 2, color: 'Red', total: '999', split: true, sizes: { s: '100', m: '1,200', xxl: '5' } },
    ]
    const body = simpleBody(own(rows, { length: '6.25', perMarker: '6' }), 1, 'en', 'imperial')!
    expect(body.lines).toEqual([
      { item: 'Garment', color: 'Navy', fabric_type: 'Body', quantity: 600, pieces_per_marker: 6, marker_length_yd: 6.25, perimeter_in: 120, drill_holes: 0, panels: 1, line_no: 1 },
      { item: 'Garment', color: 'Red', fabric_type: 'Body', quantity: 1305, pieces_per_marker: 6, marker_length_yd: 6.25, perimeter_in: 120, drill_holes: 0, panels: 1, line_no: 2 },
    ])
    expect([body.name, body.product, body.description]).toEqual(['', '', ''])
    expect(body.choices.sample).toBe(false)
    expect(simpleBody(own(rows, { length: '6.25', perMarker: '6' }), 1, 'es', 'imperial')!.lines[0]!.item).toBe('Prenda')
    // 8 m typed under the metric switch goes as 8 ÷ 0.9144 yd, the way the planner's marker-length field sends it.
    const metric = simpleBody(own(rows, { length: '8', perMarker: '6' }), 1, 'en', 'metric')!
    expect(metric.lines[0]!.marker_length_yd).toBe(8 / 0.9144)
    // Open the full planner gets the same marker in yards.
    expect(simpleFill(own(rows, { length: '8', perMarker: '6' }), 1, 'en', 'metric').lines![0]).toMatchObject({ marker_length_yd: 8 / 0.9144, pieces_per_marker: 6, item: 'Garment' })
  })

  it('leaves the answer out for a marker the planner\'s own checks turn down, with the planner\'s words', () => {
    const rows: SimpleRow[] = [{ id: 1, color: 'Navy', total: '600', split: false, sizes: {} }]
    const cases: [CutMarker, ReturnType<typeof markerProblems>][] = [
      [{ length: '', perMarker: '8' }, { length: 'needed' }],
      [{ length: '0', perMarker: '8' }, { length: 'aboveZero' }],
      [{ length: 'abc', perMarker: '8' }, { length: 'notNumber' }],
      [{ length: '-3', perMarker: '8' }, { length: 'negative' }],
      [{ length: '8.749', perMarker: '' }, { perMarker: 'needed' }],
      [{ length: '8.749', perMarker: '0' }, { perMarker: 'aboveZero' }],
      [{ length: '8.749', perMarker: '2.5' }, { perMarker: 'whole' }],
      [{ length: '8.749', perMarker: 'six' }, { perMarker: 'notNumber' }],
    ]
    for (const [marker, problems] of cases) {
      expect(markerProblems(marker, 'imperial'), JSON.stringify(marker)).toEqual(problems)
      expect(simpleBody(own(rows, marker), 1, 'en', 'imperial'), JSON.stringify(marker)).toBeNull()
    }
    expect(markerProblems({ length: '8,5', perMarker: '6' }, 'imperial')).toEqual({})
    // A length the planner's field would read as 0 once rounded to its 6 decimals is 0 here too.
    expect(markerProblems({ length: '0.0000004', perMarker: '6' }, 'imperial')).toEqual({ length: 'aboveZero' })
    expect(simpleBody(own(rows, { length: '0.0000004', perMarker: '6' }), 1, 'en', 'imperial')).toBeNull()
  })

  it('sends a marker typed with more than 6 decimals as the planner holds it once it opens the order', () => {
    const rows: SimpleRow[] = [{ id: 1, color: 'Navy', total: '600', split: false, sizes: {} }]
    for (const system of ['imperial', 'metric'] as const) {
      for (const length of ['8.1234567', '8.12345649', '0.0000015', '12.999999999', '7,31520049']) {
        const order = own(rows, { length, perMarker: '8' })
        const planner = plannerBody(order, 'en', false, system).body
        const simple = simpleBody(order, 7, 'en', system)
        expect(simple, `${length} ${system}`).toEqual(planner)
        // The planner's marker-length field, filled by Open the full planner, shows the length rounded to 6 decimals.
        const shown = formFromFill(simpleFill(order, 7, 'en', system), (v, u) => toShown(v, u, system) as number, 'en').lines[0]!.values.marker_length_yd
        expect(shown, `${length} ${system}`).toBe(String(Number(Number(length.replace(',', '.')).toFixed(6))))
        expect(simple!.lines[0]!.marker_length_yd, `${length} ${system}`).toBe(fromShown(Number(shown), 'yd', system))
      }
    }
  })

  it('leaves out a line that is not complete, and numbers the rest as the page does', () => {
    const rows: SimpleRow[] = [
      { id: 1, color: 'Navy', total: '', split: false, sizes: {} },
      { id: 2, color: '', total: '', split: false, sizes: {} },
      { id: 3, color: 'Red', total: '40', split: false, sizes: {} },
      { id: 4, color: '', total: '30', split: false, sizes: {} },
    ]
    const reading = readOrder(rows)
    expect(reading.counted).toEqual([2])
    expect(reading.skipped).toEqual([1, 4])
    expect(reading.problems).toEqual({ 4: 'needColor' })
    expect(simpleBody(own(rows, SAMPLE_MARKER, 2), 1, 'en', 'imperial')!.lines.map(l => [l.color, l.line_no])).toEqual([['Red', 3]])
  })
})
