// The live answer under Plan an order: the quick plan first, then, when an estimate group could still do better, the
// plan of the joint ply-height search in its place (ratio markers step 2; the owner's decisions of Dec 19). An edit
// makes every answer still on its way stale, so an older order's answer never lands on a newer one; a search that
// fails leaves the quick plan in view (the separate review, Dec 25).

export interface LiveHooks<T> {
  /** An answer to show. */
  show: (answer: T) => void
  /** No answer: the quick plan failed, with its message. */
  fail: (message: string) => void
  /** Whether the search is running for the answer shown. */
  searching: (on: boolean) => void
  /** The search failed; the quick plan shown stands. */
  searchFailed: () => void
}

export function createLive<T>(hooks: LiveHooks<T>) {
  let asked = 0
  return {
    /** Makes every answer on its way stale: call it the moment the order changes, before any wait. */
    edit() {
      asked++
      hooks.searching(false)
    },
    async run(quick: () => Promise<T>, full: () => Promise<T>, wants: (answer: T) => boolean) {
      const mine = ++asked
      hooks.searching(false)
      let shown = false
      try {
        const answer = await quick()
        if (mine !== asked)
          return
        hooks.show(answer)
        shown = true
        if (!wants(answer))
          return
        hooks.searching(true)
        const searched = await full()
        if (mine !== asked)
          return
        hooks.show(searched)
      }
      catch (error) {
        if (mine !== asked)
          return
        if (shown)
          hooks.searchFailed()
        else
          hooks.fail(error instanceof Error ? error.message : String(error))
      }
      finally {
        if (mine === asked)
          hooks.searching(false)
      }
    },
  }
}
