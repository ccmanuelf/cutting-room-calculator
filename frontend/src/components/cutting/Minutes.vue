<script setup lang="ts">
import type { Result } from '@/api'
import { IconClockHour4 } from '@tabler/icons-vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import FoldButton from '@/components/calc/FoldButton.vue'
import { useFolds } from '@/lib/folds'
import { costParts, number } from '@/lib/format'
import { activities, crewMinutes } from '@/lib/result'
import Sideways from '@/components/shared/Sideways.vue'

// Minutes by activity: a bar chart beside the table. Picking a bar or a row links the two. Printing runs on the
// plotters, its own resource, and is hatched apart from the crew's time. Its heading and the two totals stay in view; the
// chart and the table start folded (lib/folds.ts).
const props = defineProps<{ view: Result }>()
const { t } = useI18n()
const fold = useFolds(() => ['p-min'])
const picked = ref<string | null>(null)
const acts = computed(() => activities(props.view))
const max = computed(() => Math.max(1, ...acts.value.map(a => a.minutes)))
const cost = computed(() => (props.view.shows_cost && props.view.output.cost ? props.view.output.cost.labor_by_activity : null))
const pick = (key: string) => (picked.value = picked.value === key ? null : key)
</script>

<template>
  <section id="p-min" class="panel sec" :class="{ folded: !fold['p-min'] }" aria-labelledby="min-h" style="margin-top:28px" data-testid="minutes">
    <div class="ph">
      <h3 id="min-h" class="hic"><IconClockHour4 class="ic" aria-hidden="true" />{{ t('cut.minutes.title') }}</h3>
      <span class="muted small">{{ t('cut.minutes.sum', { crew: number(crewMinutes(view), 2), plotter: number(view.output.minutes.printing, 1) }) }}</span>
      <FoldButton v-model:open="fold['p-min']" controls="p-min-body" :name="t('cut.minutes.title')" />
    </div>
    <div v-show="fold['p-min']" id="p-min-body" class="mins">
      <div>
        <div class="chart" role="list">
          <button
            v-for="a in acts"
            :key="a.key"
            type="button"
            role="listitem"
            class="crow"
            :class="{ plot: a.resource === 'plotter', sel: picked === a.key }"
            :aria-pressed="picked === a.key"
            @click="pick(a.key)"
          >
            <span class="cn">{{ t(`cut.act.${a.key}`) }}</span>
            <span><span class="cb" :style="{ transform: `scaleX(${(a.minutes / max).toFixed(4)})` }" /></span>
            <span class="cv num">{{ number(a.minutes, 1) }}</span>
          </button>
        </div>
        <div class="chart-cap">
          <span><span class="kbox" />{{ t('cut.minutes.crewKey') }}</span>
          <span><span class="kbox p" />{{ t('cut.minutes.plotterKey') }}</span>
          <span>{{ t('cut.minutes.pickHint') }}</span>
        </div>
      </div>
      <Sideways>
        <table class="mtab">
          <thead>
            <tr><th>{{ t('cut.minutes.activity') }}</th><th>{{ t('cut.minutes.resource') }}</th><th>{{ t('cut.minutes.minutes') }}</th><th v-if="cost">{{ t('cut.minutes.cost') }}</th></tr>
          </thead>
          <tbody>
            <tr v-for="a in acts" :key="a.key" :class="{ sel: picked === a.key }" @click="pick(a.key)">
              <td class="full"><b>{{ t(`cut.act.${a.key}`) }}</b><span class="how">{{ t(`cut.how.${a.key}`) }}</span></td>
              <td class="res">{{ t(`cut.minutes.${a.resource}`) }}</td>
              <td class="num r">{{ number(a.minutes, 2) }}</td>
              <td v-if="cost" class="num r">{{ a.resource === 'plotter' ? t('cut.minutes.inPaper') : `$${number(cost[a.key] ?? 0, 2)}` }}</td>
            </tr>
          </tbody>
          <tfoot>
            <!-- The labor total reads the cost line's labor (costParts), so the page shows one labor figure; the
                 activity rows above are each rounded alone and can miss it by a hundredth (docs/SETTLED.md 49). -->
            <tr><td>{{ t('cut.minutes.crewTotal') }}</td><td /><td class="num r">{{ number(crewMinutes(view), 2) }}</td><td v-if="cost" class="num r">${{ number(costParts(view.output.cost)[0], 2) }}</td></tr>
          </tfoot>
        </table>
      </Sideways>
    </div>
  </section>
</template>
