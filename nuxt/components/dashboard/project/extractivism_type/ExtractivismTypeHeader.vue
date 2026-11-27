<script setup>

import HeaderCommon from "~/components/dashboard/common/generic/HeaderCommon.vue";
import HeaderChip from "~/components/dashboard/common/utils/HeaderChip.vue";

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
    <template #details>
      <HeaderChip
        :count="main.megaproject_types_count"
        icon="category"
        label="proyecto"
        label_plural="tipos de megaproyecto"
        color="purple"
        class="mx-1"
      />
      <span v-if="main.ai_name" class="text-body-medium text-grey">
        ({{main.ai_name}})
      </span>
    </template>
  </HeaderCommon>

</template>

<style scoped>

</style>