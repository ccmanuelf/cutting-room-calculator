import type { Browser, Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// The public demo (SPEC AC36) through the page, on a backend started with CRC_DEMO=1 (playwright.config.ts, project
// demo). Two browser contexts are two visitors, each with its own cookie: a run one saves is not in the other's saved
// list, each sees the two demo lines and no Accounts tab, and Settings saves nothing.

const DEMO_LINE = 'Public demo: nothing is kept. Run and export as many times as you like.'
const DEMO_SERVER_LINE = "What you type goes to this demo's server; other visitors don't see it."

async function visitor(browser: Browser) {
  const context = await browser.newContext()
  const page = await context.newPage()
  await page.goto('/')
  await expect(page.getByTestId('demo-line')).toHaveText(DEMO_LINE)
  await expect(page.getByTestId('demo-server-line')).toHaveText(DEMO_SERVER_LINE)
  await expect(page.getByTestId('signed-in-as')).toHaveText('Public demo · PowerUser')
  await expect(page.getByRole('tab', { name: 'Settings' })).toBeVisible()
  await expect(page.getByRole('tab', { name: 'Accounts' })).toHaveCount(0)
  return { context, page }
}

// A new visitor opens on the sample; this one saves it under its own name.
async function saveRun(page: Page, name: string) {
  await page.getByRole('tab', { name: 'Plan an order' }).click()
  await expect(page.getByTestId('start-own')).toBeVisible()
  await expect(page.getByTestId('sample-note')).toBeVisible()
  await page.getByLabel('Order name').fill(name)
  await page.getByTestId('save').click()
  await expect(page.getByTestId('exports')).toBeVisible()
}

async function savedRows(page: Page) {
  await page.getByRole('tab', { name: 'Saved results' }).click()
  return page.getByRole('tabpanel').locator('.ag-row')
}

test('two visitors on the public demo: each sees only its own saved runs, the demo line and no Accounts', async ({ browser }) => {
  const a = await visitor(browser)
  await saveRun(a.page, 'Demo visitor A order')
  const aRows = await savedRows(a.page)
  await expect(aRows).toHaveCount(1)
  await expect(aRows.first()).toContainText('Demo visitor A order')
  await expect(aRows.first()).toContainText('Public demo')

  const b = await visitor(browser)
  // B opens on the sample, not on A's order, and saves its own run.
  await saveRun(b.page, 'Demo visitor B order')
  const bRows = await savedRows(b.page)
  await expect(bRows).toHaveCount(1)
  await expect(bRows.first()).toContainText('Demo visitor B order')
  await expect(b.page.getByRole('tabpanel')).not.toContainText('Demo visitor A order')

  // A still sees only its own.
  await a.page.reload()
  const aAgain = await savedRows(a.page)
  await expect(aAgain).toHaveCount(1)
  await expect(aAgain.first()).toContainText('Demo visitor A order')

  // Every screen carries the demo lines, Guide included.
  await b.page.getByRole('tab', { name: 'Guide' }).click()
  await expect(b.page.getByTestId('demo-line')).toHaveText(DEMO_LINE)
  await expect(b.page.getByTestId('demo-server-line')).toHaveText(DEMO_SERVER_LINE)
  await a.context.close()
  await b.context.close()
})

test('on the public demo Settings shows its values read-only, with the one-run line and no Save', async ({ browser }) => {
  const { context, page } = await visitor(browser)
  await page.getByRole('tab', { name: 'Settings' }).click()
  await expect(page.getByTestId('read-only')).toHaveText(
    'On the public demo these values can be changed for your own run only, under Changes for this run only in Plan an order.',
  )
  await expect(page.getByTestId('settings-version')).toBeVisible()
  await expect(page.getByTestId('settings-save')).toHaveCount(0)
  await expect(page.getByText('New site profile')).toHaveCount(0)
  await context.close()
})
