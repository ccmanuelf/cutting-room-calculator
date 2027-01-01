import type { Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'
import { parseGuide } from '../../src/guide/parse'

// The simple first screen through the real wiring (the owner's approval, Dec 23): it opens first, for every role, with
// the sample; its answer is the full planner's for the same order, a typed marker included, in yards and in meters;
// the guide's quick example gives the guide's figures on the screen; it fits a 360 px phone; it reads in Spanish; a
// Reader gets the planner's reader note.

async function firstVisit(page: Page) {
  await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
  await page.goto('/')
  await expect(page.getByTestId('simple')).toBeVisible()
  await expect(page.getByTestId('answer-value')).toBeVisible()
}

const simple = (page: Page) => page.getByTestId('simple')

/** A fresh order of one's own: back to the sample if the order is already one's own, then Start my own order. */
async function startOwn(page: Page) {
  await expect(simple(page).getByTestId('answer-card')).toBeVisible()
  const back = simple(page).getByTestId('sample-back')
  if (await back.count())
    await back.click()
  await simple(page).getByTestId('start-own').click()
}

async function typeRow(page: Page, n: number, color: string, pieces: string) {
  const row = simple(page).getByTestId(`srow-${n}`)
  await row.getByLabel('Color').fill(color)
  await row.getByLabel('Pieces').fill(pieces)
}

/** The answer on the simple screen, then the same order opened in the full planner, which must show the same hours
 * (and "at least" when the simple answer says it) and the same fabric. Returns the simple screen's figures. */
async function samePlannerAnswer(page: Page) {
  // The answer settles once the last request is back (a 250 ms pause after typing, as on the planner).
  await page.waitForTimeout(400)
  await page.waitForLoadState('networkidle')
  const hours = (await simple(page).getByTestId('answer-value').textContent())!
  const partial = /At least/.test((await simple(page).locator('#answer-label').textContent()) ?? '')
  const [, fabric, unit] = /^(.*?)\s*(yd|m)$/.exec((await simple(page).getByTestId('simple-fabric-value').textContent())!)!
  await simple(page).getByTestId('simple-how-toggle').click()
  await simple(page).getByTestId('open-planner').click()
  await expect(page.getByRole('tab', { name: 'Plan an order' })).toHaveAttribute('aria-selected', 'true')
  const planner = page.getByRole('tabpanel')
  await expect(planner.getByTestId('order')).toBeVisible()
  await expect(planner.getByTestId('answer-value')).toHaveText(hours)
  await expect(planner.locator('#answer-label')).toHaveText(partial ? 'At least this many cutting hours' : 'Cutting hours for this order')
  // The fabric tile shows once every line is complete, as on the planner.
  if (!partial)
    await expect(planner.getByTestId('tile-yd').locator('.v')).toHaveText(new RegExp(`^${fabric!.replace(/[.,]/g, '\\$&')}\\s*${unit}$`))
  return { hours, partial, fabric: fabric! }
}

test('a new visitor meets the simple screen first, with the sample order and its answer', async ({ page }) => {
  await firstVisit(page)
  await expect(page.getByRole('tab', { name: 'Quick answer' })).toHaveAttribute('aria-selected', 'true')
  await expect(simple(page).getByRole('heading', { name: 'How long will this order take to cut?' })).toBeVisible()
  await expect(simple(page).getByRole('group', { name: 'What you\'re cutting' })).toBeVisible()
  await expect(simple(page).getByLabel('Marker length (yd)')).toHaveValue('8.749')
  await expect(simple(page).getByLabel('Garments per marker')).toHaveValue('8')
  await expect(simple(page).getByLabel('Fabric', { exact: true })).toHaveValue('Body')
  await expect(simple(page).getByTestId('answer-value')).toHaveText('4.1')
  await expect(simple(page).getByTestId('answer-second')).toHaveText('0.51 of an 8-hour shift')
  await expect(simple(page).getByTestId('simple-spreads-value')).toHaveText('5 × 35')
  await expect(simple(page).getByTestId('simple-fabric-value')).toHaveText('1,540.8 yd')
  await expect(simple(page).getByTestId('simple-rolls')).toHaveText('11 rolls')
  await expect(simple(page).getByTestId('simple-pieces')).toHaveText('1,400 (22 more than ordered)')
  await expect(simple(page).getByTestId('simple-verdict')).toHaveText('It fits before it\'s due (today).')
  await expect(simple(page).getByTestId('sample-note')).toContainText('published case study')
  // See how it's figured starts closed, then lists the settings used and the steps with this order's numbers
  const toggle = simple(page).getByTestId('simple-how-toggle')
  await expect(toggle).toHaveAttribute('aria-expanded', 'false')
  await expect(simple(page).getByTestId('simple-how')).toBeHidden()
  await toggle.click()
  await expect(toggle).toHaveAttribute('aria-expanded', 'true')
  await expect(simple(page).getByTestId('uses-plies')).toHaveText('40 (the sample\'s own)')
  await expect(simple(page).getByTestId('uses-marker')).toHaveText('8 garments, 8.749 yd long')
  await expect(simple(page).getByTestId('uses-perimeter')).toHaveText('120 in')
  await expect(simple(page).getByTestId('uses-fabric')).toHaveText('Body')
  await expect(simple(page).getByTestId('simple-how')).toContainText('Plies per spread, marker 1')
  await expect(simple(page).getByTestId('simple-how')).toContainText('= round up of (((173) ÷ (5))) = 35')
  // Start my own order, then bring the sample back
  await simple(page).getByTestId('start-own').click()
  await expect(simple(page).getByTestId('answer-empty')).toHaveText('Enter an order to see cutting hours')
  await simple(page).getByTestId('sample-back').click()
  await expect(simple(page).getByTestId('answer-value')).toHaveText('4.1')
})

test('the simple answer is the full planner\'s for the same order', async ({ page }) => {
  // The sample
  await firstVisit(page)
  expect(await samePlannerAnswer(page)).toEqual({ hours: '4.1', partial: false, fabric: '1,540.8' })

  // One color, due tomorrow
  await page.getByRole('tab', { name: 'Quick answer' }).click()
  await startOwn(page)
  await typeRow(page, 1, 'Navy', '600')
  await simple(page).getByTestId('due-2').click()
  await samePlannerAnswer(page)

  // A large order past its due date, a second color split by size
  await page.getByRole('tab', { name: 'Quick answer' }).click()
  await startOwn(page)
  await typeRow(page, 1, 'Navy', '20000')
  await simple(page).getByTestId('add-color').click()
  await simple(page).getByTestId('srow-2').getByLabel('Color').fill('Red')
  await simple(page).getByTestId('split-2').click()
  await simple(page).getByTestId('srow-2').getByLabel('S', { exact: true }).fill('100')
  await simple(page).getByTestId('srow-2').getByLabel('L', { exact: true }).fill('250')
  await simple(page).getByTestId('due-3').click()
  await expect(simple(page).getByTestId('simple-verdict')).toContainText('plan')
  await samePlannerAnswer(page)

  // A color with no pieces yet: both say "at least"
  await page.getByRole('tab', { name: 'Quick answer' }).click()
  await startOwn(page)
  await typeRow(page, 1, 'Navy', '600')
  await simple(page).getByTestId('add-color').click()
  await simple(page).getByTestId('srow-2').getByLabel('Color').fill('Red')
  await expect(simple(page).getByTestId('simple-verdict')).toHaveText('Line 2 not counted yet.')
  expect((await samePlannerAnswer(page)).partial).toBe(true)
})

for (const lang of ['en', 'es'] as const) {
  test(`the guide's quick example gives the guide's figures on the screen (${lang})`, async ({ page }) => {
    const guide = parseGuide(readFileSync(new URL(`../../src/guide/${lang}.md`, import.meta.url), 'utf-8'))
    const words = JSON.parse(readFileSync(new URL(`../../src/locales/${lang}.json`, import.meta.url), 'utf-8')).simple
    const example = guide.find(b => b.kind === 'quick') as Extract<ReturnType<typeof parseGuide>[number], { kind: 'quick' }>
    const input = (label: string) => example.inputs.find(([l]) => l === label)![1]
    await page.addInitScript(l => localStorage.setItem('language', l), lang)
    await firstVisit(page)
    await simple(page).getByTestId('start-own').click()
    await simple(page).getByTestId('marker-length').fill(input(words.markerLength).replace(/ yd$/, ''))
    await simple(page).getByTestId('per-marker').fill(input(words.perMarker))
    await simple(page).getByLabel(words.fabricName, { exact: true }).fill(input(words.fabricName))
    const row = simple(page).getByTestId('srow-1')
    await row.getByLabel(words.color).fill(input(words.color))
    await row.getByLabel(words.pieces).fill(input(words.pieces))
    await simple(page).getByRole('button', { name: new RegExp(`^${input(words.dueHead)}`) }).click()
    await page.waitForTimeout(600)
    const card = simple(page).getByTestId('answer-card')
    const shown: Record<string, string> = {
      [words.label]: `${await card.getByTestId('answer-value').textContent()} ${await card.locator('.unit').textContent()}`,
      [words.tSpreads]: (await card.getByTestId('simple-spreads-value').textContent())!,
      [words.fabric]: `${await card.getByTestId('simple-fabric-value').textContent()}, ${await card.getByTestId('simple-rolls').textContent()}`,
      [words.cut]: (await card.getByTestId('simple-pieces').textContent())!,
    }
    for (const [label, value] of example.expects)
      expect(shown[label], label).toBe(value)
  })
}

test('the simple screen reads in Spanish', async ({ page }) => {
  await firstVisit(page)
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(page.getByRole('tab', { name: 'Respuesta rápida' })).toHaveAttribute('aria-selected', 'true')
  await expect(simple(page).getByRole('heading', { name: '¿Cuánto se tarda en cortar esta orden?' })).toBeVisible()
  await expect(simple(page).getByRole('group', { name: 'Lo que va a cortar' })).toBeVisible()
  await expect(simple(page).getByLabel('Largo del trazo (yd)')).toHaveValue('8.749')
  await expect(simple(page).getByLabel('Prendas por trazo')).toHaveValue('8')
  await expect(simple(page).getByLabel('Tela', { exact: true })).toHaveValue('Cuerpo')
  await expect(simple(page).getByTestId('srow-1').getByLabel('Color')).toHaveValue('Jaspeado')
  await expect(simple(page).getByTestId('answer-second')).toHaveText('0.51 de un turno de 8 horas')
  await expect(simple(page).getByTestId('simple-verdict')).toHaveText('Cabe antes de la entrega (hoy).')
  await expect(simple(page).getByTestId('simple-pieces')).toHaveText('1,400 (22 más que la orden)')
  await expect(simple(page).getByTestId('simple-rolls')).toHaveText('11 rollos')
  await expect(simple(page).getByRole('button', { name: 'Mañana' })).toBeVisible()
  await expect(simple(page).getByTestId('simple-how-toggle')).toHaveText('Ver cómo se calcula')
})

test('a Reader sees the planner\'s reader note, not a form', async ({ page }) => {
  await page.route('**/api/session', route => route.fulfill({ json: {
    mode: 'team', app_version: '0.1.0', roles: ['Reader', 'Creator', 'PowerUser', 'Admin'], legal_hours: [],
    signed_in: true, username: 'reader1', role: 'Reader', configurator: false, can_run: false,
  } }))
  await page.goto('/')
  await expect(page.getByRole('tab', { name: 'Quick answer' })).toHaveAttribute('aria-selected', 'true')
  const note = 'Readers see saved results. A Creator, PowerUser or Admin can run a plan.'
  await expect(page.getByRole('tabpanel').getByTestId('reader-note')).toHaveText(note)
  await expect(page.getByRole('tabpanel').locator('input')).toHaveCount(0)
  await page.getByRole('tab', { name: 'Plan an order' }).click()
  await expect(page.getByRole('tabpanel').getByTestId('reader-note')).toHaveText(note)
})

test('a typed marker goes on every color, and the answer is the planner\'s, in yards and in meters', async ({ page }) => {
  await firstVisit(page)
  // Editing the marker makes the order one's own: the sample's note gives way to "Bring the sample back"
  await simple(page).getByTestId('marker-length').fill('6.5')
  await simple(page).getByTestId('per-marker').fill('6')
  await expect(simple(page).getByTestId('sample-back')).toBeVisible()
  await simple(page).getByTestId('srow-1').getByLabel('Pieces').fill('900')
  await simple(page).getByTestId('add-color').click()
  await typeRow(page, 2, 'Red', '450')
  await samePlannerAnswer(page)
  const planner = page.getByRole('tabpanel')
  await expect(planner.getByLabel('Marker length').first()).toHaveValue('6.5')
  await expect(planner.getByLabel('Pieces per marker').first()).toHaveValue('6')

  // Under the metric switch the length is typed in meters, and the planner gets the same order
  await page.getByRole('tab', { name: 'Quick answer' }).click()
  await page.getByRole('button', { name: 'Meters and centimeters' }).click()
  await expect(simple(page).getByLabel('Marker length (m)')).toHaveValue('5.9436')
  await simple(page).getByTestId('marker-length').fill('7')
  await samePlannerAnswer(page)
  await expect(page.getByRole('tabpanel').getByLabel('Marker length').first()).toHaveValue('7')

  // Bring the sample back restores its marker
  await page.getByRole('tab', { name: 'Quick answer' }).click()
  await page.getByRole('button', { name: 'Yards and inches' }).click()
  await simple(page).getByTestId('sample-back').click()
  await expect(simple(page).getByTestId('marker-length')).toHaveValue('8.749')
  await expect(simple(page).getByTestId('per-marker')).toHaveValue('8')
  await expect(simple(page).getByTestId('answer-value')).toHaveText('4.1')
})

test('a marker the planner would turn down leaves the answer out with its plain words', async ({ page }) => {
  await firstVisit(page)
  await simple(page).getByTestId('per-marker').fill('2.5')
  await expect(simple(page).getByTestId('per-marker-msg')).toHaveText('Use a whole number')
  await expect(simple(page).getByTestId('answer-empty')).toBeVisible()
  await simple(page).getByTestId('per-marker').fill('8')
  await simple(page).getByTestId('marker-length').fill('0')
  await expect(simple(page).getByTestId('marker-length-msg')).toHaveText('Must be more than 0')
  await expect(simple(page).getByTestId('answer-empty')).toBeVisible()
  await simple(page).getByTestId('marker-length').fill('')
  await expect(simple(page).getByTestId('marker-length-msg')).toHaveText('Needed')
  await simple(page).getByTestId('marker-length').fill('8.749')
  await expect(simple(page).getByTestId('answer-value')).toBeVisible()
  // A blank fabric name: the planner's own check and word
  const fabric = simple(page).getByTestId('fabric-name')
  await fabric.fill('   ')
  await expect(simple(page).getByTestId('fabric-name-msg')).toHaveText('Needed')
  await expect(fabric).toHaveAttribute('aria-invalid', 'true')
  await expect(fabric).toHaveAccessibleDescription('Needed')
  await expect(simple(page).getByTestId('answer-empty')).toBeVisible()
  await fabric.fill('Denim')
  await expect(simple(page).getByTestId('fabric-name-msg')).toHaveCount(0)
  await expect(simple(page).getByTestId('answer-value')).toBeVisible()
})

test('the typed fabric name goes to the full planner and changes no figure', async ({ page }) => {
  await firstVisit(page)
  // Editing the name makes the order one's own; Bring the sample back restores it
  await simple(page).getByTestId('fabric-name').fill('Mezclilla ñ')
  await expect(simple(page).getByTestId('sample-back')).toBeVisible()
  await simple(page).getByTestId('sample-back').click()
  await expect(simple(page).getByTestId('fabric-name')).toHaveValue('Body')
  await expect(simple(page).getByTestId('sample-note')).toBeVisible()

  // The same order with the sample's word and with a typed name: the same hours, in the quick answer and the planner
  const byName: Record<string, Awaited<ReturnType<typeof samePlannerAnswer>>> = {}
  for (const name of ['Body', '  Felpa perchada  ', 'Mezclilla ñ']) {
    await page.getByRole('tab', { name: 'Quick answer' }).click()
    await startOwn(page)
    await simple(page).getByTestId('fabric-name').fill(name)
    await typeRow(page, 1, 'Navy', '600')
    await simple(page).getByTestId('add-color').click()
    await typeRow(page, 2, 'Red', '450')
    await simple(page).getByTestId('due-2').click()
    byName[name] = await samePlannerAnswer(page)
    // Every color line of the order opened in the planner carries the name, as its fabric field sends it
    const planner = page.getByRole('tabpanel')
    for (const n of [1, 2])
      await expect(planner.getByTestId(`line-${n}`).getByLabel('Fabric type')).toHaveValue(name.trim())
  }
  expect(byName['  Felpa perchada  ']).toEqual(byName.Body)
  expect(byName['Mezclilla ñ']).toEqual(byName.Body)

  // A returning visit keeps the name as typed
  await page.getByRole('tab', { name: 'Quick answer' }).click()
  await page.reload()
  await expect(simple(page).getByTestId('fabric-name')).toHaveValue('Mezclilla ñ')
})

test('the card says which cut details the answer used, and they can be changed there', async ({ page }) => {
  await firstVisit(page)
  // The sample's own, said on the card itself, not only inside See how it's figured
  await expect(simple(page).getByTestId('cut-details-line')).toHaveText('Figured for 120 in of cut perimeter, 1 panel and no drill holes per garment. These are the sample\'s.')
  await expect(simple(page).getByTestId('cut-details-fields')).toBeHidden()
  const toggle = simple(page).getByTestId('cut-details-toggle')
  await expect(toggle).toHaveAttribute('aria-expanded', 'false')

  // The guide's quick example (Denim, 600 pieces, tomorrow): 2.1 h at the sample's 120 in
  await startOwn(page)
  await simple(page).getByTestId('fabric-name').fill('Denim')
  await typeRow(page, 1, 'Navy', '600')
  await simple(page).getByTestId('due-2').click()
  await expect(simple(page).getByTestId('answer-value')).toHaveText('2.1')

  // Opened on the card, filled with the sample's; a longer perimeter, more panels and drill holes change the hours
  await toggle.click()
  await expect(toggle).toHaveAttribute('aria-expanded', 'true')
  await expect(simple(page).getByTestId('detail-perimeter')).toBeFocused()
  await expect(simple(page).getByLabel('Cut perimeter (in)')).toHaveValue('120')
  await expect(simple(page).getByLabel('Panels')).toHaveValue('1')
  await expect(simple(page).getByLabel('Drill holes')).toHaveValue('0')
  await simple(page).getByTestId('detail-perimeter').fill('240')
  await expect(simple(page).getByTestId('answer-value')).toHaveText('3.3')
  await expect(simple(page).getByTestId('cut-details-line')).toHaveText('Figured for 240 in of cut perimeter, 1 panel and no drill holes per garment.')
  await simple(page).getByTestId('detail-panels').fill('3')
  await simple(page).getByTestId('detail-drill').fill('4')
  await expect(simple(page).getByTestId('cut-details-line')).toHaveText('Figured for 240 in of cut perimeter, 3 panels and 4 drill holes per garment.')
  const { hours } = await samePlannerAnswer(page)
  expect(hours).toBe('3.3')
  const planner = page.getByRole('tabpanel')
  await expect(planner.getByLabel('Perimeter per piece').first()).toHaveValue('240')
  await expect(planner.getByLabel('Panels').first()).toHaveValue('3')
  await expect(planner.getByLabel('Drill holes').first()).toHaveValue('4')

  // A value the planner would turn down says why beside its field, keeps the fields open and leaves the answer out
  // (Back on the tab, the fields start folded, as See how it's figured does; the line still names the details.)
  await page.getByRole('tab', { name: 'Quick answer' }).click()
  await expect(simple(page).getByTestId('cut-details-line')).toHaveText('Figured for 240 in of cut perimeter, 3 panels and 4 drill holes per garment.')
  await simple(page).getByTestId('cut-details-toggle').click()
  const per = simple(page).getByTestId('detail-perimeter')
  await per.fill('0')
  await expect(simple(page).getByTestId('detail-perimeter-msg')).toHaveText('Must be more than 0')
  await expect(per).toHaveAttribute('aria-invalid', 'true')
  await expect(per).toHaveAccessibleDescription('Must be more than 0')
  await expect(simple(page).getByTestId('answer-empty')).toBeVisible()
  await expect(per).toBeFocused()
  // Back on the tab with the value still turned down, the fields are open, and typing the fix keeps them open, with
  // the focus and every key (the separate review: they used to fold at the first good key)
  await page.getByRole('tab', { name: 'Plan an order' }).click()
  await page.getByRole('tab', { name: 'Quick answer' }).click()
  await expect(simple(page).getByTestId('cut-details-fields')).toBeVisible()
  await per.click()
  await per.press('ControlOrMeta+a')
  await per.pressSequentially('240')
  await expect(per).toHaveValue('240')
  await expect(per).toBeFocused()
  await expect(simple(page).getByTestId('answer-value')).toHaveText('3.3')
  await expect(simple(page).getByTestId('cut-details-fields')).toBeVisible()

  // The metric switch converts the perimeter; Done folds the fields; a returning visit keeps the details
  await page.getByRole('button', { name: 'Meters and centimeters' }).click()
  await expect(simple(page).getByLabel('Cut perimeter (cm)')).toHaveValue('609.6')
  await expect(simple(page).getByTestId('answer-value')).toHaveText('3.3')
  await page.getByRole('button', { name: 'Yards and inches' }).click()
  await simple(page).getByTestId('cut-details-toggle').click()
  await expect(simple(page).getByTestId('cut-details-fields')).toBeHidden()
  await page.reload()
  await expect(simple(page).getByTestId('cut-details-line')).toHaveText('Figured for 240 in of cut perimeter, 3 panels and 4 drill holes per garment.')

  // Bring the sample back restores the sample's details and its answer
  await simple(page).getByTestId('sample-back').click()
  await expect(simple(page).getByTestId('answer-value')).toHaveText('4.1')
  await expect(simple(page).getByTestId('cut-details-line')).toHaveText('Figured for 120 in of cut perimeter, 1 panel and no drill holes per garment. These are the sample\'s.')
})

test('a returning visit shows the last order, in the units now chosen; a first visit opens on the sample', async ({ page }) => {
  await firstVisit(page)
  await startOwn(page)
  await simple(page).getByTestId('marker-length').fill('6.5')
  await simple(page).getByTestId('per-marker').fill('6')
  await typeRow(page, 1, 'Navy', '600')
  await simple(page).getByTestId('add-color').click()
  await simple(page).getByTestId('srow-2').getByLabel('Color').fill('Red')
  await simple(page).getByTestId('split-2').click()
  await simple(page).getByTestId('srow-2').getByLabel('M', { exact: true }).fill('120')
  await simple(page).getByTestId('due-2').click()
  await page.waitForTimeout(400)
  const hours = await simple(page).getByTestId('answer-value').textContent()
  await page.reload()
  await expect(simple(page).getByTestId('marker-length')).toHaveValue('6.5')
  await expect(simple(page).getByTestId('per-marker')).toHaveValue('6')
  await expect(simple(page).getByTestId('srow-1').getByLabel('Color')).toHaveValue('Navy')
  await expect(simple(page).getByTestId('srow-1').getByLabel('Pieces')).toHaveValue('600')
  await expect(simple(page).getByTestId('srow-2').getByLabel('M', { exact: true })).toHaveValue('120')
  await expect(simple(page).getByTestId('due-2')).toHaveAttribute('aria-pressed', 'true')
  await expect(simple(page).getByTestId('sample-back')).toBeVisible()
  await expect(simple(page).getByTestId('answer-value')).toHaveText(hours!)
  // The metric switch converts the kept length, and the next visit shows it as left
  await page.getByRole('button', { name: 'Meters and centimeters' }).click()
  await page.reload()
  await expect(simple(page).getByLabel('Marker length (m)')).toHaveValue('5.9436')
  await expect(simple(page).getByTestId('answer-value')).toHaveText(hours!)
  // The sample brought back is what the next visit shows
  await page.getByRole('button', { name: 'Yards and inches' }).click()
  await simple(page).getByTestId('sample-back').click()
  await page.reload()
  await expect(simple(page).getByTestId('sample-note')).toBeVisible()
  await expect(simple(page).getByTestId('answer-value')).toHaveText('4.1')
})

test('a server that cannot be reached shows the app\'s load message, not a blank screen', async ({ page }) => {
  await page.route('**/api/sample', route => route.fulfill({ status: 503, body: '' }))
  await page.goto('/')
  await expect(page.getByRole('tab', { name: 'Quick answer' })).toHaveAttribute('aria-selected', 'true')
  await expect(simple(page).getByRole('alert')).toHaveText('The page could not reach the calculator\'s server. Start it with npm run backend, then reload.')
  await expect(simple(page).locator('input')).toHaveCount(0)
})

test('a line\'s message is tied to its field, and each field names its line', async ({ page }) => {
  await firstVisit(page)
  await startOwn(page)
  await typeRow(page, 1, 'Navy', '600')
  await simple(page).getByTestId('add-color').click()
  const pieces2 = simple(page).getByLabel('Pieces, line 2', { exact: true })
  const color2 = simple(page).getByLabel('Color, line 2', { exact: true })
  await pieces2.fill('300')
  await expect(simple(page).getByTestId('srow-msg-2')).toHaveText('Name the color to count this line')
  await expect(color2).toHaveAttribute('aria-invalid', 'true')
  const msgId = await simple(page).getByTestId('srow-msg-2').getAttribute('id')
  await expect(color2).toHaveAttribute('aria-describedby', msgId!)
  await expect(color2).toHaveAccessibleDescription('Name the color to count this line')
  await color2.fill('Red')
  await expect(color2).toHaveAttribute('aria-invalid', 'false')
  await pieces2.fill('3.5')
  await expect(simple(page).getByTestId('srow-msg-2')).toHaveText('Pieces are whole numbers')
  await expect(pieces2).toHaveAttribute('aria-invalid', 'true')
  await expect(pieces2).toHaveAccessibleDescription('Pieces are whole numbers')
  await expect(simple(page).getByLabel('Color, line 1', { exact: true })).toHaveValue('Navy')
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(simple(page).getByLabel('Color, línea 2', { exact: true })).toHaveValue('Red')
  await expect(simple(page).getByTestId('srow-msg-2')).toHaveText('Las piezas van en números enteros')
})

test.describe('at 360 px', () => {
  test.use({ viewport: { width: 360, height: 780 } })

  test('nothing is cut off, no tap target is under 44 px and no text under 14 px', async ({ page }) => {
    for (const lang of ['en', 'es']) {
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      // Each language is a first visit: the order the English pass left in this browser is not kept.
      if (lang === 'es')
        await page.evaluate(() => Object.keys(localStorage).filter(k => k.startsWith('simple-order:')).forEach(k => localStorage.removeItem(k)))
      await firstVisit(page)
      // Every part of the screen in view: a second color split by size, and the working open.
      await simple(page).getByTestId('add-color').click()
      await simple(page).getByTestId(`split-2`).click()
      await simple(page).getByTestId('simple-how-toggle').click()
      // The cut details open on the card, one with its message showing
      await simple(page).getByTestId('cut-details-toggle').click()
      await simple(page).getByTestId('detail-drill').fill('2.5')
      await expect(simple(page).getByTestId('detail-drill-msg')).toBeVisible()
      await page.waitForTimeout(400)
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), lang).toBeLessThanOrEqual(0)
      const small = await page.evaluate(() => {
        const out: string[] = []
        const root = document.querySelector('[data-testid="simple"]')!
        for (const el of Array.from(root.querySelectorAll<HTMLElement>('button, input, a, summary, [role="button"]'))) {
          const box = el.getBoundingClientRect()
          if (box.width === 0 || box.height === 0 || getComputedStyle(el).visibility === 'hidden')
            continue
          if (box.width < 44 || box.height < 44)
            out.push(`target "${(el.textContent || el.getAttribute('aria-label') || el.id).trim().slice(0, 30)}" is ${Math.round(box.width)}×${Math.round(box.height)}`)
          if (box.right > window.innerWidth + 0.5 || box.left < -0.5)
            out.push(`target "${(el.textContent || el.id).trim().slice(0, 30)}" runs past the edge`)
        }
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
        for (let node = walker.nextNode(); node; node = walker.nextNode()) {
          const el = node.parentElement!
          if (!node.textContent!.trim() || el.closest('.sr-only, [hidden], dialog:not([open])'))
            continue
          const box = el.getBoundingClientRect()
          if (box.width === 0 || box.height === 0 || getComputedStyle(el).visibility === 'hidden')
            continue
          if (Number.parseFloat(getComputedStyle(el).fontSize) < 14)
            out.push(`text "${node.textContent!.trim().slice(0, 30)}" is ${getComputedStyle(el).fontSize}`)
        }
        return out
      })
      expect(small, lang).toEqual([])
    }
  })
})
