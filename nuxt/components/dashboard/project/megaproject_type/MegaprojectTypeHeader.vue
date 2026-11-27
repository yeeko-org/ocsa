<script setup>
import HeaderChip from '~/components/dashboard/common/utils/HeaderChip.vue'

import ExtractivismIcons from "~/components/dashboard/project/ExtractivismIcons.vue";
import HeaderCommon from "~/components/dashboard/common/generic/HeaderCommon.vue";

const props = defineProps({
  main: Object,
  collection_data: Object,
})
const megaproject_type = computed(() => {
  return props.main
})


</script>

<template>
  <HeaderCommon
    :main="main"
    :collection_data="collection_data"
  >
    <template #icon>
      <ExtractivismIcons
        :megaproject_type="main"
      />
    </template>
    <template #details>
      <HeaderChip
        :count="megaproject_type.count"
        icon="factory"
        label="proyecto"
        label_plural="proyectos"
        color="purple"
        class="mx-1"
        horizontal
      />
    </template>
  </HeaderCommon>

</template>

<style scoped>

</style>