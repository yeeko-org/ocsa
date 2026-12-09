<script setup>
import ActiveStatusToggle from "~/components/dashboard/project/active_status/ActiveStatusToggle.vue";
import { formatStatusDate } from "~/composables/project_status.js";

const full_main = defineModel({type: Object, required: true})

const dialog_open = ref(false)

// status_log es el estatus anterior a is_active: un volcado de solo
// lectura que nadie actualiza.
const log_status = computed(() => full_main.value.status_log?.project_status)
const log_mentions = computed(
  () => full_main.value.status_log?.mentions || [])
const has_log = computed(
  () => !!log_status.value || log_mentions.value.length > 0)

const is_unset = computed(() => full_main.value.is_active == null)
const updated_date = computed(
  () => formatStatusDate(full_main.value.status_updated_at))

const log_lines = computed(() => {
  const lines = []
  if (log_status.value)
    lines.push(`Estatus anterior del proyecto: ${log_status.value}`)
  const count = log_mentions.value.length
  if (count) {
    lines.push(`Último estatus en notas: ${log_mentions.value[0].status}`)
    lines.push(count === 1
      ? '1 registro en notas' : `${count} registros en notas`)
  }
  return lines
})

</script>

<template>
  <div class="d-flex align-center flex-wrap mb-2">
    <span class="text-grey-darken-1 mr-2">Está activo:</span>
    <ActiveStatusToggle v-model="full_main.is_active">
      <!-- Sin estatus, el resumen del historial ayuda a definirlo; con
        estatus, la fecha basta y el detalle queda en el diálogo. -->
      <v-tooltip v-if="is_unset && has_log" location="bottom">
        <template #activator="{ props: activator }">
          <v-btn
            v-bind="activator"
            icon="history"
            size="x-small"
            variant="flat"
            color="accent"
            class="ml-2"
            @click="dialog_open = true"
          />
        </template>
        <div v-for="line in log_lines" :key="line">{{ line }}</div>
        <div class="font-weight-bold mt-1">
          Da clic para ver todos los detalles
        </div>
      </v-tooltip>
      <v-tooltip v-else-if="updated_date" location="bottom">
        <template #activator="{ props: activator }">
          <a
            v-if="has_log"
            v-bind="activator"
            href="#"
            class="text-body-small ml-3"
            @click.prevent="dialog_open = true"
          >({{ updated_date }})</a>
          <span v-else v-bind="activator" class="text-body-small ml-3">
            ({{ updated_date }})
          </span>
        </template>
        <div>Última actualización: {{ updated_date }}</div>
        <div v-if="has_log" class="font-weight-bold mt-1">
          Da clic para ver todos los detalles
        </div>
      </v-tooltip>
      <v-icon
        v-else-if="is_unset"
        v-tooltip:bottom="'No hay estatus anteriores registrados'"
        size="small"
        class="ml-2 text-medium-emphasis"
      >
        history_off
      </v-icon>
    </ActiveStatusToggle>
    <v-dialog v-if="has_log" v-model="dialog_open" max-width="720">
      <v-card class="pa-5">
        <div class="d-flex align-center">
          <div class="text-headline-small">Estatus anteriores</div>
          <v-spacer></v-spacer>
          <v-btn
            icon="close"
            variant="text"
            size="small"
            class="mr-n2"
            @click="dialog_open = false"
          ></v-btn>
        </div>
        <div class="text-body-medium text-medium-emphasis mb-5">
          Referencia previa a activo/inactivo; ya no se actualiza.
        </div>
        <template v-if="log_status">
          <div class="text-title-small mb-2">Del proyecto</div>
          <div class="mb-5">
            <v-chip size="small">{{ log_status }}</v-chip>
          </div>
        </template>
        <template v-if="log_mentions.length">
          <div class="text-title-small mb-2">
            En notas ({{ log_mentions.length }})
          </div>
          <div class="log-grid text-body-medium">
            <template v-for="(entry, idx) in log_mentions" :key="idx">
              <v-chip size="small">{{ entry.status }}</v-chip>
              <span class="text-medium-emphasis">
                {{ formatStatusDate(entry.date) || 'Sin fecha' }}
              </span>
              <span class="text-truncate w-100" :title="entry.note_title">
                {{ entry.note_title }}
              </span>
            </template>
          </div>
        </template>
      </v-card>
    </v-dialog>
  </div>
</template>

<style scoped>
/* Una rejilla, no una tabla: chips, fechas y títulos comparten un solo
   borde izquierdo y cada fila mide lo mismo aunque el título sea largo. */
.log-grid {
  display: grid;
  grid-template-columns: max-content max-content minmax(0, 1fr);
  align-items: center;
  justify-items: start;
  column-gap: 16px;
  row-gap: 8px;
}
</style>
