import {describe, expect, it, vi} from 'vitest'
import {
  useDynamicComponent, declaredProps,
} from '~/composables/useDynamicComponent.js'

// Sin el plugin de Vue en vitest.config.js los .vue no compilan: se
// sustituyen por marcadores, y la prueba es cuál de ellos carga el glob.
vi.mock('~/components/dashboard/classify/sector/SectorHeader.vue',
  () => ({default: 'SectorHeader'}))
vi.mock('~/components/dashboard/common/generic/EditGeneric.vue',
  () => ({default: 'EditGeneric'}))

const SECTOR = {
  app_label: 'classify', snake_name: 'sector', model_name: 'Sector'}

async function resolved(collection, suffix) {
  const comp = useDynamicComponent(collection, suffix)
  await vi.waitFor(() => expect(comp.value).not.toBe(''))
  return comp.value
}

describe('useDynamicComponent', () => {
  it('carga el componente propio de la colección', async () => {
    expect(await resolved(SECTOR, 'Header')).toBe('SectorHeader')
  })

  it('sin archivo propio cae al genérico', async () => {
    expect(await resolved(SECTOR, 'Edit')).toBe('EditGeneric')
  })

  it('EditSimple sin archivo no resuelve nada', async () => {
    const comp = useDynamicComponent(SECTOR, 'EditSimple')
    await new Promise(r => setTimeout(r, 50))
    expect(comp.value).toBe('')
  })
})

describe('declaredProps', () => {
  const props = {collection: 'c', main: {}, extra: 1}

  it('deja solo las props declaradas, en objeto o en arreglo', () => {
    const as_object = {props: {collection: String, main: Object}}
    expect(declaredProps(as_object, props))
      .toEqual({collection: 'c', main: {}})
    expect(declaredProps({props: ['extra']}, props)).toEqual({extra: 1})
  })

  it('un componente sin props no recibe ninguna', () => {
    expect(declaredProps({}, props)).toEqual({})
    expect(declaredProps(null, props)).toEqual({})
  })
})
