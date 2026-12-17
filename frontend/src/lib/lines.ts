// Order lines as the plan screen edits them, and what is sent to the backend.
import type { OrderLine, RunChoices } from '@/api'

/** What the plan screen can be filled with: a saved result's inputs or a guide example. */
export interface Fill {
  name: string
  lines: Partial<OrderLine>[]
  choices: RunChoices
  profile_id?: number
  one_run?: { fabric_types?: Record<string, Record<string, number | null>> }
}

export const DEFAULT_CHOICES: RunChoices = {
  overproduction_allowed: false,
  ticketing: 'stack',
  optimize: 'fewest_spreads',
  horizon_days: 1,
}

let nextKey = 1

export interface EditLine extends OrderLine { key: number }

export function blankLine(fabricType = ''): EditLine {
  return {
    key: nextKey++,
    item: '',
    size: '',
    color: '',
    fabric_type: fabricType,
    quantity: null,
    pieces_per_marker: null,
    marker_length_yd: null,
    yd_per_piece: null,
    perimeter_in: null,
    panels: 1,
    drill_holes: 0,
    new_marker: false,
    allow_grouping: true,
    overproduction_pct: null,
  }
}

export function fromSaved(line: Partial<OrderLine>): EditLine {
  return { ...blankLine(), ...line, key: nextKey++ } as EditLine
}

/** What the backend receives: empty fields left out, so a missing input is named by the run, not guessed here. */
export function toSend(lines: EditLine[], configurator: boolean): Partial<OrderLine>[] {
  return lines.map(({ key: _key, ...line }) => {
    const out: Record<string, unknown> = {}
    for (const [name, value] of Object.entries(line)) {
      if (value === null || value === '')
        continue
      if (name === 'overproduction_pct' && !configurator)
        continue
      out[name] = value
    }
    return out as Partial<OrderLine>
  })
}

export function parseNumber(text: string | number): number | null {
  if (typeof text === 'number')
    return Number.isFinite(text) ? text : null
  const trimmed = text.trim().replace(',', '.')
  if (!trimmed)
    return null
  const value = Number(trimmed)
  return Number.isFinite(value) ? value : null
}
