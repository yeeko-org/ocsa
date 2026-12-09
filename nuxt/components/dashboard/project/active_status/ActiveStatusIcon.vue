<script setup>
import {
  activeState, formatStatusDate } from "~/composables/project_status.js";

const props = defineProps({
  project: {
    type: Object,
    required: true,
  },
  // El mapa público no pinta el nulo ni la fecha.
  in_map: Boolean,
})

const state = computed(() => activeState(props.project.is_active))

// Algunos serializers no mandan el campo: eso no es «sin estatus».
const visible = computed(() => {
  if (!('is_active' in props.project)) return false
  return !props.in_map || state.value.value !== null
})

const tooltip = computed(() => {
  const label = state.value.label
  if (props.in_map) return label
  const date = formatStatusDate(props.project.status_updated_at)
  return date ? `${label} (actualizado ${date})` : label
})

</script>

<template>
  <v-icon
    v-if="visible"
    v-tooltip="tooltip"
    :color="state.color"
    size="small"
  >
    {{ state.icon }}
  </v-icon>
</template>
