// The in-app guide is plain text with four kinds of block: "## " headings, paragraphs, ```example blocks whose lines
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

/** An example's inputs as an order the plan screen can open ("Try it"). Labels are the page's own words: "Line 1,
 * Quantity" names a field of line 1, and the maximum plies line is a one-run change for the first line's fabric. */
export function exampleOrder(
  example: Extract<GuideBlock, { kind: 'example' }>,
  fieldNames: Record<string, string>,
  lineWord: string,
  maxPliesLabel: string,
  stored: (name: string) => string = name => name,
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
    // A fabric type the guide names as the page shows it ("Cuerpo") goes to the plan by its stored name ("Body").
    lines[n - 1][key] = key === 'fabric_type'
      ? stored(value)
      : Number.isNaN(Number(value)) || ['item', 'size', 'color', 'marker'].includes(key) ? value : Number(value)
  }
  return { lines: lines.filter(Boolean), maxPlies }
}
