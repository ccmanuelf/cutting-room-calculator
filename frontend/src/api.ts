// Every call the page makes to the backend. src/api-routes.json lists the same routes; the backend's test and
// tests/unit/api.test.ts check the two match, so no route is an orphan and no call goes nowhere.
import { ref } from 'vue'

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
  const out: Record<string, string> = {}
  if (json)
    out['Content-Type'] = 'application/json'
  if (token.value)
    out.Authorization = `Bearer ${token.value}`
  return out
}

async function send<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    headers: headers(body !== undefined),
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (response.status === 204)
    return undefined as T
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = typeof data.detail === 'string' ? data.detail : response.statusText
    throw new ApiError(response.status, detail)
  }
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
}

export interface SettingEntry {
  value: number | null
  unit: string
  label: string
  source: string
  note?: string
  estimate?: boolean
  cost?: boolean
  group?: string
}

export interface FabricType { name: string, [setting: string]: SettingEntry | string }

export interface SettingsView {
  profile: { id: number, name: string }
  version: number
  created_by: string
  created_at: string
  note: string
  editable: boolean
  settings: Record<string, SettingEntry>
  fabric_types: FabricType[]
  legal_hours_per_week?: number
}

export interface Profile { id: number, name: string, version: number }
export interface Version { number: number, created_by: string, created_at: string, note: string }
export interface User { id: number, username: string, role: Role, active: boolean, created_at?: string }

export interface OrderLine {
  item: string
  size: string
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
  horizon_days: number
}

export interface RunBody {
  profile_id: number
  name: string
  lines: Partial<OrderLine>[]
  choices: RunChoices
  one_run?: { site?: Record<string, number | null>, fabric_types?: Record<string, Record<string, number | null>> }
}

export interface Change { scope: string, name: string, label: string, unit: string, from: unknown, to: unknown }
export interface Differs { name: string, label: string, unit: string, default: unknown, value: unknown }

export interface Result {
  id: number
  name: string
  created_at: string
  created_by: string
  profile: string
  settings_version: number
  inputs: { profile_id: number, lines: Partial<OrderLine>[], choices: RunChoices, name: string }
  one_run_changes: Change[]
  differs_from_default: Differs[]
  shows_cost: boolean
  output: any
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
  run: (body: RunBody) => send<Result>('POST', '/api/runs', body),
  runs: () => send<SavedRow[]>('GET', '/api/runs'),
  result: (id: number) => send<Result>('GET', `/api/runs/${id}`),
  lastInputs: () => send<Partial<Result['inputs']>>('GET', '/api/last-inputs'),
}

export type ExportKind = 'csv' | 'xlsx' | 'pdf' | 'json'

/** Downloads an export with the sign-in header, which a plain link cannot send. */
export async function download(id: number, kind: ExportKind) {
  const response = await fetch(`/api/runs/${id}/export/${kind}`, { headers: headers(false) })
  if (!response.ok)
    throw new ApiError(response.status, response.statusText)
  const disposition = response.headers.get('content-disposition') ?? ''
  const name = /filename="([^"]+)"/.exec(disposition)?.[1] ?? `result-${id}.${kind}`
  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  URL.revokeObjectURL(url)
}
