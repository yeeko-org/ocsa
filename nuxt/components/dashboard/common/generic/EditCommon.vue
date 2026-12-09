<script setup>

import {storeToRefs} from "pinia";
import {useMainStore} from "~/store/index.js";
import {useDashboardStore} from "~/store/dash.js";
import {useAuthStore} from "~/store/auth.js";
import EditCommonFields from "~/components/dashboard/common/generic/EditCommonFields.vue";
import AlertInfo from "~/components/dashboard/common/utils/AlertInfo.vue";
import DialogDelete from "~/components/dashboard/common/dialog/DialogDelete.vue";
import { useDeleteWithReport } from "~/composables/delete_with_report.js";

const mainStore = useMainStore()
const dashboardStore = useDashboardStore()
import { saveElement, deleteElement } from "~/composables/save_elements.js";
const { schemas, status_dict } = storeToRefs(mainStore)
const { showSnackbar } = dashboardStore
const { is_staff, is_superuser } = storeToRefs(useAuthStore())

const props = defineProps({
  // full_main: Object,
  collection_data: Object,
  collection_name: String,
  can_delete: Boolean,
  in_dialog: Boolean,
  edit_type: {
    type: Object,
    default: () => ({key: 'edit', title: 'Agregar Registro', btn: 'Guardar'})
  },
})
const full_main = defineModel({type: Object, required: true})

const saving = ref(false)
const editForm = ref(null)
const dialog_delete = ref(false)
const errors = ref(null)
// Un 400 con `detail` (y `reason`) es un mensaje para el editor, no un
// diccionario de errores por campo.
const errors_text = computed(() => {
  const err = errors.value
  if (!err?.detail) return err
  return err.reason ? `${err.detail}: ${err.reason}` : err.detail
})

const {
  report_data: delete_report_data,
  deleting,
  delete_errors,
  tryDelete,
  confirmForceDelete,
  reset: resetDelete,
} = useDeleteWithReport()

function openDeleteDialog() {
  resetDelete()
  errors.value = null
  dialog_delete.value = true
}

const emits = defineEmits([
    'new-item', 'item-deleted', 'item-saved', 'merge-items'])
defineExpose({ finishSave, stopSaving })

const final_collection_data = computed(() => {
  if (props.collection_data)
    return props.collection_data
  return schemas.value.collections_dict[props.collection_name]
})

// The catalogs' permission (IsEditorOrCreateOrRead) leaves an entry whose
// status closes edition to staff, but the merge only asks to delete the
// absorbed ones: a full editor folds entries into it without saving it.
const main_locked = computed(() => {
  if (props.edit_type.key !== 'merge') return false
  if (is_staff.value || is_superuser.value) return false
  if (!final_collection_data.value.is_category) return false
  const status = full_main.value.status_validation
  return status_dict.value.validation?.[status]?.open_editor === false
})

async function saveRecord() {
  errors.value = null
  if (main_locked.value) {
    saving.value = true
    emits('merge-items', full_main.value)
    return
  }
  const { valid } = await editForm.value.validate()
  if (!valid) return
  if (!full_main.value.id && !full_main.value.comments){
    const coll = final_collection_data.value
    if (coll.is_category && coll.has.comments) {
      errors.value = "Cuando creas una categoría, debes añadir un comentario " +
        "para explicar la razón de su creación"
      return
    }
  }
  saving.value = true
  const elem_id = final_collection_data.value.pk
  let is_new = true
  if (elem_id === 'id')
    is_new = !full_main.value.id
  else if (elem_id === 'key_name')
    is_new = full_main.value.is_new === true
  saveElement(final_collection_data.value, full_main.value).then((res) => {
    if (res.errors) {
      errors.value = res.errors
      saving.value = false
      return
    }
    copyServerFields(res)
    if (props.edit_type.key === 'merge')
      emits('merge-items', res)
    else{
      emits('item-saved', {res, is_new})
      // El servidor puede avisar algo que sigue en curso (p. ej. la nota
      // que se trae del enlace en segundo plano).
      finishSave(res.message)
    }
  })
}

