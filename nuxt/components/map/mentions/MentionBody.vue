<script setup>

import MentionCollectionList from "~/components/map/mentions/MentionCollectionList.vue";

const props = defineProps({
  mention: {
    type: Object,
    required: true,
  },
})

</script>

<template>
  <div
    class="px-1 py-2"
  >
    <MentionCollectionList
      v-if="mention.impacts?.length > 0"
      :objects="mention.impacts"
      node_name="impact_types"
      type_key="impact_type"
      :clickable="false"
    />
    <MentionCollectionList
      v-if="mention.events?.length > 0"
      :objects="mention.events"
      node_name="event_types"
      type_key="event_type"
      :clickable="false"
    />

    <!--
      TODO: Participantes/actores. Pendiente para otra sesión.
      Datos en mention.participants (cada uno con actor_full,
      participant_types, participant_group).
    -->
  </div>
</template>

<style scoped>

</style>