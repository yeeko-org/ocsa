---
name: dashboard-collections
description: >
  [nuxt] Cómo el dashboard schema-driven renderiza cualquier colección: los componentes por modelo que se cargan por convención de nombre (Header/Sheet/Edit/EditSimple/Card) mediante import() dinámico, el contrato del payload de catálogos, la barra de filtros automática y las listas de colecciones hijas. Úsalo antes de tocar, renombrar, mover o borrar cualquier archivo bajo components/dashboard/{app_label}/{snake_name}/, al agregar la vista de una colección nueva, al depurar por qué se renderiza un fallback genérico, o al trabajar en CollectionDisplay / PanelList / PanelCommon / DialogEdit / CardComponent.
---

# dashboard-collections (frontend OCSA)

## Regla de oro (leer antes de borrar nada)

Los archivos llamados `{Model}{Header|Sheet|Edit|EditSimple|Card}.vue` que viven bajo `nuxt/components/dashboard/{app_label}/{snake_name}/` **se cargan por convención de nombre, nunca se importan**. La ruta se construye en tiempo de ejecución con `import()` a partir de `collection_data`, así que **ningún archivo del repo los menciona**.

> **Un grep sin importadores NO significa código muerto.** Es el estado normal y esperado de estos componentes. Nunca los toques —renombrar, mover, borrar, refactorizar— sin consultar este skill y confirmar contra la tabla de sufijos de §2. Ya se borraron una vez `LocationHeader.vue` y `LocationSheet.vue` por «no los importa nadie»; eran los que renderizaban toda la lista de ubicaciones.

Corolario práctico: para saber si uno de estos archivos se usa, la única prueba válida es que su nombre coincida con `{model_name}{Sufijo}` de una colección registrada en el backend (`api/{app}/catalog_schema.py`) y que esté en la carpeta `{app_label}/{snake_name}` de esa colección. Si coincide, está vivo.

Los demás archivos de esas mismas carpetas (`LocationMapCard.vue`, `EventToolbar.vue`, `ProjectsCriteria.vue`, …) **sí** se importan explícitamente y sí admiten el análisis normal de referencias.

## 1. De dónde sale todo

```
middleware/dashboard.js → store.fetchCatalogs()
  GET /catalogs/all/ → data
    ├─ calculateSchemas(data)   composables/cats.js    → store.schemas
    ├─ calculateNewCats(data,…) composables/nodes.js   → store.all_nodes (árboles D3)
    └─ calculate_status(…)      composables/cats.js    → store.status (agrupa status_control por grupo)
  store.current_collection_data = schemas.collections_dict[current_collection]
```

`store.schemas.collections_dict[snake_name]` es el objeto **`collection_data`** que baja como prop por casi todos los componentes del dashboard; es lo que dispara toda la resolución por convención. Las páginas son delgadas: `pages/dashboard/[group].vue` solo renderiza `<CollectionDisplay v-if="cats_ready" />`, y el middleware fija la colección activa desde el parámetro de ruta.

### Forma de `collection_data`

Del backend (`api/ps_schema/registry.py::_base_collection_dict`): `app_label`, `snake_name`, `model_name` (PascalCase, el `object_name` del modelo), `name`, `plural_name`, `level`, `cat_params`, `sort_fields`, `extra_massive_edit_fields`; más, por registry (`CollectionRegistry.iter_collection_data` y `CatalogRegistry.iter_collection_data`), `icon`, `color`, `open_insertion`, `available_actions` (`merge` / `massive_edit` / `massive_delete`), `xls_export`, `create_only_nested`, `all_filters` y `fields[]`. Cada entrada de `fields[]` trae `name`, `real_name`, `primary_key`, `relation_type` (`simple|one_to_many|many_to_many|…`), `field_type`, `is_editable`, `null`, `width` y, si es relación, `related_snake_name` / `related_model` / `related_app_label`.

**En OCSA los metadatos derivados de los campos se calculan en el front**, en `composables/cats.js::calculateSchemas` (no en el backend):

