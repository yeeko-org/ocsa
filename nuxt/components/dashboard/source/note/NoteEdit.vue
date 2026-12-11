<script setup>
import SelectGroup from "~/components/dashboard/common/select/SelectGroup.vue";
import SelectDate from "~/components/dashboard/common/select/SelectDate.vue";
import UserSelect from "~/components/dashboard/custom_filters/UserSelect.vue";
import SelectSubtype from "~/components/dashboard/common/select/SelectSubtype.vue";
const props = defineProps({
  col_order: {
    type: Number,
    default: 5,
  }
})
const full_main = defineModel({type: Object, required: true})
const emits = defineEmits(['item-saved'])

</script>

<template>
<!--  <div class="d-flex" style="width: 100%;">-->
<!--    <SelectGroup-->
<!--      v-model="full_main"-->
<!--      filter_group_name="source_types"-->
<!--      :width="160"-->
<!--    />-->
  <v-col
    cols="12"
    md="7"
    class="d-flex pa-0"
    :order="col_order"
  >
    <v-textarea
      v-model="full_main.subtitle"
      label="Subtítulo"
      variant="outlined"
      rows="1"
      max-rows="3"
      auto-grow
      hide-details
    >
    </v-textarea>
  </v-col>
  <v-col
    cols="12"
    md="5"
    class="d-flex pa-0"
    :order="col_order"
  >
    <v-text-field
      v-model="full_main.link"
      label="Enlace a la nota"
      variant="outlined"
      class="mr-2"
      hide-details
      style="width: 600px;"
    >
      <template #append v-if="full_main.link">
        <v-btn
          color="accent"
          variant="outlined"
          icon="open_in_new"
          :href="full_main.link"
          target="_blank"
          v-tooltip:bottom="'Abrir enlace'"
        ></v-btn>
      </template>
    </v-text-field>
  </v-col>
  <v-col
    cols="12"
    class="d-flex pa-0"
    :order="col_order"
  >
    <SelectSubtype
      filter_collection_name="source"
      main_collection_name="note"
      v-model="full_main"
      field="source"
      :width="160"
    />

    <SelectDate
      :init_date="full_main.date"
      @update-date="full_main.date = $event"
    />
    <v-text-field
      v-model="full_main.author"
      label="Autor"
      variant="outlined"
      style="width: 240px;"
      class="ml-2"
    >
    </v-text-field>
    <v-text-field
      v-model="full_main.section"
      label="Sección"
      variant="outlined"
      class="ml-2"
      style="max-width: 200px;"
    >
    </v-text-field>
    <v-text-field
      v-model="full_main.pages"
      label="Páginas"
      variant="outlined"
      class="ml-2"
      style="max-width: 80px;"
    >
    </v-text-field>
  </v-col>
  <v-col
    cols="12"
    class="d-flex pa-0"
    :order="col_order"
  >
    <v-text-field
      v-model="full_main.capture_date"
      label="Fecha de captura"
      variant="plain"
      readonly
      class="ml-3"
      style="width: 100px;"
    >
    </v-text-field>
    <UserSelect
      :final_filters="full_main"
      field="editors"
      label="Editores"
      readonly
      multiple
      chips
    />
    <UserSelect
      :final_filters="full_main"
      field="reviewers"
      label="Revisores"
      class="ml-3"
      color="secondary"
      readonly
      multiple
      chips
    />
  </v-col>

</template>

<style scoped>

</style>