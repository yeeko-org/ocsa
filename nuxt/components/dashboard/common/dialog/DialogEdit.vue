<script setup>

import EditCommon from "~/components/dashboard/common/generic/EditCommon.vue"
import MassiveEdit from "~/components/dashboard/common/MassiveEdit.vue"
import PanelList from "~/components/dashboard/common/main/PanelList.vue"
import {
  useDynamicComponent, declaredProps,
} from "~/composables/useDynamicComponent.js"

const props = defineProps({
  collection_data: {type: Object, required: true},
  edit_type: {
    type: Object,
    default: () => ({key: 'edit', title: null, btn: 'Guardar'}),
  },
  selected_results: {type: Array, default: () => []},
  ids_to_edit: {type: Array, default: () => []},
  show_sheet: {type: Boolean, default: false},
  // {current, total} while merges run; null otherwise.
  merge_progress: {type: Object, default: null},
  merge_error: {type: String, default: null},
})

const full_main = defineModel({type: Object, default: null})
const is_open = defineModel('open', {type: Boolean, default: false})

const emits = defineEmits([
  'close-dialog', 'item-saved', 'merge-items', 'massive-finish'])

const editCommonRef = ref(null)

const title = computed(() => {
  if (props.edit_type.title) return props.edit_type.title
  return full_main.value?.id
    ? `Editar ${props.collection_data.name}`
    : `Agregar ${props.collection_data.name}`
})

const edit_component = useDynamicComponent(props.collection_data, 'Edit')
const sheet_component = props.show_sheet
  ? useDynamicComponent(props.collection_data, 'Sheet')
  : null

const edit_props = computed(() => declaredProps(
  edit_component.value, {collection_data: props.collection_data}))

function closeDialog() {
  is_open.value = false
  emits('close-dialog')
}

function finishSave(snackbar_msg) {
  editCommonRef.value?.finishSave(snackbar_msg)
}

function stopSaving() {
  editCommonRef.value?.stopSaving()
}

defineExpose({finishSave, stopSaving})

</script>

<template>
  <v-dialog
    v-model="is_open"
    max-width="1200"
    :persistent="!!merge_progress"
  >
    <v-card v-if="full_main">
      <v-card-title class="text-headline-small d-flex">
        {{ title }}
        <v-spacer></v-spacer>
        <v-btn
          icon="close"
          variant="text"
          :disabled="!!merge_progress"
          @click="closeDialog"
        ></v-btn>
      </v-card-title>
      <div v-if="merge_progress" class="px-4 pb-2">
        <v-progress-linear indeterminate color="accent" rounded/>
        <div class="text-body-small text-grey-darken-1 mt-1">
          Fusionando registro {{ merge_progress.current }}
          de {{ merge_progress.total }}…
        </div>
      </div>
      <v-alert
        v-if="merge_error"
        type="error"
        variant="outlined"
        class="mx-4 mb-2"
      >
        {{ merge_error }}
      </v-alert>
      <v-card-text class="py-0 px-2">
        <MassiveEdit
          v-if="edit_type.key === 'massive_edit'"
          v-model="full_main"
          :collection_data="collection_data"
          :ids_to_edit="ids_to_edit"
          @massive-finish="emits('massive-finish')"
        />
        <EditCommon
          v-else
          v-model="full_main"
          :collection_data="collection_data"
          :edit_type="edit_type"
          in_dialog
          ref="editCommonRef"
          @item-saved="emits('item-saved', $event)"
          @merge-items="emits('merge-items', $event)"
        >
          <template #edit v-if="edit_component">
            <component
              :is="edit_component"
              v-model="full_main"
              v-bind="edit_props"
            />
          </template>
        </EditCommon>
        <template v-if="edit_type.key !== 'edit' && selected_results.length">
          <v-divider></v-divider>
          <PanelList
            :results="selected_results"
            :collection_data="collection_data"
          />
        </template>
        <component
          v-if="show_sheet && sheet_component"
          :is="sheet_component"
          :full_main="full_main"
          :collection_data="collection_data"
        />
      </v-card-text>
    </v-card>
  </v-dialog>
</template>

<style scoped>

</style>