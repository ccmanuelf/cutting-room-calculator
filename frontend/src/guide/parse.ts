// The in-app guide is plain text with four kinds of block: "## " headings, paragraphs (with **bold** on-screen names and
// *italic* section names, inlineRuns), ```example blocks whose lines
// are "Label: value" inputs and "=> Name: value" expectations, each Name a formula of the math view, and ```quick
// blocks of the same form for the quick answer, each label a word that screen shows. backend/tests/test_guide.py runs
// every example through the calculator, and test_guide_quick.py and the browser test simple.spec.ts every quick one,
// so a number in the guide is a checked number.

export type GuideBlock =
  | { kind: 'heading', text: string }
  | { kind: 'paragraph', text: string }
  | { kind: 'example', inputs: [string, string][], expects: [string, string][] }
  | { kind: 'quick', inputs: [string, string][], expects: [string, string][] }

export function parseGuide(text: string): GuideBlock[] {
  const blocks: GuideBlock[] = []
  const lines = text.split('\n')
  let paragraph: string[] = []
  const flush = () => {
    if (paragraph.length)
      blocks.push({ kind: 'paragraph', text: paragraph.join(' ') })
    paragraph = []
  }
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim()
    const fence = /^```(example|quick)\b/.exec(line)
    if (fence) {
      flush()
      const example = { kind: fence[1] as 'example' | 'quick', inputs: [] as [string, string][], expects: [] as [string, string][] }
      for (i++; i < lines.length && !lines[i].trim().startsWith('```'); i++) {
        const row = lines[i].trim()
        const expect = row.startsWith('=> ')
        const body = expect ? row.slice(3) : row
        const cut = body.lastIndexOf(': ')
        if (cut > 0)
          (expect ? example.expects : example.inputs).push([body.slice(0, cut), body.slice(cut + 2)])
      }
      blocks.push(example)
    }
    else if (line.startsWith('## ')) {
      flush()
      blocks.push({ kind: 'heading', text: line.slice(3) })
    }
    else if (!line) {
      flush()
    }
    else {
      paragraph.push(line)
    }
  }
  flush()
  return blocks
}

export type GuideRun = { text: string, style: 'plain' | 'bold' | 'italic' }

/** A paragraph's text in runs: **a name the app shows on screen** in bold, *another section of the guide* in italics,
 * plain text otherwise. An asterisk with no partner stays as it is. */
export function inlineRuns(text: string): GuideRun[] {
  const runs: GuideRun[] = []
  const pattern = /\*\*(.+?)\*\*|\*([^*]+)\*/g
  let at = 0
  for (const match of text.matchAll(pattern)) {
    if (match.index > at)
      runs.push({ text: text.slice(at, match.index), style: 'plain' })
    runs.push(match[1] !== undefined ? { text: match[1], style: 'bold' } : { text: match[2]!, style: 'italic' })
    at = match.index + match[0].length
  }
  if (at < text.length)
    runs.push({ text: text.slice(at), style: 'plain' })
  return runs
}

/** An example's inputs as an order the plan screen can open ("Try it"). Labels are the page's own words: "Line 1,
 * Quantity" names a field of line 1, and the maximum plies line is a one-run change to the site's one set of cutting values. */
export function exampleOrder(
  example: Extract<GuideBlock, { kind: 'example' }>,
  fieldNames: Record<string, string>,
  lineWord: string,
  maxPliesLabel: string,
): { lines: Record<string, string | number>[], maxPlies: number | null } {
  const byName = Object.fromEntries(Object.entries(fieldNames).map(([key, name]) => [name, key]))
  const lines: Record<string, string | number>[] = []
  let maxPlies: number | null = null
  for (const [label, value] of example.inputs) {
    if (label === maxPliesLabel) {
      maxPlies = Number(value)
      continue
    }
    const cut = label.indexOf(', ')
    const n = Number(label.slice(0, cut).replace(lineWord, '').trim())
    const key = byName[label.slice(cut + 2)]
    if (!key || !Number.isInteger(n) || n < 1)
      continue
    lines[n - 1] ??= {}
    // A fabric is a name typed on the order (Dec 23): the guide's goes to the plan as the guide writes it ("Cuerpo").
    lines[n - 1][key] = Number.isNaN(Number(value)) || ['item', 'size', 'color', 'fabric_type', 'marker'].includes(key) ? value : Number(value)
  }
  return { lines: lines.filter(Boolean), maxPlies }
}

export type GuidePiece = { text: string, keep: boolean }

// A number: digits with their separators, a sign or a currency mark before, a % or punctuation after.
const NUMBER = /^[-+−$]?\d[\d.,]*%?[,.;:)]?$/

/** A label's or value's text in pieces, for drawing: each number with the word right after it (its unit, or the word
 * it counts: "5 rollos", "10 %") is one piece kept on one line, so a narrow screen never leaves a number at the end of
 * one line and its unit at the start of the next. The pieces join back to the text exactly; only the line breaks
 * change. */
export function keepUnits(text: string): GuidePiece[] {
  const parts = text.split(/(\s+)/)
  const pieces: GuidePiece[] = []
  const push = (piece: string, keep: boolean) => {
    const last = pieces.at(-1)
    if (!keep && last && !last.keep)
      last.text += piece
    else if (piece)
      pieces.push({ text: piece, keep })
  }
  // parts holds the words at even places and the spaces between them at odd places.
  for (let i = 0; i < parts.length; i += 2) {
    let piece = parts[i]
    let joined = false
    while (NUMBER.test(parts[i]) && i + 2 < parts.length) {
      piece += parts[i + 1] + parts[i + 2]
      joined = true
      i += 2
    }
    push(piece, joined)
    if (i + 1 < parts.length)
      push(parts[i + 1], false)
  }
  return pieces
}
