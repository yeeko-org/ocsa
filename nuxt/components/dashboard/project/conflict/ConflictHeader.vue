<script setup>

import HeaderCommon from "~/components/dashboard/common/generic/HeaderCommon.vue";
import HeaderChip from "~/components/dashboard/common/utils/HeaderChip.vue";
import ProjectMiniList from "~/components/dashboard/project/ProjectMiniList.vue";

const props = defineProps({
  main: Object,
  collection_data: Object,
})

const mentions = computed(() => {
  return props.main.projects.map(project => {
    return {project_full: project}
  })
})

</script>

<template>

  <HeaderCommon
    :main="main"
    :collection_data="collection_data"
  >
    <template #details>
      <HeaderChip
        :count="main.projects.length"
        collection_name="project"
        class="ml-2"
        horizontal
      />
      <ProjectMiniList
        :mentions="mentions"
      />
    </template>
  </HeaderCommon>
</template>

<style scoped>

</style>