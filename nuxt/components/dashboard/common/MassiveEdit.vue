<script setup>

import StatusDetail from "~/components/dashboard/status/StatusDetail.vue";
import SelectGroup from "~/components/dashboard/common/select/SelectGroup.vue";
import { saveElement } from "~/composables/save_elements.js";

import {useMainStore} from "~/store/index.js";
import {storeToRefs} from 'pinia'
import SelectSubtype from "~/components/dashboard/common/select/SelectSubtype.vue";
import CardCommon from "~/components/dashboard/common/generic/CardCommon.vue";
const mainStore = useMainStore()
const { schemas } = storeToRefs(mainStore)

const props = defineProps({
  collection_data: Object,
  collection_name: String,
  ids_to_edit: Array,
})
const full_main = defineModel({type: Object, required: true})

const active_fields = ref([])
const saving = ref(false)
const emits = defineEmits(['massive-finish'])

const final_collection_data = computed(() => {
  if (props.collection_data)
    return props.collection_data
  return schemas.value.collections_dict[props.collection_name]
})

const visible_filters = computed(() => {
  return final_collection_data.value.collection_filters.filter(
    coll => active_fields.value.includes(coll.name))
})

const extra_fields = computed(() => {
  return final_collection_data.value.extra_massive_edit_fields || []
})

const available_fields = computed(() => {
  const coll = final_collection_data.value
  let massive_fields = coll.collection_filters.filter(f=>
      !f.is_custom && f.can_massive_edit !== false)
  // coll.extra_massive_edit_fields || []
  // const extra_fields = coll.extra_massive_edit_fields || []
  extra_fields.value.forEach(ef => {
    const full_field = coll.fields.find(f => f.name === ef)
    if (full_field)
      massive_fields.push(full_field)
  })
  return massive_fields
})

// The confirmation names each field as its chip does.
const fieldLabel = field => field.short_name || field.name

const all_levels = [
    'category_group',
    'category_type',
    'category_subtype',
]

function filterModels(filter_box) {
  return all_levels.reduce((acc, level) => {
    if (filter_box[level])
      acc.push(filter_box[level])
    return acc
  }, [])
}

const merged_params = computed(() => {
  let params = {}
  visible_filters.value.forEach(filter_box => {
    const models = filterModels(filter_box)
    final_collection_data.value.fields.forEach(field => {
      if (!field.related_snake_name || field.relation_type === 'one_to_many')
        return
      if (models.includes(field.related_snake_name))
        params[field.name] = full_main.value[field.name]
    })
  })
  active_fields.value.forEach(field_name => {
    if (extra_fields.value.includes(field_name))
      params[field_name] = full_main.value[field_name] || null
  })
  visible_filters.value.forEach(filter_box => {
    if (filter_box.is_status)
      params[filter_box.field_name] = full_main.value[filter_box.field_name]
  })

  return params
})

// The API replaces many-to-many values on every record instead of adding
// to them, so the user has to see which fields will lose their content.
const replaced_fields = computed(() => {
  const fields = final_collection_data.value.fields
  const is_m2m = field => field?.relation_type === 'many_to_many'
  const has_value = field => {
    const value = full_main.value[field.name]
    return Array.isArray(value) ? value.length > 0 : !!value
  }
  const replaced = []
  visible_filters.value.forEach(filter_box => {
    const models = filterModels(filter_box)
    const m2m_fields = fields.filter(field =>
      is_m2m(field) && models.includes(field.related_snake_name))
    if (m2m_fields.length)
      replaced.push({
        label: fieldLabel(filter_box),
        empty: !m2m_fields.some(has_value),
      })
  })
  active_fields.value.forEach(field_name => {
    if (!extra_fields.value.includes(field_name)) return
    const field = fields.find(f => f.name === field_name)
    if (is_m2m(field))
      replaced.push({label: fieldLabel(field), empty: !has_value(field)})
  })
  return replaced
})

const records_text = computed(() => {
  const count = props.ids_to_edit?.length || 0
  return `Se editarán ${count} ${count === 1 ? 'registro' : 'registros'}`
})

