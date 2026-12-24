import type { Page } from '@playwright/test'
import { expect, test } from '@playwright/test'
import { goToDark } from './helpers'

// The owner's final sweep at 360 px (Dec 23) found, on the full planner, Saved results, Settings and the shared header
// and tabs: tabs 26 px tall, header buttons 36 to 42 px, text of 13 and 11 px, Settings' number boxes squeezed to 22 to
// 36 px wide, the app's title cut off, clipped text and one low-contrast label. This test opens every tab at 360 × 800,
// in English and Spanish, with every folded section open, and measures the whole page as a phone shows it: the shared
// header and tabs and the open tab. The quick screen keeps its own 360 px test in simple.spec.ts.

const WIDTH = 360

// Controls a finger presses. A checkbox or radio is pressed through its label, so its label is the target measured.
const TARGETS = 'button, a[href], input, select, textarea, summary, [role="tab"], [role="button"]'

// Allowed, each with its reason. Matched against the element's closest ancestor selector.
const ALLOWED = {
  // AG Grid's own focus guards and scroll parts, not controls and never pressed, and its words for a screen reader,
  // drawn in a 1 px box on purpose.
  grid: '.ag-tab-guard, .ag-body-horizontal-scroll, .ag-body-vertical-scroll, .ag-sticky-top, .ag-sticky-bottom, .ag-aria-description-container',
}

