---
name: dashboard-collections
description: "[nuxt] Cómo el dashboard renderiza cada colección: componentes por modelo cargados por convención de nombre, filtros automáticos y colecciones hijas. Úsalo antes de tocar, renombrar o borrar un componente del dashboard."
---

# dashboard-collections (frontend OCSA)

## Regla de oro (leer antes de borrar nada)

Los archivos llamados `{Model}{Header|Sheet|Edit|EditSimple|Card}.vue` que viven bajo `nuxt/components/dashboard/{app_label}/{snake_name}/` **se cargan por convención de nombre, nunca se importan**. La ruta se arma en tiempo de ejecución a partir de `collection_data` y se busca en un registro `import.meta.glob` (§2), así que **ningún archivo del repo los menciona**.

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

| Propiedad | Cómo se calcula |
|---|---|
| `pk` | campo con `primary_key`, si no `'id'` |
| `name_field` | el primero de `name` / `title` que exista |
| `has.{comments,description,help_text,order,color,icon}` | booleanos: ¿el modelo tiene ese campo? |
| `other_fields` | campos `simple` que no son pk, name_field, `alternative_names` ni de `has`: los que el marco genérico de edición no pinta (§2) |
| `is_category` | `level.includes('category_')` → enruta a `/catalogs/` |
| `filter_group` | solo en categorías: el `FilterGroupSchema` donde la colección ocupa su nivel; de ahí sale el selector de padre del marco de edición (§2) |
| `child_relation_fields` | campos `one_to_many` / `many_to_many` → listas hijas |
| `status_groups` | campos cuyo `related_model === 'StatusControl'`, enriquecidos con el catálogo `status_group` (`key_name`, `public_name`, `order`, `hidden`, `hide_when_empty`, `field_name` derivado) más `is_status: true` e `is_editable` |
| `collection_filters` | la lista de filtros ensamblada y ordenada (§4) |
| `available_sorts` | opciones del select «Ordenar por» |

`cat_params` se aplana al nivel superior, pero **las claves propias de la colección ganan**: `obj[coll.snake_name] = {...coll.cat_params || {}, ...coll}`. Por eso `CollectionDisplay` lee `cat_params.init_display` por la ruta anidada, no por la aplanada.

## 2. La convención de autocarga (el núcleo)

La resolución vive en un solo lugar, el composable `useDynamicComponent(collectionData, sufijo)` (`nuxt/composables/useDynamicComponent.js`). Guarda un registro perezoso `import.meta.glob` de todos los `.vue` bajo `components/dashboard/` y un mapa de fallbacks por sufijo; arma la clave por convención y, si no está en el registro, carga el genérico de ese sufijo. Devuelve un `shallowRef` que se resuelve una sola vez, al montar quien lo llama.

```
components/dashboard/{app_label}/{snake_name}/{model_name}{Sufijo}.vue
```

Ejemplo real: `space_time` / `location` / `Location` → `components/dashboard/space_time/location/LocationHeader.vue`.

| Sufijo | Lo pide | Fallback | Rol |
|---|---|---|---|
| `Header` | `PanelList.vue` | `HeaderGeneric.vue` | fila colapsada del panel de expansión |
| `Sheet` | `PanelList.vue`; `DialogEdit.vue` (solo si `show_sheet`) | `SheetCommon.vue` | detalle expandido de solo lectura + colecciones hijas (§5) |
| `Edit` | `PanelCommon.vue`; `DialogEdit.vue` | `EditGeneric.vue` | campos del formulario, montados en el slot `#edit` de `EditCommon` |
| `EditSimple` | `PanelCommon.vue` | *(ninguno: queda vacío)* | editor inline completo que **reemplaza** a `EditCommon` |
| `Card` | `CardComponent.vue` | `CardGeneric.vue` | tarjeta compacta de un objeto |

`EditSimple` es el único sin fallback: sin archivo propio el ref queda vacío, y el `v-if="edit_simple_component"` del template hace que el panel caiga al camino normal `EditCommon` + `{Model}Edit`. `DialogEdit` no pide `EditSimple`: en el diálogo de alta una colección que lo tiene usa su `Edit` o el genérico.