| Propiedad | Cómo se calcula | Dónde |
|---|---|---|
| `pk` | campo con `primary_key`, si no `'id'` | `cats.js:26-27` |
| `name_field` | el primero de `name` / `title` que exista | `cats.js:28-33` |
| `has.{comments,description,help_text,order,color,icon}` | booleanos: ¿el modelo tiene ese campo? | `cats.js:17-18, 34-37` |
| `other_fields` | campos `simple` que no son pk, name_field ni de `has` | `cats.js:38-41` |
| `is_category` | `level.includes('category_')` → enruta a `/catalogs/` | `cats.js:73` |
| `child_relation_fields` | campos `one_to_many` / `many_to_many` → listas hijas | `cats.js:22-25` |
| `status_groups` | campos cuyo `related_model === 'StatusControl'`, enriquecidos con el catálogo `status_group` (`key_name`, `public_name`, `order`, `hidden`, `hide_when_empty`, `field_name` derivado) más `is_status: true` e `is_editable` | `cats.js:19-23, 95-114` |
| `collection_filters` | la lista de filtros ensamblada y ordenada (§4) | `cats.js:53-108` |
| `available_sorts` | opciones del select «Ordenar por» | `cats.js:43-52, 95-113` |

`cat_params` se aplana al nivel superior, pero **las claves propias de la colección ganan**: `obj[coll.snake_name] = {...coll.cat_params || {}, ...coll}` (`cats.js:117`). Por eso `CollectionDisplay` lee `cat_params.init_display` por la ruta anidada (`CollectionDisplay.vue:169,173`), no por la aplanada.

## 2. La convención de autocarga (el núcleo)

Cada resolutor construye la ruta y hace `import()`; si el módulo no existe, el `.catch` importa un genérico. No hay registro, no hay glob, **no existe** un composable centralizado (`useDynamicComponent.js` no está en OCSA: la resolución está inline y duplicada en cuatro archivos).

```
~/components/dashboard/{app_label}/{snake_name}/{model_name}{Sufijo}.vue
```

Ejemplo real: `space_time` / `location` / `Location` → `~/components/dashboard/space_time/location/LocationHeader.vue`.

| Sufijo | Se resuelve en | Fallback | Rol |
|---|---|---|---|
| `Header` | `PanelList.vue:25,28-36` | `HeaderGeneric.vue` | fila colapsada del panel de expansión |
| `Sheet` | `PanelList.vue:26,38-47`; `DialogEdit.vue`, el `import()` de `sheet_name` (solo si `show_sheet`) | `SheetCommon.vue` | detalle expandido de solo lectura + colecciones hijas (§5) |
| `Edit` | `PanelCommon.vue:25-33`; `DialogEdit.vue`, el `import()` de `edit_name` | `EditGeneric.vue` | campos del formulario, montados en el slot `#edit` de `EditCommon` |
| `EditSimple` | `PanelCommon.vue:36-44` | *(ninguno: queda vacío)* | editor inline completo que **reemplaza** a `EditCommon` |
| `Card` | `CardComponent.vue:20-30` | `CardGeneric.vue` | tarjeta compacta de un objeto |

`EditSimple` es el único sin fallback: su `.catch` asigna `''` (`PanelCommon.vue:44`), y el `v-if="edit_simple_component"` del template hace que el panel caiga al camino normal `EditCommon` + `{Model}Edit`.

**No hay aviso en consola** cuando falta un componente por modelo: un typo en el nombre cae silenciosamente al genérico. Es la forma más común de «no se ve mi componente».

### Edit vs EditSimple

En `PanelCommon.vue:176-200`:

- **Existe `{Model}EditSimple`** → se renderiza inline con `v-model="full_main"` y **nada más**: sin campos genéricos, sin botones Guardar/Eliminar de `EditCommon`. Es dueño de toda la UI de detalle y edición. En OCSA: `ParticipantEditSimple`, `EventEditSimple`, `ImpactEditSimple`, `DisplacementEditSimple`.
- **No existe** → `EditCommon` renderiza los campos genéricos (`EditCommonFields.vue`: nombre, orden, status, comentarios, ícono/color, descripción, help_text) y monta tu `{Model}Edit` en el slot `#edit`, con los botones Guardar/Eliminar.

