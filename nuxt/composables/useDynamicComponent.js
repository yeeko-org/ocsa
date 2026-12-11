import { shallowRef } from 'vue'

// Registro perezoso de los componentes del dashboard, por ruta glob-relativa.
const dashboardModules = import.meta.glob('../components/dashboard/**/*.vue')

const GENERIC = '../components/dashboard/common/generic'

const FALLBACKS = {
  Header: `${GENERIC}/HeaderGeneric.vue`,
  Sheet: `${GENERIC}/SheetCommon.vue`,
  Edit: `${GENERIC}/EditGeneric.vue`,
  Card: `${GENERIC}/CardGeneric.vue`,
  EditSimple: null,
}

// Resuelve por convención de nombre el componente
// {ModelName}{suffix}.vue de una colección; si no existe, usa el genérico.
export function useDynamicComponent(collectionData, suffix) {
  const comp = shallowRef('')
  const { app_label, snake_name, model_name } = collectionData
  const key = `../components/dashboard/${app_label}/${snake_name}` +
    `/${model_name}${suffix}.vue`
  const fallbackKey = FALLBACKS[suffix]
  const loadKey = dashboardModules[key] ? key : fallbackKey
  const loader = loadKey ? dashboardModules[loadKey] : null
  // Con el registro, la existencia ya se resolvió arriba: un rechazo aquí es
  // un componente que existe y no carga, y no debe pasar por un fallback.
  if (loader)
    loader()
      .then(m => { comp.value = m.default })
      .catch(error => {
        console.error(`[useDynamicComponent] no cargó ${loadKey}`, error)
      })
  return comp
}

// Deja solo las props que el componente declara: el resuelto puede ser un
// {Model}Edit que no las toma, y Vue las pasaría como atributos del DOM (raíz
// única) o avisaría (fragmento).
export function declaredProps(component, props) {
  const declared = component?.props
  if (!declared) return {}
  const names = Array.isArray(declared) ? declared : Object.keys(declared)
  return Object.fromEntries(
    Object.entries(props).filter(([name]) => names.includes(name)))
}
