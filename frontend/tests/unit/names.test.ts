import { afterEach, describe, expect, it } from 'vitest'
import en from '@/guide/en.md?raw'
import es from '@/guide/es.md?raw'
import { exampleOrder, parseGuide } from '@/guide/parse'
import { i18n } from '@/i18n'
import { orderName, shippedName } from '@/lib/names'

// The seed's site and fabric type names read in Spanish on the Spanish page (Dec 23); the store and every request
// keep the stored name, and a name a person typed stays as typed.
describe('shipped names', () => {
  afterEach(() => {
    i18n.global.locale.value = 'en'
  })

  it('reads a shipped name in the page language and a typed one as typed', () => {
    expect(shippedName('Body')).toBe('Body')
    i18n.global.locale.value = 'es'
    expect(shippedName('Body')).toBe('Cuerpo')
    expect(shippedName('Site A')).toBe('Planta A')
    expect(shippedName('Vinyl or upholstery')).toBe('Vinil o tapicería')
    expect(shippedName('Denim')).toBe('Denim')
    // A person's own "Cuerpo" beside the shipped Body: Body keeps its English name.
    expect(shippedName('Body', ['Body', 'Cuerpo'])).toBe('Body')
    expect(shippedName('Main', ['Body', 'Cuerpo', 'Main'])).toBe('Principal')
  })

  it('sends a guide example\'s fabric as the guide writes it, in either language', () => {
    // A fabric is a name typed on the order (Dec 23): the Spanish guide's "Cuerpo" goes as "Cuerpo".
    const fields = { item: 'Item', size: 'Size', color: 'Color', fabric_type: 'Fabric type', quantity: 'Quantity', pieces_per_marker: 'Pieces per marker', marker_length_yd: 'Marker length', perimeter_in: 'Perimeter per piece' }
    const english = parseGuide(en).find(b => b.kind === 'example' && b.inputs.some(([label]) => label.endsWith('Fabric type')))!
    expect(exampleOrder(english as never, fields, 'Line', 'Maximum plies for this run').lines[0].fabric_type).toBe('Body')
    const camposEs = { item: 'Artículo', size: 'Talla', color: 'Color', fabric_type: 'Tipo de tela', quantity: 'Cantidad', pieces_per_marker: 'Piezas por trazo', marker_length_yd: 'Largo del trazo', perimeter_in: 'Perímetro por pieza' }
    const spanish = parseGuide(es).find(b => b.kind === 'example' && b.inputs.some(([label]) => label.endsWith('Tipo de tela')))!
    expect(exampleOrder(spanish as never, camposEs, 'Línea', 'Capas máximas para esta corrida').lines[0].fabric_type).toBe('Cuerpo')
  })
})

// A blank order an earlier version saved as "Untitled order" opens with a blank name in either language, so it saves
// and shows in the page's own words (the owner's Mac sweep, Dec 23); a name a person typed stays as typed.
describe('an order\'s name', () => {
  it('reads the shipped blank name as blank and any other as typed', () => {
    expect(orderName('Untitled order')).toBe('')
    expect(orderName(undefined)).toBe('')
    expect(orderName('Pedido 12')).toBe('Pedido 12')
    expect(orderName('Untitled order 2')).toBe('Untitled order 2')
  })
})