> Aviso: `EditSimple` recibe **solo** `v-model` y **el padre no escucha ningún evento suyo**. `PanelCommon` no le pone `@item-saved`. Si un `EditSimple` cambia algo visible en la fila colapsada, la fila **no se entera**: la fila lee el objeto de la lista y el panel edita el objeto de detalle, y son objetos distintos. Sincronizarlos requiere cablear el emit primero (hoy no está).

### Props que recibe cada componente

| Componente | Props que entran | Eventos que el padre escucha |
|---|---|---|
| `Header` | `main` (la fila de la lista), `collection_data`, `parent`, `is_simple` | `@open-panel` → abre el panel (`PanelList.vue:97-104`) |
| `Sheet` | `full_main` (el detalle ya traído), `collection_data` | ninguno (`PanelList.vue:110-114`, `DialogEdit.vue`, bloque `show_sheet && sheet_component`) |
| `Edit` | `v-model` (= `full_main`), `is_edit` | `@itemSaved` en `PanelCommon`; ninguno en `DialogEdit` |
| `EditSimple` | `v-model` únicamente | ninguno |
| `Card` | `full_main`, `title`, `note_id` | ninguno (`CardComponent.vue:34-41`) |

> `is_massive_edit` está declarado como prop en ~20 componentes `{Model}Edit.vue`, pero **ningún padre se lo pasa nunca**: siempre vale `false`. La edición masiva no reutiliza el `{Model}Edit`; `MassiveEdit.vue` arma su propio formulario: los campos elegibles son los filtros de `collection_filters` que no son custom y no traen `can_massive_edit: false`, más los `extra_massive_edit_fields` (por eso un `ComponentFilter` como el estatus del proyecto nunca entra en el lote), y `DialogEdit.vue` lo renderiza en lugar de `EditCommon` en la rama `edit_type.key === 'massive_edit'`. La petición sale como `PATCH /{coll}/{primer_id}/massive_patch/`, decidido por `getLastId` en `store/index.js:17-19` a partir de la clave `elems_ids` del payload. Del lado de la API (`MassiveEdit.apply_massive`, `api/api/views/common_views.py`) un campo muchos a muchos **reemplaza** sus valores en cada registro, no los suma, y dejarlo vacío vacía el campo; por eso `MassiveEdit.vue` pide confirmación con un aviso que nombra los campos que se reemplazan y los que quedarán vacíos.

## 3. Árbol de componentes de una vista de lista

```
CollectionDisplay.vue        filtros, búsqueda (debounce 800 ms), orden, paginación, fetch
  ├─ chips de filtros + FiltersList.vue          (§4)
  └─ PanelsResult.vue        barra de acciones (crear/masivas), diálogo de alta y edición, paginación
                             el botón «Crear» se oculta con collection_data.create_only_nested
       └─ PanelList.vue      resuelve {Model}Header y {Model}Sheet; v-for de filas
            └─ PanelCommon.vue  un panel de expansión; al abrir trae el detalle completo;
                                resuelve {Model}Edit y {Model}EditSimple
```

- `CollectionDisplay.vue` es la puerta de entrada y quien llama a `fetchElements`. Sus refs de estado (`results`, `final_filters`, `loading_fetch`, `total_count`, `q_value`) son **locales** al componente, lo cual permite anidar varios `CollectionDisplay` (§5).
- `PanelCommon.openMain()` trae el objeto completo con `getElement(collection_data, id)` solo cuando se abre la fila: el endpoint de lista devuelve filas ligeras y el de detalle el objeto completo. Excepción: en `level === 'category_group'` no hay fetch, se usa la fila tal cual (`PanelCommon.vue:53-59`).
- La búsqueda (`q_value`) va con debounce de 800 ms; los cambios de `final_filters` disparan el refetch de inmediato por watcher profundo (`CollectionDisplay.vue:90-110`).

