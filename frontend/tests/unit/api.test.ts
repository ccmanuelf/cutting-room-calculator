// @vitest-environment node
// The page calls exactly the routes the backend serves: src/api-routes.json lists them, the backend's test checks
// the server against it, and this test checks src/api.ts against it. A route nobody calls, or a call to a route that
// does not exist, fails one of the two.
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import routes from '@/api-routes.json'

const source = readFileSync(fileURLToPath(new URL('../../src/api.ts', import.meta.url)), 'utf8')

// Turns each call in api.ts into [method, path], with ${...} parts written as {name} and the query left off.
function calls(): string[][] {
  const out: string[][] = []
  for (const match of source.matchAll(/send<.+?>\('(\w+)', [`'](\/api[^`']*)[`']/g))
    out.push([match[1], match[2].replace(/\?.*$/, '').replace(/\$\{[^}]+\}/g, '{}')])
  for (const match of source.matchAll(/fetch\(`(\/api[^`]*)`/g))
    out.push(['GET', match[1].replace(/\?.*$/, '').replace(/\$\{[^}]+\}/g, '{}')])
  return out
}

const normal = (path: string) => path.replace(/\{[^}]+\}/g, '{}')

describe('the API client', () => {
  it('calls every route the backend serves, and no other', () => {
    const called = calls().map(([method, path]) => `${method} ${path}`).sort()
    const served = routes.map(([method, path]) => `${method} ${normal(path)}`).sort()
    expect([...new Set(called)]).toEqual(served)
  })
})
