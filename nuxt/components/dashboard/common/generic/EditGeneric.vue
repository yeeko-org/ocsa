<script setup>

const props = defineProps({
  collection_data: {
    type: Object,
    required: true,
  },
  col_order: {
    type: Number,
    default: 5,
  }
})
const full_main = defineModel({type: Object, required: true})

const fields_without_editor = computed(() =>
  (props.collection_data.other_fields || [])
    .map(field => field.name)
    .join(', '))

</script>

<template>
  <v-col
    v-if="fields_without_editor"
    cols="12"
    class="d-flex pa-0"
    :order="col_order"
  >
    <v-alert color="warning" variant="tonal" density="compact" >
      Campos sin editor: {{ fields_without_editor }}
    </v-alert>
  </v-col>
</template>

<style scoped>

</style>
