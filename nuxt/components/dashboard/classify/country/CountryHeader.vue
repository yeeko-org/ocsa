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
    <template #icon>
      <v-avatar
        size="28"
        class="mr-2"
      >
        <span v-if="main.flag_emoji">
          {{ main.flag_emoji }}
        </span>
      </v-avatar>
    </template>
    <template #details>
      <HeaderChip
        :count="main.actors_count"
        collection_name="actor"
        class="ml-2"
        horizontal
      />
    </template>
  </HeaderCommon>
</template>

<style scoped>

</style>