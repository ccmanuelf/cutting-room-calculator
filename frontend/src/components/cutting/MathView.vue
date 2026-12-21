<script setup lang="ts">
import type { MathStepView } from '@/api'
import { IconMathFunction } from '@tabler/icons-vue'
import { useI18n } from 'vue-i18n'
import FoldButton from '@/components/calc/FoldButton.vue'
import FormulaLine from '@/components/calc/FormulaLine.vue'
import MathStep from '@/components/calc/MathStep.vue'
import { useFolds } from '@/lib/folds'

// The math behind every number (rule 16): each formula in plain-word names, then the same formula with this run's
// numbers in it. The backend writes them from the same calculation the answer comes from (mathview.py), and its
// tests check that every one lands on the calculated number. It starts folded under the answer; See the math and the
// flow's link open it (lib/folds.ts).
const props = defineProps<{ steps: MathStepView[], id: string }>()
const { t } = useI18n()
const fold = useFolds(() => [props.id])
</script>

<template>
  <section :id="id" class="panel sec" :class="{ folded: !fold[id] }" aria-labelledby="math-h" style="margin-top:28px" data-testid="math">
    <div class="ph">
      <h3 id="math-h" class="hic"><IconMathFunction class="ic" aria-hidden="true" />{{ t('calc.mathTitle') }}</h3>
      <span class="muted small">{{ t('calc.mathLead') }}</span>
      <FoldButton v-model:open="fold[id]" :controls="`${id}-body`" :show="t('calc.fold.showMath')" :hide="t('calc.fold.hideMath')" />
    </div>
    <div v-show="fold[id]" :id="`${id}-body`" data-testid="math-body">
      <p class="mread">{{ t('calc.mathRead') }}</p>
      <MathStep v-for="(step, i) in steps" :key="step.key" :index="i + 1" :title="step.title" :result="step.result">
        <FormulaLine v-for="f in step.formulas" :key="f.code" :formula="f" />
      </MathStep>
    </div>
  </section>
</template>

<style scoped>
/* "See the math" jumps here while the slim answer bar is showing at the top of the window (up to two lines on a
   phone): the heading stops below it, not under it. */
section { scroll-margin-top: 112px; }
</style>