## 4. Barra de filtros automática

Los filtros del tope de cada lista se ensamblan en `cats.js` dentro de `collection_data.collection_filters` (ordenados por `order`) y los renderiza `FiltersList.vue`. Fuentes, en orden de ensamblaje:

1. **`all_filters`** declarados en el `CollectionSchema` o el `CatalogSchema` del backend. Un `FilterRef` se resuelve contra `filters_dict` (los `FilterGroupSchema` registrados); un filtro custom sin `filter_name` se conserva con `is_custom: true` y `order: 12` (`cats.js:53-67`).
2. **Grupo de categoría** — si `is_category`, se agrega el `FilterGroupSchema` que corresponde al nivel, con `forced_level` y `order: 1` (`cats.js:73-86`).
3. **Status groups** — por cada campo relacionado con `StatusControl` se agrega el grupo enriquecido como filtro (`is_status: true`) y una opción de ordenamiento `<field_name>__order`; si el schema marca el campo como no editable, el filtro viaja con `can_massive_edit: false` (`cats.js:95-122`). Los metadatos del grupo vienen del catálogo `status_group` (modelo `StatusGroup`), no de un registro a mano en el front.

`FiltersList.vue` despacha cada filtro a un widget según su forma:

| Forma del filtro | Widget |
|---|---|
| `is_status` | `StatusDetail` (select de status; en modo lectura pinta `StatusChip`) |
| tiene `key_name` | `SelectGroup` (select jerárquico sobre los árboles D3 de `all_nodes`) |
| tiene `component` | custom: `TripleBooleanFilter`, `RangeDates`, `UserSelect`, `OnlyByFilter`, `LocationType`, `ConflictFilter` |

Fuera del modo filtro, `GenericSelect` ofrece «Agregar» y «Gestionar», que abren un `CollectionDisplay` de la colección del propio select; el registro elegido ahí llega a `selectItem` de `SelectSubtype` o de `SelectGroup`. En un campo de valor único se asigna; en uno múltiple se **suma** a los ya elegidos, sin duplicar. `SelectGroup` solo suma cuando el registro comparte padre con los valores actuales: si es de otro padre, o el padre no se puede determinar, reemplaza la lista y el select cambia a ese padre, la misma regla con que `changeValue` vacía los hijos al cambiar el padre.

`StatusDetail` y `StatusChip` aceptan en `collection` el grupo enriquecido o un string en cualquiera de los dos vocabularios (`location` / `status_location`); los resuelve `composables/useStatusGroup.js`, que también exporta `statusPolicy`, la única definición de la escalera de permisos del front: superusuario, staff y editor pleno saltan `open_editor`; `is_legacy` solo lo asigna el superusuario; `open_selectable` limita a quien no es editor pleno. En Location el servidor es más estricto (exige `is_admin`): una asimetría conocida, no una regla.

Los chips de arriba controlan qué filtros están visibles (`visible_filters`); con 3 filtros o menos, `simplified_filters` colapsa la fila de chips y pone los widgets junto al buscador (`CollectionDisplay.vue:74, 208-211`). Todos los widgets escriben en el mismo ref `final_filters`.

## 5. Colecciones hijas (objetos relacionados)

`SheetCommon.vue` es el detalle expandido genérico. Recorre `collection_data.child_relation_fields` y, por cada colección relacionada que exista en `schemas.collections_dict`, renderiza de una de dos formas:

- **Vienen los datos anidados** (`full_main['{snake}s']` es un array) → renderiza `PanelsResult` inline con `in_sheet`, sin fetch adicional.
- **Solo viene el conteo** (`full_main['{snake}s_count']`) → renderiza un `CollectionDisplay` anidado con `direct_sheet` y `init_filters={ [snake_del_padre]: id_del_padre }`: una sublista filtrada, con sus propios filtros y paginación, que se trae a demanda.

Dos omisiones de m2m: en una colección `category_subtype`, las relaciones hacia un `category_type`; y las que llegan como lista de ids sueltos (un serializer `'__all__'` manda así sus M2M propios, p. ej. `IndigenousGroup.states`), que la lista genérica no puede pintar (`SheetCommon.vue`, `child_collections`).

