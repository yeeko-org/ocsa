<script setup>

import HeaderCommon from "~/components/dashboard/common/generic/HeaderCommon.vue";
import HeaderChip from "~/components/dashboard/common/utils/HeaderChip.vue";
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
      <v-card
        color="grey"
        rounded="lg"
        variant="outlined"
        class="mx-2 d-flex _flex-column align-center"
      >
        <DisplayGroup
          :main_object="main"
          filter_group_name="impact_types"
          main_collection_name="impact_subtype"
          field="impact_type"
          forced_level="subtype"
        />
      </v-card>
    </template>
    <template #details>
      <HeaderChip
        class="ml-3"
        :count="main.impacts_count"
        collection_name="impact"
      />
    </template>
  </HeaderCommon>
</template>

<style scoped>

</style>