**Un archivo que falta cae al genérico sin aviso en consola**, a propósito: la mayoría de las colecciones no tiene archivo propio para algún sufijo y un aviso sería ruido. Por eso un typo en el nombre sigue siendo la forma más común de «no se ve mi componente». Distinto es un archivo que existe y no carga: ese sí deja un `console.error` con su clave y **no** cae al genérico.

### Edit vs EditSimple

En el template de `PanelCommon.vue`:

- **Existe `{Model}EditSimple`** → se renderiza inline con `v-model="full_main"` y **nada más**: sin campos genéricos, sin botones Guardar/Eliminar de `EditCommon`. Es dueño de toda la UI de detalle y edición. En OCSA: `ParticipantEditSimple`, `EventEditSimple`, `ImpactEditSimple`, `DisplacementEditSimple`.
- **No existe** → `EditCommon` renderiza el marco genérico (`EditCommonFields.vue`) y monta tu `{Model}Edit` en el slot `#edit`, con los botones Guardar/Eliminar.

### El marco genérico de edición

`EditCommonFields.vue` pinta, desde el schema, lo que casi toda colección comparte: orden, nombre, grupos de status y comentarios en la primera fila; luego nombres alternativos, el **selector de padre**, ícono y color; el slot `#edit`; y al final descripción y texto de ayuda.

- **Selector de padre.** Una entrada de catálogo que tiene un nivel arriba en su grupo de filtros (un sector bajo su grupo sectorial, un subtipo bajo su tipo) recibe aquí el `SelectGroup` para elegirlo, derivado de `collection_data.filter_group` y del campo que apunta a ese nivel. Es obligatorio cuando el campo no admite nulo, y no se pinta cuando el padre es muchos a muchos (`MegaprojectType`, que lo edita en su propio `MegaprojectTypeEdit`). Un catálogo que solo necesita elegir a su padre **no necesita `{Model}Edit.vue`**.
- **Rejilla.** Cada campo es una columna con `cols` / `md`, sin anchos fijos, para que compartan línea cuando caben; los `{Model}Edit` de pocos campos cortos hacen lo mismo y se acomodan junto a los genéricos.
- **La escala de `order` deja huecos a propósito.** La fila del nombre lleva 1, los nombres alternativos 2, el selector de padre 3, ícono y color 4, la descripción 7 y la ayuda 9. Las columnas de un `{Model}Edit` toman `col_order`, que por defecto es 5 y las deja entre los campos de arriba y la descripción; un Edit puede darle a una columna su propio `order` para caer en cualquier punto de la escala, incluso entre las filas de arriba (`EventTypeEdit` usa 10 y 11 para ir después de la ayuda). Ningún padre pasa `col_order` y no hace falta: la prop existe para que el default sea uno solo. No es un resto por limpiar.
- **`EditGeneric.vue`**, el fallback de `Edit`, no agrega campos. Solo cuando la colección tiene `other_fields` muestra una alerta «Campos sin editor: …» con sus nombres reales; sin ellos no pinta nada.

> Aviso: `EditSimple` recibe **solo** `v-model` y **el padre no escucha ningún evento suyo**. `PanelCommon` no le pone `@item-saved`. Si un `EditSimple` cambia algo visible en la fila colapsada, la fila **no se entera**: la fila lee el objeto de la lista y el panel edita el objeto de detalle, y son objetos distintos. Sincronizarlos requiere cablear el emit primero (hoy no está).

### Props que recibe cada componente

| Componente | Props que entran | Eventos que el padre escucha |
|---|---|---|
| `Header` | `main` (la fila de la lista), `collection_data`, `parent`, `is_simple` | `@open-panel` → abre el panel (`PanelList.vue`) |
| `Sheet` | `full_main` (el detalle ya traído), `collection_data` | ninguno (`PanelList.vue`; `DialogEdit.vue`, bloque `show_sheet && sheet_component`) |
| `Edit` | `v-model` (= `full_main`); `collection_data` solo si el componente la declara | `@itemSaved` en `PanelCommon`; ninguno en `DialogEdit` |
| `EditSimple` | `v-model` únicamente | ninguno |
| `Card` | `full_main`, `title`, `note_id` | ninguno (`CardComponent.vue`) |