Una colección que solo tiene sentido bajo su padre lleva `create_only_nested: true` en su schema (skill `manage-collections`): eso apaga el botón «Crear» de `PanelsResult` en su lista propia y **solo ahí** —el botón del modo `is_mini` de `CollectionDisplay` y las altas que monte un `{Model}Sheet` a medida no consultan la clave—, así que el alta anidada sigue viva. Hoy la usa `location`.

Así el detalle de un padre muestra a sus hijos sin una línea de código por modelo. Para personalizarlo, escribe un `{Model}Sheet.vue` que haga otra cosa —`ProjectSheet`, `ActorSheet`, `ParticipantTypeSheet`, `EventTypeSheet` y `NoteSheet` montan sus propios `CollectionDisplay`.

## 6. CRUD: colección vs categoría

`composables/save_elements.js` enruta toda escritura según `is_category`:

| | Normal (`is_category:false`) | Categoría (`is_category:true`) |
|---|---|---|
| Base de la API | `/{snake_name}/` | `/catalogs/{snake_name}/` |
| save / patch / delete | `saveSimple` / `patchSimple` / `deleteSimple` | `saveCatalog` / `patchCatalog` / `deleteCatalog` |
| efecto colateral | ninguno (el servidor es la fuente de verdad) | además muta `store.cats` en sitio y reconstruye `all_nodes` (o solo el filter group, en `patchCatalog`) |

`create_only_nested` no toca este enrutamiento: es solo el botón (§5), y el POST sigue disponible para quien lo arme.

`getLastId()` (`store/index.js:17-28`) decide POST vs PUT a partir del pk y de `is_new`, y desvía a `massive_patch/` cuando el payload trae `elems_ids`. `EditCommon` llama a `saveElement` / `deleteElement`; nunca habla con la API directamente. Tras guardar, copia de la respuesta al registro abierto solo los campos que el payload marca `is_editable: false` (los que escribe el servidor, como una fecha o un estatus derivado): la respuesta completa no se copia porque el serializer de guardado de algunas colecciones anida sus relaciones distinto del detalle con que se abrió el editor.

**Fusión.** `EditCommon` guarda primero el registro principal y emite `merge-items`; `PanelsResult.mergeItems` lanza entonces una fusión por registro absorbido, en secuencia y esperando cada respuesta, mientras `DialogEdit` muestra una barra con «Fusionando registro X de N…» (`merge_progress`) y queda bloqueado. Si una falla se detiene: el diálogo sigue abierto y muestra en `merge_error` qué se fusionó, qué falló y por qué (textos en `composables/merge_messages.js`); lo ya fusionado sale de la lista y de la selección, así que reintentar solo lanza lo pendiente. En una categoría cuyo registro principal tiene un status que cierra la edición (`open_editor: false`) y con un usuario que no es staff, `EditCommon.main_locked` pone el formulario en solo lectura y va directo a la fusión sin guardar el principal: el servidor solo pide permiso de borrar los absorbidos (skill `manage-collections`, «Merge») y ese guardado daría 403. `main_locked` copia en el front la regla de `IsEditorOrCreateOrRead`; si esa regla cambia en el backend, se cambia aquí también.

### Contrato de retorno

Las acciones del store **devuelven `response.data` tal cual en el éxito** (no un envoltorio `{data}`) y `{errors: <cuerpo del error>}` en el fallo; los deletes devuelven `{success: true}`. `deleteSimple` tiene además un tercer caso: ante un 400 con `report_data` devuelve `{report_data}`, que alimenta el diálogo de borrado con reporte de dependencias (`store/index.js`, acción `deleteSimple`). `mergeSimple` es el cuarto: en el fallo devuelve `{error_data, error_status}`, no `{errors}`; lo lee `mergeErrorText` (`composables/merge_messages.js`). Quien llama distingue por la presencia de `res.errors`:

```js
const res = await saveElement(coll, obj)
if (res.errors) { /* manejarlo */ return }
useit(res)   // res ES el objeto guardado
```

