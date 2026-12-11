<script setup>

const props = defineProps({
  col_order: {
    type: Number,
    default: 5,
  }
})
const full_main = defineModel({type: Object, required: true})
const emits = defineEmits(['item-saved'])
</script>

<template>
  <v-col
    cols="6"
    md="3"
    class="pa-0"
    :order="col_order"
  >
    <v-text-field
      v-model="full_main.model_origin"
      label="Modelo origen"
      variant="outlined"
      readonly
    />
  </v-col>
  <v-col
    cols="6"
    md="4"
    class="pa-0"
    :order="col_order"
  >
    <v-switch
      v-model="full_main.show_position"
      label="Desplegar Intención de Mecanismo"
      color="accent"
      append-icon="double_arrow"
    />
  </v-col>
</template>

<style scoped>

</style>