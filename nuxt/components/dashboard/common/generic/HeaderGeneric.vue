<script setup>

import { useMainStore } from '~/store/index.js'
import { storeToRefs } from 'pinia'
import HeaderCommon from "~/components/dashboard/common/generic/HeaderCommon.vue";

const mainStore = useMainStore()
const { cats } = storeToRefs(mainStore)

const props = defineProps({
  main: Object,
  collection_data: Object,
})

</script>

<template>
  <HeaderCommon
    :main="main"
    :collection_data="collection_data"
  >
  </HeaderCommon>

</template>

<style scoped>

</style>