No existe en OCSA un helper `ok`/`fail` ni `utils/api.js`: cada acción del store arma su propio `try/catch` y hace `console.error`. Los errores se muestran o inline (`EditCommon`) o con `showSnackbar` de `store/dash.js`.

### Nombres de eventos

Las plantillas usan listeners en kebab-case. Los canónicos: `item-saved` (`{res, is_new}`), `item-deleted` (id), `select-item`, `open-panel`, `finish-open`, `update-page-number`, `merge-items`, `massive-finish`, `change-status`, `apply-filters`. Ojo con la inconsistencia real: `PanelCommon` y `DialogEdit` escuchan `@itemSaved` en camelCase sobre el `{Model}Edit` dinámico, mientras que hacia arriba reemiten `item-saved`.

### Canarios intencionales en las plantillas

Algunos textos visibles son deliberados y no deberían aparecer nunca en el flujo normal; si aparecen, algo está mal cableado: `Sheet genérico 3` en `PanelCommon.vue`, `Acá estarán los campos de edición` en `EditGeneric.vue`, `HOLA TARJETA GENÉRICA` en `CardGeneric.vue`, `Sin data heredada!!` en `SheetCommon.vue`. No los borres.

## 7. Agregar una vista personalizada — checklist

1. Confirma que la colección existe en el registry del backend (skill `manage-collections`).
2. Decide el nivel de personalización:
   - **Solo una fila más rica** → `{Model}Header.vue`.
   - **Detalle de solo lectura o layout de hijos propio** → `{Model}Sheet.vue`.
   - **Campos de formulario dentro del marco genérico** → `{Model}Edit.vue`.
   - **Detalle + edición completamente a medida** → `{Model}EditSimple.vue` (reemplaza el marco genérico; recuerda que solo recibe `v-model` y que hoy nadie escucha sus eventos).
   - **Tarjeta compacta** → `{Model}Card.vue`.
3. Colócalo en `components/dashboard/{app_label}/{snake_name}/` con el nombre exacto `{model_name}{Sufijo}.vue` (modelo en PascalCase, carpeta en snake_case). El `app_label` y el `snake_name` son los del payload, no los que te parezcan.
4. No lo importes ni lo registres en ninguna parte. Y déjalo anotado mentalmente: a partir de ese momento, un grep de importadores dará cero.

## Archivos clave

| Tema | Archivo |
|---|---|
| Resolución Header + Sheet | `nuxt/components/dashboard/common/main/PanelList.vue` |
| Resolución Edit + EditSimple | `nuxt/components/dashboard/common/main/PanelCommon.vue` |
| Resolución Edit + Sheet (diálogo) | `nuxt/components/dashboard/common/dialog/DialogEdit.vue` |
| Resolución Card | `nuxt/components/dashboard/common/CardComponent.vue` |
| Payload → enriquecimiento del schema | `nuxt/composables/cats.js` |
| Árboles D3 de filtros | `nuxt/composables/nodes.js` |
| Enrutamiento del CRUD | `nuxt/composables/save_elements.js` |
| Store y acciones de API | `nuxt/store/index.js` |
| Entrada de la lista y filtros | `nuxt/components/dashboard/CollectionDisplay.vue` |
| Barra de acciones y diálogo de edición | `nuxt/components/dashboard/common/main/PanelsResult.vue` |
| Edición masiva | `nuxt/components/dashboard/common/MassiveEdit.vue` |
| Fallbacks genéricos | `nuxt/components/dashboard/common/generic/{HeaderGeneric,HeaderCommon,SheetCommon,EditGeneric,EditCommon,EditCommonFields,CardGeneric,CardCommon}.vue` |
| Widgets de filtros | `nuxt/components/dashboard/common/select/FiltersList.vue` |
| Grupos de status y escalera de permisos | `nuxt/composables/useStatusGroup.js` |
| Contrato del backend | skill `manage-collections`, `api/ps_schema/registry.py`, `api/ps_schema/schemas.py` |