El `Edit` resuelto puede ser un `{Model}Edit` que no toma `collection_data` o el `EditGeneric` que sí la necesita; `declaredProps` (mismo composable) deja pasar solo las props que el componente declara, para que no acaben como atributos del DOM.

> La edición masiva no reutiliza el `{Model}Edit`; `MassiveEdit.vue` arma su propio formulario: los campos elegibles son los filtros de `collection_filters` que no son custom y no traen `can_massive_edit: false`, más los `extra_massive_edit_fields` (por eso un `ComponentFilter` como el estatus del proyecto nunca entra en el lote), y `DialogEdit.vue` lo renderiza en lugar de `EditCommon` en la rama `edit_type.key === 'massive_edit'`. La petición sale como `PATCH /{coll}/{primer_id}/massive_patch/`, decidido por `getLastId` en `store/index.js` a partir de la clave `elems_ids` del payload. Del lado de la API (`MassiveEdit.apply_massive`, `api/api/views/common_views.py`) un campo muchos a muchos **reemplaza** sus valores en cada registro, no los suma, y dejarlo vacío vacía el campo; por eso `MassiveEdit.vue` pide confirmación con un aviso que nombra los campos que se reemplazan y los que quedarán vacíos.

## 3. Árbol de componentes de una vista de lista

```
CollectionDisplay.vue        filtros, búsqueda (debounce 800 ms), orden, paginación, fetch
  ├─ chips de filtros + FiltersList.vue          (§4)
  └─ PanelsResult.vue        barra de acciones (crear/masivas), diálogo de alta y edición, paginación
                             el botón «Crear» se oculta con collection_data.create_only_nested
       └─ PanelList.vue      pide {Model}Header y {Model}Sheet; v-for de filas
            └─ PanelCommon.vue  un panel de expansión; al abrir trae el detalle completo;
                                pide {Model}Edit y {Model}EditSimple
```

- `CollectionDisplay.vue` es la puerta de entrada y quien llama a `fetchElements`. Sus refs de estado (`results`, `final_filters`, `loading_fetch`, `total_count`, `q_value`) son **locales** al componente, lo cual permite anidar varios `CollectionDisplay` (§5).
- `PanelCommon.openMain()` trae el objeto completo con `getElement(collection_data, id)` solo cuando se abre la fila: el endpoint de lista devuelve filas ligeras y el de detalle el objeto completo. Excepción: en `level === 'category_group'` no hay fetch, se usa la fila tal cual (`PanelCommon.vue`, `openMain`).
- La búsqueda (`q_value`) va con debounce de 800 ms; los cambios de `final_filters` disparan el refetch de inmediato por watcher profundo (`CollectionDisplay.vue`).
- Al crear un registro, `PanelsResult.addItem` le pone a cada campo de status el status que su grupo marca como default (`StatusControl.is_default`, a lo más uno por grupo), salvo que el campo traiga su propio `default` en el schema; sin default marcado el campo queda vacío. La consulta es `defaultStatus` de `useStatusCatalog()` (`composables/useStatusGroup.js`), la misma que usa `LocationsToolbar`.

## 4. Barra de filtros automática

Los filtros del tope de cada lista se ensamblan en `cats.js` dentro de `collection_data.collection_filters` (ordenados por `order`) y los renderiza `FiltersList.vue`. Fuentes, en orden de ensamblaje:

1. **`all_filters`** declarados en el `CollectionSchema` o el `CatalogSchema` del backend. Un `FilterRef` se resuelve contra `filters_dict` (los `FilterGroupSchema` registrados); un filtro custom sin `filter_name` se conserva con `is_custom: true` y `order: 12`.
2. **Grupo de categoría** — si `is_category`, se agrega el `FilterGroupSchema` que corresponde al nivel, con `forced_level` y `order: 1`.
3. **Status groups** — por cada campo relacionado con `StatusControl` se agrega el grupo enriquecido como filtro (`is_status: true`) y una opción de ordenamiento `<field_name>__order`; si el schema marca el campo como no editable, el filtro viaja con `can_massive_edit: false`. Los metadatos del grupo vienen del catálogo `status_group` (modelo `StatusGroup`), no de un registro a mano en el front.

