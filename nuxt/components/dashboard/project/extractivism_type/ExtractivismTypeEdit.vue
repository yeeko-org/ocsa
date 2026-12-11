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
  <v-col
    cols="6"
    md="4"
    class="pa-0"
    :order="col_order"
  >
    <v-text-field
      v-model="full_main.ai_name"
      label="Nombre clasificado en la IA"
      variant="outlined"
    ></v-text-field>
  </v-col>
  <v-col
    cols="6"
    md="3"
    class="pa-0"
    :order="col_order"
  >
    <v-text-field
      v-model="full_main.short_name"
      label="Nombre corto"
      variant="outlined"
    ></v-text-field>
  </v-col>
</template>

<style scoped>

</style>