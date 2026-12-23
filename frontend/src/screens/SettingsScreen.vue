<script setup lang="ts">
import type { FabricType, Profile, SettingEntry, SettingsView, Version } from '@/api'
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import Field from '@/components/shared/Field.vue'
import { api } from '@/api'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { exactNumber, savedBy, when } from '@/lib/format'
import { shippedName } from '@/lib/names'
import { parseNumber } from '@/lib/order'
import { fabricLabel, siteLabel, siteNote, unitWord } from '@/lib/settingWords'
import { fromShown, shownUnit, toShown, units } from '@/lib/units'
import Sideways from '@/components/shared/Sideways.vue'

const { t, locale } = useI18n()
const profiles = ref<Profile[]>([])
const profileId = ref<number | null>(null)
const view = ref<SettingsView | null>(null)
const versions = ref<Version[]>([])
const site = ref<Record<string, number | null>>({})
const fabrics = ref<Record<string, Record<string, number | boolean | null>>>({})
const removed = ref<string[]>([])
const newFabric = ref('')
const added = ref<string[]>([])
const newProfile = ref('')
const error = ref('')

const editable = computed(() => !!view.value?.editable)
// Save works while something is changed; once saved it reads "Saved" until the next change, so a second press cannot
// make a second, identical version.
const changed = computed(() => Object.keys(site.value).length > 0 || added.value.length > 0 || removed.value.length > 0
  || Object.values(fabrics.value).some(f => Object.keys(f).length > 0))
const saving = ref(false)
const justSaved = ref(false)
watch([site, fabrics, added, removed], () => {
  if (changed.value)
    justSaved.value = false
}, { deep: true })

async function load() {
  error.value = ''
  site.value = {}
  fabrics.value = {}
  removed.value = []
  added.value = []
  if (!profileId.value)
    return
  view.value = await api.settings(profileId.value)
  versions.value = await api.versions(profileId.value)
}

onMounted(async () => {
  profiles.value = await api.profiles()
  profileId.value = profiles.value[0]?.id ?? null
})
watch(profileId, load)
// A version's note is written by the backend in the page's language, so it is read again when the language changes.
watch(locale, async () => {
  if (profileId.value)
    versions.value = await api.versions(profileId.value)
})

function groups(entries: Record<string, SettingEntry>) {
  const out: Record<string, [string, SettingEntry][]> = {}
  for (const [key, entry] of Object.entries(entries))
    (out[entry.group ?? 'other'] ??= []).push([key, entry])
  return out
}

function fabricEntries(fabric: FabricType): [string, SettingEntry][] {
  return Object.entries(fabric).filter(([key]) => key !== 'name') as [string, SettingEntry][]
}

function shown(value: number | boolean | null | undefined, unit: string) {
  if (typeof value === 'boolean')
    return ''
  const v = toShown(value ?? null, unit, units.value)
  return v === null ? '' : Number(v.toFixed(6))
}

// Read-only values are shown exact, as the calculation uses them (the Dec 17 review found 0.3627 shown as 0.36).
function readOnly(entry: SettingEntry) {
  if (entry.kind === 'bool')
    return entry.value ? t('settings.on') : t('settings.off')
  if (entry.value === null || entry.value === undefined)
    return t('settings.notSet')
  return exactNumber(Number(toShown(Number(entry.value), entry.unit, units.value)), entry.unit)
}

function sourceLabel(source: string) {
  return t(`source.${source}`, source)
}

async function save() {
  if (!profileId.value || !changed.value || saving.value)
    return
  saving.value = true
  error.value = ''
  const body: Record<string, unknown> = {}
  if (Object.keys(site.value).length)
    body.settings = site.value
  const fabricChanges = Object.fromEntries(Object.entries(fabrics.value).filter(([name]) => !added.value.includes(name)))
  if (Object.keys(fabricChanges).length)
    body.fabric_types = fabricChanges
  if (added.value.length)
    body.add_fabric_types = added.value.map(name => ({ name, ...(fabrics.value[name] ?? {}) }))
  if (removed.value.length)
    body.remove_fabric_types = removed.value
  try {
    const saved = await api.saveSettings(profileId.value, body)
    toast.success(t('settings.saved', { version: saved.version }))
    await load()
    justSaved.value = true
  }
  catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  }
  finally {
    saving.value = false
  }
}

function addFabric() {
  const name = newFabric.value.trim()
  if (!name)
    return
  added.value.push(name)
  fabrics.value[name] = {}
  newFabric.value = ''
}

async function addProfile() {
  if (!profileId.value || !newProfile.value.trim())
    return
  try {
    const row = await api.addProfile(newProfile.value.trim(), profileId.value)
    profiles.value = await api.profiles()
    profileId.value = row.id
    newProfile.value = ''
    toast.success(t('settings.profileAdded', { name: row.name }))
  }
  catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  }
}

const selectClass = 'h-8 rounded-md border border-input bg-card px-2 text-body'
</script>