`FiltersList.vue` despacha cada filtro a un widget según su forma:

| Forma del filtro | Widget |
|---|---|
| `is_status` | `StatusDetail` (select de status; en modo lectura pinta `StatusChip`) |
| tiene `key_name` | `SelectGroup` (select jerárquico sobre los árboles D3 de `all_nodes`) |
| tiene `component` | custom: `TripleBooleanFilter`, `RangeDates`, `UserSelect`, `OnlyByFilter`, `LocationType`, `ConflictFilter` |

Fuera del modo filtro, `GenericSelect` ofrece «Agregar» y «Gestionar», que abren un `CollectionDisplay` de la colección del propio select; el registro elegido ahí llega a `selectItem` de `SelectSubtype` o de `SelectGroup`. En un campo de valor único se asigna; en uno múltiple se **suma** a los ya elegidos, sin duplicar. `SelectGroup` solo suma cuando el registro comparte padre con los valores actuales: si es de otro padre, o el padre no se puede determinar, reemplaza la lista y el select cambia a ese padre, la misma regla con que `changeValue` vacía los hijos al cambiar el padre.

Dos conductas de `GenericSelect` salen de banderas de `StatusControl`, no de nombres de status escritos en el front, y se leen con `statusOf` de `useStatusCatalog()`; aparte va su ancho:

- **Entradas bloqueadas.** Una entrada cuyo status de validación tiene `blocks_selection` no se puede elegir: va deshabilitada por `item-props`, así que tampoco la seleccionan las flechas ni el tecleo. En modo filtro sí se puede elegir, para encontrar los registros que aún la usan; y un registro que ya la tiene la sigue mostrando como valor actual.
- **Aviso en la selección.** El ícono del status junto al valor elegido aparece solo si ese status tiene `show_warning`; en la lista desplegable el ícono va siempre.
- **Ancho** (una prop, no una bandera de status). Por defecto el select mide un ancho fijo (`main_width`). Con `is_fluid` —prop de `GenericSelect` y de `SelectGroup`, que la pasa a sus selects— llena el espacio que le deje su contenedor, repartido por igual con sus hermanos. El tope del 60 % para un select que queda solo en su fila no es parte de `is_fluid`: lo ponen los estilos de `ToolbarCommon`, que es quien lo necesita.

En la toolbar de captura, `SelectGroup` pinta arriba un chip con el grupo del registro. Cuando el grupo de filtros no tiene nivel grupo, la prop `type_as_chip` hace que el chip salga del nivel tipo y que ese select se oculte; hoy solo la pasa la toolbar principal de `EventToolbar`.

`StatusDetail` y `StatusChip` aceptan en `collection` el grupo enriquecido o un string en cualquiera de los dos vocabularios (`location` / `status_location`); los resuelve `composables/useStatusGroup.js`, que también exporta `statusPolicy`, la única definición de la escalera de permisos del front: superusuario, staff y editor pleno saltan `open_editor`; `is_legacy` solo lo asigna el superusuario; `open_selectable` limita a quien no es editor pleno. En Location el servidor es más estricto (exige `is_admin`): una asimetría conocida, no una regla.

Los chips de arriba controlan qué filtros están visibles (`visible_filters`); con 3 filtros o menos, `simplified_filters` colapsa la fila de chips y pone los widgets junto al buscador (`CollectionDisplay.vue`). Todos los widgets escriben en el mismo ref `final_filters`.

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

`getLastId()` (`store/index.js`) decide POST vs PUT a partir del pk y de `is_new`, y desvía a `massive_patch/` cuando el payload trae `elems_ids`. `EditCommon` llama a `saveElement` / `deleteElement`; nunca habla con la API directamente. Tras guardar, copia de la respuesta al registro abierto solo los campos que el payload marca `is_editable: false` (los que escribe el servidor, como una fecha o un estatus derivado): la respuesta completa no se copia porque el serializer de guardado de algunas colecciones anida sus relaciones distinto del detalle con que se abrió el editor.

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

