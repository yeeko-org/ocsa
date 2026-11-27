<script setup>
import PanelList from "~/components/dashboard/common/main/PanelList.vue";
import {useMainStore} from "~/store/index.js";
import {storeToRefs} from "pinia";
const mainStore = useMainStore()
const { schemas } = storeToRefs(mainStore)

const props = defineProps({
  full_main: {
    type: Object,
    required: true,
  },
})

const note_collection = computed(() => {
  return schemas.value.collections_dict['note']
})

</script>

<template>
  <v-card class="mb-4 pa-3">
    Nota en la que se menciona:
    <PanelList
      v-if="full_main.note"
      :results="[full_main.note]"
      :collection_data="note_collection"
    />
  </v-card>
</template>

<style scoped>

</style>