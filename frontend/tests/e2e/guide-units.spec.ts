import type { Page } from '@playwright/test'
import { expect, test } from '@playwright/test'

// The owner's final recheck (Dec 24, "Fix all four"): in the Guide tab's worked examples and its quick answer, no
// number may sit at the end of one line with its unit or the word it counts at the start of the next (the recheck
// found Spanish "660.3 yd, 5 / rollos"). Every label and value of every box is read token by token, at 360 px and
// 1280 px, in English and Spanish: each number and the token right after it must share one line. The text itself is
// the tested text (backend/tests/test_guide.py), so this only checks how it is drawn.

const LANGS = [
  { lang: 'en', guide: 'Guide' },
  { lang: 'es', guide: 'Guía' },
] as const

const BOXES = '[data-testid="guide-example"], [data-testid="guide-quick"]'

async function splits(page: Page) {
  return page.locator(BOXES).evaluateAll((boxes) => {
    // A number: digits with their separators, a sign or a currency mark before, a % or punctuation after.
    const NUMBER = /^[-+−$]?\d[\d.,]*%?[,.;:)]?$/
    const out: string[] = []
    let numbers = 0
    boxes.forEach((box, n) => {
      for (const cell of box.querySelectorAll('dt, dd')) {
        // The cell's text, and for each character the text node and offset it came from.
        const where: [Text, number][] = []
        let text = ''
        const walker = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT)
        for (let node = walker.nextNode() as Text | null; node; node = walker.nextNode() as Text | null) {
          for (let i = 0; i < node.data.length; i++)
            where.push([node, i])
          text += node.data
        }
        const tokens = [...text.matchAll(/\S+/g)].map(m => ({ word: m[0], start: m.index, end: m.index + m[0].length }))
        const rects = (t: { start: number, end: number }) => {
          const range = document.createRange()
          range.setStart(where[t.start][0], where[t.start][1])
          const [node, at] = where[t.end - 1]
          range.setEnd(node, at + 1)
          return [...range.getClientRects()].filter(r => r.width > 0 && r.height > 0)
        }
        for (let i = 0; i + 1 < tokens.length; i++) {
          if (!NUMBER.test(tokens[i].word))
            continue
          numbers++
          const a = rects(tokens[i]).at(-1)
          const b = rects(tokens[i + 1])[0]
          if (!a || !b) {
            out.push(`box ${n + 1}: "${tokens[i].word} ${tokens[i + 1].word}" not drawn`)
            continue
          }
          // One line: the two boxes overlap vertically by more than half a line.
          const overlap = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top)
          if (overlap < Math.min(a.height, b.height) / 2)
            out.push(`box ${n + 1}: "${tokens[i].word}" and "${tokens[i + 1].word}" on two lines, in "${text}"`)
        }
      }
    })
    return { numbers, out }
  })
}

for (const width of [360, 1280]) {
  test.describe(`at ${width} px, the guide's example boxes`, () => {
    test.use({ viewport: { width, height: 800 } })

    for (const { lang, guide } of LANGS) {
      test(`keep each number with its unit or counted word, in ${lang === 'en' ? 'English' : 'Spanish'}`, async ({ page }) => {
        await page.addInitScript(l => localStorage.setItem('language', l), lang)
        await page.goto('/')
        await page.getByRole('tab', { name: guide }).click()
        await expect(page.getByTestId('guide')).toBeVisible()
        await expect(page.locator(BOXES).first()).toBeVisible()
        const { numbers, out } = await splits(page)
        // The check reads real numbers, not an empty page.
        expect(numbers).toBeGreaterThan(20)
        expect(out).toEqual([])
      })
    }
  })
}
