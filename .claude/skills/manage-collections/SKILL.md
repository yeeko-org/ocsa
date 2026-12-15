---
name: manage-collections
description: Create or edit CatalogSchema, CollectionSchema, and FilterGroupSchema in api/{app}/catalog_schema.py. Use when adding a new collection, catalog, or filter group, or modifying an existing one.
---

# manage-collections

## Architecture overview

Full attribute reference lives in `api/ps_schema/schemas.py`. Registry logic in `api/ps_schema/registry.py`. This skill covers design decisions only.

| Level | Schema | Registry | Router |
|-------|--------|----------|--------|
| `category_group/type/subtype` | `CatalogSchema` | `catalog_registry` | `api/api/views/catalogs/urls.py` |
| `primary/secondary/relational` | `CollectionSchema` | `collection_registry` | `api/api/urls.py` |

Still registered manually: `project_location`, `*_map`, `collection`, `offline_task` in `api/api/urls.py`, and `status_control` in `api/api/views/catalogs/urls.py`.

---

## CatalogSchema — choosing a pattern

| Pattern | When | Key attributes |
|---------|------|----------------|
| **1 — Trivial** | Basic CRUD only | `model`, `level` |
| **2 — Count + filter** | Needs annotations, filters or extra search fields | `count_fields`, `filterset_fields`, `search_fields`, `all_filters` |
| **3 — Two serializers** | Different list vs retrieve | `list_serializer_class`, `full_serializer_class` |
| **4 — Override** | Custom logic, custom FilterSet | `viewset_class` |

```python
from ps_schema.registry import (
    catalog_registry, CatalogSchema, ComponentFilter)
from {app}.models import ModelA

@catalog_registry.register
class ModelASchema(CatalogSchema):
    model = ModelA
    level = "category_subtype"
    open_insertion = True
    can_merge = True
    count_fields = {"items_count": "related_field"}   # pattern 2
    filterset_fields = ["status_validation", "parent"]
    search_fields = ["name", "alternative_names"]      # default: ["name"]
    # Boolean filter in the catalog's own list; its field must also be in
    # filterset_fields. Reuse the model's verbose_name as the title.
    all_filters = [ComponentFilter(
        title="Es del catálogo oficial del INPI", field="is_official",
        component="TripleBooleanFilter")]
    full_serializer_class = ModelAFullSerializer       # pattern 3
    # Simple FilterGroup (single category_subtype only):
    filter_group_key = "model_as"
```

---

## CollectionSchema

`viewset_class` is required. `mini_viewset_class` auto-registers a `{snake}_mini` endpoint when a lightweight ViewSet exists for selectors. A collection uses that ViewSet as it is — the schema's `search_fields` only reach auto-generated catalog viewsets — and the base viewsets default to `search_fields = ['name']`, so a collection whose model has no `name` must declare its own `search_fields` on the ViewSet: the dashboard panel sends its search box to every collection, and an inherited `name` answers 500.

`create_only_nested = True` is a design decision, not a permission: the collection is only created from its parent's sheet, never from its own panel. It ships in `iter_collection_data()` and the front hides the «Crear» button of the standalone list (`PanelsResult.vue`); nested creation under a record keeps working, and the API still accepts a POST. Use it when a record makes no sense on its own — `LocationSchema` (`api/space_time/catalog_schema.py:27`) sets it because a `Location` requires a project, and the serializer rejects the orphan with a 400.

`icon` and `color` are **initial defaults only** — written to the DB on first `migrate_ps_schemas` run and never overwritten, so frontend changes are preserved. `help_text` and `description` are DB-only (no schema field); set them via the admin or frontend.

```python
from ps_schema.registry import (
    collection_registry, CollectionSchema, FilterRef, ComponentFilter)
from {app}.models import MyModel
from api.views.{app} import MyModelViewSet

@collection_registry.register
class MyModelSchema(CollectionSchema):
    model = MyModel
    level = "primary"
    viewset_class = MyModelViewSet
    mini_viewset_class = MyModelMiniViewSet  # optional
    icon = "factory"
    color = "purple"
    can_merge = True
    xls_export = True
    create_only_nested = True  # only created from its parent's sheet
    all_filters = [
        FilterRef("project_types"),
        FilterRef("states", hidden=True),
        ComponentFilter(
            title="Es agrupador", field="is_grouper",
            component="TripleBooleanFilter", hidden=True),
    ]
```

