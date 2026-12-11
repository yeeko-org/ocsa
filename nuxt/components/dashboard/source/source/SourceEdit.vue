<script setup >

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
    <v-switch
      v-model="full_main.is_news"
      label="Es una fuente de noticias"
      append-icon="newsmode"
      hide-details
      color="primary"
    ></v-switch>
  </v-col>
  <v-col cols="6" md="6" class="pa-0" :order="col_order">
    <v-text-field
      v-model="full_main.main_url"
      label="URL principal"
      variant="outlined"
    ></v-text-field>
  </v-col>
</template>

<style scoped>

</style>