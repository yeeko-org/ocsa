import {computed, toValue} from 'vue'
import {storeToRefs} from 'pinia'
import {useMainStore} from '~/store'
import {useAuthStore} from '~/store/auth.js'

// Lo que se muestra cuando el registro trae un status que ya no está en el
// catálogo: preferimos un chip gris legible a no pintar nada.
export const UNDEFINED_STATUS = {
  public_name: 'Sin definir',
  color: 'grey',
  color_text: 'white',
  icon: 'help',
  back_text: 'text-grey-darken-1',
}

export function groupKeyOf(source) {
  if (!source) return null
  if (typeof source === 'string')
    return source.replace(/^status_/, '')
  return source.key_name || null
}

/**
 * Decide si el status puede editarse y cuáles pueden asignarse.
 *
 * Pura a propósito: es la única definición de la escalera de permisos
 * del front y se prueba sin store ni componentes.
 */
export function statusPolicy(
  {user_flags = {}, selected = null, is_filter = false, readonly = false}) {
  const {
    is_superuser = false, is_staff = false, is_full_editor = false,
  } = user_flags

  const is_readonly = (() => {
    if (is_filter) return false
    if (readonly) return true
    // El editor pleno también salta el candado: así lo hace el servidor en
    // Actor/Project/Note (open_editor solo gatea su DELETE); en Location
    // responde 403 y esa asimetría queda anotada en task-25.
    if (is_superuser || is_staff || is_full_editor) return false
    // Sin status no hay candado; tener uno legacy tampoco cierra el campo
    // (task-71: se ve siempre, solo no se asigna).
    return selected?.open_editor === false
  })()

  const isSelectable = (status) => {
    if (is_filter) return true
    if (readonly) return false
    if (!status) return false
    if (status.is_legacy) return is_superuser
    if (is_superuser || is_full_editor) return true
    return !!status.open_selectable
  }

  return {is_readonly, isSelectable}
}

/**
 * Consultas sobre el catálogo completo de un grupo, para quien no tiene un
 * solo registro sino muchos (las entradas de un select) o los campos de un
 * schema. El grupo se acepta en cualquiera de los dos vocabularios.
 */
export function useStatusCatalog() {
  const {status, status_dict} = storeToRefs(useMainStore())

  const statusOf = (source, name) => {
    const key = groupKeyOf(source)
    if (!key || !name) return null
    return status_dict.value[key]?.[name] || null
  }

  // Sin un status marcado `is_default` el campo queda sin asignar.
  const defaultStatus = (source) => {
    const key = groupKeyOf(source)
    const rows = key ? status.value[key] || [] : []
    return rows.find(st => st.is_default)?.name || null
  }

  return {statusOf, defaultStatus}
}

/**
 * Resuelve un grupo de status desde un objeto ya enriquecido o desde su
 * nombre en cualquiera de los dos vocabularios (`location` /
 * `status_location`), al modo de `DisplayGroup`.
 */
export function useStatusGroup(source, options = {}) {
  const {record = null, is_filter = null, readonly = null} = options
  const main_store = useMainStore()
  const auth_store = useAuthStore()
  const {status, status_dict, status_groups_dict} = storeToRefs(main_store)
  const {is_full_editor, is_staff, is_superuser} = storeToRefs(auth_store)

  const group = computed(() => {
    const raw = toValue(source)
    if (raw && typeof raw === 'object' && raw.field_name)
      return raw
    const key = groupKeyOf(raw)
    return key ? status_groups_dict.value[key] || null : null
  })

  const key_name = computed(() => group.value?.key_name || null)
  const field = computed(() => group.value?.field_name || null)
  const label = computed(() =>
    group.value ? `Status de ${group.value.public_name}` : '')
  const short_label = computed(() =>
    group.value ? `${group.value.public_name}:` : '')

  const items = computed(() =>
    key_name.value ? status.value[key_name.value] || [] : [])
  const items_dict = computed(() =>
    key_name.value ? status_dict.value[key_name.value] || {} : {})

  const status_name = computed(() => {
    const main = toValue(record)
    if (!main || !field.value) return null
    return main[field.value] || null
  })

  // `selected` es null cuando no hay status: la política lo lee como
  // abierto y la vista pinta `fallback`, que son dos cosas distintas.
  const selected = computed(() =>
    status_name.value ? items_dict.value[status_name.value] || null : null)

  const fallback = computed(() => UNDEFINED_STATUS)

  const display = computed(() =>
    selected.value || (status_name.value ? UNDEFINED_STATUS : null))

  const policy = computed(() => statusPolicy({
    user_flags: {
      is_superuser: is_superuser.value,
      is_staff: is_staff.value,
      is_full_editor: is_full_editor.value,
    },
    selected: selected.value,
    is_filter: toValue(is_filter) || false,
    readonly: toValue(readonly) || false,
  }))

  const is_readonly = computed(() => policy.value.is_readonly)
  const isSelectable = (item) => policy.value.isSelectable(item)

  return {
    group, key_name, field, label, short_label,
    items, items_dict, selected, display, fallback,
    is_readonly, isSelectable,
  }
}
