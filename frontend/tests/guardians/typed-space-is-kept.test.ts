// @vitest-environment node
// Guardian: a space typed between words and a tag is written where Vue keeps it, inside an expression.
//
// Vue's compiler drops a text that is only spaces when it is the first or last thing inside an element or a
// <template>, so `{{ value }}<template v-if="unit"> <small>{{ unit }}</small></template>` renders "100.0yd". It looks
// right in the source, and an HTML file would keep it, and was written three times: an order field's label (pull
// request 15), a tile's value and unit and a setting's name and mark (the pull request after). Correct:
// `{{ value }}<small v-if="unit">{{ ` ${unit}` }}</small>`, or `<template v-if="mark">{{ ' ' }}<small>` where the
// tag's own text must stay as it is. A space on a line of its own, before a line break, is only layout and is not
// flagged.
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { parse } from 'vue/compiler-sfc'

const frontend = fileURLToPath(new URL('../..', import.meta.url))
const fixture = join(frontend, 'tests/fixtures/dropped-space.vue')
const USE = 'write the space in an expression: <small v-if="unit">{{ ` ${unit}` }}</small>, or {{ \' \' }} before the tag'
// Allowed exceptions, each with its reason, as "file:line". None so far.
const ALLOWED: Record<string, string> = {}

function vueFiles(folder: string): string[] {
  return readdirSync(folder).flatMap((entry) => {
    const path = join(folder, entry)
    if (statSync(path).isDirectory())
      return vueFiles(path)
    return entry.endsWith('.vue') ? [path] : []
  })
}

interface Node { type: number, tag?: string, loc: { start: { offset: number }, end: { offset: number } }, children?: Node[] }

// Each space typed on one line at the start or end of an element's or a <template>'s content, as "file:line <tag>".
function droppedSpaces(path: string): string[] {
  const source = readFileSync(path, 'utf8')
  const root = parse(source, { filename: path }).descriptor.template?.ast as Node | undefined
  const out: string[] = []
  const line = (offset: number) => source.slice(0, offset).split('\n').length
  const flag = (gap: string, offset: number, tag: string) => {
    if (/^[ \t]+$/.test(gap))
      out.push(`${relative(frontend, path)}:${line(offset)} <${tag}>`)
  }
  const walk = (node: Node) => {
    const kids = node.children ?? []
    if (node.type === 1 && kids.length) {
      const head = source.slice(node.loc.start.offset, kids[0]!.loc.start.offset)
      flag(head.slice(head.lastIndexOf('>') + 1), kids[0]!.loc.start.offset, node.tag!)
      const tail = source.slice(kids.at(-1)!.loc.end.offset, node.loc.end.offset)
      flag(tail.slice(0, Math.max(tail.lastIndexOf('</'), 0)), kids.at(-1)!.loc.end.offset, node.tag!)
    }
    kids.forEach(walk)
  }
  // The template's own root: its children are what the <template> block holds.
  if (root)
    walk(root)
  return out
}

describe('a space typed between words and a tag is kept', () => {
  it('is flagged in the fixture, once for each of its three dropped spaces and not for the two kept ones', () => {
    expect(droppedSpaces(fixture)).toEqual([
      'tests/fixtures/dropped-space.vue:6 <template>',
      'tests/fixtures/dropped-space.vue:7 <span>',
      'tests/fixtures/dropped-space.vue:8 <span>',
    ])
  })

  it('is written inside an expression in every .vue file of the page', () => {
    const hits = vueFiles(join(frontend, 'src')).flatMap(droppedSpaces).filter(hit => !(hit.split(' ')[0]! in ALLOWED))
    expect(hits.map(hit => `${hit}: Vue drops this space; ${USE}`)).toEqual([])
  })
})