Algunos textos visibles son deliberados y no deberían aparecer nunca en el flujo normal; si aparecen, algo está mal cableado: `Sheet genérico 3` en `PanelCommon.vue`, `EDICIÓN 2 (REVISAR SI APARECE PORQUE NO ES NORMAL)` en `EditCommonFields.vue`, `HOLA TARJETA GENÉRICA` en `CardGeneric.vue`, `Sin data heredada!!` en `SheetCommon.vue`. No los borres.

La alerta «Campos sin editor: …» de `EditGeneric.vue` no es un canario de este tipo: sí aparece en el flujo normal, y dice algo cierto —que el modelo tiene campos que ningún formulario del dashboard edita—.

## 7. Agregar una vista personalizada — checklist

1. Confirma que la colección existe en el registry del backend (skill `manage-collections`).
2. Decide el nivel de personalización:
   - **Solo una fila más rica** → `{Model}Header.vue`.
   - **Detalle de solo lectura o layout de hijos propio** → `{Model}Sheet.vue`.
   - **Campos de formulario dentro del marco genérico** → `{Model}Edit.vue`, con sus columnas en `:order="col_order"`. Un catálogo que solo necesita su selector de padre no lo necesita: el marco ya lo pinta (§2).
   - **Detalle + edición completamente a medida** → `{Model}EditSimple.vue` (reemplaza el marco genérico; recuerda que solo recibe `v-model` y que hoy nadie escucha sus eventos).
   - **Tarjeta compacta** → `{Model}Card.vue`.
3. Colócalo en `components/dashboard/{app_label}/{snake_name}/` con el nombre exacto `{model_name}{Sufijo}.vue` (modelo en PascalCase, carpeta en snake_case). El `app_label` y el `snake_name` son los del payload, no los que te parezcan.
4. No lo importes ni lo registres en ninguna parte. Y déjalo anotado mentalmente: a partir de ese momento, un grep de importadores dará cero.

## Archivos clave

| Tema | Archivo |
|---|---|
| Resolución por convención (registro glob y fallbacks) | `nuxt/composables/useDynamicComponent.js` |
| Quién pide Header + Sheet | `nuxt/components/dashboard/common/main/PanelList.vue` |
| Quién pide Edit + EditSimple | `nuxt/components/dashboard/common/main/PanelCommon.vue` |
| Quién pide Edit + Sheet (diálogo) | `nuxt/components/dashboard/common/dialog/DialogEdit.vue` |
| Quién pide Card | `nuxt/components/dashboard/common/CardComponent.vue` |
| Payload → enriquecimiento del schema | `nuxt/composables/cats.js` |
| Árboles D3 de filtros | `nuxt/composables/nodes.js` |
| Enrutamiento del CRUD | `nuxt/composables/save_elements.js` |
| Store y acciones de API | `nuxt/store/index.js` |
| Entrada de la lista y filtros | `nuxt/components/dashboard/CollectionDisplay.vue` |
| Barra de acciones y diálogo de edición | `nuxt/components/dashboard/common/main/PanelsResult.vue` |
| Edición masiva | `nuxt/components/dashboard/common/MassiveEdit.vue` |
| Fallbacks genéricos | `nuxt/components/dashboard/common/generic/{HeaderGeneric,HeaderCommon,SheetCommon,EditGeneric,EditCommon,EditCommonFields,CardGeneric,CardCommon}.vue` |
| Widgets de filtros | `nuxt/components/dashboard/common/select/FiltersList.vue` |
| Selects de catálogo | `nuxt/components/dashboard/common/select/{GenericSelect,SelectGroup,SelectSubtype}.vue` |
| Grupos de status, escalera de permisos y consultas por bandera | `nuxt/composables/useStatusGroup.js` |
| Contrato del backend | skill `manage-collections`, `api/ps_schema/registry.py`, `api/ps_schema/schemas.py` |
