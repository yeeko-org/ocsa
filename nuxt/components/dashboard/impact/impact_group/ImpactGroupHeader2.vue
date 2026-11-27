<script setup>

import HeaderCommon from "~/components/dashboard/common/generic/HeaderCommon.vue";

import {useMainStore} from '~/store/index.js'
const mainStore = useMainStore()

const props = defineProps({
  main: Object,
  mentions: Array,
  collection_data: Object,
  parent: String,
})

// const emits = defineEmits(['open-panel'])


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