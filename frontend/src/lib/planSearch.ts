// The joint ply-height search (ratio markers, step 2; owner's decisions, Dec 19 and Dec 25). The page shows the quick
// plan at once (`plan=quick`), then asks again for the searched plan and shows it in place of the quick one when it
// comes back. On the public demo the search does not run, and the page says where it does.

export interface PlanSearchGroup {
  group: string
  quick_spreads: number
  spreads: number
  quick_over: number
  over: number
  improved: boolean
  stopped: boolean
}

export interface PlanSearch {
  state: 'done' | 'quick' | 'demo'
  can_improve: boolean
  groups: PlanSearchGroup[]
}

/** Whether a quick answer is worth asking again for: an estimate group the search could still improve. */
export function wantsSearch(search: PlanSearch | undefined): boolean {
  return search?.state === 'quick' && search.can_improve
}

export type SearchNote =
  | { key: 'cut.search.running' }
  | { key: 'cut.search.failed' }
  | { key: 'cut.search.fewer', n: number }
  | { key: 'cut.search.better' }
  | { key: 'cut.search.demo' }
  | null

/**
 * The one line the answer shows about the search, or none. A saved run from before the search carries none. `failed`:
 * the search failed after the quick plan was shown, which stands.
 */
export function searchNote(search: PlanSearch | undefined, running: boolean, failed = false): SearchNote {
  if (running)
    return { key: 'cut.search.running' }
  if (failed)
    return { key: 'cut.search.failed' }
  if (!search)
    return null
  if (search.state === 'demo')
    return search.can_improve ? { key: 'cut.search.demo' } : null
  if (search.state !== 'done')
    return null
  const fewer = search.groups.reduce((n, g) => n + (g.improved ? g.quick_spreads - g.spreads : 0), 0)
  if (fewer > 0)
    return { key: 'cut.search.fewer', n: fewer }
  // Fewer pieces over, or fewer spreads under the preferred lowest ply height, with as many spreads.
  return search.groups.some(g => g.improved) ? { key: 'cut.search.better' } : null
}
