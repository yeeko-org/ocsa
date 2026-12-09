<script setup>
import {useMainStore} from "~/store/index.js";
import {useDashboardStore} from "~/store/dash.js";
import ActiveStatusToggle from "~/components/dashboard/project/active_status/ActiveStatusToggle.vue";
import {
  activeState, formatStatusDate } from "~/composables/project_status.js";

// La pregunta por el estatus del proyecto a partir de esta nota. Es
// opcional: no bloquea terminar ni validar la mención ni la nota.
const mention = defineModel({type: Object, required: true})

// Lo provee NoteSheet: una nota aprobada ya no pregunta.
const note_open_editor = inject('note-open-editor', computed(() => true))

const mainStore = useMainStore()
const { patchSimple } = mainStore
const { showSnackbar } = useDashboardStore()

const project = computed(() => mention.value.project_full)
const is_unset = computed(() => project.value?.is_active == null)
const check = computed(() => mention.value.status_check)
const answered = computed(() => ['same', 'changed'].includes(check.value))
const answered_text = computed(
  () => check.value === 'changed' ? 'cambió' : 'quedó igual')

// Sin id la mención todavía es una propuesta de la IA: no hay dónde
// guardar la respuesta, como en el resto de las barras del editor.
const visible = computed(() => {
  if (!mention.value.id || !project.value?.id) return false
  if (!check.value || check.value === 'prior') return false
  return note_open_editor.value
})

const updated_date = computed(
  () => formatStatusDate(project.value.status_updated_at))
const other_state = computed(() => activeState(!project.value.is_active))

const defining = ref(false)
const saving = ref(false)

async function saveCheck(status_check) {
  const params = {
    status_check, note: mention.value.note, project: mention.value.project}
  const res = await patchSimple(['mention', mention.value.id, params])
  if (res.errors) {
    showSnackbar('No se pudo guardar la respuesta sobre el estatus', 'error')
    return
  }
  mention.value.status_check = status_check
}

async function keepStatus() {
  saving.value = true
  await saveCheck('same')
  saving.value = false
}

async function setActive(is_active) {
  saving.value = true
  const params = {is_active}
  const res = await patchSimple(['project', project.value.id, params])
  if (res.errors) {
    const msg = res.errors.is_active?.[0]
      || 'No se pudo cambiar el estatus del proyecto'
    showSnackbar(msg, 'error')
    saving.value = false
    return
  }
  project.value.is_active = res.is_active
  project.value.status_updated_at = res.status_updated_at
  await saveCheck('changed')
  defining.value = false
  saving.value = false
}

</script>

<template>
  <template v-if="visible">
    <div
      v-if="answered"
      class="text-body-medium text-medium-emphasis mt-2"
    >
      Estatus revisado con esta nota: {{ answered_text }}
    </div>
    <v-alert
      v-else
      type="info"
      variant="tonal"
      density="compact"
      class="mt-2"
    >
      <div class="d-flex align-center flex-wrap ga-2 text-body-medium">
        <template v-if="!is_unset">
          <span>
            <span v-if="updated_date" class="text-medium-emphasis">
              Estatus actualizado el {{ updated_date }}.
            </span>
            ¿Cambia con esta nota?
          </span>
          <v-btn
            size="small"
            variant="outlined"
            :prepend-icon="other_state.icon"
            :disabled="saving"
            @click="setActive(other_state.value)"
          >
            Cambiar a {{ other_state.label }}
          </v-btn>
          <v-btn
            size="small"
            variant="outlined"
            :disabled="saving"
            @click="keepStatus"
          >
            Queda igual
          </v-btn>
        </template>
        <template v-else>
          <span>¿Esta nota permite definir el estatus?</span>
          <ActiveStatusToggle
            v-if="defining"
            :model-value="project.is_active"
            :disabled="saving"
            @update:model-value="setActive"
          />
          <template v-else>
            <v-btn
              size="small"
              variant="outlined"
              @click="defining = true"
            >
              Definir
            </v-btn>
            <v-btn
              size="small"
              variant="outlined"
              :disabled="saving"
              @click="keepStatus"
            >
              Todavía no
            </v-btn>
          </template>
        </template>
      </div>
    </v-alert>
  </template>
</template>
