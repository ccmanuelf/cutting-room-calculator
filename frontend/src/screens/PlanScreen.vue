<script setup lang="ts">
import type { Profile, Result, RunChoices, SettingsView } from '@/api'
import type { EditLine, Fill } from '@/lib/lines'
import { PlusIcon, Trash2Icon } from '@lucide/vue'
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import Field from '@/components/shared/Field.vue'
import { api } from '@/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { blankLine, DEFAULT_CHOICES, fromSaved, parseNumber, toSend } from '@/lib/lines'
import { session } from '@/lib/session'
import { fromShown, shownUnit, toShown, units } from '@/lib/units'
import ResultView from '@/screens/ResultView.vue'

const props = defineProps<{ fill: Fill | null }>()
const emit = defineEmits<{ filled: [] }>()

const { t } = useI18n()
const profiles = ref<Profile[]>([])
const profileId = ref<number | null>(null)
const settings = ref<SettingsView | null>(null)
const name = ref('')
const lines = ref<EditLine[]>([])
const choices = ref<RunChoices>({ ...DEFAULT_CHOICES })
const oneRunSite = ref<Record<string, number | null>>({})
// One-run fabric changes come only from a guide example; the line under the run choices shows them.
const oneRunFabrics = ref<Record<string, Record<string, number | null>>>({})
const result = ref<Result | null>(null)
const error = ref('')
const busy = ref(false)

const configurator = computed(() => !!session.value?.configurator)
const canRun = computed(() => !!session.value?.can_run)
const fabricNames = computed(() => settings.value?.fabric_types.map(f => f.name) ?? [])
const fabricChangesText = computed(() => Object.entries(oneRunFabrics.value)
  .flatMap(([fabric, changes]) => Object.entries(changes).map(([key, value]) => `${fabric}: ${key} ${value}`)).join(', '))
const siteSettings = computed(() => Object.entries(settings.value?.settings ?? {}))

async function loadSettings() {
  settings.value = profileId.value ? await api.settings(profileId.value) : null
  oneRunSite.value = {}
}

function applyInputs(inputs: Partial<Fill>) {
  oneRunFabrics.value = inputs.one_run?.fabric_types ?? {}
  if (inputs.profile_id && profiles.value.some(p => p.id === inputs.profile_id))
    profileId.value = inputs.profile_id
  name.value = inputs.name ?? ''
  lines.value = (inputs.lines ?? []).map(fromSaved)
  choices.value = { ...DEFAULT_CHOICES, ...(inputs.choices ?? {}) }
  if (!lines.value.length)
    lines.value = [blankLine(fabricNames.value[0])]
}

onMounted(async () => {
  profiles.value = await api.profiles()
  profileId.value = profiles.value[0]?.id ?? null
  await loadSettings()
  if (props.fill) {
    applyInputs(props.fill)
    emit('filled')
  }
  else {
    applyInputs(await api.lastInputs())
  }
})

watch(profileId, loadSettings)
watch(() => props.fill, (inputs) => {
  if (inputs) {
    applyInputs(inputs)
    emit('filled')
  }
})

// Lengths are kept in yards and inches; these show and take them in the chosen system.
function shown(value: number | null, stored: string) {
  const v = toShown(value, stored, units.value)
  return v === null ? '' : Number(v.toFixed(6))
}
function take(line: EditLine, field: 'marker_length_yd' | 'yd_per_piece' | 'perimeter_in', stored: string, text: string | number) {
  line[field] = fromShown(parseNumber(text), stored, units.value)
}
function takeWhole(line: EditLine, field: 'quantity' | 'pieces_per_marker' | 'panels' | 'drill_holes' | 'overproduction_pct', text: string | number) {
  line[field] = parseNumber(text)
}

function addLine() {
  lines.value.push(blankLine(fabricNames.value[0]))
}
function removeLine(key: number) {
  lines.value = lines.value.filter(line => line.key !== key)
}

async function run() {
  if (!profileId.value)
    return
  error.value = ''
  busy.value = true
  try {
    const site = Object.fromEntries(Object.entries(oneRunSite.value).filter(([key, value]) =>
      value !== settings.value?.settings[key]?.value))
    result.value = await api.run({
      profile_id: profileId.value,
      name: name.value,
      lines: toSend(lines.value, configurator.value),
      choices: choices.value,
      ...(configurator.value && (Object.keys(site).length || Object.keys(oneRunFabrics.value).length)
        ? { one_run: { site, fabric_types: oneRunFabrics.value } }
        : {}),
    })
    toast.success(t('plan.saved', { id: result.value.id }))
  }
  catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  }
  finally {
    busy.value = false
  }
}

const selectClass = 'h-8 rounded-md border border-input bg-card px-2 text-body'
</script>

