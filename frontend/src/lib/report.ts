// The result's tables as rows of label, value and unit: the same tables the exports carry
// (backend/app/exports.py, report_rows), with labels in the chosen language and lengths in the chosen units.
import type { Result } from '@/api'
import { i18n } from '@/i18n'
import { withUnit } from '@/lib/format'
import { shownUnit, toShown } from '@/lib/units'

export interface Row { label: string, value: string }
export interface Section { key: string, rows: Row[] }

const t = (key: string, args?: Record<string, unknown>) => i18n.global.t(key, args ?? {})

function shown(value: number, unit: string): string {
  return withUnit(toShown(value, unit), shownUnit(unit))
}

export function summaryRows(result: Result): Row[] {
  const out = result.output
  return [
    { label: t('result.piecesOrdered'), value: withUnit(out.order.quantity, 'pieces') },
    { label: t('result.piecesCut'), value: withUnit(out.order.pieces_cut, 'pieces') },
    { label: t('result.over'), value: withUnit(out.order.over, 'pieces') },
    { label: t('result.spreads'), value: withUnit(out.counts.spreads, 'count') },
    { label: t('result.plies'), value: withUnit(out.counts.plies, 'count') },
  ]
}

export function bomRows(result: Result): Row[] {
  const bom = result.output.bom
  const rows: Row[] = [
    { label: t('result.fabric'), value: shown(bom.fabric_yd, 'yd') },
    { label: t('result.fabricPerPiece'), value: withUnit(toShown(bom.fabric_yd_per_piece, 'yd/piece'), shownUnit('yd/piece')) },
    { label: t('result.marker'), value: shown(bom.marker_yd, 'yd') },
    { label: t('result.rolls'), value: withUnit(bom.rolls, 'count') },
  ]
  for (const g of bom.groups) {
    rows.push({ label: t('result.groupFabric', { group: g.group }), value: shown(g.fabric_yd, 'yd') })
    rows.push({ label: t('result.groupRolls', { group: g.group }), value: withUnit(g.rolls, 'count') })
  }
  return rows
}

const MINUTES = ['spreading', 'roll_loading', 'cutting', 'handling', 'plotter_handling', 'crew', 'printing', 'marker_making']

export function minuteRows(result: Result): Row[] {
  const m = result.output.minutes
  return MINUTES.map(key => ({ label: t(`minutes.${key}`), value: withUnit(m[key], 'min') }))
}

export function capacityRows(result: Result): Row[] {
  const c = result.output.capacity
  return [
    { label: t('result.piecesPerWeek'), value: withUnit(c.pieces_per_week, 'pieces/week') },
    { label: t('result.pliesPerWeek'), value: withUnit(c.plies_per_week, 'plies/week') },
    { label: t('result.piecesPerHour'), value: withUnit(c.pieces_per_hour, 'pieces/h') },
    { label: t('result.pliesPerHour'), value: withUnit(c.plies_per_hour, 'plies/h') },
    { label: t('result.hoursPerWeek'), value: withUnit(c.hours_per_week, 'h') },
    { label: t('result.daysOfCutting'), value: withUnit(c.days, 'days') },
    { label: t('result.setBy'), value: t(`bottleneck.${c.bottleneck}`) },
    { label: t('result.crewNeeded'), value: withUnit(c.crew_needed, 'people') },
    { label: t('result.shareOfWeek'), value: withUnit(c.share_of_week, 'share') },
    { label: t('result.shareOfHorizon', { days: c.horizon_days }), value: withUnit(c.share_of_horizon, 'share') },
  ]
}

const COST = ['spreading', 'roll_loading', 'cutting', 'handling', 'plotter_handling', 'marker_making']

export function costRows(result: Result): Row[] {
  const cost = result.output.cost
  if (!cost)
    return []
  return [
    ...COST.filter(k => k in cost.labor_by_activity).map(k => ({ label: t(`minutes.${k}`), value: withUnit(cost.labor_by_activity[k], '$') })),
    { label: t('cost.labor'), value: withUnit(cost.labor, '$') },
    { label: t('cost.marker'), value: withUnit(cost.marker, '$') },
    { label: t('cost.total'), value: withUnit(cost.total, '$') },
    { label: t('cost.perPiece'), value: withUnit(cost.per_piece, '$/piece') },
  ]
}

export function cutPlanRows(result: Result) {
  return result.output.spreads.map((s: any) => ({
    id: s.index,
    spread: s.index,
    group: s.group,
    plies: s.plies,
    lay: Number(toShown(s.lay_length_yd, 'yd')!.toFixed(2)),
    items: s.items.map((i: any) => `${t('result.row', { row: i.row })} ${i.item} ${i.size}`.trim() + ` × ${i.pieces_per_ply}`).join('; '),
    pieces: s.pieces,
  }))
}
