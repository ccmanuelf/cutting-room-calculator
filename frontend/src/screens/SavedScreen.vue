<script setup lang="ts">
import type { ColDef } from 'ag-grid-community'
import type { Result, SavedRow } from '@/api'
import type { Fill } from '@/screens/PlanScreen.vue'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import DataGrid from '@/components/shared/DataGrid.vue'
import { api } from '@/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { savedByName, when } from '@/lib/format'
import { session } from '@/lib/session'
import ResultView from '@/screens/ResultView.vue'

const emit = defineEmits<{ rerun: [inputs: Fill] }>()
const { t } = useI18n()
const rows = ref<SavedRow[]>([])
const selected = ref<number | null>(null)
const result = ref<Result | null>(null)

onMounted(async () => {
  rows.value = await api.runs()
})

const shownRows = computed(() => rows.value.map(r => ({ ...r, created_by: savedByName(r.created_by), saved: when(r.created_at) })))
const columns = computed<ColDef[]>(() => [
  { field: 'id', headerName: t('saved.number') },
  { field: 'name', headerName: t('saved.name') },
  { field: 'profile', headerName: t('cut.order.profile') },
  { field: 'quantity', headerName: t('result.ordered') },
  { field: 'pieces_cut', headerName: t('result.cut') },
  { field: 'created_by', headerName: t('saved.by') },
  { field: 'saved', headerName: t('saved.when') },
])

function pick(id: string | number | null) {
  selected.value = id === null ? null : Number(id)
  result.value = null
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <Card>
      <CardContent class="flex flex-col gap-2">
        <p class="text-body text-muted-foreground">
          {{ t('saved.hint') }}
        </p>
        <DataGrid :rows="shownRows" :columns="columns" :selected-id="selected" @select="pick" />
      </CardContent>
    </Card>
    <template v-if="selected !== null">
      <div v-if="session?.can_run && result">
        <!-- Run again brings back the one-run changes too (the Dec 17 review found they were dropped). -->
        <Button data-testid="rerun" @click="emit('rerun', { ...result.inputs, profile_id: result.inputs.profile_id })">
          {{ t('saved.rerun') }}
        </Button>
      </div>
      <!-- Keyed by the result, so each saved result opens with its detail folded. -->
      <ResultView :key="selected" :id="selected" @loaded="r => result = r" />
    </template>
  </div>
</template>
