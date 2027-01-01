<script setup lang="ts">
import type { Problem } from '@/lib/order'
import type { CutDetails, DetailKey } from '@/lib/simple'
import { useI18n } from 'vue-i18n'

// The quick answer's cut details (the owner's pick, Jan 1 2027: "Show and edit"): one line on the answer card names
// the cut perimeter, panels and drill holes per garment the answer used, and whether they are still the sample's, and
// opens the three fields right there, filled with them. A value the planner's checks turn down says why beside its
// field, in the planner's words, and the fields stay open until it is fixed.
const props = defineProps<{
  /** The line, read from the request behind the answer shown; empty while there is no answer. */
  text: string
  details: CutDetails
  problems: Partial<Record<DetailKey, Problem>>
  open: boolean
  /** The perimeter's unit as the page shows it: in, or cm under the metric switch. */
  perUnit: string
}>()
const emit = defineEmits<{ toggle: [], set: [key: DetailKey, value: string] }>()
const { t } = useI18n()

const FIELDS: { key: DetailKey, id: string, mode: 'decimal' | 'numeric' }[] = [
  { key: 'perimeter', id: 's-per', mode: 'decimal' },
  { key: 'panels', id: 's-pan', mode: 'numeric' },
  { key: 'drill', id: 's-drill', mode: 'numeric' },
]
const label = (key: DetailKey) => (key === 'perimeter' ? `${t('simple.details.perimeter')} (${props.perUnit})` : t(`simple.details.${key}`))
const blocked = () => Object.keys(props.problems).length > 0
</script>

<template>
  <div class="cdet" data-testid="cut-details">
    <p class="cline">
      <span v-if="text" id="s-details-line" data-testid="cut-details-line">{{ text }}</span>
      <button
        v-if="!blocked()"
        type="button"
        class="link"
        :aria-expanded="open"
        aria-controls="s-details"
        :aria-describedby="text ? 's-details-line' : undefined"
        data-testid="cut-details-toggle"
        @click="emit('toggle')"
      >
        {{ open ? t('simple.details.done') : t('simple.details.change') }}<span class="sr-only">: {{ t('simple.details.toggleName') }}</span>
      </button>
    </p>
    <fieldset v-show="open" id="s-details" class="cfields" data-testid="cut-details-fields">
      <legend class="sr-only">{{ t('simple.details.legend') }}</legend>
      <p class="chelp">{{ t('simple.details.help') }}</p>
      <div v-for="f in FIELDS" :key="f.key" class="cf">
        <label class="fl" :for="f.id">{{ label(f.key) }}</label>
        <input
          :id="f.id"
          class="qin num"
          :inputmode="f.mode"
          autocomplete="off"
          :data-testid="`detail-${f.key}`"
          :value="details[f.key]"
          :aria-invalid="!!problems[f.key]"
          :aria-describedby="problems[f.key] ? `${f.id}-msg` : undefined"
          @input="emit('set', f.key, ($event.target as HTMLInputElement).value)"
        >
        <span v-if="problems[f.key]" :id="`${f.id}-msg`" class="rowmsg" role="status" :data-testid="`detail-${f.key}-msg`">{{ t(`cut.problem.${problems[f.key]}`) }}</span>
      </div>
    </fieldset>
  </div>
</template>

<style scoped>
.cdet { width: 100%; margin: 14px 0 0; border-top: 1px solid var(--border-strong); padding-top: 8px; }
.cline { margin: 0; min-height: 44px; display: flex; flex-wrap: wrap; align-items: center; gap: 0 8px; font-size: 15px; color: var(--muted-foreground); text-wrap: pretty; }
.link { display: inline-flex; align-items: center; border: 0; background: none; padding: 0 4px; min-height: 44px; min-width: 44px; color: var(--primary); font-weight: 600; cursor: pointer; text-decoration: underline; text-underline-offset: 3px; font-size: 15px; }
.cfields { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin: 4px 0 0; padding: 0; border: 0; min-width: 0; }
.chelp { grid-column: 1 / -1; margin: 0; font-size: 14px; color: var(--subtle-foreground); }
.cf { display: grid; align-content: start; min-width: 0; }
.fl { display: block; font-size: 14px; font-weight: 600; color: var(--muted-foreground); margin-bottom: 4px; }
.qin { width: 100%; min-height: 46px; border: 1px solid var(--input); background: var(--card); color: var(--foreground); border-radius: var(--radius-md); padding: 0 12px; font-size: 17px; }
.qin.num { text-align: right; font-variant-numeric: tabular-nums; }
.qin[aria-invalid="true"] { border-color: var(--warning); background: var(--warning-soft); }
.rowmsg { color: var(--warning); font-weight: 600; font-size: 14px; margin-top: 4px; }
@container app (max-width: 420px) {
  .cfields { grid-template-columns: minmax(0, 1fr); }
}
</style>