// With `only`, the contrast of the text in the elements it selects and nothing else (a wider screen keeps its own sizes).
async function audit(page: Page, where: string, only?: string) {
  // Past any color change still running after a press.
  await page.waitForTimeout(400)
  const found = await page.evaluate(({ width, targets, allowed, only }) => {
    const out: string[] = []
    const shown = (el: Element) => {
      const box = el.getBoundingClientRect()
      if (box.width === 0 || box.height === 0)
        return false
      for (let node: Element | null = el; node; node = node.parentElement) {
        const style = getComputedStyle(node)
        if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0)
          return false
      }
      // A tab panel not chosen is out of view; a tab button not chosen is still on screen and is measured.
      return !el.closest('.sr-only, .sr, [hidden], [aria-hidden="true"], [role="tabpanel"][data-state="inactive"]')
    }
    const name = (el: Element) => ((el as HTMLElement).innerText || el.getAttribute('aria-label') || el.id || el.tagName).trim().replace(/\s+/g, ' ').slice(0, 40)
    // Inside a box that scrolls sideways on its own (a wide table or the grid), not the page.
    const inScroller = (el: Element) => {
      for (let node = el.parentElement; node && node !== document.body; node = node.parentElement) {
        const ox = getComputedStyle(node).overflowX
        if (ox === 'auto' || ox === 'scroll')
          return true
      }
      return false
    }

    // A color as red, green, blue and alpha, from what the browser computes; null for a form this cannot read.
    const parse = (value: string): number[] | null => {
      const m = value.match(/^rgba?\(([^)]+)\)$/) ?? value.match(/^color\(srgb ([^)]+)\)$/)
      if (!m)
        return null
      const parts = m[1]!.split(/[\s,/]+/).filter(Boolean).map(Number)
      const scale = value.startsWith('color(') ? 255 : 1
      return [parts[0]! * scale, parts[1]! * scale, parts[2]! * scale, parts[3] ?? 1]
    }
    const over = (top: number[], under: number[]) => top.slice(0, 3).map((v, i) => v * top[3]! + under[i]! * (1 - top[3]!)).concat(1)
    const luminance = (c: number[]) => {
      const [r, g, b] = c.slice(0, 3).map((v) => {
        const x = v / 255
        return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4
      }) as [number, number, number]
      return 0.2126 * r + 0.7152 * g + 0.0722 * b
    }
    const contrastOf = (el: Element): number | null => {
      const layers: number[][] = []
      for (let node: Element | null = el; node; node = node.parentElement) {
        const style = getComputedStyle(node)
        if (style.backgroundImage !== 'none')
          return null
        const bg = parse(style.backgroundColor)
        if (bg === null)
          return null
        if (bg[3]! > 0)
          layers.push(bg)
        if (bg[3] === 1)
          break
      }
      let under = [255, 255, 255, 1]
      for (const layer of layers.reverse())
        under = over(layer, under)
      const fg = parse(getComputedStyle(el).color)
      if (fg === null)
        return null
      const [hi, lo] = [luminance(over(fg, under)), luminance(under)].sort((x, y) => y - x) as [number, number]
      return (hi + 0.05) / (lo + 0.05)
    }

    if (only) {
      const els = Array.from(document.querySelectorAll(only)).filter(shown)
      if (!els.length)
        out.push(`nothing shown matches ${only}`)
      for (const el of els) {
        const ratio = contrastOf(el)
        if (ratio === null || ratio < 4.5)
          out.push(`text "${(el as HTMLElement).innerText.trim().slice(0, 30)}" has contrast ${ratio === null ? 'that cannot be read' : ratio.toFixed(2)}`)
      }
      return out
    }

    // 1. No sideways scroll of the page, and no element wider than the screen or past its edge.
    if (document.documentElement.scrollWidth > window.innerWidth)
      out.push(`the page scrolls sideways: ${document.documentElement.scrollWidth} px wide`)
    for (const el of Array.from(document.body.querySelectorAll('*'))) {
      if (!shown(el) || inScroller(el) || el.closest(allowed.grid))
        continue
      const box = el.getBoundingClientRect()
      if (box.width > width + 0.5 || box.right > width + 0.5 || box.left < -0.5)
        out.push(`${el.tagName.toLowerCase()} "${name(el)}" runs past the screen: ${Math.round(box.left)} to ${Math.round(box.right)} px`)
    }

    // 2. Every control at least 44 px tall; an icon-only one 44 px wide too.
    for (const raw of Array.from(document.querySelectorAll(targets))) {
      if (raw.closest(allowed.grid))
        continue
      const input = raw as HTMLInputElement
      if (raw.tagName === 'INPUT' && input.type === 'hidden')
        continue
      const el = raw.tagName === 'INPUT' && ['checkbox', 'radio'].includes(input.type) ? (raw.closest('label') ?? raw) : raw
      if (!shown(el))
        continue
      // A link inside a sentence is sized by its line (WCAG 2.5.8's inline exception): words of the same sentence run
      // on before or after it. A link that stands after a finished sentence, as Flow's "See the math for every step"
      // does, is a target of its own and is measured (the owner's recheck at 360 px, Dec 23, found it 20 px tall).
      if (el.tagName === 'A' && el.parentElement && ['P', 'LI', 'SPAN', 'DD'].includes(el.parentElement.tagName)) {
        const whole = el.parentElement.textContent!
        const at = whole.indexOf(el.textContent!)
        const before = whole.slice(0, at).trim()
        const after = whole.slice(at + el.textContent!.length).trim()
        if (/^[\p{L}\p{N}]/u.test(after) || (before && !/[.!?:;]$/.test(before)))
          continue
      }
      const box = el.getBoundingClientRect()
      if (box.height < 44 - 0.5)
        out.push(`${el.tagName.toLowerCase()} "${name(el)}" is ${Math.round(box.height)} px tall`)
      if (!(el as HTMLElement).innerText?.trim() && box.width < 44 - 0.5)
        out.push(`icon-only ${el.tagName.toLowerCase()} "${name(el)}" is ${Math.round(box.width)} px wide`)
      // A box for a number or a word wide enough to show what is in it.
      if (['INPUT', 'SELECT'].includes(raw.tagName) && !['checkbox', 'radio'].includes(input.type)) {
        if (box.width < 72)
          out.push(`${raw.tagName.toLowerCase()} "${name(raw)}" is ${Math.round(box.width)} px wide`)
        // A number is read whole; a long free-text value scrolls inside its box, as any text box does.
        if (['decimal', 'numeric'].includes(input.inputMode) && input.value && input.scrollWidth > input.clientWidth + 1)
          out.push(`input "${name(raw)}" cuts off its value "${input.value}"`)
      }
    }

    // 3. No text under 14 px, no word broken one letter per line, no text cut off.
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const text = node.textContent!.trim()
      const el = node.parentElement!
      if (!text || ['SCRIPT', 'STYLE', 'OPTION'].includes(el.tagName) || !shown(el) || el.closest(allowed.grid))
        continue
      const style = getComputedStyle(el)
      const size = Number.parseFloat(style.fontSize)
      if (size < 14)
        out.push(`text "${text.slice(0, 30)}" is ${style.fontSize}`)
      // Readable: WCAG's 4.5:1 for text, 3:1 for large text (24 px, or 18.66 px bold), against the colors drawn under
      // it. A disabled control is exempt; text over a pattern is measured where the pattern can't be read.
      if (!el.closest(':disabled')) {
        const ratio = contrastOf(el)
        const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700)
        if (ratio !== null && ratio < (large ? 3 : 4.5))
          out.push(`text "${text.slice(0, 30)}" has contrast ${ratio.toFixed(2)}`)
      }
      const range = document.createRange()
      range.selectNodeContents(node)
      // One line per row of the text's boxes; two letters or fewer per line, in a word longer than three, is a word
      // broken down the screen.
      const lines = new Set(Array.from(range.getClientRects()).filter(r => r.width > 0).map(r => Math.round(r.top))).size
      const longest = Math.max(...text.split(/\s+/).map(w => w.length))
      if (longest > 3 && lines > 1 && text.replace(/\s+/g, '').length / lines <= 2)
        out.push(`text "${text.slice(0, 30)}" breaks one letter per line`)
      // Cut off: the text runs past the edge of a box that hides what overflows it. A box that scrolls stops the
      // search, since what is past its edge is reached by scrolling.
      const rects = Array.from(range.getClientRects()).filter(r => r.width > 0)
      for (let box = el as Element | null; box && box !== document.body; box = box.parentElement) {
        const ox = getComputedStyle(box).overflowX
        if (ox === 'auto' || ox === 'scroll')
          break
        if (ox !== 'hidden' && ox !== 'clip')
          continue
        const edge = box.getBoundingClientRect()
        if (rects.some(r => r.right > edge.right + 1 || r.left < edge.left - 1)) {
          out.push(`text "${text.slice(0, 30)}" is cut off by ${box.tagName.toLowerCase()}.${String((box as HTMLElement).className).split(' ')[0]}`)
          break
        }
      }
    }

    // 4. The header's title whole.
    const title = document.querySelector('header h1')!
    if (title.scrollWidth > title.clientWidth)
      out.push(`the title "${title.textContent}" is cut off`)
    return out
  }, { width: WIDTH, targets: TARGETS, allowed: ALLOWED, only })
  expect.soft(found, where).toEqual([])
  // Spanish pages name the PowerUser in Spanish and call an order "orden" (the owner's sweep, Dec 23).
  if (where.startsWith('es:'))
    expect.soft((await page.locator('body').innerText()).match(/PowerUser|\bpedidos?\b/gi), where).toBeNull()
}

