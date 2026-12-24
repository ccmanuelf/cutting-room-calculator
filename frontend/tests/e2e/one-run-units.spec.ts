import type { Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// A one-run change that carries a unit follows the units switch, as the order's lengths do (the separate review of
// pull request 19, Dec 24). Through the real backend: an end allowance of 20 in reads 50.8 cm under the metric switch
// (20 × 2.54, exact), the request carries end_allowance_in 20 either way, and the answer's figures, which carry no
// length unit, are the same before, during and after a round trip of the switch.

async function sentEndAllowance(page: Page, act: () => Promise<unknown>) {
  const request = page.waitForRequest(r => r.url().includes('/api/preview') && r.method() === 'POST')
  await act()
  return (await request).postDataJSON().one_run?.site?.end_allowance_in
}

const figures = async (page: Page) => ({
  hours: await page.getByTestId('answer-value').textContent(),
  week: await page.getByTestId('tile-pw').textContent(),
  people: await page.getByTestId('tile-people').textContent(),
  markers: await page.getByTestId('tile-markers').textContent(),
})

test('a one-run change with a unit converts with the units switch and sends the same value', async ({ page }) => {
  await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
  await page.goto('/')
  await page.getByRole('tab', { name: 'Plan an order' }).click()
  await expect(page.getByTestId('start-own')).toBeVisible()

  // Solo mode is Admin, who sees the one-run changes.
  await page.locator('#one-pick').selectOption('site:end_allowance_in')
  await page.getByTestId('one-run').getByRole('button', { name: 'Add', exact: true }).click()
  // Let the answer the new row asked for go by, so the next request read is the one the typed value makes.
  await page.waitForTimeout(600)
  const row = page.locator('#one-end_allowance_in')
  const label = page.locator('label[for="one-end_allowance_in"]')
  expect(await sentEndAllowance(page, () => row.fill('20'))).toBe(20)
  await expect(page.getByTestId('tile-people')).toBeVisible()
  // The answer follows the last change a quarter second later; read it once it has.
  await page.waitForTimeout(600)
  const before = await figures(page)

  expect(await sentEndAllowance(page, () => page.getByRole('button', { name: 'Meters and centimeters' }).click())).toBe(20)
  await expect(row).toHaveValue('50.8')
  await page.waitForTimeout(600)
  expect(await figures(page)).toEqual(before)
  // The row names the unit its value is in.
  await expect(label).toHaveText('End allowance at each end of a ply cm')

  expect(await sentEndAllowance(page, () => page.getByRole('button', { name: 'Yards and inches' }).click())).toBe(20)
  await expect(row).toHaveValue('20')
  await expect(label).toHaveText('End allowance at each end of a ply in')
  await page.waitForTimeout(600)
  expect(await figures(page)).toEqual(before)
})
