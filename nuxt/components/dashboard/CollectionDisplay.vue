<script setup>
import {useMainStore} from '~/store/index'
const mainStore = useMainStore()
import FiltersList from "~/components/dashboard/common/select/FiltersList.vue";
import PanelsResult from "~/components/dashboard/common/main/PanelsResult.vue";

import {storeToRefs} from "pinia";
import ExportButton from "~/components/dashboard/common/utils/ExportButton.vue";
import _debounce from "lodash/debounce.js";
import QuestionMark from "~/components/dashboard/common/utils/QuestionMark.vue";
import { filterParams, filterId } from "~/composables/cats.js";


const { current_collection_data } = storeToRefs(mainStore)
const { fetchElements, cancelFetch, exportData } = mainStore

const props = defineProps({
  parent_collection: Object,

  level_name: String,
  filter_group: Object,
  is_mini: Boolean,
  in_sheet: Boolean,
  init_total_count: Number,
  direct_sheet: Boolean,
  main_action: String,
  init_in_edition: Array,
  init_filters: {
    type: Object,
    default: () => ({}),
  },
})

const results = ref([])
const q_value = ref("")
const loading_fetch = ref(false)
const total_count = ref(0)
const available_sorts = ref([
  {
    title: "Más recientes",
    value: "-id"
  },
  {
    title: "Más antiguos",
    value: "id"
  },
])
const final_filters = ref({
  ordering: null,  // '-id',
  page_size: 40,
})
const reverse_fetch = ref(false)
const error_message = ref("")
const loading_export = ref(false)

const temp_reset = ref(false)
const visible_filters = ref([])
const current_filters = ref([])
// const panel_result = useTemplateRef('panel-result')
const childRef = ref(null)
const emits = defineEmits(['select-item'])
defineExpose({ setInitResults, changeInitFilters })

onBeforeMount(() => {
  resetFilters()
})

onMounted(() => {
  initFilters()
})

const collection_data = computed(() => {
  return props.parent_collection || current_collection_data.value
})
const simplified_filters = computed(() =>{
  if (props.is_mini)
    return false
  return current_filters.value.length <= 3
})

const sorted_results = computed(() => {
  if (!props.init_in_edition)
    return results.value
  const in_edition = results.value.filter(
    res => props.init_in_edition.includes(res.id))
  const not_in_edition = results.value.filter(
    res => !props.init_in_edition.includes(res.id))
  return [...in_edition, ...not_in_edition]
})

watch(
  final_filters, (val) => {
    if (!temp_reset.value)
      applyFilters()
    else
      temp_reset.value = false
  },
  {deep: true},
)

watch(
  q_value, (val) => {
    debounceApplyFilters()
  }
)
// const is_category = computed(() =>
//   collection_data.value.level.includes('category'))

const debounceApplyFilters = _debounce(() => {
  applyFilters()
}, 800)

function applyFilters(page=null) {
  if (loading_fetch.value)
    cancelFetch()
  else
    realApplyFilters(page)
}

function realApplyFilters(page=null) {
  if (page === null){
    page = 1
    if (childRef.value)
      childRef.value.resetPage()
  }
  loading_fetch.value = true
  error_message.value = null
  let collection_name = collection_data.value.snake_name
  if (collection_data.value.is_category)
    collection_name = `catalogs/${collection_name}`
  if (props.is_mini)
    collection_name += '_mini'
  results.value = []
  const params = {
    ...props.init_filters,
    ...final_filters.value,
    page: page,
    q: q_value.value,
  }
  fetchElements([collection_name, params]).then(res => {
    if (res.cancelled) {
      reverse_fetch.value = !reverse_fetch.value
      realApplyFilters(page)
      return
    }
    if (res.errors) {
      // console.error("Error fetching data:", res.errors)
      if (res.errors.length > 3000) {
        console.error("Too many errors, resetting filters")
      }
      error_message.value = res.errors
      loading_fetch.value = false
      return
    }
    loading_fetch.value = false
    if (!res.results){
      total_count.value = res.length
      results.value = res
    }
    else{
      total_count.value = res.total
      results.value = res.results
    }
  })
}

function resetFilters() {
  const coll_data = collection_data.value
  // console.log("resetFilters", coll_data)
  if (!coll_data.is_category && !coll_data.cat_params?.init_display)
    temp_reset.value = true
  if (props.direct_sheet)
    temp_reset.value = true
  if (coll_data.cat_params?.init_display)
    temp_reset.value = false
  final_filters.value = {
    ordering: collection_data.value.has.order ? 'order' : null,
    page_size: 40,
  }
  results.value = []
  total_count.value = 0
  loading_fetch.value = false
  visible_filters.value = []
}

function initFilters() {
  // console.log("changeFilters", collection_data.value)
  if (!collection_data.value)
    return

  let collection_filters = collection_data.value.collection_filters
  current_filters.value = collection_filters

  if (props.is_mini) {
    const { q, ...preset } = props.init_filters || {}
    visible_filters.value = current_filters.value.filter(
      f => filterParams(f).some(param => param in preset))
    // Writing final_filters fetches, and an empty dialog waits for a search.
    if (Object.keys(preset).length)
      final_filters.value = {...final_filters.value, ...preset}
  }
  else if (collection_filters.length <= 3)
    visible_filters.value = current_filters.value
  else
    visible_filters.value = current_filters.value.filter(f => !f.hidden)
  // console.log("visible_filters", visible_filters.value)
  if (props.init_filters.q)
    q_value.value = props.init_filters.q

}

// In the search dialog a filter arrives pre-set and visible; hiding its chip
// must drop its value too, or it would keep filtering out of sight.
watch(visible_filters, (now, before) => {
  if (!props.is_mini || !before)
    return
  before.filter(f => !now.includes(f)).forEach(f => {
    filterParams(f).forEach(param => {
      if (final_filters.value[param] != null)
        final_filters.value[param] = null
    })
  })
})

