<script setup lang="ts">
import type { MathStepView } from '@/api'
import { IconMathFunction } from '@tabler/icons-vue'
import { useI18n } from 'vue-i18n'
import FormulaLine from '@/components/calc/FormulaLine.vue'
import MathStep from '@/components/calc/MathStep.vue'

// The math behind every number (rule 16): each formula in plain-word names, then the same formula with this run's
// numbers in it. The backend writes them from the same calculation the answer comes from (mathview.py), and its
// tests check that every one lands on the calculated number.
defineProps<{ steps: MathStepView[], id: string }>()
const { t } = useI18n()
</script>

<template>
  <section :id="id" class="panel sec" aria-labelledby="math-h" style="margin-top:28px" data-testid="math">
    <div class="ph">
      <h3 id="math-h" class="hic"><IconMathFunction class="ic" aria-hidden="true" />{{ t('calc.mathTitle') }}</h3>
      <span class="muted small">{{ t('calc.mathLead') }}</span>
    </div>
    <p class="mread">{{ t('calc.mathRead') }}</p>
    <MathStep v-for="(step, i) in steps" :key="step.key" :index="i + 1" :title="step.title" :result="step.result">
      <FormulaLine v-for="f in step.formulas" :key="f.code" :formula="f" />
    </MathStep>
  </section>
</template>

<style scoped>
/* "See the math" jumps here while the slim answer bar is showing at the top of the window (up to two lines on a
   phone): the heading stops below it, not under it. */
section { scroll-margin-top: 112px; }
</style>
