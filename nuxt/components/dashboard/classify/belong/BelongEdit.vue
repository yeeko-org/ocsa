<script setup >

const props = defineProps({
  col_order: {
    type: Number,
    default: 5,
  }
})
const full_main = defineModel({type: Object, required: true})
const rules = ref({
  required: value => !!value || "Campo requerido",
})

</script>

<template>
  <v-col cols="6" md="3" class="pa-0" :order="col_order">
    <v-text-field
      v-model="full_main.short_name"
      label="Nombre clave"
      variant="outlined"
      hint="⚠️Nombre único (en inglés)"
      persistent-hint
      class="mb-2"
      :disabled="!full_main.is_new"
      :rules="[rules.required]"
    />
  </v-col>
</template>

<style scoped>

</style>