<template>
  <div class="flex flex-col gap-4">
    <Card>
      <CardContent class="flex flex-wrap items-end gap-4">
        <Field v-slot="{ id }" :label="t('plan.profile')">
          <select :id="id" v-model="profileId" :class="selectClass">
            <option v-for="p in profiles" :key="p.id" :value="p.id">
              {{ shippedName(p.name, profiles.map(q => q.name)) }}
            </option>
          </select>
        </Field>
        <p v-if="view" class="text-body text-muted-foreground" data-testid="settings-version">
          {{ t('settings.version', { version: view.version, by: savedBy(view.created_by), at: when(view.created_at) }) }}
        </p>
        <p v-if="view && !editable" class="text-body text-muted-foreground" data-testid="read-only">
          {{ t('settings.readOnly') }}
        </p>
      </CardContent>
    </Card>

    <template v-if="view">
      <Card v-for="(rows, group) in groups(view.settings)" :key="group">
        <CardHeader>
          <CardTitle>{{ t(`settings.groups.${group}`, String(group)) }}</CardTitle>
        </CardHeader>
        <CardContent>
          <Sideways>
            <table class="w-full text-body">
              <tbody>
                <tr v-for="[key, entry] in rows" :key="key" class="border-b border-border align-top">
                  <th scope="row" class="py-2 pr-4 text-left font-normal">
                    <div>{{ siteLabel(String(key), entry) }}</div>
                    <div v-if="entry.note" class="text-muted-foreground">
                      {{ siteNote(String(key), entry) }}
                    </div>
                  </th>
                  <td class="w-28 py-2 sm:w-48">
                    <Input
                      v-if="editable"
                      :model-value="shown(key in site ? site[key] : entry.value, entry.unit)"
                      inputmode="decimal"
                      :placeholder="t('settings.notSet')"
                      :aria-label="siteLabel(String(key), entry)"
                      @update:model-value="v => site[key] = fromShown(parseNumber(v), entry.unit, units)"
                    />
                    <span v-else class="tabular-nums">{{ readOnly(entry) }}</span>
                  </td>
                  <td class="py-2 pl-2 text-muted-foreground">
                    {{ unitWord(shownUnit(entry.unit)) }}
                  </td>
                  <td class="py-2 pl-2">
                    <div class="flex flex-wrap gap-1">
                      <Badge variant="outline">
                        {{ sourceLabel(entry.source) }}
                      </Badge>
                      <Badge v-if="entry.estimate" variant="outline">
                        {{ t('settings.estimate') }}
                      </Badge>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </Sideways>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>{{ t('settings.fabricTypes') }}</CardTitle>
        </CardHeader>
        <CardContent class="flex flex-col gap-4">
          <section v-for="fabric in view.fabric_types" :key="fabric.name" :data-testid="`fabric-${fabric.name}`">
            <div class="flex items-center gap-2 pb-2">
              <h3 class="text-heading-compact" :class="{ 'line-through': removed.includes(fabric.name) }">
                {{ shippedName(fabric.name, view.fabric_types.map(f => f.name)) }}
              </h3>
              <Button v-if="editable && !removed.includes(fabric.name)" variant="ghost" size="sm" @click="removed.push(fabric.name)">
                {{ t('settings.removeFabric') }}
              </Button>
            </div>
            <div class="grid grid-cols-2 gap-3 md:grid-cols-4">
              <Field v-for="[key, entry] in fabricEntries(fabric)" :key="key" v-slot="{ id }" :label="`${fabricLabel(key, entry)} (${unitWord(shownUnit(entry.unit))})`">
                <label v-if="editable && entry.kind === 'bool'" class="flex min-h-11 items-center gap-2 text-body">
                  <input
                    :id="id"
                    type="checkbox"
                    class="size-5"
                    :checked="Boolean(fabrics[fabric.name]?.[key] !== undefined ? fabrics[fabric.name][key] : entry.value)"
                    @change="(fabrics[fabric.name] ??= {})[key] = ($event.target as HTMLInputElement).checked"
                  >
                  {{ t('settings.on') }}
                </label>
                <Input
                  v-else-if="editable"
                  :id="id"
                  :model-value="shown(fabrics[fabric.name]?.[key] !== undefined ? fabrics[fabric.name][key] as number | null : entry.value as number | null, entry.unit)"
                  inputmode="decimal"
                  :placeholder="t('settings.notSet')"
                  @update:model-value="v => (fabrics[fabric.name] ??= {})[key] = fromShown(parseNumber(v), entry.unit, units)"
                />
                <span v-else :id="id" class="tabular-nums">{{ readOnly(entry) }}</span>
              </Field>
            </div>
          </section>
          <p v-for="name in added" :key="name" class="text-body">
            {{ t('settings.fabricAdded', { name }) }}
          </p>
          <div v-if="editable" class="flex items-end gap-2">
            <Field v-slot="{ id }" :label="t('settings.newFabric')">
              <Input :id="id" v-model="newFabric" />
            </Field>
            <Button @click="addFabric">
              {{ t('settings.addFabric') }}
            </Button>
          </div>
        </CardContent>
      </Card>

      <p v-if="error" role="alert" class="text-body text-destructive" data-testid="settings-error">
        {{ error }}
      </p>
      <div v-if="editable">
        <Button variant="primary" :disabled="!changed || saving" data-testid="settings-save" @click="save">
          {{ justSaved && !changed ? t('settings.savedButton') : t('settings.save') }}
        </Button>
      </div>

      <Card v-if="editable">
        <CardHeader>
          <CardTitle>{{ t('settings.newProfile') }}</CardTitle>
        </CardHeader>
        <CardContent class="flex items-end gap-2">
          <Field v-slot="{ id }" :label="t('settings.profileName')">
            <Input :id="id" v-model="newProfile" />
          </Field>
          <Button @click="addProfile">
            {{ t('settings.copyProfile', { name: shippedName(view.profile.name, profiles.map(q => q.name)) }) }}
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>{{ t('settings.history') }}</CardTitle>
        </CardHeader>
        <CardContent>
          <ul class="flex flex-col gap-1 text-body" data-testid="versions">
            <li v-for="v in versions" :key="v.number">
              {{ t('settings.versionLine', { version: v.number, by: savedBy(v.created_by), at: when(v.created_at), note: v.note }) }}
            </li>
          </ul>
        </CardContent>
      </Card>
    </template>
  </div>
</template>
