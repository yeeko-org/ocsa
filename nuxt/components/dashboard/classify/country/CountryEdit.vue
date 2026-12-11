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
    <v-text-field
      v-model="full_main.flag_emoji"
      label="Emoji del país"
      variant="outlined"
      class="mb-2"
    />
  </v-col>
</template>

<style scoped>

</style>