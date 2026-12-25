import { describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import { searchNote, wantsSearch } from '@/lib/planSearch'

// The joint ply-height search (ratio markers, step 2): the page shows the quick plan, asks again when an estimate
// group could still do better, and says in one line what the search did; on the public demo it says where it runs.

const group = (quick: number, spreads: number, improved = quick > spreads) =>
  ({ group: 'Body · Black', quick_spreads: quick, spreads, quick_over: 0, over: 0, improved, stopped: false })

describe('the joint ply-height search on the page', () => {
  it('asks again only for a quick answer the search could improve', () => {
    expect(wantsSearch({ state: 'quick', can_improve: true, groups: [] })).toBe(true)
    expect(wantsSearch({ state: 'quick', can_improve: false, groups: [] })).toBe(false)
    expect(wantsSearch({ state: 'done', can_improve: true, groups: [] })).toBe(false)
    expect(wantsSearch({ state: 'demo', can_improve: true, groups: [] })).toBe(false)
    expect(wantsSearch(undefined)).toBe(false)
  })

  it('says the search is running, then how many spreads it saved, and nothing when it saved none', () => {
    expect(searchNote({ state: 'quick', can_improve: true, groups: [] }, true)).toEqual({ key: 'cut.search.running' })
    expect(searchNote({ state: 'done', can_improve: true, groups: [group(3, 2), group(5, 3)] }, false))
      .toEqual({ key: 'cut.search.fewer', n: 3 })
    expect(searchNote({ state: 'done', can_improve: true, groups: [group(3, 3)] }, false)).toBeNull()
    // As many spreads, but fewer pieces over or fewer spreads under the floor: the plan still changed, and says so.
    expect(searchNote({ state: 'done', can_improve: true, groups: [group(3, 3, true)] }, false)).toEqual({ key: 'cut.search.better' })
    expect(searchNote({ state: 'done', can_improve: true, groups: [] }, false, true)).toEqual({ key: 'cut.search.failed' })
    expect(searchNote({ state: 'done', can_improve: false, groups: [] }, false)).toBeNull()
    expect(searchNote(undefined, false)).toBeNull()
  })

  it('says on the demo that the search runs on your own computer, only where it could help', () => {
    expect(searchNote({ state: 'demo', can_improve: true, groups: [] }, false)).toEqual({ key: 'cut.search.demo' })
    expect(searchNote({ state: 'demo', can_improve: false, groups: [] }, false)).toBeNull()
  })

  it('reads in English and Spanish, with one spread and many', () => {
    for (const lang of ['en', 'es'] as const) {
      const t = (key: string, n?: number) => (n === undefined ? i18n.global.t(key, {}, { locale: lang }) : i18n.global.t(key, { n }, { locale: lang, plural: n }))
      expect(t('cut.search.running')).not.toBe('cut.search.running')
      for (const key of ['cut.search.demo', 'cut.search.better', 'cut.search.failed'])
        expect(t(key)).not.toBe(key)
      expect(t('cut.search.fewer', 1)).toContain('1')
      expect(t('cut.search.fewer', 1)).not.toBe(t('cut.search.fewer', 2))
    }
    expect(i18n.global.t('cut.search.fewer', { n: 2 }, { locale: 'es', plural: 2 })).toContain('2 tendidos')
  })
})
