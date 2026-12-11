<script setup>

const props = defineProps({
  col_order: {
    type: Number,
    default: 5,
  }
})
const full_main = defineModel({type: Object, required: true})

</script>

<template>
  <v-col cols="6" md="3" class="pa-0" :order="col_order">
    <v-text-field
      v-model="full_main.short_name"
      label="Nombre corto"
      variant="outlined"
    >
    </v-text-field>
  </v-col>
  <v-col cols="6" md="4" class="pa-0" :order="col_order">
    <v-switch
      v-if="false"
      v-model="full_main.has_subtype"
      label="Tiene subtipos"
      color="primary"
      class="ml-4"
    >
    </v-switch>
    <v-switch
      v-model="full_main.has_displacement"
      label="Desplegar Desplazamiento Forzado"
      color="accent"
      append-icon="hiking"
    />

  </v-col>


</template>

<style scoped>

</style>
