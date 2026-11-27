<script setup>

import HeaderCommon from "~/components/dashboard/common/generic/HeaderCommon.vue";
import DisplayGroup from "~/components/dashboard/common/select/DisplayGroup.vue";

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
    <template #icon>
      <DisplayGroup
        :main_object="main"
        filter_group_name="impact_types"
        main_collection_name="impact"
        field="impact_type"
        forced_level="subtype"
      />
    </template>
    <template #title>
      <div
        class="ml-2 font-weight-bold"
        style="text-wrap: pretty; max-height: 54px; overflow: hidden;"
        v-tooltip:bottom="main.description"
      >{{ main.description }}</div>
    </template>
  </HeaderCommon>

</template>

<style scoped>

</style>