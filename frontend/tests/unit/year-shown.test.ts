import { afterEach, describe, expect, it } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import SettingsUsed from '@/components/cutting/SettingsUsed.vue'
import { i18n } from '@/i18n'
import { exactNumber } from '@/lib/format'

// The owner's Mac recheck (Dec 23): the result page showed the plan year as "2,027". A year is a label, not a quantity,
// so it takes no thousands separator in either language; every other setting keeps the reader's grouping. The list is
// the real component, mounted with the real words.
function setting(name: string, value: number, unit: string) {
  return { scope: 'site', name, label: name, value, unit, source: 'default', note: '', estimate: false, cost: false,
           kind: 'number', one_run: false }
}

async function shown(lang: 'en' | 'es') {
  i18n.global.locale.value = lang
  const view = { shows_cost: true, settings_used: [setting('plan_year', 2027, 'year'), setting('quantity', 12000, 'pieces')] } as never
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(SettingsUsed, { view, guide: false }) }).use(i18n)
  app.mount(host)
  await nextTick()
  const text = (name: string) => host.querySelector(`[data-testid="set-site-${name}"] b`)?.textContent?.trim()
  const out = { year: text('plan_year'), other: text('quantity') }
  app.unmount()
  host.remove()
  return out
}

afterEach(() => {
  i18n.global.locale.value = 'en'
})

describe('a year on the page', () => {
  it('reads 2027 in the settings this run used, in English and Spanish, while other numbers keep their grouping', async () => {
    const en = await shown('en')
    expect(en.year).toBe('2027 year')
    expect(en.other).toBe('12,000 pieces')
    const es = await shown('es')
    expect(es.year).toBe('2027 año')
    expect(es.other).toMatch(/^12,000 /)
  })

  it('takes no thousands separator wherever a setting is shown exact (settings, one-run changes)', () => {
    expect(exactNumber(2027, 'year')).toBe('2027')
    expect(exactNumber(2027)).toBe('2,027')
    i18n.global.locale.value = 'es'
    expect(exactNumber(2030, 'year')).toBe('2030')
  })
})
