import { afterEach, describe, expect, it } from 'vitest'
import type { App } from 'vue'
import { createApp, defineComponent, h, nextTick } from 'vue'
import FoldButton from '@/components/calc/FoldButton.vue'
import { i18n } from '@/i18n'
import { reveal, useFolds } from '@/lib/folds'

// The working detail under the answer starts folded (reviewer feedback, Dec 21). This mounts a section built the way
// MathView, Minutes and SettingsUsed build theirs: a heading row with the fold button, and the content behind it. The
// browser tests check the real result screen.

const Section = defineComponent({
  props: { id: { type: String, required: true }, name: { type: String, default: undefined } },
  setup(props) {
    const fold = useFolds(() => [props.id])
    return () => h('section', { id: props.id }, [
      h('div', { class: 'ph' }, [h(FoldButton, {
        'controls': `${props.id}-body`,
        'name': props.name,
        'open': fold[props.id],
        'onUpdate:open': (v: boolean) => { fold[props.id] = v },
      })]),
      h('div', { 'id': `${props.id}-body`, 'style': fold[props.id] ? {} : { display: 'none' }, 'data-testid': 'body' }, 'Spreading = (A) × (B)'),
    ])
  },
})

const mounted: App[] = []

afterEach(() => {
  for (const app of mounted.splice(0))
    app.unmount()
  document.body.innerHTML = ''
  i18n.global.locale.value = 'en'
})

function render(id: string, name?: string) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(Section, { id, name }) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  const button = host.querySelector('button') as HTMLButtonElement
  const body = host.querySelector('[data-testid="body"]') as HTMLElement
  return { app, button, body }
}

describe('a folded section of working detail', () => {
  it('starts folded behind a button that says what it opens and names its section for a screen reader', () => {
    const { button, body } = render('p-min', 'Minutes by activity')
    expect(button.getAttribute('aria-expanded')).toBe('false')
    expect(button.getAttribute('aria-controls')).toBe(body.id)
    expect(button.textContent?.trim()).toBe('Show')
    expect(button.getAttribute('aria-label')).toBe('Show Minutes by activity')
    expect(body.style.display).toBe('none')
    // Folded is not removed: the content is on the page, one press away
    expect(body.textContent).toContain('Spreading')
  })

  it('opens and closes with its button, and says so', async () => {
    const { button, body } = render('p-min', 'Minutes by activity')
    button.click()
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('true')
    expect(button.getAttribute('aria-label')).toBe('Hide Minutes by activity')
    expect(body.style.display).toBe('')
    button.click()
    await nextTick()
    expect(body.style.display).toBe('none')
  })

  it('opens from a link that points at it, such as See the math, and is forgotten when it leaves the page', async () => {
    const { app, button } = render('p-math')
    expect(reveal('p-math')).toBe(true)
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('true')
    expect(reveal('not-on-the-page')).toBe(false)
    app.unmount()
    mounted.splice(mounted.indexOf(app), 1)
    expect(reveal('p-math')).toBe(false)
  })

  it('speaks Spanish', async () => {
    i18n.global.locale.value = 'es'
    const { button } = render('p-min', 'Minutos por actividad')
    await nextTick()
    expect(button.textContent?.trim()).toBe('Mostrar')
    expect(button.getAttribute('aria-label')).toBe('Mostrar Minutos por actividad')
  })
})
