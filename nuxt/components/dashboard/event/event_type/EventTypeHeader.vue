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
      <DisplayGroup
        :main_object="main"
        filter_group_name="event_types"
        main_collection_name="event_type"
        field="event_group"
        forced_level="subtype"
      />
    </template>
    <template #details>
      <HeaderChip
        class="ml-3"
        :count="main.events_count"
        collection_name="event"
      />
      <v-icon
        v-if="main.has_displacement"
        color="red darken-2"
        class="ml-3"
        v-tooltip="`Muestra Desplazamiento Forzado`"
      >
        hiking
      </v-icon>
    </template>
  </HeaderCommon>
</template>

<style scoped>

</style>