// Opens every folded section of the tab in view, and anything it adds, until none is left closed.
async function openAll(page: Page) {
  const panel = page.getByRole('tabpanel')
  for (let round = 0; round < 10; round += 1) {
    const closed = panel.locator('button[aria-expanded="false"]:visible')
    if (await closed.count() === 0)
      return
    await closed.first().click()
  }
}

async function openTab(page: Page, name: string | RegExp) {
  await page.getByRole('tab', { name }).click()
  await expect(page.getByRole('tab', { name })).toHaveAttribute('data-state', 'active')
}

const LANGS = [
  { lang: 'en', tabs: { simple: 'Quick answer', plan: 'Plan an order', saved: 'Saved results', settings: 'Settings', guide: 'Guide', accounts: 'Accounts' } },
  { lang: 'es', tabs: { simple: 'Respuesta rápida', plan: 'Planear una orden', saved: 'Resultados guardados', settings: 'Configuración', guide: 'Guía', accounts: 'Cuentas' } },
] as const

test.describe('at 360 px, every tab', () => {
  test.use({ viewport: { width: WIDTH, height: 800 } })

  for (const { lang, tabs } of LANGS) {
    test(`fits, is pressable and reads, in ${lang === 'en' ? 'English' : 'Spanish'}`, async ({ page }) => {
      test.setTimeout(120_000)
      await page.addInitScript(l => localStorage.setItem('language', l), lang)
      await page.goto('/')
      await expect(page.getByRole('tab', { name: tabs.simple })).toHaveAttribute('data-state', 'active')
      await audit(page, `${lang}: ${tabs.simple}`)

      // The full planner, on its sample order, in both kinds of order, with a one-run change and every section open.
      await openTab(page, tabs.plan)
      await expect(page.getByTestId('tiles')).toBeVisible()
      await page.locator('#one-pick').selectOption({ index: 1 })
      await page.getByTestId('one-run').getByRole('button').last().click()
      await openAll(page)
      await audit(page, `${lang}: ${tabs.plan}, known markers`)
      await page.getByTestId('save').click()
      await expect(page.getByTestId('save')).toBeDisabled()
      await audit(page, `${lang}: ${tabs.plan}, saved`)
      await page.getByTestId('mode-estimate').click()
      await expect(page.getByTestId('optimize-help')).toBeVisible()
      await openAll(page)
      await audit(page, `${lang}: ${tabs.plan}, estimated markers`)

      // A saved result opened, every section open.
      await openTab(page, tabs.saved)
      await page.locator('.ag-row').first().click()
      await expect(page.getByTestId('saved-result')).toBeVisible()
      await openAll(page)
      await audit(page, `${lang}: ${tabs.saved}`)

      // Settings: every group on the one page.
      await openTab(page, tabs.settings)
      await expect(page.getByTestId('versions')).toBeVisible()
      await audit(page, `${lang}: ${tabs.settings}`)

      await openTab(page, tabs.guide)
      await expect(page.getByTestId('guide')).toBeVisible()
      await audit(page, `${lang}: ${tabs.guide}`)

      await openTab(page, tabs.accounts)
      await audit(page, `${lang}: ${tabs.accounts}`)
    })
  }
})

// Pull request 15 put the plies on a lay-plan bar on a card-colored label at phone width only; at desktop width they
// still read white on the bar's gray at about 3.8:1. The label now holds at every width, in both themes.
test('at 1280 px, the plies on the lay-plan bars read at 4.5:1 or more, light and dark', async ({ page }) => {
  await page.goto('/')
  await openTab(page, 'Plan an order')
  await expect(page.getByTestId('tiles')).toBeVisible()
  await openAll(page)
  await expect(page.getByTestId('lay-plan')).toBeVisible()
  const plies = '.crc .tb .cnt:not(.out)'
  await audit(page, 'light, 1280 px', plies)
  await goToDark(page)
  await audit(page, 'dark, 1280 px', plies)
})
