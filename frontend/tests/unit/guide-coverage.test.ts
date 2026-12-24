import { describe, expect, it } from 'vitest'
import app from '@/App.vue?raw'
import enGuide from '@/guide/en.md?raw'
import esGuide from '@/guide/es.md?raw'
import { inlineRuns, parseGuide } from '@/guide/parse'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

// The guide covers every part of the app (the owner, Dec 24: it should "properly reflect each and every portion of the
// app"). Every tab App.vue shows has a section whose heading names it, in both languages, so a new tab fails here
// until the guide explains it; the two languages hold the same sections and blocks, in the same order; and every role
// is named in each.
const tabs = [...app.matchAll(/<TabsTrigger[^>]*\bvalue="([a-z]+)"/g)].map(m => m[1]!)

describe.each([['en', enGuide, en], ['es', esGuide, es]] as const)('the guide (%s)', (_lang, guide, words) => {
  const headings = parseGuide(guide).filter(b => b.kind === 'heading').map(b => (b as { text: string }).text.toLowerCase())

  it('has a section for every tab of the app', () => {
    expect(tabs).toEqual(['simple', 'plan', 'saved', 'settings', 'guide', 'accounts'])
    for (const tab of tabs) {
      const name = (words.tabs as Record<string, string>)[tab]!.toLowerCase()
      expect(headings.filter(h => h.includes(name)), `no heading names the tab "${name}"`).not.toEqual([])
    }
  })

  it('names every role', () => {
    for (const role of Object.values(words.roles))
      expect(guide).toContain(role)
  })
})

describe('the two guides', () => {
  it('hold the same blocks in the same order', () => {
    const shape = (text: string) => parseGuide(text).map(b => b.kind)
    expect(shape(esGuide)).toEqual(shape(enGuide))
  })
})

describe('a guide paragraph', () => {
  it('shows on-screen names in bold and section names in italics', () => {
    expect(inlineRuns('Press **Save result**, see *Exports*.')).toEqual([
      { text: 'Press ', style: 'plain' },
      { text: 'Save result', style: 'bold' },
      { text: ', see ', style: 'plain' },
      { text: 'Exports', style: 'italic' },
      { text: '.', style: 'plain' },
    ])
  })

  it('keeps a lone asterisk as text', () => {
    expect(inlineRuns('2 * 3')).toEqual([{ text: '2 * 3', style: 'plain' }])
  })

  it('leaves no asterisk unpaired in either guide', () => {
    for (const guide of [enGuide, esGuide]) {
      for (const block of parseGuide(guide)) {
        if (block.kind === 'paragraph')
          expect(inlineRuns(block.text).filter(r => r.style === 'plain' && r.text.includes('*')).map(r => r.text)).toEqual([])
      }
    }
  })
})
