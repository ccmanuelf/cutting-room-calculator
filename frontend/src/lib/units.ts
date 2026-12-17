// Lengths show in yards and inches by default, with a metric switch (conventions note, section 7). Values are stored
// and calculated in yards and inches; the switch converts what is shown and what is typed, nothing else.
import { computed, ref } from 'vue'

export type System = 'imperial' | 'metric'

const KEY = 'units'
const YD_TO_M = 0.9144 // exact, by definition of the international yard
const IN_TO_CM = 2.54 // exact, by definition of the international inch

function readSaved(): System {
  try {
    return localStorage.getItem(KEY) === 'metric' ? 'metric' : 'imperial'
  }
  catch {
    return 'imperial'
  }
}

const current = ref<System>(readSaved())

export const units = computed<System>({
  get: () => current.value,
  set: (value) => {
    // A second click on the chosen side of a toggle clears it; keep the choice instead.
    if (value !== 'imperial' && value !== 'metric')
      return
    current.value = value
    try {
      localStorage.setItem(KEY, value)
    }
    catch {
      // Storage can be blocked. The switch still works for this visit.
    }
  },
})

// Multiplier from the stored unit to the shown unit, and the shown unit's name, per stored unit.
const METRIC: Record<string, { factor: number, unit: string }> = {
  'yd': { factor: YD_TO_M, unit: 'm' },
  'in': { factor: IN_TO_CM, unit: 'cm' },
  'yd/piece': { factor: YD_TO_M, unit: 'm/piece' },
  'min/yd': { factor: 1 / YD_TO_M, unit: 'min/m' },
  'min/in': { factor: 1 / IN_TO_CM, unit: 'min/cm' },
  '$/yd': { factor: 1 / YD_TO_M, unit: '$/m' },
}

export function shownUnit(stored: string, system: System = current.value): string {
  return system === 'metric' ? METRIC[stored]?.unit ?? stored : stored
}

export function toShown(value: number | null | undefined, stored: string, system: System = current.value) {
  if (value === null || value === undefined)
    return value ?? null
  return system === 'metric' && METRIC[stored] ? value * METRIC[stored].factor : value
}

export function fromShown(value: number | null, stored: string, system: System = current.value) {
  if (value === null)
    return null
  return system === 'metric' && METRIC[stored] ? value / METRIC[stored].factor : value
}
