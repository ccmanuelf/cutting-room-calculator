import type { RunBody } from '@/api'
import type { SimpleOrder, SimpleRow, Style } from '@/lib/simple'
import { describe, expect, it } from 'vitest'
import { checkLine, countedLines, formFromFill, isBlank, planBody } from '@/lib/order'
import { readOrder, simpleBody, simpleFill, SIZE_KEYS, styleList, styleOf } from '@/lib/simple'

// The simple screen sends the full planner's own request for the same order (the builder brief, Dec 23: "the body the
// simple screen sends equals the body the full planner sends for the same order"). The planner's side is built the way
// PlanScreen.vue builds it: the fill becomes its form (formFromFill, as apply does), its own field checks decide which
// lines are complete (checkLine and countedLines, as its computed values do), and planBody makes the request.

const same = (value: number) => value
const FABRICS = ['Body', 'Main', 'Lining', 'Vinyl or upholstery']

function plannerBody(fill: ReturnType<typeof simpleFill>, lang: string, configurator: boolean): { body: RunBody | null, partial: number[] } {
  const form = formFromFill(fill, same, lang)
  const complete = (l: typeof form.lines[number]) => Object.keys(checkLine(l, form.mode, form.lines, FABRICS, configurator)).length === 0
  const counted = countedLines(form.lines, complete)
  const partial = form.lines.map((l, i) => (!isBlank(l) && !counted.includes(l) ? i + 1 : 0)).filter(Boolean)
  const body = counted.length ? planBody({ ...form, profileId: fill.profile_id, configurator }, counted, same) : null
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

const SAMPLE: Style = {
  source: 'sample',
  name: 'Crew-neck sweatshirt, style S-100',
  marker: { item: 'Sweatshirt', fabric_type: 'Body', pieces_per_marker: 8, marker_length_yd: 8.749, perimeter_in: 120, drill_holes: 0, panels: 1 },
  about: { name: 'Sample order', product: 'Crew-neck sweatshirt, style S-100', description: 'Made-up product for the published sample order' },
}

function randomOrder(g: ReturnType<typeof generator>, n: number): SimpleOrder {
  const style: Style = n % 4 === 0
    ? SAMPLE
    : {
        source: n,
        name: g.pick(['', 'Polo P-200', 'Jacket J-7', 'Pants']),
        marker: {
          item: g.pick(['Polo', 'Jacket', 'Pants', 'Sweatshirt']),
          fabric_type: g.pick(FABRICS),
          pieces_per_marker: g.int(1, 80),
          // Lengths with up to 9 decimals: a length typed in meters is stored in yards with many digits.
          marker_length_yd: Number((g.next() * 30 + 0.6).toFixed(g.int(0, 9))),
          perimeter_in: Number((g.next() * 200 + 1).toFixed(g.int(0, 3))),
          drill_holes: g.int(0, 4),
          panels: g.int(1, 3),
        },
      }
  const count = () => g.pick(['', '0', '1', '7', '1378', '1,378', ' 250 ', '12.5', 'abc', '-3', '999999', '1000000', '1000001', String(g.int(1, 50000)), String(g.int(1, 200))])
  const rows: SimpleRow[] = Array.from({ length: g.int(1, 6) }, (_, i) => {
    const split = g.next() < 0.3
    const sizes = split && g.next() < 0.7
      ? Object.fromEntries(SIZE_KEYS.filter(() => g.next() < 0.6).map(k => [k, g.pick(['', '0', '12', '300', '7.5', String(g.int(1, 4000))])]))
      : {}
    return { id: i + 1, color: g.pick(['', '  ', 'Navy', 'Heather', 'Red', 'Jaspeado', 'Black ', 'Navy']), total: count(), split, sizes }
  })
  // The sample as it loads, untouched, with any due date: it keeps its own 40 maximum plies.
  if (n % 10 === 0)
    return { style: SAMPLE, rows: [{ id: 1, color: 'Heather', total: '1378', split: false, sizes: {} }], horizon: g.int(1, 5), sample: true }
  return { style, rows, horizon: g.int(1, 5), sample: false }
}

describe('the simple screen sends the full planner\'s request', () => {
  it('for 600 generated orders, small, large and incomplete, in both languages and for every role', () => {
    const g = generator(20261223)
    let compared = 0
    let withBody = 0
    let differ = 0
    for (let n = 0; n < 600; n++) {
      const order = randomOrder(g, n)
      for (const lang of ['en', 'es']) {
        for (const configurator of [false, true]) {
          const planner = plannerBody(simpleFill(order, 7), lang, configurator)
          const simple = simpleBody(order, 7, lang)
          compared++
          if (simple)
            withBody++
          if (JSON.stringify(simple) !== JSON.stringify(planner.body))
            differ++
          expect(simple, `order ${n}, ${lang}`).toEqual(planner.body)
          // The lines the answer leaves out ("at least") are the lines the planner leaves out.
          expect(readOrder(order.rows).skipped, `order ${n}, ${lang}`).toEqual(planner.partial)
        }
      }
    }
    expect(differ).toBe(0)
    expect(compared).toBe(2400)
    expect(withBody).toBeGreaterThan(1000)
  })

  it('sends the sample as the sample, in English, with its due date', () => {
    const body = simpleBody({ style: SAMPLE, rows: [{ id: 1, color: 'Heather', total: '1378', split: false, sizes: {} }], horizon: 3, sample: true }, 1, 'es')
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

  it('adds the sizes of a color into one line on the style\'s marker', () => {
    const rows: SimpleRow[] = [{ id: 1, color: 'Navy', total: '999', split: true, sizes: { s: '100', m: '1,200', xxl: '5' } }]
    const body = simpleBody({ style: SAMPLE, rows, horizon: 1, sample: false }, 1, 'en')!
    expect(body.lines).toEqual([{ item: 'Sweatshirt', color: 'Navy', fabric_type: 'Body', quantity: 1305, pieces_per_marker: 8, marker_length_yd: 8.749, perimeter_in: 120, drill_holes: 0, panels: 1, line_no: 1 }])
    expect(body.product).toBe('Crew-neck sweatshirt, style S-100')
    expect(body.choices.sample).toBe(false)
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
    expect(simpleBody({ style: SAMPLE, rows, horizon: 2, sample: false }, 1, 'en')!.lines.map(l => [l.color, l.line_no])).toEqual([['Red', 3]])
  })
})

describe('the styles to pick from', () => {
  const saved = (id: number, lines: Record<string, unknown>[], product = '', name = '') => ({ id, name, inputs: { profile_id: 1, lines, choices: {} as never, name, product } })
  const line = { item: 'Polo', color: 'Navy', fabric_type: 'Main', quantity: 10, pieces_per_marker: 4, marker_length_yd: 3.5, perimeter_in: 60, drill_holes: 0, panels: 1 }

  it('takes a saved order whose lines share one known marker, named by its product or its name', () => {
    expect(styleOf(saved(5, [line, { ...line, color: 'Red', quantity: 99 }], 'Polo P-200'))).toEqual({ source: 5, name: 'Polo P-200', marker: { item: 'Polo', fabric_type: 'Main', pieces_per_marker: 4, marker_length_yd: 3.5, perimeter_in: 60, drill_holes: 0, panels: 1 } })
    expect(styleOf(saved(6, [line], '', 'Week 12'))?.name).toBe('Week 12')
    expect(styleOf(saved(7, [line], '', 'Untitled order'))?.name).toBe('')
  })

  it('leaves out an order with two markers, an estimate line or a line that borrows its length', () => {
    expect(styleOf(saved(5, [line, { ...line, marker_length_yd: 4 }]))).toBeNull()
    expect(styleOf(saved(5, [{ ...line, pieces_per_marker: null, marker_length_yd: null, yd_per_piece: 0.4 }]))).toBeNull()
    expect(styleOf(saved(5, [line, { ...line, marker_length_yd: null, marker: 'M1' }]))).toBeNull()
    expect(styleOf(saved(5, []))).toBeNull()
  })

  it('lists the sample first, then each marker once, newest first', () => {
    const list = styleList(SAMPLE, [
      saved(3, [line], 'Old polo'),
      saved(9, [line], 'New polo'),
      saved(4, [{ ...line, item: 'Sweatshirt', fabric_type: 'Body', pieces_per_marker: 8, marker_length_yd: 8.749, perimeter_in: 120 }], 'Sample again'),
      saved(8, [line, { ...line, perimeter_in: 61 }], 'Two markers'),
    ])
    expect(list.map(s => s.source)).toEqual(['sample', 9])
    expect(list[1]!.name).toBe('New polo')
  })
})
