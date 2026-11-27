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
        :count="main.projects_count"
        collection_name="project"
        class="ml-2"
        horizontal
      />
      <HeaderChip
        :count="main.status_histories_count"
        icon="history_toggle_off"
        label="registro de status de proyecto"
        label_plural="registros de status de proyecto"
        collection_name="status_history"
        color="purple"
        class="ml-2"
        horizontal
      />
    </template>
  </HeaderCommon>
</template>

<style scoped>

</style>