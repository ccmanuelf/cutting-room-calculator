<script setup lang="ts">
import type { Lang, Result } from '@/api'
import type { Style } from '@/lib/simple'
import { IconCheck, IconStack2, IconX } from '@tabler/icons-vue'
import { nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import { exactNumber } from '@/lib/format'
import { styleList, styleName } from '@/lib/simple'
import { shownUnit, toShown, units } from '@/lib/units'

// Where the simple screen's styles come from, kept in this one small component so it can be swapped when the owner
// settles it (open, Dec 23): the sample's style S-100, then each saved order whose lines all share one known marker,
// named by its product (or its name), newest first, each marker once. Saved results are open to every role, as the
// Saved results tab shows them. Picking one sets the style; nothing is saved.
const props = defineProps<{ current: Style, sample: Style }>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ pick: [Style], planner: [] }>()
const { t, locale } = useI18n()
const dialog = ref<HTMLDialogElement | null>(null)
const styles = ref<Style[] | null>(null)
const problem = ref('')

async function load() {
  styles.value = null
  problem.value = ''
  try {
    const rows = await api.runs()
    const lang = locale.value as Lang
    const results: Result[] = await Promise.all(rows.map(r => api.result(r.id, lang, units.value === 'metric' ? 'metric' : 'us')))
    styles.value = styleList(props.sample, results)
  }
  catch (error) {
    styles.value = [props.sample]
    problem.value = error instanceof Error ? error.message : String(error)
  }
}

watch(open, async (now) => {
  if (now) {
    void load()
    await nextTick()
    if (!dialog.value?.open)
      dialog.value?.showModal()
  }
  else if (dialog.value?.open) {
    dialog.value.close()
  }
})

const name = (style: Style) => styleName(style, locale.value, n => t('simple.styleUnnamed', { n }))
const markerLine = (style: Style) => t('simple.styles.markerLine', {
  s: style.marker.pieces_per_marker,
  l: `${exactNumber(toShown(style.marker.marker_length_yd, 'yd', units.value) as number)} ${shownUnit('yd', units.value)}`,
})
const inUse = (style: Style) => style.source === props.current.source

function pick(style: Style) {
  emit('pick', style)
  open.value = false
}
function planner() {
  open.value = false
  emit('planner')
}
</script>

<template>
  <dialog ref="dialog" class="spick" aria-labelledby="spick-h" data-testid="style-picker" @close="open = false">
    <div class="spick-head">
      <h2 id="spick-h">{{ t('simple.styles.title') }}</h2>
      <button type="button" class="ibtn" :aria-label="t('simple.styles.close')" @click="open = false"><IconX class="ic" aria-hidden="true" /></button>
    </div>
    <p v-if="styles === null" class="muted" role="status">{{ t('simple.styles.loading') }}</p>
    <template v-else>
      <p class="muted">{{ styles.length > 1 ? t('simple.styles.lead') : t('simple.styles.onlySample') }}</p>
      <ul class="spick-list">
        <li v-for="style in styles" :key="String(style.source)">
          <button type="button" class="spick-item" :aria-current="inUse(style) ? 'true' : undefined" :data-testid="`style-${style.source}`" @click="pick(style)">
            <span class="spick-name">{{ name(style) }}</span>
            <span class="spick-sub">{{ markerLine(style) }}</span>
            <span v-if="inUse(style)" class="spick-use"><IconCheck class="ic" aria-hidden="true" />{{ t('simple.styles.inUse') }}</span>
          </button>
        </li>
      </ul>
      <p v-if="problem" role="alert" class="problem">{{ problem }}</p>
      <button v-if="styles.length === 1" type="button" class="obtn" data-testid="style-open-planner" @click="planner">
        <IconStack2 class="ic" aria-hidden="true" />{{ t('simple.styles.openPlanner') }}
      </button>
    </template>
  </dialog>
</template>

<style scoped>
.spick { width: min(440px, calc(100vw - 32px)); max-height: calc(100dvh - 32px); border: 1px solid var(--border-strong); border-radius: 14px; background: var(--card); color: var(--foreground); padding: 16px 18px 18px; }
.spick::backdrop { background: color-mix(in srgb, var(--background) 80%, transparent); }
.spick-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 4px; }
.spick-head h2 { font: 700 18px/1.3 var(--font-display); margin: 0; }
.spick-head .ibtn { width: 44px; height: 44px; }
.muted { font-size: 15px; color: var(--muted-foreground); margin: 0 0 12px; }
.spick-list { list-style: none; margin: 0 0 12px; padding: 0; display: grid; gap: 8px; }
.spick-item { width: 100%; min-height: 48px; display: grid; gap: 2px; text-align: left; border: 1px solid var(--input); background: var(--card); color: var(--foreground); border-radius: var(--radius-md); padding: 8px 12px; cursor: pointer; font-size: 16px; }
.spick-item:hover { background: var(--secondary); }
.spick-item[aria-current="true"] { border-color: var(--primary); box-shadow: inset 0 0 0 1px var(--primary); }
.spick-name { font-weight: 700; overflow-wrap: anywhere; }
.spick-sub { font-size: 14px; color: var(--muted-foreground); }
.spick-use { display: inline-flex; align-items: center; gap: 4px; font-size: 14px; font-weight: 600; color: var(--primary); }
.problem { margin: 0 0 12px; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--warning-line); background: var(--warning-soft); font-size: 15px; }
</style>