const confirm_visible = ref(false)

function requestSave() {
  if (replaced_fields.value.length)
    confirm_visible.value = true
  else
    sendMassiveEdit()
}

async function confirmSave() {
  await sendMassiveEdit()
  confirm_visible.value = false
}

const full_related = ref({})

function selectItem(field, item) {
  // console.log("selectItem", field, item)
  full_main.value[field.name] = item.id
  full_related.value[field.name] = item
}

function sendMassiveEdit() {
  saving.value = true
  const final_params = {...merged_params.value, elems_ids: props.ids_to_edit}
  // console.log("final_params", final_params)
  return saveElement(final_collection_data.value, final_params).then((res) => {
    // console.log("res", res)
    saving.value = false
    active_fields.value = []
    emits('massive-finish')
  })
}

</script>

<template>
  <v-card class="mb-3 pa-3" elevation="5">
    <span
      class="mr-2 text-title-medium"
    >Selecciona los campos a editar masivamente:</span>
    <v-chip-group
      v-model="active_fields"
      class="mr-2"
      multiple
      color="accent"
      direction="vertical"
    >
      <div
        v-for="field in available_fields"
        :key="field.name"
        class="d-flex align-center mt-2"
      >
        <div style="width: 300px">
          <v-chip
            :value="field.name"
            filter
            variant="tonal"
            width="300"
            class="mb-4"

          >
            {{ fieldLabel(field) }}
          </v-chip>
        </div>
        <template
          v-if="active_fields.includes(field.name)"
        >
          <StatusDetail
            v-if="field.is_status"
            v-model="full_main"
            :collection="field"
            clearable
            hide-details
            style="max-width: 320px; min-width: 200px;"
            class="pr-3 pl-0 py-1"
          />
          <div
            v-else-if="field.key_name"
            class="pr-3 pl-0 py-1 d-flex"
          >
            <SelectGroup
              v-if="field.category_type"
              v-model="full_main"
              :filter_group_name="field.key_name"
              :category_group_value="field.category_group_value"
              :forced_level="field.forced_level || 'other'"
            />
            <SelectSubtype
              v-else
              v-model="full_main"
              :filter_collection_name="field.category_subtype"
              :main_collection="final_collection_data"
            />
          </div>
          <CardCommon
            v-else-if="field.related_snake_name"
            :collection_name="field.related_snake_name"
            :full_main="full_related[field.name]"
            class="my-2"
            indirect_get
            @selected-item="selectItem(field, $event)"
          />
          <h5 v-else>{{field.title || field.name}}</h5>
        </template>
      </div>
    </v-chip-group>
    <v-card-actions>
      <v-btn
        color="accent"
        variant="elevated"
        :loading="saving"
        @click="requestSave"
      >
        Guardar cambios
      </v-btn>
    </v-card-actions>
    <v-dialog
      v-model="confirm_visible"
      max-width="500"
    >
      <v-card>
        <v-card-title>
          ¿Confirmas la edición masiva?
        </v-card-title>
        <v-card-subtitle>
          {{ records_text }}
        </v-card-subtitle>
        <v-card-text>
          <v-alert
            type="warning"
            variant="tonal"
          >
            <div class="font-weight-bold mb-1">
              Se reemplazará lo que ya tiene cada registro en:
            </div>
            <ul class="ml-4">
              <li
                v-for="item in replaced_fields"
                :key="item.label"
              >
                {{ item.label }}{{ item.empty ? ': quedará vacío' : '' }}
              </li>
            </ul>
          </v-alert>
        </v-card-text>
        <v-card-actions>
          <v-btn
            color="accent"
            variant="outlined"
            @click="confirm_visible = false"
          >
            Cancelar
          </v-btn>
          <v-spacer></v-spacer>
          <v-btn
            color="accent"
            variant="elevated"
            :loading="saving"
            @click="confirmSave"
          >
            Sí, reemplazar
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-card>
</template>

<style scoped>

</style>