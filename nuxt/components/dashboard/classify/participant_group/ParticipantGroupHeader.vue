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
        :count="main.participant_types_count"
        collection_name="participant_group"
        class="ml-2"
        color="blue"
        horizontal
      />
    </template>
  </HeaderCommon>
</template>

<style scoped>

</style>