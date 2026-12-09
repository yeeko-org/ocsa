<script setup>
import {
  ACTIVE_STATES, STATUS_HELP_TEXT } from "~/composables/project_status.js";

// Sin tipo Boolean a propósito: Vue convierte un booleano ausente en
// false, y aquí null («sin estatus») es un estado distinto.
const is_active = defineModel({default: null})

defineProps({
  disabled: Boolean,
})

const options = ACTIVE_STATES.filter(state => state.value !== null)

</script>

<template>
  <div class="d-inline-flex align-center">
    <!-- mandatory impide deseleccionar; con el valor en null no
      preselecciona nada (eso solo lo hace mandatory="force"). -->
    <v-btn-toggle
      v-model="is_active"
      mandatory
      divided
      border
      density="compact"
      :disabled="disabled"
    >
      <v-btn
        v-for="option in options"
        :key="option.label"
        :value="option.value"
        :color="option.color"
        :prepend-icon="option.icon"
        class="text-body-small"
      >
        {{ option.label }}
      </v-btn>
    </v-btn-toggle>
    <slot />
    <v-icon
      v-tooltip="{text: STATUS_HELP_TEXT, maxWidth: 360}"
      color="info"
      size="small"
      class="ml-2"
    >
      help
    </v-icon>
  </div>
</template>
