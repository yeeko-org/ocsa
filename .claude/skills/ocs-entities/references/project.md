# Entidad: Megaproyecto y Estatus

Obra física de gran escala que ocupa o transforma un territorio para extracción o explotación de recursos (presa, mina, gasoducto, parque eólico, desarrollo inmobiliario, etc.). Puede ser componente de un proyecto padre (`parent_project`). La jerarquía es `parent_project`: admite varios niveles y nunca un ciclo. `is_grouper` es una marca que se pone a mano y puede contradecirla (marcado sin hijos, o con hijos sin marca), así que para saber qué agrupa a qué se consulta `parent_project`, no la marca.

## Modelos principales

- **`project.Project`** — registro central del megaproyecto. Tiene `name`, `parent_project` (FK a sí mismo), `conflict` (FK), `megaproject_type` (FK), `is_grouper`, `is_active`.
- **`project.Conflict`** — conflicto socioambiental que agrupa proyectos.
- Ubicaciones geográficas viven en `space_time` como relación inversa `project.locations`.
- `status_location` es **derivado y no editable**: el mínimo de los estatus de sus ubicaciones, indicador del dashboard sin efecto en la visibilidad del mapa público. Ver [location.md](location.md).

### Estatus del proyecto (activo / inactivo)
El estatus es un solo dato del proyecto, sin catálogo de etapas ni historial por nota.

- **`Project.is_active`** — booleano nullable: `True` activo, `False` inactivo, nulo = nadie lo ha marcado todavía. Una vez marcado puede alternar entre activo e inactivo, pero nunca volver a nulo: lo rechazan `Project.clean` y el `validate_is_active` del serializer (`api/api/views/project/list_serializers.py`), ambos con `Project.clears_is_active`, y la UI no lo ofrece. No es editable en lote: la edición masiva usa `.update()`, que se salta `save()` y dejaría sin fecha el cambio.
- **`Project.status_updated_at`** — fecha no editable que pone el servidor en `save()` (`Project.touch_status_date`) cada vez que cambia `is_active`.
- **`Project.status_log`** — JSON de solo lectura: volcado único, en texto, de un esquema de estatus por etapas que ya no existe (el estatus asignado al proyecto y los registrados por mención, con su fecha y su nota). Es referencia para la primera revisión manual; nunca se le agrega nada. Su forma está en el docstring de `api/project/migrations/0013_fill_status_log.py`.
- **`source.Mention.status_check`** — respuesta de quien captura la nota a la pregunta por el estatus del proyecto que muestra el editor de menciones (`nuxt/components/dashboard/source/MentionStatusCheck.vue`): `unanswered` · `same` (quedó igual) · `changed` (se cambió `is_active` desde ahí) · `prior` (la mención ya existía cuando nació la pregunta; a esas no se les hace). Responder es opcional y no bloquea terminar ni validar la nota.
- En el dashboard: filtro `active_state` (`active` / `inactive` / `unset`) en la colección de proyectos. La etiqueta, el ícono y el color de los tres estados (activo, inactivo, sin estatus) se definen una sola vez, en `ACTIVE_STATES` de `nuxt/composables/project_status.js`, y todo componente los lee con `activeState()`: ninguno guarda copia propia. Los componentes viven en `nuxt/components/dashboard/project/active_status/`: el interruptor de dos opciones con su ayuda, el editor del proyecto (que además abre el diálogo de solo lectura del `status_log`), el chip «Estatus:» que acompaña a «Validación:» en la tarjeta del proyecto, y el ícono suelto con tooltip que usan las filas de la lista, `ProjectMiniList` y el mapa público. El mapa no muestra nada cuando el valor es nulo ni la fecha de actualización; el ícono tampoco aparece cuando el payload no trae `is_active`, para que un campo ausente no se lea como «sin estatus».

## Catálogos

**`ExtractivismType`** (CatalogGroup) — categoría amplia de industria: `agro`, `mineria`, `hidricos`, `energia`, `urbano`, `infra`.

**`MegaprojectType`** (CatalogType → ExtractivismType) — tipo concreto de proyecto (ej. "Presa hidroeléctrica", "Mina de plata", "Parque eólico"). Un tipo puede cruzar varias categorías extractivas (M2M).
