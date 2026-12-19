import type { Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// The whole path through the real wiring: the order form, the backend, the database file and back to the screen.
// The browser tests use their own empty database (playwright.config.ts), so the app starts in solo mode, where the one
// person is Admin and sees costs. Each test opens as a first visit (no last inputs), so it meets the sample order.

async function firstVisit(page: Page) {
  await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
  await page.goto('/')
  await expect(page.getByTestId('order')).toBeVisible()
}

// The guide's first worked example: 4,800 pieces, 60 pieces per 8 yd marker, 72 in perimeter, 40 plies for this run.
async function workedExample(page: Page) {
  await firstVisit(page)
  await page.getByRole('tab', { name: 'Guide' }).click()
  await page.getByTestId('guide-example').first().getByRole('button', { name: 'Try it' }).click()
  await expect(page.getByRole('tab', { name: 'Plan an order' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('answer-value')).toHaveText('5.0')
}

test('a first visit opens the published sample order with its answer and its note', async ({ page }) => {
  await firstVisit(page)
  await expect(page.getByTestId('sample-note')).toContainText('published case study')
  await expect(page.getByTestId('answer-value')).toHaveText('4.4')
  await expect(page.getByTestId('guide-hint')).toContainText('sample order')
  await page.getByTestId('line-1').getByLabel('Quantity').fill('2000')
  await expect(page.getByTestId('sample-note')).toContainText('configurable')
})

test('the worked example from the guide gives the guide\'s numbers, and a saved run keeps its one-run change', async ({ page }) => {
  await workedExample(page)
  await expect(page.getByTestId('one-run')).toBeVisible()
  await expect(page.getByTestId('tile-yd')).toContainText('644.4')
  await expect(page.getByTestId('tile-rolls')).toContainText('5')
  await expect(page.getByTestId('tile-pw')).toContainText('43,800')
  await expect(page.getByTestId('tile-cpp')).toContainText('$0.0235')

  await page.getByLabel('Order name').fill('E2E order')
  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()

  await page.getByRole('tab', { name: 'Saved results' }).click()
  await page.getByRole('tabpanel').locator('.ag-row', { hasText: 'E2E order' }).click()
  await expect(page.getByTestId('saved-result')).toContainText('E2E order')
  await expect(page.getByTestId('one-run-changes')).toContainText('40')
  await page.getByTestId('rerun').click()
  // The Dec 17 review: Run again dropped the one-run change; with it kept, the answer is the same
  await expect(page.locator('#one-Body-max_plies')).toHaveValue('40')
  await expect(page.getByTestId('answer-value')).toHaveText('5.0')
})

test('the math shows the same fabric figure the tiles and the guide show', async ({ page }) => {
  await workedExample(page)
  await page.getByRole('link', { name: 'See the math' }).first().click()
  const math = page.getByTestId('math')
  await expect(math).toContainText('Fabric, yd, marker 1')
  await expect(math).toContainText('644.44')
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
      const field = page.getByTestId(`line-${n}`).getByLabel(label, { exact: true })
      if (label === 'Fabric type')
        await field.selectOption(value)
      else
        await field.fill(value)
    }
  }
  await fill(1, { 'Item': 'Product 3', 'Size': 'S', 'Color': 'Navy', 'Fabric type': 'Body', 'Quantity': '100', 'Pieces per marker': '2', 'Marker length': '6', 'Perimeter per piece': '60', 'Shared marker': 'M1' })
  await page.getByTestId('add-line').click()
  await fill(2, { 'Item': 'Product 3', 'Size': 'M', 'Color': 'Navy', 'Fabric type': 'Body', 'Quantity': '150', 'Pieces per marker': '3', 'Perimeter per piece': '60', 'Shared marker': 'M1' })
  await expect(page.getByTestId('problem')).toHaveCount(0)
  await expect(page.getByTestId('marker-list')).toContainText('1 marker to make or print')
  await expect(page.getByTestId('marker-list').locator('tbody tr')).toHaveCount(2)
})

test('each screen has at most one primary button', async ({ page }) => {
  await firstVisit(page)
  for (const name of ['Plan an order', 'Saved results', 'Settings', 'Guide', 'Accounts']) {
    await page.getByRole('tab', { name }).click()
    const primaries = page.locator('[role="tabpanel"]:visible button[data-variant="default"]')
    expect(await primaries.count(), name).toBeLessThanOrEqual(1)
  }
})
