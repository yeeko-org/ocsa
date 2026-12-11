<script setup>

import PanelCommon from "~/components/dashboard/common/main/PanelCommon.vue";

import { useDynamicComponent } from "~/composables/useDynamicComponent.js";

const props = defineProps({
  results: Array,
  collection_data: Object,
  sel: Object,
  parent: String,
  is_simple: Boolean,
  main_action: String,
})

const open_panels = ref([])

const emits = defineEmits(['select-item'])

const header_component = useDynamicComponent(props.collection_data, 'Header')
const sheet_component = useDynamicComponent(props.collection_data, 'Sheet')

function addItem({res, is_new}) {
  // console.log("addItem", res, is_new)
  const elem_id = res.id ? 'id' : 'key_name'
  if (is_new)
    props.results.unshift(res)
  else {
    const index = props.results.findIndex(
      result => result[elem_id] === res[elem_id])
    props.results[index] = {...props.results[index], ...res}
  }
}

function deleteItem(elem_id) {
  // console.log("deleteItem", res)
  open_panels.value = []
  const index = props.results.findIndex(
      result => result[props.collection_data.pk] === elem_id)
  props.results.splice(index, 1)
}

const elem_id = computed(() => props.collection_data.pk)

// function saveItem() {
//   emits('save-item')
// }

</script>

<template>
  <v-expansion-panels
    multiple
    v-model="open_panels"
  >
    <PanelCommon
      v-for="elem in results"
      :key="elem[elem_id]"
      :collection_data="collection_data"
      :main="elem"
      :sel="sel"
      :main_action="main_action"
      @item-saved="addItem"
      @item-deleted="deleteItem"
      @select-item="emits('select-item', $event)"
    >
      <template
        #header="{openMain}"
        v-if="header_component"
      >
        <component
          :is="header_component"
          :main="elem"
          :collection_data="collection_data"
          @open-panel="openMain"
          :parent="parent"
          :is_simple="is_simple"
        />
      </template>
      <template
        v-if="sheet_component"
        #sheet="{ full_main }"
      >
        <component
          :is="sheet_component"
          :full_main="full_main"
          :collection_data="collection_data"
        />
      </template>
    </PanelCommon>
  </v-expansion-panels>
</template>

<style scoped>

</style>