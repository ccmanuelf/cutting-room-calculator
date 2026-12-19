<script setup lang="ts">
import type { ExportKind, Lang } from '@/api'
import { IconDownload } from '@tabler/icons-vue'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { download } from '@/api'
import { units } from '@/lib/units'

// A saved result's exports: the report as PDF and XLSX, the tables as CSV, and the hand-off file for another app.
// They come in the page's language and units; the hand-off file is always English and US units.
const props = defineProps<{ id: number }>()
const { t, locale } = useI18n()
const busy = ref<ExportKind | null>(null)
const kinds: ExportKind[] = ['pdf', 'xlsx', 'csv', 'json']

async function get(kind: ExportKind) {
  busy.value = kind
  try {
    await download(props.id, kind, locale.value as Lang, units.value === 'metric' ? 'metric' : 'us')
  }
  catch {
    toast.error(t('cut.exports.failed'))
  }
  finally {
    busy.value = null
  }
}
</script>

<template>
  <div class="exp" data-testid="exports">
    <span class="lab">{{ t('cut.exports.label') }}</span>
    <button v-for="k in kinds" :key="k" type="button" class="obtn" :disabled="busy !== null" :data-testid="`export-${k}`" @click="get(k)">
      <IconDownload class="ic" aria-hidden="true" />{{ t(`cut.exports.${k}`) }}
    </button>
  </div>
</template>

<style scoped>
.exp { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.lab { font-size: 14px; font-weight: 600; color: var(--muted-foreground); }
</style>
