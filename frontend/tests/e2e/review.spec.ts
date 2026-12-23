import type { Locator, Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// What a hands-on test of the thread calculator found on Dec 19, checked here in the cutting room calculator: Save
// that saved twice, "See the math" landing under the slim answer bar, the version line naming "solo", and tables at
// 390 px with buttons past the edge and nothing to say so.

async function firstVisit(page: Page) {
  await page.route('**/api/last-inputs', route => route.fulfill({ json: { inputs: null } }))
  await page.goto('/')
  // The app opens on the simple screen (Dec 23); these tests are about the full planner, one tab away.
  await page.getByRole('tab', { name: /^(Plan an order|Planear un pedido)$/ }).click()
  await expect(page.getByTestId('order')).toBeVisible()
  await expect(page.getByTestId('answer-value')).toBeVisible()
}

async function runsNamed(page: Page, name: string) {
  const rows = await (await page.request.get('/api/runs')).json() as { name: string }[]
  return rows.filter(r => r.name === name).length
}

test('Save reads Saved and saves once until the order changes', async ({ page }) => {
  await firstVisit(page)
  await page.getByLabel('Order name').fill('Save once')
  const save = page.getByTestId('save')
  await save.click()
  await expect(save).toHaveText('Saved')
  await expect(save).toBeDisabled()
  await save.click({ force: true })
  await expect(page.getByTestId('exports')).toBeVisible()
  expect(await runsNamed(page, 'Save once')).toBe(1)

  // A language switch is not a change to the order: the result stays saved, its exports stay
  await page.getByRole('button', { name: 'Spanish' }).click()
  await expect(save).toHaveText('Guardado')
  await page.getByRole('button', { name: 'Inglés' }).click()

  await page.getByTestId('line-1').getByLabel('Quantity').fill('1400')
  await expect(save).toHaveText('Save result')
  await expect(save).toBeEnabled()
})

test('settings save only a change, read Saved after it, and name solo mode as this computer', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('tab', { name: 'Settings' }).click()
  // A profile of its own, so the other tests keep the default settings
  await page.getByLabel('Profile name').fill('Review profile')
  await page.getByRole('button', { name: /^Copy from / }).click()
  const save = page.getByTestId('settings-save')
  await expect(save).toBeDisabled()
  await expect(page.getByTestId('settings-version')).toContainText('saved on this computer')

  const shift = page.getByRole('textbox', { name: 'Shift hours per day' })
  await shift.fill('9')
  await expect(save).toBeEnabled()
  await save.click()
  await expect(save).toHaveText('Saved')
  await expect(save).toBeDisabled()
  await expect(page.getByTestId('versions').locator('li')).toHaveCount(2)
  await expect(page.getByTestId('versions')).not.toContainText('solo')
  await expect(page.getByTestId('versions')).not.toContainText(', seed,')
})

for (const size of [{ width: 1280, height: 800 }, { width: 390, height: 844 }]) {
  test(`See the math puts its heading in view, under nothing, at ${size.width} px`, async ({ page }) => {
    await page.setViewportSize(size)
    await firstVisit(page)
    await page.getByRole('link', { name: 'See the math' }).first().click()
    // Whatever sits at the heading's place on the screen is the heading itself: not the slim answer bar, which shows
    // at the top of the window once the answer has scrolled away.
    await expect.poll(() => page.evaluate(() => {
      const h = document.getElementById('math-h')!
      const r = h.getBoundingClientRect()
      const slim = document.querySelector('.slim.show .slim-in')?.getBoundingClientRect()
      const state = `scrollY ${Math.round(window.scrollY)}, heading top ${Math.round(r.top)}, bar ${slim ? `to ${Math.round(slim.bottom)}` : 'hidden'}`
      if (r.top < 0 || r.bottom > window.innerHeight)
        return `out of view: ${state}`
      for (const x of [r.left + 4, r.left + r.width / 2]) {
        const at = document.elementFromPoint(x, r.top + 2)
        if (!at || !h.contains(at))
          return `covered by ${at?.className}: ${state}`
      }
      return 'clear'
    })).toBe('clear')
  })
}

test.describe('at phone width', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  // Nothing runs off the right edge of a phone: the page never scrolls sideways, and a control past the edge sits in
  // a table box that scrolls on its own and says so under it.
  async function fitsThePhone(page: Page, screen: string) {
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), screen)
      .toBeLessThanOrEqual(0)
    const loose = await page.evaluate(() => {
      const out: string[] = []
      for (const el of Array.from(document.querySelectorAll('button, select, input, a, [role="tab"]'))) {
        const box = el.getBoundingClientRect()
        if (box.width === 0 || box.height === 0 || getComputedStyle(el).visibility === 'hidden')
          continue
        if (box.right <= window.innerWidth + 0.5 && box.left >= -0.5)
          continue
        const scroller = el.closest('[data-testid="sideways"]')
        const hint = scroller?.parentElement?.querySelector('[data-testid="sideways-hint"]')
        if (!scroller || !hint)
          out.push(`${el.tagName.toLowerCase()} "${(el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 30)}" ends at ${Math.round(box.right)} px`)
      }
      return out
    })
    expect(loose, screen).toEqual([])
  }

  // Opens every folded section inside where, so the width check also covers the open math, minutes and settings.
  async function openEveryFold(where: Locator) {
    for (const toggle of await where.getByTestId('fold-toggle').all()) {
      if (await toggle.getAttribute('aria-expanded') === 'false')
        await toggle.click()
      await expect(toggle).toHaveAttribute('aria-expanded', 'true')
    }
  }

  test('every screen fits, in English and in Spanish', async ({ page }) => {
    for (const lang of ['en', 'es']) {
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await firstVisit(page)
      await fitsThePhone(page, `${lang}: plan`)
      await page.getByTestId('save').click()
      await expect(page.getByTestId('exports')).toBeVisible()
      await fitsThePhone(page, `${lang}: plan, saved`)
      await openEveryFold(page.getByRole('tabpanel'))
      await expect(page.getByTestId('math').getByTestId('fold-toggle')).toHaveText(lang === 'en' ? 'Hide how this was calculated' : 'Ocultar cómo se calculó')
      await fitsThePhone(page, `${lang}: plan, every section open`)

      for (const [tab, name] of [['saved', lang === 'en' ? 'Saved results' : 'Resultados guardados'],
        ['settings', lang === 'en' ? 'Settings' : 'Configuración'], ['guide', lang === 'en' ? 'Guide' : 'Guía'],
        ['accounts', lang === 'en' ? 'Accounts' : 'Cuentas']]) {
        await page.getByRole('tab', { name }).click()
        await expect(page.getByRole('tab', { name })).toHaveAttribute('aria-selected', 'true')
        if (tab === 'saved') {
          await page.getByRole('tabpanel').locator('.ag-row').first().click()
          await expect(page.getByTestId('saved-result')).toBeVisible()
        }
        await fitsThePhone(page, `${lang}: ${tab}`)
        if (tab === 'saved') {
          await openEveryFold(page.getByTestId('saved-result'))
          await fitsThePhone(page, `${lang}: saved, every section open`)
        }
      }
    }
  })
})
