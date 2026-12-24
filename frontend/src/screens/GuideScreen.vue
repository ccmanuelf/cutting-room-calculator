<script setup lang="ts">
import type { GuideBlock } from '@/guide/parse'
import type { Fill } from '@/screens/PlanScreen.vue'
import { IconPlayerPlay } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import en from '@/guide/en.md?raw'
import es from '@/guide/es.md?raw'
import { exampleOrder, inlineRuns, keepUnits, parseGuide } from '@/guide/parse'
import { DEFAULT_CHOICES } from '@/lib/order'
import { session } from '@/lib/session'

// The User Guide, inside the app: one short section per feature, with the formula and a worked example wherever a
// calculation is involved. Every worked example is a test (backend/tests/test_guide.py, and for the quick answer's
// test_guide_quick.py and e2e simple.spec.ts), so the guide and the code cannot drift. "Try it" opens an example on
// the plan screen. A number and its unit, or the word it counts, are drawn on one line (keepUnits).
const emit = defineEmits<{ try: [Fill] }>()
const { t, tm, locale } = useI18n()
const blocks = computed(() => parseGuide(locale.value === 'es' ? es : en))

function tryIt(block: Extract<GuideBlock, { kind: 'example' }>) {
  const words = tm('cut.field') as Record<string, string>
  const order = exampleOrder(block, Object.fromEntries(Object.keys(words).map(k => [k, t(`cut.field.${k}`)])), t('cut.guideIn.line'), t('cut.guideIn.maxPlies'))
  const ownPlies = order.maxPlies !== null && !!session.value?.configurator
  emit('try', {
    name: t('cut.guideIn.name'),
    lines: order.lines,
    choices: { ...DEFAULT_CHOICES },
    // The example's own maximum plies go on the site's one set of cutting values, for this run only.
    one_run: ownPlies ? { site: { max_plies: order.maxPlies! } } : undefined,
    // The plan screen says so when the person's settings are not the guide's (it never changes them).
    guide: { pliesSkipped: order.maxPlies !== null && !ownPlies },
  })
}
</script>

<template>
  <article class="flex max-w-3xl flex-col gap-3" data-testid="guide">
    <h2 class="text-heading-3">{{ t('guide.title') }}</h2>
    <template v-for="(block, n) in blocks" :key="n">
      <h3 v-if="block.kind === 'heading'" class="mt-2 text-heading-4">{{ block.text }}</h3>
      <p v-else-if="block.kind === 'paragraph'" class="text-body">
        <template v-for="(run, r) in inlineRuns(block.text)" :key="r">
          <b v-if="run.style === 'bold'">{{ run.text }}</b><i v-else-if="run.style === 'italic'">{{ run.text }}</i><template v-else>{{ run.text }}</template>
        </template>
      </p>
      <div v-else-if="block.kind === 'quick'" class="flex flex-col gap-2 rounded-md border border-border bg-card p-3" data-testid="guide-quick">
        <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-body-compact">
          <template v-for="([label, value], i) in block.inputs" :key="`i${i}`">
            <dt class="text-muted-foreground"><template v-for="(piece, k) in keepUnits(label)" :key="k"><span v-if="piece.keep" class="whitespace-nowrap">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></dt>
            <dd class="tabular-nums"><template v-for="(piece, k) in keepUnits(value)" :key="k"><span v-if="piece.keep" class="whitespace-nowrap">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></dd>
          </template>
          <template v-for="([label, value], i) in block.expects" :key="`e${i}`">
            <dt class="font-semibold"><template v-for="(piece, k) in keepUnits(label)" :key="k"><span v-if="piece.keep" class="whitespace-nowrap">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></dt>
            <dd class="font-semibold tabular-nums"><template v-for="(piece, k) in keepUnits(value)" :key="k"><span v-if="piece.keep" class="whitespace-nowrap">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></dd>
          </template>
        </dl>
      </div>
      <div v-else class="flex flex-col gap-2 rounded-md border border-border bg-card p-3" data-testid="guide-example">
        <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-body-compact">
          <template v-for="([label, value], i) in block.inputs" :key="`i${i}`">
            <dt class="text-muted-foreground"><template v-for="(piece, k) in keepUnits(label)" :key="k"><span v-if="piece.keep" class="whitespace-nowrap">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></dt>
            <dd class="tabular-nums"><template v-for="(piece, k) in keepUnits(value)" :key="k"><span v-if="piece.keep" class="whitespace-nowrap">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></dd>
          </template>
          <template v-for="([label, value], i) in block.expects" :key="`e${i}`">
            <dt class="font-semibold"><template v-for="(piece, k) in keepUnits(label)" :key="k"><span v-if="piece.keep" class="whitespace-nowrap">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></dt>
            <dd class="font-semibold tabular-nums"><template v-for="(piece, k) in keepUnits(value)" :key="k"><span v-if="piece.keep" class="whitespace-nowrap">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></dd>
          </template>
        </dl>
        <p v-if="block.inputs.some(([l]) => l === t('cut.guideIn.maxPlies')) && !session?.configurator" class="text-label text-muted-foreground">
          {{ t('cut.guideIn.everyday') }}
        </p>
        <button v-if="session?.can_run" type="button" class="obtn self-start" @click="tryIt(block)">
          <IconPlayerPlay class="ic" aria-hidden="true" />{{ t('cut.guideIn.try') }}
        </button>
      </div>
    </template>
  </article>
</template>
