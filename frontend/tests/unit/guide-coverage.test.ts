import { describe, expect, it } from 'vitest'
import app from '@/App.vue?raw'
import shell from '@/components/shared/AppShell.vue?raw'
import enGuide from '@/guide/en.md?raw'
import esGuide from '@/guide/es.md?raw'
import { inlineRuns, parseGuide } from '@/guide/parse'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

// The guide covers every part of the app (the owner, Dec 24: it should "properly reflect each and every portion of the
// app"). Every tab App.vue shows has a section whose heading names it and whose text shows the tab's name in bold, as
// the page shows it, in both languages, so a new tab fails here until the guide explains it (a heading that only
// shares a word, "Who this guide is for", does not count); every name in bold is text the page shows; the two
// languages hold the same sections and blocks, in the same order; and every role is named in each.
const tabs = [...app.matchAll(/<TabsTrigger[^>]*\bvalue="([a-z]+)"/g)].map(m => m[1]!)

/** Each section: its heading and the text of its paragraphs. */
function sections(guide: string) {
  const out: { heading: string, text: string }[] = []
  for (const block of parseGuide(guide)) {
    if (block.kind === 'heading')
      out.push({ heading: block.text, text: '' })
    else if (block.kind === 'paragraph' && out.length)
      out.at(-1)!.text += `${block.text}\n`
  }
  return out
}

/** Every string a locale shows, its plural forms apart and each {placeholder} read as N ("Duplicate line {n}" is
 * "Duplicate line N" in the guide). */
function shown(words: object): string[] {
  const out: string[] = []
  const walk = (v: unknown) => {
    if (typeof v === 'string')
      out.push(...v.split(' | ').map(part => part.replace(/\{\w+\}/g, 'N')))
    else if (v && typeof v === 'object')
      Object.values(v).forEach(walk)
  }
  walk(words)
  return out
}

/** The bold runs of every paragraph. */
const boldNames = (guide: string) => parseGuide(guide).flatMap(b => (b.kind === 'paragraph' ? inlineRuns(b.text) : []))
  .filter(r => r.style === 'bold').map(r => r.text)

describe.each([['en', enGuide, en], ['es', esGuide, es]] as const)('the guide (%s)', (_lang, guide, words) => {
  it('has a section for every tab of the app', () => {
    expect(tabs).toEqual(['simple', 'plan', 'saved', 'settings', 'guide', 'accounts'])
    for (const tab of tabs) {
      const name = (words.tabs as Record<string, string>)[tab]!
      const named = sections(guide).filter(s => s.heading.toLowerCase().includes(name.toLowerCase()) && s.text.includes(`**${name}**`))
      expect(named.map(s => s.heading), `no section names the tab "${name}" in its heading and shows it in bold`).not.toEqual([])
    }
  })

  it('shows in bold only names the page shows', () => {
    const page = shown(words)
    // The four button faces of the app bar are written in the code, not in a locale (App.vue, AppShell.vue).
    const inCode = (name: string) => ['yd · in', 'm · cm'].includes(name) ? app.includes(`>${name}<`) : ['EN', 'ES'].includes(name) && shell.includes(`short: '${name}'`)
    const unknown = boldNames(guide).filter(name => !page.some(text => text.includes(name)) && !inCode(name))
    expect(unknown).toEqual([])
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
