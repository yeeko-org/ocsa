# Read-only inventory of every registered collection/catalog schema.
# Usage (from api/): venv/bin/python manage.py shell < \
#   ../.claude/diagnostics/render-headers/inventory_collections.py  # nopath
import inspect
import json

import api.urls  # noqa: F401  (forces every catalog_schema.py to register)
from ps_schema.registry import catalog_registry, collection_registry
from rest_framework.settings import api_settings

rows = []
for kind, reg in (('catalog', catalog_registry),
                  ('collection', collection_registry)):
    for snake, sc in reg._schemas.items():
        vs = sc.viewset_class
        if vs is None and kind == 'catalog':
            try:
                vs = reg.get_viewset(snake)
            except Exception as e:  # noqa: BLE001
                vs = None
        pag = getattr(vs, 'pagination_class', None) if vs else None
        if pag is None and vs is not None:
            pag = api_settings.DEFAULT_PAGINATION_CLASS
        rows.append({
            'kind': kind,
            'snake': snake,
            'schema': sc.__name__,
            'file': inspect.getsourcefile(sc).split('/api/', 1)[-1],
            'model': f'{sc.model._meta.app_label}.{sc.model.__name__}',
            'level': sc.level,
            'cat_params': sc.cat_params,
            'name': str(sc.name or sc.model._meta.verbose_name),
            'plural': str(sc.plural_name or
                          sc.model._meta.verbose_name_plural),
            'count': sc.model.objects.count(),
            'viewset': vs.__name__ if vs else None,
            'pagination': (pag if isinstance(pag, str) else
                           (pag.__name__ if pag else None)),
            'page_size': getattr(pag, 'page_size', None)
            if pag and not isinstance(pag, str) else None,
            'mini': getattr(getattr(sc, 'mini_viewset_class', None),
                            '__name__', None),
            'create_only_nested': getattr(sc, 'create_only_nested', None),
        })
print(json.dumps(rows, ensure_ascii=False, indent=1, default=str))
