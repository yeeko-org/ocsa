<script setup>

import ToolbarCommon from "~/components/dashboard/capture/ToolbarCommon.vue";
import CardCommon from "~/components/dashboard/common/generic/CardCommon.vue";
import DisplayGroup from "~/components/dashboard/common/select/DisplayGroup.vue";

const props = defineProps({
  parent_id: Number,
  note_id: Number,
})
// const mention = defineModel({type: Object, required: true})
const participants = defineModel({type: Array, required: true})

const mainToolbarRef = ref(null)

// Only a participant's own detail brings its involvements; in a mention
// the second column would stay empty.
const with_involvements = computed(() =>
  participants.value.some(item => item.involvements))

// Provided by NoteSheet; outside a note there is no precapture to show.
const note_open_editor = inject('note-open-editor', computed(() => false))

const emits = defineEmits([
  'selected-item', 'search-item', 'edited-item', 'discard-participant'])
defineExpose({ resetInitialData, validate })

function resetInitialData(){
  if (mainToolbarRef.value)
    mainToolbarRef.value.resetInitialData()
}

// The AI's free text helps whoever validates; it is never captured. A
// pending pre item carries it itself, an accepted one in its `pre_data`.
function aiText(item){
  if (!note_open_editor.value || item.discarded === true)
    return ''
  if (item.id)
    return item.pre_data?.interest_text || ''
  return item.path ? item.interest_text || '' : ''
}

function validate(){
  if (mainToolbarRef.value)
    return mainToolbarRef.value.validateAllForms()
  return true
}

</script>

<template>
  <ToolbarCommon
    ref="mainToolbarRef"
    v-model="participants"
    :parent_id="parent_id"
    :note_id="note_id"
    filter_group_name="participant_types"
    child_relation_name="participant"
    :two_columns="with_involvements"
    color="blue"
    special_multiple
    emit_add
    required_full_category
    vertical_actions
    hide_pre_buttons
    @add-item="emits('search-item', $event)"
    required
  >
    <template #rows_init="{ item, index }">
      <CardCommon
        :full_main="item.actor_full"
        @edited-item="emits('edited-item', [item, $event])"
        indirect_get
        :init_filters="!item.id && item.path
          ? {
            q: item.actor_full.name,
            participant_group: item.participant_group,
          }
          : {}"
        :note_id="note_id"
        :disabled_discard_buttons="!parent_id"
        collection_name="actor"
        @selected-item="emits('selected-item', [item, index, $event])"
        @discard-item="emits('discard-participant', [item, index])"
      />
    </template>
    <template #rows="{ item }">
      <div
        v-if="aiText(item)"
        class="d-flex align-start ga-1 text-body-small text-medium-emphasis"
      >
        <v-icon icon="wand_shine" size="small" class="mt-n1"/>

        <span>
          <span class="font-weight-bold">Descripción IA:</span>
          {{ aiText(item) }}
        </span>
      </div>
    </template>
    <template #second-column="{ item, second_index }">
      <ToolbarCommon
        v-if="participants[second_index].involvements"
        v-model="participants[second_index].involvements"
        main_collection_name="event"
        filter_group_name="involved_roles"
        child_relation_name="involved"
        second_level
        :parent_id="item.id"
        :note_id="note_id"
        required_full_category
        color="blue"
        required
        vertical_actions
      >
        <template #rows_init="{ item }">
          <v-card
            v-if="item.event_full"
            variant="tonal"
            color="lime"
            class="d-flex flex-column align-start px-2 py-1"
          >
            <div class="d-flex align-center mb-2">

              <span class="text-black font-weight-bold mr-4">
                Evento:
              </span>
              <DisplayGroup
                filter_group_name="event_types"
                :main_object="item.event_full"
              />
            </div>
            <div class="text-body-small text-grey-darken-2">
              {{item.event_full.description}}
            </div>
          </v-card>

        </template>
      </ToolbarCommon>
    </template>
  </ToolbarCommon>
</template>

<style scoped>

</style>