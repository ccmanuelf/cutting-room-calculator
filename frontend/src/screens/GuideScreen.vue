<script setup lang="ts">
import type { Fill } from '@/lib/lines'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import examples from '@/guide/examples.json'
import { withUnit } from '@/lib/format'
import { session } from '@/lib/session'

const emit = defineEmits<{ try: [inputs: Fill] }>()
const { t } = useI18n()

const worked = examples.worked
const estimate = examples.estimate

function tryIt(example: { inputs: unknown, one_run?: unknown }) {
  emit('try', { ...(example.inputs as Fill), one_run: example.one_run as Fill['one_run'] })
}
</script>

<template>
  <div class="flex max-w-3xl flex-col gap-4 text-body">
    <Card>
      <CardHeader>
        <CardTitle>{{ t('guide.whatTitle') }}</CardTitle>
      </CardHeader>
      <CardContent class="flex flex-col gap-2">
        <p>{{ t('guide.what') }}</p>
        <p>{{ t('guide.modes') }}</p>
        <p>{{ t('guide.settings') }}</p>
        <p>{{ t('guide.roles') }}</p>
        <p>{{ t('guide.exports') }}</p>
      </CardContent>
    </Card>

    <Card data-testid="guide-calc">
      <CardHeader>
        <CardTitle>{{ t('guide.calcTitle') }}</CardTitle>
      </CardHeader>
      <CardContent class="flex flex-col gap-2">
        <p>{{ t('guide.calcLayplan') }}</p>
        <p>{{ t('guide.calcFabric') }}</p>
        <p>{{ t('guide.calcMinutes') }}</p>
        <p>{{ t('guide.calcDays') }}</p>
        <p>{{ t('guide.calcCapacity') }}</p>
        <p v-if="session?.configurator">
          {{ t('guide.calcCost') }}
        </p>
      </CardContent>
    </Card>

    <Card data-testid="guide-worked">
      <CardHeader>
        <CardTitle>{{ t('guide.workedTitle') }}</CardTitle>
      </CardHeader>
      <CardContent class="flex flex-col gap-2">
        <p>{{ t('guide.worked') }}</p>
        <ul class="list-disc pl-5">
          <li>{{ t('guide.expect.spreads', { spreads: worked.expect.spreads, plies: worked.expect.plies }) }}</li>
          <li>{{ t('guide.expect.fabric', { fabric: withUnit(worked.expect.fabric_yd, 'yd'), rolls: worked.expect.rolls }) }}</li>
          <li>{{ t('guide.expect.crew', { minutes: withUnit(worked.expect.crew_min, 'min'), days: withUnit(worked.expect.days, 'days') }) }}</li>
          <li>{{ t('guide.expect.capacity', { pieces: withUnit(worked.expect.pieces_per_week, 'pieces/week'), plies: withUnit(worked.expect.plies_per_week, 'plies/week') }) }}</li>
          <li v-if="session?.configurator">
            {{ t('guide.expect.cost', { total: withUnit(worked.expect.total_cost, '$'), perPiece: withUnit(worked.expect.cost_per_piece, '$/piece') }) }}
          </li>
        </ul>
        <p class="text-muted-foreground">
          {{ session?.configurator ? t('guide.workedPlies') : t('guide.workedPliesEveryday') }}
        </p>
        <div>
          <Button @click="tryIt(worked)">
            {{ t('guide.tryIt') }}
          </Button>
        </div>
      </CardContent>
    </Card>

    <Card data-testid="guide-estimate">
      <CardHeader>
        <CardTitle>{{ t('guide.estimateTitle') }}</CardTitle>
      </CardHeader>
      <CardContent class="flex flex-col gap-2">
        <p>{{ t('guide.estimate') }}</p>
        <p>{{ t('guide.expect.estimate', { spreads: estimate.expect.spreads, plies: estimate.expect.plies, perPly: estimate.expect.pieces_per_ply, pieces: estimate.expect.pieces_cut }) }}</p>
        <div>
          <Button @click="tryIt(estimate)">
            {{ t('guide.tryIt') }}
          </Button>
        </div>
      </CardContent>
    </Card>

    <Card>
      <CardHeader>
        <CardTitle>{{ t('guide.limitsTitle') }}</CardTitle>
      </CardHeader>
      <CardContent class="flex flex-col gap-2">
        <p>{{ t('guide.limits') }}</p>
        <p>{{ t('guide.handoff') }}</p>
      </CardContent>
    </Card>
  </div>
</template>