### Merge

Four attributes of `BaseSchema` (`api/ps_schema/schemas.py`) decide what a dashboard merge does, for catalogs and collections alike:

- `can_merge` turns on the `merge` action in `available_actions`; without it the endpoint refuses the model.
- `merge_keeps_name` sends the absorbed entry's name and alternative names to the survivor's `alternative_names`. Opt-in, because `split_names` would cut a name that contains commas; today only `IndigenousGroupSchema` sets it.
- `merge_carries` lists the absorbed entry's own many-to-many fields that are unioned into the survivor; today only `ProjectSchema` (`["editors"]`).
- `merge_parent_field` names the self-FK that builds a hierarchy. If the survivor hangs from the absorbed entry, it takes that entry's parent before inheriting its children; without it the survivor would end up as its own parent or inside a cycle. Today only `ProjectSchema` (`"parent_project"`).

What moves without declaring anything: every reverse relation (FK, one-to-one and reverse many-to-many) is repointed to the survivor. Everything else the absorbed entry holds in its own columns is lost when it is deleted (the parent that `merge_parent_field` hands over is the one column that travels) — that loss is the intended behavior, so add a field to `merge_carries` only when Ricardo asks for it.

Permission has no rule of its own: `can_merge` plus the destroy permission of the model's ViewSet on the absorbed entry (`api/api/views/generic_merge/views.py::merge_denied`); the survivor is not checked, so an open entry can be folded into a validated one. If any relation fails to move, `RecordMerger.merge_registers` (`api/utils/register_merge.py`) rolls the whole merge back and deletes nothing.

---

## ComponentFilter — available components

```python
# A component that writes query params other than `field` lists them in
# `params`: the front clears every one of them when the filter is removed.
ComponentFilter(title="Fechas", component="RangeDates", field="date",
                params=["date__gte", "date__lte"])
ComponentFilter(title="Editor", field="editor", component="UserSelect", hidden=True)
ComponentFilter(title="Con archivos", field="has_files",
                component="TripleBooleanFilter", hidden=True)

# OnlyByFilter with fixed options:
ComponentFilter(title="Colección", field="only_by", component="OnlyByFilter",
                options=["event", "impact"])  # df.Displacement

# OnlyByFilter with custom options:
ComponentFilter(title="Status", field="status", component="OnlyByFilter",
                custom_options=[
                    {"plural_name": "Faltan validar", "value": "to_validate"},
                    {"plural_name": "Validados", "value": "validated"},
                ])
```

### `description` — explaining a filter to whoever captures

Optional at two levels, both omitted by the front when absent:

```python
ComponentFilter(
    title="Pendientes de ubicación", field="pending",
    component="OnlyByFilter", hidden=True,
    description="Te muestra las ubicaciones de proyectos a las "
                "que todavía les falta algo para quedar listas.",
    custom_options=[
        {"plural_name": "Sin municipio", "value": "no_municipality",
         "description": "Ya están marcadas en el mapa, pero nadie "
                        "anotó a qué municipio pertenecen."},
    ])
```

`OnlyByFilter.vue` renders the option's `description` as the item subtitle (and widens the select to 340 px when any option has one), and the filter's `description` as an info icon with a tooltip next to the title. Write both in Spanish, addressed to the person capturing data — they explain *what you get*, not how the query works.

---

## FilterGroupSchema — multi-level filter groups

Use when the group needs `category_type` + `category_subtype` (or also `category_group`). For groups with only `category_subtype`, use `filter_group_key` directly on the model's `CatalogSchema`.

```python
from ps_schema.registry import catalog_registry, FilterGroupSchema
from classify.models import SectorGroup, Sector

@catalog_registry.register_filter_group
class SectorsFilterGroup(FilterGroupSchema):
    key_name = "sectors"
    name = "Sector"
    plural_name = "Sectores"
    main_collection = "actor-actor"
    category_type = SectorGroup
    category_subtype = Sector
    addl_config = {"subtype_is_autocomplete": True, "open_search": True}
```

---

## Auto-discovery (new apps only)

If the app does not yet import its `catalog_schema` in `ready()`:

```python
# api/{app}/apps.py
def ready(self):
    import {app}.catalog_schema  # noqa
```

---

Consumidor en el front: skill `dashboard-collections` — cómo el dashboard renderiza cada colección registrada aquí y qué componentes por modelo puede recibir.
