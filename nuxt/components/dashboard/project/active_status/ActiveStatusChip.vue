<script setup>
import {
  activeState, formatStatusDate } from "~/composables/project_status.js";

// La misma forma que la línea «Validación:» de StatusChip, a su lado.
const props = defineProps({
  project: {
    type: Object,
    required: true,
  },
})

const state = computed(() => activeState(props.project.is_active))
const tooltip = computed(() => {
  const date = formatStatusDate(props.project.status_updated_at)
  return date ? `Última actualización: ${date}` : null
})

</script>

<template>
  <div class="d-flex align-center">
    <span class="text-body-small text-grey-darken-1 mr-1">Estatus:</span>
    <v-chip
      v-tooltip="{text: tooltip, disabled: !tooltip}"
      :color="state.color"
      :prepend-icon="state.icon"
      size="x-small"
      variant="outlined"
    >
      {{ state.label }}
    </v-chip>
  </div>
</template>
