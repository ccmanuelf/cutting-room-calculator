import type { Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'
import { parseGuide } from '../../src/guide/parse'

// The owner's final recheck (Dec 24, "Fix all four"): every worked example on the Guide tab, the quick answer's
// included, must read whole without a sideways swipe, its last line (the expected answer) in view. Each box is
// measured at 360 px (a phone) and at 1280 px, in English and Spanish: nothing in it is wider than the box, the box
// is no wider than the page, and its last line sits inside both. The examples' text is the tested text
// (backend/tests/test_guide.py), so this only measures how it is drawn.

const LANGS = [
  { lang: 'en', guide: 'Guide' },
  { lang: 'es', guide: 'Guía' },
] as const

const BOXES = '[data-testid="guide-example"], [data-testid="guide-quick"]'

function exampleCount(lang: string) {
  const text = readFileSync(new URL(`../../src/guide/${lang}.md`, import.meta.url), 'utf8')
  return parseGuide(text).filter(block => block.kind === 'example' || block.kind === 'quick').length
}

async function measure(page: Page) {
  return page.locator(BOXES).evaluateAll((boxes) => {
    const out: string[] = []
    const page = document.documentElement.clientWidth
    boxes.forEach((box, n) => {
      const where = `box ${n + 1} (${(box as HTMLElement).innerText.trim().split('\n').pop()?.slice(0, 40)})`
      const outer = box.getBoundingClientRect()
      // 1 px for rounding: a cut line is far wider.
      if (box.scrollWidth > box.clientWidth + 1)
        out.push(`${where}: content ${box.scrollWidth} px wide in a ${box.clientWidth} px box`)
      if (outer.left < 0 || outer.right > page + 0.5)
        out.push(`${where}: box from ${Math.round(outer.left)} to ${Math.round(outer.right)} px on a ${page} px page`)
      // Every label and value: none wider than its own cell, none past the box's edge.
      for (const cell of box.querySelectorAll('dt, dd')) {
        const r = cell.getBoundingClientRect()
        if (cell.scrollWidth > cell.clientWidth + 1)
          out.push(`${where}: "${(cell as HTMLElement).innerText.slice(0, 40)}" ${cell.scrollWidth} px in a ${cell.clientWidth} px cell`)
        if (r.left < outer.left - 0.5 || r.right > outer.right + 0.5)
          out.push(`${where}: "${(cell as HTMLElement).innerText.slice(0, 40)}" runs past the box`)
      }
      // The last line is the expected answer: its value is in the box and on the page.
      const last = box.querySelector('dl > dd:last-of-type')
      if (!last) {
        out.push(`${where}: no expected answer`)
        return
      }
      const r = last.getBoundingClientRect()
      if (r.width === 0 || r.height === 0 || r.right > outer.right + 0.5 || r.right > page + 0.5 || r.left < 0)
        out.push(`${where}: expected answer "${(last as HTMLElement).innerText}" not fully in view`)
    })
    return out
  })
}

for (const width of [360, 1280]) {
  test.describe(`at ${width} px, the guide's example boxes`, () => {
    test.use({ viewport: { width, height: 800 } })

    for (const { lang, guide } of LANGS) {
      test(`wrap and show their answer, in ${lang === 'en' ? 'English' : 'Spanish'}`, async ({ page }) => {
        await page.addInitScript(l => localStorage.setItem('language', l), lang)
        await page.goto('/')
        await page.getByRole('tab', { name: guide }).click()
        await expect(page.getByTestId('guide')).toBeVisible()
        await expect(page.locator(BOXES)).toHaveCount(exampleCount(lang))
        expect(await measure(page)).toEqual([])
        // And the page itself scrolls no sideways.
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true)
      })
    }
  })
}
