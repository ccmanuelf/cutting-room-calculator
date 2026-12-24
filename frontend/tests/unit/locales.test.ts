import { describe, expect, it } from 'vitest'
import en from '@/locales/en.json'
import es from '@/locales/es.json'
import guide from '@/guide/es.md?raw'

function flatten(messages: object, prefix = ''): Record<string, string> {
  return Object.entries(messages).reduce<Record<string, string>>((all, [key, value]) => {
    const path = prefix ? `${prefix}.${key}` : key
    return typeof value === 'string' ? { ...all, [path]: value } : { ...all, ...flatten(value, path) }
  }, {})
}

describe('the language files', () => {
  it('hold the same keys, so no text falls back to English', () => {
    expect(Object.keys(flatten(es)).sort()).toEqual(Object.keys(flatten(en)).sort())
  })

  it('leave no text empty', () => {
    for (const messages of [en, es])
      expect(Object.values(flatten(messages)).filter(text => !text.trim())).toEqual([])
  })

  // The owner's Mac recheck (Dec 23): Spanish read "PowerUser" and "Admin". The Spanish page and guide name the roles
  // Lector, Creador, Usuario avanzado and Administrador, the words the embroidery calculator uses. No screen renders
  // `calc.role` (with its short forms) today; those keys are kept in step here for when a role switch is mounted.
  it('name every role in Spanish on the Spanish page and guide', () => {
    const english = /\b(Reader|Creator|PowerUser|Power|Admin)\b/
    expect(Object.entries(flatten(es)).filter(([, text]) => english.test(text))).toEqual([])
    expect(guide.split('\n').filter(line => english.test(line))).toEqual([])
    expect(es.roles).toEqual({ Reader: 'Lector', Creator: 'Creador', PowerUser: 'Usuario avanzado', Admin: 'Administrador' })
    expect(es.calc.role.short).toEqual({ reader: 'Lector', creator: 'Creador', poweruser: 'Avanzado', admin: 'Adm.' })
  })

  // The owner's final sweep (Dec 23): Spanish mixed "orden" and "pedido". One word, "orden", the word of the quick
  // screen's approved question "¿Cuánto se tarda en cortar esta orden?".
  it('call an order "orden" on the Spanish page and guide', () => {
    const pedido = /\bpedidos?\b/i
    expect(Object.entries(flatten(es)).filter(([, text]) => pedido.test(text))).toEqual([])
    expect(guide.split('\n').filter(line => pedido.test(line))).toEqual([])
    expect(es.tabs.plan).toBe('Planear una orden')
  })

  // The owner's footer (Dec 23): who made it, and for whom; the font and icon licences are in the README's credits.
  it('sign the page with the short footer', () => {
    expect(en.app.footer).toBe('Made by Manuel Campos for the manufacturing industry')
    expect(es.app.footer).toBe('Hecho por Manuel Campos para la industria manufacturera')
  })
})
