// Plan an order's working order, kept outside the screen (the owner, Dec 24: "keep the order and proceed"). A tab's
// panel is taken off the page while another tab shows, so the order the person is typing lives here, the way the
// quick answer keeps its order outside its screen, and coming back to the tab shows it as it was left, saved or not.
// It is kept for one person (solo, or the name signed in): another person signing in on this page never sees it, and
// signing out drops it. It lives in this page's memory only, and a reload of the page starts from the saved order or
// the sample, as before. Profiles and settings are not kept: the screen reads them fresh each time it opens.
import type { RunChoices, SessionInfo } from '@/api'
import type { KeptOneRun } from '@/lib/oneRunKept'
import type { Line, Mode } from '@/lib/order'
import type { System } from '@/lib/units'
import { FIELDS, readNumber } from '@/lib/order'
import { fromShown, shownUnit, toShown } from '@/lib/units'

/** Everything Plan an order holds as the person's input. */
export interface PlanDraft {
  /** The units the lengths in the lines were typed in. */
  system: System
  profileId: number | null
  name: string
  product: string
  description: string
  lines: Line[]
  mode: Mode
  choices: RunChoices
  /** Still the published sample, untouched. */
  sample: boolean
  /** Opened from a guide example ("Try it"), untouched since. */
  fromGuide: { pliesSkipped: boolean } | null
  /** The one-run changes, as typed or ticked, and the setting picked to add next. */
  oneRunSite: Record<string, string | boolean>
  oneRunPick: string
  /** A run saved before Dec 23: the fabric types' clashing changes and the ones that now cover every line. */
  keptFabric: KeptOneRun['conflicts']
  covered: KeptOneRun['covered']
  /** Saved as it stands: the saved result and the settings version it was figured on; null once edited since. */
  saved: { id: number, version: number } | null
}

/** Whose order it is: the same key the quick answer uses for its own. */
export const planOwner = (session: SessionInfo | null) => `${session?.mode ?? ''}:${session?.username ?? ''}`

let kept: { owner: string, draft: PlanDraft } | null = null

// A copy, so the screen's later edits never reach what is kept, nor the kept order the next screen's edits. Every
// value is text, a number, true or false, so a JSON copy is exact.
const copy = (draft: PlanDraft): PlanDraft => JSON.parse(JSON.stringify(draft)) as PlanDraft

/** Keeps the order as it is now, for this person, in place of any order kept before. */
export function keepPlan(owner: string, draft: PlanDraft) {
  kept = { owner, draft: copy(draft) }
}

/** This person's kept order, or null. An order kept for anyone else is dropped, not shown. */
export function keptPlan(owner: string): PlanDraft | null {
  if (kept && kept.owner !== owner)
    kept = null
  return kept ? copy(kept.draft) : null
}

/** Drops the kept order (signing out). */
export function dropPlan() {
  kept = null
}

/** A typed value from one system to the other in its stored unit: a readable number, rounded to 6 decimals; null
 * when there is nothing to convert (blank or unreadable text, or a unit the switch leaves alone). */
function converted(text: string, unit: string, from: System, to: System): string | null {
  const v = readNumber(text)
  if (!unit || shownUnit(unit, 'metric') === unit || v === null || Number.isNaN(v))
    return null
  return String(Number((toShown(fromShown(v, unit, from) as number, unit, to) as number).toFixed(6)))
}

/** The lengths in the lines, from one system to the other, the way the screen converts its fields when the switch
 * moves: each length field with a readable number, rounded to 6 decimals; anything else stays as typed. */
export function convertLengths(lines: Line[], mode: Mode, from: System, to: System) {
  for (const line of lines) {
    for (const f of FIELDS[mode]) {
      const text = converted(line.values[f.key], f.unit ?? '', from, to)
      if (text !== null)
        line.values[f.key] = text
    }
  }
}

/** The one-run changes, from one system to the other, the same way: each value typed for a setting whose unit the
 * switch converts (unitOf gives the setting's stored unit), rounded to 6 decimals; an on/off setting, a count, a blank
 * or unreadable text stays as typed (the separate review of pull request 19: 60 in stayed "60" and was sent as 60 cm). */
export function convertOneRun(oneRun: Record<string, string | boolean>, unitOf: (key: string) => string, from: System, to: System) {
  for (const [key, value] of Object.entries(oneRun)) {
    const text = typeof value === 'string' ? converted(value, unitOf(key), from, to) : null
    if (text !== null)
      oneRun[key] = text
  }
}