function setInitResults(init_results){
  results.value = init_results
  total_count.value = init_results.length
}

function changeInitFilters(){
  if (!props.init_filters)
    return
  // final_filters.value
  Object.entries(props.init_filters).forEach(([key, value]) => {
    temp_reset.value = true
    final_filters.value[key] = value
  })
}

function exportRecords(all_records = false) {
  loading_export.value = true
  const collection_name = collection_data.value.snake_name
  let params = {}
  if (!all_records) {
    params = {
      ...final_filters.value,
      q: q_value.value,
      ...props.init_filters,
    }
  }
  exportData([collection_name, params]).then(res => {
    loading_export.value = false
    if (res.cancelled) {
      return
    }
    // console.log("exported data", res)
  })
}

function addItem() {
  childRef.value.addItem()
  // console.log("addItem in CollectionDisplay")
  // console.log("panel_result", panel_result)
  // const ref_panel_result = panel_result.value
  // console.log("ref_panel_result", ref_panel_result)
  // ref_panel_result.addItem()
}
function selectItem(item) {
  emits('select-item', item)
}


</script>

<template>
  <v-card
    class="pt-3"
    flat
    style="width: 100%;"
  >
    <template v-if="is_mini">
      <v-card-title class="text-headline-small d-flex align-center">
        Busca y elige un {{ collection_data.name }}
        <v-spacer></v-spacer>
        <v-btn
          icon="close"
          variant="text"
          @click="emits('select-item', null)"
        >
        </v-btn>
      </v-card-title>
      <v-card-subtitle class="d-flex align-center">
        Si no encuentras el {{ collection_data.name }}, puedes crear uno nuevo.
        <v-spacer></v-spacer>
      </v-card-subtitle>
    </template>
    <div class="text-title-large">
      <slot name="title">
      </slot>
    </div>
    <v-row class="mx-0" density="compact" v-if="collection_data">
      <v-col cols="12" class="px-0" v-if="!simplified_filters">
        <v-chip-group
          v-model="visible_filters"
          multiple
          column
          color="blue"
        >
          <v-chip
            v-for="filter in current_filters"
            :key="filterId(filter)"
            :label="!filter.is_status"
            :value="filter"
            :disabled="filter.disabled"
            class="mr-1 py-1"
            filter
            variant="tonal"
          >
            {{filter.short_name || filter.name || filter.title}}
          </v-chip>
        </v-chip-group>
      </v-col>
      <FiltersList
        v-if="!simplified_filters"
        v-model="final_filters"
        :visible_filters="visible_filters"
      />
    </v-row>
    <v-row density="compact" class="mt-2">
      <v-col
        cols="12"
        class="d-flex mb-2 mt-0 flex-wrap"
        :order="simplified_filters ? 1 : 'last'"
      >
        <v-text-field
          v-model="q_value"
          :label="`Buscar ${collection_data.plural_name || 'elementos'}`"
          outlined
          density="compact"
          clearable
          base-color="blue"
          color="indigo"
          variant="underlined"
          hide-details
          max-width="300"
          min-width="200"
          append-inner-icon="search"
          @click:append-inner="applyFilters()"
        ></v-text-field>
        <v-select
          v-if="collection_data.available_sorts.length"
          v-model="final_filters.ordering"
          :items="collection_data.available_sorts"
          item-title="title"
          item-value="value"
          label="Ordenar por"
          density="compact"
          variant="underlined"
          hide-details
          class="mx-3"
          style="max-width: 220px; min-width: 130px;"
        ></v-select>
        <v-select
          :items="[10, 40, 100, 200]"
          v-model="final_filters.page_size"
          label="results"
          density="compact"
          variant="underlined"
          style="max-width: 70px; _min-width: 80px;"
          hide-details
        ></v-select>
        <v-spacer></v-spacer>
        <FiltersList
          v-if="simplified_filters && !direct_sheet"
          v-model="final_filters"
          :visible_filters="visible_filters"
        />
<!--        <v-btn-->
<!--          color="accent"-->
<!--          variant="outlined"-->
<!--          text="Mostrar acciones"-->
<!--          class="mr-3"-->
<!--          @click="changeGroupActions"-->
<!--        ></v-btn>-->
        <v-col cols="auto" order="11" class="py-1">
          <v-btn
            v-if="is_mini"
            color="accent"
            @click="addItem"
            class="mr-3"
          >
            <v-icon left>add</v-icon>
            Agregar {{ collection_data.name }}
          </v-btn>
          <ExportButton
            v-if="collection_data.xls_export && !direct_sheet && !is_mini"
            @export-records="exportRecords($event)"
            :loading-export="loading_export"
          />
        </v-col>
        <v-col cols="auto" order="12" class="pl-0 py-0 pr-1" v-if="!is_mini">
          <QuestionMark
            size="small"
            :collection_data="collection_data"
          />
        </v-col>
      </v-col>
    </v-row>
    <v-progress-linear
      v-if="loading_fetch"
      :reverse="reverse_fetch"
      indeterminate
      height="10"
      color="accent"
    ></v-progress-linear>
    <v-alert
      v-if="error_message"
      type="error"
      variant="outlined"
      class="mt-2"
    >
      {{ error_message }}
    </v-alert>
    <PanelsResult
      ref="childRef"
      :results="sorted_results"
      :collection_data="collection_data"
      :final_filters="final_filters"
      :total_count="total_count || init_total_count"
      :is_mini="is_mini"
      :in_sheet="in_sheet"
      :main_action="main_action"
      @update-page-number="applyFilters($event)"
      @select-item="selectItem"
    />
  </v-card>
</template>
