import type { Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// The whole path through the real wiring: the order form, the backend, the database file and back to the screen.
// The browser tests use their own empty database (playwright.config.ts), so the app starts in solo mode, where the one
// person is Admin and sees costs. Each test opens as a first visit (no last inputs), so it meets the sample order.

async function firstVisit(page: Page) {
  await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
  await page.goto('/')
  // The app opens on the simple screen (Dec 23); these tests are about the full planner, one tab away.
  await page.getByRole('tab', { name: 'Plan an order' }).click()
  await expect(page.getByTestId('order')).toBeVisible()
  // The planner has loaded the sample once Start my own order shows, so a click on the order is not undone by it.
  await expect(page.getByTestId('start-own')).toBeVisible()
}

// The guide's first worked example: 4,800 pieces, 60 pieces per 8 yd marker, 72 in perimeter, 40 plies for this run.
async function workedExample(page: Page) {
  await firstVisit(page)
  await page.getByRole('tab', { name: 'Guide' }).click()
  await page.getByTestId('guide-example').first().getByRole('button', { name: 'Try it' }).click()
  await expect(page.getByRole('tab', { name: 'Plan an order' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('answer-value')).toHaveText('4.5')
}

test('a first visit opens the published sample order with its answer and its note', async ({ page }) => {
  await firstVisit(page)
  await expect(page.getByTestId('sample-note')).toContainText('published case study')
  await expect(page.getByTestId('answer-value')).toHaveText('4.1')
  await expect(page.getByTestId('answer-product')).toHaveText('Product: Crew-neck sweatshirt, style S-100 · Made-up product for the published sample order')
  await expect(page.getByTestId('guide-hint')).toContainText('sample order')
  await page.getByTestId('line-1').getByLabel('Quantity').fill('2000')
  await expect(page.getByTestId('sample-note')).toContainText('configurable')
})

test('the worked example from the guide gives the guide\'s numbers, and a saved run keeps its one-run change', async ({ page }) => {
  await workedExample(page)
  await expect(page.getByTestId('one-run')).toBeVisible()
  // The tiles in the order a cutting room plans (the owner, Dec 22): the shift, fabric, markers, people, cost.
  await expect(page.getByTestId('tiles').locator('[data-testid^="tile-"]')).toHaveText([/shift/i, /pieces a week/, /644\.4/, /Markers to request/, /Crew work hours/, /Cost per piece/])
  await expect(page.getByTestId('tile-yd')).toContainText('644.4')
  await expect(page.getByTestId('tile-yd')).toContainText('5 rolls')
  await expect(page.getByTestId('tile-markers')).toContainText('2 spreads')
  await expect(page.getByTestId('tile-people')).toContainText('8.07')
  // Its two crews add up to it as shown: 7.23 + 0.84 (7.2325 and 0.8332 exactly), not 7.23 + 0.83.
  await expect(page.getByTestId('tile-people')).toContainText('7.23 h')
  await expect(page.getByTestId('tile-people')).toContainText('0.84 h')
  await expect(page.getByTestId('tile-pw')).toContainText('48,846')
  await expect(page.getByTestId('tile-cpp')).toContainText('$0.0235')
  await expect(page.getByTestId('fabric')).toContainText('644.4')

  await page.getByLabel('Order name').fill('E2E order')
  await page.getByLabel('Product or style').fill('Polo shirt P-200')
  await expect(page.getByTestId('answer-product')).toHaveText('Product: Polo shirt P-200')
  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()

  await page.getByRole('tab', { name: 'Saved results' }).click()
  await page.getByRole('tabpanel').locator('.ag-row', { hasText: 'E2E order' }).click()
  await expect(page.getByTestId('saved-result')).toContainText('E2E order')
  await expect(page.getByTestId('saved-result').getByTestId('answer-product')).toHaveText('Product: Polo shirt P-200')
  await expect(page.getByTestId('one-run-changes')).toContainText('40')
  await page.getByTestId('rerun').click()
  // The Dec 17 review: Run again dropped the one-run change; with it kept, the answer is the same
  // The one-run change is on the one set of cutting values since Dec 23, so its field names no fabric.
  await expect(page.locator('#one-max_plies')).toHaveValue('40')
  await expect(page.getByTestId('answer-value')).toHaveText('4.5')
})

test('a guide example on settings that are not the guide\'s says so, and changes none of them', async ({ page }) => {
  // On the shipped settings the example gives the guide's numbers, and the page adds no note.
  await workedExample(page)
  await expect(page.getByTestId('guide-differs')).toHaveCount(0)
  // A site whose settings differ from the shipped ones: the run's own list says so, and the page says it plainly.
  await page.route('**/api/preview**', async (route) => {
    const response = await route.fetch()
    const body = await response.json()
    body.differs_from_default = [{ name: 'crew', label: 'Cutting crew', unit: 'people', default: 2, value: 3, cost: false }]
    await route.fulfill({ response, json: body })
  })
  await page.getByRole('tab', { name: 'Guide' }).click()
  await page.getByTestId('guide-example').first().getByRole('button', { name: 'Try it' }).click()
  await expect(page.getByTestId('guide-differs')).toContainText('Your settings differ')
  // Any edit makes the order the person's own: the note goes.
  await page.getByTestId('line-1').getByLabel('Quantity').fill('4801')
  await expect(page.getByTestId('guide-differs')).toHaveCount(0)
})

test('a fabric is a name typed on the order: two names keep their own spreads and rolls', async ({ page }) => {
  // The owner, Dec 23: no fabric list. The fabric is a label that groups the lines; every fabric uses the one set.
  await firstVisit(page)
  await page.getByTestId('start-own').click()
  const fabric = page.getByTestId('line-1').getByLabel('Fabric type')
  await expect(fabric).toHaveJSProperty('tagName', 'INPUT')
  const line = { 'Item': 'Tee', 'Color': 'Navy', 'Quantity': '300', 'Pieces per marker': '6', 'Marker length': '5', 'Perimeter per piece': '80' }
  for (const [n, name] of [[1, 'Denim 12 oz'], [2, 'Pocketing']] as const) {
    if (n === 2)
      await page.getByTestId('add-line').click()
    for (const [label, value] of Object.entries({ ...line, 'Fabric type': name }))
      await page.getByTestId(`line-${n}`).getByLabel(label).fill(value)
  }
  await expect(page.getByTestId('problem')).toHaveCount(0)
  await expect(page.getByTestId('fabric-Denim 12 oz · Navy')).toBeVisible()
  await expect(page.getByTestId('fabric-Pocketing · Navy')).toBeVisible()
  await expect(page.getByTestId('lay-plan')).toContainText('at most 32 plies a spread')
})

test('the math shows the same fabric figure the tiles and the guide show', async ({ page }) => {
  await workedExample(page)
  const math = page.getByTestId('math')
  // Folded until asked for; See the math opens it and takes the reader there
  await expect(math.getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(math.getByTestId('math-body')).toBeHidden()
  await page.getByRole('link', { name: 'See the math' }).first().click()
  await expect(math.getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'true')
  await expect(math.getByTestId('math-body')).toBeVisible()
  await expect(math).toContainText('Fabric, yd, marker 1')
  await expect(math).toContainText('644.44')
})

test('the answer leads and the working detail starts folded, each section one press away', async ({ page }) => {
  await firstVisit(page)
  await expect(page.getByTestId('answer-value')).toHaveText('4.1')
  // The answer, the tiles, the flow, the lay plan and the marker list stay in view
  for (const shown of ['tile-yd', 'flow', 'lay-plan', 'marker-list'])
    await expect(page.getByTestId(shown)).toBeVisible()
  // The markers to request come before their lay plan, as in the exports and the guide (the owner's Mac sweep, Dec 23)
  const order = await page.locator('[data-testid="fabric"], [data-testid="marker-list"], [data-testid="lay-plan"]')
    .evaluateAll(els => els.map(e => e.getAttribute('data-testid')))
  expect(order).toEqual(['fabric', 'marker-list', 'lay-plan'])
  for (const section of ['math', 'minutes', 'settings-used']) {
    const toggle = page.getByTestId(section).getByTestId('fold-toggle')
    await expect(toggle).toHaveAttribute('aria-expanded', 'false')
    await expect(page.locator(`[id="${await toggle.getAttribute('aria-controls')}"]`)).toBeHidden()
  }
  // The minutes keep their two totals in view while folded, and the settings how many values are estimates
  await expect(page.getByTestId('minutes').locator('.ph')).toContainText(/\d+(\.\d+)? crew minutes and \d+(\.\d+)? plotter minutes/)
  // The count in the heading agrees with the marks in the list
  const marked = await page.locator('#p-set-body .set .mark').filter({ hasText: /^Estimated$/ }).count()
  expect(marked).toBeGreaterThan(0)
  await expect(page.getByTestId('estimate-count')).toHaveText(`${marked} values are estimated until timed`)
  // The button names its section for a screen reader, and opens and closes from the keyboard
  await expect(page.getByRole('button', { name: 'Show Settings this run used' })).toHaveCount(1)
  const settings = page.getByTestId('settings-used').getByTestId('fold-toggle')
  await settings.focus()
  await page.keyboard.press('Enter')
  await expect(settings).toHaveAttribute('aria-expanded', 'true')
  await expect(page.locator('#p-set-body')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Hide Settings this run used' })).toBeFocused()
  await page.keyboard.press('Space')
  await expect(page.locator('#p-set-body')).toBeHidden()
  // A step of the flow that points at a folded part opens it on the way
  await page.getByTestId('flow').locator('a[href="#p-min"]').click()
  await expect(page.getByTestId('minutes').getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'true')
  await expect(page.locator('#p-min-body')).toBeVisible()
})

test('with the detail folded, a warning on the answer stays in view', async ({ page }) => {
  await firstVisit(page)
  await expect(page.getByTestId('answer-value')).toHaveText('4.1')
  // An order far past one shift
  await page.getByTestId('line-1').getByLabel('Quantity').fill('20000')
  await expect(page.getByTestId('past-horizon')).toBeVisible()
  await expect(page.getByTestId('answer-chip')).toHaveClass(/warn/)
  await expect(page.getByTestId('answer-chip')).toBeVisible()
  for (const section of ['math', 'minutes'])
    await expect(page.getByTestId(section).getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(page.getByTestId('estimate-count')).toBeVisible()
})

test('a setting changed for this run only opens the settings, so its mark is in view', async ({ page }) => {
  // The guide's worked example sets 40 maximum plies for this run only
  await workedExample(page)
  await expect(page.getByTestId('settings-used').getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'true')
  await expect(page.locator('#p-set-body')).toBeVisible()
  await expect(page.locator('#p-set-body')).toContainText('This run only')
  // The math and the minutes stay folded
  await expect(page.getByTestId('math').getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(page.getByTestId('minutes').getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
})

test('each saved result opens with its detail folded, whatever was open on the one before', async ({ page }) => {
  await firstVisit(page)
  await expect(page.getByTestId('answer-value')).toHaveText('4.1')
  for (const [i, name] of ['Fold check A', 'Fold check B'].entries()) {
    // A change to an input as well as the name, so the second run is a new result to save
    await page.getByTestId('line-1').getByLabel('Quantity').fill(['2000', '2100'][i])
    await page.getByLabel('Order name').fill(name)
    await page.getByTestId('save').click()
    await expect(page.getByTestId('exports')).toBeVisible()
  }
  await page.getByRole('tab', { name: 'Saved results' }).click()
  const saved = page.getByTestId('saved-result')
  await page.getByRole('tabpanel').locator('.ag-row', { hasText: 'Fold check A' }).click()
  await expect(saved).toContainText('Fold check A')
  await saved.getByTestId('math').getByTestId('fold-toggle').click()
  await expect(saved.getByTestId('math-body')).toBeVisible()
  await page.getByRole('tabpanel').locator('.ag-row', { hasText: 'Fold check B' }).click()
  await expect(saved).toContainText('Fold check B')
  await expect(saved.getByTestId('math').getByTestId('fold-toggle')).toHaveAttribute('aria-expanded', 'false')
  await expect(saved.getByTestId('math-body')).toBeHidden()
})

test('the planning horizon goes from 1 to 5 shifts', async ({ page }) => {
  await firstVisit(page)
  await expect(page.getByTestId('horizon-minus')).toBeDisabled()
  for (let i = 0; i < 4; i++)
    await page.getByTestId('horizon-plus').click()
  await expect(page.getByTestId('horizon')).toContainText('5')
  await expect(page.getByTestId('horizon-plus')).toBeDisabled()
})

test('two sizes on one shared marker need the length only once and make one marker', async ({ page }) => {
  await firstVisit(page)
  await page.getByTestId('start-own').click()
  const fill = async (n: number, values: Record<string, string>) => {
    for (const [label, value] of Object.entries(values)) {
      await page.getByTestId(`line-${n}`).getByLabel(label).fill(value)
    }
  }
  await fill(1, { 'Item': 'Product 3', 'Size': 'S', 'Color': 'Navy', 'Fabric type': 'Body', 'Quantity': '100', 'Pieces per marker': '2', 'Marker length': '6', 'Perimeter per piece': '60', 'Shared marker': 'M1' })
  await page.getByTestId('add-line').click()
  await fill(2, { 'Item': 'Product 3', 'Size': 'M', 'Color': 'Navy', 'Fabric type': 'Body', 'Quantity': '150', 'Pieces per marker': '3', 'Perimeter per piece': '60', 'Shared marker': 'M1' })
  await expect(page.getByTestId('problem')).toHaveCount(0)
  await expect(page.getByTestId('marker-list')).toContainText('1 marker to make or print')
  await expect(page.getByTestId('marker-list').locator('tbody tr')).toHaveCount(2)
})

test('an estimate shows its quick plan, then the plan with ply heights planned across sizes', async ({ page }) => {
  // The guide's example (Plan ply heights across sizes): S 100 and M 240 at 0.5 yd take two spreads in the quick
  // plan and one of 20 plies when planned together (ratio markers step 2, the owner's decisions of Dec 19).
  await firstVisit(page)
  await page.getByRole('tab', { name: 'Guide' }).click()
  await page.getByTestId('guide-example').filter({ hasText: '240' }).getByRole('button', { name: 'Try it' }).click()
  await expect(page.getByRole('tab', { name: 'Plan an order' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('plan-search')).toHaveText(
    'Planning ply heights across every size together saved 1 spread over the quick plan.')
  await expect(page.getByTestId('marker-list')).toContainText('1 marker to make or print')
  await expect(page.getByTestId('marker-list').locator('tbody tr')).toHaveCount(2)
})

test('each screen has at most one primary button', async ({ page }) => {
  await firstVisit(page)
  for (const name of ['Quick answer', 'Plan an order', 'Saved results', 'Settings', 'Guide', 'Accounts']) {
    await page.getByRole('tab', { name }).click()
    const primaries = page.locator('[role="tabpanel"]:visible button[data-variant="default"]')
    expect(await primaries.count(), name).toBeLessThanOrEqual(1)
  }
})