<template>
  <div class="flex flex-col gap-4">
    <Card>
      <CardContent class="flex flex-col gap-4">
        <p v-if="!canRun" class="text-body text-muted-foreground" data-testid="reader-note">
          {{ t('plan.readerNote') }}
        </p>
        <div class="flex flex-wrap gap-4">
          <Field v-slot="{ id }" :label="t('plan.profile')">
            <select :id="id" v-model="profileId" :class="selectClass">
              <option v-for="p in profiles" :key="p.id" :value="p.id">
                {{ p.name }}
              </option>
            </select>
          </Field>
          <Field v-slot="{ id }" :label="t('plan.orderName')" class="min-w-64">
            <Input :id="id" v-model="name" :placeholder="t('plan.orderNameHint')" />
          </Field>
        </div>

        <!-- relative: the hidden column label is positioned, and without it escapes the scroll box and widens the page. -->
        <div class="relative overflow-x-auto">
          <table class="w-full border-collapse text-body" data-testid="order-lines">
            <caption class="pb-2 text-left text-heading-compact">
              {{ t('plan.lines') }}
            </caption>
            <thead>
              <tr class="text-left text-muted-foreground">
                <th class="p-1">
                  {{ t('line.item') }}
                </th>
                <th class="p-1">
                  {{ t('line.size') }}
                </th>
                <th class="p-1">
                  {{ t('line.color') }}
                </th>
                <th class="p-1">
                  {{ t('line.fabricType') }}
                </th>
                <th class="p-1">
                  {{ t('line.quantity') }}
                </th>
                <th class="p-1">
                  {{ t('line.piecesPerMarker') }}
                </th>
                <th class="p-1">
                  {{ t('line.markerLength', { unit: shownUnit('yd') }) }}
                </th>
                <th class="p-1">
                  {{ t('line.perPiece', { unit: shownUnit('yd') }) }}
                </th>
                <th class="p-1">
                  {{ t('line.perimeter', { unit: shownUnit('in') }) }}
                </th>
                <th class="p-1">
                  {{ t('line.panels') }}
                </th>
                <th class="p-1">
                  {{ t('line.drillHoles') }}
                </th>
                <th class="p-1">
                  {{ t('line.newMarker') }}
                </th>
                <th class="p-1">
                  {{ t('line.allowGrouping') }}
                </th>
                <th v-if="configurator" class="p-1">
                  {{ t('line.overproduction') }}
                </th>
                <th class="p-1">
                  <span class="sr-only">{{ t('plan.removeLine') }}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(line, index) in lines" :key="line.key">
                <td class="p-1">
                  <Input v-model="line.item" :aria-label="t('line.rowField', { row: index + 1, field: t('line.item') })" class="min-w-28" />
                </td>
                <td class="p-1">
                  <Input v-model="line.size" :aria-label="t('line.rowField', { row: index + 1, field: t('line.size') })" class="w-16" />
                </td>
                <td class="p-1">
                  <Input v-model="line.color" :aria-label="t('line.rowField', { row: index + 1, field: t('line.color') })" class="min-w-20" />
                </td>
                <td class="p-1">
                  <select v-model="line.fabric_type" :class="selectClass" :aria-label="t('line.rowField', { row: index + 1, field: t('line.fabricType') })">
                    <option v-for="f in fabricNames" :key="f" :value="f">
                      {{ f }}
                    </option>
                  </select>
                </td>
                <td class="p-1">
                  <Input :model-value="line.quantity ?? ''" inputmode="numeric" class="w-20" :aria-label="t('line.rowField', { row: index + 1, field: t('line.quantity') })" @update:model-value="v => takeWhole(line, 'quantity', v)" />
                </td>
                <td class="p-1">
                  <Input :model-value="line.pieces_per_marker ?? ''" inputmode="numeric" class="w-16" :aria-label="t('line.rowField', { row: index + 1, field: t('line.piecesPerMarker') })" @update:model-value="v => takeWhole(line, 'pieces_per_marker', v)" />
                </td>
                <td class="p-1">
                  <Input :model-value="shown(line.marker_length_yd, 'yd')" inputmode="decimal" class="w-20" :aria-label="t('line.rowField', { row: index + 1, field: t('line.markerLength', { unit: shownUnit('yd') }) })" @update:model-value="v => take(line, 'marker_length_yd', 'yd', v)" />
                </td>
                <td class="p-1">
                  <Input :model-value="shown(line.yd_per_piece, 'yd')" inputmode="decimal" class="w-20" :aria-label="t('line.rowField', { row: index + 1, field: t('line.perPiece', { unit: shownUnit('yd') }) })" @update:model-value="v => take(line, 'yd_per_piece', 'yd', v)" />
                </td>
                <td class="p-1">
                  <Input :model-value="shown(line.perimeter_in, 'in')" inputmode="decimal" class="w-20" :aria-label="t('line.rowField', { row: index + 1, field: t('line.perimeter', { unit: shownUnit('in') }) })" @update:model-value="v => take(line, 'perimeter_in', 'in', v)" />
                </td>
                <td class="p-1">
                  <Input :model-value="line.panels ?? ''" inputmode="numeric" class="w-14" :aria-label="t('line.rowField', { row: index + 1, field: t('line.panels') })" @update:model-value="v => takeWhole(line, 'panels', v)" />
                </td>
                <td class="p-1">
                  <Input :model-value="line.drill_holes ?? ''" inputmode="numeric" class="w-14" :aria-label="t('line.rowField', { row: index + 1, field: t('line.drillHoles') })" @update:model-value="v => takeWhole(line, 'drill_holes', v)" />
                </td>
                <td class="p-1 text-center">
                  <input v-model="line.new_marker" type="checkbox" class="size-4" :aria-label="t('line.rowField', { row: index + 1, field: t('line.newMarker') })">
                </td>
                <td class="p-1 text-center">
                  <input v-model="line.allow_grouping" type="checkbox" class="size-4" :aria-label="t('line.rowField', { row: index + 1, field: t('line.allowGrouping') })">
                </td>
                <td v-if="configurator" class="p-1">
                  <Input :model-value="line.overproduction_pct ?? ''" inputmode="decimal" class="w-16" :placeholder="t('line.fromFabric')" :aria-label="t('line.rowField', { row: index + 1, field: t('line.overproduction') })" @update:model-value="v => takeWhole(line, 'overproduction_pct', v)" />
                </td>
                <td class="p-1">
                  <Button variant="ghost" size="icon-sm" :aria-label="t('plan.removeRow', { row: index + 1 })" :disabled="lines.length === 1" @click="removeLine(line.key)">
                    <Trash2Icon />
                  </Button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="text-body text-muted-foreground">
          {{ t('plan.modesHint') }}
        </p>
        <div>
          <Button @click="addLine">
            <PlusIcon /> {{ t('plan.addLine') }}
          </Button>
        </div>

        <fieldset class="flex min-w-0 flex-wrap items-end gap-4">
          <legend class="pb-2 text-heading-compact">
            {{ t('plan.choices') }}
          </legend>
          <label class="flex items-center gap-2 text-body">
            <input v-model="choices.overproduction_allowed" type="checkbox" class="size-4">
            {{ t('choice.overproductionAllowed') }}
          </label>
          <Field v-slot="{ id }" :label="t('choice.ticketing')">
            <select :id="id" v-model="choices.ticketing" :class="selectClass">
              <option value="stack">
                {{ t('choice.perStack') }}
              </option>
              <option value="piece">
                {{ t('choice.perPiece') }}
              </option>
            </select>
          </Field>
          <Field v-slot="{ id }" :label="t('choice.optimize')">
            <select :id="id" v-model="choices.optimize" :class="selectClass">
              <option value="fewest_spreads">
                {{ t('choice.fewestSpreads') }}
              </option>
              <option value="shortest_lay">
                {{ t('choice.shortestLay') }}
              </option>
            </select>
            <p class="text-body text-muted-foreground" data-testid="optimize-help">
              {{ t(choices.optimize === 'shortest_lay' ? 'choice.shortestLayHelp' : 'choice.fewestSpreadsHelp') }}
            </p>
          </Field>
          <Field v-slot="{ id }" :label="t('choice.horizon')">
            <Input :id="id" :model-value="choices.horizon_days" inputmode="numeric" class="w-20" @update:model-value="v => choices.horizon_days = parseNumber(v) ?? 1" />
          </Field>
        </fieldset>

        <p v-if="Object.keys(oneRunFabrics).length" class="flex items-center gap-2 text-body" data-testid="one-run-fabrics">
          <span v-if="configurator">{{ t('plan.oneRunFabrics', { changes: fabricChangesText }) }}</span>
          <span v-else>{{ t('plan.oneRunFabricsNeedsConfigurator', { changes: fabricChangesText }) }}</span>
          <Button variant="ghost" size="sm" @click="oneRunFabrics = {}">
            {{ t('plan.clear') }}
          </Button>
        </p>
        <details v-if="configurator" data-testid="one-run">
          <summary class="cursor-pointer text-heading-compact">
            {{ t('plan.oneRun') }}
          </summary>
          <p class="py-2 text-body text-muted-foreground">
            {{ t('plan.oneRunHint') }}
          </p>
          <div class="grid grid-cols-2 gap-3 md:grid-cols-4">
            <Field v-for="[key, entry] in siteSettings" :key="key" v-slot="{ id }" :label="`${entry.label} (${shownUnit(entry.unit)})`">
              <Input
                :id="id"
                :model-value="shown(key in oneRunSite ? oneRunSite[key] ?? null : entry.value, entry.unit)"
                inputmode="decimal"
                :placeholder="t('settings.notSet')"
                @update:model-value="v => oneRunSite[key] = fromShown(parseNumber(v), entry.unit, units)"
              />
            </Field>
          </div>
        </details>

        <p v-if="error" role="alert" class="text-body text-destructive" data-testid="run-error">
          {{ error }}
        </p>
        <div>
          <Button v-if="canRun" variant="primary" :disabled="busy || !profileId" @click="run">
            {{ t('plan.run') }}
          </Button>
        </div>
      </CardContent>
    </Card>
    <ResultView v-if="result" :result="result" />
  </div>
</template>
