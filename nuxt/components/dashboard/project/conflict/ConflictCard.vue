<script setup>

const props = defineProps({
  full_main: Object,
  in_map: Boolean,
  title: String,
})


</script>
<template>
  <div class="">
    <div v-if="title" class="text-body-medium text-grey-darken-2 mr-2">
      {{ title }}:
    </div>
    <div class="d-flex align-center">
      <v-icon
        color="pink"
        class="mr-2"
      >
        local_fire_department
      </v-icon>
      <div class="text-title-medium">
        {{ full_main.name }}
      </div>
    </div>
  </div>
</template>

<style scoped>

</style>