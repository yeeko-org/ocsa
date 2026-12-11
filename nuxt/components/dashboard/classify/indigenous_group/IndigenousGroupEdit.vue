<script setup>

import GenericSelect from "~/components/dashboard/common/select/GenericSelect.vue";

import { useMainStore } from '~/store'
import { storeToRefs } from 'pinia'

const mainStore = useMainStore()
const { cats } = storeToRefs(mainStore)

const props = defineProps({
  col_order: {
    type: Number,
    default: 5,
  }
})
const full_main = defineModel({type: Object, required: true})
</script>

<template>
  <v-col cols="12" md="6" class="d-flex pa-0" :order="col_order">
    <GenericSelect
      v-model="full_main"
      level_name="states"
      :items="cats.state || []"
      label="Estados"
      is_multiple
      is_autocomplete
      is_fluid
    />
  </v-col>
  <v-col cols="12" md="4" class="pa-0" :order="col_order">
    <v-checkbox
      v-model="full_main.is_official"
      label="Es del catálogo oficial del INPI"
      color="primary"
      hide-details
    />
  </v-col>
</template>

<style scoped>

</style>
