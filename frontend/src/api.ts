// Every call the page makes to the backend. src/api-routes.json lists the same routes; the backend's test and
// tests/unit/api.test.ts check the two match, so no route is an orphan and no call goes nowhere.
import { ref } from 'vue'
import { i18n } from '@/i18n'

const TOKEN_KEY = 'crc-token'

function readToken(): string | null {
  try {
    return sessionStorage.getItem(TOKEN_KEY)
  }
  catch {
    return null
  }
}

export const token = ref<string | null>(readToken())

export function setToken(value: string | null) {
  token.value = value
  try {
    if (value)
      sessionStorage.setItem(TOKEN_KEY, value)
    else
      sessionStorage.removeItem(TOKEN_KEY)
  }
  catch {
    // Storage can be blocked. The sign-in still works until the tab closes.
  }
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

function headers(json: boolean): Record<string, string> {
  // The backend writes its messages in the page's language, which can differ from the browser's.
  const out: Record<string, string> = { 'Accept-Language': i18n.global.locale.value }
  if (json)
    out['Content-Type'] = 'application/json'
  if (token.value)
    out.Authorization = `Bearer ${token.value}`
  return out
}

/** The server's own message on a refusal (its JSON detail, in the page's language), else the status text. */
async function refusal(response: Response): Promise<ApiError> {
  const data = await response.json().catch(() => ({}))
  return new ApiError(response.status, typeof data.detail === 'string' ? data.detail : response.statusText)
}

async function send<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    headers: headers(body !== undefined),
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (response.status === 204)
    return undefined as T
  if (!response.ok)
    throw await refusal(response)
  const data = await response.json().catch(() => ({}))
  return data as T
}

export type Role = 'Reader' | 'Creator' | 'PowerUser' | 'Admin'

export interface SessionInfo {
  mode: 'solo' | 'team'
  app_version: string
  roles: Role[]
  legal_hours: { year: number, hours: number }[]
  signed_in: boolean
  username?: string
  role?: Role
  configurator?: boolean
  can_run?: boolean
  // The public demo (CRC_DEMO=1): every browser its own visitor, no shared setting or site profile saved.
  demo?: boolean
}

export interface SettingEntry {
  value: number | boolean | null
  unit: string
  label: string
  source: string
  note?: string
  estimate?: boolean
  cost?: boolean
  group?: string
  kind?: 'number' | 'bool'
}

export interface SettingsView {
  profile: { id: number, name: string }
  version: number
  created_by: string
  created_at: string
  note: string
  editable: boolean
  /** One set of settings; since Dec 23 the cutting values (plies, roll length, width, end allowance, relaxation,
   * splice allowance, overproduction) are among them, the same for every fabric. */
  settings: Record<string, SettingEntry>
  legal_hours_per_week?: number
}

export interface Profile { id: number, name: string, version: number }
export interface Version { number: number, created_by: string, created_at: string, note: string }
export interface User { id: number, username: string, role: Role, active: boolean, created_at?: string }

export interface OrderLine {
  /** The page's own number for the line, so rows and messages name the line the person sees. */
  line_no?: number
  item: string
  size: string
  /** A marker name shared by lines of one fabric and color: their sizes are cut from one marker. */
  marker?: string
  color: string
  fabric_type: string
  quantity: number | null
  pieces_per_marker: number | null
  marker_length_yd: number | null
  yd_per_piece: number | null
  perimeter_in: number | null
  panels: number | null
  drill_holes: number | null
  new_marker: boolean
  allow_grouping: boolean
  overproduction_pct?: number | null
}

export interface RunChoices {
  overproduction_allowed: boolean
  ticketing: 'stack' | 'piece'
  optimize: 'fewest_spreads' | 'shortest_lay'
  /** The planning horizon in shifts, 1 to 5. Saved runs from before Dec 19 name it horizon_days. */
  horizon_shifts: number
  /** Keep a style family together on its spreads (a preference, on by default). */
  keep_styles_together: boolean
  /** The published sample, unchanged: it keeps the 40 maximum plies its study used. */
  sample: boolean
}

export type Lang = 'en' | 'es'
export type ApiUnits = 'us' | 'metric'

export interface Part { type: 'name' | 'text' | 'number', text: string }
export interface MathFormula { code: string, formula: Part[], values: Part[], unit: string, value: number, decimals: number | null, exact: number }
export interface MathStepView { key: string, title: string, result: string, formulas: MathFormula[] }

export interface SettingUsed {
  scope: string
  name: string
  label: string
  value: number | boolean | null
  unit: string
  source: string
  note: string
  estimate: boolean
  cost: boolean
  kind: string
  one_run: boolean
}

