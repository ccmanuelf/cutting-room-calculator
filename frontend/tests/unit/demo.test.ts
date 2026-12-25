import type { App as VueApp } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import App from '@/App.vue'
import { i18n } from '@/i18n'
import { savedBy, savedByName } from '@/lib/format'
import { session } from '@/lib/session'

// The screens draw from the backend on their own; here they stand empty, so the shell around them is what is read.
vi.mock('@/screens/AccountsScreen.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/screens/GuideScreen.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/screens/PlanScreen.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/screens/SavedScreen.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/screens/SettingsScreen.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/screens/SimpleScreen.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))
vi.mock('@/screens/SignInScreen.vue', async () => ({ default: (await import('vue')).defineComponent({ render: () => null }) }))

// The public demo (CRC_DEMO=1): its two lines at the top of every screen, in the page's language, only when the session
// says demo; no Accounts tab (where the solo/team switch lives); settings read-only with the one-run line.

const DEMO_LINE = {
  en: 'Public demo: nothing is kept. Run and export as many times as you like.',
  es: 'Demostración pública: no se guarda nada. Calcule y exporte cuantas veces quiera.',
}

// Its second line, under the first: where what the visitor types goes.
const DEMO_SERVER_LINE = {
  en: "What you type goes to this demo's server; other visitors don't see it.",
  es: 'Lo que escriba se envía al servidor de esta demostración; otros visitantes no lo ven.',
}

let mounted: VueApp | null = null
const flush = async () => {
  for (let i = 0; i < 5; i++) {
    await Promise.resolve()
    await nextTick()
  }
}

async function shell(info: Record<string, unknown>, lang: 'en' | 'es') {
  i18n.global.locale.value = lang
  vi.spyOn(api, 'session').mockResolvedValue({ mode: 'solo', signed_in: true, app_version: '0', roles: [], legal_hours: [], ...info } as never)
  const host = document.createElement('div')
  document.body.append(host)
  mounted = createApp({ render: () => h(App) }).use(i18n)
  mounted.mount(host)
  await flush()
  return host
}

afterEach(() => {
  mounted?.unmount()
  mounted = null
  document.body.innerHTML = ''
  session.value = null
  i18n.global.locale.value = 'en'
  vi.restoreAllMocks()
})

describe('the public demo on the page', () => {
  it.each(['en', 'es'] as const)('shows both demo lines in %s when the session says demo, and no Accounts tab', async (lang) => {
    const host = await shell({ demo: true, role: 'PowerUser', configurator: true, can_run: true }, lang)
    expect(host.querySelector('[data-testid="demo-line"]')?.textContent?.trim()).toBe(DEMO_LINE[lang])
    expect(host.querySelector('[data-testid="demo-server-line"]')?.textContent?.trim()).toBe(DEMO_SERVER_LINE[lang])
    const tabs = [...host.querySelectorAll('[role="tab"]')].map(tab => tab.textContent?.trim())
    expect(tabs).not.toContain(i18n.global.t('tabs.accounts'))
    expect(tabs).toContain(i18n.global.t('tabs.settings'))
    expect(host.querySelector('[data-testid="signed-in-as"]')?.textContent?.trim())
      .toBe(lang === 'en' ? 'Public demo · PowerUser' : 'Demostración pública · Usuario avanzado')
  })

  it('keeps Accounts hidden on the demo even for an Admin role', async () => {
    const host = await shell({ demo: true, role: 'Admin', configurator: true, can_run: true }, 'en')
    expect([...host.querySelectorAll('[role="tab"]')].map(tab => tab.textContent?.trim())).not.toContain('Accounts')
  })

  it.each(['en', 'es'] as const)('shows no demo line in %s without the demo, and Accounts for the solo Admin', async (lang) => {
    const host = await shell({ demo: false, role: 'Admin', configurator: true, can_run: true }, lang)
    expect(host.querySelector('[data-testid="demo-line"]')).toBeNull()
    expect(host.querySelector('[data-testid="demo-server-line"]')).toBeNull()
    expect(host.textContent).not.toContain(DEMO_LINE[lang])
    expect(host.textContent).not.toContain(DEMO_SERVER_LINE[lang])
    expect([...host.querySelectorAll('[role="tab"]')].map(tab => tab.textContent?.trim())).toContain(i18n.global.t('tabs.accounts'))
  })

  it('names a demo run by the public demo, never by its stored name', () => {
    expect(savedBy('app:demo')).toBe('on the public demo')
    expect(savedByName('app:demo')).toBe('Public demo')
    i18n.global.locale.value = 'es'
    expect(savedBy('app:demo')).toBe('en la demostración pública')
    expect(savedByName('app:demo')).toBe('Demostración pública')
  })
})

describe('settings on the public demo', () => {
  it.each([
    [true, 'en', 'On the public demo these values can be changed for your own run only, under Changes for this run only in Plan an order.'],
    [true, 'es', 'En la demostración pública estos valores se cambian solo para su propio cálculo, en Cambios solo para este cálculo de Planear una orden.'],
    [false, 'en', 'Only a PowerUser or Admin can change settings. You can see them here.'],
  ] as const)('demo %s in %s: read-only, with its line and no Save', async (demo, lang, line) => {
    const Real = (await vi.importActual<{ default: object }>('@/screens/SettingsScreen.vue')).default
    i18n.global.locale.value = lang
    session.value = { mode: 'solo', signed_in: true, demo, role: 'PowerUser', configurator: true } as never
    vi.spyOn(api, 'profiles').mockResolvedValue([{ id: 1, name: 'Site A', version: 1 }] as never)
    vi.spyOn(api, 'versions').mockResolvedValue([] as never)
    vi.spyOn(api, 'settings').mockResolvedValue({
      profile: { id: 1, name: 'Site A' },
      version: 1,
      created_by: 'seed',
      created_at: '2026-12-24T00:00:00+00:00',
      note: '',
      editable: false,
      settings: { hours_per_week: { value: 46, unit: 'h', label: 'Hours per week', source: 'default', group: 'shift' } },
    } as never)
    const host = document.createElement('div')
    document.body.append(host)
    mounted = createApp({ render: () => h(Real as never) }).use(i18n)
    mounted.mount(host)
    await flush()
    expect(host.querySelector('[data-testid="read-only"]')?.textContent?.trim()).toBe(line)
    expect(host.querySelector('[data-testid="settings-save"]')).toBeNull()
    expect(host.querySelector('input')).toBeNull()
  })
})
