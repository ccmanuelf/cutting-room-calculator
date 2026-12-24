import type { Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// Plan an order keeps the order being typed while the person looks at another tab and comes back, saved or not (the
// owner, Dec 24: "keep the order and proceed"). The order is kept for the person who typed it: another person signing
// in on the same page meets their own start, and signing out drops it.

const panel = (page: Page) => page.getByRole('tabpanel')
const openTab = (page: Page, name: string) => page.getByRole('tab', { name }).click()

async function ownLine(page: Page) {
  await page.getByTestId('start-own').click()
  const line = page.getByTestId('line-1')
  await line.getByLabel('Item').fill('Tote bag')
  await line.getByLabel('Color').fill('Olive')
  await line.getByLabel('Fabric type').fill('Canvas')
  await line.getByLabel('Quantity').fill('500')
  await line.getByLabel('Pieces per marker').fill('10')
  await line.getByLabel('Marker length').fill('6')
  await line.getByLabel('Perimeter per piece').fill('40')
}

test('Plan an order keeps the typed order and its run choices across tabs, without saving', async ({ page }) => {
  await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
  await page.goto('/')
  await openTab(page, 'Plan an order')
  await expect(page.getByTestId('start-own')).toBeVisible()
  await ownLine(page)
  // The run choices and the order's words
  await panel(page).getByRole('button', { name: 'Per piece' }).click()
  await page.getByTestId('horizon-plus').click()
  await page.getByTestId('horizon-plus').click()
  await panel(page).getByLabel('Allow cutting over the order').check()
  await panel(page).getByLabel('Order name').fill('Kept order')
  await panel(page).getByLabel('Product or style').fill('Tote T-1')
  await panel(page).getByLabel('Description').fill('Typed, never saved')
  // A one-run change (solo mode is Admin, who sees them)
  await page.locator('#one-pick').selectOption('site:max_plies')
  await page.getByTestId('one-run').getByRole('button', { name: 'Add', exact: true }).click()
  await page.locator('#one-max_plies').fill('30')
  await expect(page.getByTestId('answer-value')).toBeVisible()
  // The answer follows the last edit a quarter second later; read it once it has.
  await page.waitForTimeout(600)
  const answer = await page.getByTestId('answer-value').textContent()

  await openTab(page, 'Saved results')
  await expect(page.getByTestId('order')).toHaveCount(0)
  await openTab(page, 'Settings')
  await expect(page.getByTestId('order')).toHaveCount(0)
  await openTab(page, 'Plan an order')

  const line = page.getByTestId('line-1')
  await expect(line.getByLabel('Item')).toHaveValue('Tote bag')
  await expect(line.getByLabel('Color')).toHaveValue('Olive')
  await expect(line.getByLabel('Fabric type')).toHaveValue('Canvas')
  await expect(line.getByLabel('Quantity')).toHaveValue('500')
  await expect(line.getByLabel('Pieces per marker')).toHaveValue('10')
  await expect(line.getByLabel('Marker length')).toHaveValue('6')
  await expect(line.getByLabel('Perimeter per piece')).toHaveValue('40')
  await expect(page.getByTestId('line-2')).toHaveCount(0)
  await expect(page.getByTestId('mode-known')).toHaveAttribute('aria-pressed', 'true')
  await expect(panel(page).getByRole('button', { name: 'Per piece' })).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByTestId('horizon')).toHaveText('3 shifts')
  await expect(panel(page).getByLabel('Allow cutting over the order')).toBeChecked()
  await expect(panel(page).getByLabel('Order name')).toHaveValue('Kept order')
  await expect(panel(page).getByLabel('Product or style')).toHaveValue('Tote T-1')
  await expect(panel(page).getByLabel('Description')).toHaveValue('Typed, never saved')
  await expect(page.locator('#one-max_plies')).toHaveValue('30')
  // Still the person's own order, not the sample, and the same answer
  await expect(page.getByTestId('load-sample')).toBeVisible()
  await expect(page.getByTestId('start-own')).toHaveCount(0)
  await expect(page.getByTestId('answer-value')).toHaveText(answer!)

  // Estimate markers is kept too, with the choices only it shows
  await page.getByTestId('mode-estimate').click()
  await panel(page).getByRole('button', { name: 'Shorter lays' }).click()
  await page.getByTestId('keep-styles').uncheck()
  await openTab(page, 'Guide')
  await openTab(page, 'Plan an order')
  await expect(page.getByTestId('mode-estimate')).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByTestId('line-1').getByLabel('Item')).toHaveValue('Tote bag')
  await expect(panel(page).getByRole('button', { name: 'Shorter lays' })).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByTestId('keep-styles')).not.toBeChecked()
  await expect(panel(page).getByLabel('Allow cutting over the order')).toBeChecked()
})

test('another person signing in does not see the first person\'s unsaved order, and signing out drops it', async ({ page }) => {
  // Team mode with made-up accounts: the page's session, sign-in and sign-out answers are stood in for here; the rest
  // goes to the real backend.
  let who: string | null = null
  await page.route('**/api/session', route => route.fulfill({ json: who
    ? { mode: 'team', app_version: '0.1.0', roles: ['Reader', 'Creator', 'PowerUser', 'Admin'], legal_hours: [],
        signed_in: true, username: who, role: 'Creator', configurator: false, can_run: true }
    : { mode: 'team', app_version: '0.1.0', roles: ['Reader', 'Creator', 'PowerUser', 'Admin'], legal_hours: [], signed_in: false } }))
  await page.route('**/api/login', async (route) => {
    who = String(route.request().postDataJSON().username)
    await route.fulfill({ json: { token: `made-up-${who}`, username: who, role: 'Creator' } })
  })
  await page.route('**/api/logout', async (route) => {
    who = null
    await route.fulfill({ status: 204, body: '' })
  })
  await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))

  async function signInAs(username: string) {
    await page.getByLabel('User name').fill(username)
    await page.getByLabel('Password').fill('made-up-password')
    await page.getByRole('button', { name: 'Sign in' }).click()
    await expect(page.getByTestId('signed-in-as')).toContainText(username)
  }
  async function signOut() {
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page.getByLabel('User name')).toBeVisible()
  }

  await page.goto('/')
  await signInAs('ana.cutter')
  await openTab(page, 'Plan an order')
  await expect(page.getByTestId('start-own')).toBeVisible()
  await ownLine(page)
  await panel(page).getByLabel('Order name').fill('Ana draft')
  // Kept for Ana while they move between tabs
  await openTab(page, 'Saved results')
  await openTab(page, 'Plan an order')
  await expect(page.getByTestId('line-1').getByLabel('Item')).toHaveValue('Tote bag')

  await signOut()
  await signInAs('beto.spreader')
  await openTab(page, 'Plan an order')
  // Beto meets the sample, not Ana's order
  await expect(page.getByTestId('start-own')).toBeVisible()
  await expect(page.getByTestId('line-1').getByLabel('Item')).not.toHaveValue('Tote bag')
  await expect(panel(page).getByLabel('Order name')).not.toHaveValue('Ana draft')

  // Ana signing back in after signing out meets the sample too: the sign-out dropped Ana's unsaved order
  await signOut()
  await signInAs('ana.cutter')
  await openTab(page, 'Plan an order')
  await expect(page.getByTestId('start-own')).toBeVisible()
  await expect(page.getByTestId('line-1').getByLabel('Item')).not.toHaveValue('Tote bag')
})
