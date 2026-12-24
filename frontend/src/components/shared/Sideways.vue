<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

// A table wider than the screen scrolls sideways inside this box, never the page. While part of it is out of view, a
// line under it says so, so no column or button is hidden off the edge without a word (the thread calculator's test
// at 390 px found buttons past the edge with nothing to say they were there).
const { t } = useI18n()
const box = ref<HTMLElement | null>(null)
const wider = ref(false)
let observer: ResizeObserver | undefined

function measure() {
  const el = box.value
  wider.value = !!el && el.scrollWidth > el.clientWidth + 1
}

onMounted(() => {
  measure()
  if (typeof ResizeObserver === 'function' && box.value) {
    observer = new ResizeObserver(measure)
    observer.observe(box.value)
    for (const child of Array.from(box.value.children))
      observer.observe(child)
  }
})
onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <div class="sideways">
    <div ref="box" class="box" data-testid="sideways" :tabindex="wider ? 0 : undefined" :role="wider ? 'region' : undefined" :aria-label="wider ? t('shell.sideways') : undefined">
      <slot />
    </div>
    <p v-if="wider" class="hint" data-testid="sideways-hint">
      {{ t('shell.sideways') }}
    </p>
  </div>
</template>

<style scoped>
.sideways { min-width: 0; max-width: 100%; }
.box { overflow-x: auto; max-width: 100%; }
.box:focus-visible { outline: 2px solid var(--ring); outline-offset: 2px; }
.hint { margin: 6px 0 0; font-size: 13px; color: var(--muted-foreground); }
/* No text under 14 px at phone width (the owner's sweep at 360 px, Dec 23). */
@container (max-width: 700px) { .hint { font-size: 14px; } }
</style>
