import { expect, test } from '@playwright/test'

// The spec's worked example (spec §8), run through the page the way a person would: the Guide's "Try it" fills the
// order, and the result must show the spec's answers. The browser tests use their own empty database (see
// playwright.config.ts), so the app starts in solo mode, where the one person is Admin and sees costs.
test('the worked example from the Guide gives the spec\'s answers', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('tab', { name: 'Guide' }).click()
  await page.getByTestId('guide-worked').getByRole('button', { name: 'Try it' }).click()

  await expect(page.getByRole('tab', { name: 'Plan an order' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('one-run-fabrics')).toBeVisible()
  await page.getByRole('button', { name: 'Run and save' }).click()

  const result = page.getByTestId('result')
  await expect(result.getByTestId('headline')).toContainText('43,800')
  await expect(result.getByTestId('section-summary')).toContainText('644.4')
  await expect(result.getByTestId('section-capacity')).toContainText('730')
  await expect(result.getByTestId('section-cost')).toContainText('112.79')
  await expect(result.getByTestId('assumptions')).toContainText('This run only')
})

test('each screen has at most one primary button', async ({ page }) => {
  await page.goto('/')
  for (const name of ['Plan an order', 'Saved results', 'Settings', 'Guide', 'Accounts']) {
    await page.getByRole('tab', { name }).click()
    const primaries = page.locator('[role="tabpanel"]:visible button[data-variant="default"]')
    expect(await primaries.count(), name).toBeLessThanOrEqual(1)
  }
})
