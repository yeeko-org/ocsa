  <script setup>

import DisplacementToolbar from "~/components/dashboard/df/DisplacementToolbar.vue";
import ToolbarCommon from "~/components/dashboard/capture/ToolbarCommon.vue";
import DescriptionIcon from "~/components/dashboard/common/utils/DescriptionIcon.vue";

const impacts = defineModel({type: Array, required: true})
const props = defineProps({
  parent_id: Number,
  note_id: Number,
})
const mainRef = ref(null)
defineExpose({ validate })

function validate(){
  if (mainRef.value)
    return mainRef.value.validateAllForms()
  return true
}
</script>

<template>
  <ToolbarCommon
    v-model="impacts"
    ref="mainRef"
    filter_group_name="impact_types"
    child_relation_name="impact"
    required
    partial_save
    required_field="impact_type"
    :parent_id="parent_id"
    :note_id="note_id"
    :additional_fields="{'displacements': []}"
  >
    <template #rows="{ item, index }">
      <v-switch
        v-model="item.is_potential"
        label="Se trata de una afectación potencial"
        class="ml-4"
        color="accent"
        hide-details
        append-icon="tips_and_updates"
      />
      <div class="d-flex align-start">
        <v-textarea
          v-model="item.description"
          label="Descripción de la afectación"
          variant="outlined"
          density="compact"
          hide-details
          rows="1"
          auto-grow
          style="max-width: 600px;"
        ></v-textarea>
        <DescriptionIcon
          :description="item.description"
          icon_size="large"
        />
      </div>
      <DisplacementToolbar
        v-if="impacts[index].displacements"
        v-model="impacts[index].displacements"
        :impact_type="impacts[index].impact_type"
        :parent_id="item.id"
        main_collection_name="impact"
        second_level
        class="px-0"
      />
    </template>
  </ToolbarCommon>
</template>

<style scoped>

</style>