export interface OneRun {
  site?: Record<string, number | boolean | null>
  /** Kept by a run saved before Dec 23, by fabric type; the backend applies it to the one set when run again. */
  fabric_types?: Record<string, Record<string, number | boolean | null>>
}

export interface RunBody {
  profile_id: number
  name: string
  product?: string
  description?: string
  lines: Partial<OrderLine>[]
  choices: Partial<RunChoices>
  one_run?: OneRun
}

export interface SampleOrder { name: string, product: string, description: string, lines: Partial<OrderLine>[], choices: Partial<RunChoices> }

export interface Change { scope: string, name: string, label: string, unit: string, from: unknown, to: unknown }
export interface Differs { name: string, label: string, unit: string, default: unknown, value: unknown, cost?: boolean }

export interface Result {
  id: number | null
  name: string
  created_at: string
  created_by: string
  profile: string
  settings_version: number
  inputs: { profile_id: number, lines: Partial<OrderLine>[], choices: RunChoices, name: string, product?: string, description?: string, one_run?: OneRun }
  one_run_changes: Change[]
  settings_used: SettingUsed[]
  math: MathStepView[]
  differs_from_default: Differs[]
  shows_cost: boolean
  output: any
  /** Saved before the Dec 19 rebuild: its numbers stay as saved, with no marker list, math or exports. */
  older: boolean
}

export interface SavedRow {
  id: number
  name: string
  created_at: string
  created_by: string
  profile: string
  quantity: number
  pieces_cut: number
}

export const api = {
  health: () => send<{ status: string }>('GET', '/api/health'),
  session: () => send<SessionInfo>('GET', '/api/session'),
  login: (username: string, password: string) =>
    send<{ token: string, username: string, role: Role }>('POST', '/api/login', { username, password }),
  logout: () => send<void>('POST', '/api/logout'),
  setMode: (body: { mode: 'solo' | 'team', admin?: { username: string, password: string } }) =>
    send<{ mode: string }>('POST', '/api/mode', body),
  users: () => send<User[]>('GET', '/api/users'),
  addUser: (body: { username: string, password: string, role: Role }) => send<User>('POST', '/api/users', body),
  changeUser: (id: number, body: Partial<{ role: Role, active: boolean, password: string }>) =>
    send<User>('PATCH', `/api/users/${id}`, body),
  profiles: () => send<Profile[]>('GET', '/api/profiles'),
  addProfile: (name: string, copyFrom: number) => send<Profile>('POST', '/api/profiles', { name, copy_from: copyFrom }),
  settings: (profileId: number) => send<SettingsView>('GET', `/api/profiles/${profileId}/settings`),
  saveSettings: (profileId: number, body: object) => send<SettingsView>('PUT', `/api/profiles/${profileId}/settings`, body),
  versions: (profileId: number) => send<Version[]>('GET', `/api/profiles/${profileId}/versions`),
  /**
   * The live answer. `quick` skips the joint ply-height search, for the answer the page shows while it runs; `live`
   * names the open page, so the server stops a search an edit on that page has replaced.
   */
  preview: (body: RunBody, lang: Lang, units: ApiUnits, plan: 'quick' | 'full' = 'full', live = '') =>
    send<Result>('POST', `/api/preview?lang=${lang}&units=${units}${plan === 'quick' ? '&plan=quick' : ''}${live ? `&live=${encodeURIComponent(live)}` : ''}`, body),
  sample: () => send<SampleOrder>('GET', '/api/sample'),
  run: (body: RunBody, lang: Lang, units: ApiUnits) => send<Result>('POST', `/api/runs?lang=${lang}&units=${units}`, body),
  runs: () => send<SavedRow[]>('GET', '/api/runs'),
  result: (id: number, lang: Lang, units: ApiUnits) => send<Result>('GET', `/api/runs/${id}?lang=${lang}&units=${units}`),
  lastInputs: () => send<Partial<Result['inputs']>>('GET', '/api/last-inputs'),
}

export type ExportKind = 'csv' | 'xlsx' | 'pdf' | 'json'

/** Downloads an export with the sign-in header, which a plain link cannot send. */
export async function download(id: number, kind: ExportKind, lang: Lang = 'en', units: ApiUnits = 'us') {
  // The reports print the run's time in the reader's own zone, named (the browser's zone, as the page shows times).
  const tz = encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC')
  const response = await fetch(`/api/runs/${id}/export/${kind}?lang=${lang}&units=${units}&tz=${tz}`, { headers: headers(false) })
  if (!response.ok)
    throw await refusal(response)
  const disposition = response.headers.get('content-disposition') ?? ''
  const name = /filename="([^"]+)"/.exec(disposition)?.[1] ?? `result-${id}.${kind}`
  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  URL.revokeObjectURL(url)
}
