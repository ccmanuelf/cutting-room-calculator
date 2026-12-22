<script setup lang="ts">
import type { Result } from '@/api'
import { IconRulerMeasure } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { number } from '@/lib/format'
import { shownUnit, toShown, units } from '@/lib/units'
import Sideways from '@/components/shared/Sideways.vue'

// The fabric to issue, the second thing a cutting room plans after whether the order fits the shift (the owner,
// Dec 22): each fabric and color group's yards and rolls, as the backend's bill of materials gives them.
interface Group { group: string, fabric_yd: number, rolls: number, roll_length_yd: number }
const props = defineProps<{ view: Result }>()
const { t } = useI18n()
const bom = computed(() => props.view.output.bom as unknown as { fabric_yd: number, rolls: number, groups: Group[] })
const lu = computed(() => shownUnit('yd', units.value))
const L = (yd: number, places: number) => number(toShown(yd, 'yd', units.value) as number, places)
</script>

<template>
  <section id="p-fabric" class="panel" aria-labelledby="fab-h" data-testid="fabric">
    <div class="ph">
      <h3 id="fab-h" class="hic"><IconRulerMeasure class="ic" aria-hidden="true" />{{ t('cut.fabric.title') }}</h3>
      <span class="muted small">{{ t('cut.fabric.q') }}</span>
    </div>
    <Sideways>
      <table class="sprs">
        <thead>
          <tr>
            <th>{{ t('cut.fabric.group') }}</th><th>{{ t('cut.fabric.yd', { u: lu }) }}</th>
            <th>{{ t('cut.fabric.rolls') }}</th><th>{{ t('cut.fabric.roll', { u: lu }) }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="g in bom.groups" :key="g.group" :data-testid="`fabric-${g.group}`">
            <td>{{ g.group }}</td>
            <td class="num">{{ L(g.fabric_yd, 1) }}</td>
            <td class="num">{{ number(g.rolls, 0) }}</td>
            <td class="num">{{ L(g.roll_length_yd, 0) }}</td>
          </tr>
          <tr v-if="bom.groups.length > 1" class="total">
            <td>{{ t('cut.fabric.total') }}</td>
            <td class="num">{{ L(bom.fabric_yd, 1) }}</td>
            <td class="num">{{ number(bom.rolls, 0) }}</td>
            <td />
          </tr>
        </tbody>
      </table>
    </Sideways>
  </section>
</template>

<style scoped>
.total td { font-weight: 700; }
</style>
