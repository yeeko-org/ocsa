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
      v-model="full_main.short_name"
      label="Nombre corto"
      variant="outlined"
      readonly
    />
  </v-col>
</template>

<style scoped>

</style>