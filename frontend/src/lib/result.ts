// What the result's views read from a run: the backend's output, gathered the way the page shows it. Nothing here
// calculates a figure; it picks figures out and puts them together.
import type { Result, SettingUsed } from '@/api'

export function setting(view: Result, scope: string, name: string): SettingUsed | undefined {
  return view.settings_used.find(s => s.scope === scope && s.name === name)
}

export function tableLength(view: Result): number {
  return Number(setting(view, 'site', 'table_length_yd')?.value ?? 0)
}

export interface Spread {
  index: number
  marker: number
  group: string
  plies: number
  lay: number
  fabric: number
  pieces: number
  items: { row: number, item: string, size: string, pieces_per_ply: number, pieces: number }[]
}

export interface Group {
  name: string
  fabric_type: string
  color: string
  fabric_yd: number
  rolls: number
  ordered: number
  cut: number
  over_past_splice: number
  splice: number
  tolerance: number
  roll_length: number
  spreads: Spread[]
}

export function groups(view: Result): Group[] {
  const out = view.output
  return out.bom.groups.map((g: any) => ({
    name: g.group,
    fabric_type: g.fabric_type,
    color: g.color,
    fabric_yd: g.fabric_yd,
    rolls: g.rolls,
    roll_length: g.roll_length_yd,
    ordered: g.ordered,
    cut: g.pieces,
    over_past_splice: g.over_past_splice,
    splice: g.splice_pieces,
    tolerance: g.tolerance_pieces,
    spreads: out.spreads.filter((s: any) => s.group === g.group).map((s: any) => ({
      index: s.index,
      marker: s.marker,
      group: s.group,
      plies: s.plies,
      lay: s.lay_length_yd,
      fabric: s.fabric_yd,
      pieces: s.pieces,
      items: s.items,
    })),
  }))
}

/** Spreads whose lay is longer than the table: the plan still counts them, and the page says "if the lays fit". */
export function longSpreads(view: Result): Spread[] {
  const table = tableLength(view)
  return groups(view).flatMap(g => g.spreads).filter(s => table > 0 && s.lay > table + 1e-9)
}

export interface Activity { key: string, minutes: number, resource: 'crew' | 'support' | 'plotter' }

export function activities(view: Result): Activity[] {
  const m = view.output.minutes
  // The support crew handles the stacks and the plotter and makes new markers; with none, the cutting crew does.
  const support = view.output.capacity.support_crew > 0 ? 'support' : 'crew'
  const list: Activity[] = [
    { key: 'spreading', minutes: m.spreading, resource: 'crew' },
    { key: 'roll_loading', minutes: m.roll_loading, resource: 'crew' },
    { key: 'cutting', minutes: m.cutting, resource: 'crew' },
    { key: 'handling', minutes: m.handling, resource: support },
    { key: 'plotter_handling', minutes: m.plotter_handling, resource: support },
    { key: 'printing', minutes: m.printing, resource: 'plotter' },
  ]
  if (view.output.capacity.marker_making_on)
    list.push({ key: 'marker_making', minutes: m.marker_making, resource: support })
  return list
}

/** Both crews' minutes, marker making included: everything people do for this order. */
export function crewMinutes(view: Result): number {
  return view.output.minutes.crew + view.output.minutes.marker_making
}

/** What the numbers are for: "Product: <product> · <description>", or a plain note that the order names none. A
 * result saved before the fields existed names none. */
export function subjectLine(view: Result, t: (key: string, values?: Record<string, unknown>) => string): string {
  const named = [view.inputs?.product, view.inputs?.description].map(v => (v ?? '').trim()).filter(Boolean).join(' · ')
  return named ? t('cut.answer.product', { product: named }) : t('cut.answer.noProduct')
}

/** Whether a guide example opened with "Try it" runs on settings other than the guide's: a site setting (rates and
 * costs aside) or a setting of the example's fabric type differs from the shipped default, and the run does not set
 * it itself. A setting the example sets for its own run (its maximum plies) is the guide's, whatever the site keeps
 * (the second review, Dec 23). `overridden` names the run's own settings as the differences do: "crew", "Body.max_plies". */
export function guideSettingsDiffer(differs: Result['differs_from_default'], fabric: string, overridden: readonly string[]): boolean {
  return differs.some(d => !d.cost && !overridden.includes(d.name) && (!d.name.includes('.') || d.name.startsWith(`${fabric}.`)))
}
