<script setup>

import StatusDetail from "~/components/dashboard/status/StatusDetail.vue";
import Comments from "~/components/dashboard/common/utils/Comments.vue";
import SelectGroup from "~/components/dashboard/common/select/SelectGroup.vue";
import { patchElement } from "~/composables/save_elements.js";

const props = defineProps({
  final_collection_data: Object,
})
const full_main = defineModel({type: Object, required: true})

const rules = ref({
  required: value => !!value || "Campo requerido",
  defined: value => value !== undefined || "Debes seleccionar una opción",
})

function openLink(type) {
  if (type === 'icon')
    window.open('https://fonts.google.com/icons', '_blank')
    // window.open('https://material.io/resources/icons/?style=baseline', '_blank')
  else if (type === 'color')
    window.open('https://vuetifyjs.com/en/styles/colors/#material-colors', '_blank')
}

const loading_edition = ref(false)

const levels = ['group', 'type', 'subtype']

// The picker of the entry's parent level in its filter group. A many-to-many
// parent (MegaprojectType) has its own editor, so it gets none here.
const parent_picker = computed(() => {
  const coll = props.final_collection_data
  const fg = coll.filter_group
  if (!fg)
    return null
  const short_level = coll.level.replace('category_', '')
  const upper_names = levels.slice(0, levels.indexOf(short_level))
    .map(level => fg[`category_${level}`])
    .filter(Boolean)
  const parent_name = upper_names.at(-1)
  if (!parent_name)
    return null
  const field = coll.fields.find(f => f.related_snake_name === parent_name)
  if (!field || field.relation_type === 'many_to_many')
    return null
  return {
    filter_group_name: fg.key_name,
    forced_level: short_level,
    field: field.name,
    required: !field.null,
    // SelectGroup renders one select per level above the entry.
    has_two_selects: upper_names.length > 1,
  }
})

const emits = defineEmits(['update-status', 'update-comments'])

function saveStatus(new_status, group) {
  if (!full_main.value.id)
    return

  loading_edition.value = true
  let params = {[group.field_name]: new_status}
  patchElement(props.final_collection_data, full_main.value.id, params)
    .then((res)=>{
      emits('update-status', {group, new_status, res})
      setTimeout(() => {
        loading_edition.value = false
      }, 800)
    })

}

</script>

<template>
  <v-card-text
    class="d-flex flex-wrap"
  >
    <!-- Orders leave gaps on purpose (1 name row, 2 alternative names,
      3 parent, 4 icon/color; description 7, help text 9): a {Model}Edit
      column defaults to col_order 5, but can set its own order to land
      anywhere among these. -->
    <v-row>
      <v-col
        cols="12"
        class="d-flex pa-0"
        order="1"
      >
        <v-text-field
          v-if="final_collection_data.has.order"
          v-model="full_main.order"
          label="Orden"
          type="number"
          variant="outlined"
          class="mr-2"
          style="max-width: 70px;"
        >
        </v-text-field>
        <v-text-field
          v-if="final_collection_data.name_field"
          v-model="full_main[final_collection_data.name_field]"
          label="Nombre/Título"
          class="mr-2"
          variant="outlined"
          style="width: 300px;"
          :rules="[rules.required]"
        />
        <v-spacer></v-spacer>
        <template v-if="final_collection_data.status_groups">
          <StatusDetail
            v-for="status_group in final_collection_data.status_groups"
            :key="status_group.name"
            v-model="full_main"
            :collection="status_group"
            :readonly="!status_group.is_editable"
            style="max-width: 300px;"
            density="default"
            class="mr-1"
            :loading="loading_edition"
            @change-status="saveStatus($event, status_group)"
          />
        </template>
        <Comments
          v-if="final_collection_data.has.comments"
          :main="full_main"
          :final_collection_data="final_collection_data"
          @update-comments="emits('update-comments', $event)"
        />
      </v-col>
      <v-col
        v-if="final_collection_data.has.alternative_names"
        cols="12"
        md="6"
        class="pa-0"
        order="2"
      >
        <v-text-field
          v-model="full_main.alternative_names"
          label="Nombres alternativos"
          hint="Separados por coma; entran en la búsqueda"
          persistent-hint
          variant="outlined"
          class="mb-2"
        />
      </v-col>
      <v-col
        v-if="parent_picker"
        cols="6"
        :md="parent_picker.has_two_selects ? 6 : 4"
        class="d-flex flex-wrap pa-0"
        order="3"
      >
        <SelectGroup
          v-model="full_main"
          :filter_group_name="parent_picker.filter_group_name"
          :main_collection="final_collection_data"
          :field="parent_picker.field"
          :forced_level="parent_picker.forced_level"
          :required="parent_picker.required"
          is_fluid
        />
      </v-col>
      <v-col
        v-if="final_collection_data.has.icon"
        cols="4"
        md="3"
        class="pa-0"
        order="4"
      >
        <v-text-field
          v-model="full_main.icon"
          label="Ícono (material icons)"
          variant="outlined"
          :rules="[rules.required]"
        >
          <template v-slot:append>
            <v-icon
              @click="openLink('icon')"
              class="ml-n2"
            >open_in_new</v-icon>
          </template>
        </v-text-field>
      </v-col>
      <v-col
        v-if="final_collection_data.has.color"
        cols="4"
        md="3"
        class="pa-0"
        order="4"
      >
        <v-text-field
          v-model="full_main.color"
          label="Color"
          variant="outlined"
          :rules="[rules.required]"
        >
          <template v-slot:append>
            <v-icon
              @click="openLink('color')"
              class="ml-n2"
            >open_in_new</v-icon>
          </template>
        </v-text-field>
      </v-col>
      <slot name="edit">
        EDICIÓN 2 (REVISAR SI APARECE PORQUE NO ES NORMAL)
      </slot>
      <v-col
        v-if="final_collection_data.has.description
          && final_collection_data.name_field !== 'description'"
        cols="12"
        class="pa-0"
        order="7"
      >
        <v-textarea
          v-model="full_main.description"
          label="Descripción"
          rows="1"
          auto-grow
          variant="outlined"
        ></v-textarea>
      </v-col>
      <v-col
        v-if="final_collection_data.has.help_text"
        cols="12"
        class="pa-0"
        order="9"
      >
        <v-textarea
          v-model="full_main.help_text"
          class="mb-4"
          label="Texto visible de ayuda"
          variant="outlined"
          rows="2"
          auto-grow
          hint="Aparecerá una 'alerta' cuando se seleccione esta categoría"
          persistent-hint
          _hide-details
        >
        </v-textarea>
      </v-col>
    </v-row>
  </v-card-text>
</template>

<style scoped>

</style>