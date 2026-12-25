import { describe, expect, it } from 'vitest'
import { createLive } from '@/lib/liveAnswer'

// The live answer under Plan an order (ratio markers step 2, and the separate review of Dec 25): the quick plan
// first, the searched plan in its place, an older order's answers never landing on a newer one, and a failed search
// leaving the quick plan in view.

function deferred<T>() {
  let resolve!: (v: T) => void
  let reject!: (e: unknown) => void
  const promise = new Promise<T>((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

function harness() {
  const log: string[] = []
  const state = { shown: '' as string | null, searching: false, failed: '', searchFailed: false }
  const live = createLive<string>({
    show: (a) => { state.shown = a; state.searchFailed = false; log.push(`show ${a}`) },
    fail: (m) => { state.shown = null; state.failed = m },
    searching: (on) => { state.searching = on },
    searchFailed: () => { state.searchFailed = true },
  })
  return { live, state, log }
}

const tick = () => new Promise(r => setTimeout(r, 0))

describe('the live answer', () => {
  it('shows the quick plan, then the searched plan, and clears the running line', async () => {
    const { live, state } = harness()
    const full = deferred<string>()
    const run = live.run(async () => 'quick', () => full.promise, () => true)
    await tick()
    expect(state).toMatchObject({ shown: 'quick', searching: true })
    full.resolve('searched')
    await run
    expect(state).toMatchObject({ shown: 'searched', searching: false })
  })

  it('asks for no search when the quick plan cannot be improved', async () => {
    const { live, state, log } = harness()
    let asked = false
    await live.run(async () => 'quick', async () => { asked = true; return 'x' }, () => false)
    expect(asked).toBe(false)
    expect(log).toEqual(['show quick'])
    expect(state.searching).toBe(false)
  })

  it('never lets an older order\'s searched plan land on a newer order\'s answer', async () => {
    const { live, state, log } = harness()
    const oldFull = deferred<string>()
    const first = live.run(async () => 'old quick', () => oldFull.promise, () => true)
    await tick()
    live.edit() // the person edits the order: the old search is stale at once, before any wait
    expect(state.searching).toBe(false)
    await live.run(async () => 'new quick', async () => 'new searched', () => true)
    oldFull.resolve('old searched')
    await first
    expect(state.shown).toBe('new searched')
    expect(log).not.toContain('show old searched')
    expect(state.searching).toBe(false)
  })

  it('keeps the quick plan in view when the search fails', async () => {
    const { live, state } = harness()
    await live.run(async () => 'quick', async () => { throw new Error('search broke') }, () => true)
    expect(state).toMatchObject({ shown: 'quick', searching: false, searchFailed: true, failed: '' })
  })

  it('shows the message and no answer when the quick plan itself fails', async () => {
    const { live, state } = harness()
    await live.run(async () => { throw new Error('Row 1: quantity is missing') }, async () => 'x', () => true)
    expect(state).toMatchObject({ shown: null, failed: 'Row 1: quantity is missing', searchFailed: false })
  })
})
