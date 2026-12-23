// The one-run changes a saved run kept, as "Run again" brings them back (Dec 23: one set of cutting values). A run
// saved before then kept the cutting values it changed under the fabric type they were for; the site has one set of
// them now. This reads them the way the backend does (backend/app/service.py _one_run_site): a fabric type's change
// applies to the one set, so it covers every line; a blank tolerance there meant the site's and changes nothing; the
// run's own site changes win; and where two fabric types give one setting different values, nothing is picked: those
// are kept by fabric type and sent as kept, so the backend refuses them with its own message.
import type { OneRun } from '@/api'

type Value = number | boolean | null

export interface KeptOneRun {
  /** What applies to the one set: the run's site changes and its fabric types' changes that agree. */
  site: Record<string, Value>
  /** The settings two fabric types gave different values, by fabric type, to send as kept. */
  conflicts: Record<string, Record<string, Value>>
  /** Each setting a fabric type's change now sets for every line, with the fabric types that held it. */
  covered: { name: string, fabrics: string[] }[]
}

const blank = (key: string, value: unknown) => key === 'overproduction_pct' && (value === null || value === '')

export function keptOneRun(oneRun: OneRun | undefined): KeptOneRun {
  const site: Record<string, Value> = { ...(oneRun?.site ?? {}) }
  const byFabric = Object.entries(oneRun?.fabric_types ?? {})
  const merged = new Map<string, { value: Value, fabrics: string[] }>()
  const clashing = new Set<string>()
  for (const [fabric, changes] of byFabric) {
    for (const [key, value] of Object.entries(changes ?? {})) {
      if (blank(key, value))
        continue
      const held = merged.get(key)
      if (!held)
        merged.set(key, { value, fabrics: [fabric] })
      else if (held.value !== value)
        clashing.add(key)
      else
        held.fabrics.push(fabric)
    }
  }
  const conflicts: KeptOneRun['conflicts'] = {}
  for (const [fabric, changes] of byFabric) {
    for (const [key, value] of Object.entries(changes ?? {})) {
      if (clashing.has(key) && !blank(key, value))
        (conflicts[fabric] ??= {})[key] = value
    }
  }
  const covered: KeptOneRun['covered'] = []
  for (const [key, { value, fabrics }] of merged) {
    if (clashing.has(key) || key in site)
      continue
    site[key] = value
    covered.push({ name: key, fabrics })
  }
  return { site, conflicts, covered }
}
