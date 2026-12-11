<script setup>
import { getElement } from "~/composables/save_elements.js";
import EditCommon from "~/components/dashboard/common/generic/EditCommon.vue";
import { patchElement } from "~/composables/save_elements.js";
import {
  useDynamicComponent, declaredProps,
} from "~/composables/useDynamicComponent.js";

const props = defineProps({
  main: Object,
  collection_data: {
    type: Object,
    required: true,
  },
  sel: Object,
  main_action: {
    type: String,
    default: 'checkbox',
  },
})

const full_main = ref(null)

const edit_component = useDynamicComponent(props.collection_data, 'Edit')
const edit_simple_component = useDynamicComponent(
  props.collection_data, 'EditSimple')

const edit_props = computed(() => declaredProps(
  edit_component.value, {collection_data: props.collection_data}))

const emits = defineEmits([
    'finish-open', 'item-saved', 'item-deleted', 'select-item'])
const opening = ref(false)

const openMain = () => {
  opening.value = true
  // const group = props.group
  // const real_group = group.parent ? `catalogs/${group.key}` : group.key
  const level = props.collection_data.level
  // console.log('level', level)
  if (level === 'category_group'){
    emits('finish-open')
    full_main.value = props.main
    opening.value = false
    return
  }
  const elem_id = props.collection_data.pk
  getElement(props.collection_data, props.main[elem_id]).then((res) => {
    full_main.value = res
    emits('finish-open')
    opening.value = false
  })
}

const background_color = computed(() => {
  const coll = props.collection_data
  if (!coll)
    return 'secondary-lighten-5'
  const base_color = coll.color ||
    (coll.parent ? (coll.parent.color || 'blue-grey') : 'blue-grey')
  return `${base_color}-lighten-5`
})

const is_group = computed(() =>
  props.collection_data.level === 'category_group')

const saveOrder = (val) => {
  // console.log('saveOrder', val)
  // console.log('val', props.main.order)

  if (!val) return
  const params = {order: props.main.order}

  patchElement(props.collection_data, props.main.id, params).then((res) => {
    // want_edit_comment.value = false
    console.log('order saved', res)
  })
}


</script>

<template>
  <v-expansion-panel class="d-flex">
    <v-sheet
      :color="background_color"
      class="d-flex align-start flex-shrink-0 justify-center"
    >
      <v-card
        v-if="is_group"
        variant="plain"
        color="grey-darken-1"
        class="mt-0 px-0 pt-2 pb-1 text-center"
        width="44"
      >
        <div class="text-body-small">Orden:</div>
        <div>{{main.order}}</div>
      </v-card>
      <v-card
        v-else-if="main_action === 'order'"
        variant="outlined"
        color="grey-darken-1"
        class="mt-2 px-0 pt-2 pb-1"
        width="44"
      >
        <v-text-field
          v-model="main.order"
          density="compact"
          label="Orden"
          variant="plain"
          hide-details
          width="42"
          class="px-1"
          @update:model-value="saveOrder"
        ></v-text-field>
      </v-card>
      <v-checkbox
        v-else-if="sel && main_action === 'checkbox'"
        v-model="sel.selected_elems"
        :value="main[collection_data.pk]"
        _density="comfortable"
        hide-details
        class="pt-1 pl-1"
      />
      <v-btn
        v-else-if="main_action === 'click'"
        class="mt-3 ml-1"
        icon
        variant="outlined"
        size="small"
        @click="emits('select-item', main)"
      >
        <v-icon
          size="large"
        >ads_click</v-icon>
      </v-btn>
      <div v-else style="width: 40px;">

      </div>
    </v-sheet>

    <v-sheet
      class="flex-grow-1"
      :color="background_color"
    >
      <slot name="header" :main="main" :openMain="openMain">
        <v-expansion-panel-title>
          Cargando detalles...
        </v-expansion-panel-title>
      </slot>
      <v-expansion-panel-text
        v-if="full_main && !opening"
        class="ml-n16 mr-n6"
        :color="background_color"
      >
        <v-sheet
          :color="background_color"
          class="mt-n2 mb-n4 pa-3"
        >
          <component
            v-if="edit_simple_component"
            :is="edit_simple_component"
            v-model="full_main"
          />

          <EditCommon
            v-else
            v-model="full_main"
            :collection_data="collection_data"
            can_delete
            @itemSaved="emits('item-saved', $event)"
            @itemDeleted="emits('item-deleted', $event)"
          >
            <template #edit>
              <component
                v-if="edit_component"
                :is="edit_component"
                v-model="full_main"
                v-bind="edit_props"
                @itemSaved="emits('item-saved', $event)"
              />
            </template>
          </EditCommon>
          <slot
            name="sheet"
            :full_main="full_main"
          >
            Sheet genérico 3
          </slot>
        </v-sheet>
      </v-expansion-panel-text>
    </v-sheet>
  </v-expansion-panel>
</template>

<style scoped>

</style>