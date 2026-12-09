import dayjs from 'dayjs'

export const STATUS_HELP_TEXT =
  'Revisa las últimas notas del proyecto en el dashboard. Si la más '
  + 'reciente es de hace tiempo, complementa con una búsqueda en Google.'

// Los tres estados de Project.is_active; null es «aún no se define».
export const ACTIVE_STATES = [
  {value: true, label: 'Activo', icon: 'manufacturing',
    color: 'light-green-lighten-2'},
  {value: false, label: 'Inactivo', icon: 'event_busy',
    color: 'red-lighten-2'},
  {value: null, label: 'Sin estatus', icon: 'pending', color: 'grey-lighten-1'}
]

export function activeState(is_active) {
  return ACTIVE_STATES.find(state => state.value === (is_active ?? null))
}

export function formatStatusDate(date) {
  return date ? dayjs(date).format('DD/MM/YYYY') : null
}
