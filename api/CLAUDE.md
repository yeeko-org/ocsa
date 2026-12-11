# api/ — Django REST API

Django + DRF back end of the OCSA monorepo. Domain, structure and commit convention: [../CLAUDE.md](../CLAUDE.md). Paths below are relative to `api/`.

## Architecture

### Non-obvious Django Apps

| App | Purpose |
|-----|---------|
| `source/` | Notes/articles scraped or manually entered |
| `df/` | Forced displacement (desplazamiento forzado) |
| `classify/` | Shared catalogs/taxonomies (participant types, sectors, belongs, indigenous peoples, countries) |
| `space_time/` | Geographic data (states, municipalities, localities, `Location` with its `geojson` contract in `space_time/geometry.py`) |
| `work_flux/` | Cross-cutting status and workflow control |
| `profile_auth/` | Custom `User` model with `is_full_editor` / `is_admin` roles |
| `ocsa_legacy/` | Unmanaged models over PostgreSQL schema `ocs`, the pre-rewrite system. Stays installed as is, on purpose: do not propose removing or revisiting it. Not part of daily operation — see the legacy-platform reference in `docs/reference/` |
| `legacy_migration/` | Not an app: the one-off scripts that migrated the old data and throwaway diagnostics a model change broke, all already run, kept as `.py.bak` so nothing imports, lists or inspects them. Never fix them when models change — see its README |

### API Layer (`api/`)

All ViewSets registered in `api/urls.py`. Views organized as subpackages: `api/views/note/`, `api/views/project/`, etc. Serializers go in `api/views/{sub-package}/serializers.py`. Import serializers and common elements at the top of each view file.

`api/` is **not** in `INSTALLED_APPS` — it's a views/urls/serializers package only. Put management commands in a registered app (`work_flux/management/commands/`). Importable logic can still live under `api/`.

Public-map visibility has a single source: `api/views/map/visibility.py` (`visible_locations` / `visible_projects` / `visible_mentions`). Every map endpoint consumes it; never re-implement the condition inline — that is what produced ghost pins.

### Key Base Classes (`api/views/common_views.py`)
- `BaseViewSet` — extends `ModelViewSet` with `CustomPagination`, plain `SearchFilter`, `DjangoFilterBackend`, `OrderingFilter`, and a delete confirmation mixin.
- `BaseGenericViewSet` / `BaseStatusViewSet` (the default base of the auto-generated catalogs) — swap in `UnaccentSearchFilter` and `OrderingAutoFilter`. A ViewSet that sets its own `filter_backends` must list `UnaccentSearchFilter` itself.
- `UnaccentSearchFilter` — uses `unaccent__icontains` for accent-insensitive search (PostgreSQL only; falls back on SQLite).

The Django admin stays outside the dashboard's restrictions on purpose (permissions, serializer validations, status locks): it is the admins' extraordinary path for one-off fixes. Do not route it through them.

### Permissions (`api/permissions.py`)
- `IsFullEditorOrReadOnly` — default (`DEFAULT_PERMISSION_CLASSES`); full editors can write, others read-only
- `ByStatusOrReadOnly` — notes: object writes require `is_full_editor` first, then are gated by `status_register.open_editor`; crashes on notes without status
- `IsEditorOrCreateOrRead` — default of the auto-generated catalogs (`CatalogSchema.permission = "editor"`; `"admin"` gives `IsAdminOrReadOnly`): full editors write while `status_validation.open_editor`, otherwise only `is_admin`. A catalog without a validation status (`Country`, `Belong`) has no lock: the full-editor check is all there is
- `DynamicCatalogPermission` — `ActorViewSet` and `ProjectViewSet`: full editors always create and edit; delete follows `open_editor`, otherwise only `is_admin`
- `LocationPermission` — for geographic data
- `generic_merge/` has no rule of its own: it requires `can_merge` and the model ViewSet's destroy permission on the absorbed entry (`api/views/generic_merge/views.py::merge_denied`); the survivor is not checked

### Catalog/Collection Registry
Register a ViewSet in `catalog_registry`/`collection_registry` only when the model is a catalog of options (`category_*`) or a main collection entity (`primary/secondary/relational`). Cross-cutting/infrastructure ViewSets (e.g. `StatusControl`) stay as manual registrations, even if trivial — they have distinct semantics. See the `manage-collections` skill.

### Settings & Database
- Settings: `core/settings/__init__.py` (single file)
- PostgreSQL with `unaccent` extension; `AUTH_USER_MODEL = "profile_auth.User"`
- The local DB is a restored copy of production (RDS, not the EC2). Procedure and freshness check: the production-to-local copy reference in `docs/reference/`
- `migrate_initial_data` only creates the `StatusControl` rows that are missing; existing rows are never touched — the admin is the living source of `order`/`color`/`icon`/`priority` and of every flag, so a new flag's values reach existing databases only through a data migration
- What the dashboard's selects, its default statuses and the catalogs offered to the AI do with an entry hangs from model flags, not from a status or catalog name: on `StatusControl`, `open_editor` / `open_selectable` / `is_legacy` drive the permissions above, and `blocks_selection` (entries in that status cannot be chosen in the dashboard selects), `show_warning` (their icon shows beside the selected value) and `is_default` (status of a record created by hand; one per group, enforced by a constraint) drive the front; likewise `EventGroup.show_victims` / `show_position` and `Dimension.show_states` / `show_countries`. `blocks_selection` is enforced only in the front: the API still accepts assigning a blocked entry

### External Integrations
- **OpenAI / Google Generative AI**: AI-assisted record pre-classification, and link → print-title matching for notes created with a link (`source/link_match.py`)
- **BeautifulSoup / lxml**: news scraping from multiple sources
- **openpyxl / yeeko_xlsx_export**: Excel exports
- **Redis**: caches the public map's facets/actors index (db 1 in production). Rebuilt by `rebuild_map_index` (06:00 UTC cron) or on demand via `POST map/index/rebuild/`; nothing else expires it
- **S3 (django-storages)**: `NoteFile`/`ProjectFile` files in production (`USE_S3_FILES=1`, class `INTELLIGENT_TIERING`, public read via bucket policy on `data_files/*`); local dev keeps disk storage. Storage per field via `core/storages.py::select_docs_storage`

### Geographic data (INEGI)
- Cartography (state, municipal and locality polygons) and the AGEEML catalogs are not versioned (>270 MB): `space_time/geo_files/download_inegi.sh` fetches them — [cartografia.md](../.claude/skills/ocs-geo/references/cartografia.md) (skill `ocs-geo`).
- No PostGIS: `space_time/geolocate.py` computes with shapely in memory, and polygons live in 1:1 `*Geometry` models (WKB EPSG:6372, simplified) so `__all__` serializers of `State`/`Municipality` never carry them.
- Rules, thresholds and invariants of the engine: skill `ocs-geo` (`.claude/skills/ocs-geo/`).

### Testing
Unit suites with the native runner, plus re-runnable diagnostics that hit real services (proxy, PressReader, Gemini) and therefore cost money. See [TESTING.md](TESTING.md) before running any.