<script setup lang="ts">
import type { Result } from '@/api'
import { IconListDetails } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { number } from '@/lib/format'
import { shownUnit, toShown, units } from '@/lib/units'
import Sideways from '@/components/shared/Sideways.vue'

// The marker request list, in the floor's own columns (style, size, sets, copies, color, plies): what the nesting
// team draws and prints. Identical spreads are one marker with copies; a mixed marker lists each size it holds.
const props = defineProps<{ view: Result }>()
const { t } = useI18n()
const markers = computed(() => props.view.output.markers as any[])
const lu = computed(() => shownUnit('yd', units.value))
const L = (yd: number) => number(toShown(yd, 'yd', units.value) as number, 3)
</script>

<template>
  <section id="p-markers" class="panel sec-gap" aria-labelledby="mk-h" data-testid="marker-list">
    <div class="ph">
      <h3 id="mk-h" class="hic"><IconListDetails class="ic" aria-hidden="true" />{{ t('cut.markers.title') }}</h3>
      <span class="muted small">{{ t('cut.markers.lead', { n: markers.length }, markers.length) }}</span>
    </div>
    <Sideways>
      <table class="sprs">
        <thead>
          <tr>
            <th>{{ t('cut.markers.number') }}</th><th>{{ t('cut.markers.style') }}</th><th>{{ t('cut.markers.size') }}</th>
            <th>{{ t('cut.markers.sets') }}</th><th>{{ t('cut.markers.copies') }}</th><th>{{ t('cut.markers.color') }}</th>
            <th>{{ t('cut.markers.plies') }}</th><th>{{ t('cut.markers.length', { u: lu }) }}</th>
          </tr>
        </thead>
        <tbody>
          <template v-for="m in markers" :key="m.number">
            <tr v-for="(item, k) in m.items" :key="`${m.number}-${k}`">
              <td class="num">{{ k === 0 ? m.number : '' }}</td>
              <td>{{ item.style }}</td>
              <td>{{ item.size }}</td>
              <td class="num">{{ item.sets }}</td>
              <td class="num">{{ k === 0 ? m.copies : '' }}</td>
              <td>{{ k === 0 ? `${m.color} · ${m.fabric_type}` : '' }}</td>
              <td class="num">{{ k === 0 ? m.plies : '' }}</td>
              <td class="num">{{ k === 0 ? L(m.marker_length_yd) : '' }}</td>
            </tr>
          </template>
        </tbody>
      </table>
    </Sideways>
  </section>
</template>

<style scoped>
.sec-gap { margin-top: 16px; }
</style>