// The open record keeps editing after a save, so the fields only the
// server writes (a status date, a derived status) come back from the
// response. Only those: the save response of some collections nests its
// relations differently from the detail the editor was opened with.
function copyServerFields(res) {
  for (const field of final_collection_data.value.fields || []) {
    if (!field.is_editable && field.name in res)
      full_main.value[field.name] = res[field.name]
  }
}

function finishSave(snackbar_msg='Se ha guardado el registro'){
  saving.value = false
  showSnackbar(snackbar_msg)
}

function stopSaving(){
  saving.value = false
}

function updateStatus({group, new_status, res}){
  const new_status_obj = status_dict.value[group.key_name][new_status]
  const msg = `Status de ${group.public_name} actualizado
    a "${new_status_obj.public_name}"`
  finishSave(msg)
  if (!props.in_dialog)
    emits('item-saved', {res, is_new: false})
}

function updateComments(res){
  finishSave('Comentarios guardados correctamente')
  if (!props.in_dialog)
    emits('item-saved', {res, is_new: false})
}

async function deleteRecord() {
  const id_to_delete = full_main.value[props.collection_data.pk]
  if (final_collection_data.value.is_category) {
    deleting.value = true
    const res = await deleteElement(
      final_collection_data.value, id_to_delete)
    deleting.value = false
    if (res.errors) {
      delete_errors.value = res.errors
      return
    }
    dialog_delete.value = false
    emits('item-deleted', id_to_delete)
    return
  }
  const snake = final_collection_data.value.snake_name
  const action = delete_report_data.value
    ? confirmForceDelete : tryDelete
  const res = await action(snake, id_to_delete)
  if (res.success) {
    dialog_delete.value = false
    emits('item-deleted', id_to_delete)
    resetDelete()
  }
}


</script>

<template>
  <v-card class="mb-3 pa-3" elevation="5">
    <v-alert
      v-if="errors"
      type="error"
      dismissible
      elevation="2"
      class="mb-3"
      style="white-space: pre-wrap;"
    >
      {{errors_text}}
    </v-alert>
    <AlertInfo
      :help_text="final_collection_data.help_text"
      class="mb-3"
    />
    <v-alert
      v-if="main_locked"
      type="info"
      variant="tonal"
      density="compact"
      class="mb-3"
    >
      Este registro tiene un estatus cerrado y no puedes editarlo: los demás
      se fusionarán en él, pero sus campos no se guardarán.
    </v-alert>
    <v-form
      ref="editForm"
      :readonly="main_locked"
    >
      <EditCommonFields
        v-model="full_main"
        :final_collection_data="final_collection_data"
        @update-status="updateStatus($event)"
        @update-comments="updateComments($event)"
      >
        <template #edit>
          <slot name="edit">
            EDICIÓN 1 (REPORTAR SI APARECE PORQUE PORQUE NO ES NORMAL)
          </slot>
        </template>
      </EditCommonFields>
      <v-card-actions>
        <v-btn
          v-if="final_collection_data.level !== 'secondary'"
          color="error"
          variant="outlined"
          @click="openDeleteDialog"
        >
          Eliminar
        </v-btn>

        <v-btn
          v-if="final_collection_data.other_fields
            && final_collection_data.other_fields.length"
          icon
          size="small"
        >
          <v-icon>info</v-icon>
          <v-tooltip
            bottom
            activator="parent"
          >
            <span class="font-weight-bold">Todos los campos:</span>
            <div v-for="field in final_collection_data.other_fields">
              {{field.name}} -- {{field.field_type}}
            </div>
          </v-tooltip>
        </v-btn>
        <v-spacer></v-spacer>
        <v-btn
          :id="`save_${final_collection_data.snake_name}-${
            full_main.id || full_main.key_name || 'new'
          }`"
          color="accent"
          variant="elevated"
          :loading="saving"
          @click="saveRecord"
        >
          {{ edit_type.btn || 'Guardar' }}
        </v-btn>
      </v-card-actions>
    </v-form>
    <DialogDelete
      v-model="dialog_delete"
      :can_delete="can_delete"
      :loading="deleting"
      :report_data="delete_report_data"
      :delete_errors="delete_errors"
      @confirm-delete="deleteRecord"
    />
  </v-card>
</template>

<style scoped>

</style>