<script setup>

const props = defineProps({
  col_order: {
    type: Number,
    default: 5,
  }
})
const full_main = defineModel({type: Object, required: true})
const capital_types = [
  {"name": "Público", "value": "public"},
  {"name": "Privado", "value": "private"},
  {"name": "Mixto", "value": "mixed"},
  {"name": "Conflicto", "value": "conflict"},
]

</script>

<template>
  <v-col cols="6" md="3" class="pa-0" :order="col_order">
    <v-checkbox
      v-model="full_main.is_collective"
      label="Es colectivo"
      color="primary"
      hide-details
    />
  </v-col>
<!--    workspaces-->
  <v-col cols="6" md="3" class="pa-0" :order="col_order">
    <v-checkbox
      v-model="full_main.has_belongs"
      label="Tiene grupos de pertenencia"
      color="primary"
      hide-details
    />
  </v-col>
  <v-col cols="6" md="3" class="pa-0" :order="col_order">
    <v-select
      v-model="full_main.capital_type"
      :items="capital_types"
      item-title="name"
      item-value="value"
      label="Tipo de capital"
      variant="outlined"
    />
  </v-col>
</template>

<style scoped>

</style>